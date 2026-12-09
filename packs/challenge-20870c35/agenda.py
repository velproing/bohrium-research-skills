"""Select evidence-grounded pages for an audience and allocate a whole-second agenda."""
from fractions import Fraction
from pathlib import Path
import json

from quality import check_evidence

ROLE_WEIGHTS = {
    "peers": {"context": 1, "question": 2, "method": 4, "result": 4, "limit": 2, "decision": 1},
    "committee": {"context": 1, "question": 3, "method": 2, "result": 5, "limit": 3, "decision": 3},
    "mixed": {"context": 4, "question": 3, "method": 1, "result": 4, "limit": 2, "decision": 3},
}


def integer(value, name, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def allocate(pages, seconds, weights):
    """Start at explicit per-page floors, then distribute by largest remainder."""
    floors = [integer(p.get("min_seconds", 1), "min_seconds", 0) for p in pages]
    fixed = [p.get("fixed_seconds") for p in pages]
    for i, value in enumerate(fixed):
        if value is not None:
            floors[i] = integer(value, "fixed_seconds", floors[i])
    extra = seconds - sum(floors)
    free = [i for i, value in enumerate(fixed) if value is None]
    if extra < 0 or (extra and not free):
        raise ValueError("Infeasible time budget: floors, fixed page times and Q&A reserve conflict")
    if extra:
        mass = {i: Fraction(str(weights[pages[i]["role"]])) for i in free}
        if min(mass.values()) <= 0:
            raise ValueError("All duration weights must be positive")
        quotas = {i: extra*m/sum(mass.values()) for i,m in mass.items()}
        for i in free:
            floors[i] += int(quotas[i])
        spare = seconds - sum(floors)
        ranking = sorted(free, key=lambda i: (-(quotas[i] % 1), i))
        for i in ranking[:spare]:
            floors[i] += 1
    return floors


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def prepare(case_path, spec, out):
    audience, goal = spec["audience"], spec["goal"]
    if not isinstance(audience, str) or not audience.strip() or not str(goal).strip():
        raise ValueError("Set the audience and goal from the workorder")
    profile = spec["profile"]
    weights = spec.get("role_weights", ROLE_WEIGHTS.get(profile))
    if not isinstance(weights, dict) or not weights:
        raise ValueError("Custom audience profiles need explicit positive role_weights")
    seconds = integer(spec["duration_seconds"], "duration_seconds", 1)
    reserve = integer(spec.get("qa_seconds", 0), "qa_seconds", 0)
    count = integer(spec["slide_count"], "slide_count", 1)
    candidates = spec["candidates"]
    ids = [p["id"] for p in candidates]
    if len(ids) != len(set(ids)) or not all(isinstance(i,str) and i for i in ids):
        raise ValueError("Candidate IDs must be unique strings")
    if len(candidates) < count:
        raise ValueError("Too few source-backed candidates for requested slide count")
    for p in candidates:
        if p["role"] not in weights or float(weights[p["role"]]) <= 0:
            raise ValueError(f"Missing positive duration weight for {p['role']}")
        for key in ("claim", "strength", "notes", "selection_reason", "evidence"):
            if not p.get(key):
                raise ValueError(f"Candidate {p['id']} lacks {key}")
        if "layout_index" not in p or not p.get("placeholders"):
            raise ValueError("Candidates need real template layout and editable placeholder values")
        if not all(isinstance(e,dict) and e.get("file") and e.get("quote") and
                   (e.get("page") or e.get("locator")) for e in p["evidence"]):
            raise ValueError("Every source needs a file, a quote, and a page or locator")
        integer(p.get("priority", 0), "priority", 0)
    locks = [p for p in candidates if p.get("required")]
    if len(locks) > count:
        raise ValueError("Required pages exceed the supplied page limit")
    ranked = sorted((p for p in candidates if not p.get("required")),
                    key=lambda p: (-p.get("priority",0), -float(weights[p["role"]])))
    kept = {p["id"] for p in locks + ranked[:count-len(locks)]}
    pages = [p for p in candidates if p["id"] in kept]
    times = allocate(pages, seconds-reserve, weights)
    nums = {p["id"]:i for i,p in enumerate(pages,1)}
    qa, issues = [], []
    if not spec.get("qa"):
        issues.append("No sourced Q&A supplied")
    for item in spec.get("qa", []):
        sid = item["support"]
        if sid not in ids or not item.get("question") or not item.get("answer"):
            raise ValueError("Q&A needs a question, answer and known supporting candidate")
        src = item.get("evidence") or next(p["evidence"] for p in candidates if p["id"] == sid)
        checks = check_evidence(src, Path(case_path).parent)
        qa.append({**item, "slide_number":nums.get(sid), "support_type":"slide" if sid in kept else "source-only",
                   "evidence":src, "source_checks":checks})
        if not checks or any(c["result"] != "pass" for c in checks):
            issues.append(f"Check Q&A source for {sid}")
    current = 0
    outline, build = [], []
    for idx,(p,spent) in enumerate(zip(pages,times),1):
        checks = check_evidence(p["evidence"], Path(case_path).parent)
        if any(c["result"] != "pass" for c in checks):
            issues.append(f"Check slide {idx} source")
        words = [str(s).strip() for s in p["placeholders"].values() if str(s).strip()]
        if p["notes"].strip() in words:
            issues.append(f"Slide {idx}: notes repeat visible text")
        outline.append({"slide":idx, **{k:p[k] for k in ("id","role","claim","strength","selection_reason","evidence")},
                        "seconds":spent, "start_seconds":current, "end_seconds":current+spent, "source_checks":checks})
        refs = [f"{e['file']}, {e.get('page',e.get('locator',''))}" for e in p["evidence"]]
        notes = f"[{current // 60}:{current % 60:02d}–{(current+spent) // 60}:{(current+spent) % 60:02d}]\n{p['notes']}\n" + " / ".join(refs)
        build.append({**p, "notes":notes})
        current += spent
    cuts = [{"id":p["id"],"claim":p["claim"],"role":p["role"],"priority":p.get("priority",0),
             "selection_reason":p["selection_reason"],"disposition":"retained for source reference; outside fixed page budget"}
            for p in candidates if p["id"] not in kept]
    save(out/"audience.json", {"audience":audience,"goal":goal,"profile":profile,"role_weights":weights,
                              "talk_seconds":seconds,"spoken_seconds":current,"qa_seconds":reserve,
                              "fixed_count":count,"checks":issues})
    save(out/"outline.json", outline)
    save(out/"qa.json", qa)
    save(out/"tradeoffs.json", cuts)
    return build, outline, issues

