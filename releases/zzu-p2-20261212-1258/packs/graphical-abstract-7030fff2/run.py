"""Run one source-bound figure workorder. See SKILL.md and EXAMPLE.md."""
import argparse
import json
import tempfile
import math
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET

from domain import make_scene, TASK


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def render_file(svg, folder, dpi):
    """Render the actual SVG and inspect actual exported pixels. Keep the aspect ratio."""
    failures=[]
    try:
        import fitz
        with fitz.open(str(svg)) as original:
            pdf=original.convert_to_pdf()
        with fitz.open('pdf',pdf) as exported:
            if len(exported)!=1: raise ValueError('expected exactly one page')
            pix=exported[0].get_pixmap(dpi=dpi,alpha=False)
            if pix.is_monochrome: raise ValueError('empty or monochrome rendered image')
            pix.save(str(folder/'figure.png'))
            px=[pix.width,pix.height]
            fonts=[row[3] for row in exported[0].get_fonts()]
        (folder/'figure.pdf').write_bytes(pdf)
        return {'renderer':'PyMuPDF','pixels':px,'dpi':dpi,'pdf_fonts':fonts,'pixel_check':'nonmonochrome'}
    except Exception as e:
        failures.append('PyMuPDF '+str(e))
    try:
        import cairosvg
        from PIL import Image, ImageOps
        cairosvg.svg2pdf(url=str(svg),write_to=str(folder/'figure.pdf'))
        cairosvg.svg2png(url=str(svg),write_to=str(folder/'figure.png'),scale=dpi/96)
        with Image.open(folder/'figure.png') as im:
            lo,hi=ImageOps.grayscale(im).getextrema()
            if hi-lo<5: raise ValueError('empty or low-contrast rendered image')
            px=list(im.size)
            im.load()
            im.save(folder/'preview-with-dpi.png',dpi=(dpi,dpi))
        (folder/'preview-with-dpi.png').replace(folder/'figure.png')
        return {'renderer':'CairoSVG','pixels':px,'dpi':dpi,'pixel_check':'grayscale range','range':[lo,hi]}
    except Exception as e:
        failures.append('CairoSVG '+str(e))
    raise RuntimeError('; '.join(failures))


def export_audit(folder):
    """Reopen the final PDF and compare actual text with visible SVG text runs."""
    import fitz
    from collections import Counter
    root=ET.parse(folder/'figure.svg').getroot()
    with fitz.open(str(folder/'figure.pdf')) as doc:
        page=doc[0]
        spans=[s for b in page.get_text('dict')['blocks'] for line in b.get('lines',[]) for s in line['spans']]
        pdf_text=''.join(page.get_text().split())
        strings=Counter(''.join(''.join(node.itertext()).split()) for node in root.findall('.//{*}text'))
        missing=[x for x,n in strings.items() if x and pdf_text.count(x)<n]
        mm=[round(x*25.4/72,3) for x in [page.rect.width,page.rect.height]]
        sizes=[round(s['size'],2) for s in spans]
        flags=[]
        if missing:flags.append('Check clipped labels, line breaks or font substitution')
        if not spans or '\ufffd' in pdf_text:flags.append('No extractable text or missing glyphs')
        if sizes and min(sizes)<7:flags.append('Some type falls below 7 pt. Compare to target-size requirements.')
        for i,key in enumerate(('width','height')):
            val=root.get(key,'')
            if val.endswith('mm') and abs(mm[i]-float(val[:-2]))>.2:flags.append(key+' differs by more than 0.2 mm')
        return {'check':'PDF text extraction and page dimensions','result':'review required' if flags else 'pass',
                'page_count':len(doc),'size_mm':mm,'minimum_text_pt':min(sizes,default=None),
                'unmatched_runs':missing,'alerts':flags,
                'scope':'Screening only. Visually check alignment, color, glyph shapes, and source fidelity.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--spec',type=Path,help='agent-prepared model derived from case sources')
    parser.add_argument('--edited-svg',type=Path,help='use source-preserving svg_edit.py result instead of drawing a new figure')
    parser.add_argument('--audit',type=Path,help='svg_edit.py audit attached to an edited SVG')
    parser.add_argument('--dpi',type=int,default=300)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    result={'case_id':None,'parse':{'status':'failed'},'status':'blocked','case_status':'blocked','exceptions':[],
            'editable_source':None,'export_artifact':[],'content_map':[],'compliance_checks':[],'change_log':[]}
    try:
        case=read(a.case)
        result['case_id']=case['case_id']
        if not result['case_id']: raise ValueError('missing case_id')
        contract=case.get('output_contract',{})
        keys=contract.get('properties',contract).keys() if isinstance(contract,dict) else contract
        for key in keys:
            if isinstance(key,str): result.setdefault(key,None)
        result['parse']['status']='ok'
        save(a.out/'result.json',result)
        if not 72<=a.dpi<=600: raise ValueError('choose a resolution from 72 to 600 dpi')
        if a.edited_svg:
            import hashlib
            if not a.audit: raise ValueError('edited SVG requires the actual change audit')
            audit=read(a.audit)
            if hashlib.sha256(a.edited_svg.read_bytes()).hexdigest()!=audit.get('output_sha256'):
                raise ValueError('edited source and audit hashes differ')
            if not audit.get('unchanged_structure_after_reversal'): raise ValueError('edit preservation not verified')
            if a.edited_svg.resolve() != (a.out/'figure.svg').resolve():
                shutil.copyfile(a.edited_svg,a.out/'figure.svg')
            result['change_log']=audit['edits']
            from quantities import digest
            from art import source_rows
            result['edit_preservation']={k:audit[k] for k in ('source_sha256','output_sha256','unchanged_structure_after_reversal')}
            provenance=ET.parse(a.edited_svg).find(".//*[@id='abstract-provenance']")
            if provenance is not None:
                original=json.loads(provenance.text)
                result['content_map']=original['records']
                versions=original['source_sha256']
                save(a.out/'source_versions.json',versions)
                for file,expected in versions.items():
                    path=(a.case.parent/file).resolve()
                    if not path.is_relative_to(a.case.parent.resolve()) or not path.is_file() or digest(path)!=expected:
                        result['exceptions'].append('Original source unavailable or changed. Recheck '+file)
                result['compliance_checks'].append({'check':'original materials for unchanged objects',
                       'result':'review required' if result['exceptions'] else 'pass',
                       'scope':'Inherited records refer to the original. Apply change_log for edited objects.'})
            else:
                result['compliance_checks'].append({'check':'map untouched objects from supplied original','result':'review required'})
            for e in audit['edits']:
                ev=e['evidence']
                if isinstance(ev,dict) and ev.get('file') and ev.get('quote'):
                    ev=source_rows(e,a.case.parent)
                result['content_map'].append({'id':e['id'],'role':'edit','new':e['new'],'evidence':ev})
        else:
            # Without --spec, accept a matching normalized workorder from the runtime inputs.
            workorder=a.case.parent/'artifacts'/'figure-workorder.json'
            spec=read(a.spec) if a.spec else (read(workorder) if workorder.exists() else case)
            if 'model' in spec: spec=spec['model']
            if a.spec and spec.get('kind') in ('diagram','bar'):
                import sys, subprocess
                return subprocess.run([sys.executable,str(Path(__file__).with_name('legacy.py')),
                                      '--case',str(a.case),'--spec',str(a.spec),'--out',str(a.out)]).returncode
            if spec.get('kind')!=TASK:
                raise ValueError(f'Read task.md, materials and figure-workorder.json; prepare a source-derived --spec with kind={TASK}')
            scene,mapping,tables,checks=make_scene(spec,a.case.parent)
            if 'width_mm' in spec:
                mm=float(spec['width_mm'])
                if not math.isfinite(mm) or not 25<=mm<=500: raise ValueError('width_mm must be within [25,500]')
                scene.svg.set('width',f'{mm}mm')
                scene.svg.set('height',f'{mm*scene.height/scene.width}mm')
            ET.ElementTree(scene.svg).write(a.out/'figure.svg',encoding='UTF-8',xml_declaration=True)
            for name,rows in tables.items(): save(a.out/name,rows)
            result['content_map']=mapping
            result['compliance_checks'].extend(checks)
        result['editable_source']='figure.svg'
        result['status']=result['case_status']='incomplete'
        save(a.out/'source_map.json',result['content_map'])
        save(a.out/'result.json',result)
        with tempfile.TemporaryDirectory(dir=a.out) as tmp:
            tmp=Path(tmp)
            details=render_file(a.out/'figure.svg',tmp,a.dpi)
            for name in ['figure.pdf','figure.png']:
                (tmp/name).replace(a.out/name)
        result['export_artifact']=['figure.pdf','figure.png']
        result['compliance_checks'].append({'check':'rendered file and nonblank pixels','result':'pass','detail':details})
        from quantities import digest
        result['artifact_sha256']={name:digest(a.out/name) for name in ['figure.svg','figure.pdf','figure.png','source_map.json']}
        try:
            result['compliance_checks'].append(export_audit(a.out))
        except Exception as e:
            result['compliance_checks'].append({'check':'PDF extraction','result':'review required','reason':str(e)})
        pic=a.out/'figure.png'
        if TASK=='graphical_abstract':
            try:
                from PIL import Image, ImageOps
                with Image.open(pic) as im: ImageOps.grayscale(im).save(a.out/'preview_gray.png',dpi=(a.dpi,a.dpi))
            except ImportError:
                result['exceptions'].append('Pillow unavailable for grayscale preview')
        result['review_required']=['Inspect real pixels at target size, compare each claim and encoding to the original, and fulfill any remaining case-specific output_contract fields.']
    except (Exception,UnicodeError) as error:
        result['exceptions'].append(str(error))
    save(a.out/'result.json',result)
    return 0 if result['export_artifact'] else 2


if __name__=='__main__':
    raise SystemExit(main())
