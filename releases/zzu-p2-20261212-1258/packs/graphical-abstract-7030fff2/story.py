"""Editable, single-page abstract with a shared data axis and a sourced method route."""
import json
from decimal import Decimal
from functools import lru_cache
from art import Scene, elt, txt, rect, arrow, source_rows, unique, INK, TEAL
from quantities import read_series, axis, digest

ROLES=('problem','method','result','conclusion')
LINE='#ccd9dd'
MUTED='#3b5865'


@lru_cache(maxsize=4096)
def advance(c, bold):
    if ord(c)>=0x2e80: return 1.04
    try:
        import fitz
        return max(fitz.get_text_length(c,fontname=f,fontsize=1) for f in
                   (('hebo','tibo') if bold else ('helv','tiro'))) or .7
    except Exception:return .95 if c.isupper() else .7


def wrap(value, width, size, bold=False):
    value=str(value).strip()
    if not value: raise ValueError('missing display text')
    # Never discard a long token. Prefer natural breaks, then split to fit the same box.
    lines=[]
    for line in value.splitlines():
        line=' '.join(line.split())
        while line:
            total=0; cut=0; last=0
            for c in line:
                total+=advance(c,bold)*size
                if total>width*.96:break
                cut+=1
                if c.isspace() or c in '-，。；、':last=cut
            if cut<len(line) and last>0:cut=last
            cut=max(1,cut)
            if line[:cut].strip():lines.append(line[:cut].strip())
            line=line[cut:].strip()
    return lines


def text(group,x,y,s,size,color=INK,**kw):
    t=txt(group,x,y,s,size,**kw); t.set('fill',color); return t


def rule(g,x1,y1,x2,y2,color=LINE,w=1.4,**kw):
    return elt(g,'line',x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=w,**kw)


def number(v):
    if v==0:return '0'
    return format(v.normalize(),'f') if -3<=v.adjusted()<=4 else format(v.normalize(),'E')


def make_scene(spec, root):
    panels=unique(spec['panels']);by_role={p['role']:p for p in panels.values()}
    if len(panels)!=4 or set(by_role)!=set(ROLES): raise ValueError('provide one source-backed panel per role')
    scale=spec.get('magnitude');entries,measure=read_series(scale,root)
    width=1100;scene=Scene(width,100,spec['title']); mapping=[];encoding=[];steps_map=[]
    scene.svg.set('font-family','Helvetica, Arial, sans-serif')
    bg=next(iter(scene.bg));title_lines=wrap(spec['title'],1025,31,True)
    y=49; title_id='title-1'
    for i,line in enumerate(title_lines):
        text(scene.labels,36,y,line,31,font_weight='bold',id='title-'+str(i+1));y+=37
    if spec.get('title_evidence'):
        mapping.append({'id':title_id,'title':spec['title'],'evidence':source_rows({'evidence':spec['title_evidence']},root)})
    else:
        mapping.append({'id':title_id,'title':spec['title'],'role':'editorial heading','based_on':['panel-'+by_role[r]['id'] for r in ROLES]})
    rule(scene.lines,36,y-15,1064,y-15,INK,2)
    top=y+18

    def panel(role,x,y,w):
        p=by_role[role];pid=p['id'];g=elt(scene.nodes,'g',id='panel-'+pid)
        heading=f"{ROLES.index(role)+1}   {p.get('heading',role.title())}"
        for j,line in enumerate(wrap(heading,w,19,True)):
            if j==0:line=line.replace(' ','   ',1)
            text(g,x,y,line,19,TEAL,font_weight='bold',id='heading-'+pid+('' if j==0 else '-'+str(j+1)))
            y+=24
        y+=8
        claim=p['claim'];size=24 if role in ('problem','result') else 21
        mapped={'id':'panel-'+pid,'role':role,'claim':claim,'evidence':source_rows(p,root)}
        mapping.append(mapped)
        for j,line in enumerate(wrap(claim,w,size,role=='result')):
            text(g,x,y,line,size,id=f'claim-{pid}-{j+1}',font_weight='bold' if role=='result' else 'normal')
            y+=size+6
        items=p.get('items',[]);unique(items)
        for item in items:
            gid='item-'+pid+'-'+item['id'];sub=elt(g,'g',id=gid)
            mapping.append({'id':gid,'label':item['label'],'evidence':source_rows(item,root)})
            rect(sub,x,y-10,6,6,TEAL)
            for j,line in enumerate(wrap(item['label'],w-20,18)):
                text(sub,x+17,y,line,18,MUTED,id=f'{gid}-text-{j+1}');y+=23
            y+=3
        return g,y-8

    _,p_end=panel('problem',36,top,391)
    g,m_end=panel('method',477,top,587)
    steps=by_role['method'].get('steps',[])
    if steps:
        unique(steps)
        if not 2<=len(steps)<=4:raise ValueError('method.steps accepts 2 to 4 ordered primary operations')
        cell=(587-28*(len(steps)-1))/len(steps)
        labels=[wrap(s['label'],cell-16,18) for s in steps]
        ht=24+max(map(len,labels))*23;sy=m_end+6
        for n,(s,lines) in enumerate(zip(steps,labels)):
            xx=477+(cell+28)*n;gid='step-'+s['id'];sub=elt(g,'g',id=gid)
            ev=source_rows(s,root)
            rect(sub,xx,sy,cell,ht,'#e4f2f0',rx=5)
            for j,line in enumerate(lines):
                text(sub,xx+cell/2,sy+ht/2+6-(len(lines)-1)*11.5+j*23,line,18,text_anchor='middle',id=f'{gid}-label-{j+1}')
            mapping.append({'id':gid,'role':'method operation','label':s['label'],'evidence':ev})
            if n:
                origin='step-'+steps[n-1]['id'];rel=elt(g,'g',id='sequence-'+str(n))
                arrow(rel,[(xx-26,sy+ht/2),(xx-2,sy+ht/2)],width=2.2)
                link={'id':'sequence-'+str(n),'from':origin,'to':gid,'meaning':'protocol order only',
                      'evidence':source_rows(s,root) if 'order_evidence' not in s else source_rows({'evidence':s['order_evidence']},root),
                      'review':'Check sequence against protocol; adjacent steps do not prove causation.'}
                steps_map.append(link);mapping.append(link)
        m_end=sy+ht+10
    y=max(p_end,m_end)+12
    rule(scene.lines,451,top-14,451,y-14)
    rule(scene.lines,36,y,1064,y);y+=34
    g,y=panel('result',36,y,1028)
    if entries:
        ticks=axis(entries);lo=ticks[0];hi=ticks[-1];left=415;right=825
        def tx(v):return round(left+float((v-lo)/(hi-lo))*(right-left),4)
        caption=measure['field']+' ('+measure['unit']+')'
        y+=7
        if 'interval_type' in measure:
            key=elt(g,'g',id='data-key')
            elt(key,'circle',cx=46,cy=y-6,r=7,fill=INK,id='estimate-symbol')
            rule(key,565,y-6,606,y-6,TEAL,3)
            for x in (565,606):rule(key,x,y-13,x,y+1,TEAL,2)
            caption_lines=wrap(caption,475,19,True)
            interval_lines=wrap(measure['interval_type'],445,19,True)
            for j,line in enumerate(caption_lines):
                text(key,66,y+23*j,line,19,TEAL,font_weight='bold',id='length-scale' if not j else 'length-scale-'+str(j+1))
            for j,line in enumerate(interval_lines):
                text(key,620,y+23*j,line,19,TEAL,font_weight='bold',id='interval-key-'+str(j+1))
            y+=23*max(len(caption_lines),len(interval_lines))
            measure['legend_group']='data-key'
        else:
            for j,line in enumerate(wrap(caption,1028,19,True)):
                text(g,36,y,line,19,TEAL,font_weight='bold',id='length-scale' if not j else 'length-scale-'+str(j+1));y+=23
        mapping.append(measure)
        y+=12;top=y+8;row_layout=[];markers=elt(g,'g',id='measurement-scale')
        for rec,nums in entries:
            label=wrap(rec['label'],344,19)
            bound_lines=wrap('['+rec['lower']+', '+rec['upper']+']',194,17) if len(nums)==3 else []
            value=wrap(rec['value']+' '+rec['unit'],194,19,True)
            ht=max(51,len(label)*23+17,23*len(value)+21*len(bound_lines)+14)
            row_layout.append((rec,nums,label,value,bound_lines,ht))
        bottom=top+sum(r[-1] for r in row_layout)
        for i,tick in enumerate(ticks):
            xx=tx(tick)
            rule(markers,xx,top,xx,bottom,INK if tick==0 else LINE,2 if tick==0 else 1)
            text(markers,xx,y,number(tick),17,MUTED,text_anchor='middle',id='tick-'+str(i))
        y=top
        for rec,nums,label,lines,bounds,ht in row_layout:
            gid=rec['id'];sub=elt(g,'g',id=gid);cy=y+ht/2
            for j,line in enumerate(label):
                text(sub,36,cy+6-(len(label)-1)*11.5+j*23,line,19,id=f'{gid}-label-{j+1}')
            start,end=tx(Decimal(0)),tx(nums[0])
            if len(nums)==3:
                a,b=tx(nums[1]),tx(nums[2])
                rule(sub,a,cy,b,cy,TEAL,3,id=gid+'-span')
                for side,xx in [('lower',a),('upper',b)]:
                    rule(sub,xx,cy-7,xx,cy+7,TEAL,2,id=gid+'-'+side)
                elt(sub,'circle',cx=end,cy=cy,r=7,fill=INK,stroke='#ffffff',stroke_width=1.5,id=gid+'-point')
                rec['lower_x']=a;rec['upper_x']=b
            elif start==end:
                elt(sub,'circle',cx=end,cy=cy,r=3.5,fill=INK,id=gid+'-point')
            else:
                rect(sub,min(start,end),cy-8,abs(end-start),16,TEAL,id=gid+'-bar')
            rec.update(value_x=end,zero_x=start)
            ty=cy+6-((len(lines)-1)*23+len(bounds)*21)/2
            for j,line in enumerate(lines):
                text(sub,860,ty,line,19,font_weight='bold',id=gid+'-value'+('' if not j else '-'+str(j+1)));ty+=23
            for j,line in enumerate(bounds):
                text(sub,860,ty,line,17,MUTED,id=f'{gid}-bounds-{j+1}');ty+=21
            mapping.append(rec);y+=ht
        encoding.append({'channel':'point and reported limits' if 'interval_type' in measure else 'bar length from zero',
          'horizontal_range':[str(lo),str(hi)],'x_coordinates':[left,right],'ticks':[number(t) for t in ticks],
          'direct_group_labels':True,'unit':scale['unit'],'field':scale['label'],'evidence':measure['evidence'],
          'interval':measure.get('interval_type'),'color':TEAL})
    y+=25;rule(scene.lines,36,y,1064,y,TEAL,2.5)
    _,y=panel('conclusion',36,y+32,1028)
    scene.height=round(y+17,3);scene.svg.set('height',str(scene.height))
    scene.svg.set('viewBox',f'0 0 {width} {scene.height}');bg.set('height',str(scene.height))
    # Carry the exact original source map inside the editable source so an edit need not lose unmodified rows.
    files={row['evidence']['file'] for row in mapping if row.get('evidence')}
    files.update(rec['table'] for rec,_ in entries)
    if measure and 'interval_evidence' in measure:files.add(measure['interval_evidence']['file'])
    versions={n:digest(root/n) for n in sorted(files)}
    ids=[e.get('id') for e in scene.svg.iter() if e.get('id')]
    if len(ids)!=len(set(ids)):raise ValueError('colliding generated IDs; rename source ids')
    elt(scene.svg,'metadata',id='abstract-provenance').text=json.dumps(
       {'records':mapping,'source_sha256':versions},ensure_ascii=False,separators=(',',':'))
    return scene,mapping,{'panels.json':spec['panels'],'encodings.json':encoding,'method_order.json':steps_map,
                          'source_versions.json':versions},[
        {'check':'four distinct panels in reading order','result':'pass'},
        {'check':'measurements and labels read from original table','result':'pass' if entries else 'not applicable','count':len(entries)},
        {'check':'semantic support, condition scope and direction','result':'review required'},
        {'check':'group labels distinguish observations','result':'review required' if measure and 'review' in measure else ('pass' if entries else 'not applicable')}]
