"""Transfer a starting deck into an actual target master, accounting for every shape."""
import argparse
from io import BytesIO
from pathlib import Path
from deck_io import (add_page, canvas_from_template, check_deck, locator, picture, process,
                     read, rows_of_notes, sha, slot, template_index, write)
from text_fit import text_checks
from scientific_text import copy_runs, text_stream
from native_chart import chart_state, copy_chart
from regions import allocate, finish_region


def kind(s):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    if s.has_table:
        return "table"
    if s.has_chart:
        return "chart"
    if s.shape_type==MSO_SHAPE_TYPE.PICTURE or hasattr(s,"image"):
        return "picture"
    if s.has_text_frame:
        return "text" if s.text.strip() else "empty_or_decorative"
    return "other"


def matrix(table):
    return [[c.text for c in row.cells] for row in table.rows]


def inventory(source):
    from pptx import Presentation
    prs=Presentation(source)
    return [{"page":n,"layout":s.slide_layout.name,"speaker_notes":rows_of_notes(s),
             "shapes":[{"id":h.shape_id,"name":h.name,"kind":kind(h),
                        "text":h.text if h.has_text_frame else None,
                        "cells":matrix(h.table) if h.has_table else None}
                       for h in s.shapes]} for n,s in enumerate(prs.slides,1)]


def picture_state(shape):
    return {"image_sha1": shape.image.sha1,
            "crop": [getattr(shape, "crop_"+side) for side in ("left","right","top","bottom")]}


def transfer(src, slide, ph):
    from PIL import Image
    k=kind(src)
    if k=="text":
        if not ph.has_text_frame: raise ValueError("Mapped layout placeholder does not accept text")
        return ph,copy_runs(src,ph)
    if k=="picture":
        if src.rotation or src._element.xpath("./p:spPr/a:xfrm[@flipH='1' or @flipV='1' or @flipH='true' or @flipV='true']"):
            raise ValueError("Rotated or flipped images require native transfer")
        geometry=src._element.xpath("./p:spPr/a:prstGeom")
        if geometry and geometry[0].get("prst") != "rect":
            raise ValueError("Nonrectangular picture masks require native transfer")
        state=picture_state(src)
        left,right,top,bottom=state["crop"]
        if min(state["crop"])<0 or left+right>=1 or top+bottom>=1:
            raise ValueError("Unsupported crop or empty visible area; inspect the source picture")
        blob=src.image.blob
        with Image.open(BytesIO(blob)) as image:
            visible_size=(image.width*(1-left-right),image.height*(1-top-bottom))
            sid=picture(slide,ph,blob,visible_size)
        target=next(h for h in slide.shapes if h.shape_id==sid)
        target.crop_left,target.crop_right,target.crop_top,target.crop_bottom=state["crop"]
        return target,state
    if k=="table":
        if any(c.is_spanned or c.is_merge_origin for row in src.table.rows for c in row.cells):
            raise ValueError("Merged source cells require a native transfer")
        cells=matrix(src.table)
        target=slide.shapes.add_table(len(cells),len(cells[0]),ph.left,ph.top,ph.width,ph.height)
        for i,row in enumerate(cells):
            for j,value in enumerate(row):
                target.table.cell(i,j).text=value
        return target,cells
    if k=="chart":
        return copy_chart(src,slide,ph)
    raise ValueError(f"Unsupported shape type {k}; add a documented manual disposition or transfer using a native editor")


def persisted(shape, typ):
    if typ=="text": return text_stream(shape)
    if typ=="picture": return picture_state(shape)
    if typ=="table": return matrix(shape.table)
    if typ=="chart": return chart_state(shape)


def build(stage,case,args):
    from pptx import Presentation
    plan=read(args.plan);base=Path(args.case).parent
    source=locator(base,plan["source"]); template=locator(base,plan["template"])
    old=Presentation(source); new=canvas_from_template(template)
    pages=plan["slides"]
    if [p.get("source_slide") for p in pages]!=list(range(1,len(old.slides)+1)) or not pages:
        raise ValueError("Plan must account for every starting slide exactly once in source order")
    changes=[]; notes=[]; layouts=[];exceptions=[]
    for n,(p,s) in enumerate(zip(pages,old.slides),1):
        if not isinstance(p.get("evidence"),list) or not p["evidence"]:
            raise ValueError(f"Slide {n}: supply at least one source locator from the actual material")
        dest=add_page(new,p)
        objects={h.shape_id:h for h in s.shapes}
        mappings=p["assign"];ids=[it["shape"] for it in mappings]
        if len(ids)!=len(set(ids)) or set(ids)!=set(objects):
            raise ValueError(f"Slide {n} mapping must cover every source shape ID exactly once")
        active=[item for item in mappings if "skip" not in item]
        targets=iter(allocate(dest,p,active));adjustments=[]
        for item in mappings:
            shape=objects[item["shape"]]
            record={"source_slide":n,"source_shape":shape.shape_id,"kind":kind(shape)}
            if "skip" in item:
                if not str(item["skip"]).strip(): raise ValueError("Skipping requires a reason")
                record.update(status="omitted",reason=item["skip"])
                if kind(shape)!="empty_or_decorative":
                    exceptions.append(f"Slide {n}: source shape {shape.shape_id} omitted: {item['skip']}")
            else:
                idx=item["idx"]
                target,region=next(targets)
                actual,expected=transfer(shape,dest,target)
                finish_region(target,actual,item)
                record.update(status="mapped",target_shape=actual.shape_id,target_slot=idx,
                              region=region,cell=item.get("cell"),expected=expected)
                if record["kind"]=="chart" and expected["embedded_workbooks"]==0:
                    exceptions.append(f"Slide {n}: chart has no embedded workbook; verify data editability against the task")
            adjustments.append(record)
        original_notes=rows_of_notes(s)
        if original_notes: dest.notes_slide.notes_text_frame.text=original_notes
        notes.append(original_notes);layouts.append(str(dest.slide_layout.part.partname))
        changes.append({"slide":n,"layout":layouts[-1],"source":source.name,
                        "source_layout":s.slide_layout.name,"title":s.shapes.title.text if s.shapes.title else "",
                        "evidence":p.get("evidence",[]),"changes":adjustments})
    deck=stage/"presentation.pptx";new.save(deck)
    audit=check_deck(deck,template,notes,layouts)
    after=Presentation(deck)
    for slide,rec in zip(after.slides,changes):
        found={s.shape_id:s for s in slide.shapes}
        for item in rec["changes"]:
            if item["status"]=="mapped" and persisted(found[item["target_shape"]],item["kind"])!=item["expected"]:
                raise ValueError(f"Slide {rec['slide']}: source value changed on save")
    audit["issues"].extend(exceptions)
    metrics=text_checks(after)
    for metric in metrics:
        if metric.get("result")=="fail":
            audit["issues"].append(f"Slide {metric.get('slide')}: shape {metric.get('shape')} needs layout review")
    audit.update(source_sha256=sha(source),template_sha256=sha(template),text_metrics=metrics)
    write(stage/"layout_map.json",template_index(new))
    write(stage/"transfer_map.json",changes)
    write(stage/"slide_audit.json",audit)
    return deck,changes,audit


def main():
    p=argparse.ArgumentParser();subs=p.add_subparsers(dest="mode",required=True)
    index=subs.add_parser("inspect");index.add_argument("source");index.add_argument("template");index.add_argument("out")
    make=subs.add_parser("adapt"); make.add_argument("--case",required=True); make.add_argument("--plan",required=True);make.add_argument("--out",required=True)
    compose=subs.add_parser("compose",help="Fill real template slots directly from an original PDF and its figures")
    for flag in ("--case","--plan","--out"):
        compose.add_argument(flag,required=True)
    args=p.parse_args()
    if args.mode=="inspect":
        from pptx import Presentation
        write(args.out,{"source":inventory(args.source),"target":template_index(Presentation(args.template))})
    elif args.mode=="compose":
        from paper_layout import build_from_paper
        return process(Path(args.case),Path(args.out),lambda stage,case: build_from_paper(stage,case,args))
    else:
        return process(Path(args.case),Path(args.out),lambda stage,case: build(stage,case,args))

if __name__=="__main__":
    raise SystemExit(main())
