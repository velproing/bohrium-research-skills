"""Patch a PPTX package by stable slide/shape identity and audit the saved bytes."""
import hashlib
from copy import copy
import json
import os
import tempfile
from pathlib import Path
from zipfile import ZipFile

from lxml import etree as ET
from pptx import Presentation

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
    deck = Presentation(source)
    return [
        {
            "page": i, "slide_id": slide.slide_id, "part": str(slide.part.partname)[1:],
            "layout": slide.slide_layout.name,
            "title": slide.shapes.title.text if slide.shapes.title is not None else "",
            "shapes": [{"id": s.shape_id, "name": s.name, "text": s.text}
                       for s in slide.shapes if s.has_text_frame],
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
        off = b
        if a < end and b > start:
            run.text = (value[:start-a] + new if a <= start else "") + (value[end-a:] if b > end else "")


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
    diff = []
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
            notes = op.get("target", "shape") == "notes"
            if op.get("target", "shape") not in ("notes", "shape"):
                raise ValueError("Target must be shape or notes")
            part = slide["notes_part"] if notes else slide["part"]
            if not part:
                raise ValueError("No editable source notes part on this slide")
            if notes:
                found = tree(part).xpath(".//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='body']]/p:txBody", namespaces=NS)
            else:
                shape_id = op["shape_id"]
                if type(shape_id) is not int or shape_id < 1:
                    raise ValueError("Invalid native shape_id")
                found = tree(part).xpath(".//p:sp[p:nvSpPr/p:cNvPr[@id=$sid]]/p:txBody",
                                         namespaces=NS, sid=str(shape_id))
            if len(found) != 1:
                raise ValueError("Target must be one editable text body")
            replace_span(found[0], op["old"], op["new"])
            diff.append({**op, "native_slide_id": slide["slide_id"], "output_page": order.index(pn)+1, "part": part})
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
                    data = (ET.tostring(changed_trees[info.filename], xml_declaration=True, encoding="UTF-8",
                                        standalone=True) if info.filename in changed_trees else original.read(info))
                    target.writestr(copy(info), data)
            with ZipFile(tmp_path) as saved:
                if (saved.testzip() or set(saved.namelist()) != set(original.namelist()) or
                        any(original.read(n) != saved.read(n) for n in original.namelist() if n not in changed_trees)):
                    raise ValueError("An untargeted package part changed")
            if [s["slide_id"] for s in inventory(tmp_path)] != [slides[i-1]["slide_id"] for i in order]:
                raise ValueError("Saved page order failed readback")
            os.replace(tmp_path, dest)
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
             "edits":diff, "changed_parts":sorted(changed_trees), "untargeted_parts_byte_identical":True,
             "rollback":"Open the original starting deck identified by source_sha256."}
    write_json(out/"diff.json", audit)
    write_json(out/"content_map.json", content)
    return content, audit

