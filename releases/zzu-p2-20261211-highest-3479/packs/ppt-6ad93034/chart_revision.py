"""Update a native category chart and its workbook without resaving the deck."""
from io import BytesIO
from zipfile import ZipFile
from lxml import etree as ET
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from native_data import csv_data, check_axis_units


def snapshot(chart):
    if len(chart.plots) != 1:
        raise ValueError('Combination charts need a plot-aware native edit')
    return {'categories': [c.label for c in chart.plots[0].categories],
            'series': [s.name for s in chart.series],
            'values': [list(s.values) for s in chart.series]}


def inventory_data(chart):
    try:
        return snapshot(chart)
    except (AttributeError, ValueError, TypeError) as exc:
        return {'unsupported_for_value_edit': str(exc), 'use':'native chart editor'}


def prepare(source, op, root):
    """Return only the changed chart and embedded workbook parts plus source audit."""
    deck = Presentation(source)
    slide = deck.slides[op['page']-1]
    shape = next((s for s in slide.shapes if s.shape_id == op['shape_id']), None)
    if shape is None or not shape.has_chart:
        raise ValueError('chart_data needs an inventoried native chart shape')
    chart = shape.chart
    # A formula/category cache update is intentionally limited to ordinary category
    # charts; preserve scatter x-values and multi-plot objects with a native editor.
    allowed = {'barChart', 'lineChart', 'areaChart', 'pieChart', 'doughnutChart', 'radarChart'}
    plots = chart._chartSpace.xpath('.//c:plotArea/*')
    if len([p for p in plots if ET.QName(p).localname.endswith('Chart')]) != 1 or not any(
            ET.QName(p).localname in allowed for p in plots):
        raise ValueError('This chart type requires a native data editor')
    before = snapshot(chart)
    if chart._chartSpace.xpath('.//c:errBars | .//c:dLbl/c:tx'):
        raise ValueError('Custom error bars or fixed text data labels require a coordinated native edit')
    if op.get('expected') != before:
        raise ValueError('Chart values or labels differ from the inventoried starting version')
    bound = csv_data(root, op['data'])
    if bound['categories'] != before['categories'] or bound['columns'] != before['series']:
        raise ValueError('This value edit preserves category and series identities; use an explicit structural edit for new labels')
    try:
        axis = chart.value_axis
    except ValueError:
        axis = None
    if axis is not None:
        title = axis.axis_title.text_frame.text if axis.has_title else op.get('axis_unit', '')
        check_axis_units(bound['columns'], title)
        readings = [v for column in bound['values'] for v in column]
        if ((axis.minimum_scale is not None and min(readings) < axis.minimum_scale) or
            (axis.maximum_scale is not None and max(readings) > axis.maximum_scale)):
            raise ValueError('Corrected values exceed fixed axis bounds; coordinate the scale in a native editor')
    old_book = chart.part.chart_workbook.xlsx_part
    if old_book is None:
        raise ValueError('External or missing chart workbook needs a native editor')
    original_names = None
    with ZipFile(source) as z:
        original_names = set(z.namelist())
        book_name = str(old_book.partname).lstrip('/')
        # A shared workbook cannot be replaced without updating all dependent charts.
        target_basename = book_name.rsplit('/',1)[-1]
        references = sum(z.read(n).count(target_basename.encode()) for n in z.namelist()
                         if n.endswith('.rels') and n.startswith('ppt/charts/'))
        if references != 1:
            raise ValueError('Shared chart workbook requires coordinated native editing')
    data = CategoryChartData()
    data.categories = bound['categories']
    for name, values in zip(bound['columns'], bound['values']):
        data.add_series(name, values)
    chart.replace_data(data)
    after = snapshot(chart)
    expected = {'categories': bound['categories'], 'series': bound['columns'], 'values': bound['values']}
    if after != expected:
        raise ValueError('Native chart cache did not retain the source values')
    chart_name = str(chart.part.partname).lstrip('/')
    book_name = str(chart.part.chart_workbook.xlsx_part.partname).lstrip('/')
    parts = {chart_name: chart.part.blob, book_name: chart.part.chart_workbook.xlsx_part.blob}
    if not set(parts).issubset(original_names):
        raise ValueError('Chart update unexpectedly introduced a new package relationship')
    verify_workbook(parts[book_name], bound)
    return parts, {'before': before, 'after': after, 'source': bound,
                   'chart_part': chart_name, 'workbook_part': book_name}


def verify_workbook(blob, bound):
    from openpyxl import load_workbook
    ws = load_workbook(BytesIO(blob), data_only=True).active
    rows = list(ws.values)
    if ([r[0] for r in rows[1:]] != bound['categories'] or
        list(rows[0][1:]) != bound['columns'] or
        [list(v) for v in zip(*(r[1:] for r in rows[1:]))] != bound['values']):
        raise ValueError('Embedded chart workbook differs from the cited source')


def verify_saved(deck_path, edits, root):
    deck = Presentation(deck_path)
    checks = []
    for op in edits:
        if op.get('target') != 'chart_data':
            continue
        slide = deck.slides[op['output_page']-1]
        if slide.slide_id != op['native_slide_id']:
            raise ValueError('Chart slide identity changed')
        shape = next(s for s in slide.shapes if s.shape_id == op['shape_id'])
        bound = csv_data(root, op['data'])
        expected = op['chart_binding']
        if bound != expected['source'] or snapshot(shape.chart) != expected['after']:
            raise ValueError('Saved chart or cited source changed after revision')
        verify_workbook(shape.chart.part.chart_workbook.xlsx_part.blob, bound)
        checks.append({'slide':op['output_page'], 'shape_id':op['shape_id'],
                       'source':bound['file'], 'result':'pass'})
    return checks
