"""File, presentation, rendering and evidence-ledger utilities."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
from runtime_contract import fields


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")
    os.replace(tmp, path)


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()


def external(command, timeout=120):
    proc = subprocess.run(command, capture_output=True, timeout=timeout)
    if proc.returncode:
        raise ValueError(f"{Path(str(command[0])).name} failed ({proc.returncode}): " +
                         proc.stderr.decode("utf-8", "replace")[-350:])
    return proc.stdout


def number(value, label):
    if isinstance(value, bool) or int(value) != value or int(value) < 1:
        raise ValueError(f"{label} must be a positive integer")
    return int(value)


def locator(base, name):
    p = Path(name)
    return p if p.is_absolute() else base / p


def template_index(prs):
    return [{"master": m, "layout": i, "name": layout.name,
             "placeholders": [{"idx": ph.placeholder_format.idx, "name": ph.name,
                               "type": str(ph.placeholder_format.type),
                               "box_emu": [ph.left, ph.top, ph.width, ph.height]}
                              for ph in layout.placeholders]}
            for m, master in enumerate(prs.slide_masters) for i, layout in enumerate(master.slide_layouts)]


def canvas_from_template(template):
    from pptx import Presentation
    prs = Presentation(template)
    for slide_id in list(prs.slides._sldIdLst):
        prs.part.drop_rel(slide_id.rId)
        prs.slides._sldIdLst.remove(slide_id)
    return prs


def add_page(prs, page):
    master, layout = page.get("master", 0), page["layout"]
    if not all(type(i) is int and i >= 0 for i in (master, layout)):
        raise ValueError("Select nonnegative integer master and layout indices from the template index")
    return prs.slides.add_slide(prs.slide_masters[master].slide_layouts[layout])


def slot(slide, idx):
    ph = slide.placeholders[int(idx)]
    if ph.width <= 0 or ph.height <= 0:
        raise ValueError(f"Placeholder {idx} has no room")
    return ph


def picture(slide, ph, image, size):
    from io import BytesIO
    iw, ih = size
    scale = min(ph.width / iw, ph.height / ih)
    w, h = round(iw * scale), round(ih * scale)
    shape = slide.shapes.add_picture(BytesIO(image), ph.left + (ph.width-w)//2,
                                     ph.top + (ph.height-h)//2, w, h)
    return shape.shape_id


def render(deck, target):
    """Each run uses an empty temporary directory so stale exports cannot pass."""
    engine = shutil.which("soffice") or shutil.which("libreoffice")
    if not engine:
        return {"status":"unavailable","reason":"LibreOffice unavailable; use a native renderer on the actual PPTX"}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        profile = (folder/"profile").as_uri()
        external([engine, "-env:UserInstallation="+profile, "--headless", "--convert-to",
                  "pdf", "--outdir", str(folder), str(deck.resolve())], 180)
        pdf = folder / (deck.stem+".pdf")
        if not pdf.is_file() or pdf.read_bytes()[:5] != b"%PDF-":
            raise ValueError("Renderer emitted no PDF")
        shutil.copyfile(pdf, target / "presentation.pdf")
        report = {"status":"pdf","engine":Path(engine).name,"pdf":"presentation.pdf","previews":[]}
        if shutil.which("pdftoppm"):
            external(["pdftoppm", "-png", "-r", "110", str(pdf), str(folder/"preview")], 180)
            previews = sorted(folder.glob("preview-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
            for index, png in enumerate(previews, 1):
                name = f"page-{index:02}.png"
                shutil.copyfile(png, target/name)
                report["previews"].append(name)
        return report


def master_checks(template, deck):
    def parts(path):
        with zipfile.ZipFile(path) as z:
            return {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()
                    if n.startswith(("ppt/slideMasters/","ppt/slideLayouts/","ppt/theme/")) and n.endswith(".xml")}
    orig, actual = parts(template), parts(deck)
    return {"part_count":len(orig), "changed_or_missing":[n for n,h in orig.items() if actual.get(n)!=h]}


def rows_of_notes(slide):
    if not slide.has_notes_slide:
        return ""
    tf = slide.notes_slide.notes_text_frame
    return tf.text if tf is not None else ""


def check_deck(path, template, expected_notes, expected_layouts):
    from pptx import Presentation
    prs = Presentation(path)
    failures = []
    if len(prs.slides) != len(expected_notes):
        failures.append("slide count changed")
    for i, slide in enumerate(prs.slides):
        if rows_of_notes(slide) != expected_notes[i]:
            failures.append(f"slide {i+1} notes differ")
        actual_layout = str(slide.slide_layout.part.partname)
        if actual_layout != expected_layouts[i]:
            failures.append(f"slide {i+1} linked to unexpected layout")
        for s in slide.shapes:
            if s.left < 0 or s.top < 0 or s.left+s.width > prs.slide_width+400 or s.top+s.height > prs.slide_height+400:
                failures.append(f"slide {i+1} shape {s.shape_id} crosses slide border")
    master = master_checks(template, path)
    if master["changed_or_missing"]:
        failures.append("target template master/layout/theme parts changed")
    return {"reopened":True,"slides":len(prs.slides),"template":master,"issues":failures}


def process(case_file, output, operation):
    """Keep a valid partial result if dependencies, papers or templates are missing."""
    if any((output/name).exists() for name in ('result.json','presentation.pptx','presentation.pdf','slide_audit.json')):
        import sys
        print('Output already contains a presentation delivery; use a fresh directory',file=sys.stderr)
        return 2
    output.mkdir(parents=True, exist_ok=True)
    result = {"case_id":None,"case_status":"blocked","status":"blocked","exceptions":[]}
    try:
        case = read(case_file)
        result["case_id"] = case["case_id"]
        contract = case["output_contract"]
        contract_keys=fields(contract)
        for k in contract_keys:
            result.setdefault(k, None)
        write(output/"result.json", result)
        with tempfile.TemporaryDirectory(prefix="slide-build-") as tmp:
            stage=Path(tmp)
            deck, ledger, audit = operation(stage, case)
            for f in stage.iterdir():
                if f.is_file() and f.suffix in (".json",".pptx"):
                    shutil.copyfile(f,output/f.name)
            audit["deck_sha256"]=sha(deck)
            result.update(editable_source=deck.name, content_map=ledger, compliance_checks=audit)
            result["status"]=result["case_status"]="incomplete"
            write(output/"result.json", result)
            try:
                rendered = render(deck, stage)
            except Exception as exc:
                rendered = {"status":"failed","reason":str(exc)}
            for f in stage.iterdir():
                if f.is_file() and f.suffix in (".pdf",".png"):
                    shutil.copyfile(f,output/f.name)
            result["render"]=rendered
            if rendered.get("pdf"):
                result["export_artifact"]=rendered["pdf"]
            else:
                result["exceptions"].append(rendered.get("reason","No PDF preview"))
            result["exceptions"].extend(audit.get("issues", []))
            for k in contract_keys:
                if result[k] is None:
                    result["exceptions"].append(f"Resolve field {k} against the case contract")
            result["exceptions"].append("Inspect every rendered page and reconcile claims and contract types with the original before setting complete.")
    except Exception as exc:
        result["exceptions"].append(f"{type(exc).__name__}: {exc}")
    write(output/"result.json", result)
    print(json.dumps({"status":result["status"],"case_id":result["case_id"]}))
    return 2 if result["status"] == "blocked" else 0
