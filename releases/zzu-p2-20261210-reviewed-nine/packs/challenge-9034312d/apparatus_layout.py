"""Deterministic schematic placement. Positions describe a drawing, not physical geometry."""
from collections import defaultdict, deque
import math

from art import WASH, TEAL, elt, rect


def component_layout(parts, pipes, settings=None):
    settings = settings or {}
    mode = settings.get('mode', 'manual' if all('col' in p and 'row' in p for p in parts.values()) else 'auto')
    if mode not in ('auto', 'manual'):
        raise ValueError('layout.mode must be auto or manual')
    columns = settings.get('max_columns', 3)
    if type(columns) is not int or not 2 <= columns <= 6:
        raise ValueError('max_columns must be an integer between 2 and 6')
    cells = {}
    roots = settings.get('roots', [])
    if not isinstance(roots, list) or len(roots) != len(set(roots)) or any(k not in parts for k in roots):
        raise ValueError('layout.roots must name distinct existing components')
    if mode == 'manual':
        cells = {k: (p['col'], p['row']) for k, p in parts.items()}
    elif parts:
        # Prefer material flow for apparatus topology, then fall back to all declared connections.
        selected = [p for p in pipes.values() if p['kind'] == 'material'] or list(pipes.values())
        nexts, indegree, active = defaultdict(set), defaultdict(int), set()
        for p in selected:
            a, b = (p[end].rsplit('.', 1)[0] for end in ('from', 'to'))
            if a not in parts or b not in parts:
                raise ValueError('connection names an undefined component')
            active.update((a, b))
            if a != b and b not in nexts[a]:
                nexts[a].add(b); indegree[b] += 1
        active.update(roots)
        active = active or set(parts)
        initial = roots or sorted(k for k in active if not indegree[k]) or [min(active)]
        ranks = {}
        # BFS does not erase return edges: every pipe is routed later with its original direction.
        for start in [*initial, *sorted(active)]:
            if start in ranks:
                continue
            offset = 0 if start in initial else max(ranks.values(), default=-1) + 1
            ranks[start] = offset
            q = deque([start])
            while q:
                a = q.popleft()
                for b in sorted(nexts[a]):
                    if b not in ranks:
                        ranks[b] = ranks[a] + 1; q.append(b)
        layers = defaultdict(list)
        for k, rank in ranks.items():
            layers[rank].append(k)
        row_offset = 0
        for band in range(max(layers) // columns + 1):
            levels = [r for r in sorted(layers) if r // columns == band]
            depth = max(len(layers[r]) for r in levels)
            for rank in levels:
                col = rank % columns if band % 2 == 0 else columns - 1 - rank % columns
                for row, key in enumerate(sorted(layers[rank])):
                    cells[key] = (col, row_offset + row)
            row_offset += depth
        # Place auxiliary equipment in free cells near its declared neighbours before adding rows.
        # These are drawing locations, never inferred plant coordinates.
        support = sorted(set(parts) - set(cells))
        neighbours=defaultdict(set)
        for p in pipes.values():
            a,b=(p[end].rsplit('.',1)[0] for end in ('from','to'))
            neighbours[a].add(b);neighbours[b].add(a)
        for key in support:
            free=[(col,row) for row in range(max(r for _,r in cells.values())+2)
                  for col in range(columns) if (col,row) not in cells.values()]
            def cost(cell):
                distances=sum(abs(cell[0]-cells[n][0])+abs(cell[1]-cells[n][1])
                              for n in neighbours[key] if n in cells)
                return (distances+3*max(0,cell[1]-max(r for _,r in cells.values())),cell[1],cell[0])
            cells[key]=min(free,key=cost)
    pinned = settings.get('pinned', {})
    if not isinstance(pinned, dict) or any(k not in parts for k in pinned):
        raise ValueError('layout.pinned must map existing component IDs to col/row pairs')
    cells.update({k: tuple(v) for k, v in pinned.items()})
    occupied = set()
    for k, value in cells.items():
        if len(value) != 2 or not all(type(v) is int and 0 <= v < 30 for v in value) or value in occupied:
            raise ValueError('component cells must be distinct non-negative integer positions below 30')
        occupied.add(value)
    # Manual layout preserves the existing helper's geometry exactly.
    col_pitch, row_pitch = (275, 135) if mode == 'manual' else (255, 130)
    boxes = {k: (50 + col * col_pitch, 102 + row * row_pitch, 183, 72) for k, (col, row) in cells.items()}
    return boxes, {'mode': mode, 'cells': {k: list(v) for k, v in cells.items()},
                   'roots': roots, 'positions_are': 'schematic, not measured physical coordinates',
                   'pinned': pinned, 'all_declared_connections_retained': True}


def component_symbol(group, box, role):
    """Small explicit semantic icons, not certified engineering/P&ID symbols."""
    if role not in ('generic', 'tank', 'pump', 'sensor', 'junction', 'controller', 'heater'):
        raise ValueError('unsupported component symbol; use generic and preserve the original label')
    x, y, w, h = box
    rect(group, x, y, w, h, WASH, rx=8, stroke=TEAL, stroke_width=2)
    if role == 'generic':
        return 0
    icon = elt(group, 'g', id=group.get('id') + '-symbol', stroke=TEAL, stroke_width=1.6, fill='none')
    elt(icon, 'title').text = role + ' (schematic icon, not a standardized P&ID symbol)'
    cx, cy = x + 20, y + h / 2
    if role == 'tank':
        rect(icon, cx - 10, cy - 13, 20, 26, WASH, stroke=TEAL)
        elt(icon, 'ellipse', cx=cx, cy=cy-13, rx=10, ry=4, fill=WASH)
        elt(icon, 'path', d=f'M{cx-10},{cy+13} Q{cx},{cy+21} {cx+10},{cy+13}')
    elif role in ('pump', 'sensor'):
        elt(icon, 'circle', cx=cx, cy=cy, r=13)
        if role == 'pump':
            elt(icon, 'polygon', points=f'{cx-6},{cy-8} {cx+9},{cy} {cx-6},{cy+8}', fill=TEAL)
        else:
            elt(icon, 'line', x1=cx-7, y1=cy+7, x2=cx+7, y2=cy-7)
    elif role == 'junction':
        elt(icon, 'path', d=f'M{cx-13},{cy} H{cx+12} M{cx},{cy} V{cy-13} M{cx},{cy} V{cy+13}')
        elt(icon, 'circle', cx=cx, cy=cy, r=3, fill=TEAL)
    elif role == 'heater':
        elt(icon, 'polyline', points=' '.join(f'{cx+dx},{cy+dy}' for dx,dy in
            [(-12,0),(-8,-8),(-4,8),(0,-8),(4,8),(8,-8),(12,0)]))
    else:
        rect(icon, cx-12, cy-12, 24, 24, WASH, stroke=TEAL)
        elt(icon, 'line', x1=cx-7, y1=cy-4, x2=cx+7, y2=cy-4)
        elt(icon, 'line', x1=cx-7, y1=cy+4, x2=cx+7, y2=cy+4)
    return 27


def print_review(scene, spec, tags_missing):
    width_mm = float(spec.get('width_mm', scene.width * 25.4 / 96))
    minimum = float(spec.get('layout', {}).get('min_font_pt', 7))
    if not math.isfinite(minimum) or not 4 <= minimum <= 18:
        raise ValueError('layout.min_font_pt must be within [4,18]')
    texts = [e for e in scene.svg.iter() if e.tag == 'text']
    sizes = [float(e.get('font-size', 16)) * width_mm * 72 / (25.4 * scene.width) for e in texts]
    too_small = [{'id':e.get('id'), 'text':e.text, 'pt':round(size, 2)}
                 for e,size in zip(texts,sizes) if size < minimum]
    return {'width_mm':width_mm, 'height_mm':round(width_mm*scene.height/scene.width,2),
            'min_font_pt':round(min(sizes),2) if sizes else None,
            'required_font_pt':minimum, 'small_text':too_small, 'unplaced_tags':tags_missing,
            'result':'needs review' if too_small or tags_missing else 'pass',
            'limit':'Physical font-size and tag placement checks do not establish legibility or scientific correctness.'}
