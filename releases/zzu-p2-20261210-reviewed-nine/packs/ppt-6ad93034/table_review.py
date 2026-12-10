"""Reconcile corrected numerical cells with their source and their actual positions on the PDF."""
import re
import shutil
import subprocess
import unicodedata
from xml.etree import ElementTree

from cell_evidence import check_saved_value, check_table_binding
from quality import check_evidence


def positioned_pages(path):
    """Page sizes and words in top-left, display coordinates."""
    exe = shutil.which("pdftotext")
    if exe:
        proc = subprocess.run([exe,"-bbox","-enc","UTF-8",str(path),"-"],capture_output=True,timeout=120)
        if proc.returncode == 0:
            pages = []
            for page in ElementTree.fromstring(proc.stdout).findall(".//{*}page"):
                words = [(w.get("xMin"),w.get("yMin"),w.get("xMax"),w.get("yMax"),w.text or "")
                         for w in page.findall(".//{*}word")]
                pages.append((float(page.get("width")),float(page.get("height")),words))
            return pages
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("Edited numerical tables need positioned PDF text. Install Poppler or PyMuPDF.") from exc
    with pymupdf.open(path) as doc:
        pages = []
        for page in doc:
            words=[]
            for x0,y0,x1,y1,word,*_ in page.get_text("words",sort=True):
                rect=pymupdf.Rect(x0,y0,x1,y1)*page.rotation_matrix
                words.append((rect.x0,rect.y0,rect.x1,rect.y1,word))
            pages.append((page.rect.width,page.rect.height,words))
        return pages


def pdf_cell(shape, deck, page, row, column):
    width,height,words=page
    if abs(width/height/(deck.slide_width/deck.slide_height)-1)>.015:
        raise ValueError("PDF page aspect differs from the presentation; export slides without handout margins")
    table=shape.table
    col_width=[c.width for c in table.columns]
    row_height=[r.height for r in table.rows]
    # Use displayed shape size for editors that retain stale grid sums after resizing.
    dx,dy=shape.width/sum(col_width),shape.height/sum(row_height)
    x=(shape.left+dx*sum(col_width[:column]))*width/deck.slide_width
    y=(shape.top+dy*sum(row_height[:row]))*height/deck.slide_height
    right=x+dx*col_width[column]*width/deck.slide_width
    bottom=y+dy*row_height[row]*height/deck.slide_height
    return " ".join(t for x0,y0,x1,y1,t in words
                    if x <= (float(x0)+float(x1))/2 < right and y <= (float(y0)+float(y1))/2 < bottom)


def label(text):
    return "".join(unicodedata.normalize("NFC",text).split())


def review_table_edits(deck, pdf, edits, root, positioned=None):
    targets={}
    for op in edits:
        if op.get("target")=="table_cell" and re.search(r"\d",op["new"]+op["old"]):
            key=(op["output_page"],op["shape_id"],op["row"],op["column"])
            targets[key]=op
    if not targets:
        return []
    rendered=positioned if positioned is not None else positioned_pages(pdf)
    checks=[]
    for (p,s,r,c),op in targets.items():
        slide=deck.slides[p-1]
        loc=f"Slide {p}, table {s}, row {r}, column {c}"
        shape=next((s0 for s0 in slide.shapes if s0.shape_id==s),None)
        if not shape or not shape.has_table or slide.slide_id!=op["native_slide_id"]:
            raise ValueError(loc+": original slide/table identity changed")
        if shape.rotation or shape._element.xpath("./p:xfrm[@flipH='1' or @flipV='1' or @flipH='true' or @flipV='true']"):
            raise ValueError(loc+": rotated or flipped tables require native inspection")
        cells=[[cell.text for cell in row.cells] for row in shape.table.rows]
        evidence=check_evidence([op["evidence"]],root,include_context=True)[0]
        if evidence["result"]!="pass":
            raise ValueError(loc+": the source citation for the edited cell is no longer supported")
        try:
            binding=check_table_binding(cells,op,evidence,root)
            if not binding:
                raise ValueError("Missing numerical cell binding")
            check_saved_value(cells[r-1][c-1],binding)
            group=pdf_cell(shape,deck,rendered[p-1],r-1,0)
            header=pdf_cell(shape,deck,rendered[p-1],0,c-1)
            value=pdf_cell(shape,deck,rendered[p-1],r-1,c-1)
            if label(group)!=label(cells[r-1][0]) or label(header)!=label(cells[0][c-1]):
                raise ValueError("Rendered group label or column header differs at its original position")
            check_saved_value(value,binding)
            if label(value)!=label(cells[r-1][c-1]):
                raise ValueError("Displayed precision, unit or footnote differs from the saved table cell")
        except ValueError as exc:
            raise ValueError(f"{loc}: {exc}") from exc
        checks.append({"slide":p,"shape":s,"row":r,"column":c,"group":group,"header":header,
                       "rendered_value":value,"source_file":op["evidence"]["file"],"result":"pass"})
    return checks
