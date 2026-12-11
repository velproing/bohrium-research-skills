"""Source-linked presentation wording, with mechanical guards and declared review.

This module verifies quotations and selected tokens, NOT scientific entailment.
The runtime Agent must read the originals and review every paraphrase in context.
"""
import re
import unicodedata


NUMBER=re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?")
CAUTION=re.compile(r"\b(may|might|could|suggests?|associated|association|not|no|only|under|within|observational)\b",re.I)
STRONG=re.compile(r"\b(proves?|guarantees?|always|causes?|eliminates?)\b",re.I)


def normalized(text):return " ".join(text.split())


# Read the ENTIRE suffix, not a prefix such as 'ms' inside 'ms²' or 'msXYZ'.
# Unsupported numerical wording is stopped for explicit native/source review.
UNIT_ATOMS=('degC','°C','kHz','Hz','MPa','kPa','mM','µM','μM','mL','ml','kg','mg',
            'ms','min','mm','cm','nm','um','µm','μm','s','h','%','m','g','K','V','mV','W','Pa')
ATOM='(?:'+'|'.join(re.escape(x) for x in sorted(UNIT_ATOMS,key=len,reverse=True))+')'
POWER=r'(?:\^[+-]?\d+|[⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+|[+-]\d+)?'
UNIT_FULL=re.compile(ATOM+POWER+r'(?:[/*·]'+ATOM+POWER+r')*\Z')
STOP={'and','or','but','under','at','in','for','to','of','with','without','was','were','is','are',
      'than','as','from','during','respectively','whereas','which','when','while','per'}
COUNTS={'sample','samples','participant','participants','subject','subjects','trial','trials',
        'group','groups','condition','conditions','replicate','replicates','experiment','experiments',
        'page','pages','figure','figures'}


def numeric_mentions(text):
    """Return literal number and whole following unit/count token, if any.

This intentionally does not infer unit conversions, labels in other languages,
or open-ended scientific notation. A missing/unknown suffix requires review.
"""
    text=unicodedata.normalize('NFC',text)
    result=[]
    for hit in NUMBER.finditer(text):
        number=hit.group();tail=text[hit.end():]
        if number.endswith('%'):
            result.append((number[:-1],'%','known'));continue
        bracket=re.match(r'\s*[\(\[]([^\)\]]+)[\)\]]([⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]*)',tail)
        if bracket:
            token=bracket.group(1).strip()+bracket.group(2)
            result.append((number,token,'known' if UNIT_FULL.fullmatch(token) else 'unsupported'))
            continue
        m=re.match(r'\s*([^\s,.;:!?()\[\]{}]+)',tail)
        token=m.group(1) if m else ''
        if not token or token.lower() in STOP:
            result.append((number,'','bare'));continue
        # A second unit after whitespace would otherwise be silently discarded.
        rest=tail[m.end():]
        continuation=re.match(r'\s+([^\s,.;:!?()\[\]{}]+)',rest)
        if continuation and (UNIT_FULL.fullmatch(continuation.group(1)) or
                             continuation.group(1).lower() in {'squared','cubed','per','times','/','*','·'}):
            token+=' '+continuation.group(1)
        typ='known' if UNIT_FULL.fullmatch(token) else ('count' if token.lower() in COUNTS else 'unsupported')
        result.append((number,token,typ))
    return result


def check_quantities(display,support):
    source=numeric_mentions(support)
    for number,unit,kind in numeric_mentions(display):
        matches=[(u,k) for n,u,k in source if n==number]
        if kind=='unsupported':
            raise ValueError('Unsupported numeric unit or suffix requires explicit source review: '+unit)
        if not matches:raise ValueError('Displayed number is absent from its mapped source')
        if (unit,kind) not in matches:
            raise ValueError('Displayed quantity must retain its complete source unit/count; conversion or missing units require explicit review')
        # Bare display is ambiguous when the same source number also has a unit.
        if kind=='bare' and any(k!='bare' for _,k in matches):
            raise ValueError('Ambiguous bare number: retain the source unit or select a narrower source quotation')


def check_text(item, quotes):
    text=item.get("text",quotes[0])
    if not isinstance(text,str) or not text.strip():raise ValueError("Displayed text must be nonempty")
    joined=" ".join(quotes)
    if item.get("mode","excerpt")=="excerpt":
        if not any(normalized(text) in quote for quote in quotes):
            raise ValueError("Displayed excerpt must occur in a verified passage; use mode=summary with explicit claim review for paraphrases")
        return text,{"mode":"excerpt","mechanical_checks":"verbatim source match"}
    if item.get("mode")!="summary":raise ValueError("Text mode must be excerpt or summary")
    review=item.get("review",{})
    if not isinstance(review,dict) or not all(isinstance(review.get(k),str) and review[k].strip() for k in ("reviewer","rationale")):
        raise ValueError("Summary requires reviewer and rationale from actual source review")
    claims=review.get("claims",[])
    if not isinstance(claims,list) or not claims:raise ValueError("Summary needs claim-to-source mappings")
    coverage=[]
    for claim in claims:
        span=claim.get("display","");refs=claim.get("sources",[])
        if not isinstance(span,str) or not span.strip() or span not in text:
            raise ValueError("Claim display must identify an actual displayed span")
        if not isinstance(refs,list) or not refs or any(type(i)is not int or not 0<=i<len(quotes) for i in refs):
            raise ValueError("Claim references must index verified source passages")
        support=" ".join(quotes[i] for i in refs)
        if set(NUMBER.findall(span))-set(NUMBER.findall(support)):
            raise ValueError("Summary introduces a number absent from its mapped source passages")
        check_quantities(span,support)
        qualifiers=claim.get("qualifiers",[])
        if not isinstance(qualifiers,list):raise ValueError("Qualifiers must be a list")
        for q in qualifiers:
            if type(q.get("source"))is not int or q["source"] not in refs:raise ValueError("Qualifier source must belong to the claim")
            if not q.get("source_text") or q["source_text"] not in quotes[q["source"]]:raise ValueError("Qualifier is absent from source")
            if not q.get("display_text") or q["display_text"] not in span:raise ValueError("Required condition or uncertainty absent from displayed claim")
            if not q.get("reason"):raise ValueError("Paraphrased qualifier needs a reason")
        for hit in CAUTION.finditer(support):
            term=hit.group().lower()
            if not re.search(r"\b"+re.escape(term)+r"\b",span,re.I) and not any(term in q["source_text"].lower() for q in qualifiers):
                raise ValueError("Source qualifier needs preservation or an explicit reviewed wording mapping: "+term)
        if {m.group().lower() for m in STRONG.finditer(span)}-{m.group().lower() for m in STRONG.finditer(support)}:
            raise ValueError("Summary strengthens the conclusion with an unsupported certainty/causality term")
        coverage.append(span)
    remaining=text
    for span in sorted(coverage,key=len,reverse=True):remaining=remaining.replace(span,"")
    if re.search(r"\w",remaining):raise ValueError("Every displayed claim must have a source mapping")
    return text,{"mode":"summary","reviewer":review["reviewer"],"rationale":review["rationale"],
                 "claims":claims,"mechanical_checks":"quote provenance, claim coverage, literal quantities and declared qualifiers",
                 "scientific_entailment":"not established by these checks; review source and final slide"}
