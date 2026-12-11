"""Patch a PPTX package by stable slide/shape identity and audit the saved bytes."""
import hashlib
from copy import copy
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from lxml import etree as ET
from pptx import Presentation
from cell_evidence import check_table_binding, check_saved_value

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
SLIDE_ID_LIST = "{%s}sldIdLst" % NS["p"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def inventory(source):
    from chart_revision import inventory_data
    deck = Presentation(source)
    return [
        {
            "page": i, "slide_id": slide.slide_id, "part": str(slide.part.partname)[1:],
            "layout": slide.slide_layout.name,
            "title": slide.shapes.title.text if slide.shapes.title is not None else "",
            "shapes": [{"id": s.shape_id, "name": s.name, "text": s.text}
                       for s in slide.shapes if s.has_text_frame],
            "tables": [{"id": s.shape_id, "name": s.name,
                        "rows":len(s.table.rows),"columns":len(s.table.columns),
                        "cells":[[c.text for c in row.cells] for row in s.table.rows]}
                       for s in slide.shapes if s.has_table],
            "charts": [{"id": s.shape_id, "name": s.name,
                        "data": inventory_data(s.chart)}
                       for s in slide.shapes if s.has_chart],
            "notes_part": str(slide.notes_slide.part.partname)[1:] if slide.has_notes_slide else None,
        }
        for i, slide in enumerate(deck.slides, 1)
    ]


def replace_span(scope, old, new):
    if not isinstance(old, str) or not old or not isinstance(new, str) or old == new:
        raise ValueError("Replacement requires distinct old and new text, and nonempty old text")
    if any(c in new for c in "\r\n\v"):
        raise ValueError("Paragraph boundaries must be edited explicitly")
    matches = []
    for paragraph in scope.xpath(".//a:p", namespaces=NS):
        # Treat fields and manual breaks as boundaries: neither can be edited as normal text.
        groups = [[]]
        for child in paragraph:
            if child.tag == "{%s}r" % NS["a"]:
                groups[-1].extend(child.xpath("a:t", namespaces=NS))
            elif child.tag in {"{%s}br" % NS["a"], "{%s}fld" % NS["a"]}:
                groups.append([])
        for runs in groups:
            text = "".join(t.text or "" for t in runs)
            start = text.find(old)
            while start >= 0:
                matches.append((runs, start))
                start = text.find(old, start + 1)
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one target span, found {len(matches)}: {old}")
    runs, start = matches[0]
    end = start + len(old)
    off = 0
    for run in runs:
        value = run.text or ""
        a, b = off, off + len(value)
        if a < end and b > start:
            run.text = (value[:start-a] + new if a <= start else "") + (value[end-a:] if b > end else "")
        off = b


def cell_body(slide_xml, op):
    """Resolve an ordinary native table cell from the original graphic-frame ID."""
    sid, row, column = op["shape_id"], op["row"], op["column"]
    if any(type(v) is not int or v < 1 for v in (sid,row,column)):
        raise ValueError("Use the inventoried shape ID and one-based positive table coordinates")
    tables = slide_xml.xpath(".//p:graphicFrame[p:nvGraphicFramePr/p:cNvPr[@id=$sid]]/a:graphic/a:graphicData/a:tbl",
                             namespaces=NS, sid=str(sid))
    if len(tables) != 1:
        raise ValueError("Target must be one native PowerPoint table")
    rows = tables[0].findall("a:tr", NS)
    if row > len(rows) or column > len(rows[row-1].findall("a:tc",NS)):
        raise ValueError("Cell is outside the native table")
    cell = rows[row-1].findall("a:tc", NS)[column-1]
    if any(cell.get(k) in ("true","1") for k in ("hMerge","vMerge")) or any(
            int(cell.get(k,"1")) > 1 for k in ("rowSpan","gridSpan")):
        raise ValueError("Merged cell requires an explicit native merge-aware edit")
    return cell.find("a:txBody",NS)


def visible_text(body):
    return "\n".join("".join(p.xpath(".//a:t/text()",namespaces=NS))
                     for p in body.findall("a:p",NS))


def check_protected_text(body, spans):
    if not isinstance(spans,list) or any(not isinstance(s,str) or not s.strip() for s in spans):
        raise ValueError("protect must list literal, nonempty source spans")
    text = visible_text(body)
    for span in spans:
        # Match numerical boundaries too: 8 mV is not preserved by changing 8 to 18 mV.
        left = ""
        if span[0].isdigit():
            left = r"(?<![A-Za-z0-9_.,+−-])"
        elif span[0].isascii() and span[0].isalnum():
            left = r"(?<![A-Za-z0-9_])"
        right = r"(?![A-Za-z0-9_]|\.\d)" if span[-1].isascii() and span[-1].isalnum() else ""
        if not re.search(left+re.escape(span)+right,text):
            raise ValueError("Missing protected text in selected target: "+span)


def revise(case_path, source_path, plan, out):
    from quality import check_evidence
    source = Path(source_path)
    dest = out / "presentation.pptx"
    if source.resolve() == dest.resolve():
        raise ValueError("Output would overwrite the source")
    slides = inventory(source)
    digest = sha(source.read_bytes())
    if plan.get("base_sha256") != digest:
        raise ValueError("Revision plan is for a different source version; inventory this deck again")
    base_pages = list(range(1, len(slides)+1))
    order = plan.get("order", base_pages)
    if not isinstance(order, list) or any(type(x) is not int for x in order) or sorted(order) != base_pages:
        raise ValueError("Order must contain every original page exactly once")
    corrections = plan.get("edits", [])
    if not corrections and order == base_pages:
        raise ValueError("Empty revision plan")
    if order != base_pages and not plan.get("order_reason"):
        raise ValueError("Provide the reason for changing page order")
    mapped = plan.get("pages", [])
    page_keys = [p.get("page") for p in mapped]
    if (any(type(n) is not int for n in page_keys) or sorted(page_keys) != base_pages or
            any(not p.get("role") or not p.get("claim") or not p.get("evidence") or
                type(p.get("seconds")) is not int or p["seconds"] < 0 for p in mapped)):
        raise ValueError("Every original page needs one role, claim, nonnegative seconds and source locator(s)")
    changed_trees = {}
    changed_bytes = {}
    diff = []
    protected_targets = []
    with ZipFile(source) as original:
        if any(name.startswith("_xmlsignatures/") for name in original.namelist()):
            raise ValueError("Editing a signed package invalidates its signature")
        def tree(part):
            if part not in changed_trees:
                changed_trees[part] = ET.fromstring(original.read(part))
            return changed_trees[part]

        for op in corrections:
            pn = op["page"]
            if type(pn) is not int or pn not in base_pages or not op.get("reason"):
                raise ValueError("Each edit needs a valid original page and a reason")
            slide = slides[pn-1]
            target = op.get("target", "shape")
            if target == 'chart_data':
                from chart_revision import prepare
                parts, binding = prepare(source, op, Path(case_path).parent)
                if set(parts) & set(changed_bytes):
                    raise ValueError('Each chart/workbook must be updated once in this revision')
                changed_bytes.update(parts)
                diff.append({**op, 'chart_binding':binding, 'native_slide_id':slide['slide_id'],
                             'output_page':order.index(pn)+1, 'part':binding['chart_part']})
                continue
            notes = target == "notes"
            if target not in ("notes", "shape", "table_cell"):
                raise ValueError("Target must be shape, notes or table_cell")
            part = slide["notes_part"] if notes else slide["part"]
            if not part:
                raise ValueError("No editable source notes part on this slide")
            if notes:
                found = tree(part).xpath(".//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='body']]/p:txBody", namespaces=NS)
            elif target == "table_cell":
                citation = op.get("evidence", {})
                checks = check_evidence([citation], Path(case_path).parent, include_context=True)
                if not citation.get("quote") or checks[0]["result"] != "pass":
                    raise ValueError("Table correction requires a verifiable source excerpt and locator")
                if not citation.get("locator") and not citation.get("page"):
                    raise ValueError("Table correction needs a source line or page")
                body = cell_body(tree(part), op)
                if body is None:
                    raise ValueError("Cell has no editable text body")
                if "expected_cell" in op and op["expected_cell"] != visible_text(body):
                    raise ValueError("Expected original cell text differs from the selected cell")
                table=body.getparent().getparent().getparent()
                matrix=[[visible_text(td.find("a:txBody",NS)) for td in tr.findall("a:tc",NS)]
                        for tr in table.findall("a:tr",NS)]
                alignment=check_table_binding(matrix,op,checks[0],Path(case_path).parent)
                if alignment:
                    op={**op,"verified_cell":alignment}
                found = [body]
            else:
                shape_id = op["shape_id"]
                if type(shape_id) is not int or shape_id < 1:
                    raise ValueError("Invalid native shape_id")
                found = tree(part).xpath(".//p:sp[p:nvSpPr/p:cNvPr[@id=$sid]]/p:txBody",
                                         namespaces=NS, sid=str(shape_id))
            if len(found) != 1:
                raise ValueError("Target must be one editable text body")
            protected = op.get("protect", [])
            check_protected_text(found[0], protected)
            replace_span(found[0], op["old"], op["new"])
            if target=="table_cell" and alignment:
                check_saved_value(visible_text(found[0]),alignment)
            if protected:
                protected_targets.append((found[0],protected))
            diff.append({**op, "native_slide_id": slide["slide_id"], "output_page": order.index(pn)+1, "part": part})
        for body, spans in protected_targets:
            check_protected_text(body, spans)
        if order != base_pages:
            entries = tree("ppt/presentation.xml").find(SLIDE_ID_LIST)
            nodes = list(entries)
            for no in order:
                entries.append(nodes[no-1])
        with tempfile.NamedTemporaryFile(dir=out, suffix=".pptx", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            with ZipFile(tmp_path, "w") as target:
                for info in original.infolist():
                    data = changed_bytes.get(info.filename) or (ET.tostring(changed_trees[info.filename], xml_declaration=True, encoding="UTF-8",
                                        standalone=True) if info.filename in changed_trees else original.read(info))
                    target.writestr(copy(info), data)
            with ZipFile(tmp_path) as saved:
                if (saved.testzip() or set(saved.namelist()) != set(original.namelist()) or
                        any(original.read(n) != saved.read(n) for n in original.namelist() if n not in changed_trees and n not in changed_bytes)):
                    raise ValueError("An untargeted package part changed")
            if [s["slide_id"] for s in inventory(tmp_path)] != [slides[i-1]["slide_id"] for i in order]:
                raise ValueError("Saved page order failed readback")
            os.replace(tmp_path, dest)
            from chart_revision import verify_saved
            verify_saved(dest, diff, Path(case_path).parent)
        finally:
            tmp_path.unlink(missing_ok=True)
    pages = {p["page"]:p for p in mapped}
    content = []
    for output_no, source_no in enumerate(order, 1):
        page = pages[source_no]
        checks = check_evidence(page["evidence"], Path(case_path).parent)
        content.append({**page, "output_page":output_no, "source_page":source_no, "evidence_checks":checks})
    audit = {"source_sha256":digest, "output_sha256":sha(dest.read_bytes()),
             "source_pages_in_output_order":order, "order_reason":plan.get("order_reason"),
             "edits":diff, "changed_parts":sorted(set(changed_trees)|set(changed_bytes)), "untargeted_parts_byte_identical":True,
             "rollback":"Open the original starting deck identified by source_sha256."}
    write_json(out/"diff.json", audit)
    write_json(out/"content_map.json", content)
    return content, audit

