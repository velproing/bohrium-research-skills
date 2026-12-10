"""Check direct scalar readings against the actual, page-verified slide excerpts."""
from decimal import Decimal
import re
import unicodedata


# Only multiplicative conversions with unambiguous dimensions are automatic.
UNITS = {
    "V": ("V", 0), "mV": ("V", -3), "μV": ("V", -6),
    "g": ("g", 0), "kg": ("g", 3), "mg": ("g", -3), "μg": ("g", -6),
    "s": ("s", 0), "ms": ("s", -3), "μs": ("s", -6),
    "m": ("m", 0), "cm": ("m", -2), "mm": ("m", -3), "μm": ("m", -6), "nm": ("m", -9),
    "L": ("L", 0), "mL": ("L", -3), "μL": ("L", -6),
    "%": ("%", 0), "unit": ("units", 0), "units": ("units", 0),
}
NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
QUANTITY = re.compile(r"(?<![A-Za-z0-9_.,+−-])(" + NUMBER + r")\s*("
                      + "|".join(sorted(UNITS, key=len, reverse=True))
                      + r")(?![A-Za-z0-9_μ/^²³·]|\s+[/·^])")
SPLIT = re.compile(r"[;；。\n]|\.(?=\s|$)")

# Keep qualifiers outside the quoted substring. Do not split at decimal points
# or line wraps, which are common inside PDF sentences.
SENTENCE_END = re.compile(r"[。！？]|[!?](?=\s|$)|(?<!\bFig)(?<!\bTab)(?<!\be\.g)(?<!\bi\.e)\.(?=\s|$)", re.I)
SCOPE = {
    "upper bound":r"\bat most\b|\bup to\b|\bno (?:more|greater) than\b|(?<!no )\b(?:less|fewer) than\b|\bupper (?:limit|bound)\b|不(?:高|大)于|不超过|至多|上限|(?<!不)小于|[<≤]",
    "lower bound":r"\bat least\b|\bno (?:less|fewer) than\b|(?<!no )\b(?:more|greater) than\b|\blower (?:limit|bound)\b|不少于|不低于|至少|下限|(?<!不)大于|[>≥]",
    "negation":r"\b(?:not|never|neither|unable|cannot|unconfirmed|failed to)\b|n't\b|未能|并未|未经|不能|并非|尚未|没有",
    "hypothesis":r"\b(?:hypothes\w*|assum\w*|might|may|would|could|predicted|if|unless)\b|假设|推测|可能|预测|若",
    "restriction":r"\b(?:only|among|subgroup|restricted to|in the subset)\b|仅在|仅限|亚组|子组",
    "approximation":r"\b(?:approximately|roughly|about)\b|大约|约为|[≈~]",
}


def enclosing_context(page, quote):
    """Recover each full physical-page sentence touched by a verified excerpt."""
    ends = [m.end() for m in SENTENCE_END.finditer(page)]
    contexts = []
    for found in re.finditer(re.escape(quote), page):
        start = max((i for i in ends if i <= found.start()), default=0)
        end = next((i for i in ends if i >= found.end()), len(page))
        ctx = page[start:end].strip()
        if ctx not in contexts:
            contexts.append(ctx)
    return contexts


def contextual_status(clause, entries, matched, status, slide, field):
    """Refuse lost qualifiers; non-literal paraphrases with extra context need review."""
    statuses = []
    visible, _ = signature(clause)
    for index in {m[0] for m in matched}:
        entry = entries[index-1]
        contexts = entry["source_contexts"]
        if len(contexts) != 1:
            statuses.append("ambiguous")
            continue
        context = contexts[0]
        lost = [label for label,pattern in SCOPE.items()
                if re.search(pattern,context,re.I) and not re.search(pattern,clause,re.I)]
        if lost:
            statuses.append("missing " + ", ".join(lost))
            continue
        full, _ = signature(context.rstrip(".!?。！？"))
        # Plain labelled scalar rows can share one sentence separated by a semicolon.
        group = entry.get("group")
        row_parts = re.split(r"[;；]",context.rstrip(".!?。！？"))
        table_rows = (group and all(re.fullmatch(r"[^:：;；]{1,60}[:：]\s*"+NUMBER+
                     r"\s*[A-Za-zμµ%]+",p.strip()) for p in row_parts))
        full_quote = entry["quote"].strip().rstrip(".!?。！？")
        exact_context = full_quote == context.rstrip(".!?。！？")
        if visible == full or (table_rows and any(p.strip()==full_quote for p in row_parts)):
            statuses.append("supported")
        elif exact_context and not any(re.search(p,context,re.I) for p in SCOPE.values()):
            statuses.append("supported" if any(signature(p)[0]==visible for p in clauses(context)) else "review")
        else:
            statuses.append("review")
    if statuses and all(s.startswith("missing ") for s in statuses):
        raise ValueError(f"Slide {slide} {field}: source context qualification conflict ({statuses[0]}): {clause}")
    if statuses and all(s == "supported" for s in statuses):
        return status
    return "editorial review required"


def clauses(text):
    text = unicodedata.normalize("NFC", text).replace("µ", "μ").replace("−", "-")
    return [" ".join(part.split()) for part in SPLIT.split(text) if part.strip()]


def signature(text):
    values = []
    def scalar(match):
        value = Decimal(match[1])
        dimension, power = UNITS[match[2]]
        # Shift the exponent directly without rounding through a Decimal context.
        sign, digits, exponent = value.as_tuple()
        values.append((dimension, Decimal((sign, digits, exponent + power))))
        return "{quantity}"
    return QUANTITY.sub(scalar, text).strip().casefold(), values


def starts_group(clause, group):
    return bool(group and re.match(re.escape(group) + r"(?![A-Za-z0-9_])",
                                   clause, flags=re.IGNORECASE))


def split_comparison(segment, separator):
    if not separator:
        return [segment]
    start, parts = 0, []
    for match in separator.finditer(segment):
        if re.search(r"\d",segment[start:match.start()]):
            parts.append(segment[start:match.start()].strip())
            start = match.end()
    return parts+[segment[start:].strip()]


def audit_numbers(title, bullets, evidence, slide, derivations=()):
    sources = []
    for index, entry in enumerate(evidence, 1):
        group = entry.get("group", "")
        for source in clauses(entry["quote"]):
            skeleton, values = signature(source)
            sources.append((index, source, skeleton, values, group))
        if group and not any(starts_group(s, group) and len(v) == 1
                             for i, s, _, v, _ in sources if i == index):
            raise ValueError(f"Slide {slide}: group label requires a quoted row or clause starting with that label and one scalar")
    rows = []
    labels = {r[4] for r in sources if r[4]}
    group_pattern = "|".join(re.escape(s) for s in sorted(labels,key=len,reverse=True))
    group_break = (re.compile(r"(?:,\s*|，|\s+(?:and|versus|vs\.?)\s+|，而|而)(?=(?:"
                              + group_pattern + r")(?![A-Za-z0-9_]))", re.I) if labels else None)
    manual = {}
    for item in derivations:
        refs = item.get("evidence_indices")
        key = (item["field"], item["text"])
        if (key in manual or not isinstance(refs,list) or not refs or
                any(type(i) is not int or not 1 <= i <= len(evidence) for i in refs) or
                not isinstance(item.get("calculation"),str) or not item["calculation"].strip()):
            raise ValueError(f"Slide {slide}: a derived statement requires exact text, valid sources and a calculation")
        manual[key] = item
    fields = [("claim", title)] + [(f"points[{i}]", text) for i, text in enumerate(bullets)]
    for field, text in fields:
        segments = [part for segment in clauses(text) for part in split_comparison(segment, group_break)]
        for clause in segments:
            if not re.search(r"\d", clause):
                continue
            skeleton, values = signature(clause)
            same_row = [r for r in sources if r[2] == skeleton]
            groups = [r for r in sources if starts_group(clause, r[4]) and starts_group(r[1], r[4])]
            # Shared predicates (e.g. A and B measured 3 and 5, respectively)
            # need the reviewer to map the values unless they are directly quoted.
            mentioned = [g for g in labels if re.search(r"(?<![A-Za-z0-9_])"+re.escape(g)+r"(?![A-Za-z0-9_])",clause,re.I)]
            if len(mentioned)>1:
                groups = []
            # If a stated group has a source row, another group's number cannot support it.
            candidates = groups or same_row or sources
            # Excerpts containing unsupported unit tokens retain case-sensitive identity.
            verbatim = [r for r in candidates if r[1] == clause]
            precise = [r for r in candidates if r[2] == skeleton and r[3] == values and values]
            all_numeric_tokens_accounted = not re.search(r"\d", QUANTITY.sub("", clause))
            derivation = manual.pop((field,clause),None)
            if derivation:
                rows.append({"field":field, "text":clause, "status":"editorial review required",
                             "evidence_indices":derivation["evidence_indices"],
                             "proposed_calculation":derivation["calculation"]})
                continue
            if verbatim:
                status, matches = "verbatim excerpt", verbatim
            elif precise and all_numeric_tokens_accounted:
                status, matches = "aligned scalar expression", precise
            elif values and (same_row and not any(r[3] == values for r in same_row)
                             or not all(any(v in row[3] for row in candidates) for v in values)):
                raise ValueError(f"Slide {slide} {field}: unsupported reading, unit or group in '{clause}'. Check the original source and cite the matching value")
            else:
                status = "editorial review required"
                matches = [r for r in candidates if values and all(v in r[3] for v in values)]
            scope_sources = matches or [r for r in candidates if values and any(v in r[3] for v in values)]
            status = contextual_status(clause, evidence, scope_sources, status, slide, field)
            rows.append({"field":field, "text":clause, "status":status,
                         "evidence_indices":sorted({r[0] for r in matches})})
    if manual:
        raise ValueError(f"Slide {slide}: derived statement does not match the visible clause")
    return rows
