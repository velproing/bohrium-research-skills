"""Keep source-backed prerequisites available before a result or decision uses them."""
from copy import deepcopy
import re

from quality import check_evidence
from selection import integer, page_timing


def bind_context(spec, candidates, base, rates):
    items = {}
    for index, item in enumerate(spec.get("context_items", [])):
        key = item["id"]
        if not isinstance(key, str) or not key.strip() or key in items:
            raise ValueError("Context items require unique nonempty IDs")
        channel = item.get("delivery", "visible")
        if channel not in ("visible", "visible_or_spoken"):
            raise ValueError(f"{key}: invalid context delivery requirement")
        seconds = integer(item["explain_seconds"], "context explanation time", 1)
        evidence = item["evidence"]
        report = check_evidence([evidence], base, complete_statement=True)
        if not report or report[0]["result"] != "pass":
            raise ValueError(f"{key}: decision context lacks a verified complete source statement at its locator")
        line = " ".join(evidence["quote"].split())
        items[key] = {"bit":1 << index, "line":line, "evidence":evidence,
                      "seconds":seconds, "delivery":channel}
    pages, timings = [], {}
    for candidate in candidates:
        p = deepcopy(candidate)
        needed = p.get("requires_context", [])
        shown = p.get("include_context", {})
        if not isinstance(needed, list) or len(needed)!=len(set(needed)) or not isinstance(shown, dict):
            raise ValueError(f"{p['id']}: supply distinct prerequisite IDs and an item-to-slot map")
        if (set(needed) | set(shown)) - items.keys():
            raise ValueError(f"{p['id']}: undeclared context item")
        if items and p["role"]=="decision" and not needed and not str(p.get("independent_decision","")).strip():
            raise ValueError(f"{p['id']}: identify decision prerequisites or explain why none apply")
        before = page_timing(p, rates)
        p["_requires_mask"] = sum(items[key]["bit"] for key in needed)
        p["_provides_mask"] = sum(items[key]["bit"] for key in shown)
        p["_context_lines"] = []
        extra = 0
        for key, target in shown.items():
            entry = items[key]
            if target=="notes" and entry["delivery"]=="visible":
                raise ValueError(f"{key}: audience must see this criterion in a slide placeholder")
            if target!="notes" and (not isinstance(target,str) or target not in p["placeholders"]):
                raise ValueError(f"{p['id']}: context target must name a populated editable placeholder or notes")
            target_map = p if target=="notes" else p["placeholders"]
            line = entry["line"]
            if line not in target_map[target].splitlines():
                target_map[target] = (target_map[target].rstrip()+"\n"+line).strip()
            extra += entry["seconds"]
            if entry["evidence"] not in p["evidence"]:
                p["evidence"].append(entry["evidence"])
            p["_context_lines"].append({"id":key, "target":target, "line":line,
                                       "seconds":entry["seconds"], "evidence":entry["evidence"]})
        timing = page_timing(p, rates)
        baseline = max(p.get("min_seconds",1), p.get("rehearsed_seconds",0))
        if before["mode"]=="script" and before["rehearsed_seconds"] is None:
            baseline = max(baseline,before["estimated_seconds"] or 0)
        timing["spoken_minimum"] = baseline + extra
        if extra:
            # explain_seconds is additional to the unexpanded page. A fixed slot
            # has spare capacity up to its cap; its entire duration is not a floor.
            needed_time = baseline + extra
            if timing["fixed_seconds"] is None:
                timing["floor_seconds"] = max(timing["floor_seconds"],needed_time)
            elif needed_time > timing["fixed_seconds"]:
                timing["conflict"] = f"context needs {needed_time}s including the original minimum"
            timing["context_seconds"] = extra
        timings[p["id"]] = timing
        pages.append(p)
    return pages, timings


def missing_declaration(p, candidates):
    """Flag recognisable rule-bearing sources; leave scientific relevance to the author."""
    if p["role"]!="decision" or p.get("requires_context") or p.get("independent_decision"):
        return None
    cue = re.compile(r"\b(?:threshold|cutoff|cut-off|acceptance criterion|acceptance limit|"
                     r"must (?:not exceed|be (?:at least|below|above))|eligible only if)\b|"
                     r"阈值|合格判据|界值|不得超过|不应超过",re.I)
    hits = [c["id"] for c in candidates if any(cue.search(e["quote"]) for e in c["evidence"])]
    if hits:
        return f"Decision {p['id']}: review criteria in {', '.join(hits)}. Delivery to this audience is unverified; declare applicable context_items."
    return None
