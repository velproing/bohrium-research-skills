import csv
from decimal import Decimal
from art import Scene, elt, txt, rect, wrap, source_rows, unique, TEAL, INK

TASK='graphical_abstract'
ROLES=('problem','method','result','conclusion')
SWATCH=('#1b435a','#527d86','#9ca9a8','#d5d7cb')


def exact_cell(mark, root):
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
        value=Decimal(raw)
        if not value.is_finite(): raise ValueError('non-finite data')
    return str(label),raw,value


def make_scene(spec,root):
    if spec.get('layout')!='classic':
        from story import make_scene as draw
        return draw(spec,root)
    if (spec.get('magnitude') or {}).get('interval') or any(p.get('steps') for p in spec['panels']):
        raise ValueError('classic layout cannot express intervals or ordered method steps')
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
        for mark in marks: values.append((mark,*exact_cell(mark,root)))
    descriptors={}
    for role,p in by_role.items():
        body=wrap(p['claim'],42)
        labels=[(i,wrap(i['label'],38)) for i in p.get('items',[])]
        if len(labels)>3: raise ValueError('too many panel items; use a caption or cite the source ledger')
        unique([i for i,_ in labels])
        need=96+24*len(body)+sum(28+19*(len(lines)-1) for _,lines in labels)
        if role=='result' and scales: need+=72+46*len(values)
        descriptors[role]=(body,labels,need)
    W=1100; row1=max(descriptors[r][2] for r in ROLES[:2]); row2=max(descriptors[r][2] for r in ROLES[2:])
    H=100+row1+row2+54
    scene=Scene(W,H,spec['title']); txt(scene.labels,32,44,spec['title'],24,font_weight='bold')
    mapping=[]; encoding=[]
    for n,role in enumerate(ROLES):
        p=by_role[role]; x=32+(n%2)*532; y=75+(row1+18)*(n//2); w=512; h=(row1,row2)[n//2]
        g=elt(scene.nodes,'g',id='panel-'+p['id']); rect(g,x,y,w,h,'#f4f7f7',rx=8)
        rect(g,x,y,8,h,SWATCH[n],rx=3)
        txt(g,x+22,y+35,f"{n+1}   {p.get('heading',role.title())}",18,font_weight='bold',id='heading-'+p['id'])
        body,items,_=descriptors[role]; yy=y+71
        for j,line in enumerate(body):
            txt(g,x+22,yy,line,18,id=f"claim-{p['id']}-{j+1}"); yy+=24
        mapping.append({'id':'panel-'+p['id'],'role':role,'claim':p['claim'],'evidence':source_rows(p,root)})
        for item,lines in items:
            gid=f"item-{p['id']}-{item['id']}"; sub=elt(g,'g',id=gid)
            rect(sub,x+23,yy-6,8,8,TEAL)
            for line in lines: txt(sub,x+43,yy+2,line,15); yy+=19
            yy+=9
            mapping.append({'id':gid,'label':item['label'],'evidence':source_rows(item,root)})
        if role=='result' and scales:
            unit=scales['unit']; yy+=10; txt(g,x+22,yy,f"{scales['label']} ({unit})",15,font_weight='bold',id='length-scale')
            unit_source=source_rows(scales,root)
            mapping.append({'id':'length-scale','field':scales['label'],'unit':unit,'evidence':unit_source})
            lo=min(Decimal(0),*(v for _,_,_,v in values)); hi=max(Decimal(0),*(v for _,_,_,v in values))
            span=hi-lo or Decimal(1)
            def transform(v): return x+32+235*float((v-lo)/span)
            zero=transform(Decimal(0)); yy+=27
            for mark,label,raw,val in values:
                gid='mark-'+mark['id']; sub=elt(g,'g',id=gid)
                end=transform(val); rect(sub,min(zero,end),yy,abs(end-zero),12,TEAL)
                elt(sub,'line',x1=zero,y1=yy-3,x2=zero,y2=yy+15,stroke=INK)
                txt(sub,x+285,yy+11,f'{label}  {raw} {unit}',14); yy+=45
                mapping.append({'id':gid,'table':mark['table'],'record':mark['record'],'column':mark['column'],
                                'label_column':mark['label_column'],'label':label,'value':raw,'unit':unit})
            encoding.append({'channel':'bar length from zero','field':scales['label'],'unit':unit,
                             'range':[str(lo),str(hi)],'color':TEAL,'evidence':unit_source})
    return scene,mapping,{'panels.json':spec['panels'],'encodings.json':encoding},[
        {'check':'four distinct panels in reading order','result':'pass'},
        {'check':'data values and category names re-read from original table','result':'pass','count':len(values)},
        {'check':'role numbers, category labels and printed values retained without color','result':'pass'}]
