import json, os, html, argparse, csv, math, subprocess, shutil, re
from pathlib import Path

def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def esc(s): return html.escape(str(s),quote=True)
def render(spec,out):
    W,H=1000,700; lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>', '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    marks=[]
    if spec.get('kind')=='bar':
        source=Path(spec['csv']); label=spec['label_column']; value=spec['value_column']; rows=list(csv.DictReader(source.open(encoding='utf-8-sig',newline='')))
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
            marks.append({'id':ident,'source':str(source),'row':rowno,'label_column':label,'value_column':value,'value':raw})
        lines.append(f'<text x="15" y="55" font-size="16">{esc(spec.get("y_label",value))}</text>')
    elif spec.get('kind')=='diagram':
        nodes=spec['nodes']; edges=spec.get('edges',[])
        if not nodes or len(nodes)>12: raise ValueError('diagram supports 1-12 nodes')
        ids=[str(n['id']) for n in nodes]
        if len(set(ids))!=len(ids): raise ValueError('duplicate node id')
        pos={id:(125+(i%3)*350,125+(i//3)*145) for i,id in enumerate(ids)}
        lines.append('<g id="edges" fill="none" stroke="#36485a" stroke-width="2">')
        for i,e in enumerate(edges):
            a=pos[str(e['from'])]; b=pos[str(e['to'])]; typ=e['type']
            if typ not in ('activate','inhibit','bind','transport','flow'): raise ValueError('unsupported edge type')
            dx=b[0]-a[0];dy=b[1]-a[1];ln=math.hypot(dx,dy)
            if ln==0: raise ValueError('self edge unsupported')
            ux,uy=dx/ln,dy/ln; x1,y1=a[0]+ux*70,a[1]+uy*30; x2,y2=b[0]-ux*70,b[1]-uy*30
            marker='' if typ=='inhibit' else (' marker-start="url(#arrow)" marker-end="url(#arrow)"' if typ=='bind' else ' marker-end="url(#arrow)"')
            if typ=='transport': marker += ' stroke-dasharray="8,5"'
            lines.append(f'<path id="edge-{i+1}" d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}"{marker}/>' )
            if typ=='inhibit': lines.append(f'<path d="M{x2-uy*8:.1f},{y2+ux*8:.1f} L{x2+uy*8:.1f},{y2-ux*8:.1f}"/>')
            marks.append({'id':f'edge-{i+1}','type':typ,'source':e.get('source'),'evidence':e.get('evidence')})
        lines.append('</g><g id="nodes">')
        for n in nodes:
            x,y=pos[str(n['id'])]; ident='node-'+re.sub(r'[^\w-]','_',str(n['id']))
            lines.append(f'<g id="{esc(ident)}"><rect x="{x-70}" y="{y-30}" width="140" height="60" rx="8" fill="#e4eff8" stroke="#355a78"/><text x="{x}" y="{y+5}" text-anchor="middle" font-size="15">{esc(n["label"])}</text></g>')
            marks.append({'id':ident,'source':n.get('source'),'evidence':n.get('evidence')})
        lines.append('</g>')
    else: raise ValueError('unsupported kind')
    lines.append('</svg>'); (out/'figure.svg').write_text('\n'.join(lines),encoding='utf-8');save(out/'data_map.json',marks)
    return marks

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--case',required=True);ap.add_argument('--out',required=True);ap.add_argument('--spec');a=ap.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    result={'case_id':None,'parse':{'status':'failed'},'case_status':'blocked','missing_information':[],'verification':[],'artifacts':[],'uncertainty':[],'change_log':[]}
    try:
        case=json.loads(Path(a.case).read_text(encoding='utf-8-sig'));result['case_id']=case.get('case_id');result['parse']['status']='ok'
        if not result['case_id']: result['missing_information'].append('case_id missing')
        contract=case.get('output_contract',{})
        if isinstance(contract,dict): keys=contract.keys()
        elif isinstance(contract,list): keys=[x for x in contract if isinstance(x,str)]
        else: keys=[]; result['missing_information'].append('Unrecognized output_contract representation')
        for k in keys: result.setdefault(k,None)
        workorder_path=Path(a.case).parent/'artifacts'/'figure-workorder.json'
        if workorder_path.is_file():
            try:
                workorder=json.loads(workorder_path.read_text(encoding='utf-8-sig'))
                result['parse']['workorder']={'path':str(workorder_path),'status':'ok','type':type(workorder).__name__}
            except (OSError,ValueError) as e:
                result['parse']['workorder']={'path':str(workorder_path),'status':'failed','detail':str(e)}
                result['missing_information'].append('Workorder is unreadable')
        else:
            result['parse']['workorder']={'path':str(workorder_path),'status':'missing'}
            result['missing_information'].append('Runtime figure workorder not found')
        result.update({'status':'blocked','editable_source':None,'export_artifact':[], 'content_map':[], 'compliance_checks':[], 'exceptions':list(result['missing_information'])})
        save(out/'result.json',result)
        if not a.spec: raise ValueError('normalized drawing specification missing; agent must interpret actual source and provide --spec')
        spec=json.loads(Path(a.spec).read_text(encoding='utf-8-sig')); marks=render(spec,out);result['artifacts']=['figure.svg','data_map.json']; result['editable_source']='figure.svg'; result['content_map']=marks
        if any(not m.get('source') for m in marks): result['missing_information'].append('some source locators missing')
        export_errors=[]; engine=None
        try:
            import cairosvg
            cairosvg.svg2pdf(url=str(out/'figure.svg'),write_to=str(out/'figure.pdf'))
            cairosvg.svg2png(url=str(out/'figure.svg'),write_to=str(out/'figure.png'),output_width=2000,output_height=1400)
            engine='cairosvg'
        except Exception as e: export_errors.append('cairosvg: '+str(e))
        if engine is None:
            try:
                import fitz
                svgdoc=fitz.open(str(out/'figure.svg'))
                pdf_bytes=svgdoc.convert_to_pdf(); svgdoc.close()
                (out/'figure.pdf').write_bytes(pdf_bytes)
                pdf=fitz.open(stream=pdf_bytes,filetype='pdf')
                pdf[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(str(out/'figure.png'));pdf.close()
                engine='pymupdf'
            except Exception as e: export_errors.append('pymupdf: '+str(e))
        if engine:
            result['artifacts']+=['figure.pdf','figure.png'];result['verification'].append({'check':'SVG export files created','result':'pass','detail':engine})
            result['verification'].append({'check':'export visual fidelity and pixel inspection','result':'unverified','detail':'Inspect PNG and PDF; conversion success does not prove matching visual output.'})
        else:
            result['missing_information'].append('PDF/PNG export unavailable: '+'; '.join(export_errors))
        result['uncertainty'].append('Geometry, scientific meaning, text overlap, source accuracy and output contract require agent review; renderer does not certify them.')
        result['case_status']='incomplete'
    except Exception as e: result['missing_information'].append(str(e))
    result['status']=result['case_status']
    result['export_artifact']=[x for x in result['artifacts'] if x.endswith(('.pdf','.png'))]
    result['compliance_checks']=result['verification']
    result['exceptions']=list(result['missing_information'])
    save(out/'result.json',result)
if __name__=='__main__':main()
