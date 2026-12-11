"""Optional native CSV exhibits for the baseline pages generation interface."""
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.util import Inches, Pt
from native_data import csv_data, check_axis_units
from chart_revision import snapshot, verify_workbook


def add_exhibits(prs, slide, specs, base):
    records=[]
    for item in specs:
        x,y,w,h=item['box_inches']
        if min(x,y)<0 or min(w,h)<=0 or Inches(x+w)>prs.slide_width or Inches(y+h)>prs.slide_height:
            raise ValueError('Exhibit must fit the actual slide canvas')
        box=tuple(Inches(v) for v in (x,y,w,h))
        src=csv_data(base,item['data']);kind=item['type']
        font=item.get('font','Arial');size=item.get('font_pt',18)
        if not 12<=size<=32:raise ValueError('Use readable exhibit text or split the table')
        if kind=='chart':
            check_axis_units(src['columns'],item['axis_title'])
            types={'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}
            if item.get('chart_type','column') not in types:raise ValueError('Use a specialist native chart method')
            data=CategoryChartData();data.categories=src['categories']
            for name,values in zip(src['columns'],src['values']):data.add_series(name,values)
            frame=slide.shapes.add_chart(types[item.get('chart_type','column')],*box,data)
            chart=frame.chart;chart.has_legend=len(src['columns'])>1;chart.has_title=False
            chart.value_axis.has_title=True;chart.value_axis.axis_title.text_frame.text=item['axis_title']
            for axis in [chart.category_axis,chart.value_axis]:
                axis.tick_labels.font.name=font;axis.tick_labels.font.size=Pt(size)
            if item.get('chart_type','column')=='column' and min(v for values in src['values'] for v in values)>=0:
                chart.value_axis.minimum_scale=0
            plot=chart.plots[0];plot.has_data_labels=True
            plot.data_labels.font.name=font;plot.data_labels.font.size=Pt(size)
            plot.data_labels.number_format=item.get('number_format','0.##')
            plot.data_labels.position=XL_LABEL_POSITION.ABOVE if item.get('chart_type')=='line' else XL_LABEL_POSITION.OUTSIDE_END
        elif kind=='table':
            values=[[src['category']]+src['columns']]+[[label]+[col[i] for col in src['raw_values']] for i,label in enumerate(src['categories'])]
            frame=slide.shapes.add_table(len(values),len(values[0]),*box)
            for i,row in enumerate(values):
                for j,value in enumerate(row):
                    cell=frame.table.cell(i,j);cell.text=value
                    for p in cell.text_frame.paragraphs:p.font.name=font;p.font.size=Pt(size);p.font.bold=i==0
        else:raise ValueError('Native exhibits support chart or table')
        records.append({'shape_id':frame.shape_id,'type':kind,'source':src})
    return records


def verify_exhibits(deck, pages, base):
    checks=[]
    for i,(slide,page) in enumerate(zip(deck.slides,pages),1):
        for item in page.get('exhibits',[]):
            src=item['source'];spec={k:src[k] for k in ['file','category','columns','rows']}
            if csv_data(base,spec)!=src:raise ValueError('Exhibit source changed after generation')
            shape=next(s for s in slide.shapes if s.shape_id==item['shape_id'])
            if item['type']=='chart':
                if snapshot(shape.chart)!={'categories':src['categories'],'series':src['columns'],'values':src['values']}:
                    raise ValueError('Saved native chart differs from source')
                verify_workbook(shape.chart.part.chart_workbook.xlsx_part.blob,src)
            else:
                expected=[[src['category']]+src['columns']]+[[label]+[col[j] for col in src['raw_values']] for j,label in enumerate(src['categories'])]
                if [[c.text for c in row.cells] for row in shape.table.rows]!=expected:raise ValueError('Saved native table differs from source')
            checks.append({'page':i,'shape_id':shape.shape_id,'result':'pass','source':src['file']})
    return checks
