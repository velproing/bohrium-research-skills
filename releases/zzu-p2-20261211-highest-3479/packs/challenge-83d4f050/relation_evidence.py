"""Check simple, explicit statements before adding a scientific arrow."""
import re
import hashlib
from art import extract, source_rows


# Only whole declarative statements in the source are mechanically accepted.
# Complex, hypothetical and observational passages stay available for review.
PREDICATES = {
    'activate': (r'activates?|activated|激活', r'activated'),
    'inhibit': (r'inhibits?|inhibited|suppresses|suppressed|抑制', r'inhibited|suppressed'),
    'modify': (r'modif(?:y|ies|ied)|(?:de)?phosphorylates?|(?:de)?phosphorylated|ubiquitinates?|ubiquitinated|methylates?|methylated|修饰|去磷酸化|磷酸化|泛素化|甲基化', r'modified|(?:de)?phosphorylated|ubiquitinated|methylated'),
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


def review_relation(edge,nodes,zones,root):
    evidence=source_rows(edge,root)
    statement=' '.join(evidence['quote'].split()).strip().rstrip('.!?。！？;；')
    original=extract((root/evidence['file']).resolve(),evidence.get('page'))
    contexts=[' '.join(s.split()).strip() for s in re.findall(r'[^.!?。！？]+(?:[.!?。！？]+|$)',original)]
    contexts=[s for s in contexts if statement in s]
    # Keep surrounding negation/question marks when an excerpt has omitted them.
    # Exact named entities are masked only for uncertainty detection (e.g. the
    # chemical entity "NO" is not the negative determiner "no").
    def risky(text):
        masked=text
        for item in nodes.values():
            for name in [item['label'],*item.get('aliases',[])]:
                masked=re.sub(r'(?<!\w)'+re.escape(name)+r'(?!\w)','ENTITY',masked)
        return '?' in text or '？' in text or UNRESOLVED_LANGUAGE.search(masked)
    if edge.get('withhold_reason'):
        return evidence,str(edge['withhold_reason'])
    if risky(evidence['quote']) or any(risky(s) for s in contexts):
        return evidence,'Negated, uncertain or hypothetical source scope requires review; do not infer an affirmative relation.'
    src,dst=nodes[edge['from']],nodes[edge['to']]
    hits=explicit_relation(statement,src,dst,zones,nodes);condition=None
    if not hits:
        main,condition=scoped_statement(statement)
        if condition:hits=explicit_relation(main,src,dst,zones,nodes)
    mode='restricted_grammar';extra={}
    if len(hits)!=1:
        from clause_evidence import compound_relation
        compound=compound_relation(statement,src,dst,zones,nodes)
        if compound:
            hits={compound.pop('hit')};condition=compound.get('condition');extra=compound;mode='source_clause_grammar'
    if len(hits)==1:
        kind,orientation=next(iter(hits))
        if kind!=edge['type'] or orientation=='reverse' and kind not in UNDIRECTED:
            raise ValueError('Source describes a different relation or reverse direction')
        if edge.get('condition') and edge['condition']!=condition:
            raise ValueError('Declared condition differs from the source clause')
        return {**evidence,**extra,'condition':condition,'review_mode':mode},None
    condition=edge.get('condition')
    if condition is not None and (not isinstance(condition,str) or condition not in evidence['quote']):
        raise ValueError('A manually interpreted condition must preserve its actual source phrase')
    return {**evidence,'condition':condition,'review_mode':'agent_source_interpretation','manual_review_required':True},None
