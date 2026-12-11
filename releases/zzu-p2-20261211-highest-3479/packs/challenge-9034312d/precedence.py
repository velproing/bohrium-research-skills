"""Compare explicit task-order language with proposed workflow endpoints."""
import re
from art import extract


def source_sentence(root, evidence):
    raw = extract((root/evidence['file']).resolve(),evidence.get('page'))
    lo, hi = 0, len(raw)
    if not evidence['file'].lower().endswith('.pdf'):
        lines = raw.splitlines(keepends=True)
        lo = sum(map(len,lines[:evidence['line']-1]))
        hi = sum(map(len,lines[:evidence.get('end_line',evidence['line'])]))
    quote = ' '.join(evidence['quote'].split()).strip('.!?。！？ ').casefold()
    sentences = set()
    # Include the rest of a source sentence if the supplied quotation is truncated.
    for m in re.finditer(r'[^.!?。！？]+(?:[.!?。！？]+|$)',raw):
        if m.end() <= lo or m.start() >= hi:
            continue
        context = ' '.join(m[0].split()).strip('.!?。！？ ').casefold()
        if quote and quote in context:
            sentences.add(context)
    return sentences.pop() if len(sentences)==1 else None


def names(step):
    tokens = [step['stage'], *step.get('aliases', [])]
    result = set()
    for entry in tokens:
        name = ' '.join(entry.split()).casefold()
        if name:
            result.add(name)
            short = re.sub(r'^(?:read|record|complete|start)\s+(?:the\s+)?','',name)
            if short and short != name:
                result.add(short)
    return result


def mentions(text,labels):
    return any(re.search((r'(?<![a-z0-9])' if label[0].isascii() and label[0].isalnum() else '')+
                         re.escape(label)+(r'(?![a-z0-9])' if label[-1].isascii() and label[-1].isalnum() else ''),
                         text) for label in labels)


def direction(edge, steps, root, ev):
    text = source_sentence(root, ev)
    if not text or re.search(r"\b(?:not|never|unless|may|might|possibly|unclear|hypothesi[sz]ed)\b|n't\b|不一定|不得|不能|不确定|尚未|未能|可能",text):
        return 'review'
    if re.search(r'\b(?:if|provided that)\b|如果|若|仅当', text) and not edge.get('condition'):
        return 'review'
    order_terms = re.findall(r'\b(?:before|after|precedes?|follows?|requires?|then)\b|先于|晚于|完成后|之后', text)
    if len(order_terms)>1 or ';' in text or '；' in text:
        return 'review'
    source, target = names(steps[edge['from']]), names(steps[edge['to']])
    if source & target:
        return 'review'
    # Each pattern partitions one directly ordered clause into the two operands.
    # Do not interpret coincidental word order when the construction is unknown.
    patterns = (
        (r'after\s+(.+?)[,，]\s*(.+)', False),
        (r'before\s+(.+?)[,，]\s*(.+)', True),
        (r'(?:return|go back)\s+from\s+(.+?)\s+to\s+(.+)', False),
        (r'use\s+(.+?)\s+(?:for|to start)\s+(.+)', False),
        (r'(.+?)\s+(?:before|precedes?|is followed by|must precede)\s+(.+)', False),
        (r'(.+?)\s+(?:after|follows?|requires?|depends on|is preceded by|is enabled by|is contingent on)\s+(.+)', True),
        (r'(.+?)[,;]?\s+then\s+(.+)', False),
        (r'(?:先|首先)(.+?)[，,；;]?\s*(?:再|然后|随后)(.+)', False),
        (r'(?:待|完成)?(.+?)(?:完成后|之后|以后)[，,]?\s*(.+)', False),
        (r'(.+?)(?:先于|必须先于)(.+)', False),
        (r'(.+?)(?:依赖于|必须晚于)(.+)', True),
    )
    for pattern, swap in patterns:
        match = re.fullmatch(pattern,text)
        if match:
            left,right = match.groups()
            if swap:
                left,right=right,left
            forward = mentions(left,source) and mentions(right,target)
            reverse = mentions(left,target) and mentions(right,source)
            if forward != reverse:
                if reverse:
                    raise ValueError(f"Stage link {edge['id']} ({edge['from']} -> {edge['to']}) reverses the order in its source: {ev['quote']}")
                return 'source order matched'
            return 'review'
    return 'review'
