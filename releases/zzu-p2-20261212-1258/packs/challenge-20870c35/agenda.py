"""Select evidence-grounded pages for an audience and allocate a whole-second agenda."""
from fractions import Fraction
from pathlib import Path
import json

from quality import check_evidence
from selection import integer, select_pages, speech_rates
from decision_context import bind_context, missing_declaration
from qa_guard import assess_answer
from source_table import bind_table

ROLE_WEIGHTS = {
    "peers": {"context": 1, "question": 2, "method": 4, "result": 4, "limit": 2, "decision": 1},
    "committee": {"context": 1, "question": 3, "method": 2, "result": 5, "limit": 3, "decision": 3},
    "mixed": {"context": 4, "question": 3, "method": 1, "result": 4, "limit": 2, "decision": 3},
}


def allocate(pages, seconds, weights, timings):
    """Start at explicit per-page floors, then distribute by largest remainder."""
    floors = [timings[p["id"]]["floor_seconds"] for p in pages]
    fixed = [p.get("fixed_seconds") for p in pages]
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
    role_scores = {k:Fraction(str(v)) for k,v in weights.items()}
    if any(value <= 0 for value in role_scores.values()):
        raise ValueError("All audience role weights must be positive")
    rates = speech_rates(spec)
    seconds = integer(spec["duration_seconds"], "duration_seconds", 1)
    reserve = integer(spec.get("qa_seconds", 0), "qa_seconds", 0)
    if reserve > seconds:
        raise ValueError("Q&A reserve exceeds total duration")
    count = integer(spec["slide_count"], "slide_count", 1)
    candidates = spec["candidates"]
    ids = [p["id"] for p in candidates]
    if len(ids) != len(set(ids)) or not all(isinstance(i,str) and i for i in ids):
        raise ValueError("Candidate IDs must be unique strings")
    if len(candidates) < count:
        raise ValueError("Too few source-backed candidates for requested slide count")
    for p in candidates:
        if p["role"] not in role_scores:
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
    candidates = [bind_table(p,Path(case_path).parent) for p in candidates]
    candidates = [dict(p, notes=p['notes']+'\n'+p['transition'])
                  if p.get('transition') and not p.get("transitions") else p for p in candidates]
    candidates, timings = bind_context(spec, candidates, Path(case_path).parent, rates)
    advanced = bool(spec.get("context_items") or spec.get("reading_rates") or spec.get("role_weights") or profile=="peers") or any(
        any(key in page for key in ("min_seconds", "fixed_seconds", "notes_mode", "rehearsed_seconds", "requires_context", "include_context"))
        for page in candidates)
    story = spec.get("storyline",[])
    if advanced or "storyline" in spec or any(p.get("transitions") for p in candidates):
        pages, scores = select_pages(candidates, count, seconds-reserve, role_scores, timings,story,rates)
        method = "Select a feasible ordered agenda, honoring required pages, context and timing"
    else:
        locked = [page for page in candidates if page.get("required")]
        if len(locked)>count:
            raise ValueError("Required pages exceed available slide count")
        optional = sorted((page for page in candidates if not page.get("required")),
                          key=lambda page:(-page.get("priority",0), -role_scores[page["role"]]))
        chosen = {p["id"] for p in locked+optional[:count-len(locked)]}
        pages = [p for p in candidates if p["id"] in chosen]
        scores = {p["id"]:(p.get("priority",0)+1)*role_scores[p["role"]] for p in candidates}
        method = "Preserve mandatory pages, then rank by priority and audience role, keeping narrative order"
    kept = {p["id"] for p in pages}
    times = allocate(pages, seconds-reserve, role_scores, timings)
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
        located=bool(checks) and all(c["result"]=="pass" for c in checks)
        support=assess_answer(item,src,checks)
        qa.append({**item, "slide_number":nums.get(sid), "support_type":"slide" if sid in kept else "source-only",
                   "evidence":src, "source_checks":checks, "source_located":located,
                   "answer_support":support,
                   "presenter_notes_page":nums.get(sid,max((nums[p["id"]] for p in pages
                                            if not timings[p["id"]]["unspoken"]),default=len(pages)))})
        if not located:
            issues.append(f"Check Q&A source for {sid}")
        elif not support["deliver_answer"]:
            issues.append(f"Check Q&A answer for {sid}: {support['status']}")
    current = 0
    provided = {}
    outline, build = [], []
    for idx,(p,spent) in enumerate(zip(pages,times),1):
        if not timings[p["id"]]["unspoken"]:
            for item in p["_context_lines"]:
                provided[item["id"]] = {"slide":idx, **item}
        if p.get("transitions") and p.get("_next") and not p.get("_bridge"):
            issues.append(f"Review missing spoken bridge {p['id']} to {p['_next']}")
        requirement_map = {key:provided[key] for key in p.get("requires_context",[])}
        advisory = missing_declaration(p,candidates)
        if advisory:
            issues.append(advisory)
        checks = check_evidence(p["evidence"], Path(case_path).parent)
        if any(c["result"] != "pass" for c in checks):
            issues.append(f"Check slide {idx} source")
        words = [str(s).strip() for s in p["placeholders"].values() if str(s).strip()]
        if p["notes"].strip() in words:
            issues.append(f"Slide {idx}: notes repeat visible text")
        timing = timings[p["id"]]
        estimate = timing["estimated_seconds"]
        if timing["unspoken"]:
            timing_review = "Unspoken backup page"
        elif timing["rehearsed_seconds"] is not None:
            timing_review = "Slot covers supplied rehearsal time"
        elif estimate is None:
            timing_review = "Read aloud to check duration; language/notation outside token estimate"
            issues.append(f"Slide {idx}: {timing_review}")
        elif estimate > spent:
            timing_review = f"Cues would need about {estimate}s if spoken in full; slot is {spent}s"
            issues.append(f"Slide {idx}: {timing_review}. Rehearse or supply an evidence-checked shorter script.")
        else:
            timing_review = "Slot covers estimated reading time; confirm with rehearsal"
        outline.append({"slide":idx, **{k:p[k] for k in ("id","role","claim","strength","selection_reason","evidence")},
                        "seconds":spent, "start_seconds":current, "end_seconds":current+spent, "source_checks":checks,
                        "provided_context":p["_context_lines"],"required_context":requirement_map,
                        "next_spoken":p.get("_next"),"transition":p.get("_bridge"),
                        "source_table":p.get("_table"),
                        "audience_score":float(scores[p["id"]]), "timing":{**timing, "review":timing_review}})
        refs = [f"{e['file']}, {e.get('page',e.get('locator',''))}" for e in p["evidence"]]
        notes = f"[{current // 60}:{current % 60:02d}–{(current+spent) // 60}:{(current+spent) % 60:02d}]\n{p['notes']}\n" + " / ".join(refs)
        # Back-pocket answers live with the actual talk even if the supporting page was cut.
        for question in qa:
            if question['presenter_notes_page']!=idx:
                continue
            notes+='\n\nQ. '+question['question']
            if not question['source_located']:
                notes+='\n[Source locator unresolved. Verify before answering.]'
                continue
            if question['answer_support']['deliver_answer']:
                notes+='\nA. '+question['answer']
            else:
                notes+='\n[Proposed answer withheld: '+question['answer_support']['status']+'. Review the full source statements before answering.]'
                for source_check in question['source_checks']:
                    for statement in source_check.get('source_contexts',[]):
                        notes+='\nSource statement: '+statement
            for source in question['evidence']:
                location=source.get('locator') or f"page {source['page']}"
                notes+=f"\n{source['file']} ({location}) — {source['quote']}"
            if question['support_type']=='source-only':
                notes+='\n[Supporting material was omitted from the timed slides.]'
        build.append({**p, "notes":notes})
        current += spent
    cuts = [{"id":p["id"],"claim":p["claim"],"role":p["role"],"priority":p.get("priority",0),
             "audience_score":float(scores[p["id"]]), "timing":timings[p["id"]], "evidence":p["evidence"],
             "selection_reason":p["selection_reason"],"disposition":timings[p["id"]]["conflict"] or
                 f"Omitted under configured selection: {method}"}
            for p in candidates if p["id"] not in kept]
    save(out/"audience.json", {"audience":audience,"goal":goal,"profile":profile,"role_weights":weights,
                              "talk_seconds":seconds,"spoken_seconds":current,"qa_seconds":reserve,
                              "reading_rates":rates, "selection_method":method,
                              "storyline":story,"spoken_roles":[p["role"] for p in pages if not timings[p["id"]]["unspoken"]],
                              "fixed_count":count,"checks":issues})
    save(out/"outline.json", outline)
    save(out/"qa.json", qa)
    save(out/"tradeoffs.json", cuts)
    return build, outline, issues

