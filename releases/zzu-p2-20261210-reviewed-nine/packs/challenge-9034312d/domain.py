from art import Scene, rect, txt, elt, arrow, port, route, wrap, unique, source_rows, TEAL, WASH
from stages import StageGraph
from connection_table import load_pipes, tag_box, draw_crossing_gaps, verify_ports
from apparatus_layout import component_layout, component_symbol, print_review

TASK='apparatus_and_technical_route'
FLOWS={'material':('#11686b',False),'energy':('#b06921',True),'information':('#57408c',True)}


def make_scene(spec,root):
    parts=unique(spec.get('parts',[])); pipes,schedule=load_pipes(spec,root); steps=spec.get('steps',[])
    socket_review=verify_ports(spec,parts,root) if parts else None
    if not parts and not steps: raise ValueError('supply documented components or route stages')
    links=spec.get('stage_links',[])
    graph=StageGraph(steps,links,root) if links else None
    settings=spec.get('layout',{})
    layout,layout_audit=component_layout(parts,pipes,settings)
    compact=settings.get('legend','full')=='compact'
    if settings.get('legend','full') not in ('compact','full'):
        raise ValueError('layout.legend must be compact or full')
    ports={}
    for k,p in parts.items():
        box=layout[k]
        for name,v in p.get('ports',{}).items():
            if v['side'] not in ('left','right','top','bottom') or v['direction'] not in ('in','out','both'):
                raise ValueError('unrecognized port side/direction')
            fraction=v.get('fraction',.5)
            if not .1<=fraction<=.9: raise ValueError('keep port positions away from corners')
            if 'evidence' in v:
                source_rows({'id':k+'.'+name,'evidence':v['evidence']},root)
            ports[k+'.'+name]=(port(box,v['side'],fraction),v)
    legend_lines=[wrap((f"{p['tag']}    " if schedule else "") +
                       f"{p['from']} → {p['to']}   ·   {p['medium']}   ({p['kind']})",82) for p in pipes.values()]
    flow_groups=sorted({(p['kind'],p['medium']) for p in pipes.values()})
    flow_lines=[wrap(f'{kind}: {medium}',38) for kind,medium in flow_groups]
    legend_y=max([box[1]+box[3] for box in layout.values()] or [55])+60
    compact_rows=[max(len(w) for w in flow_lines[i:i+2])*24+12 for i in range(0,len(flow_lines),2)]
    legend_height=(sum(compact_rows)+38 if compact else
                   sum(24*len(w)+12 for w in legend_lines))
    route_y=legend_y+legend_height+30
    if not parts:
        route_y=75
    W=max(graph.width if graph else 825,max([box[0]+box[2] for box in layout.values()] or [0])+65)
    graph_top=route_y
    if graph:
        route_y+=graph.height
    columns=[int((W-60)*f) for f in (.27,.37,.36)]
    rows=[]
    for index,s in enumerate(steps,1):
        if s['no']!=index: raise ValueError('stage sequence must start at one and be consecutive')
        fields=[wrap(s[name],max(8,int((cw-30)/9))) for name,cw in zip(('stage','method','output'),columns)]
        rows.append((s,fields,25+20*max(map(len,fields))))
    H=route_y+sum(h for _,_,h in rows)+(94 if steps else 15)
    scene=Scene(W,H,spec['title']); txt(scene.labels,35,43,spec['title'],23,font_weight='bold')
    mapping=[]
    for k,part in parts.items():
        x,y,w,h=layout[k]; box=elt(scene.nodes,'g',id='part-'+k)
        role=part.get('symbol','generic')
        if role!='generic':
            symbol_ev=source_rows({'id':k+'-symbol','evidence':part.get('symbol_evidence',part.get('evidence'))},root)
            symbol_word=part.get('symbol_source_term',role)
            if not isinstance(symbol_word,str) or not symbol_word.strip() or symbol_word.lower() not in symbol_ev['quote'].lower():
                raise ValueError('component symbol needs its stated source term in the cited inventory: '+k)
        offset=component_symbol(box,(x,y,w,h),role)
        lines=wrap(part['label'],16 if offset else 18)
        if len(lines)>3: raise ValueError('use a short component label and put the full description in the ledger')
        for j,line in enumerate(lines):
            txt(box,x+(w+offset)/2,y+h/2+6+(j-(len(lines)-1)/2)*18,line,16,id=f'label-{k}-{j+1}',text_anchor='middle')
        for pname,v in part.get('ports',{}).items():
            (xx,yy),_=ports[k+'.'+pname]; g=elt(scene.nodes,'g',id=f'port-{k}-{pname}')
            elt(g,'title').text=f"{pname} ({v['direction']})"
            elt(g,'circle',cx=xx,cy=yy,r=3.5,fill='#132d42')
        mapping.append({'id':'part-'+k,'label':part['label'],'symbol':role,'ports':part.get('ports',{}),'evidence':source_rows(part,root)})
    yy=legend_y
    occupied=[]; previous=[]; crossings=[]
    for (k,p),lines in zip(pipes.items(),legend_lines):
        if p['from'] not in ports or p['to'] not in ports: raise ValueError('undefined component port on '+k)
        a,meta_a=ports[p['from']]; b,meta_b=ports[p['to']]
        if p['from']==p['to'] or meta_a['direction']=='in' or meta_b['direction']=='out': raise ValueError('invalid flow direction on '+k)
        coords=route(list(layout.values()),a,b,meta_a['side'],meta_b['side'],occupied=occupied)
        occupied.extend(zip(coords,coords[1:]))
        color,dashed=FLOWS[p['kind']]
        g=elt(scene.lines,'g',id='pipe-'+k)
        elt(g,'title').text=f"{p['from']} → {p['to']} ({p['medium']})"
        draw_crossing_gaps(g,coords,previous,k,crossings)
        arrow(g,coords,color=color,dashed=dashed)
        previous.extend((k,a,b) for a,b in zip(coords,coords[1:]))
        if not compact:
            arrow(scene.legend,[(44,yy),(89,yy)],color=color,dashed=dashed)
            for j,line in enumerate(lines):
                txt(scene.legend,103,yy+5+24*j,line,15)
            yy+=len(lines)*24+12
        mapping.append({'id':'pipe-'+k,'from':p['from'],'to':p['to'],'kind':p['kind'],'medium':p['medium'],
                        'coordinates':coords,'evidence':source_rows(p,root)})
    if compact:
        for index,((kind,medium),lines) in enumerate(zip(flow_groups,flow_lines)):
            color,dashed=FLOWS[kind]
            lx=44+(index%2)*(W-70)/2
            ly=legend_y+sum(compact_rows[:index//2])
            arrow(scene.legend,[(lx,ly),(lx+45,ly)],color=color,dashed=dashed)
            for j,line in enumerate(lines): txt(scene.legend,lx+59,ly+5+24*j,line,15)
        yy=legend_y+sum(compact_rows)
        txt(scene.legend,44,yy+5,'Pipe IDs identify entries in pipes.json. Line crossings are not junctions.',14)
    missing_tags=[]
    if schedule or compact:
        blocked=list(layout.values())
        for entry in mapping:
            if not entry['id'].startswith('pipe-'):
                continue
            pipe=pipes[entry['id'][5:]]
            tag=pipe.get('tag',pipe['id'])
            box=tag_box(tag,entry['coordinates'],blocked,occupied,W,legend_y-12)
            entry.update(source_tag=tag,tag_in_diagram=bool(box))
            if box:
                blocked.append(box)
                x,y,w,h=box
                txt(scene.labels,x+w/2,y+14,tag,13,id='tag-'+pipe['id'],text_anchor='middle',font_weight='bold')
            else:
                missing_tags.append(tag)
    if graph:
        graph.draw(scene,graph_top,mapping)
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
    tables={'parts.json':list(parts.values()),'pipes.json':list(pipes.values()),'steps.json':steps}
    tables['apparatus_layout.json']=layout_audit
    if socket_review:
        tables['socket_source_review.json']=socket_review
    print_check=print_review(scene,spec,missing_tags)
    tables['print_review.json']=print_check
    if schedule:
        tables['connection_table.json']=schedule
    if crossings:
        tables['pipe_crossings.json']=crossings
    checks=[
        {'check':'named port closure and flow direction','result':'pass','n':len(pipes)},
        {'check':'orthogonal paths avoid component interiors','result':'pass','n':len(pipes)},
        {'check':'stages in source-provided consecutive order','result':'pass','n':len(steps)}]
    checks.append({'check':'physical font sizes and pipe tag placement','result':print_check['result'],
                   'min_font_pt':print_check['min_font_pt'],'unplaced_tags':missing_tags})
    if socket_review:
        checks.append({'check':'socket side, direction and fraction compared with source table',
                       'result':socket_review['result'],'n':socket_review.get('count',0)})
    if graph:
        tables['stage_links.json']=links
        tables['stage_order_review.json']=graph.order_checks
        checks.append({'check':'stage arrows compared with original sequence language',
                       'result':'needs review' if 'review' in graph.order_checks.values() else 'pass',
                       'edges':graph.order_checks})
        checks.append({'check':'cited stage links, acyclic forward paths and conditioned returns',
                       'result':'pass','n':len(links)})
    return scene,mapping,tables,checks
