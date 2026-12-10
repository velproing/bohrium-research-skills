"""Check a result sentence's two categories, measured field and ordering."""
import re
from decimal import Decimal

from units import declaration_in_context, normalized


COMPARATIVE = re.compile(
    r'\b(?:higher|lower(?:s|ed)?|greater|smaller|larger|less|more|equal|same|unchanged|rais\w*|'
    r'increas\w*|decreas\w*|reduc\w*|improv\w*|outperform\w*|exceed\w*)\b|'
    r'[<>=≤≥]|高于|低于|大于|小于|等于|相同|相等|增加|降低|升高|下降|不变|更高|更低|持平', re.I)
SIGNS = {'higher':1, 'greater':1, 'larger':1, 'lower':-1, 'smaller':-1,
         'less':-1, 'equal':0, 'the same':0, '高于':1, '大于':1,'低于':-1,'小于':-1,'等于':0,
         '>':1,'<':-1,'=':0}
NUMBER=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?'


def split_scope(text):
    """Retain a literal leading experimental condition, never remove a hedge."""
    text=' '.join(text.split()).strip()
    found=re.fullmatch(r'((?:At|Under|During) [^,;.!?]{1,120}),\s*(.+)',text,re.I)
    if not found:
        return '',text
    scope,statement=found.groups()
    if re.search(r'\b(?:hypothetical|assum\w*|uncertain|might|may|not|no|failed|could|if)\b',scope,re.I):
        return '',text
    return scope,statement


def parse(text, data, field):
    """Recognize only direct comparisons. Return no interpretation for qualifiers."""
    text = ' '.join(text.split()).rstrip('.。').strip()
    names = '|'.join(re.escape(s) for s in sorted(data,key=len,reverse=True))
    def category(key):
        # Bind a printed number only to the category immediately preceding it.
        quantity = rf'\s*[（(](?P<{key}_value>{NUMBER})\s*(?P<{key}_unit>[^()（）\s]+)[）)]'
        return rf'(?:the\s+)?(?P<{key}>{names})(?:\s+(?:condition|group))?(?:{quantity})?'
    left, right = category('left'), category('right')
    metric = re.escape(field)
    sign = r'(?P<sign>higher|lower|greater|smaller|larger|less)'
    measured = rf'(?:measured\s+)?{metric}'
    patterns = [
        rf'{left}\s+(?:has|had|showed)\s+{sign}\s+{measured}(?:\s+than\s+{right})?',
        rf'{measured}\s+(?:is|was)\s+{sign}\s+(?:in|for)\s+{left}\s+than\s+(?:(?:in|for)\s+)?{right}',
        rf'{left}\s+and\s+{right}\s+(?:have|had|showed)\s+(?P<sign>equal|the same)\s+{measured}',
        rf'{left}\s*(?:的)?\s*{metric}\s*(?P<sign>高于|低于|大于|小于|等于)\s*{right}',
        rf'{metric}\s*[:：]\s*{left}\s*(?P<sign>[<>=])\s*{right}',
    ]
    for pattern in patterns:
        m = re.fullmatch(pattern,text,re.I)
        if m:
            a = m['left'].casefold()
            b = m['right'].casefold() if m['right'] else None
            if b is None and len(data)==2:
                b = next(key for key in data if key!=a)
            if b is not None and a!=b:
                for key, name in (('left',a),('right',b)):
                    if m[key+'_value'] is None:
                        continue
                    row=data[name]
                    unit=normalized(m[key+'_unit'])
                    versions={row['provenance']['source_unit']:Decimal(row['provenance']['source_value']),
                              row['provenance']['unit']:row['number']}
                    if unit not in versions:
                        return None
                    if Decimal(m[key+'_value']) != versions[unit]:
                        raise ValueError(f"Printed comparison value for {row['label']} differs from its source cell")
                return a,b,SIGNS[m['sign'].casefold()]
    return None


def audit_claim(text, source, values, scale, root):
    evidence_text = declaration_in_context(root,source)
    # Without a recognized comparison the program makes no semantic certification.
    if not any(COMPARATIVE.search(s) for s in (text,source['quote'])):
        return {'status':'outside comparison check','text':text}
    groups = {row['label'].strip().casefold():row for row in values}
    outcome = {'status':'needs review','text':text,'evidence':source}
    if not scale or len(groups)!=len(values) or len(groups)<2:
        return {**outcome,'reason':'No unique numeric categories to compare.'}
    field = scale['label']
    shown_scope,shown_statement=split_scope(text)
    source_scope,source_statement=split_scope(evidence_text)
    if shown_scope and shown_scope.casefold()!=source_scope.casefold():
        raise ValueError('Displayed experimental condition differs from the full source comparison')
    parsed = parse(shown_statement,groups,field)
    quoted = parse(source_statement,groups,field)
    rows = {}
    for label, comparison in (('claim',parsed),('source',quoted)):
        if comparison is None:
            continue
        left,right,stated = comparison
        a,b=groups[left],groups[right]
        order=int(a['number']>b['number'])-int(a['number']<b['number'])
        if stated!=order:
            raise ValueError(f"{label} comparison conflicts with table: {a['label']}={a['printed']}, {b['label']}={b['printed']} ({field})")
        rows[label]={'left':a['mark']['id'],'right':b['mark']['id'],'left_value':a['printed'],
                     'right_value':b['printed'],'unit':a['provenance']['unit'],'sign':stated}
    if parsed is None or quoted is None:
        return {**outcome,**rows,'reason':'The full source and displayed statement do not both resolve to direct comparisons for this measured field.'}
    if set(parsed[:2])!=set(quoted[:2]):
        raise ValueError('Displayed and cited comparisons refer to different pairs of categories')
    # If an abbreviated workorder omitted a cited condition, restore it visibly.
    shown=text if shown_scope or not source_scope else source_scope+', '+text
    return {**outcome,**rows,'status':'verified direct comparison','field':field,
            'source_condition':source_scope,'displayed_text':shown,
            'condition_restored':bool(source_scope and not shown_scope)}
