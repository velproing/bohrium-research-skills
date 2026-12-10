"""Read the physical piping schedule, including its original row numbers and port names."""
import csv
import hashlib
import io
import re

from art import unique


FIELDS = ("id", "from", "to", "kind", "medium")


def verify_ports(spec, parts, root):
    """Compare every named socket against explicitly selected original table columns."""
    if 'port_table' not in spec:
        return {'result':'needs source review','reason':'No structured socket table was selected; quoted prose needs semantic review.'}
    selected=spec['port_table'];columns=selected['columns']
    fields=('part','name','side','direction','fraction')
    if set(columns)!=set(fields) or len(set(columns.values()))!=len(fields):
        raise ValueError('Select distinct socket table columns for part/name/side/direction/fraction')
    root=root.resolve();file=(root/selected['file']).resolve();file.relative_to(root)
    if file.suffix.lower() not in ('.csv','.tsv'):
        raise ValueError('Socket source must be UTF-8 CSV or TSV')
    data=file.read_bytes();text=data.decode('utf-8-sig');lines=text.splitlines(keepends=True)
    stream=csv.reader(io.StringIO(text,newline=''),delimiter='\t' if file.suffix.lower()=='.tsv' else ',',strict=True)
    header=next(stream,[])
    if len(set(header))!=len(header) or not set(columns.values()).issubset(header):
        raise ValueError('Socket table has missing or duplicate headers')
    indices={k:header.index(v) for k,v in columns.items()}
    expected={};previous=stream.line_num;records=[]
    for row in stream:
        start,end=previous+1,stream.line_num;previous=end
        if not row:continue
        if len(row)!=len(header):raise ValueError('Socket table row length does not match headers')
        value={k:row[i].strip() for k,i in indices.items()}
        key=value['part']+'.'+value['name']
        if not all(value.values()) or key in expected:
            raise ValueError('Missing or repeated socket identifier: '+key)
        try:fraction=float(value['fraction'])
        except ValueError as exc:raise ValueError('Socket fraction must be numeric: '+key) from exc
        if value['side'] not in ('left','right','top','bottom') or value['direction'] not in ('in','out','both') or not .1<=fraction<=.9:
            raise ValueError('Invalid source socket fields: '+key)
        expected[key]={'side':value['side'],'direction':value['direction'],'fraction':fraction}
        records.append({'socket':key,'line':start,'end_line':end,'quote':''.join(lines[start-1:end]).strip(),
                        'values':expected[key]})
    actual={k+'.'+name:port for k,part in parts.items() for name,port in part.get('ports',{}).items()}
    if set(actual)!=set(expected):
        raise ValueError('Declared sockets and source socket table list different identifiers')
    for key,values in expected.items():
        for field,target in values.items():
            supplied=actual[key].get(field,.5 if field=='fraction' else None)
            if supplied!=target:
                raise ValueError(f'Socket {key} {field} differs from source table')
    return {'result':'pass','file':file.relative_to(root).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),
            'columns':columns,'records':records,'count':len(records),
            'scope':'Exact source-table fields; does not validate the source table against a real apparatus.'}


def load_pipes(spec, root):
    supplied = spec.get("pipes", [])
    if "connection_table" not in spec:
        return unique(supplied), None
    schedule = spec["connection_table"]
    columns = schedule["columns"]
    if set(columns) != set(FIELDS) or len(set(columns.values())) != len(FIELDS):
        raise ValueError("Select distinct schedule headers for id, from, to, kind and medium")
    root = root.resolve()
    file = (root / schedule["file"]).resolve()
    file.relative_to(root)
    delimiters = {".csv": ",", ".tsv": "\t"}
    if file.suffix.lower() not in delimiters:
        raise ValueError("Use a UTF-8 .csv or .tsv physical connection schedule")
    data = file.read_bytes()
    text = data.decode("utf-8-sig")
    lines = text.splitlines(keepends=True)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiters[file.suffix.lower()], strict=True)
    headers = next(reader, [])
    if len(set(headers)) != len(headers) or not set(columns.values()).issubset(headers):
        raise ValueError("A required connection schedule header is missing or duplicated")
    positions = {key: headers.index(columns[key]) for key in FIELDS}
    name = file.relative_to(root).as_posix()
    audit = {"file":name, "sha256":hashlib.sha256(data).hexdigest(), "columns":columns, "records":[]}
    pipes = []
    kind_map = schedule.get("flow_classes", {})
    previous = reader.line_num
    for row in reader:
        start, end = previous + 1, reader.line_num
        previous = end
        if not row:
            continue
        if len(row) != len(headers):
            raise ValueError(f"{name} line {start}: expected {len(headers)} cells, found {len(row)}")
        values = {key:row[pos].strip() for key,pos in positions.items()}
        if not all(values.values()):
            raise ValueError(f"{name} line {start}: missing connection identifier, endpoint, class or medium")
        tag = values["id"]
        raw_class = values["kind"]
        values["kind"] = kind_map.get(raw_class, raw_class)
        if values["kind"] not in ("material","information","energy"):
            raise ValueError(f"{name} line {start}: map flow class {raw_class!r} to material, information or energy")
        # Preserve the printed source identifier even when it cannot be an editable SVG ID.
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", tag):
            values["id"] = "pipe_" + hashlib.sha256(tag.encode("utf-8")).hexdigest()[:16]
        ref = {"file":name, "line":start, "end_line":end, "quote":"".join(lines[start-1:end]).strip()}
        pipes.append({**values, "tag":tag, "evidence":ref})
        audit["records"].append({"tag":tag, "id":values["id"], "line":start, "end_line":end,
                                 "source_class":raw_class,"drawing_class":values["kind"]})
    if not pipes:
        raise ValueError("The selected connection table contains no physical connections")
    by_id = unique(pipes)
    if "pipes" in spec:
        manual = unique(supplied)
        if set(manual) != set(by_id):
            raise ValueError("Manual pipes and connection table list different pipe IDs")
        for key, row in by_id.items():
            for field in FIELDS[1:]:
                if manual[key].get(field) != row[field]:
                    raise ValueError(f"{name} line {row['evidence']['line']}: {key} {field} should be {row[field]!r}")
    return by_id, audit


def draw_crossing_gaps(group, points, previous, over, crossings):
    """Break a previously drawn shaft at a proper crossing; a junction must use a named port."""
    from art import elt, PAPER
    half_gap=4.0
    for a,b in zip(points,points[1:]):
        horizontal=a[1]==b[1]
        for under,c,d in previous:
            if horizontal == (c[1]==d[1]):
                continue
            x,y=(c[0],a[1]) if horizontal else (a[0],c[1])
            axis=0 if horizontal else 1
            pt=(x,y)
            def inside(p,q,i,margin):
                return min(p[i],q[i])+margin < pt[i] < max(p[i],q[i])-margin
            if not inside(a,b,axis,half_gap+1) or not inside(c,d,1-axis,half_gap+1):
                continue
            dx,dy=(0,half_gap) if horizontal else (half_gap,0)
            elt(group,"line",x1=x-dx,y1=y-dy,x2=x+dx,y2=y+dy,stroke=PAPER,stroke_width=4)
            crossings.append({"over":over,"under":under,"xy":list(pt),"gap_axis":"y" if horizontal else "x"})


def tag_box(tag, path, obstacles, pipe_segments, width, limit_y):
    """Put the tag near its own segment only when there is clear space."""
    import unicodedata
    units = sum(2 if unicodedata.east_asian_width(c) in ("W","F") else 1 for c in tag)
    if units > 15:
        return None
    w, h = max(29, 9 * units + 10), 19
    segments = sorted(zip(path,path[1:]),key=lambda pair: -sum(abs(x-y) for x,y in zip(*pair)))
    for a,b in segments:
        horizontal = a[1] == b[1]
        # Check additional offsets on long shafts instead of dropping an otherwise placeable tag.
        for fraction in (.5,.3,.7,.2,.8,.4,.6,.1,.9,.15,.25,.35,.45,.55,.65,.75,.85):
            cx,cy = (lo+fraction*(hi-lo) for lo,hi in zip(a,b))
            for side in (-1,1):
                x=cx-w/2 if horizontal else cx + (4 if side>0 else -w-4)
                y=cy + (4 if side>0 else -h-4) if horizontal else cy-h/2
                if not (2<=x and x+w<width-2 and 60 <= y and y+h<limit_y):
                    continue
                if any(x-2<ox+ow and ox<x+w+2 and y-2<oy+oh and oy<y+h+2
                       for ox,oy,ow,oh in obstacles):
                    continue
                if any(min(c[0],d[0])<x+w+1 and max(c[0],d[0])>x-1 and
                       min(c[1],d[1])<y+h+1 and max(c[1],d[1])>y-1 for c,d in pipe_segments):
                    continue
                return (x,y,w,h)
    return None
