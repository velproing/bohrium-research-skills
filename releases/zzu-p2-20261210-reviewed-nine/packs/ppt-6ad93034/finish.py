"""Reconcile the edited or generated slide sequence with actual sources and PDF."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from quality import check_evidence
from table_review import positioned_pages, review_table_edits
from numeric_review import audit_numeric_page, fragments
from runtime_contract import fields, validate


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def compact(text):
    return re.sub(r"[\s\u00ad]+", "", unicodedata.normalize("NFKC", text))


def visible_text(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from visible_text(shape.shapes)
        elif shape.has_text_frame:
            yield shape.text
        elif shape.has_table:
            for cell in shape.table.iter_cells():
                yield cell.text


def pdf_text(path):
    tool = shutil.which("pdftotext")
    if tool:
        result = subprocess.run([tool,"-layout","-enc","UTF-8",str(path),"-"],
                                capture_output=True,timeout=120)
        if result.returncode:
            raise ValueError("Could not read PDF with pdftotext")
        pages = result.stdout.decode("utf-8").split("\f")
        if pages and not pages[-1].strip():
            pages.pop()
        return pages
    from pypdf import PdfReader
    return [p.extract_text() or "" for p in PdfReader(path).pages]


def review_result(case_path, out, review):
    case, result = read_json(case_path), read_json(out / "result.json")
    case_id = case.get("case_id",case.get("id"))
    if not case_id or result.get("case_id") != case_id or result["case_status"] == "blocked":
        raise ValueError("Build an editable deck using this case before reviewing")
    ppt, pdf = out / "presentation.pptx", out / "presentation.pdf"
    if review.get("pptx_sha256") != digest(ppt) or review.get("pdf_sha256") != digest(pdf):
        raise ValueError("Review hashes must identify the current PPTX and PDF")
    if not isinstance(review.get("renderer"),str) or not review["renderer"].strip():
        raise ValueError("Record which renderer exported this PPTX")
    deck, rendered = Presentation(ppt), pdf_text(pdf)
    positions = None
    if any(next(fragments(s.shapes), None) is not None for s in deck.slides):
        try:
            positions = positioned_pages(pdf)
        except (ImportError, OSError, ValueError):
            # The text-only route can still check the PDF's page reading order.
            pass
        if positions is not None and len(positions) != len(deck.slides):
            raise ValueError("Positioned PDF pages and PPTX slide count differ")
    table_checks = []
    if (out / "content_map.json").is_file():
        mapping = read_json(out / "content_map.json")
        diff = read_json(out / "diff.json")
        if diff["output_sha256"] != digest(ppt) or diff["untargeted_parts_byte_identical"] is not True:
            raise ValueError("Edit output does not match its package comparison")
        table_checks=review_table_edits(deck,pdf,diff["edits"],case_path.parent,positions)
    else:
        mapping = read_json(out / "layout_used.json")
    if (out/'sequence_audit.json').is_file():
        sequence_audit=read_json(out/'sequence_audit.json')
        if sequence_audit.get('output_sha256')!=digest(ppt) or sequence_audit.get('retained_original_parts_byte_identical') is not True:
            raise ValueError('Sequence output differs from the checked native package')
    native_data_checks=[]
    if any(p.get('components') for p in mapping):
        from story import verify_charts
        native_data_checks=verify_charts(deck,mapping,case_path.parent)
    observations = review["pages"]
    if not len(deck.slides) == len(mapping) == len(rendered) == len(observations) or not mapping:
        raise ValueError("PPTX, PDF, evidence map and review must cover the same pages")
    checked = []
    for i,(slide,text,page,observation) in enumerate(zip(deck.slides,rendered,mapping,observations),1):
        if observation.get("slide") != i or page.get("output_page",i) != i:
            raise ValueError(f"Slide {i}: page mapping is out of order")
        if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame or not slide.notes_slide.notes_text_frame.text.strip():
            raise ValueError(f"Slide {i}: speaker notes missing")
        checks = check_evidence(page.get("evidence",[]),case_path.parent)
        if not checks or any(c["result"]!="pass" for c in checks):
            raise ValueError(f"Slide {i}: resolve missing or unsupported source citations")
        anchors = observation.get("anchors")
        if not isinstance(anchors,list) or not anchors:
            raise ValueError(f"Slide {i}: supply a distinctive visible phrase")
        native = [compact(t) for t in visible_text(slide.shapes)]
        for anchor in anchors:
            if not isinstance(anchor,str) or not compact(anchor) or not any(compact(anchor) in t for t in native) or compact(anchor) not in compact(text):
                raise ValueError(f"Slide {i}: anchor absent from the editable or rendered page: {anchor!r}")
        if not all(isinstance(observation.get(field),str) and observation[field].strip()
                   for field in ("visual_observation","source_observation")):
            raise ValueError(f"Slide {i}: inspect the actual PDF and the source")
        quantities = audit_numeric_page(slide,text,page.get("evidence",[]),
                                        positioned=positions[i-1] if positions is not None else None,
                                        slide_size=(deck.slide_width,deck.slide_height))
        checked.append({**page,"output_page":i,"evidence_checks":checks,
                        "quantitative_text_review":quantities,"review":observation})
    if review.get("unresolved") != []:
        raise ValueError("Resolve outstanding issues or keep the partial result")
    contract = case["output_contract"]
    contract_keys=fields(contract)
    result.update(editable_source="presentation.pptx",export_artifact="presentation.pdf",content_map=checked,
                  missing_information=[],exceptions=[],status="complete",case_status="complete")
    if table_checks:
        result["verification"]=[v for v in result["verification"] if v.get("check")!="corrected native table cells"]
        result["verification"].append({"check":"corrected native table cells","result":"pass","cells":table_checks})
    if native_data_checks:
        result['verification']=[v for v in result['verification'] if v.get('check')!='source-bound native chart and table data']
        result['verification'].append({'check':'source-bound native chart and table data','result':'pass','details':native_data_checks})
    result["verification"].append({"check":"page order, editable and rendered text anchors, notes and source citations",
                                   "result":"pass","renderer":review["renderer"],"pptx_sha256":digest(ppt),
                                   "pdf_sha256":digest(pdf),"pages":len(checked)})
    if any(v.get("result")=="fail" for v in result["verification"]):
        raise ValueError("Resolve earlier build verification failures first")
    result["compliance_checks"]=result["verification"]
    protected=set(("case_id","case_status","status","verification","compliance_checks","content_map","editable_source",
                   "export_artifact","exceptions","missing_information","artifacts","parse","output_contract"))
    for name,value in review.get("contract_values",{}).items():
        if name not in contract_keys or name in protected:
            raise ValueError(f"Invalid contract override: {name}")
        result[name]=value
    validate(result,contract)
    tmp = out / "result.review.tmp"
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(out / "result.json")
