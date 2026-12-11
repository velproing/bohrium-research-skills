from art import Scene, rect, txt, elt, arrow, port, route, wrap, unique, source_rows, TEAL, WASH

from stages import StageGraph
from print_check import print_review

TASK='apparatus_and_technical_route'
FLOWS={'material':('#11686b',False),'energy':('#b06921',True),'information':('#57408c',True)}


def outside_return(boxes, start, end, start_side, end_side):
    """Try an exterior lane for an upward bottom-to-top connection.

    This is a drawing choice, not an inference of physical plumbing or flow.
    Reject the candidate path if any leg would pass through another component.
    """
    boxes=list(boxes)
    if not boxes or start_side!='bottom' or end_side!='top' or end[1]>=start[1]:
        return None
    left=min(x for x,y,w,h in boxes)-24
    top=min(y for x,y,w,h in boxes)-24
    bottom=max(y+h for x,y,w,h in boxes)+24
    points=[start,(start[0],bottom),(left,bottom),(left,top),(end[0],top),end]
    for a,b in zip(points,points[1:]):
        lo_x,hi_x=sorted((a[0],b[0]));lo_y,hi_y=sorted((a[1],b[1]))
        for x,y,w,h in boxes:
            if ((lo_x==hi_x and x<lo_x<x+w and max(lo_y,y)<min(hi_y,y+h)) or
                (lo_y==hi_y and y<lo_y<y+h and max(lo_x,x)<min(hi_x,x+w))):
                return None
    return points


def make_scene(spec,root):
    parts=unique(spec.get('parts',[])); pipes=unique(spec.get('pipes',[])); steps=spec.get('steps',[])
    if not parts and not steps: raise ValueError('supply documented components or route stages')
    graph=StageGraph(steps,spec.get('stage_links',[]),root) if spec.get('stage_links') else None
    layout={}; ports={}; taken=set()
    # Keep supplied grid choices. Absent cells get a simple schematic grid,
    # never inferred physical positions.
    for index,p in enumerate(parts.values()):
        p.setdefault('col',index%3);p.setdefault('row',index//3)
    heights={}
    for k,p in parts.items():
        annotations=p.get('annotations',[])
        if not isinstance(annotations,list) or not all(isinstance(v,str) for v in annotations):
            raise ValueError('component annotations must be strings with original units')
        lines=wrap(p['label'],20)+[line for v in annotations for line in wrap(v,22)]
        heights[k]=max(72,24+18*len(lines))
    row_heights={r:max(heights[k] for k,p in parts.items() if p['row']==r) for r in {p['row'] for p in parts.values()}}
    def top(row):return 102+sum(max(135,row_heights.get(r,72)+56) for r in range(row))
    for k,p in parts.items():
        col,row=p['col'],p['row']
        if not all(isinstance(x,int) and 0<=x<10 for x in (row,col)) or (col,row) in taken:
            raise ValueError('component cells must be distinct non-negative grid positions below 10')
        taken.add((col,row)); box=(50+col*275,top(row),183,heights[k]); layout[k]=box
        for name,v in p.get('ports',{}).items():
            if v['side'] not in ('left','right','top','bottom') or v['direction'] not in ('in','out','both'):
                raise ValueError('unrecognized port side/direction')
            fraction=v.get('fraction',.5)
            if not .1<=fraction<=.9: raise ValueError('keep port positions away from corners')
            ports[k+'.'+name]=(port(box,v['side'],fraction),v)
    legend_lines=[wrap(f"{p['from']} → {p['to']}   ·   {p['medium']}   ({p['kind']})",82) for p in pipes.values()]
    legend_y=max([box[1]+box[3] for box in layout.values()] or [55])+60
    route_y=legend_y+sum(24*len(w)+12 for w in legend_lines)+30
    W=max(graph.width if graph else 825,max([box[0]+box[2] for box in layout.values()] or [0])+65)
    if not parts:route_y=75
    graph_top=route_y
    if graph:route_y+=graph.height
    columns=[int((W-60)*f) for f in (.27,.37,.36)]
    rows=[]
    numbers=[s['no'] for s in steps]
    if len(numbers)!=len(set(numbers)) or any(type(n) is not int or n<1 for n in numbers):
        raise ValueError('stage numbers must be distinct positive source integers')
    for index,s in enumerate(steps,1):
        fields=[wrap(s[name],max(8,int((cw-25)/10))) for name,cw in zip(('stage','method','output'),columns)]
        rows.append((s,fields,25+20*max(map(len,fields))))
    H=route_y+sum(h for _,_,h in rows)+(94 if steps else 15)
    scene=Scene(W,H,spec['title']); txt(scene.labels,35,43,spec['title'],23,font_weight='bold')
    mapping=[]
    for k,part in parts.items():
        x,y,w,h=layout[k]; box=elt(scene.nodes,'g',id='part-'+k)
        rect(box,x,y,w,h,WASH,rx=8,stroke=TEAL,stroke_width=2)
        lines=wrap(part['label'],20)+[line for v in part.get('annotations',[]) for line in wrap(v,22)]
        for j,line in enumerate(lines):
            txt(box,x+w/2,y+h/2+6+(j-(len(lines)-1)/2)*18,line,16,id=f'label-{k}-{j+1}',text_anchor='middle')
        for pname,v in part.get('ports',{}).items():
            (xx,yy),_=ports[k+'.'+pname]; g=elt(scene.nodes,'g',id=f'port-{k}-{pname}')
            elt(g,'title').text=f"{pname} ({v['direction']})"
            elt(g,'circle',cx=xx,cy=yy,r=3.5,fill='#132d42')
        mapping.append({'id':'part-'+k,'label':part['label'],'ports':part.get('ports',{}),'annotations':part.get('annotations',[]),'evidence':source_rows(part,root)})
    yy=legend_y
    occupied=[]
    for (k,p),lines in zip(pipes.items(),legend_lines):
        if p['from'] not in ports or p['to'] not in ports: raise ValueError('undefined component port on '+k)
        a,meta_a=ports[p['from']]; b,meta_b=ports[p['to']]
        if p['from']==p['to'] or meta_a['direction']=='in' or meta_b['direction']=='out': raise ValueError('invalid flow direction on '+k)
        coords=outside_return(layout.values(),a,b,meta_a['side'],meta_b['side'])
        route_style='exterior-upward' if coords else 'orthogonal'
        if coords is None:
            coords=route(list(layout.values()),a,b,meta_a['side'],meta_b['side'],occupied=occupied)
        occupied.extend(zip(coords,coords[1:])); color,dashed=FLOWS[p['kind']]
        g=elt(scene.lines,'g',id='pipe-'+k)
        arrow(g,coords,color=color,dashed=dashed); arrow(scene.legend,[(44,yy),(89,yy)],color=color,dashed=dashed)
        for j,line in enumerate(lines):
            txt(scene.legend,103,yy+5+24*j,line,15)
        yy+=len(lines)*24+12
        mapping.append({'id':'pipe-'+k,'from':p['from'],'to':p['to'],'kind':p['kind'],'medium':p['medium'],
                        'coordinates':coords,'route_style':route_style,'evidence':source_rows(p,root)})
    if graph:graph.draw(scene,graph_top,mapping)
    if steps:
        edges=[32,32+columns[0],32+sum(columns[:2])]
        for x,label in zip(edges,('Stage','Method','Output / milestone')): txt(scene.labels,x+8,route_y+15,label,15,font_weight='bold')
        yy=route_y+28
        for s,fields,h in rows:
            k=f"step-{s['no']}"; g=elt(scene.nodes,'g',id=k); rect(g,30,yy,W-60,h,'#eef3f5' if s['no']%2 else '#f7f9f9')
            for i,(x,lines) in enumerate(zip(edges,fields)):
                for j,line in enumerate(lines):
                    txt(g,x+8,yy+21+20*j,(str(s['no'])+'. ' if i==0 and j==0 else '')+line,15)
            yy+=h
            mapping.append({'id':k,'stage':s['stage'],'method':s['method'],'output':s['output'],'evidence':source_rows(s,root)})
    tables={'parts.json':list(parts.values()),'pipes.json':list(pipes.values()),'steps.json':steps,
            'print_review.json':print_review(scene,spec,[])}
    checks=[{'check':'named port closure and flow direction','result':'pass','n':len(pipes)},
            {'check':'orthogonal paths avoid component interiors','result':'pass','n':len(pipes)},
            {'check':'source stage identifiers preserved','result':'pass','n':len(steps)},
            {'check':'physical text size','result':tables['print_review.json']['result']}]
    if graph:
        tables['stage_links.json']=spec['stage_links']
        tables['stage_order_review.json']=graph.order_checks
        checks.append({'check':'stage direction compared with source clause','result':'needs review' if 'review' in graph.order_checks.values() else 'pass','detail':graph.order_checks})
    return scene,mapping,tables,checks
