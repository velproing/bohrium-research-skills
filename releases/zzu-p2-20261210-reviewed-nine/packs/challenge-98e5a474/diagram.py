"""Editable relationship schematic with explicit terminal geometry and source locators."""
from art import Scene, elt, rect, txt, wrap, unique, source_rows, port, route, arrow, shared_length
import hashlib
import unicodedata
from collections import Counter

TYPES={'activate':('arrow','#15706e',False,'activation'),
       'inhibit':('bar','#a14335',False,'inhibition'),
       'bind':('none','#596676',True,'undirected association'),
       'transport':('arrow','#705098',True,'transport'),
       'flow':('arrow','#15706e',False,'directed flow')}


def draw(spec,root):
    nodes=unique(spec['nodes']); edges=unique([dict(e,id=e.get('id','edge'+str(i))) for i,e in enumerate(spec.get('edges',[]),1)])
    if not 1<=len(nodes)<=30:raise ValueError('Use 1-30 named nodes; split larger diagrams into documented panels')
    groups=unique(spec.get('groups',[]));membership={k:n.get('group') for k,n in nodes.items()}
    if any(g is not None and g not in groups for g in membership.values()):raise ValueError('Undefined source group')
    width=1000;boxes={};bands=[];top=90;mapping=[]
    for group in [*groups,None]:
        keys=[k for k in nodes if membership[k]==group]
        if not keys:continue
        bottom=top+max(1,(len(keys)+2)//3)*135+45
        if group:
            ev=source_rows(groups[group],root);mapping.append({'id':'group-'+group,'evidence':ev,'role':'source-declared group'})
            bands.append((group,top,bottom-top))
        for i,k in enumerate(keys):boxes[k]=(65+(i%3)*310,top+(65 if group else 40)+(i//3)*135,230,70)
        top=bottom+24
    used=sorted({e['type'] for e in edges.values()})
    if any(t not in TYPES for t in used):raise ValueError('Unsupported relation type')
    height=max(top+45+32*((len(used)+2)//3),float(spec.get('canvas_height',0)))
    if height>2500: raise ValueError('Figure is too tall; divide into source-bound panels')
    scene=Scene(width,height,spec.get('title','Source-linked relationship schematic'))
    for i,line in enumerate(wrap(spec.get('title','Relationship schematic'),76)):
        if i>1:raise ValueError('Shorten the figure title; preserve detailed context in the source map')
        txt(scene.labels,35,32+25*i,line,21,font_weight='bold',id='figure-title-'+str(i))
    headers=[]
    for k,y,h in bands:
        label=groups[k]['label']
        if len(wrap(label,70))>1:raise ValueError('Shorten group heading without dropping scientific context')
        g=elt(scene.bg,'g',id='group-'+k);rect(g,30,y,width-60,h,'#eef3f5',rx=10)
        txt(g,45,y+24,label,17,font_weight='bold')
        units=sum(2 if unicodedata.east_asian_width(ch) in ('W','F') else 1 for ch in label)
        headers.append((40,y+7,min(880,units*10+10),22))
    occupied=[]; prior=[]; crossings=[]; shared=[]
    for k,n in nodes.items():
        ev=source_rows(n,root);x,y,w,h=boxes[k]
        g=elt(scene.nodes,'g',id='node-'+k);rect(g,x,y,w,h,'#fff',stroke='#276d78',stroke_width=2,rx=8)
        lines=wrap(n['label'],25)
        if len(lines)>3:raise ValueError('Node label exceeds three lines; supply a short source-supported display name')
        for j,line in enumerate(lines):txt(g,x+w/2,y+h/2+5+(j-(len(lines)-1)/2)*19,line,16,text_anchor='middle',id=f'label-{k}-{j}')
        mapping.append({'id':'node-'+k,'label':n['label'],'group':membership[k],'evidence':ev})
    sides={}; counts=Counter();taken=Counter()
    for k,e in edges.items():
        if e['from'] not in nodes or e['to'] not in nodes or e['from']==e['to']:raise ValueError('Undefined or self-referential endpoint')
        a,b=boxes[e['from']],boxes[e['to']]
        side_a=('bottom' if b[1]>a[1] else 'top') if b[1]!=a[1] else ('right' if b[0]>a[0] else 'left')
        side_b={'left':'right','right':'left','bottom':'top','top':'bottom'}[side_a]
        sides[k]=(side_a,side_b);counts[(e['from'],side_a)]+=1;counts[(e['to'],side_b)]+=1
    for i,(k,e) in enumerate(edges.items(),1):
        ev=source_rows(e,root);side_a,side_b=sides[k]
        def anchor(node,side):
            key=(node,side);taken[key]+=1
            return port(boxes[node],side,taken[key]/(counts[key]+1))
        start,end=anchor(e['from'],side_a),anchor(e['to'],side_b)
        points=route([*boxes.values(),*headers],start,end,side_a,side_b,occupied)
        overlap=sum(shared_length(a,b,c,d) for a,b in zip(points,points[1:]) for c,d in occupied)
        if overlap:shared.append({'edge':k,'length':overlap})
        occupied.extend(zip(points,points[1:]))
        kind,color,dashed,label=TYPES[e['type']]
        if kind=='bar':
            a,b=points[-2:];length=abs(b[0]-a[0])+abs(b[1]-a[1])
            points[-1]=(b[0]+6*(a[0]-b[0])/length,b[1]+6*(a[1]-b[1])/length)
        g=elt(scene.lines,'g',id='edge-'+k);elt(g,'title').text=f"{e['from']} / {label} / {e['to']}"
        for a,b in zip(points,points[1:]):
            horizontal=a[1]==b[1]
            for under,c,d in prior:
                if horizontal==(c[1]==d[1]):continue
                pt=(c[0],a[1]) if horizontal else (a[0],c[1]);axis=0 if horizontal else 1
                if not all(min(p[j],q[j])+5<pt[j]<max(p[j],q[j])-5 for p,q,j in [(a,b,axis),(c,d,1-axis)]):continue
                dx,dy=(0,4) if horizontal else (4,0)
                elt(g,'line',x1=pt[0]-dx,y1=pt[1]-dy,x2=pt[0]+dx,y2=pt[1]+dy,stroke='white',stroke_width=4)
                crossings.append({'over':k,'under':under,'point':pt})
        arrow(g,points,kind=kind,color=color,dashed=dashed)
        prior.extend((k,a,b) for a,b in zip(points,points[1:]))
        mapping.append({'id':'edge-'+k,'from':e['from'],'to':e['to'],'type':e['type'],'points':points,
                        'evidence':ev,'semantic_review':'Source quote is located; interpretation requires source-context review.'})
    for i,t in enumerate(used):
        x=45+310*(i%3);y=top+12+32*(i//3);kind,color,dashed,label=TYPES[t]
        arrow(scene.legend,[(x,y),(x+50,y)],kind=kind,color=color,dashed=dashed)
        txt(scene.legend,x+62,y+5,label,14)
    if crossings:txt(scene.legend,45,height-12,'Crossings with gaps do not form junctions.',13)
    hashes={e['evidence']['file']:hashlib.sha256((root/e['evidence']['file']).read_bytes()).hexdigest() for e in mapping}
    return scene,mapping,{'node_count':len(nodes),'edge_count':len(edges),'legend_types':used,
                         'source_sha256':hashes,'crossings':crossings,'shared_segments':shared,
                         'scientific_review':'required; quote matches do not prove relation semantics'}
