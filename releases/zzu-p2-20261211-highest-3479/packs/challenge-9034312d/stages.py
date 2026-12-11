"""Lay out source-declared technical stages and their dependencies."""
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
import re

from art import TEAL, WASH, arrow, elt, port, rect, route, source_rows, txt, unique, wrap
from precedence import direction


class StageGraph:
    def __init__(self, steps, links, root):
        self.steps = {s['no']: s for s in steps}
        if len(self.steps)!=len(steps) or any(type(n) is not int or n<1 for n in self.steps):
            raise ValueError('stage numbers must be distinct positive integers from the source')
        self.links = unique(links)
        self.step_sources = {n:source_rows(step, root) for n,step in self.steps.items()}
        self.join_sources = {}
        parents = {n: set() for n in self.steps}
        self.sources = {}
        self.order_checks = {}
        self.legend = []
        seen = set()
        for key, edge in self.links.items():
            a, b = edge['from'], edge['to']
            if any(type(n) is not int or n not in parents for n in (a, b)):
                raise ValueError('undefined stage number on '+key)
            kind = edge.get('kind', 'next')
            condition = edge.get('condition', '')
            if kind not in ('next', 'return') or not isinstance(condition, str):
                raise ValueError('invalid stage connection on '+key)
            if kind == 'return' and not condition.strip():
                raise ValueError('return connection needs a source condition: '+key)
            signature = (a, b, kind, condition)
            if signature in seen:
                raise ValueError('duplicate stage connection: '+key)
            seen.add(signature)
            self.sources[key] = source_rows(edge, root)
            self.order_checks[key] = direction(edge,self.steps,root,self.sources[key])
            if condition and ' '.join(condition.split()) not in ' '.join(self.sources[key]['quote'].split()):
                raise ValueError('use the wording of the source for the condition on '+key)
            if kind == 'next':
                parents[b].add(a)
            label = f'{a} → {b}' + ('  ↺' if kind == 'return' else '')
            if self.order_checks[key] == 'review':
                label = f'{a} → {b}   [interpreted order; verify source]' 
            if condition:
                label += '   '+condition
            self.legend.append(wrap(label, 74))
        try:
            order = list(TopologicalSorter(parents).static_order())
        except CycleError as exc:
            raise ValueError('forward stage links form a cycle; identify the documented return') from exc

        self.labels, self.boxes = {}, {}
        levels, ancestors = {}, {}
        layers = defaultdict(list)
        for n in order:
            levels[n] = 1 + max((levels[p] for p in parents[n]), default=-1)
            ancestors[n] = set(parents[n])
            for p in parents[n]:
                ancestors[n].update(ancestors[p])
            layers[levels[n]].append(n)
            step = self.steps[n]
            self.labels[n] = wrap(f"{n}. {step['stage']}", 22)
            gate = step.get('join')
            if gate is not None:
                if gate not in ('all', 'any') or len(parents[n]) < 2:
                    raise ValueError('join requires multiple forward predecessors and all or any')
                src = (source_rows({'evidence':step['join_evidence']}, root)
                       if 'join_evidence' in step else self.step_sources[n])
                cues = {'all':r'\b(?:both|all prerequisites|all branches)\b|全部完成|均完成|都完成|同时满足',
                        'any':r'\b(?:either|any one|at least one)\b|任意一|任一|至少一'}
                supported = [value for value,pattern in cues.items() if re.search(pattern, src['quote'], re.I)]
                # A source can state the named conjunction without the word "both".
                # Recognize this narrow positive form only for the declared parents;
                # multiple incoming edges alone never imply an ALL gate.
                names = [re.escape(self.steps[p]['stage']) for p in sorted(parents[n])]
                if len(names) == 2:
                    pair = '(?:'+names[0]+r'\s+and\s+'+names[1]+'|'+names[1]+r'\s+and\s+'+names[0]+')'
                    if re.search(r'\b(?:enabled by|requires)\s+successful\s+'+pair+r'\b', src['quote'], re.I):
                        supported = sorted(set(supported+['all']))
                negation = re.search(r"\b(?:not|never|neither|unless)\b|n't\b|不必|并非|不用|无需|除非", src['quote'], re.I)
                if supported != [gate] or negation:
                    raise ValueError(f'Stage {n}: ambiguous or inconsistent join. Cite a direct ALL/ANY clause or omit join and review.')
                self.join_sources[n] = src
                self.labels[n].append('ALL inputs required' if gate == 'all' else 'ANY input sufficient')
                condition = step.get('join_condition', '')
                if condition:
                    if not isinstance(condition, str) or ' '.join(condition.split()) not in ' '.join(src['quote'].split()):
                        raise ValueError(f'Stage {n}: join condition must quote its source')
                    self.labels[n].extend(wrap(condition, 22))
        for key, edge in self.links.items():
            if edge.get('kind') == 'return' and edge['to'] not in ancestors[edge['from']] | {edge['from']}:
                raise ValueError('return must point to the same stage or an upstream stage: '+key)
        col_width, box_width = 230, 180
        self.width = max(825, col_width * max(map(len, layers.values())) + 70)
        top = 42
        for depth in sorted(layers):
            layer = sorted(layers[depth])
            height = max(48, 18 * max(len(self.labels[n]) for n in layer) + 20)
            for col, n in enumerate(layer):
                x = (self.width - box_width) / 2 + (col - (len(layer)-1)/2) * col_width
                self.boxes[n] = (x, top, box_width, height)
            top += height + 58
        self.legend_y = top-12
        self.height = self.legend_y + sum(22*len(lines)+4 for lines in self.legend) + 22

    def draw(self, scene, offset, mapping):
        def layer(parent, name):
            return elt(parent, 'g', id='stage-graph-'+name, transform=f'translate({(scene.width-self.width)/2} {offset})')
        lines, nodes = layer(scene.lines,'connections'), layer(scene.nodes,'nodes')
        labels = layer(scene.labels,'labels')
        txt(labels, 33, 18, 'Workflow', 17, font_weight='bold')
        for n, box in self.boxes.items():
            x, y, w, h = box
            g = elt(nodes, 'g', id=f'workflow-node-{n}')
            rect(g, x, y, w, h, WASH, rx=6, stroke=TEAL, stroke_width=1.8)
            for i, value in enumerate(self.labels[n]):
                txt(g, x+w/2, y+h/2+5+(i-(len(self.labels[n])-1)/2)*18, value, 15, text_anchor='middle')
            mapping.append({'id':f'workflow-node-{n}', 'stage':n, 'join':self.steps[n].get('join'),
                            'join_condition':self.steps[n].get('join_condition'),
                            'join_evidence':self.join_sources.get(n), 'evidence':self.step_sources[n]})
        incident = defaultdict(list)
        sides = {}
        for k, edge in self.links.items():
            sides[k] = ('left','left') if edge.get('kind') == 'return' else ('bottom','top')
            for end, side in zip(('from','to'), sides[k]):
                incident[edge[end],side].append((k,end))
        y = self.legend_y
        occupied = []
        for (k,edge), legend in zip(self.links.items(),self.legend):
            anchors = []
            for end,side in zip(('from','to'),sides[k]):
                n = edge[end]
                group = incident[n,side]
                anchors.append(port(self.boxes[n],side,(group.index((k,end))+1)/(len(group)+1)))
            path = None
            if edge.get('kind') == 'return':
                lane = min(box[0] for box in self.boxes.values())-28
                a,b = anchors
                exterior = [a,(lane,a[1]),(lane,b[1]),b]
                def penetrates(p,q,box):
                    x,y,w,h=box
                    lx,hx=sorted((p[0],q[0]));ly,hy=sorted((p[1],q[1]))
                    return ((lx==hx and x<lx<x+w and max(ly,y)<min(hy,y+h)) or
                            (ly==hy and y<ly<y+h and max(lx,x)<min(hx,x+w)))
                if not any(penetrates(p,q,box) for p,q in zip(exterior,exterior[1:]) for box in self.boxes.values()):
                    path = exterior
            if path is None:
                path = route(self.boxes.values(),*anchors,*sides[k],occupied=occupied)
            occupied.extend(zip(path,path[1:]))
            returning = edge.get('kind') == 'return'
            pending = self.order_checks[k] == 'review'
            color = '#5c6874' if pending else ('#824928' if returning else TEAL)
            g = elt(lines,'g',id='stage-link-'+k)
            elt(g,'title').text = ' '.join(legend)
            arrow(g,path,kind='arrow',color=color,dashed=returning or pending)
            arrow(labels,[(40,y-4),(67,y-4)],kind='arrow',color=color,dashed=returning or pending)
            for line in legend:
                txt(labels,80,y,line,14)
                y += 22
            y += 4
            mapping.append({'id':'stage-link-'+k, 'from':edge['from'], 'to':edge['to'],
                            'kind':edge.get('kind','next'), 'condition':edge.get('condition'),
                            'source_order':self.order_checks[k], 'evidence':self.sources[k]})
