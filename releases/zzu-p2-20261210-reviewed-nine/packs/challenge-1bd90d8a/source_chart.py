"""Editable, source-bound scientific charts. No statistics are inferred."""
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import warnings
import xml.etree.ElementTree as ET
from runtime_contract import fields, validate


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def inside(root,name):
    path=(root/name).resolve();path.relative_to(root.resolve())
    return path


def number(raw):
    try:value=Decimal(str(raw).strip().replace('\N{MINUS SIGN}','-'))
    except InvalidOperation as exc:raise ValueError('Non-numeric source value: '+repr(raw)) from exc
    if not value.is_finite() or not math.isfinite(float(value)):
        raise ValueError('Non-finite source value')
    return float(value)


def unit(header):
    found=re.search(r'[\[(]([^\[\]()]+)[\])]\s*$',header)
    return found.group(1).strip().replace('µ','μ') if found else ''


def check_unit(header,requested):
    actual=unit(header)
    if actual!=str(requested).strip().replace('µ','μ'):
        raise ValueError(f'Column {header!r} unit does not equal requested {requested!r}; no implicit conversion')


def read_table(root,source):
    path=inside(root,source['file']);data=path.read_bytes();rows=[]
    if path.suffix.lower() in ('.csv','.tsv'):
        text=data.decode('utf-8-sig');reader=csv.reader(io.StringIO(text,newline=''),delimiter='\t' if path.suffix.lower()=='.tsv' else ',')
        headers=next(reader,[]);previous=reader.line_num
        for row in reader:
            start,end=previous+1,reader.line_num;previous=end
            if not row:continue
            if len(row)!=len(headers):raise ValueError('Source row length does not match headers')
            rows.append({'row':start,'end_row':end,'cells':dict(zip(headers,row))})
        sheet=None
    elif path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        sheet=source.get('sheet')
        wb=load_workbook(path,data_only=True,read_only=True);formulas=load_workbook(path,data_only=False,read_only=True)
        try:
            if not sheet or sheet not in wb.sheetnames:raise ValueError('Select an existing source sheet explicitly')
            values=list(wb[sheet].iter_rows(values_only=True));native=list(formulas[sheet].iter_rows())
            headers=[str(v) if v is not None else '' for v in values[0]]
            for i,row in enumerate(values[1:],2):
                if all(v is None for v in row):continue
                if any(c.data_type=='f' and row[j] is None for j,c in enumerate(native[i-1])):
                    raise ValueError('An XLSX formula has no cached result; recalculate the original workbook')
                rows.append({'row':i,'end_row':i,'cells':dict(zip(headers,['' if v is None else str(v) for v in row]))})
        finally:wb.close();formulas.close()
    else:raise ValueError('Use original UTF-8 CSV/TSV or a named XLSX sheet')
    if not headers or any(not h for h in headers) or len(set(headers))!=len(headers):raise ValueError('Source headers missing or duplicated')
    if not rows or len(rows)>10000:raise ValueError('Use 1 to 10000 original rows')
    return headers,rows,{'file':path.relative_to(root).as_posix(),'sheet':sheet,'sha256':sha256(data).hexdigest(),'headers':headers}


def evidence(root,ev):
    if not isinstance(ev,dict) or not ev.get('quote'):raise ValueError('Explicit source evidence is required')
    path=inside(root,ev['file'])
    if path.suffix.lower()=='.pdf':
        from pypdf import PdfReader
        page=ev.get('page');pages=PdfReader(path).pages
        if type(page)is not int or not 1<=page<=len(pages):raise ValueError('Select a physical PDF page')
        text=pages[page-1].extract_text() or ''
    else:
        lines=path.read_text(encoding='utf-8-sig').splitlines();first=ev.get('line');last=ev.get('end_line',first)
        if type(first)is not int or type(last)is not int or not 1<=first<=last<=len(lines):raise ValueError('Invalid evidence line range')
        text='\n'.join(lines[first-1:last])
    if ' '.join(ev['quote'].split()) not in ' '.join(text.split()):raise ValueError('Quoted evidence not found')
    return {**ev,'sha256':sha256(path.read_bytes()).hexdigest(),'scope':'located quotation; interpretation still requires review'}


def build(spec,root,out):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt, font_manager
    from matplotlib.ft2font import FT2Font
    headers,rows,source=read_table(root,spec['source'])
    mode=spec.get('chart','line')
    if mode not in ('line','scatter','bar'):raise ValueError('Supported chart modes: line, scatter, grouped bar')
    series=spec['series']
    if not 1<=len(series)<=8:raise ValueError('Use 1 to 8 explicitly named series')
    ids=[s['id'] for s in series];labels=[s['label'] for s in series]
    if len(set(ids))!=len(ids) or len(set(labels))!=len(labels) or any(not re.fullmatch(r'[A-Za-z][\w-]*',v) for v in ids):
        raise ValueError('Series IDs and labels must be distinct; IDs begin with a letter')
    x=spec['x'];y=spec['y'];xcol=x['column']
    if xcol not in headers:raise ValueError('Missing x column')
    check_unit(xcol,x.get('unit',''))
    if not x.get('label') or not y.get('label'):raise ValueError('Both axis labels are required')
    for axis in [x,y]:
        if axis.get('scale','linear') not in ('linear','log'):raise ValueError('Only linear and logarithmic axes are supported')
    if mode=='bar' and (x.get('scale','linear')!='linear' or y.get('scale','linear')!='linear'):
        raise ValueError('Grouped bars use linear axes and a zero baseline; use a point/line plot for log data')
    missing=spec.get('missing','reject')
    if missing not in ('reject','gap'):raise ValueError('Missing policy must be reject or gap')
    markers=spec.get('missing_markers',['','NA','N/A'])
    xv=[number(r['cells'][xcol]) for r in rows] if mode!='bar' else list(range(len(rows)))
    if mode=='line' and any(a>=b for a,b in zip(xv,xv[1:])):raise ValueError('Line x values must be strictly increasing; no silent reordering')
    if mode=='bar' and (len(rows)>30 or len({r['cells'][xcol] for r in rows})!=len(rows)):
        raise ValueError('Grouped bars require 1 to 30 distinct category labels')
    maps=[];values=[];error_means=[]
    if mode!='bar' and x.get('scale')=='log' and min(xv)<=0:raise ValueError('Log x requires strictly positive values')
    for s in series:
        col=s['column']
        if col not in headers:raise ValueError('Missing source series column: '+col)
        check_unit(col,y.get('unit',''))
        err=s.get('error');ncol=s.get('n_column')
        if ncol and ncol not in headers:raise ValueError('Missing sample-size column')
        if err:
            if err.get('mode') not in ('bounds','delta'):raise ValueError('Error mode must be bounds or delta')
            columns=[err['lower'],err['upper']] if err['mode']=='bounds' else [err['column']]
            if any(c not in headers for c in columns):raise ValueError('Missing error-bar column')
            for c in columns:check_unit(c,y.get('unit',''))
            ev=evidence(root,err['evidence']);meaning=err.get('meaning','')
            if not meaning or meaning not in ev['quote']:raise ValueError('Error-bar meaning must occur in its source definition')
            error_means.append({'series':s['id'],'meaning':meaning,'evidence':ev})
        ys=[];bounds=[]
        for i,r in enumerate(rows):
            raw=r['cells'][col];ident=f'mark-{s["id"]}-{i+1}'
            entry={'id':ident,**source,'row':r['row'],'end_row':r['end_row'],'column':col,'raw':raw,
                   'series':s['label'],'x_column':xcol,'x_raw':r['cells'][xcol],'status':'drawn'}
            if raw.strip() in markers:
                if missing=='reject':raise ValueError('Missing value requires explicit gap policy')
                ys.append(float('nan'));bounds.append(None);entry['status']='missing; gap, not zero';maps.append(entry);continue
            v=number(raw);low=high=v
            if err:
                if err['mode']=='bounds':low=number(r['cells'][err['lower']]);high=number(r['cells'][err['upper']])
                else:
                    delta=number(r['cells'][err['column']])
                    if delta<0:raise ValueError('An uncertainty magnitude cannot be negative')
                    low,high=v-delta,v+delta
                if not low<=v<=high:raise ValueError('Uncertainty bounds do not contain the plotted value')
                entry['error']={'mode':err['mode'],'meaning':err['meaning'],'columns':{c:r['cells'][c] for c in columns},'lower':low,'upper':high}
            if y.get('scale')=='log' and min(v,low,high)<=0:raise ValueError('Log y requires positive values including uncertainty bounds')
            if ncol:
                n=number(r['cells'][ncol])
                if n<=0 or not n.is_integer():raise ValueError('Sample size must be a positive integer from source')
                entry['sample_size']={'column':ncol,'raw':r['cells'][ncol]}
            ys.append(v);bounds.append((low,high));maps.append(entry)
        if not any(math.isfinite(v) for v in ys):raise ValueError('A named series contains no observed values')
        values.append((s,ys,bounds))
    all_y=[v for _,ys,bounds in values for bound in bounds if bound is not None for v in bound]
    for axis,observed in [(x,xv),(y,all_y)]:
        if 'limits' in axis:
            limits=axis['limits']
            if len(limits)!=2 or not all(type(t) in (int,float) and math.isfinite(t) for t in limits) or limits[0]>=limits[1]:raise ValueError('Axis limits must increase')
            if min(observed)<limits[0] or max(observed)>limits[1]:raise ValueError('Axis limits hide observations or error bounds')
            if axis.get('scale')=='log' and limits[0]<=0:raise ValueError('Log axis limits must be positive')
            if mode=='bar' and axis is y and not limits[0]<=0<=limits[1]:raise ValueError('Bar limits must include zero')
    width=number(spec.get('width_mm',180));height=number(spec.get('height_mm',115));dpi=spec.get('dpi',300)
    if not 60<=width<=500 or not 40<=height<=500 or type(dpi)is not int or not 72<=dpi<=600:raise ValueError('Invalid export size or DPI')
    font=spec.get('font','DejaVu Sans');font_path=font_manager.findfont(font,fallback_to_default=False)
    supported=FT2Font(font_path).get_charmap()
    needed=''.join([str(spec.get('title','')),x['label'],x.get('unit',''),y['label'],y.get('unit',''),*labels,
                    *([r['cells'][xcol] for r in rows] if mode=='bar' else [])])
    absent=sorted(set(c for c in needed if not c.isspace() and ord(c) not in supported))
    if absent:raise ValueError('Selected font lacks glyphs: '+''.join(absent)+'; choose an installed source-appropriate font')
    rc={'svg.fonttype':'none','svg.hashsalt':'source-bound-chart','pdf.fonttype':42,'font.family':font,
        'font.size':10,'axes.titlesize':12,'axes.labelsize':10,'legend.fontsize':9,'axes.spines.top':False,'axes.spines.right':False}
    checks=[];colors=['#0072B2','#D55E00','#009E73','#CC79A7','#E69F00','#56B4E9','#000000','#7D5A50']
    with plt.rc_context(rc), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');fig,ax=plt.subplots(figsize=(width/25.4,height/25.4),layout='constrained')
        try:
            for si,(s,ys,bounds) in enumerate(values):
                color=s.get('color',colors[si]);xs=xv if mode!='bar' else [v+(si-(len(series)-1)/2)*.8/len(series) for v in xv]
                if mode=='line':
                    line,=ax.plot(xs,ys,color=color,linewidth=1.4,label=s['label']);line.set_gid('series-'+s['id'])
                else:ax.plot([],[],color=color,marker='o' if mode=='scatter' else 's',linestyle='none',label=s['label'])
                for i,(xx,yy,bound) in enumerate(zip(xs,ys,bounds)):
                    if not math.isfinite(yy):continue
                    ident=f'mark-{s["id"]}-{i+1}'
                    if mode=='bar':artist=ax.bar(xx,yy,width=.75/len(series),color=color)[0]
                    else:artist=ax.scatter([xx],[yy],s=22,color=color,zorder=3)
                    artist.set_gid(ident)
                    if s.get('error'):
                        container=ax.errorbar([xx],[yy],yerr=[[yy-bound[0]],[bound[1]-yy]],fmt='none',ecolor=color,capsize=3,elinewidth=1)
                        for j,part in enumerate([*container.lines[1],*container.lines[2]]):part.set_gid(ident+'-error-'+str(j))
            if mode=='bar':ax.set_xticks(xv,[r['cells'][xcol] for r in rows]);ax.axhline(0,color='#555555',linewidth=.8)
            ax.set_xscale(x.get('scale','linear'));ax.set_yscale(y.get('scale','linear'))
            for axis,method in [(x,ax.set_xlim),(y,ax.set_ylim)]:
                if 'limits' in axis:method(*axis['limits'])
            ax.set_xlabel(x['label']+(f' ({x["unit"]})' if x.get('unit') else ''))
            ax.set_ylabel(y['label']+(f' ({y["unit"]})' if y.get('unit') else ''))
            ax.set_title(spec.get('title',''));ax.legend(frameon=False,loc='best');ax.grid(axis='y',alpha=.18)
            footer=[]
            if error_means:footer.append('Error bars: '+'; '.join(dict.fromkeys(e['meaning'] for e in error_means)))
            sample_sizes={m['sample_size']['raw'] for m in maps if 'sample_size' in m}
            all_sampled=all('sample_size' in m for m in maps if m['status']=='drawn')
            if sample_sizes:
                footer.append('n = '+next(iter(sample_sizes))+' per observed point' if len(sample_sizes)==1 and all_sampled else 'n varies; see source-linked data_map.json' if all_sampled else 'n supplied for selected points; see data_map.json')
            if footer:fig.supxlabel('\n'.join(footer),fontsize=8)
            fig.canvas.draw();renderer=fig.canvas.get_renderer()
            fig.set_layout_engine('none')
            xt=[t for v,t in zip(ax.get_xticks(),ax.get_xticklabels()) if ax.get_xlim()[0]<=v<=ax.get_xlim()[1]]
            yt=[t for v,t in zip(ax.get_yticks(),ax.get_yticklabels()) if ax.get_ylim()[0]<=v<=ax.get_ylim()[1]]
            visible=[t for t in [ax.title,ax.xaxis.label,ax.yaxis.label,*xt,*yt,*ax.get_legend().get_texts(),*fig.texts]
                     if t.get_visible() and t.get_text()]
            clipped=[t.get_text() for t in visible if not fig.bbox.contains(*t.get_window_extent(renderer).get_points()[0])
                     or not fig.bbox.contains(*t.get_window_extent(renderer).get_points()[1])]
            if clipped:raise ValueError('Text outside target figure: '+repr(clipped))
            for i,entry in enumerate(maps):
                if entry['status']!='drawn':continue
                si=labels.index(entry['series']);row=next(n for n,r in enumerate(rows) if r['row']==entry['row'])
                xx=xv[row]+((si-(len(series)-1)/2)*.8/len(series) if mode=='bar' else 0)
                px,py=ax.transData.transform((xx,number(entry['raw'])))
                entry['normalized_plot_position']=[round(px/fig.bbox.width,9),round(1-py/fig.bbox.height,9)]
            fig.savefig(out/'figure.svg',metadata={'Date':None})
            fig.savefig(out/'figure.pdf',metadata={'CreationDate':None,'ModDate':None})
            fig.savefig(out/'figure.png',dpi=dpi)
            if any('Glyph' in str(w.message) or 'constrained_layout' in str(w.message) for w in caught):
                raise ValueError('Font or layout warning requires review')
        finally:plt.close(fig)
    from xml.dom import minidom
    editable=minidom.parse(str(out/'figure.svg'))
    if editable.doctype:editable.removeChild(editable.doctype)
    title_nodes=[n for n in editable.getElementsByTagName('text') if ''.join(c.data for c in n.childNodes if c.nodeType==c.TEXT_NODE)==spec.get('title')]
    if len(title_nodes)==1:title_nodes[0].setAttribute('id','chart-title')
    (out/'figure.svg').write_bytes(editable.toxml(encoding='utf-8'))
    dom=ET.parse(out/'figure.svg');ns={'s':'http://www.w3.org/2000/svg'};ids={e.get('id') for e in dom.iter()}
    if not dom.findall('.//s:text',ns):raise ValueError('Editable SVG text is missing')
    for m in maps:
        if m['status']=='drawn' and m['id'] not in ids:raise ValueError('Source-mapped mark absent from saved SVG')
    view=[float(v) for v in dom.getroot().get('viewBox').split()]
    for m in maps:
        if m['status']!='drawn':continue
        group=next(e for e in dom.iter() if e.get('id')==m['id'])
        use=group.find('.//s:use',ns)
        if use is not None:xx,yy=float(use.get('x')),float(use.get('y'))
        else:
            path=group.find('s:path',ns)
            pairs=re.findall(r'[ML]\s*([-+0-9.eE]+)[ ,]+([-+0-9.eE]+)',path.get('d'))
            xs,ys=zip(*[(float(a),float(b)) for a,b in pairs])
            xx=(min(xs)+max(xs))/2;yy=min(ys) if number(m['raw'])>=0 else max(ys)
        m['native_svg_position_pt']=[xx,yy]
        m['normalized_plot_position']=[xx/view[2],yy/view[3]]
    from PIL import Image
    with Image.open(out/'figure.png') as im:
        pixels=list(im.size)
        if abs(im.width-width/25.4*dpi)>2 or abs(im.height-height/25.4*dpi)>2:raise ValueError('PNG dimensions disagree with requested physical size/DPI')
    save(out/'data_map.json',maps)
    checks=[{'check':'data, series, units, observed error bounds, sample-size fields','result':'pass','scope':'literal source binding; no inference of statistics'},
            {'check':'source-to-SVG named marks and editable text','result':'pass'},
            {'check':'PNG physical dimensions and resolution','result':'pass','pixels':pixels,'dpi':dpi},
            {'check':'scientific interpretation, error-bar meaning, labeling and final visual review','result':'needs review'}]
    save(out/'annotation_check.json',{'checks':checks,'error_meanings':error_means,'significance':'not calculated or added',
            'sample_size':'source-mapped where provided; common n shown or varying n explicitly noted; otherwise not supplied','font':font,'matplotlib':matplotlib.__version__})
    save(out/'chart_spec.json',spec)
    return maps,checks


def run(case_file,spec_file,output):
    root=Path(case_file).resolve().parent;out=Path(output);out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        print('Use a new output directory; existing artifacts will not be mixed or overwritten')
        return 2
    result={'case_id':None,'case_status':'blocked','status':'blocked','artifacts':[],'exceptions':[]};contract_ok=False
    try:
        case=json.loads(Path(case_file).read_text(encoding='utf-8-sig'));result['case_id']=case['case_id']
        if not result['case_id']:raise ValueError('Missing case_id')
        contract=case.get('output_contract',{})
        for k in fields(contract):result.setdefault(k,None)
        save(out/'result.json',result)
        spec=json.loads(Path(spec_file).read_text(encoding='utf-8-sig'))
        maps,checks=build(spec,root,out)
        result.update(case_status='incomplete',status='incomplete',editable_source='figure.svg',export_artifact=['figure.pdf','figure.png'],
            artifacts=['figure.svg','figure.pdf','figure.png','data_map.json','annotation_check.json','chart_spec.json'],
            content_map=maps,compliance_checks=checks,review_required=['Read source definitions and inspect actual PDF/PNG; fulfill all original contract fields.'])
        try:validate(result,contract);contract_ok=True
        except ValueError as exc:result['exceptions'].append(str(exc))
    except Exception as exc:
        result['status']=result['case_status']='blocked'
        result['exceptions'].append(str(exc).replace(str(root),'<case>'))
    save(out/'result.json',result)
    return 0 if result['case_status']=='incomplete' and contract_ok else 2
