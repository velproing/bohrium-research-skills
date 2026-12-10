"""Plan pages before assigning speaking slots. All time values are whole seconds."""
import math
import re
from fractions import Fraction


HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]")
WORDS = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ0-9]+)*")


def integer(value, name, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def speech_rates(spec):
    raw = spec.get("reading_rates", {})
    if not isinstance(raw, dict):
        raise ValueError("reading_rates must contain words_per_minute and/or han_per_minute")
    return {key: integer(raw.get(key, default), key, 1)
            for key, default in (("words_per_minute", 130), ("han_per_minute", 240))}


def page_timing(page, rates):
    notes = page["notes"]
    mode = page.get("notes_mode", "cues")
    if not isinstance(notes, str) or not notes.strip() or mode not in ("script", "cues"):
        raise ValueError(f"{page['id']}: supply notes and notes_mode of script or cues")
    floor = integer(page.get("min_seconds", 1), "min_seconds", 0)
    fixed = page.get("fixed_seconds")
    if fixed is not None:
        integer(fixed, "fixed_seconds", floor)
    unspoken = fixed == 0 and floor == 0
    measured = page.get("rehearsed_seconds")
    if measured is not None:
        integer(measured, "rehearsed_seconds", 0 if unspoken else 1)
    han = len(HAN.findall(notes))
    remainder = HAN.sub(" ", notes)
    words = len(WORDS.findall(remainder))
    other_language = any(ch.isalnum() for ch in WORDS.sub(" ", remainder))
    estimate = None
    if not other_language and (han or words):
        estimate = math.ceil(Fraction(60 * han, rates["han_per_minute"])
                             + Fraction(60 * words, rates["words_per_minute"]))
    issue = None
    if measured is not None:
        floor = max(floor, measured)
    elif mode == "script" and not unspoken:
        if estimate is None:
            issue = "script requires a rehearsal time for this language or notation"
        else:
            floor = max(floor, estimate)
    if fixed is not None and floor > fixed:
        issue = f"speaking minimum {floor}s exceeds fixed slot {fixed}s"
    return {"mode":mode, "han_characters":han, "word_tokens":words,
            "estimated_seconds":estimate, "rehearsed_seconds":measured,
            "floor_seconds":floor if fixed is None else fixed, "fixed_seconds":fixed,
            "unspoken":unspoken, "conflict":issue}


def select_pages(candidates, count, budget, weights, timings):
    """Exact cardinality/time DP, retaining the best subset at each reachable state."""
    required = [p["id"] for p in candidates if p.get("required")]
    if len(required) > count:
        raise ValueError("Required pages exceed the supplied page limit")
    for key in required:
        if timings[key]["conflict"]:
            raise ValueError(f"Required page {key}: {timings[key]['conflict']}")
    required_floor = sum(timings[key]["floor_seconds"] for key in required)
    if required_floor > budget:
        raise ValueError(f"Required pages {required} need {required_floor}s; available {budget}s after Q&A")
    # Value combines overall importance and fit to this audience. A required page
    # is a hard constraint. Store indices to preserve original narrative and ties.
    scores = [(1 + page.get("priority", 0)) * weights[page["role"]] for page in candidates]
    # Once all consumers have passed, there is no need to track an item's bit.
    future = [0]*(len(candidates)+1)
    for i in range(len(candidates)-1,-1,-1):
        future[i] = future[i+1] | candidates[i].get("_requires_mask",0)
    states = {(0, 0, False, 0): (Fraction(0), ())}
    for index, page in enumerate(candidates):
        timing = timings[page["id"]]
        next_states = {}
        def retain(key, value, ids):
            prior = next_states.get(key)
            if prior is None or value > prior[0] or (value == prior[0] and ids < prior[1]):
                next_states[key] = (value, ids)
        for (size, used, flexible, prior_context), (score, indices) in states.items():
            if not page.get("required"):
                retain((size,used,flexible,prior_context & future[index+1]),score,indices)
            cost = used + timing["floor_seconds"]
            covered = prior_context | page.get("_provides_mask",0)
            if timing["conflict"] or size == count or cost > budget or page.get("_requires_mask",0) & ~covered:
                continue
            key = (size+1,cost,flexible or timing["fixed_seconds"] is None,covered & future[index+1])
            retain(key,score+scores[index],indices+(index,))
        states = next_states
    valid = [v for (size, used, flexible, _), v in states.items()
             if size == count and (flexible or used == budget)]
    if not valid:
        raise ValueError(f"No feasible {count}-page selection within {budget}s after Q&A; "
                         f"check context on or before its decision, fixed times, required pages {required}, scripts and minimum durations")
    _, chosen = min(valid, key=lambda entry: (-entry[0], entry[1]))
    return [candidates[i] for i in chosen], dict(zip((p["id"] for p in candidates), scores))
