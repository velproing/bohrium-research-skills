"""Copy selected UTF-8 CSV cells into a native table in a free template slot."""
import csv
import hashlib
import io
from pathlib import Path


def bind_table(page, base):
    spec = page.get("source_table")
    if spec is None:
        return page
    p = dict(page, evidence=list(page["evidence"]))
    slot = str(spec["slot"])
    if slot in p["placeholders"]:
        raise ValueError("Table slot already holds text")
    file = spec["file"]
    data = (Path(base)/file).read_bytes()
    text = data.decode("utf-8-sig")
    lines = text.splitlines()
    reader = csv.reader(io.StringIO(text,newline=""),strict=True)
    records = list(reader)
    if len(records)!=len(lines) or not records:
        raise ValueError("Use a CSV with one physical line per record and a header")
    header = records[0]
    cols, rows = spec["columns"],spec["lines"]
    if (not isinstance(cols,list) or not cols or len(set(cols))!=len(cols) or
            any(not c.strip() or header.count(c)!=1 for c in cols)):
        raise ValueError("Select unique literal CSV headers with their units")
    if (not isinstance(rows,list) or not rows or len(set(rows))!=len(rows) or
            any(type(i)!=int or i<2 or i>len(lines) for i in rows)):
        raise ValueError("Supply unique 1-based data line numbers, starting at line 2")
    values = []
    for n in [1]+rows:
        if len(records[n-1])!=len(header):
            raise ValueError(f"Ragged source line {n}")
        values.append([records[n-1][header.index(c)] for c in cols])
        ref = {"file":file,"locator":f"line {n}","quote":lines[n-1]}
        if ref not in p["evidence"]:
            p["evidence"].append(ref)
    p["_table"] = {"slot":int(slot),"file":file,"sha256":hashlib.sha256(data).hexdigest(),
                   "lines":[1]+rows,"columns_1_based":[header.index(c)+1 for c in cols],
                   "values":values}
    return p


def insert_table(slide, info):
    from pptx.util import Pt
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    slot = slide.placeholders[info["slot"]]
    if slot.has_text_frame and slot.text.strip():
        raise ValueError("Refusing to overwrite populated template text")
    cells = info["values"]
    height = min(slot.height,int(Pt(42))*len(cells))
    if height < Pt(26)*len(cells) or slot.width < Pt(50)*len(cells[0]):
        raise ValueError("Choose fewer cells or a larger native slot")
    shape = slide.shapes.add_table(len(cells),len(cells[0]),slot.left,
                                   slot.top,slot.width,height)
    shape.name = "Evidence " + info["file"] + " " + str(info["slot"])
    slot._element.getparent().remove(slot._element)
    for i,row in enumerate(cells):
        for j,value in enumerate(row):
            cell = shape.table.cell(i,j)
            cell.text = value
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for par in cell.text_frame.paragraphs:
                par.alignment = PP_ALIGN.CENTER
                par.font.size = Pt(16)
                par.font.bold = i==0
    return {"native_table":info, "shape_id":shape.shape_id}


def verify_table(slide, item):
    shape = next(s for s in slide.shapes if s.shape_id==item["shape_id"])
    actual = [[cell.text for cell in r.cells] for r in shape.table.rows]
    if actual!=item["native_table"]["values"]:
        raise ValueError("Saved table disagrees with the selected CSV cells")
