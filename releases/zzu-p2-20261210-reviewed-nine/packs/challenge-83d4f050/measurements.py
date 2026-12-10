"""Read optional, node-level annotations at exact source cells."""
import csv
import hashlib
from decimal import Decimal, InvalidOperation
from pathlib import Path


ZONE_HEADERS = {"zone", "compartment", "区室", "细胞区室"}


def resolve_zone(row_text, zones):
    value = row_text.strip().casefold()
    matches = [key for key, zone in zones.items() if value and value in
               {name.strip().casefold() for name in (key, zone['label'], *zone.get('aliases', []))}]
    if len(matches) != 1:
        raise ValueError("Source compartment must identify one declared zone: " + repr(row_text))
    return matches[0]


def read_measurements(items, nodes, root, zones=None):
    base = Path(root).resolve()
    tables = {}
    records = []
    seen = set()
    for item in items:
        node = item['node']
        relative = item['file']
        path = (base / relative).resolve()
        if node not in nodes or not path.is_relative_to(base) or path.suffix.lower() not in ('.csv', '.tsv'):
            raise ValueError('Measurement requires a known node and a case-local CSV or TSV')
        if path not in tables:
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream, delimiter='\t' if path.suffix.lower() == '.tsv' else ',')
                fields = reader.fieldnames or []
                if not fields or any(not k for k in fields) or len(fields) != len(set(fields)):
                    raise ValueError('Missing or repeated measurement column names')
                tables[path] = (list(reader), fields, hashlib.sha256(path.read_bytes()).hexdigest())
        rows, fields, digest = tables[path]
        def cell(row, key):
            if key not in row or row[key] is None:
                raise ValueError('Measurement column missing: ' + str(key))
            return row[key].strip()
        keys = item['where']
        if not isinstance(keys, dict) or not keys or not all(isinstance(v, str) and v for v in keys.values()):
            raise ValueError('Measurement row needs nonempty, exact key(s)')
        matches = [(i, row) for i, row in enumerate(rows, 1) if all(cell(row, k) == v for k, v in keys.items())]
        zone_column = item.get('zone_column')
        if zone_column is None:
            zone_columns = [field for field in fields if field.strip().casefold() in ZONE_HEADERS]
            if len(zone_columns) > 1:
                raise ValueError('Multiple possible compartment columns; identify the relevant zone_column')
            zone_column = next(iter(zone_columns), None)
        if zone_column is not None:
            if zone_column not in fields:
                raise ValueError('Missing declared compartment column: '+str(zone_column))
            node_zone = nodes[node].get('zone')
            if not zones or node_zone not in zones:
                raise ValueError('Drawn node needs a declared zone to match the source compartment')
            scoped = [(i, row) for i,row in matches if resolve_zone(cell(row,zone_column),zones)==node_zone]
            if matches and not scoped:
                raise ValueError('Measurement compartment does not match the drawn node: '+node)
            matches = scoped
        if len(matches) != 1:
            raise ValueError('Measurement row selection must resolve exactly once')
        index, row = matches[0]
        entity = cell(row, item['entity_column'])
        names = [nodes[node]['label'], node, *nodes[node].get('aliases', [])]
        if entity.casefold() not in {name.casefold() for name in names}:
            raise ValueError('Measurement entity does not match the drawn node or a declared alias')
        column = item['value_column']
        observation = (node, str(path), index, column)
        if observation in seen:
            raise ValueError('Repeated measurement for the same node and source cell')
        seen.add(observation)
        condition = cell(row, item['condition_column']) if item.get('condition_column') else ''
        unit = cell(row, item['unit_column']) if item.get('unit_column') else ''
        raw = cell(row, column)
        missing = raw.casefold() in {'', 'na', 'n/a', 'nd', 'nan', 'not available', 'not measured'}
        if not missing:
            try:
                value = Decimal(raw)
            except InvalidOperation as error:
                raise ValueError('Unsupported measurement value at row ' + str(index)) from error
            if not value.is_finite():
                raise ValueError('Non-finite measurement')
        shown = (raw or 'missing') if missing else ' '.join(filter(None, (raw, unit)))
        label = ' · '.join(filter(None, (column, condition, shown)))
        records.append({'node': node, 'label': label, 'file': relative, 'sha256': digest, 'data_row': index,
                        'where': keys, 'entity_column': item['entity_column'], 'source_entity': entity,
                        'value_column': column, 'raw': raw, 'unit': unit, 'condition': condition,
                        'unit_column': item.get('unit_column'), 'condition_column': item.get('condition_column'),
                        'value_status': 'missing' if missing else 'observed',
                        'zone_column': zone_column,
                        'source_zone': cell(row,zone_column) if zone_column is not None else None,
                        'drawn_zone': nodes[node].get('zone')})
    return records
