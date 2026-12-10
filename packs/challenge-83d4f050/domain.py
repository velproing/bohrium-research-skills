from collections import defaultdict
from art import Scene, TEAL, INK, MUTED, elt, rect, txt, wrap, unique, port, route, arrow, source_rows
from relation_evidence import review_relation

TASK='biological_mechanism_pathway'
PALETTE=('#edf6f4','#f5f1e7','#eff3f8','#f2edf4')
STYLES={
    'activate':('arrow','#006f72',False,2.7),'inhibit':('bar','#933f35',False,2.7),
    'bind':('none','#6a5489',False,2.4),'modify':('arrow','#70568d',True,2.0),
    'transport':('arrow','#245880',True,3.8),'sequence':('arrow','#455c68',False,2.1),
    'recruit':('arrow','#825027',True,2.2),'associate':('none','#455c68',True,2.0),
}


def source_ranks(nodes,edges):
    """Longest forward path in the acyclic part; explicit ranks override for known feedback cycles."""
    incoming={n:0 for n in nodes}; children=defaultdict(list); rank={n:0 for n in nodes}
    for e in edges:
        if e['type'] in ('bind','associate') or e.get('feedback'): continue
        a,b=e['from'],e['to']
        children[a].append(b); incoming[b]+=1
    ready=[n for n in nodes if incoming[n]==0]
    for a in ready:
        for b in children[a]:
            rank[b]=max(rank[b],rank[a]+1); incoming[b]-=1
            if incoming[b]==0: ready.append(b)
    if len(ready)!=len(nodes) and not all('rank' in n for n in nodes.values()):
        raise ValueError('rank cycle: mark sourced feedback edge(s) or give each node a layout rank')
    actual={k:n.get('rank',rank[k]) for k,n in nodes.items()}
    if not all(isinstance(v,int) and 0<=v<=15 for v in actual.values()): raise ValueError('invalid layout ranks')
    compact={v:i for i,v in enumerate(sorted(set(actual.values())))}
    return {k:compact[v] for k,v in actual.items()}


def make_scene(spec,root):
    nodes=unique(spec['nodes']); edges=unique(spec['edges'])
    if not nodes or len(nodes)>40 or len(edges)>100: raise ValueError('split dense figure; maximum 40 nodes and 100 edges per panel')
    for e in edges.values():
        if e['from'] not in nodes or e['to'] not in nodes or e['type'] not in STYLES:
            raise ValueError('undefined endpoint or unknown relation type')
    is_bio=TASK=='biological_mechanism_pathway'
    zones=unique(spec.get('zones',[]))
    if is_bio and not zones: raise ValueError('provide documented compartments, or an explicit unlocalized band with the source locator')
    group_ids=list(zones) or ['_main']
    relation_rows=[]; unresolved=[]; verified={}; references={}
    for key,edge in edges.items():
        evidence,reason=review_relation(edge,nodes,zones,root)
        references[key]=evidence
        relation_rows.append({**edge,'drawn':reason is None,'review_reason':reason,'condition':evidence.get('condition')})
        if reason:
            unresolved.append({'edge':key,'from':edge['from'],'to':edge['to'],
                               'proposed_type':edge['type'],'reason':reason,'evidence':evidence})
        else:
            verified[key]=edge
    edges=verified
    ranks=source_ranks(nodes,edges.values()); occupancy=defaultdict(list)
    for k,n in nodes.items():
        group=n.get('zone','_main')
        if group not in group_ids: raise ValueError('unknown or missing compartment/group for '+k)
        occupancy[(group,ranks[k])].append(k)
    label_lines={k:wrap(n['label'],23) for k,n in nodes.items()}
    h=max(56,max(map(len,label_lines.values()))*21+16); w=200; gap=80
    W=max(740,92+(max(ranks.values())+1)*(w+gap))
    bands=[]; boxes={}; y=82; mapping=[]; legend_items=sorted({e['type'] for e in edges.values()})
    for group in group_ids:
        occupied=max([len(v) for (g,r),v in occupancy.items() if g==group] or [1])
        bh=60+occupied*(h+44); bands.append((group,y,bh))
        for (g,rank),keys in occupancy.items():
            if g!=group: continue
            for i,k in enumerate(keys): boxes[k]=(64+rank*(w+gap),y+43+i*(h+44),w,h)
        y+=bh+8
    legend_y=y+35
    scope_y=legend_y+max(1,(len(legend_items)+2)//3)*38
    scopes={}
    for k,e in edges.items():
        condition=references[k].get('condition')
        if condition:
            number=len(scopes)+1
            caption=f"[{number}] {nodes[e['from']]['label']} / {e['type']} / {nodes[e['to']]['label']} — {condition}"
            scopes[k]=(number,wrap(caption,max(38,(W-90)//9)))
    review_y=scope_y+sum(22*len(lines)+8 for _,lines in scopes.values())
    H=review_y+(30 if unresolved else 0)+28
    scene=Scene(W,H,spec['title'])
    txt(scene.labels,32,45,spec['title'],22,font_weight='bold')
    for i,(group,top,height) in enumerate(bands):
        rect(scene.bg,24,top,W-48,height,PALETTE[i%len(PALETTE)],rx=8)
        if group in zones:
            z=zones[group]; txt(scene.bg,41,top+24,z['label'],16,font_weight='bold',id='zone-'+group)
            mapping.append({'id':'zone-'+group,'label':z['label'],'evidence':source_rows(z,root)})
    incident=defaultdict(list); edge_sides={}
    for k,e in edges.items():
        src,dst=boxes[e['from']], boxes[e['to']]
        if e['from']==e['to']: sides=('right','top')
        elif src[0]==dst[0]: sides=('bottom','top') if src[1]<dst[1] else ('top','bottom')
        else: sides=('right','left') if src[0]<dst[0] else ('left','right')
        edge_sides[k]=sides
        for node,side in zip((e['from'],e['to']),sides): incident[node,side].append(k)
    for k,e in edges.items():
        sides=edge_sides[k]
        def anchor(node,side):
            sharing=incident[node,side]
            return port(boxes[node],side,(sharing.index(k)+1)/(len(sharing)+1))
        start,end=anchor(e['from'],sides[0]),anchor(e['to'],sides[1])
        path=route(list(boxes.values()),start,end,*sides)
        group=elt(scene.lines,'g',id='edge-'+k)
        elt(group,'title').text=f"{nodes[e['from']]['label']} | {e['type']} | {nodes[e['to']]['label']}"
        arrow(group,path,*STYLES[e['type']])
        if k in scopes:
            number,lines=scopes[k]
            p,q=max(zip(path,path[1:]), key=lambda pq:abs(pq[0][0]-pq[1][0])+abs(pq[0][1]-pq[1][1]))
            mx,my=(p[0]+q[0])/2,(p[1]+q[1])/2
            txt(scene.labels,mx+5,my-5,f'[{number}]',13,id='condition-tag-'+k)
            for i,line in enumerate(lines):
                txt(scene.legend,36,scope_y+22*i,line,15,id=f'condition-{k}-{i+1}')
            scope_y+=len(lines)*22+8
        mapping.append({'id':'edge-'+k,'from':e['from'],'to':e['to'],'type':e['type'],
                        'direction':'undirected' if e['type'] in ('associate','bind') else 'source-to-target',
                        'condition':references[k].get('condition'),
                        'evidence':references[k]})
    for k,n in nodes.items():
        x,top,bw,bh=boxes[k]; grp=elt(scene.nodes,'g',id='node-'+k)
        rect(grp,x,top,bw,bh,'#ffffff',rx=12 if n.get('type')!='complex' else 2,stroke=TEAL,stroke_width=1.7)
        lines=label_lines[k]
        for j,line in enumerate(lines):
            txt(grp,x+bw/2,top+bh/2+6+(j-(len(lines)-1)/2)*21,line,17,id=f'label-{k}-{j+1}',
                text_anchor='middle',font_style='italic' if n.get('type')=='gene' else 'normal')
        mapping.append({'id':'node-'+k,'label':n['label'],'type':n.get('type'),'zone':n.get('zone'),
                        'aliases':n.get('aliases',[]),'evidence':source_rows(n,root)})
    for j,key in enumerate(legend_items):
        x=45+(j%3)*(W-80)//3; yy=legend_y+(j//3)*38
        g=elt(scene.legend,'g',id='legend-'+key)
        arrow(g,[(x,yy),(x+40,yy)],*STYLES[key])
        txt(g,x+49,yy+5,key,15)
    if unresolved:
        txt(scene.labels,35,review_y+10,f"{len(unresolved)} proposed relation(s) require source review; see relation_review.json.",14)
    tables={'entities.json':list(nodes.values()),'relations.json':relation_rows,'relation_review.json':unresolved,
            'encodings.json':{k:dict(zip(('terminal','color','dashed','width'),STYLES[k])) for k in legend_items}}
    if zones: tables['zones.json']=list(zones.values())
    return scene,mapping,tables,[{'check':'declared endpoints and compartment references','result':'pass'},
                                {'check':'source passages located','result':'pass','count':len(mapping)},
                                {'check':'relation type and endpoint direction supported by the quoted statement',
                                 'result':'needs review' if unresolved else 'pass',
                                 'drawn':len(verified),'withheld':len(unresolved)},
                                {'check':'source and legend share relation encodings','result':'pass'}]
