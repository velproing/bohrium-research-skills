"""Editable SVG primitives, source locators and orthogonal routing."""
import csv
import heapq
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

INK = '#192e3a'
TEAL = '#006f72'
MUTED = '#486272'
PAPER = '#ffffff'
WASH = '#eef6f5'


def elt(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})


def txt(parent, x, y, value, size=16, **attrs):
    e = elt(parent, 'text', x=x, y=y, font_size=size, fill=INK, **attrs)
    e.text = str(value)
    return e


def rect(parent, x, y, w, h, color=PAPER, **attrs):
    return elt(parent, 'rect', x=x, y=y, width=w, height=h, fill=color, **attrs)


def wrap(s, units):
    """Bound lines by approximate glyph width and prefer breaking at whitespace."""
    if not str(s).strip():
        raise ValueError('empty label or statement')
    chunks, line, width = [], '', 0
    for ch in str(s):
        weight = 2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
        if ch == '\n' or width + weight > units:
            cut = line.rfind(' ')
            include = 0
            # Break long hyphenated words at the existing hyphen without losing it.
            hyphen=line.rfind('-')
            if hyphen>cut and 0<hyphen<len(line)-1 and line[hyphen-1].isalpha() and line[hyphen+1].isalpha():
                cut,include=hyphen,1
            if ch != '\n' and cut > 0:
                chunks.append(line[:cut+include].strip())
                line = line[cut+1:]
                width = sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 1 for c in line)
            else:
                chunks.append(line.strip())
                line, width = '', 0
        if ch != '\n':
            line += ch
            width += weight
    if line.strip():
        chunks.append(line.strip())
    return chunks


def unique(items):
    by_id = {}
    for item in items:
        key = item['id']
        if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]*', key) or key in by_id:
            raise ValueError('invalid or repeated item id: ' + str(key))
        by_id[key] = item
    return by_id


class Scene:
    def __init__(self, width, height, title):
        self.width, self.height = width, height
        self.svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(width), height=str(height),
                              viewBox=f'0 0 {width} {height}', attrib={'font-family': 'sans-serif'})
        elt(self.svg, 'title').text = title
        self.bg = elt(self.svg,'g',id='layer-background')
        rect(self.bg,0,0,width,height)
        self.lines = elt(self.svg,'g',id='layer-connections')
        self.nodes = elt(self.svg,'g',id='layer-objects')
        self.labels = elt(self.svg,'g',id='layer-annotations')
        self.legend = elt(self.svg,'g',id='layer-legend')


@lru_cache(maxsize=32)
def extract(file, page):
    if file.suffix.lower()=='.pdf':
        if not isinstance(page,int) or page < 1:
            raise ValueError('PDF evidence needs a positive 1-based page')
        import fitz
        with fitz.open(str(file)) as doc:
            return doc[page-1].get_text()
    return file.read_text(encoding='utf-8-sig')


def source_rows(item, root):
    """Verify the source passage at the given location. Never infer scientific semantics."""
    ev = item.get('evidence')
    if not isinstance(ev,dict) or not all(ev.get(k) for k in ('file','quote')):
        raise ValueError('missing evidence.file/quote for '+str(item.get('id',item.get('role','item'))))
    base = root.resolve()
    path = (base / ev['file']).resolve()
    if not path.is_relative_to(base):
        raise ValueError('evidence file outside case input')
    passage = extract(path,ev.get('page'))
    if path.suffix.lower() != '.pdf':
        if 'line' not in ev:
            raise ValueError('text evidence needs a 1-based line')
        first = ev['line']; last=ev.get('end_line',first)
        lines=passage.splitlines()
        if not (isinstance(first,int) and isinstance(last,int) and 1<=first<=last<=len(lines)):
            raise ValueError('evidence line range outside source')
        passage='\n'.join(lines[first-1:last])
    if ' '.join(ev['quote'].split()) not in ' '.join(passage.split()):
        raise ValueError('evidence quote missing at its source location')
    return {**ev,'match':'pass'}


def arrow(group, points, kind='arrow', color=TEAL, dashed=False, width=2.4):
    """Draw editable terminal geometry, which also survives renderers lacking SVG marker support."""
    if len(points)<2:
        raise ValueError('edge without a segment')
    if dashed:
        # Explicit dashes preserve semantic line coding in SVG-to-PDF engines that drop dasharray.
        for (x1,y1),(x2,y2) in zip(points,points[1:]):
            dx,dy=x2-x1,y2-y1
            length=math.hypot(dx,dy)
            if length==0: continue
            for pos in range(0,math.ceil(length),13):
                finish=min(length,pos+8)
                elt(group,'line',x1=x1+dx*pos/length,y1=y1+dy*pos/length,
                    x2=x1+dx*finish/length,y2=y1+dy*finish/length,stroke=color,stroke_width=width)
    else:
        elt(group,'polyline',points=' '.join(f'{x},{y}' for x,y in points),fill='none',stroke=color,
            stroke_width=width,stroke_linejoin='round')
    if kind=='none':
        return
    (a,b),(x,y)=points[-2:]
    norm=math.hypot(x-a,y-b)
    if norm==0: raise ValueError('zero length terminal segment')
    ux,uy=(x-a)/norm,(y-b)/norm
    if kind=='bar':
        elt(group,'line',x1=x-uy*7,y1=y+ux*7,x2=x+uy*7,y2=y-ux*7,stroke=color,stroke_width=3)
    else:
        p2=(x-ux*10-uy*5,y-uy*10+ux*5)
        p3=(x-ux*10+uy*5,y-uy*10-ux*5)
        elt(group,'polygon',points=f'{x},{y} {p2[0]},{p2[1]} {p3[0]},{p3[1]}',fill=color)


def port(box, side, frac=.5):
    x,y,w,h=box
    return {'left':(x,y+h*frac),'right':(x+w,y+h*frac),'top':(x+w*frac,y),'bottom':(x+w*frac,y+h)}[side]


def shared_length(a, b, c, d):
    """Length shared by two collinear orthogonal segments, excluding point crossings."""
    for axis in (0, 1):
        other = 1 - axis
        if a[axis] == b[axis] == c[axis] == d[axis]:
            lo, hi = sorted((a[other], b[other]))
            left, right = sorted((c[other], d[other]))
            return max(0, min(hi, right) - max(lo, left))
    return 0


def route(boxes, start, end, start_side, end_side, occupied=()):
    """Route from explicit side anchors around padded rectangles. Search cost favors fewer turns."""
    delta={'left':(-1,0),'right':(1,0),'top':(0,-1),'bottom':(0,1)}
    margin=12
    def lead(anchor,side):
        dx,dy=delta[side]; return (anchor[0]+dx*margin,anchor[1]+dy*margin)
    a,b=lead(start,start_side),lead(end,end_side)
    barriers=[(x-margin,y-margin,x+w+margin,y+h+margin) for x,y,w,h in boxes]
    xs={a[0],b[0],*(v for r in barriers for v in [r[0],r[2]])}
    ys={a[1],b[1],*(v for r in barriers for v in [r[1],r[3]])}
    # Additional lanes near the rectilinear grid let independent connections diverge.
    if occupied:
        xs.update(x+offset for x in tuple(xs) for offset in (-8,8))
        ys.update(y+offset for y in tuple(ys) for offset in (-8,8))
    xs,ys=sorted(xs),sorted(ys)
    @lru_cache(maxsize=None)
    def overlap(p,q):
        return sum(shared_length(p,q,c,d) for c,d in occupied)
    def clear(p,q):
        l,r=sorted((p[0],q[0])); t,bt=sorted((p[1],q[1]))
        return not any((l==r and x<l<X and max(t,y)<min(bt,Y)) or
                       (t==bt and y<t<Y and max(l,x)<min(r,X)) for x,y,X,Y in barriers)
    initial=(a,None)
    best={initial:0}; prev={}; heap=[(0,0,a,None)]; ticket=0
    while heap:
        cost,_,p,d=heapq.heappop(heap)
        if cost!=best[(p,d)]: continue
        if p==b:
            path=[]; state=(p,d)
            while state!=initial:
                path.append(state[0]); state=prev[state]
            points=[start,a,*reversed(path),end]
            compact=[]
            for point in points:
                if compact and compact[-1]==point: continue
                if len(compact)>1:
                    v,u=compact[-2:]
                    if v[0]==u[0]==point[0] or v[1]==u[1]==point[1]: compact.pop()
                compact.append(point)
            return compact
        xi,yi=xs.index(p[0]),ys.index(p[1])
        for i,j,axis in ((xi-1,yi,'x'),(xi+1,yi,'x'),(xi,yi-1,'y'),(xi,yi+1,'y')):
            if i<0 or j<0 or i>=len(xs) or j>=len(ys): continue
            q=(xs[i],ys[j]); key=(q,axis)
            value=cost+abs(q[0]-p[0])+abs(q[1]-p[1])+(16 if d and d!=axis else 0)
            if occupied:
                value+=8*overlap(p,q)
            if value<best.get(key,float('inf')) and clear(p,q):
                best[key]=value; prev[key]=(p,d); ticket+=1; heapq.heappush(heap,(value,ticket,q,axis))
    raise ValueError('no unobstructed route between requested ports')
