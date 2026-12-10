"""A located quotation does not by itself substantiate the proposed answer."""
from answer_numbers import audit_numbers


def norm(value):
    return " ".join(value.split()).rstrip(".!?。！？")


def assess_answer(item, evidence, checks):
    if not checks or not all(row["result"] == "pass" for row in checks):
        return {"status":"source_unresolved", "deliver_answer":False}
    bounded = [{**e,"source_contexts":row.get("source_contexts",[])} for e,row in zip(evidence,checks)]
    try:
        numbers = audit_numbers(item["answer"], [], bounded, "Q&A")
    except ValueError as exc:
        return {"status":"contradicted", "deliver_answer":False,"reason":str(exc)}
    contexts = [context for row in checks for context in row.get("source_contexts",[])]
    exact = norm(item["answer"]) in {norm(text) for text in contexts}
    combined = norm(" ".join(e["quote"] for e in evidence))
    complete_quotes = all(len(row.get("source_contexts",[])) == 1 and
                         norm(row["source_contexts"][0]) == norm(e["quote"])
                         for row,e in zip(checks,evidence))
    exact = exact or (complete_quotes and norm(item["answer"]) == combined)
    if exact:
        return {"status":"complete_source_excerpt", "deliver_answer":True,"numeric_checks":numbers}
    review = item.get("answer_review")
    if isinstance(review,dict):
        refs = review.get("evidence_indices")
        if (isinstance(refs,list) and refs and all(type(i) is int and 1 <= i <= len(evidence) for i in refs)
                and isinstance(review.get("scope_explanation"),str) and review["scope_explanation"].strip()
                and isinstance(review.get("reviewer"),str) and review["reviewer"].strip()):
            return {"status":"editorially_reviewed", "deliver_answer":True,"numeric_checks":numbers,
                    "review":review,"limitation":"Named review is a recorded judgment, not automated proof of scientific support."}
    return {"status":"editorial_review_required", "deliver_answer":False,"numeric_checks":numbers,
            "reason":"Paraphrase or shortened answer requires a source-specific review of meaning, conditions and strength."}
