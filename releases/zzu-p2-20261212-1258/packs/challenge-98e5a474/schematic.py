"""Editable groups and typed edges; optional live CSV joins use stable keys, never row order."""
import csv
import hashlib
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from routing import Scene, elt, rect, txt, arrow, port, route, shared_length, source_rows, extract

REL = {
    'flow': ('arrow', '#344f62', False, 'Flow'),
    'transport': ('arrow', '#096985', True, 'Transport'),
    'activate': ('arrow', '#08725f', False, 'Activation'),
    'inhibit': ('bar', '#a43a31', False, 'Inhibition'),
    'bind': ('none', '#6d5480', False, 'Binding / association'),
    'sequence': ('arrow', '#735016', True, 'Sequence'),
    'modify': ('arrow', '#6641a3', True, 'Modification'),
}


def width(s, size):
    try:
        import fitz
        return sum(fitz.get_text_length(c, fontname='helv', fontsize=size) if ord(c)<256 else size
                   for c in s) * 1.06
    except ImportError:
        return sum(1 if unicodedata.east_asian_width(c) in 'WF' or c in 'MW' else .69 for c in s)*size


def wrap(label, maximum, size):
    text = str(label).strip()
    if not text:
        raise ValueError('Empty node label')
    result = []
    for line in text.splitlines():
        line = line.strip()
        while width(line, size) > maximum:
            lo, hi = 1, len(line)
            while hi-lo > 1:
                i = (hi+lo)//2
                if width(line[:i], size) <= maximum: lo = i
                else: hi = i
            pos = line.rfind(' ', 0, lo+1)
            if pos < lo//2: pos = lo
            result.append(line[:pos].strip())
            line = line[pos:].strip()
        if line: result.append(line)
    return result


def index(items, family):
    result = {}
    for i, item in enumerate(items, 1):
        key = str(item.get('id', i if family=='edge' else '')).strip()
        if not key or key in result or any(c.isspace() or c in '<>"#' for c in key):
            raise ValueError('Missing, duplicate or unsafe '+family+' ID: '+key)
        result[key] = item
    return result


def join_table(spec, nodes, root):
    """Select only requested nodes. Explicit class-to-colour mapping prevents row-order drift."""
    cfg = spec.get('table')
    if cfg is None:
        if any('row_key' in n for n in nodes.values()): raise ValueError('Missing table for row_key')
        return {}, {}, {}
    path = (root/cfg['file']).resolve()
    if not path.is_relative_to(root.resolve()): raise ValueError('Table must be inside case root')
    fields = [cfg[k] for k in ('key','value','unit','category')]
    if len(set(fields))!=4:raise ValueError('Distinct key, value, unit and category columns required')
    data, used, joined = {}, {}, {}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')
        names=reader.fieldnames or []
        if len(names)!=len(set(names)) or set(fields)-set(names):raise ValueError('Missing or repeated table columns')
        for record,r in enumerate(reader,2):
            if None in r or any(r[k] is None for k in fields):raise ValueError('Ragged source table')
            key=r[fields[0]].strip()
            if not key or key in data:raise ValueError('Missing or duplicate source row key '+key)
            data[key]=(record,r)
    for ident,node in nodes.items():
        if 'row_key' not in node: continue
        key=str(node['row_key']).strip()
        if key not in data:raise ValueError('No source row for node '+ident)
        record,row=data[key]
        value,unit,category=[row[f].strip() for f in fields[1:]]
        if not value or not unit or not category:raise ValueError('Missing measurement, unit or category for '+key)
        if value.lower() in {'nan','inf','-inf','+inf','null','none','n/a'}:raise ValueError('Missing/nonfinite value for '+key)
        color=cfg['palette'].get(category,'')
        if not re.fullmatch('#[0-9a-fA-F]{6}',color):raise ValueError('No valid palette swatch for '+category)
        if any(c!=category and v.lower()==color.lower() for c,v in used.items()):
            raise ValueError('Categories share a swatch; use distinct colours')
        used[category]=color
        joined[ident]={'file':cfg['file'],'record_including_header':record,'key':key,'columns':fields,
                       'value':value,'unit':unit,'category':category,'color':color}
    if not joined:raise ValueError('Table has no row_key references')
    return joined, {k:used[k] for k in cfg['palette'] if k in used}, {
        'file':cfg['file'],'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'unused_row_keys':sorted(set(data)-{d['key'] for d in joined.values()})}


def draw(spec, root, out):
    extract.cache_clear()
    nodes=index(spec['nodes'],'node')
    edges=index(spec.get('edges',[]),'edge')
    groups=index(spec.get('groups',[]),'group')
    if not 1<=len(nodes)<=30:raise ValueError('Use 1–30 nodes per figure')
    joined,classes,table=join_table(spec,nodes,root)
    source_hashes,manual={},[]
    def cite(key,item):
        ev=item.get('evidence')
        if isinstance(ev,dict):
            verified=source_rows(item,root)
            source_hashes[ev['file']]=hashlib.sha256((root/ev['file']).read_bytes()).hexdigest()
            return verified
        manual.append(key)
        return {'locator':item.get('source'),'quote':ev,'match':'not verified'}
    if table:source_hashes[table['file']]=table['sha256']
    rows,boxes,bands,header_boxes={}, {}, [], []
    types=list(dict.fromkeys(e['type'] for e in edges.values()))
    if set(types)-set(REL):raise ValueError('Use an explicit native encoding for unsupported relation types')
    for ident,n in nodes.items():
        if n.get('group') is not None and str(n['group']) not in groups:raise ValueError('Unknown membership for '+ident)
        rows[ident]=wrap(n['label'],222,18)
        if len(rows[ident])>6:raise ValueError('Split long labels into reviewed short names and captions')
        if ident in joined:
            d=joined[ident]
            if width(d['value']+' '+d['unit'],16)>176:raise ValueError('Measurement needs a wider node')
    title=wrap(spec.get('title','Relationship schematic'),897,24)
    if len(title)>3:raise ValueError('Title should be shortened or split into captions')
    top=52+28*len(title)
    node_h=max(78,max(22*len(rows[k])+32+(25 if k in joined else 0) for k in nodes))
    layout_row=0
    for gid in [*groups,None]:
        keys=[k for k,n in nodes.items() if (str(n['group']) if n.get('group') is not None else None)==gid]
        if not keys:
            if gid is not None:raise ValueError('Empty source group '+gid)
            continue
        start=top
        if gid is not None:
            heading=groups[gid]['label']
            if width(heading,18)>818:raise ValueError('Shorten group heading or reflow it natively')
            header_boxes.append((43,top+9,width(heading,18)+30,24))
            top+=70
        else: top+=23
        for i in range(0,len(keys),3):
            chunk=keys[i:i+3]
            if layout_row%2 and spec.get('snake',True):chunk=chunk[::-1]
            left=(1000-((len(chunk)-1)*314+244))/2
            for j,k in enumerate(chunk):boxes[k]=(left+j*314,top,244,node_h)
            top+=node_h+68;layout_row+=1
        top-=32
        if gid is not None:bands.append((gid,start,top-start))
        top+=20
    legend_y=top+15
    caption_y=legend_y+36*(math.ceil(len(classes)/3)+math.ceil(len(types)/3))
    captions={}
    for k,e in edges.items():
        a,b=str(e['from']),str(e['to'])
        if a not in boxes or b not in boxes or a==b:raise ValueError('Unknown or self endpoint on '+k)
        details=[str(e[key]) for key in ('label','condition','qualifier','uncertainty','compartment') if e.get(key)]
        if details:
            caption=f"{nodes[a]['label']} / {REL[e['type']][3]} / {nodes[b]['label']}    |    "+' · '.join(details)
            captions[k]=wrap(caption,890,16)
    height=max(float(spec.get('canvas_height',0)),caption_y+23*sum(map(len,captions.values()))+39)
    physical=float(spec.get('width_mm',180))
    if not (30<=physical<=600 and 100<=height<=4000):raise ValueError('Invalid page geometry; divide large figures into panels')
    scene=Scene(1000,height,' '.join(title))
    scene.svg.set('width',f'{physical}mm');scene.svg.set('height',f'{physical*height/1000}mm')
    scene.svg.set('font-family',str(spec.get('font_family','sans-serif')))
    for i,line in enumerate(title):txt(scene.labels,36,38+i*28,line,24,id='title-'+str(i),font_weight='bold')
    marks=[]
    for gid,y,h in bands:
        n=groups[gid];ident='group-'+gid;g=elt(scene.bg,'g',id=ident)
        rect(g,25,y,950,h,'#eff4f6',rx=12)
        txt(g,47,y+28,n['label'],18,id='heading-'+gid,font_weight='bold')
        ev=cite(ident,n);marks.append({'id':ident,'label':n['label'],'source':ev.get('file',n.get('source')),'evidence':ev})
    for k,n in nodes.items():
        x,y,w,h=boxes[k];ident='node-'+k
        g=elt(scene.nodes,'g',id=ident);rect(g,x,y,w,h,'#ffffff',rx=7,stroke='#476777',stroke_width=1.7)
        lines=rows[k];mid=y+h/2-(12 if k in joined else 0)
        for j,line in enumerate(lines):
            txt(g,x+w/2,mid+6+(j-(len(lines)-1)/2)*22,line,18,text_anchor='middle',id=f'label-{k}-{j}')
        if k in joined:
            d=joined[k];i=list(classes).index(d['category'])+1
            rect(g,x+10,y+8,24,5,d['color'],rx=2,id='swatch-'+k)
            txt(g,x+w/2,mid+6+(len(lines)-1)*11+25,d['value']+' '+d['unit'],16,text_anchor='middle',id='quantity-'+k)
            txt(g,x+12,y+h-11,str(i),15,id='class-'+k)
        ev=cite(ident,n)
        marks.append({'id':ident,'label':n['label'],'group':n.get('group'),'box':boxes[k],
                      'source':ev.get('file',n.get('source')),'evidence':ev,'measurement':joined.get(k)})
    sides,counts,taken={},Counter(),Counter()
    opposite={'top':'bottom','bottom':'top','left':'right','right':'left'}
    for k,e in edges.items():
        a,b=str(e['from']),str(e['to'])
        p,q=boxes[a],boxes[b]
        side=('bottom' if p[1]<q[1] else 'top') if p[1]!=q[1] else ('right' if p[0]<q[0] else 'left')
        start,end=e.get('ports',[side,opposite[side]])
        if start not in opposite or end not in opposite:raise ValueError('Invalid endpoint port on '+k)
        sides[k]=[(a,start),(b,end)]
        counts.update(sides[k])
    occupied=[];crossings=[];shared=[]
    for k,e in edges.items():
        pt=[]
        for key in sides[k]:
            taken[key]+=1
            pt.append(port(boxes[key[0]],key[1],taken[key]/(counts[key]+1)))
        a,b=sides[k]
        points=route([*boxes.values(),*header_boxes],*pt,a[1],b[1],[(p,q) for _,p,q in occupied])
        kind,color,dash,label=REL[e['type']]
        if kind=='bar':
            u,v=points[-2:];length=math.dist(u,v)
            points[-1]=tuple(v[i]+5*(u[i]-v[i])/length for i in (0,1))
        ident='edge-'+k;g=elt(scene.lines,'g',id=ident)
        elt(g,'title').text=f"{a[0]} / {label} / {b[0]}"
        for u,v in zip(points,points[1:]):
            for prior,p,q in occupied:
                overlap=shared_length(u,v,p,q)
                if overlap:shared.append([prior,k,overlap])
                horizontal=u[1]==v[1]
                if horizontal==(p[1]==q[1]):continue
                x,y=(p[0],u[1]) if horizontal else (u[0],p[1])
                if all(math.dist((x,y),m)+math.dist((x,y),n)<=math.dist(m,n)+.001 and min(math.dist((x,y),m),math.dist((x,y),n))>4 for m,n in [(u,v),(p,q)]):
                    elt(g,'circle',cx=x,cy=y,r=4.5,fill='white')
                    crossings.append([prior,k,x,y])
        arrow(g,points,kind=kind,color=color,dashed=dash)
        occupied.extend((k,u,v) for u,v in zip(points,points[1:]))
        ev=cite(ident,e)
        marks.append({'id':ident,'from':a[0],'to':b[0],'type':e['type'],'ports':[a[1],b[1]],'points':points,
                      'caption':captions.get(k,[]),'source':ev.get('file',e.get('source')),'evidence':ev})
    for k,lines in captions.items():
        for i,line in enumerate(lines):
            txt(scene.labels,46,caption_y,line,16,id='caption-'+k+'-'+str(i))
            caption_y+=23
    for i,(name,color) in enumerate(classes.items()):
        if width(name,16)>230:raise ValueError('Legend category needs a wider column')
        x=46+312*(i%3);y=legend_y+36*(i//3)
        g=elt(scene.legend,'g',id='category-'+str(i+1))
        rect(g,x,y-9,25,9,color,rx=2)
        txt(g,x+35,y+1,str(i+1)+'  '+name,16)
    legend_y+=36*math.ceil(len(classes)/3)
    for i,t in enumerate(types):
        x=46+312*(i%3);y=legend_y+36*(i//3)
        kind,color,dash,label=REL[t];g=elt(scene.legend,'g',id='legend-'+t)
        arrow(g,[(x,y),(x+43,y)],kind,color,dash)
        txt(g,x+56,y+5,label,16)
    if crossings:txt(scene.legend,46,height-17,'A gap at a crossing denotes no junction.',14)
    # Some PDF engines ignore inherited font-family on the root SVG.
    for el in scene.svg.iter('text'):
        el.set('font-family',scene.svg.get('font-family'))
    ids=[e.get('id') for e in scene.svg.iter() if e.get('id')]
    if len(set(ids))!=len(ids):raise ValueError('Generated SVG ID collision; use distinct simple names')
    ET.ElementTree(scene.svg).write(out/'figure.svg',encoding='utf-8',xml_declaration=True)
    review={'source_sha256':source_hashes,'unverified_locators':manual,'width_mm':physical,'height_mm':physical*height/1000,
            'legend':dict(classes),'relations_in_legend':types,'table':table,'nonjunction_crossings':crossings,
            'shared_segments_to_review':shared,'note':'Quote presence and uniquely keyed data joins do not establish the scientific interpretation. Inspect directions and full source context.'}
    return marks,review
