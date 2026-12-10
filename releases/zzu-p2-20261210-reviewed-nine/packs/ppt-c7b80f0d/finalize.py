"""Record a case-specific editorial review of a previously built, rendered deck."""
import argparse
from pathlib import Path
import re
from deck_io import external, read, sha, write
from runtime_contract import fields, validate


def within(root, name):
    p=(root/name).resolve()
    p.relative_to(root.resolve())
    if not p.is_file():
        raise ValueError(f"Missing reviewed artifact: {name}")
    return p


def page_count(pdf):
    try:
        from pypdf import PdfReader
        return len(PdfReader(pdf).pages)
    except ImportError:
        match=re.search(rb"(?m)^Pages:\s+(\d+)",external(["pdfinfo",str(pdf)]))
        if not match:
            raise ValueError("PDF page count unavailable")
        return int(match.group(1))


def covers_statement(note, check, evidence):
    if not isinstance(note,dict) or (note.get("field"),note.get("text"))!=(check["field"],check["text"]):
        return False
    indices = note.get("evidence_indices",[note.get("evidence_index")])
    if not isinstance(indices,list) or not indices or any(type(i) is not int or not 1<=i<=len(evidence) for i in indices):
        return False
    candidates = set(check.get("evidence_indices",[]))
    if "proposed_calculation" in check and not candidates.issubset(indices):
        return False
    if candidates and not candidates.intersection(indices):
        return False
    return isinstance(note.get("explanation"),str) and bool(note["explanation"].strip())


def finish(case_file, root, review_file):
    from PIL import Image
    from pptx import Presentation
    case, review, result=read(case_file),read(review_file),read(root/"result.json")
    if result.get("case_id")!=case.get("case_id") or not result.get("editable_source"):
        raise ValueError("Review requires a deck from this case")
    deck=within(root,result["editable_source"]); pdf=within(root,review["pdf"])
    audit=result["compliance_checks"]
    if audit["issues"] or not audit["reopened"] or audit.get("deck_sha256")!=sha(deck):
        raise ValueError("Resolve structural audit issues and rebuild before finalizing")
    if review["deck_sha256"]!=sha(deck) or review["pdf_sha256"]!=sha(pdf):
        raise ValueError("Review hashes differ from delivered files")
    slides=len(Presentation(deck).slides); pages=review["pages"]
    if slides!=page_count(pdf) or [p.get("slide") for p in pages]!=list(range(1,slides+1)):
        raise ValueError("PDF, PPTX and review page counts or ordering differ")
    for p in pages:
        claims = result["content_map"][p["slide"]-1]
        pending = [c for c in claims.get("numeric_checks",[]) if c["status"]=="editorial review required"]
        notes = p.get("numeric_review",[])
        for check in pending:
            verified = any(covers_statement(n,check,claims["evidence"]) for n in notes)
            if not verified:
                raise ValueError(f"Page {p['slide']}: inspect and document numeric statement {check['text']}")
        png=within(root,p["preview"])
        with Image.open(png) as im:
            if im.format!="PNG" or im.convert("L").getextrema()[0]==im.convert("L").getextrema()[1]:
                raise ValueError(f"Invalid or uniform PNG on page {p['slide']}")
        if not all(isinstance(p.get(k),str) and p[k].strip() for k in ("visual_observation","source_observation")):
            raise ValueError(f"Page {p['slide']} requires actual visual and source observations")
    if not review.get("renderer") or not isinstance(review.get("unresolved"),list) or review["unresolved"]:
        raise ValueError("Name the actual renderer and resolve outstanding issues")
    result["export_artifact"]=pdf.name
    result["render"]={"status":"reviewed","engine":review["renderer"],"pdf":pdf.name,
                      "previews":[p["preview"] for p in pages]}
    result["status"]=result["case_status"]="complete"
    result["exceptions"]=[]
    contract=fields(case["output_contract"])
    overrides=review.get("contract_values",{})
    if set(overrides)-set(contract) or set(overrides)&{"case_id","status","case_status","exceptions","editable_source","export_artifact","compliance_checks","content_map","render"}:
        raise ValueError("Unexpected or protected contract field in review")
    result.update(overrides)
    for k in contract:
        if k not in result or result[k] is None or result[k]=="":
            raise ValueError(f"Map the actual runtime contract field {k}")
    validate(result,case["output_contract"])
    write(root/"review.json",review)
    write(root/"result.json",result)
    print("Complete: case contract populated and actual deck, PDF and page reviews reconciled.")


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--case",required=True);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--review",required=True)
    args=ap.parse_args()
    finish(args.case,args.out,args.review)
