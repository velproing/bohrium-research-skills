"""Read values and optional reported bounds directly from the same original record."""
import csv
import hashlib
import re
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_CEILING
from art import unique, source_rows


def digest(path):
    with path.open('rb') as file:
        h=hashlib.sha256()
        for chunk in iter(lambda:file.read(131072),b''): h.update(chunk)
    return h.hexdigest()


def canonical(unit):
    return ''.join(str(unit).strip().split()).replace('μ','µ').replace('−','-')


def read_series(scale, root):
    if not scale: return [],None
    marks=scale['marks']; unique(marks)
    if not 1<=len(marks)<=6: raise ValueError('use one to six comparable observations')
    if len({(m['table'],m['column'],m['label_column']) for m in marks})!=1:
        raise ValueError('one shared table, measured field and grouping column per scale')
    unit=scale['unit']
    if not isinstance(unit,str) or not unit.strip(): raise ValueError('document the measurement unit')
    ev=source_rows(scale,root)
    first=marks[0]; path=(root/first['table']).resolve()
    if not path.is_relative_to(root.resolve()): raise ValueError('table outside case input')
    interval=scale.get('interval')
    cols=[first['column']]
    review={'id':'length-scale','field':scale['label'],'unit':unit,'evidence':ev}
    if interval is not None:
        bound_ev=source_rows(interval,root)
        caption=interval['label'].strip()
        if not caption or ' '.join(caption.split()).casefold() not in ' '.join(bound_ev['quote'].split()).casefold():
            raise ValueError('quote the stated interval type verbatim, e.g. observed range; never infer confidence')
        cols += [interval['lower_column'],interval['upper_column']]
        if len(set(cols))!=3: raise ValueError('bounds and estimate require three distinct source columns')
        review.update(interval_type=caption,interval_evidence=bound_ev)
    for name in cols:
        found=re.search(r'\[([^\[\]]+)\]\s*$',name)
        if found and canonical(found.group(1))!=canonical(unit):
            raise ValueError('unit disagrees with source header: '+name)
    selected={}
    for m in marks:
        row=m['record']
        if type(row)!=int or row<1 or row in selected:
            raise ValueError('use distinct, positive 1-based data records')
        selected[row]=m
    result={}
    with path.open(encoding='utf-8-sig', newline='') as fp:
        rows=csv.DictReader(fp,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')
        fields=rows.fieldnames
        if not fields or len(fields)!=len(set(fields)) or any(not f.strip() for f in fields):
            raise ValueError('missing or ambiguous table headings')
        needed=cols+[first['label_column']]+([scale['unit_column']] if scale.get('unit_column') else [])
        if not set(needed)<=set(fields): raise ValueError('columns missing: '+', '.join(sorted(set(needed)-set(fields))))
        for n,row in enumerate(rows,1):
            if n not in selected: continue
            if None in row or any(not (row.get(k) or '').strip() for k in needed):
                raise ValueError(f'record {n}: missing source cell or ambiguous extra column')
            if scale.get('unit_column') and canonical(row[scale['unit_column']])!=canonical(unit):
                raise ValueError(f'record {n}: mixed or incorrect units')
            raw=[row[k].strip() for k in cols]
            try: values=[Decimal(x.replace('−','-')) for x in raw]
            except InvalidOperation: raise ValueError(f'record {n}: original numeric values required') from None
            if not all(v.is_finite() for v in values): raise ValueError(f'record {n}: nonfinite measurement')
            if len(cols)==3 and not values[1]<=values[0]<=values[2]:
                raise ValueError(f'record {n}: bounds do not bracket estimate; inspect source and statistic')
            m=selected[n]; label=row[m['label_column']].strip()
            if m.get('expected_label') is not None and m['expected_label']!=label:
                raise ValueError(f'record {n}: category changed; check record position')
            record={'id':'mark-'+m['id'],'table':m['table'],'record':n,'column':cols[0],
                    'label_column':m['label_column'],'label':label,'value':raw[0],'unit':unit}
            if scale.get('unit_column'): record['unit_column']=scale['unit_column']
            if len(cols)==3: record.update(lower_column=cols[1],upper_column=cols[2],lower=raw[1],upper=raw[2])
            result[n]=(record,values)
            if len(result)==len(marks):break
    if len(result)!=len(marks):raise ValueError('source table is missing one or more requested observations')
    entries=[result[m['record']] for m in marks]
    if len({rec['label'] for rec,_ in entries})!=len(entries):
        review['review']='Repeated group label; supply a distinguishing condition in the graph or caption.'
    return entries,review


def axis(entries):
    """Nice, zero-inclusive scientific scale shared by every mark and bound."""
    nums=[v for _,values in entries for v in values]+[Decimal(0)]
    lo,hi=min(nums),max(nums)
    if lo==hi: return [Decimal(0),Decimal(1)]
    span=hi-lo
    exponent=(span/Decimal(4)).adjusted()
    step=next(x for n in ('1','2','2.5','5','10') if (x:=Decimal(n).scaleb(exponent))*4>=span)
    first=int((lo/step).to_integral_value(rounding=ROUND_FLOOR))
    last=int((hi/step).to_integral_value(rounding=ROUND_CEILING))
    return [step*n for n in range(first,last+1)]
