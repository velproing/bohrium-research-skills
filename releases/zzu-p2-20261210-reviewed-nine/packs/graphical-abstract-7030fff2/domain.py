import csv
from decimal import Decimal
from art import Scene, elt, txt, rect, wrap, source_rows, unique, TEAL, INK
from units import convert_unit, declaration_in_context, normalized
from comparisons import audit_claim

TASK='graphical_abstract'
ROLES=('problem','method','result','conclusion')
SWATCH=('#1b435a','#527d86','#9ca9a8','#d5d7cb')


def exact_cell(mark, root, scales, quote):
    base=root.resolve(); file=(base/mark['table']).resolve()
    if not file.is_relative_to(base): raise ValueError('source table outside case input')
    idx=mark['record']
    if not isinstance(idx,int) or idx<1: raise ValueError('record is 1-based after CSV header')
    with file.open(encoding='utf-8-sig',newline='') as fp:
        rows=csv.DictReader(fp)
        if not rows.fieldnames or len(set(rows.fieldnames))!=len(rows.fieldnames): raise ValueError('missing or ambiguous column headers')
        row=next((row for n,row in enumerate(rows,1) if n==idx),None)
        if row is None: raise ValueError('source record not found')
        raw=row[mark['column']]; label=row[mark['label_column']]
        row_unit = row[scales['unit_column']] if 'unit_column' in scales else None
        value, printed, provenance = convert_unit(raw, mark['column'], row_unit, scales, quote)
    return {'mark':mark, 'label':str(label), 'printed':printed, 'number':value, 'provenance':provenance}


def make_scene(spec,root):
    by_id=unique(spec['panels']); by_role={p['role']:p for p in by_id.values()}
    if len(by_id)!=4 or set(by_role)!=set(ROLES):
        raise ValueError('provide one evidence-backed panel per role; describe missing inputs explicitly')
    scales=spec.get('magnitude')
    values=[]
    if scales:
        if not isinstance(scales.get('unit'),str) or not scales['unit'].strip(): raise ValueError('quantitative encodings need documented units')
        marks=scales['marks']; unique(marks)
        if not 1<=len(marks)<=6: raise ValueError('use one to six comparable marks with common units')
        if len({(m['table'],m['column']) for m in marks})!=1: raise ValueError('length encodings compare a single column from the same table')
        unit_source=source_rows(scales,root)
        declaration=declaration_in_context(root,unit_source)
        values=[exact_cell(mark,root,scales,declaration) for mark in marks]
    descriptors={}; comparisons=[]
    for role,p in by_role.items():
        def display(text, item, element):
            if role in ('result','conclusion') and scales:
                finding=audit_claim(text,source_rows(item,root),values,scales,root)
                comparisons.append({'element':element,**finding})
                if finding['status']=='needs review':
                    return 'Comparison withheld pending source review.'
                return finding.get('displayed_text',text)
            return text
        shown=display(p['claim'],p,'panel-'+p['id'])
        body=wrap(shown,42)
        labels=[]
        for item in p.get('items',[]):
            label=display(item['label'],item,'item-'+p['id']+'-'+item['id'])
            labels.append((item,wrap(label,38)))
        if len(labels)>3: raise ValueError('too many panel items; use a caption or cite the source ledger')
        unique([i for i,_ in labels])
        need=96+24*len(body)+sum(28+19*(len(lines)-1) for _,lines in labels)
        if role=='result' and scales: need+=50+sum(40+20*len(wrap(v['label'],52)) for v in values)
        descriptors[role]=(body,labels,need,shown)
    W=1100; row1=max(descriptors[r][2] for r in ROLES[:2]); row2=max(descriptors[r][2] for r in ROLES[2:])
    title_lines=wrap(spec['title'],66)
    if len(title_lines)>3: raise ValueError('Use a concise source-supported figure title (at most three lines)')
    title_height=47+29*len(title_lines)
    H=title_height+row1+row2+48
    scene=Scene(W,H,spec['title'])
    for j,line in enumerate(title_lines): txt(scene.labels,32,38+29*j,line,24,font_weight='bold',id='title-'+str(j+1))
    mapping=[]; encoding=[]
    for n,role in enumerate(ROLES):
        p=by_role[role]; x=32+(n%2)*532; y=title_height+(row1+18)*(n//2); w=512; h=(row1,row2)[n//2]
        g=elt(scene.nodes,'g',id='panel-'+p['id']); rect(g,x,y,w,h,'#f4f7f7',rx=8)
        rect(g,x,y,8,h,SWATCH[n],rx=3)
        txt(g,x+22,y+35,f"{n+1}   {p.get('heading',role.title())}",18,font_weight='bold',id='heading-'+p['id'])
        body,items,_,shown=descriptors[role]; yy=y+71
        for j,line in enumerate(body):
            txt(g,x+22,yy,line,18,id=f"claim-{p['id']}-{j+1}"); yy+=24
        mapping.append({'id':'panel-'+p['id'],'role':role,'claim':p['claim'],'displayed':shown,'evidence':source_rows(p,root)})
        for item,lines in items:
            gid=f"item-{p['id']}-{item['id']}"; sub=elt(g,'g',id=gid)
            rect(sub,x+23,yy-6,8,8,TEAL)
            for line in lines: txt(sub,x+43,yy+2,line,16); yy+=19
            yy+=9
            mapping.append({'id':gid,'label':item['label'],'displayed':' '.join(lines),'evidence':source_rows(item,root)})
        if role=='result' and scales:
            unit=normalized(scales.get('display_unit',scales['unit']))
            yy+=10; txt(g,x+22,yy,f"{scales['label']} ({unit})",16,font_weight='bold',id='length-scale')
            mapping.append({'id':'length-scale','field':scales['label'],'unit':unit,'evidence':unit_source})
            numbers=[v['number'] for v in values]
            lo=min(Decimal(0),*numbers); hi=max(Decimal(0),*numbers)
            span=hi-lo or Decimal(1)
            def transform(v): return x+32+300*float((v-lo)/span)
            zero=transform(Decimal(0)); yy+=27
            for datum in values:
                mark,label,raw,val=datum['mark'],datum['label'],datum['printed'],datum['number']
                gid='mark-'+mark['id']; sub=elt(g,'g',id=gid)
                for j,line in enumerate(wrap(label,52)):
                    txt(sub,x+32,yy,line,16,id=gid+'-label-'+str(j+1)); yy+=20
                yy+=3
                end=transform(val); rect(sub,min(zero,end),yy,abs(end-zero),12,TEAL)
                elt(sub,'line',x1=zero,y1=yy-3,x2=zero,y2=yy+15,stroke=INK)
                quantity=f'{raw} {unit}'
                if len(quantity)>19: raise ValueError('Numeric label is too long; choose a documented display unit or a scientific notation formatter')
                txt(sub,x+350,yy+12,quantity,16,id=gid+'-value'); yy+=34
                mapping.append({'id':gid,'table':mark['table'],'record':mark['record'],'column':mark['column'],
                                'label_column':mark['label_column'],'label':label,**datum['provenance']})
            encoding.append({'channel':'bar length from zero','field':scales['label'],'unit':unit,
                             'range':[str(lo),str(hi)],'color':TEAL,'evidence':unit_source})
    verified=sum(row['status']=='verified direct comparison' for row in comparisons)
    pending=sum(row['status']=='needs review' for row in comparisons)
    return scene,mapping,{'panels.json':spec['panels'],'encodings.json':encoding,'comparison_checks.json':comparisons},[
        {'check':'four distinct panels in reading order','result':'pass'},
        {'check':'data values and category names re-read from original table','result':'pass','count':len(values)},
        {'check':'display labels and lengths use values converted from independently sourced units',
         'result':'pass' if values else 'not applicable','count':len(values)},
        {'check':'direct result/conclusion comparisons agree with cited prose and both category values',
         'result':'needs review' if pending else ('pass' if verified else 'not applicable'),
         'verified':verified,'withheld':pending},
        {'check':'role numbers, category labels and printed values retained without color','result':'pass'}]
