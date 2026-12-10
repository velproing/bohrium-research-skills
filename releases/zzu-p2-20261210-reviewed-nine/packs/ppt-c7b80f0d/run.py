"""Build a source-bound academic talk from an agent-reviewed paper plan."""
import argparse
from io import BytesIO
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata
from deck_io import (add_page, canvas_from_template, check_deck, external, locator,
                     number, picture, process, read, sha, slot, template_index, write)
from quantities import audit_numbers, enclosing_context
from narrative import prepare_plan


def pdf_pages(source):
    if shutil.which("pdftotext"):
        raw = external(["pdftotext","-layout","-enc","UTF-8",str(source),"-"])
        blocks = raw.decode("utf8").split("\f")
        return blocks[:-1] if blocks and not blocks[-1].strip() else blocks
    try:
        from pypdf import PdfReader
        return [p.extract_text() or "" for p in PdfReader(source).pages]
    except ImportError:
        from pymupdf import open as open_pdf
        with open_pdf(source) as pdf:
            return [page.get_text() for page in pdf]


def normalize(s):
    return " ".join(unicodedata.normalize("NFC",s).split())


def citation(entry,pages):
    page=number(entry["page"],"PDF page")
    quote=normalize(entry["quote"])
    if page>len(pages) or not quote or quote not in normalize(pages[page-1]):
        raise ValueError(f"Source quotation not found on physical PDF page {page}; inspect OCR or page index")
    ref = {"page":page,"locator":entry.get("locator"),"quote":entry["quote"],
           "source_contexts":enclosing_context(normalize(pages[page-1]),quote)}
    if "group" in entry:
        if not isinstance(entry["group"],str) or not entry["group"].strip():
            raise ValueError("Group labels must be nonempty strings from the original excerpt")
        ref["group"] = entry["group"].strip()
    return ref


def crop(source,page,box):
    """Normalized coordinates use visible page extent and top-left origin, after rotation."""
    from PIL import Image
    if len(box)!=4 or not (0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1):
        raise ValueError("Expected x0,y0,x1,y1 inside [0,1]")
    if shutil.which("pdftoppm"):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/"page"
            external(["pdftoppm","-png","-singlefile","-cropbox","-f",str(page),"-l",str(page),
                      "-r","150",str(source),str(base)])
            with Image.open(base.with_suffix(".png")) as im:
                return crop_bitmap(im,box)
    import pymupdf
    with pymupdf.open(source) as pdf:
        bitmap=pdf[page-1].get_pixmap(dpi=150,alpha=False)
        with Image.open(BytesIO(bitmap.tobytes("png"))) as im:
            return crop_bitmap(im,box)


def crop_bitmap(image,box):
    px=[round(value*(image.width if i%2==0 else image.height)) for i,value in enumerate(box)]
    clipped=image.crop(px); out=BytesIO(); clipped.save(out,format="PNG")
    return out.getvalue(),clipped.size


def index_paper(source, target):
    markers=re.compile(r"(?:Fig(?:ure)?\.?|Tab(?:le)?\.?|图|表)\s*[A-Z]?\d+(?:[a-zA-Z])?",re.I)
    pages=pdf_pages(source)
    write(target,{"source":Path(source).name,"sha256":sha(source),
                  "pages":[{"page":i,"text":text,"candidate_references":sorted(set(markers.findall(text))),
                            "needs_image_review":not text.strip()} for i,text in enumerate(pages,1)]})


def build(stage, case, args):
    base=Path(args.case).parent
    spec=read(args.plan)
    source=locator(base,spec["paper"]); template=locator(base,spec["template"])
    paper_root = base.resolve()
    documents = {}

    def cited(entry):
        path = locator(base, entry.get("source", spec["paper"])).resolve()
        if path == source.resolve() and not path.is_relative_to(paper_root):
            label = path.name  # The SHA identifies the source without exposing host paths.
        else:
            if not path.is_relative_to(paper_root):
                raise ValueError("Additional source must be inside the case input directory")
            label = path.relative_to(paper_root).as_posix()
        if path not in documents:
            documents[path] = (pdf_pages(path), sha(path))
        page_text, digest = documents[path]
        try:
            evidence = citation(entry, page_text)
        except ValueError as exc:
            raise ValueError(f"{label}: {exc}") from exc
        return {**evidence, "source":label, "source_sha256":digest}, path

    prs=canvas_from_template(template)
    write(stage/"layout_map.json",template_index(prs))
    agenda,narrative=prepare_plan(spec,cited)
    if not agenda or len(agenda)!=number(spec["slide_count"],"slide_count"):
        raise ValueError("Plan count differs from requested count")
    expected=[]; layout_ids=[]; ledger=[]; total=0
    for i, item in enumerate(agenda,1):
        role=item["role"]; title=item["claim"]; bullets=item.get("points",[])
        if not title.strip() or not role.strip() or not isinstance(bullets,list):
            raise ValueError(f"Slide {i}: claim, role and a list of points required")
        notes=item["notes"].strip()
        if not notes or normalize(notes) in {normalize(title),normalize(" ".join(bullets))}:
            raise ValueError(f"Slide {i}: add substantive speaker notes")
        evidence=[cited(e)[0] for e in item["evidence"]]
        if not evidence:
            raise ValueError(f"Slide {i} lacks a physical source location")
        numeric_checks = audit_numbers(title, bullets, evidence, i, item.get("derived_review",[]))
        slide=add_page(prs,item); used=set()
        def take(key):
            idx=int(item[key])
            if idx in used: raise ValueError(f"Slide {i}: placeholder {idx} used twice")
            used.add(idx)
            return slot(slide,idx)
        take("title_idx").text=title
        if bullets:
            take("body_idx").text="\n".join(bullets)
        fig=item.get("figure")
        asset=None
        if fig:
            ref, figure_file = cited(fig)
            if not fig.get("locator") or normalize(fig["locator"]) not in normalize(fig["quote"]):
                raise ValueError(f"Slide {i}: crop requires a source figure/table label actually occurring in the caption quote")
            image,size=crop(figure_file,ref["page"],fig["box"])
            frame=take("figure_idx")
            sid=picture(slide,frame,image,size)
            caption=take("caption_idx")
            caption.text=fig["locator"]+" · "+ref["source"]+" · p. "+str(ref["page"])
            asset={**ref,"box":fig["box"],"image_pixels":size,"shape_id":sid,"caption":caption.text}
        seconds=number(item["seconds"],"slide seconds"); total+=seconds
        all_refs = evidence + ([asset] if asset else [])
        refs="; ".join(dict.fromkeys(f"{e['source']}, p. {e['page']}"+(f", {e['locator']}" if e["locator"] else "") for e in all_refs))
        notes=notes+"\n\nSources: "+refs
        slide.notes_slide.notes_text_frame.text=notes; expected.append(notes)
        layout_ids.append(str(slide.slide_layout.part.partname))
        ledger.append({"slide":i,"role":role,"claim":title,"points":bullets,"seconds":seconds,
                       "source":source.name,"sources":list(dict.fromkeys(e["source"] for e in all_refs)),
                       "evidence":evidence,"numeric_checks":numeric_checks,
                       "figure":asset,"speaker_notes":notes,"layout":layout_ids[-1]})
    if "time_limit_seconds" in spec and total>number(spec["time_limit_seconds"],"time limit"):
        raise ValueError(f"Scheduled {total} seconds exceeds audience time budget")
    deck=stage/"presentation.pptx"; prs.save(deck)
    audit=check_deck(deck,template,expected,layout_ids)
    from pptx import Presentation
    reread=Presentation(deck)
    for i, item in enumerate(agenda):
        if slot(reread.slides[i],item["title_idx"]).text!=ledger[i]["claim"]:
            raise ValueError("Claim did not survive PPTX save")
    audit.update(source_sha256=sha(source),template_sha256=sha(template),planned_seconds=total,narrative=narrative)
    write(stage/"narrative_audit.json",narrative)
    write(stage/"claim_source.json",ledger)
    write(stage/"slide_audit.json",audit)
    return deck,ledger,audit


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    index=sub.add_parser("index"); index.add_argument("paper"); index.add_argument("out")
    inspect=sub.add_parser("layouts"); inspect.add_argument("template"); inspect.add_argument("out")
    make=sub.add_parser("build"); make.add_argument("--case",required=True); make.add_argument("--plan",required=True); make.add_argument("--out",required=True)
    args=p.parse_args()
    if args.command=="index":
        index_paper(args.paper,args.out)
    elif args.command=="layouts":
        from pptx import Presentation
        write(args.out,template_index(Presentation(args.template)))
    else:
        return process(Path(args.case),Path(args.out),lambda stage,case: build(stage,case,args))

if __name__=="__main__":
    raise SystemExit(main())
