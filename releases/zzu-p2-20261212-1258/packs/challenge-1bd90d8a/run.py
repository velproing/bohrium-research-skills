import json, os, html, argparse, csv, math, subprocess, shutil, re
from pathlib import Path
from runtime_contract import fields, validate

def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def esc(s): return html.escape(str(s),quote=True)
def render(spec,out):
    W,H=1000,700; lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>', '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    marks=[]
    if spec.get('kind') in ('bar','line','scatter'):
        source=Path(spec['csv']); label=spec['label_column']; value=spec['value_column']; vals=[]
        physical_lines=source.read_text(encoding='utf-8-sig').splitlines()
        with source.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f); _=reader.fieldnames
            while True:
                start_line=reader.line_num+1
                while start_line <= len(physical_lines) and not physical_lines[start_line-1].strip(): start_line+=1
                try: row=next(reader)
                except StopIteration: break
                v=float(row[value]); x=float(row[label]) if spec['kind']!='bar' else None
                if not math.isfinite(v) or (x is not None and not math.isfinite(x)): raise ValueError('non-finite value')
                vals.append((start_line,row[label],v,row[value],x))
        if not vals or len(vals)>100: raise ValueError('simple renderer supports 1-100 rows')
        if spec['kind']=='bar' and len(vals)>20: raise ValueError('bar renderer supports at most 20 rows')
        def ticks(lo,hi,include_zero=False):
            if include_zero: lo=min(0,lo);hi=max(0,hi)
            if lo==hi:
                delta=abs(lo)*0.2 or 1.0;lo-=delta;hi+=delta
                if include_zero and lo < 0 and hi>0 and all(v[2]==0 for v in vals): lo=0
            step0=(hi-lo)/5
            if not math.isfinite(step0) or step0<=0: raise ValueError('scale outside supported range')
            base=10**math.floor(math.log10(step0)); frac=step0/base
            step=next(m*base for m in (1,2,5,10) if frac<=m)
            low=math.floor(lo/step); high=math.ceil(hi/step)
            return low*step,high*step,step,low,high
        ymin,ymax,ystep,ylo,yhi=ticks(min(r[2] for r in vals),max(r[2] for r in vals),spec['kind']=='bar')
        left,right,top,bottom=120,940,140,570; height=bottom-top
        yp=lambda v:bottom-(v-ymin)/(ymax-ymin)*height
        lines+=['<g id="axes" stroke="black"><path d="M120 140V570H940" fill="none"/></g>', '<g id="y-ticks" font-size="13">']
        for k in range(ylo,yhi+1):
            y=yp(ystep*k); text=f'{ystep*k:.6g}'
            lines.append(f'<path d="M114 {y:.2f}H120" stroke="black"/><text x="110" y="{y+4:.2f}" text-anchor="end">{esc(text)}</text>')
        lines.append('</g>')
        if spec['kind']=='bar':
            step=(right-left)/len(vals); baseline=yp(0)
            lines.append(f'<path id="zero-baseline" d="M{left},{baseline:.2f} H{right}" stroke="#444"/>')
            for j,(rowno,labeltext,v,raw,_) in enumerate(vals):
                x=left+j*step+step*.15; pos=yp(v); bar_y=min(pos,baseline);bar_h=abs(baseline-pos);ident=f'bar-{j+1}'
                text_y=pos-6
                text_fill='white' if v<0 and bar_h>=20 else 'black'
                lines.append(f'<g id="{ident}"><rect x="{x:.1f}" y="{bar_y:.1f}" width="{step*.65:.1f}" height="{bar_h:.1f}" fill="#3973a5"/><text x="{x:.1f}" y="{bottom+20}" font-size="13">{esc(labeltext)}</text><text x="{x:.1f}" y="{text_y:.1f}" font-size="13" fill="{text_fill}">{esc(raw)}</text></g>')
                marks.append({'id':ident,'source':str(source),'row':rowno,'label_column':label,'label':labeltext,'value_column':value,'value':raw})
        else:
            xmin,xmax,xstep,xlo,xhi=ticks(min(r[4] for r in vals),max(r[4] for r in vals))
            xp=lambda v:left+(v-xmin)/(xmax-xmin)*(right-left)
            lines.append('<g id="x-ticks" font-size="13">')
            for k in range(xlo,xhi+1):
                x=xp(xstep*k);lines.append(f'<path d="M{x:.2f} {bottom}v6" stroke="black"/><text x="{x:.2f}" y="{bottom+22}" text-anchor="middle">{esc(f"{xstep*k:.6g}")}</text>')
            lines.append('</g>')
            if spec['kind']=='line':
                if any(vals[i][4]>vals[i+1][4] for i in range(len(vals)-1)): raise ValueError('line x values must be ordered; do not silently reorder source')
                points=' '.join(f'{xp(r[4]):.2f},{yp(r[2]):.2f}' for r in vals)
                lines.append(f'<polyline id="series-line" points="{points}" fill="none" stroke="#3973a5"/>')
            for j,(rowno,labeltext,v,raw,x) in enumerate(vals):
                ident=f'point-{j+1}';lines.append(f'<circle id="{ident}" cx="{xp(x):.2f}" cy="{yp(v):.2f}" r="4" fill="#3973a5"/>')
                marks.append({'id':ident,'source':str(source),'row':rowno,'x_column':label,'x_value':labeltext,'value_column':value,'value':raw})
        def axis_text(name):
            label=spec.get(name+'_label'); unit=spec.get(name+'_unit')
            return (str(label)+(f' ({unit})' if unit else '')) if label else None
        x_label=axis_text('x'); y_label=axis_text('y')
        if x_label: lines.append(f'<text id="x-axis-label" x="520" y="650" text-anchor="middle" font-size="16">{esc(x_label)}</text>')
        if y_label: lines.append(f'<text id="y-axis-label" x="120" y="105" font-size="16">{esc(y_label)}</text>')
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

def annotation_report(out, rendered=False, spec=None):
    # A plotting helper cannot infer requirements, uncertainty semantics, or sample size.
    details={
      'axis_labels_and_units':'Unverified: compare both axis labels and units with original source and task.',
      'tick_scale':'Unverified: inspect tick values, scale, and any transformations against source.',
      'legend_and_series':'Unverified: compare visible legend entries with all displayed series.',
      'error_bars':'Unverified: establish whether required and whether SD, SEM or CI matches the data.',
      'significance':'Unverified: establish whether required and check annotation against original analysis.',
      'sample_size':'Unverified: establish whether required and reconcile n with actual data.'}
    if rendered:
        if not spec.get('x_label') or not spec.get('y_label'):
            details['axis_labels_and_units']='Fail: one or both axis labels were not provided. Add labels from source; do not infer units.'
        else:
            details['axis_labels_and_units']='Unverified: supplied axis labels and any units were drawn; check them against source, and determine whether absent units are appropriate.'
        details['tick_scale']='Unverified: a numeric scale enclosing values was drawn (bar charts use a zero baseline); check source units, required scale, tick readability, and zero-only data.'
    checks=[{'check':key,'status':('fail' if rendered and key == 'axis_labels_and_units' and (not spec.get('x_label') or not spec.get('y_label')) else 'unverified'),'reason':reason} for key,reason in details.items()]
    save(out/'annotation_check.json', {'checks':checks,'note':'Not applicable may only be assigned after checking the task and inputs.'})

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--case',required=True);ap.add_argument('--out',required=True);ap.add_argument('--spec');a=ap.parse_args()
    if a.spec:
        try:candidate=json.loads(Path(a.spec).read_text(encoding='utf-8-sig'))
        except (OSError,ValueError):candidate={}
        if candidate.get('kind')=='source_chart':
            from source_chart import run
            return run(a.case,a.spec,a.out)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        print('Use a new empty output directory; prior artifacts are preserved')
        return 2
    annotation_report(out)
    result={'case_id':None,'parse':{'status':'failed'},'case_status':'blocked','missing_information':[],'verification':[],'artifacts':[],'uncertainty':[],'change_log':[]}
    try:
        case=json.loads(Path(a.case).read_text(encoding='utf-8-sig'));result['case_id']=case.get('case_id');result['parse']['status']='ok'
        if not result['case_id']: result['missing_information'].append('case_id missing')
        contract=case.get('output_contract',{})
        keys=fields(contract)
        for k in keys: result.setdefault(k,None)
        save(out/'result.json',result)
        if not a.spec: raise ValueError('normalized drawing specification missing; agent must interpret actual source and provide --spec')
        spec=json.loads(Path(a.spec).read_text(encoding='utf-8-sig')); marks=render(spec,out); annotation_report(out, rendered=(spec.get('kind') in ('bar','line','scatter')), spec=spec);result['artifacts']=['figure.svg','data_map.json','annotation_check.json']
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
    if 'status' in result: result['status']=result['case_status']
    if 'editable_source' in result: result['editable_source']='figure.svg' if 'figure.svg' in result['artifacts'] else None
    if 'export_artifact' in result: result['export_artifact']=[x for x in result['artifacts'] if x.endswith(('.pdf','.png'))]
    if 'content_map' in result: result['content_map']=json.loads((out/'data_map.json').read_text(encoding='utf-8')) if (out/'data_map.json').is_file() else []
    if 'compliance_checks' in result: result['compliance_checks']=result['verification']
    if 'exceptions' in result: result['exceptions']=result['missing_information']
    if result['case_status']!='blocked':
        try:validate(result,case.get('output_contract',{}))
        except ValueError as e:result['missing_information'].append(str(e))
    save(out/'result.json',result)
if __name__=='__main__':raise SystemExit(main())
