import json, html, argparse, csv, math, hashlib, struct
import xml.etree.ElementTree as ET
from pathlib import Path

def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def esc(s): return html.escape(str(s),quote=True)
def render(spec,out,root=None):
    if spec.get('kind') in ('diagram','editable_relationship_schematic'):
        from schematic import draw
        marks,review=draw(spec,root or Path('.'),out)
        save(out/'source_review.json',review)
        save(out/'entities.json',[m for m in marks if 'from' not in m])
        save(out/'relations.json',[m for m in marks if 'from' in m])
        save(out/'data_map.json',marks)
        return marks

    W,H=1000,700; lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>', '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    marks=[]
    if spec.get('kind')=='bar':
        source=Path(spec['csv'])
        if root and not source.is_absolute() and (root/source).is_file(): source=root/source
        label=spec['label_column']; value=spec['value_column']; rows=list(csv.DictReader(source.open(encoding='utf-8-sig',newline='')))
        vals=[]
        for i,row in enumerate(rows,2):
            v=float(row[value]);
            if not math.isfinite(v): raise ValueError('non-finite value')
            vals.append((i,row[label],v,row[value]))
        if not vals or len(vals)>20 or any(v[2]<0 for v in vals): raise ValueError('bar example supports 1-20 non-negative values; use another renderer for other data')
        vmax=max(x[2] for x in vals) or 1; plotbottom=590; height=450
        lines+=['<g id="axes" stroke="black"><path d="M90 80V590H950" fill="none"/></g>']
        step=820/len(vals)
        for j,(rowno,labeltext,v,raw) in enumerate(vals):
            x=100+j*step; bh=height*v/vmax; ident=f'bar-{j+1}'
            lines.append(f'<g id="{ident}"><rect x="{x:.1f}" y="{plotbottom-bh:.1f}" width="{step*.65:.1f}" height="{bh:.1f}" fill="#3973a5"/><text x="{x:.1f}" y="{plotbottom+20}" font-size="13">{esc(labeltext)}</text><text x="{x:.1f}" y="{plotbottom-bh-6:.1f}" font-size="13">{esc(raw)}</text></g>')
            marks.append({'id':ident,'source':spec['csv'],'row':rowno,'label_column':label,'value_column':value,'value':raw})
        lines.append(f'<text x="15" y="55" font-size="16">{esc(spec.get("y_label",value))}</text>')
    else:raise ValueError('unsupported kind')
    lines.append('</svg>')
    (out/'figure.svg').write_text('\n'.join(lines),encoding='utf-8')
    save(out/'data_map.json',marks)
    return marks

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def export(out,dpi):
    raw=(out/'figure.svg').read_bytes()
    doc=ET.fromstring(raw)
    report={'svg_sha256':sha(raw),'requested_dpi':dpi,'limitations':[]}
    if any(k.endswith('href') and not v.startswith(('#','data:')) for e in doc.iter() for k,v in e.attrib.items()):
        raise ValueError('Resolve external resources in a working copy before export')
    if not 72<=dpi<=1200:raise ValueError('Use 72–1200 dpi')
    try:
        import fitz
        with fitz.open(stream=raw,filetype='svg') as svg:
            pdf=svg.convert_to_pdf()
        with fitz.open(stream=pdf,filetype='pdf') as f:
            page=f[0]
            if page.rect.width*page.rect.height*(dpi/72)**2>80000000:raise ValueError('PNG exceeds memory budget; use a smaller proof')
            pix=page.get_pixmap(dpi=dpi,alpha=False)
            png=pix.tobytes('png')
            report.update(engine='PyMuPDF',version=fitz.VersionBind,pdf_mm=[round(n*25.4/72,2) for n in (page.rect.width,page.rect.height)],
                          png_colorspace=pix.colorspace.name,fonts=[{'name':font[3],'embedded':bool(f.extract_font(font[0])[-1])} for font in page.get_fonts()])
            spans=[s for b in page.get_text('dict')['blocks'] for line in b.get('lines',[]) for s in line['spans']]
            report['pdf_min_text_pt']=round(min(s['size'] for s in spans),2) if spans else None
            widths=[p['width'] for p in page.get_drawings() if p.get('width')]
            report['pdf_min_line_pt']=round(min(widths),3) if widths else None
            if not report['fonts'] or any(not f['embedded'] for f in report['fonts']):
                report['limitations'].append('Font embedding incomplete or text converted to paths. Check journal requirements.')
    except Exception as ex:
        import cairosvg
        pdf=cairosvg.svg2pdf(bytestring=raw)
        png=cairosvg.svg2png(bytestring=raw,scale=dpi/96)
        report.update(engine='CairoSVG',version=cairosvg.__version__)
        report['limitations'].append('PyMuPDF unavailable or failed: '+str(ex)+'. Measure PDF size, fonts and PNG resolution separately.')
    report['png_pixels']=list(struct.unpack('>II',png[16:24]))
    report.update(pdf_sha256=sha(pdf),png_sha256=sha(png))
    (out/'figure.pdf').write_bytes(pdf)
    (out/'figure.png').write_bytes(png)
    return report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case',required=True)
    ap.add_argument('--out',required=True)
    ap.add_argument('--spec')
    ap.add_argument('--edited-svg')
    ap.add_argument('--audit')
    ap.add_argument('--dpi',type=int,default=300)
    a=ap.parse_args()
    out=Path(a.out)
    out.mkdir(parents=True,exist_ok=True)
    root=Path(a.case).parent
    result={'case_id':None,'parse':{'status':'failed'},'case_status':'blocked','missing_information':[],'verification':[],'artifacts':[],'uncertainty':[],'change_log':[]}
    marks=[]
    try:
        case=load(a.case)
        result['case_id']=case.get('case_id')
        result['parse']['status']='ok'
        if not result['case_id']:result['missing_information'].append('case_id missing')
        contract=case.get('output_contract',{})
        if isinstance(contract,dict):
            keys=contract.get('properties',contract)
            if isinstance(contract.get('required'),list):keys=list(keys)+contract['required']
        elif isinstance(contract,list):keys=contract
        else:keys=[];result['missing_information'].append('Unrecognized output_contract representation')
        for k in keys:
            if isinstance(k,dict):k=k.get('name',k.get('field'))
            if isinstance(k,str):result.setdefault(k,None)
        save(out/'result.json',result)
        if a.edited_svg:
            if a.spec or not a.audit:raise ValueError('For edited SVG, provide --audit instead of --spec')
            audit=load(a.audit)
            raw=Path(a.edited_svg).read_bytes()
            if not audit.get('unchanged_structure_after_reversal') or audit.get('output_sha256')!=sha(raw):
                raise ValueError('Recheck audit against edited SVG')
            (out/'figure.svg').write_bytes(raw)
            save(out/'edit_audit.json',audit)
            result['change_log']=marks=audit['edits']
            result['artifacts']=['figure.svg','edit_audit.json']
            result['uncertainty'].append('Map covers revisions only. Add original source map and check inherited layers.')
        elif a.spec:
            spec=load(a.spec)
            marks=render(spec,out,root)
            result['artifacts']=['figure.svg','data_map.json']
            if spec['kind']!='bar':
                result['artifacts']+=['source_review.json','entities.json','relations.json']
                review=load(out/'source_review.json')
                for k in ('unverified_locators','shared_segments_to_review','nonjunction_crossings'):
                    if review[k]:result['uncertainty'].append({k:review[k]})
                for k in ('entities','relations'):
                    if k in result:result[k]=load(out/(k+'.json'))
            if any(not m.get('source') for m in marks):result['missing_information'].append('some source locators missing')
        else:raise ValueError('Supply --spec or --edited-svg with --audit after reviewing the actual inputs')
        result['case_status']='incomplete'
        report=export(out,a.dpi)
        save(out/'export_checks.json',report)
        result['artifacts']+=['figure.pdf','figure.png','export_checks.json']
        result['verification'].append({'check':'SVG export files created','result':'pass','detail':report})
        result['uncertainty'].extend(report['limitations'])
        result['uncertainty'].append('Inspect semantics, glyphs, bounds, source fidelity, colour profiles and the requested export constraints before acceptance.')
    except Exception as ex:
        result['missing_information'].append(type(ex).__name__+': '+str(ex))
    optional={'status':result['case_status'],'editable_source':'figure.svg' if 'figure.svg' in result['artifacts'] else None,
              'export_artifact':[p for p in result['artifacts'] if p.endswith(('.png','.pdf'))],'content_map':marks,
              'compliance_checks':result['verification'],'exceptions':result['missing_information']}
    for k,v in optional.items():
        if k in result:result[k]=v
    save(out/'result.json',result)

if __name__=='__main__':main()
