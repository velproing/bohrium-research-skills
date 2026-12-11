"""Export SVG marker geometry with a renderer that supports SVG arrowheads."""
import base64
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


def page_size(svg):
    root = ET.parse(svg).getroot()
    factors = {'': 1, 'px': 1, 'mm': 96 / 25.4, 'cm': 96 / 2.54,
               'in': 96, 'pt': 96 / 72, 'pc': 16}

    def length(name):
        value = root.get(name)
        if not value or value.endswith('%'):
            return None
        match = re.fullmatch(r'\s*((?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?)\s*(px|mm|cm|in|pt|pc)?\s*', value)
        if not match:
            raise ValueError('Unsupported page dimension: ' + value)
        return float(match[1]) * factors[match[2] or '']

    width, height = length('width'), length('height')
    if width is None or height is None:
        box = [float(x) for x in re.split('[ ,]+', root.get('viewBox', '').strip()) if x]
        if len(box) != 4 or min(box[2:]) <= 0:
            raise ValueError('A fixed viewport or a positive viewBox is needed for PDF export')
        if width is None and height is None:
            width, height = box[2:]
        elif width is None:
            width = height * box[2] / box[3]
        else:
            height = width * box[3] / box[2]
    if not 0 < width <= 15000 or not 0 < height <= 15000:
        raise ValueError('Check the requested physical page dimensions')
    return width, height


def local_resources(svg):
    raw = svg.read_bytes()
    tree = ET.fromstring(raw)
    for node in tree.iter():
        for key, value in node.attrib.items():
            if key.split('}')[-1] in ('href', 'src') and not value.startswith(('#', 'data:')):
                raise ValueError('Embed the referenced local resource in the export copy: ' + value)
        strings = [*node.attrib.values(), node.text or '']
        for value in strings:
            for url in re.findall(r'url\(\s*([^)]+?)\s*\)', value, re.I):
                if not url.strip('\'" ').startswith(('#', 'data:')):
                    raise ValueError('Embed the referenced CSS resource in the export copy')
            if re.search(r'@import\s', value, re.I):
                raise ValueError('Inline imported styles in the export copy')
    return raw


def browser_pdf(raw, size, folder):
    browsers = ('chromium', 'google-chrome', 'chromium-browser', 'chrome', 'msedge')
    exe = next((p for cmd in browsers if (p := shutil.which(cmd))), None)
    if not exe and os.name == 'nt':
        for name in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
            base = Path(os.environ.get(name, ''))
            for rel in ('Microsoft/Edge/Application/msedge.exe', 'Google/Chrome/Application/chrome.exe'):
                if (base / rel).is_file():
                    exe = str(base / rel)
                    break
            if exe:
                break
    if not exe:
        raise RuntimeError('No local Chromium/Chrome/Edge installation found')
    width, height = size
    data = base64.b64encode(raw).decode('ascii')
    with TemporaryDirectory(dir=folder) as temp:
        work = Path(temp).resolve()
        page = work / 'print.html'
        page.write_text(
            '<meta charset="utf-8"><style>'
            f'@page{{size:{width}px {height}px;margin:0}}'
            'body,html{margin:0;padding:0}img{display:block;position:absolute;inset:0;'
            f'width:{width}px;height:{height}px;}}</style>'
            f'<img alt="" src="data:image/svg+xml;base64,{data}">',
            encoding='utf-8')
        output = work / 'figure.pdf'
        subprocess.run([exe, '--headless', '--disable-gpu', '--disable-extensions',
                        '--no-first-run', '--disable-background-networking',
                        '--no-pdf-header-footer', '--user-data-dir=' + str(work / 'profile'),
                        '--print-to-pdf=' + str(output), page.as_uri()],
                       check=True, capture_output=True, timeout=50)
        if not output.exists():
            raise RuntimeError('Browser did not create a PDF')
        return output.read_bytes()


def export(svg, folder, dpi):
    size = page_size(svg)
    raw = local_resources(svg)
    failures = []
    for engine in ('CairoSVG', 'Chromium'):
        try:
            if engine == 'CairoSVG':
                import cairosvg
                pdf = cairosvg.svg2pdf(bytestring=raw, output_width=size[0], output_height=size[1])
                try:
                    import fitz
                except ImportError:
                    from PIL import Image, ImageOps
                    output = folder / 'figure.png'
                    cairosvg.svg2png(bytestring=raw, output_width=round(size[0]*dpi/96),
                                     output_height=round(size[1]*dpi/96),write_to=str(output))
                    with Image.open(output) as image:
                        rgb = Image.new('RGB', image.size, 'white')
                        if 'A' in image.getbands():
                            rgb.paste(image, mask=image.getchannel('A'))
                        else:
                            rgb.paste(image)
                        lo, hi = ImageOps.grayscale(rgb).getextrema()
                        if hi == lo:
                            raise ValueError('Blank preview')
                    rgb.save(output,dpi=(dpi,dpi))
                    (folder / 'figure.pdf').write_bytes(pdf)
                    return {'renderer':engine,'dpi':dpi,'pixels':list(rgb.size),
                            'pixel_check':'nonuniform SVG raster; PDF not independently rasterized'}
            else:
                pdf = browser_pdf(raw, size, folder)
            import fitz
            with fitz.open('pdf', pdf) as doc:
                if len(doc) != 1:
                    raise ValueError('Unexpected page count')
                page = doc[0]
                if any(abs(got - want * 72 / 96) > 1.2 for got, want in zip((page.rect.width, page.rect.height), size)):
                    raise ValueError('Unexpected physical page size')
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                if pix.color_count() < 2:
                    raise ValueError('Blank preview')
                pix.save(str(folder / 'figure.png'))
                (folder / 'figure.pdf').write_bytes(pdf)
                return {'renderer':engine, 'pdf_pages':1, 'width_pt':page.rect.width,
                        'height_pt':page.rect.height,'pixels':[pix.width,pix.height],
                        'dpi':dpi,'pixel_check':'nonuniform PDF raster'}
        except Exception as exc:
            failures.append(f'{engine}: {exc}')
    raise RuntimeError('SVG arrowheads require a marker-aware export. ' + ' | '.join(failures))
