"""Check simple, explicit statements before adding a scientific arrow."""
import re
from art import extract, source_rows


# Only whole declarative statements in the source are mechanically accepted.
# Complex, hypothetical and observational passages stay available for review.
PREDICATES = {
    'activate': (r'activates?|activated|激活', r'activated'),
    'inhibit': (r'inhibits?|inhibited|suppresses|suppressed|抑制', r'inhibited|suppressed'),
    'modify': (r'modif(?:y|ies|ied)|phosphorylates?|phosphorylated|修饰|磷酸化', r'modified|phosphorylated'),
    'recruit': (r'recruits?|recruited|招募', r'recruited'),
    'sequence': (r'precedes?|preceded|先于', r'preceded'),
    'bind': (r'binds?\s+to|bound\s+to|结合', None),
    'associate': (r'associates?\s+with|associated\s+with|关联', None),
}
UNDIRECTED = {'bind','associate'}


def scoped_statement(statement):
    """Split a single affirmative observation from its stated experimental setting."""
    scope = r'(?:(?:only\s+)?(?:under|in|during|after|before|at)\s+)[^,;:?!，。；]{1,80}'
    for pattern in (rf'(?P<scope>{scope}),\s*(?P<main>.+)',
                    rf'(?P<main>.+?)\s+(?P<scope>{scope})',
                    r'(?P<scope>在[^，。；,;]{1,48}(?:时|下|中))[，,]\s*(?P<main>.+)'):
        m = re.fullmatch(pattern, statement, flags=re.I)
        if not m:
            continue
        condition = m['scope'].strip()
        if re.search(r'\b(?:assum\w*|hypothe\w*|predict\w*|model(?:led)?|simulat\w*|propos\w*|'
                     r'imagin\w*|speculat\w*|uncertain\w*|may|might|could|would|if|unless|belief|theory|'
                     r'no|nobody|neither|never|not|without\s+evidence)\b'
                     r'|假设|预测|推测|可能|模拟|并非|尚未|无法', condition, re.I):
            continue
        return m['main'].strip(), condition
    return statement, None


def names_of(item, *, zone=False):
    names = {item['label'].strip(), *(s.strip() for s in item.get('aliases', []))}
    if zone:
        for name in tuple(names):
            names.add(re.sub(r'\s+compartment$', '', name, flags=re.I))
    return {x.casefold() for x in names if x}


def noun(names):
    return r'(?:the\s+|an?\s+)?(?:'+'|'.join(re.escape(x) for x in sorted(names,key=len,reverse=True))+')'


def explicit_relation(text, source, target, zones):
    a, b = names_of(source), names_of(target)
    hits = set()
    def matches(expr):
        return re.fullmatch(expr, text, flags=re.I) is not None
    if a.isdisjoint(b):
        for kind,(active,passive) in PREDICATES.items():
            for orientation, left, right in [('forward',a,b),('reverse',b,a)]:
                if matches(noun(left)+r'\s*(?:'+active+r')\s*'+noun(right)):
                    hits.add((kind,orientation))
                if passive and matches(noun(right)+r'\s+(?:is|was|are|were)\s+(?:'+passive+r')\s+by\s+'+noun(left)):
                    hits.add((kind,orientation))
    zone_a, zone_b = source.get('zone'), target.get('zone')
    if a & b and zone_a in zones and zone_b in zones and zone_a!=zone_b:
        shared = a & b
        # Allow the common participial rendering of an English tag label.
        shared |= {'tagged '+n[:-4] for n in shared if n.endswith(' tag')}
        za,zb = names_of(zones[zone_a],zone=True),names_of(zones[zone_b],zone=True)
        if za.isdisjoint(zb):
            motion=r'\s+(?:moves?|moved|travels?|traveled|translocates?|translocated|(?:is|was)\s+transported)\s+from\s+'
            for orientation,left,right in [('forward',za,zb),('reverse',zb,za)]:
                if matches(noun(shared)+motion+noun(left)+r'\s+(?:to|into)\s+'+noun(right)):
                    hits.add(('transport',orientation))
                if matches(noun(shared)+r'\s*(?:从|由)\s*'+noun(left)+r'\s*(?:转移到|转运至|移至|进入)\s*'+noun(right)):
                    hits.add(('transport',orientation))
    return hits


def review_relation(edge, nodes, zones, root):
    evidence = source_rows(edge,root)
    quote = ' '.join(evidence['quote'].split()).strip()
    source = extract((root/evidence['file']).resolve(),evidence.get('page'))
    # A substring can reverse the meaning of a sentence ("we cannot conclude
    # that A inhibits B"). Match the actual complete source sentence first.
    start_limit, end_limit = 0, len(source)
    if 'line' in evidence and not evidence['file'].lower().endswith('.pdf'):
        lines = source.splitlines(keepends=True)
        start_limit = sum(map(len, lines[:evidence['line']-1]))
        end_limit = sum(map(len, lines[:evidence.get('end_line',evidence['line'])]))
    sentences = set()
    begin = 0
    for stop in re.finditer(r'[.!?]+(?=\s|$)|[。！？]+|\n\s*\n|\Z',source):
        sentence = source[begin:stop.start()]
        first = begin + len(sentence)-len(sentence.lstrip())
        last = begin + len(sentence.rstrip())
        if start_limit <= first < last <= end_limit:
            sentences.add(' '.join(sentence.split()))
        begin = stop.end()
    trimmed = quote.rstrip('.!?。！？;；').strip()
    if trimmed not in sentences:
        return evidence, 'The quote is not an entire independently checkable source statement.'
    src, dst = nodes[edge['from']], nodes[edge['to']]
    hits = explicit_relation(trimmed, src, dst, zones)
    condition = None
    if not hits:
        main, condition = scoped_statement(trimmed)
        if condition:
            hits = explicit_relation(main, src, dst, zones)
    if len(hits)!=1:
        return evidence, 'The supplied passage does not resolve these endpoints, relation and direction unambiguously.'
    kind,orientation = hits.pop()
    if kind != edge['type'] or (orientation=='reverse' and kind not in UNDIRECTED):
        raise ValueError(f"Edge {edge['id']}: verified statement describes {orientation} {kind}; check the requested endpoints and relation type")
    if edge.get('condition') and edge['condition'] != condition:
        raise ValueError(f"Edge {edge['id']}: supplied condition differs from the full source clause")
    return {**evidence, 'condition':condition}, None
