"""Transfer a starting deck into an actual target master, accounting for every shape."""
import argparse
from io import BytesIO
from pathlib import Path
from deck_io import (add_page, canvas_from_template, check_deck, locator, picture, process,
                     read, rows_of_notes, sha, slot, template_index, write)
from text_fit import text_checks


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


def meaningful_runs(shape):
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            props = r._r.rPr
            if props is None: continue
            # Theme typography changes, but links and scientific superscript must be retained manually.
            if props.get("baseline") or any(el.tag.split("}")[-1].startswith("hlink") for el in props):
                return True
    return False


def transfer(src, slide, ph):
    from pptx.chart.data import CategoryChartData
    from PIL import Image
    k=kind(src)
    if k=="text":
        if not ph.has_text_frame: raise ValueError("Mapped layout placeholder does not accept text")
        if meaningful_runs(src):
            raise ValueError("Source contains a hyperlink or super/subscript; preserve it with a native editor")
        ph.text=src.text
        for old,new in zip(src.text_frame.paragraphs,ph.text_frame.paragraphs):
            new.level=old.level
        return ph,src.text
    if k=="picture":
        if src.rotation or any(float(getattr(src,name,0)) for name in ("crop_left","crop_top","crop_right","crop_bottom")):
            raise ValueError("Source picture is rotated/cropped; preserve visible geometry with a native editor")
        blob=src.image.blob
        with Image.open(BytesIO(blob)) as image:
            sid=picture(slide,ph,blob,image.size)
        return next(h for h in slide.shapes if h.shape_id==sid),src.image.sha1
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
        chart=src.chart
        if len(chart.plots)!=1 or not str(chart.chart_type).startswith(("COLUMN_CLUSTERED","BAR_CLUSTERED","LINE ","LINE_MARKERS")):
            raise ValueError("Only ordinary single-plot categorical line and clustered bar charts can be reconstructed by this helper")
        if any(chart._chartSpace.xpath(".//c:"+tag) for tag in ["errBars","trendline","dLbls","logBase","multiLvlStrRef","dateAx"]):
            raise ValueError("Chart uses statistical annotations or non-default axes; use native editing")
        labels=[category.label for category in chart.plots[0].categories]
        data=CategoryChartData();data.categories=labels
        series=[]
        for s in chart.series:
            vals=list(s.values);data.add_series(s.name,vals);series.append([s.name,vals])
        target=slide.shapes.add_chart(chart.chart_type,ph.left,ph.top,ph.width,ph.height,data)
        target.chart.has_legend=chart.has_legend
        for old,new in [(chart.category_axis,target.chart.category_axis),(chart.value_axis,target.chart.value_axis)]:
            for attr in ("minimum_scale","maximum_scale","major_unit"):
                if hasattr(old,attr) and getattr(old,attr) is not None:
                    setattr(new,attr,getattr(old,attr))
            if old.has_title:
                new.has_title=True;new.axis_title.text_frame.text=old.axis_title.text_frame.text
            if hasattr(old.tick_labels,"number_format") and old.tick_labels.number_format:
                new.tick_labels.number_format=old.tick_labels.number_format
        if chart.has_title:
            target.chart.has_title=True;target.chart.chart_title.text_frame.text=chart.chart_title.text_frame.text
        return target,{"categories":labels,"series":series}
    raise ValueError(f"Unsupported shape type {k}; add a documented manual disposition or transfer using a native editor")


def persisted(shape, typ):
    if typ=="text": return shape.text
    if typ=="picture": return shape.image.sha1
    if typ=="table": return matrix(shape.table)
    if typ=="chart":
        return {"categories":[x.label for x in shape.chart.plots[0].categories],
                "series":[[s.name,list(s.values)] for s in shape.chart.series]}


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
        seen=set();adjustments=[]
        for item in mappings:
            shape=objects[item["shape"]]
            record={"source_slide":n,"source_shape":shape.shape_id,"kind":kind(shape)}
            if "skip" in item:
                if not str(item["skip"]).strip(): raise ValueError("Skipping requires a reason")
                record.update(status="omitted",reason=item["skip"])
                if kind(shape)!="empty_or_decorative":
                    exceptions.append(f"Slide {n}: source shape {shape.shape_id} omitted: {item['skip']}")
            else:
                idx=int(item["idx"])
                if idx in seen: raise ValueError(f"Slide {n}: target slot {idx} used twice")
                seen.add(idx)
                actual,expected=transfer(shape,dest,slot(dest,idx))
                record.update(status="mapped",target_shape=actual.shape_id,target_slot=idx,expected=expected)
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
    args=p.parse_args()
    if args.mode=="inspect":
        from pptx import Presentation
        write(args.out,{"source":inventory(args.source),"target":template_index(Presentation(args.template))})
    else:
        return process(Path(args.case),Path(args.out),lambda stage,case: build(stage,case,args))

if __name__=="__main__":
    raise SystemExit(main())
