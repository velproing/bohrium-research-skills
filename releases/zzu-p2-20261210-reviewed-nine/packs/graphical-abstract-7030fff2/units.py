"""Bind a numeric CSV column to an independently recorded unit."""
import re
from decimal import Decimal
from art import extract


# Decimal powers for the supported linear display conversions. Equal source and
# display units also work for other expressions, including compound units.
FAMILIES = (
    {'µV': -6, 'mV': -3, 'V': 0, 'kV': 3},
    {'ng': -9, 'µg': -6, 'mg': -3, 'g': 0, 'kg': 3},
    {'nm': -9, 'µm': -6, 'mm': -3, 'cm': -2, 'm': 0, 'km': 3},
    {'µs': -6, 'ms': -3, 's': 0},
)
SYMBOL = r'[A-Za-zµμ%°Ω0-9][\w°µμΩ%/^·×.−-]*'


def normalized(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Missing unit symbol')
    value = value.strip().replace('μ', 'µ')
    if value.startswith('u') and any('µ'+value[1:] in family for family in FAMILIES):
        return 'µ'+value[1:]
    return value


def declaration_in_context(root, evidence):
    """Exclude a unit declaration quoted inside a negation or comparison."""
    path = (root/evidence['file']).resolve()
    source = extract(path,evidence.get('page'))
    first, last = 0,len(source)
    if path.suffix.lower()!='.pdf':
        lines=source.splitlines(keepends=True)
        first=sum(len(s) for s in lines[:evidence['line']-1])
        last=sum(len(s) for s in lines[:evidence.get('end_line',evidence['line'])])
    quote=' '.join(evidence['quote'].split()).rstrip('.。').strip()
    begin=0
    for match in re.finditer(r'[.!?]+(?=\s|$)|[。！？]+|\n\s*\n|\Z',source):
        text=source[begin:match.start()]
        a=begin+len(text)-len(text.lstrip())
        b=begin+len(text.rstrip())
        if first<=a<b<=last and ' '.join(text.split())==quote:
            return quote
        begin=match.end()
    return ''


def convert_unit(raw, column, row_unit, scale, quote):
    claimed = normalized(scale['unit'])
    display = normalized(scale.get('display_unit', claimed))
    # A header or row is directly attached to the measured field. Free prose
    # is accepted only for a named field with a simple affirmative declaration.
    sources = {}
    suffix = re.search(r'(?:\[([^\[\]]+)\]|\(([^()]+)\))\s*$', column)
    if suffix:
        sources['column_header'] = normalized(suffix[1] or suffix[2])
    if row_unit is not None:
        sources['csv_unit_cell'] = normalized(row_unit)
    field = re.sub(r'\s*[\[(][^\[\]()]+[\])]\s*$', '', column).strip()
    names = sorted({scale['label'], field}, key=len, reverse=True)
    # Keep unit symbols case sensitive (mV has a different meaning from MV).
    field_pattern = '(?i:'+'|'.join(re.escape(name) for name in names if name)+')'
    declaration = (r'\s*'+field_pattern+
        r'\s*(?:(?i:(?:(?:was|is|were|are)\s+)?(?:measured|recorded|reported|expressed)\s+in|in|units?\s*[:=])|单位为|的单位是|单位[:：])\s*'
        +f'({SYMBOL})'+r'\s*[。.]?\s*')
    match = re.fullmatch(declaration, ' '.join(quote.split()))
    if match:
        sources['source_quote'] = normalized(match[1].rstrip('.'))
    if not sources:
        raise ValueError(f'Missing independent source unit for column {column!r}; supply a unit-bearing header, unit_column or field-specific unit declaration')
    if any(unit != claimed for unit in sources.values()):
        raise ValueError(f'Unit mismatch for {column!r}: declared {claimed}, evidence {sources}')
    exponent = 0
    if claimed != display:
        pair = next((family for family in FAMILIES if claimed in family and display in family), None)
        if pair is None:
            raise ValueError(f'Unsupported unit conversion: {claimed} to {display}')
        exponent = pair[claimed] - pair[display]
    value = Decimal(raw)
    if not value.is_finite():
        raise ValueError('Non-finite quantitative source value')
    digits = value.as_tuple()
    converted = Decimal((digits.sign, digits.digits, digits.exponent + exponent))
    printed = raw if not exponent else str(converted)
    return converted, printed, {'source_value':raw, 'source_unit':claimed, 'source_unit_evidence':sources,
                                'unit':display, 'value':printed, 'factor':str(Decimal(1).scaleb(exponent))}
