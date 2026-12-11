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


def _finish(case_file, root, review_file):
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
    contract=case["output_contract"]
    contract_keys=fields(contract)
    overrides=review.get("contract_values",{})
    if set(overrides)-set(contract_keys) or set(overrides)&{"case_id","status","case_status","exceptions","editable_source","export_artifact","compliance_checks"}:
        raise ValueError("Unexpected or protected contract field in review")
    result.update(overrides)
    validate(result,contract)
    write(root/"review.json",review)
    write(root/"result.json",result)
    print("Complete: case contract populated and actual deck, PDF and page reviews reconciled.")


def finish(case_file, root, review_file):
    """A failed repeat review must not leave stale acceptance on this output."""
    root=Path(root)
    try:
        return _finish(case_file,root,review_file)
    except Exception:
        result_file=root/"result.json"
        if result_file.is_file():
            result=read(result_file)
            if result.get("case_status")=="complete" or result.get("status")=="complete":
                result["status"]=result["case_status"]="incomplete"
                result["exceptions"]=["Latest review was rejected; repair and review the current delivery again."]
                result["render"]={"status":"review_rejected"}
                write(result_file,result)
        raise


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--case",required=True);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--review",required=True)
    args=ap.parse_args()
    finish(args.case,args.out,args.review)
