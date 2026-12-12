"""Check the saved SVG against the independent source-to-axis transform.

Coordinates are points in the persisted Matplotlib SVG, with the origin at
the upper left. No image sampling, interpolation or statistical calculation.
"""
import math
import re
import xml.etree.ElementTree as ET


def group_rows(rows, series, group):
    """Assign each raw long-table row once, leaving source order and IDs intact."""
    if not group:
        if any('group' in s for s in series):
            raise ValueError('A series group requires source.group_column')
        return [rows for _ in series]
    if group not in rows[0]['cells']:
        raise ValueError('Missing source grouping column: '+group)
    names=[s.get('group') for s in series]
    if any(not isinstance(v,str) or not v.strip() for v in names) or len(names)!=len(set(names)):
        raise ValueError('Use one unique exact group string per series')
    buckets={v:[] for v in names}
    for r in rows:
        key=r['cells'][group]
        if key not in buckets:
            raise ValueError(f'Unmapped source group {key!r} on row {r["row"]}; account for all groups')
        buckets[key].append(r)
    if any(not bucket for bucket in buckets.values()):
        raise ValueError('A requested group is absent from the original table')
    return [buckets[key] for key in names]


def layout_categories(fig,ax):
    """Measure visible labels after layout; preserve literal names and order."""
    labels=ax.get_xticklabels()
    for angle in (0,30,45,60,90):
        for t in labels:
            t.set_rotation(angle)
            t.set_rotation_mode('anchor' if angle else 'default')
            t.set_horizontalalignment('right' if angle else 'center')
            t.set_verticalalignment('center' if angle==90 else 'top')
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        boxes=[t.get_window_extent(renderer) for t in labels]
        if all(a.x1+1.5<=b.x0 for a,b in zip(boxes,boxes[1:])) and all(
            fig.bbox.contains(*p) for b in boxes for p in b.get_points()
        ) and ax.get_window_extent(renderer).height>=fig.bbox.height*.25:
            return angle
    raise ValueError('Category labels cannot fit legibly at this size; enlarge or split panels without shortening scientific names')


def coefficients(ax):
    x,y,w,h=ax.get_position().bounds
    return {'plot_box':list(map(float,[x,1-y-h,w,h])),
            'x_limits':list(map(float,ax.get_xlim())),'y_limits':list(map(float,ax.get_ylim())),
            'x_scale':ax.get_xscale(),'y_scale':ax.get_yscale()}


def vertices(node):
    if node is None:raise ValueError('Saved SVG geometry is missing')
    return [(float(x),float(y)) for x,y in re.findall(
        r'[ML]\s*([-+0-9.eE]+)[ ,]+([-+0-9.eE]+)',node.get('d',''))]


def verify_svg(path, maps, axes, mode, count, categories=None):
    root=ET.parse(path).getroot()
    ids={}
    for e in root.iter():
        key=e.get('id')
        if key:
            if key in ids:raise ValueError('Duplicate SVG ID '+key)
            ids[key]=e
    if root.find('.//{*}text') is None:raise ValueError('Editable SVG text is missing')
    if categories is not None:
        for i,category in enumerate(categories):
            node=ids.get('category-label-'+str(i+1))
            # Multiline tick labels are separate SVG text nodes.
            actual=[] if node is None else [''.join(t.itertext()) for t in node.iter() if t.tag.rsplit('}',1)[-1]=='text']
            if ' '.join(actual).split()!=category.split():
                raise ValueError(f'Saved SVG lacks the original category name at index {i}')
    width,height=map(float,root.get('viewBox').split()[2:])
    left,top,w,h=axes['plot_box']
    def frac(v,axis):
        lo,hi=axes[axis+'_limits']
        if axes[axis+'_scale']=='log':
            v,lo,hi=map(math.log,(v,lo,hi))
        return (v-lo)/(hi-lo)
    def xp(v):return width*(left+w*frac(v,'x'))
    def yp(v):return height*(top+h*(1-frac(v,'y')))
    max_delta=0.0
    marks=0;errors=0;index={}
    def check(actual,expected,key):
        nonlocal max_delta
        delta=abs(actual-expected)
        if not math.isfinite(delta) or delta>0.0001:
            raise ValueError(f'Saved SVG geometry disagrees with source for {key} by {delta:.6g} pt')
        max_delta=max(max_delta,delta)
    def numeric(raw):return float(raw.strip().replace('−','-'))
    for m in maps:
        key=m['id'];node=ids.get(key)
        if m['status']!='drawn':
            if node is not None:raise ValueError('A missing value was drawn: '+key)
            continue
        if node is None:raise ValueError('Missing SVG mark: '+key)
        use=node.find('.//{*}use')
        v=numeric(m['raw']);xx=m['plot_x'] if mode=='bar' else numeric(m['x_raw'])
        if mode=='bar':
            pairs=vertices(node.find('{*}path'))
            if len(pairs)!=4:raise ValueError('Unexpected bar shape: '+key)
            xs,ys=zip(*pairs)
            x=(min(xs)+max(xs))/2;y=min(ys) if v>=0 else max(ys)
            check(min(xs),xp(xx-.375/count),key+' left')
            check(max(xs),xp(xx+.375/count),key+' right')
            check(max(ys) if v>=0 else min(ys),yp(0),key+' baseline')
            if min(xs)<width*left-.0001 or max(xs)>width*(left+w)+.0001:
                raise ValueError('Axis clips the width of '+key)
        elif use is not None:
            x,y=float(use.get('x')),float(use.get('y'))
        else:raise ValueError('Unexpected point geometry: '+key)
        check(x,xp(xx),key+' x');check(y,yp(v),key+' y')
        m['native_svg_position_pt']=[x,y]
        m['normalized_plot_position']=[x/width,y/height]
        if 'error' in m:
            stem=ids.get(key+'-error-2')
            if stem is None:raise ValueError('Saved SVG error bar is missing: '+key)
            ends=vertices(stem.find('{*}path'))
            if len(ends)!=2:raise ValueError('Unexpected SVG error path: '+key)
            raw=[numeric(val) for val in m['error']['columns'].values()]
            bound=raw if m['error']['mode']=='bounds' and len(raw)==2 else (
                [raw[0]]*2 if m['error']['mode']=='bounds' else [v-raw[0],v+raw[0]])
            for (px,py),name,value in zip(ends,('lower','upper'),bound):
                check(px,x,key+' error x');check(py,yp(value),key+' '+name)
            m['error']['svg_endpoints_pt']=ends
            m['error']['svg_stem_id']=key+'-error-2';errors+=1
        for col in [m['x_column'],m['column'],*m.get('error',{}).get('columns',{}),
                    m.get('sample_size',{}).get('column'),m.get('source_group',{}).get('column')]:
            if col:
                targets=index.setdefault(str(m['row']),{}).setdefault(col,[])
                if key not in targets:targets.append(key)
        marks+=1
    return {'check':'saved SVG mark positions, bar widths and uncertainty endpoints',
            'result':'pass','marks':marks,'error_intervals':errors,'max_residual_pt':max_delta,
            'tolerance_pt':0.0001,'axes':axes,'source_row_column_to_marks':index}
