"""Auditable geometry checks, collision-aware annotation placement and crossing marks."""
from art import crossing, shared_length, elt


def label_box(text,path,boxes,segments,placed,width,bottom):
    w,h=max(28,8*len(text)+8),20
    for a,b in sorted(zip(path,path[1:]),key=lambda pair:-sum(abs(x-y) for x,y in zip(*pair))):
        for f in (.5,.25,.75):
            cx,cy=(x+f*(y-x) for x,y in zip(a,b))
            for sign in (-1,1):
                x=cx-w/2 if a[1]==b[1] else cx+(5 if sign>0 else -w-5)
                y=cy+(5 if sign>0 else -h-5) if a[1]==b[1] else cy-h/2
                if not (25<x and x+w<width-25 and 62<y and y+h<bottom):continue
                if any(x-2<bx+bw and bx<x+w+2 and y-2<by+bh and by<y+h+2 for bx,by,bw,bh in [*boxes,*placed]):continue
                if any(min(p[0],q[0])<x+w+1 and max(p[0],q[0])>x-1 and min(p[1],q[1])<y+h+1 and max(p[1],q[1])>y-1 for p,q in segments):continue
                return x,y,w,h
    return None


def draw_crossings(group,path,previous,key,bands,palette):
    records=[]
    for a,b in zip(path,path[1:]):
        for other,c,d in previous:
            point=crossing(a,b,c,d)
            if point is None:continue
            x,y=point
            # Mark non-junctions only away from every bend and arrowhead.
            if min(abs(x-u)+abs(y-v) for u,v in (a,b,c,d))<7:continue
            fill='#ffffff'
            for i,(_,top,height) in enumerate(bands):
                if top<y<top+height:fill=palette[i%len(palette)]
            dx,dy=(0,4) if a[1]==b[1] else (4,0)
            elt(group,'line',x1=x-dx,y1=y-dy,x2=x+dx,y2=y+dy,stroke=fill,stroke_width=5)
            records.append({'over':key,'under':other,'xy':[x,y],'meaning':'crossing without connection'})
    return records


def geometry_report(paths,boxes,labels,width,width_mm,node_font=17):
    segments=[(key,a,b) for key,path in paths.items() for a,b in zip(path,path[1:])]
    overlap=[]; crossings=[]; penetrations=[]
    for i,(key,a,b) in enumerate(segments):
        for other,c,d in segments[:i]:
            if other==key:continue
            amount=shared_length(a,b,c,d)
            if amount>0:overlap.append({'edges':[key,other],'length':round(amount,3)})
            pt=crossing(a,b,c,d)
            if pt is not None:crossings.append({'edges':[key,other],'xy':list(pt)})
        for node,(x,y,w,h) in boxes.items():
            if (a[0]==b[0] and x<a[0]<x+w and max(min(a[1],b[1]),y)<min(max(a[1],b[1]),y+h)) or (a[1]==b[1] and y<a[1]<y+h and max(min(a[0],b[0]),x)<min(max(a[0],b[0]),x+w)):
                penetrations.append({'edge':key,'node':node})
    points_per_unit=width_mm/25.4*72/width
    return {'coordinates':'SVG viewBox units','paths':paths,'node_boxes':boxes,'label_boxes':labels,
            'edge_overlap_length':round(sum(x['length'] for x in overlap),3),'edge_overlaps':overlap,
            'proper_crossings':crossings,'node_penetrations':penetrations,
            'nominal_node_font_pt_at_requested_width':round(node_font*points_per_unit,2),
            'nominal_small_annotation_font_pt':round(13*points_per_unit,2),
            'readability_review_required':node_font*points_per_unit<7 or 13*points_per_unit<6,
            'note':'Geometry checks do not certify scientific meaning or visual quality. Inspect the actual exported PDF/PNG.'}
