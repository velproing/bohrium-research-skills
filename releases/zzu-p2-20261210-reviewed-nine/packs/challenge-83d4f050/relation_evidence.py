"""Check simple, explicit statements before adding a scientific arrow."""
import re
import hashlib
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
UNRESOLVED_LANGUAGE = re.compile(
    r'\b(?:not|no|never|neither|cannot|fails?|failed|may|might|could|would|if|unless|'
    r'hypothes\w*|predict\w*|propos\w*|uncertain\w*|speculat\w*|unclear|unknown|'
    r'unresolved|unproven|unconfirmed|unverified|inconclusive|debatable|questionable|whether|'
    r'allegedly|reportedly|suggests?|suggested|appears?|seems?|potentially|possibly|presumably|'
    r'likely|unlikely|lack|lacks|lacking|absence|absent|without|limited)\b'
    r'|\b(?:remains?\s+to\s+be|yet\s+to\s+be|to\s+be\s+determined)\b'
    r'|不|未|无|否|假设|可能|预测|推测|是否|尚待|有待|据称|或许|缺乏|存疑|不明',re.I)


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


def explicit_relation(text, source, target, zones, all_nodes=None):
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
        # A restricted extension: factual adverbs and enumerated, named objects.
        # Do not discard arbitrary words: "possibly", "not" and "fails to" are not adverbs here.
        known = set().union(*(names_of(n) for n in (all_nodes or {}).values())) | a | b
        atom = noun(known)
        joined = atom + r'(?:\s*(?:,\s*(?:and\s+)?|and\s+|、|及)\s*' + atom + r')*'
        def includes(part, names):
            pieces = re.split(r'\s*(?:,\s*(?:and\s+)?|\band\b|、|及)\s*', part, flags=re.I)
            return any(re.fullmatch(noun(names), p, re.I) for p in pieces)
        for kind,(active,passive) in PREDICATES.items():
            for orientation,left,right in [('forward',a,b),('reverse',b,a)]:
                m=re.fullmatch(r'('+joined+r')\s+(?:(?:directly|specifically)\s+)?(?:'+active+r')\s+('+joined+r')',text,re.I)
                if m and includes(m[1],left) and includes(m[2],right):
                    hits.add((kind,orientation))
                if passive:
                    m=re.fullmatch(r'('+joined+r')\s+(?:is|was|are|were)\s+(?:(?:directly|specifically)\s+)?(?:'+passive+r')\s+by\s+('+joined+r')',text,re.I)
                    if m and includes(m[2],left) and includes(m[1],right):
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


def reviewed_relation(edge, evidence, statement, nodes, root):
    """Validate an explicit agent interpretation without pretending to certify its science."""
    review=edge.get('semantic_review')
    if review is None:
        return None
    if not isinstance(review,dict): raise ValueError('semantic_review must be an object')
    if UNRESOLVED_LANGUAGE.search(statement):
        raise ValueError('Agent review cannot automatically release a negated, hypothetical or uncertain relation; cite a separate affirmative statement or retain the review item')
    if review.get('relation')!=edge['type'] or review.get('polarity')!='affirmative' or review.get('certainty')!='asserted':
        raise ValueError('Agent interpretation must declare the proposed relation, affirmative polarity and asserted certainty')
    source_file=(root/evidence['file']).resolve()
    digest=hashlib.sha256(source_file.read_bytes()).hexdigest()
    if review.get('source_sha256')!=digest:
        raise ValueError('Agent review source hash differs from the current source')
    if not isinstance(review.get('reason'),str) or len(review['reason'].strip())<20:
        raise ValueError('Agent review needs a substantive interpretation reason')
    if review.get('reviewer') not in ('agent','human'):
        raise ValueError('Agent review must identify reviewer as agent or human')
    spans={}
    for role in ('subject','object','predicate'):
        span=review.get(role,{})
        start,end=span.get('start'),span.get('end')
        if type(start)!=int or type(end)!=int or not 0<=start<end<=len(statement) or statement[start:end]!=span.get('text'):
            raise ValueError('Agent review '+role+' span does not match the complete normalized statement')
        spans[role]=span
    if spans['subject']['text'].casefold() not in names_of(nodes[edge['from']]) or spans['object']['text'].casefold() not in names_of(nodes[edge['to']]):
        raise ValueError('Agent review subject/object must name the requested endpoint or its declared alias; resolve pronouns separately')
    if any(max(spans[a]['start'],spans[b]['start'])<min(spans[a]['end'],spans[b]['end']) for a,b in [('subject','object'),('subject','predicate'),('object','predicate')]):
        raise ValueError('Agent review spans overlap')
    voice=review.get('voice','active')
    if edge['type'] not in PREDICATES:
        raise ValueError('The reviewed-statement route currently supports named regulatory and binding predicates; use explicit movement statements for transport')
    active,passive=PREDICATES[edge['type']]
    pattern=passive if voice=='passive' else active
    if voice not in ('active','passive') or not pattern or not re.fullmatch(pattern,spans['predicate']['text'],re.I):
        raise ValueError('Reviewed predicate does not match the declared relation and voice')
    s,o,p=spans['subject'],spans['object'],spans['predicate']
    if voice=='active' and not s['end']<=p['start']<p['end']<=o['start']:
        raise ValueError('Reviewed active direction contradicts the located subject/predicate/object order')
    if voice=='passive' and not (o['end']<=p['start']<p['end']<=s['start'] and re.search(r'\bby\b',statement[p['end']:s['start']],re.I)):
        raise ValueError('Reviewed passive direction needs object, predicate, by, and subject in source order')
    condition=review.get('condition')
    if condition is not None and (not isinstance(condition,str) or not condition.strip() or condition not in statement):
        raise ValueError('Agent review condition must be an exact nonempty source phrase or null')
    if edge.get('condition') and edge['condition']!=condition:
        raise ValueError('Agent review condition differs from the declared condition')
    return {**evidence,'condition':condition,'review_mode':'agent_interpretation' if review['reviewer']=='agent' else 'human_interpretation',
            'semantic_review':review,'source_sha256':digest,'scientific_verification':'requires source-context judgement'}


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
    sentence_endings = {}
    begin = 0
    for stop in re.finditer(r'[.!?]+(?=\s|$)|[。！？]+|\n\s*\n|\Z',source):
        sentence = source[begin:stop.start()]
        first = begin + len(sentence)-len(sentence.lstrip())
        last = begin + len(sentence.rstrip())
        if start_limit <= first < last <= end_limit:
            sentence_endings.setdefault(' '.join(sentence.split()),set()).add(stop.group())
        begin = stop.end()
    trimmed = quote.rstrip('.!?。！？;；').strip()
    if trimmed not in sentence_endings:
        return evidence, 'The quote is not an entire independently checkable source statement.'
    # Recover punctuation even if the caller supplied the words without their ending.
    endings = sentence_endings[trimmed]
    terminal = quote[len(trimmed):].strip()
    if terminal and terminal in endings:
        endings = {terminal}
    if any('?' in ending or '？' in ending for ending in endings):
        return evidence, 'The cited source contains a question; supply a separate declarative observation before drawing this relation.'
    src, dst = nodes[edge['from']], nodes[edge['to']]
    hits = explicit_relation(trimmed, src, dst, zones, nodes)
    condition = None
    if not hits:
        main, condition = scoped_statement(trimmed)
        if condition:
            hits = explicit_relation(main, src, dst, zones, nodes)
    if len(hits)!=1:
        reviewed=reviewed_relation(edge,evidence,trimmed,nodes,root)
        if reviewed is not None:
            return reviewed,None
        return evidence, 'The supplied passage does not resolve these endpoints, relation and direction unambiguously.'
    kind,orientation = hits.pop()
    if kind != edge['type'] or (orientation=='reverse' and kind not in UNDIRECTED):
        raise ValueError(f"Edge {edge['id']}: verified statement describes {orientation} {kind}; check the requested endpoints and relation type")
    if edge.get('condition') and edge['condition'] != condition:
        raise ValueError(f"Edge {edge['id']}: supplied condition differs from the full source clause")
    return {**evidence, 'condition':condition,'review_mode':'restricted_grammar'}, None
