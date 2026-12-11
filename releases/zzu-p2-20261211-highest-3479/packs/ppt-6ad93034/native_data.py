"""Source data binding shared by native generation and local edits."""
import csv,math,re,unicodedata
from pathlib import Path
from decimal import Decimal,InvalidOperation
from hashlib import sha256

def source_path(base, name):
    path=(Path(base)/name).resolve()
    if not path.is_relative_to(Path(base).resolve()) or not path.is_file():
        raise ValueError('Source must be a real file within the case directory')
    return path


def check_axis_units(columns,axis_title):
    norm=lambda u:unicodedata.normalize('NFC',u).strip()
    units={norm(m.group(1)) for c in columns if (m:=re.search(r'\(([^()]*)\)\s*$',c))}
    match=re.search(r'\(([^()]*)\)\s*$',axis_title)
    axis_unit=norm(match.group(1) if match else axis_title)
    if len(units)>1 or (units and axis_unit!=next(iter(units))):
        raise ValueError('Keep one source unit per value axis and include it in the axis title')


def csv_data(base, spec):
    path=source_path(base,spec['file'])
    with path.open(encoding='utf-8-sig',newline='') as handle:
        reader=csv.DictReader(handle,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')
        headers=reader.fieldnames or []
        if len(headers)!=len(set(headers)):
            raise ValueError('Ambiguous duplicate CSV headers')
        rows=list(reader)
    columns=spec['columns']; category=spec['category']
    if not columns or len(columns)!=len(set(columns)) or any(c not in headers for c in [category]+columns):
        raise ValueError('Select unique, existing CSV columns')
    selected=spec.get('rows',list(range(1,len(rows)+1)))
    if not selected or any(type(n) is not int or n<1 or n>len(rows) for n in selected) or len(selected)!=len(set(selected)):
        raise ValueError('CSV rows use unique one-based data-record numbers')
    records=[rows[n-1] for n in selected]
    labels=[r[category] for r in records]
    if len(labels)!=len(set(labels)) or any(not v for v in labels):
        raise ValueError('Categories need unique nonempty labels; aggregate deliberately outside this helper')
    values=[]
    for column in columns:
        series=[]
        for row in records:
            try: number=Decimal(row[column])
            except (InvalidOperation,TypeError):
                raise ValueError('Missing or nonnumeric CSV value requires an explicit source decision') from None
            if not number.is_finite(): raise ValueError('Nonfinite CSV values are not plotted')
            native_value=float(number)
            if not math.isfinite(native_value):raise ValueError('Source value exceeds finite native-chart numeric range')
            series.append(native_value)
        values.append(series)
    return {'file':spec['file'],'sha256':sha256(path.read_bytes()).hexdigest(),
            'category':category,'categories':labels,'columns':columns,'values':values,
            'rows':selected,'raw_values':[[r[c] for r in records] for c in columns]}


