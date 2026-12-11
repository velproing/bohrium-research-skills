"""Bind replacement data to its native table coordinates and source observation."""
import csv
from decimal import Decimal
from pathlib import Path
import re


NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
UNIT = r"(?:[kcmnμµu]?V|[ckmnuμµ]?m|k?g|[mnuμµ]g|[mnuμµ]?s|m?L|Hz|kHz|m?A|°C|%|units?)"
QUALIFIED = re.compile(r"\b(?:not|never|unless|if|either|may|might|hypothetical|approximately|at most|at least|instead of|up to|except|but)\b|[≤≥<>≈~]|可能|假设|未能|不超过|至少|至多|而非|尚未",re.I)
GENERIC = {"", "recorded", "measurement", "reading", "result", "value", "measured", "数值", "读数", "测量值"}


def norm(s):
    return " ".join(s.replace("µ","μ").split())


def column_parts(label):
    label = norm(label)
    match = re.search(r"(?:\s*[\[(（]\s*("+UNIT+r")\s*[\])）]|(?:^|\s)("+UNIT+r"))$",label)
    if not match:
        return label, ""
    return label[:match.start()].strip(), next(v for v in match.groups() if v)


def literal(s):
    return r"(?<![A-Za-z0-9_])"+re.escape(s)+r"(?![A-Za-z0-9_])"


def check_saved_value(text, binding):
    scalar = re.fullmatch(r"("+NUMBER+r")\s*("+UNIT+r")?\s*[*†‡¹²³]*",norm(text))
    if (not scalar or Decimal(scalar[1])!=Decimal(binding["value"])
            or scalar[2] and scalar[2]!=binding["unit"]):
        raise ValueError("Final cell text must contain the whole verified value and corresponding unit")


def check_table_binding(table_rows, op, evidence, base):
    """Simple data matrix with the group in column 1 and metric/unit in row 1."""
    if not re.search(r"\d",op["new"]+op["old"]):
        return None
    row,col = op["row"]-1,op["column"]-1
    if not row or not col:
        raise ValueError("Numeric data correction must target a group row and a labelled data column")
    labels = [norm(r[0]) for r in table_rows[1:]]
    headers = [norm(s) for s in table_rows[0]]
    group, header = labels[row-1],headers[col]
    if (not group or not header or sum(x.casefold()==group.casefold() for x in labels)!=1 or
            sum(x.casefold()==header.casefold() for x in headers)!=1):
        raise ValueError("Ambiguous group or data header; inspect the native table")
    metric, unit = column_parts(header)
    measurement = re.fullmatch(r"("+NUMBER+r")\s*("+UNIT+r")?",norm(op["new"]))
    if not measurement or (measurement[2] and measurement[2]!=unit):
        raise ValueError("Data correction needs one scalar compatible with the native column unit")
    if metric.casefold() in GENERIC and not unit:
        raise ValueError("Neither a specific metric nor a measurement unit identifies the target column")
    value = Decimal(measurement[1])
    citation = op["evidence"]
    file=Path(base)/citation["file"]
    if file.suffix.lower() in (".csv", ".tsv"):
        loc=re.fullmatch(r"line\s+(\d+)",citation.get("locator",""),re.I)
        if not loc:
            raise ValueError("CSV provenance requires the physical data line")
        with file.open(encoding="utf-8-sig",newline="") as stream:
            reader=csv.reader(stream, delimiter='\t' if file.suffix.lower()=='.tsv' else ',')
            fields=[norm(s) for s in next(reader)]
            if fields.count(header)!=1:
                raise ValueError("CSV header must identify the exact target metric and unit")
            field=fields.index(header)
            match=None
            for record in reader:
                if reader.line_num==int(loc[1]):
                    match=record
                    break
        if (match is None or len(match)!=len(fields) or norm(match[0]).casefold()!=group.casefold()
                or not re.fullmatch(NUMBER,match[field].strip()) or Decimal(match[field].strip())!=value):
            raise ValueError("CSV group, measurement column or reading differs from the requested edit")
        source=match
    else:
        contexts=evidence.get("source_contexts",[])
        if len(contexts)!=1:
            raise ValueError("Supply a unique sentence or caption with the group, metric and value")
        source=norm(contexts[0]).rstrip(".。!?！？")
        if QUALIFIED.search(source):
            raise ValueError("Qualified or contrasting source requires review before a scalar cell replacement")
        # Independent labelled rows occasionally appear in one caption sentence.
        # Split only when every clause starts with a distinct known native row.
        fields=re.split(r"[;；]",source)
        if len(fields)>1:
            indexed={}
            for field in fields:
                matches=[g for g in labels if re.match(literal(g)+r"\s*[:：]",field.strip(),re.I)]
                if len(matches)!=1 or matches[0] in indexed:
                    raise ValueError("Compound source needs separately labelled rows or a single direct observation")
                indexed[matches[0]]=field.strip()
            if group not in indexed:
                raise ValueError("The source supplies no entry for the native target row")
            source=indexed[group]
        if not re.search(literal(group),source,re.I):
            raise ValueError("Source group differs from the native target row: "+group)
        if any(g and g.casefold()!=group.casefold() and re.search(literal(g),source,re.I) for g in labels):
            raise ValueError("Multiple table groups in source; use the exact CSV row or an independent statement")
        if metric.casefold() not in GENERIC and not re.search(literal(metric),source,re.I):
            raise ValueError("Measurement name differs from the target column: "+header)
        # Several measurements in the same units require an explicit metric label.
        if metric.casefold() in GENERIC and sum(column_parts(h)[1]==unit for h in headers[1:])!=1:
            raise ValueError("Units alone cannot disambiguate these columns; cite a labelled CSV row")
        remaining=re.sub(literal(group)," ",source,flags=re.I)
        if metric:
            remaining=re.sub(literal(metric)," ",remaining,flags=re.I)
        nums=list(re.finditer(NUMBER,remaining))
        if len(nums)!=1 or Decimal(nums[0][0])!=value:
            raise ValueError("A single value in the cited group and metric must support the new cell")
        suffix=remaining[nums[0].end():].lstrip()
        if unit and not re.match(re.escape(unit)+r"(?![A-Za-z0-9_/²³·]|\s*[/^])",suffix):
            raise ValueError("Source unit differs from the target column: "+header)
        # An occurrence of the group's name in a discussion of another group
        # is insufficient. Automatically accept only direct, single-result wording.
        rest=remaining[:nums[0].start()]+" "+suffix[len(unit):]
        rest=re.sub(r"\b(?:the|a|an|for|in|at|of|was|is|were|are|has|had|with|group|arm|recorded|"
                    r"measured|reported|value|reading|result|corrected|to|now|shows?|reads?|reached|equal|equals)\b",
                    "",rest,flags=re.I)
        rest=re.sub(r"测得|更正为|记录为|结果为|读数为|为|组","",rest)
        if re.search(r"[^\s:=,（）：()，]",rest):
            raise ValueError("Complex source does not unambiguously bind this value to the target; cite a labelled row")
    return {"row_label":group,"column_label":header,"source":source,"value":measurement[1],"unit":unit}
