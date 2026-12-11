"""Fill a real template directly from verified paper excerpts and figure regions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
import math
from hashlib import sha256
import subprocess
from PIL import Image
from pptx import Presentation
from deck_io import add_page, canvas_from_template, check_deck, picture, sha, slot, template_index, write
from text_fit import text_checks
from regions import allocate, finish_region
from summary_text import check_text


def verify_excerpt(root, ref, readers):
    from pypdf import PdfReader
    file=(root/ref["file"]).resolve()
    file.relative_to(root.resolve())
    page=ref["page"]
    if type(page) is not int or page<1:
        raise ValueError("Paper page numbers start at one")
    if file not in readers:
        readers[file]=PdfReader(file)
    raw=readers[file].pages[page-1].extract_text() or ""
    quote=" ".join(ref["quote"].split())
    if not quote or quote not in " ".join(raw.split()):
        raise ValueError(f"Quoted evidence missing on {file.name}, page {page}; inspect the original or its OCR")
    return file,quote


def crop_figure(file, page, bounds):
    """Coordinates are fractions of the displayed, upright CropBox (left, top, right, bottom)."""
    x0,y0,x1,y1=bounds
    if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in bounds) or not (0<=x0<x1<=1 and 0<=y0<y1<=1):
        raise ValueError("Figure box must be inside the displayed paper page")
    with TemporaryDirectory() as tmp:
        prefix=Path(tmp)/"source"
        subprocess.run(["pdftoppm","-f",str(page),"-l",str(page),"-singlefile","-cropbox","-scale-to","2400",
                        "-png",str(file),str(prefix)],capture_output=True,check=True,timeout=60)
        with Image.open(prefix.with_suffix(".png")) as image:
            box=(int(x0*image.width),int(y0*image.height),math.ceil(x1*image.width),math.ceil(y1*image.height))
            crop=image.crop(box)
            buf=BytesIO()
            crop.save(buf,format="PNG")
            return buf.getvalue(),crop.size


def build_from_paper(stage, case, args):
    from deck_io import read
    root=Path(args.case).resolve().parent
    plan=read(args.plan)
    template=(root/plan["template"]).resolve()
    template.relative_to(root)
    prs=canvas_from_template(template)
    if not plan.get("slides"):
        raise ValueError("A paper plan must include at least one slide")
    records=[]; layouts=[]; notes=[]; readers={}
    for page_no, spec in enumerate(plan["slides"],1):
        slide=add_page(prs,spec)
        entries=[]
        if not spec.get("items"):
            raise ValueError(f"No sourced content on slide {page_no}")
        targets=allocate(slide,spec,spec["items"])
        for item,(target,region) in zip(spec["items"],targets):
            idx=item.get("idx")
            refs=item.get("sources") or [item["source"]]
            if not isinstance(refs,list) or not refs:raise ValueError("Each content item needs source passages")
            verified=[verify_excerpt(root,r,readers) for r in refs]
            file,quote=verified[0];ref=refs[0]
            evidence=[{"file":f.relative_to(root).as_posix(),"page":r["page"],"quote":q}
                      for r,(f,q) in zip(refs,verified)]
            entry={"target_slot":idx,"region":region,"cell":item.get("cell"),**evidence[0],"sources":evidence}
            if "crop" in item:
                blob,size=crop_figure(file,ref["page"],item["crop"])
                entry.update(kind="paper_figure",target_shape=picture(slide,target,blob,size),crop=item["crop"],
                             visible_pixels=list(size),image_sha256=sha256(blob).hexdigest())
                actual=next(s for s in slide.shapes if s.shape_id==entry["target_shape"])
                finish_region(target,actual,item)
            else:
                text,review=check_text(item,[q for _,q in verified])
                target.text=text
                finish_region(target,target,item)
                entry.update(kind="paper_text",target_shape=target.shape_id,text=text,wording_review=review)
            entries.append(entry)
        origins=list(dict.fromkeys(f"{s['file']}, p. {s['page']}" for r in entries for s in r["sources"]))
        note="\n".join([spec.get("notes",""),*origins]).strip()
        slide.notes_slide.notes_text_frame.text=note
        notes.append(note); layouts.append(str(slide.slide_layout.part.partname))
        records.append({"slide":page_no,"layout":layouts[-1],"changes":entries})
    deck=stage/"presentation.pptx"; prs.save(deck)
    audit=check_deck(deck,template,notes,layouts)
    stored=Presentation(deck)
    for slide,record in zip(stored.slides,records):
        shapes={shape.shape_id:shape for shape in slide.shapes}
        for entry in record["changes"]:
            shape=shapes[entry["target_shape"]]
            if entry["kind"]=="paper_text" and shape.text!=entry["text"]:
                raise ValueError("Saved text differs from the verified extract")
            if entry["kind"]=="paper_figure" and sha256(shape.image.blob).hexdigest()!=entry["image_sha256"]:
                raise ValueError("Saved paper figure differs from the traced crop")
    metrics=text_checks(stored)
    audit["issues"].extend(f"Slide {m.get('slide')}: text needs layout review" for m in metrics if m.get("result")=="fail")
    audit.update(text_metrics=metrics,template_sha256=sha(template),
                 paper_sha256={f.relative_to(root).as_posix():sha(f) for f in readers})
    write(stage/"layout_map.json",template_index(prs)); write(stage/"transfer_map.json",records)
    write(stage/"slide_audit.json",audit)
    return deck,records,audit
