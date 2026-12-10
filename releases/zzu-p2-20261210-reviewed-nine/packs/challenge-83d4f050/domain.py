from collections import defaultdict
from measurements import read_measurements
from art import Scene, TEAL, INK, MUTED, elt, rect, txt, wrap, unique, port, route, arrow, source_rows
from relation_evidence import review_relation
from pathway_geometry import label_box, draw_crossings, geometry_report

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
        if 'withhold_reason' in edge:
            reason=edge['withhold_reason']
            if not isinstance(reason,str) or not reason.strip():
                raise ValueError('State why the proposed relation should be withheld')
            evidence=source_rows(edge,root)
        else:
            evidence,reason=review_relation(edge,nodes,zones,root)
        references[key]=evidence
        relation_rows.append({**edge,'drawn':reason is None,'review_reason':reason,'condition':evidence.get('condition'),
                              'review_mode':evidence.get('review_mode','withheld')})
        if reason:
            unresolved.append({'edge':key,'from':edge['from'],'to':edge['to'],
                               'proposed_type':edge['type'],'reason':reason,'evidence':evidence})
        else:
            verified[key]=edge
    edges=verified
    semantic_pending=[{'edge':k,'from':e['from'],'to':e['to'],'type':e['type'],
                       'review_mode':references[k].get('review_mode'),'reason':'Agent-provided interpretation needs independent scientific source-context review.',
                       'evidence':references[k]} for k,e in edges.items()
                      if references[k].get('review_mode') in ('agent_interpretation','human_interpretation')]
    ranks=source_ranks(nodes,edges.values()); occupancy=defaultdict(list)
    for k,n in nodes.items():
        group=n.get('zone','_main')
        if group not in group_ids: raise ValueError('unknown or missing compartment/group for '+k)
        occupancy[(group,ranks[k])].append(k)
    label_lines={k:wrap(n['label'],23) for k,n in nodes.items()}
    measurements=read_measurements(spec.get('measurements', []),nodes,root,zones)
    annotations=defaultdict(list)
    for record in measurements:
        key=record['node']; start=len(annotations[key])+1
        annotations[key].extend(wrap(record['label'],25))
        record['svg_text_ids']=[f'observation-{key}-{i}' for i in range(start,len(annotations[key])+1)]
    h=max(56,max(len(label_lines[k])*21+len(annotations[k])*17 for k in nodes)+16); w=200; gap=80
    columns=spec.get('layout',{}).get('max_columns',3)
    if type(columns)!=int or not 2<=columns<=6:raise ValueError('layout.max_columns must be from 2 to 6')
    W=max(740,92+min(columns,max(ranks.values())+1)*(w+gap))
    feedback=[k for k,e in edges.items() if e.get('feedback') or e['from']==e['to']]
    lanes={k:W+8+18*i for i,k in enumerate(feedback)}
    if feedback:W+=40+18*len(feedback)
    bands=[]; boxes={}; y=82; mapping=[]; legend_items=sorted({e['type'] for e in edges.values()})
    # Within each documented compartment, wrap long rank chains into readable rows.
    # The source compartment order remains unchanged and no location is invented.
    for group in group_ids:
        chunks=sorted({r//columns for (g,r) in occupancy if g==group}) or [0]
        offsets={};cursor=43
        for chunk in chunks:
            offsets[chunk]=cursor
            count=max([len(v) for (g,r),v in occupancy.items() if g==group and r//columns==chunk] or [1])
            cursor+=count*(h+52)+16
        bh=cursor+16; bands.append((group,y,bh))
        for (g,rank),keys in occupancy.items():
            if g!=group: continue
            for i,k in enumerate(keys): boxes[k]=(64+(rank%columns)*(w+gap),y+offsets[rank//columns]+i*(h+52),w,h)
        y+=bh+8
    legend_y=y+35
    scope_y=legend_y+max(1,(len(legend_items)+2)//3)*38+22
    scopes={}
    for k,e in edges.items():
        condition=references[k].get('condition')
        if condition:
            number=len(scopes)+1
            caption=f"[{number}] {nodes[e['from']]['label']} / {e['type']} / {nodes[e['to']]['label']} — {condition}"
            scopes[k]=(number,wrap(caption,max(38,(W-90)//9)))
    review_y=scope_y+sum(22*len(lines)+8 for _,lines in scopes.values())
    H=review_y+(30 if unresolved else 0)+(30 if semantic_pending else 0)+28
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
        if k in lanes: sides=('right','bottom') if e['from']!=e['to'] else ('right','top')
        elif src[0]==dst[0]: sides=('bottom','top') if src[1]<dst[1] else ('top','bottom')
        else: sides=('right','left') if src[0]<dst[0] else ('left','right')
        edge_sides[k]=sides
        for node,side in zip((e['from'],e['to']),sides): incident[node,side].append(k)
    paths={};occupied=[];previous=[];crossings=[];placed_labels=[]
    heading_boxes=[(35,top+3,min(W-70,max(120,len(zones[group]['label'])*9)),27) for group,top,height in bands if group in zones]
    for k,e in sorted(edges.items(),key=lambda item:(item[0] in lanes,-abs(boxes[item[1]['from']][1]-boxes[item[1]['to']][1]),item[0])):
        sides=edge_sides[k]
        def anchor(node,side):
            sharing=incident[node,side]
            return port(boxes[node],side,(sharing.index(k)+1)/(len(sharing)+1))
        start,end=anchor(e['from'],sides[0]),anchor(e['to'],sides[1])
        path=route([*boxes.values(),*heading_boxes],start,end,*sides,occupied=occupied,via_x=lanes.get(k))
        paths[k]=path;occupied.extend(zip(path,path[1:]))
    for k,path in paths.items():
        e=edges[k]
        group=elt(scene.lines,'g',id='edge-'+k)
        elt(group,'title').text=f"{nodes[e['from']]['label']} | {e['type']} | {nodes[e['to']]['label']}"
        crossings.extend(draw_crossings(group,path,previous,k,bands,PALETTE))
        displayed=list(path)
        if STYLES[e['type']][0]=='bar':
            a,b=displayed[-2:];length=abs(b[0]-a[0])+abs(b[1]-a[1])
            if length>7:displayed[-1]=(b[0]-5*(b[0]-a[0])/length,b[1]-5*(b[1]-a[1])/length)
        arrow(group,displayed,*STYLES[e['type']])
        previous.extend((k,a,b) for a,b in zip(path,path[1:]))
        if k in scopes:
            number,lines=scopes[k]
            position=label_box(f'[{number}]',path,[*boxes.values(),*heading_boxes],occupied,placed_labels,W,legend_y-15)
            if position:
                x,yy,bw,bh=position;placed_labels.append(position)
                txt(scene.labels,x+4,yy+15,f'[{number}]',13,id='condition-tag-'+k)
        mapping.append({'id':'edge-'+k,'from':e['from'],'to':e['to'],'type':e['type'],
                        'direction':'undirected' if e['type'] in ('associate','bind') else 'source-to-target',
                        'condition':references[k].get('condition'),
                        'feedback_lane':lanes.get(k),'review_mode':references[k].get('review_mode'),
                        'evidence':references[k]})
    for k,(number,lines) in scopes.items():
        for i,line in enumerate(lines):
            txt(scene.legend,36,scope_y+22*i,line,15,id=f'condition-{k}-{i+1}')
        scope_y+=len(lines)*22+8
    if crossings:
        txt(scene.legend,36,legend_y+max(1,(len(legend_items)+2)//3)*38-5,'Line crossing with a gap: no biological junction.',13)
    for k,n in nodes.items():
        x,top,bw,bh=boxes[k]; grp=elt(scene.nodes,'g',id='node-'+k)
        rect(grp,x,top,bw,bh,'#ffffff',rx=12 if n.get('type')!='complex' else 2,stroke=TEAL,stroke_width=1.7)
        lines=label_lines[k]
        first_y=top+bh/2+6-(len(lines)-1)*10.5-len(annotations[k])*8.5
        for j,line in enumerate(lines):
            txt(grp,x+bw/2,first_y+j*21,line,17,id=f'label-{k}-{j+1}',
                text_anchor='middle',font_style='italic' if n.get('type')=='gene' else 'normal')
        for j,line in enumerate(annotations[k]):
            txt(grp,x+bw/2,first_y+(len(lines)-1)*21+(j+1)*17,line,13,
                id=f'observation-{k}-{j+1}',text_anchor='middle')
        mapping.append({'id':'node-'+k,'label':n['label'],'type':n.get('type'),'zone':n.get('zone'),
                        'aliases':n.get('aliases',[]),'evidence':source_rows(n,root)})
    for j,key in enumerate(legend_items):
        x=45+(j%3)*(W-80)//3; yy=legend_y+(j//3)*38
        g=elt(scene.legend,'g',id='legend-'+key)
        arrow(g,[(x,yy),(x+40,yy)],*STYLES[key])
        txt(g,x+49,yy+5,key,15)
    if unresolved:
        txt(scene.labels,35,review_y+10,f"{len(unresolved)} proposed relation(s) require source review; see relation_review.json.",14)
    if semantic_pending:
        txt(scene.labels,35,review_y+10+(30 if unresolved else 0),f"{len(semantic_pending)} drawn relation(s) use explicit interpretation; scientific review pending.",14)
    geometry=geometry_report(paths,boxes,placed_labels,W,float(spec.get('width_mm',W*25.4/96)))
    geometry.update(feedback_lanes=lanes,crossing_marks=crossings,layout_columns=columns,
                    condition_labels_without_space=len(scopes)-len(placed_labels),
                    printed_height_mm=round(float(spec.get('width_mm',W*25.4/96))*H/W,2),
                    review_modes={k:references[k].get('review_mode') for k in edges})
    tables={'entities.json':list(nodes.values()),'relations.json':relation_rows,'relation_review.json':unresolved,
            'semantic_review_required.json':semantic_pending,
            'layout_review.json':geometry,
            'encodings.json':{k:dict(zip(('terminal','color','dashed','width'),STYLES[k])) for k in legend_items}}
    if zones: tables['zones.json']=list(zones.values())
    if measurements:
        tables['measurements.json']=measurements
        mapping.extend({'id':r['svg_text_ids'][0],'svg_text_ids':r['svg_text_ids'],
                        'annotation':r['label'],'source_cell':r} for r in measurements)
    return scene,mapping,tables,[{'check':'declared endpoints and compartment references','result':'pass'},
                                {'check':'source passages located','result':'pass','count':len(mapping)},
                                {'check':'relation type and endpoint direction supported by the quoted statement',
                                 'result':'needs scientific review' if semantic_pending else 'needs review' if unresolved else 'pass',
                                 'drawn':len(verified),'withheld':len(unresolved)},
                                {'check':'scientific source-context review of explicit interpretations',
                                 'result':'needs scientific review' if semantic_pending else 'not applicable',
                                 'edges':[r['edge'] for r in semantic_pending]},
                                {'check':'source and legend share relation encodings','result':'pass'},
                                {'check':'geometry at requested print width','result':'needs review' if geometry['readability_review_required'] or geometry['node_penetrations'] or geometry['condition_labels_without_space'] else 'pass',
                                 'detail':'layout_review.json; inspect crossings, legends and actual pixels'}]
