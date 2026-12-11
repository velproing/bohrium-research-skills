"""Allocate multiple editable objects inside actual template placeholders.

Geometry checks do not replace rendering. Regions are fractions x,y,w,h of the
template placeholder; named cells implement a small reusable panel layout.
"""
from copy import deepcopy
import math
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from pptx.util import Pt
from deck_io import slot


def cells(container):
    gap=container.get("gap", .04)
    caption=container.get("caption_height", .19)
    legend=container.get("legend_height", .10)
    if not all(type(v) in (int,float) and math.isfinite(v) for v in (gap,caption,legend)):
        raise ValueError("Container dimensions must be finite numbers")
    if not (0<=gap<=.12 and .08<=caption<=.35 and .05<=legend<=.25):
        raise ValueError("Container gap/caption/legend dimensions are outside supported bounds")
    if container.get("layout")!="two_panels":
        raise ValueError("Supported named container layout: two_panels; use explicit regions for others")
    w=(1-gap)/2; h=1-caption-legend-2*gap
    if h<.2: raise ValueError("Container leaves too little room for figures")
    return {"left_figure":[0,0,w,h],"right_figure":[w+gap,0,w,h],
            "left_caption":[0,h+gap,w,caption],"right_caption":[w+gap,h+gap,w,caption],
            "legend":[0,1-legend,1,legend]}


def inherited_style(ph, level):
    """Resolve target list typography before detaching a child from its placeholder."""
    chain=[ph]
    try:
        layout_ph=ph.part.slide_layout.placeholders.get(ph.placeholder_format.idx)
        if layout_ph is not None: chain.append(layout_ph)
    except (AttributeError,KeyError): pass
    props=OxmlElement("a:defRPr")
    style="titleStyle" if "TITLE" in str(ph.placeholder_format.type) else "bodyStyle"
    master=ph.part.slide_layout.slide_master
    candidates=master._element.xpath(f"./p:txStyles/p:{style}/a:lvl{level+1}pPr/a:defRPr")
    for shape in reversed(chain):
        candidates+=shape._element.xpath(f"./p:txBody/a:lstStyle/a:lvl{level+1}pPr/a:defRPr")
        candidates+=shape._element.xpath("./p:txBody/a:p/a:pPr/a:defRPr")[:1]
    for element in candidates:
        props.attrib.update(element.attrib)
        for child in element:
            old=props.find(child.tag)
            if old is not None:props.remove(old)
            props.append(deepcopy(child))
    return props


def child_box(slide, ph, region, label):
    x,y,w,h=region
    shape=slide.shapes.add_textbox(round(ph.left+x*ph.width),round(ph.top+y*ph.height),
                                 round(w*ph.width),round(h*ph.height))
    shape.name=label
    tf=shape.text_frame
    # Preserve template text-body options, then materialize inherited typography.
    old=tf._txBody.bodyPr
    body=deepcopy(ph.text_frame._txBody.bodyPr)
    tf._txBody.replace(old,body)
    lst=tf._txBody.find(qn("a:lstStyle"))
    for child in list(lst):lst.remove(child)
    for level in range(9):
        p=OxmlElement(f"a:lvl{level+1}pPr");p.append(inherited_style(ph,level));lst.append(p)
    tf.word_wrap=True
    return shape


def allocate(slide, page, items):
    containers=page.get("containers",[])
    if len({c["idx"] for c in containers})!=len(containers):raise ValueError("Duplicate container index")
    layouts={c["idx"]:cells(c) for c in containers}
    boxes=[];by_slot={}
    for ordinal,item in enumerate(items):
        idx=item.get("idx")
        if "box" in item:
            # Explicit fallback for a real blank/custom layout with no usable slot.
            # The slide still inherits the selected master; no source master is copied.
            box=item["box"]
            if not isinstance(box,list) or len(box)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in box):
                raise ValueError("box must contain four finite canvas fractions x,y,w,h")
            x,y,w,h=box
            if x<0 or y<0 or w<=0 or h<=0 or x+w>1.0000001 or y+h>1.0000001:
                raise ValueError("Fallback box lies outside the slide")
            if "region" in item or "cell" in item:
                raise ValueError("Use a canvas box or a placeholder region, not both")
            prs=slide.part.package.presentation_part.presentation
            ph=slide.shapes.add_textbox(round(x*prs.slide_width),round(y*prs.slide_height),
                                       round(w*prs.slide_width),round(h*prs.slide_height))
            ph.name="Template fallback region "+str(ordinal+1)
            ph.text_frame.word_wrap=True
            style="titleStyle" if item.get("role")=="title" else "bodyStyle"
            master=slide.slide_layout.slide_master
            source_style=master._element.xpath(f"./p:txStyles/p:{style}")
            if source_style:
                lst=ph.text_frame._txBody.find(qn("a:lstStyle"))
                for node in source_style[0]:lst.append(deepcopy(node))
            idx="canvas-"+str(ordinal)
        else:
            if type(idx) is not int:raise ValueError("Use an integer idx or an explicit canvas box")
            ph=slot(slide,idx)
        if "cell" in item and "region" in item:raise ValueError("Choose a named cell or explicit region")
        region=item.get("region")
        if "cell" in item:
            if idx not in layouts or item["cell"] not in layouts[idx]:raise ValueError("Unknown container cell")
            region=layouts[idx][item["cell"]]
        if region is not None:
            if not isinstance(region,list) or len(region)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in region):
                raise ValueError("Region must be four finite fractions x,y,w,h")
            x,y,w,h=region
            if x<0 or y<0 or w<=0 or h<=0 or x+w>1.0000001 or y+h>1.0000001:
                raise ValueError("Region lies outside its template placeholder")
        font=item.get("font_pt")
        if font is not None and (type(font) not in (int,float) or not math.isfinite(font) or not 12<=font<=60 or font*2!=int(font*2)):
            raise ValueError("font_pt must be a whole or half point between 12 and 60")
        by_slot.setdefault(idx,[]).append(region)
        boxes.append((ph,region))
    for idx,regions in by_slot.items():
        if len(regions)>1 and any(r is None for r in regions):raise ValueError("Repeated placeholder needs explicit nonoverlapping regions or named cells")
        for i,a in enumerate(regions):
            if a is None:continue
            for b in regions[i+1:]:
                if min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0])>1e-7 and min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])>1e-7:
                    raise ValueError(f"Regions overlap in target placeholder {idx}")
    return [(child_box(slide,ph,r,"Content region "+str(i+1)) if r is not None else ph,r)
            for i,(ph,r) in enumerate(boxes)]


def finish_region(target, actual, item):
    if actual is not target:
        # An image/chart/table uses its box only as a geometry guide.
        if not target.is_placeholder:target._element.getparent().remove(target._element)
    if item.get("font_pt") is not None and actual.has_text_frame:
        for p in actual.text_frame.paragraphs:
            p.font.size=Pt(item["font_pt"])
            for r in p.runs:r.font.size=Pt(item["font_pt"])
