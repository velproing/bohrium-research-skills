"""Explicit, source-bound coverage for a complete research talk.

Coverage is declared by the planning agent after reading the paper. This checks
that declared obligations survive the deck; it does not infer scientific truth.
"""
from copy import deepcopy


def norm(text):
    return " ".join(str(text).split()).rstrip(".!?。！？")


def prepare_plan(spec, cited):
    pages = deepcopy(spec["slides"])
    contract = spec.get("narrative")
    if contract is None:
        return pages, {"status": "undeclared", "limitation": "Whole-paper coverage has not been declared or checked."}
    required = contract.get("required", ["question", "method", "result", "limitations"])
    if not required or len(set(required)) != len(required) or not all(isinstance(v,str) and v for v in required):
        raise ValueError("Narrative required labels must be unique nonempty strings")
    facts = {}
    for fact in contract.get("critical_facts", []):
        key = fact.get("id")
        if not isinstance(key,str) or not key or key in facts:
            raise ValueError("Critical fact IDs must be unique nonempty strings")
        ref, _ = cited(fact["evidence"])
        contexts = ref["source_contexts"]
        if len(contexts) != 1 or norm(ref["quote"]) != norm(contexts[0]):
            raise ValueError(f"Critical fact {key}: quote the full source sentence, including its condition or limitation")
        facts[key] = {"evidence":fact["evidence"], "verified":ref, "slides":[]}
    coverage = {key:[] for key in required}
    for index,page in enumerate(pages,1):
        labels = page.get("covers", [page["role"]])
        if not isinstance(labels,list) or not all(isinstance(s,str) for s in labels):
            raise ValueError(f"Slide {index}: covers must be a list of narrative labels")
        for key in required:
            if key in labels:
                coverage[key].append(index)
        for key in page.get("protect_facts", []):
            if key not in facts:
                raise ValueError(f"Slide {index}: unknown critical fact {key}")
            fact = facts[key]
            quote = fact["verified"]["quote"]
            points = page.setdefault("points", [])
            if norm(quote) not in {norm(v) for v in points}:
                points.append(quote)
            if fact["evidence"] not in page["evidence"]:
                page["evidence"].append(deepcopy(fact["evidence"]))
            fact["slides"].append(index)
    absent = [k for k,v in coverage.items() if not v]
    if absent:
        raise ValueError("Missing declared narrative coverage: " + ", ".join(absent))
    unshown = [k for k,v in facts.items() if not v["slides"]]
    if unshown:
        raise ValueError("Critical source facts have no visible destination: " + ", ".join(unshown))
    # One slide can cover several roles; their first appearances must follow the
    # explicitly requested narrative, rather than merely occurring somewhere.
    first = [coverage[key][0] for key in required]
    if first != sorted(first):
        raise ValueError("Declared narrative first appearances are out of order")
    return pages, {"status":"declared coverage retained", "required":required, "coverage":coverage,
                   "critical_facts":{key:{"source":v["verified"],"slides":v["slides"]} for key,v in facts.items()},
                   "limitation":"Selection of required roles and critical facts requires scientific reading; coverage is not semantic validation."}
