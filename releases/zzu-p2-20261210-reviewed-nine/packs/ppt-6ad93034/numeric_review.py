"""Check quantitative slide text against the PDF page already extracted by the review workflow."""
import re
import unicodedata
from pptx.enum.shapes import MSO_SHAPE_TYPE


# Includes SI prefixes, common derived units and percent. Keep case significant.
UNIT = r"(?:[%‰]|°[CF]|(?:da|[unµμmcdhkMGp])?(?:mol|Hz|Pa|J|W|V|A|N|s|m|g|L|l|K)(?:[23²³])?|min|h|小时|分钟|毫秒|秒|厘米|毫米|千克|摄氏度)"
NUMBER = r"(?<![A-Za-z0-9_.])[+−-]?(?:\d+(?:[.,]\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
QUANTITY = re.compile(NUMBER+r"\s*"+UNIT+r"(?![a-zA-Z])")


def normalized(text):
    return unicodedata.normalize("NFKC",text).replace("\u00ad","").replace("−","-")


def fragments(shapes,top_level=True):
    """Return quantitative native paragraphs with local labels in their reading order."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from fragments(shape.shapes,False)
        elif shape.has_text_frame:
            previous=""
            for i,paragraph in enumerate(shape.text_frame.paragraphs):
                text=paragraph.text.strip()
                if QUANTITY.search(normalized(text)):
                    standalone=QUANTITY.fullmatch(normalized(text)) is not None
                    label=previous if standalone and not QUANTITY.search(normalized(previous)) else ""
                    bounds=(shape.left,shape.top,shape.width,shape.height) if top_level and not shape.rotation else None
                    yield bounds,{"shape_id":shape.shape_id,"kind":"paragraph","paragraph":i+1,
                           "text":(label+" "+text).strip(),
                           "association":"outside this text box requires visual review" if standalone and not label
                                         else "text within the same paragraph or text box"}
                previous=text


def occurs(needle,haystack):
    """Never accept the tail of another number as a standalone observed value."""
    value="".join(normalized(needle).split())
    if not value:
        return False
    pattern=r"\s*".join(re.escape(character) for character in value)
    if value[0].isdigit():
        pattern=r"(?<![0-9.+−-])"+pattern
    if value[-1].isdigit():
        pattern+=r"(?![0-9]|[.,][0-9])"
    elif re.search(UNIT+r"$",normalized(needle)):
        pattern+=r"(?![A-Za-z0-9/])"
    return re.search(pattern,haystack) is not None


def positioned_text(bounds, positioned, slide_size):
    pw,ph,words=positioned
    sw,sh=slide_size
    if abs((pw/ph)/(sw/sh)-1)>.015:
        return None
    left,top,w,h=bounds
    x0,y0=left*pw/sw,top*ph/sh
    x1,y1=(left+w)*pw/sw,(top+h)*ph/sh
    return " ".join(t for ax,ay,bx,by,t in words
                    if x0 <= (float(ax)+float(bx))/2 < x1 and y0 <= (float(ay)+float(by))/2 < y1)


def contrary_value(native, extracted):
    """Identify a different explicit quantity immediately following the same text label."""
    values=list(QUANTITY.finditer(normalized(native)))
    if len(values)!=1:
        return None
    q=values[0]
    prefix=normalized(native)[:q.start()].strip()
    if len(prefix)<3:
        return None
    pattern=r"\s*".join(re.escape(c) for c in "".join(prefix.split()))
    for label in re.finditer(pattern,extracted):
        remaining=extracted[label.end():].lstrip()
        candidate=QUANTITY.match(remaining)
        if candidate and normalized(candidate.group()).replace(" ","")!=q.group().replace(" ",""):
            return candidate.group()
    return None


def audit_numeric_page(slide, rendered_page, evidence, *, positioned=None, slide_size=None):
    """Raise for a rendering mismatch. Only call after checking each original citation."""
    rendered=normalized(rendered_page)
    quotes=[normalized(e.get("quote","")) for e in evidence if isinstance(e,dict)]
    checks=[]
    for bounds,item in fragments(slide.shapes):
        text=item["text"]
        local=positioned_text(bounds,positioned,slide_size) if positioned is not None and slide_size and bounds else None
        scope=rendered if local is None else normalized(local)
        item["pdf_scope"]="page reading order" if local is None else "native text box"
        if not occurs(text,scope):
            discrepancy=contrary_value(text,scope)
            if discrepancy:
                raise ValueError(f"Native shape {item['shape_id']}: PDF shows {discrepancy!r} with the label in {text!r}")
            raise ValueError(f"Native shape {item['shape_id']}: unable to verify {text!r} within {item['pdf_scope']}. "
                             "Inspect the export, text extraction and reading order before approval.")
        item["rendered"]="matched"
        item["source_support"]=("verbatim in cited excerpt" if any(occurs(text,q) for q in quotes)
                                else "requires comparison with original")
        checks.append(item)
    return checks
