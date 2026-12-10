"""Template-bound page components. Scientific selection remains the caller's job."""
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import math
import re
import unicodedata

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.util import Pt
from pptx.oxml.xmlchemy import OxmlElement
from quality import check_evidence, compare_template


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


def box_in(container, fractions):
    if len(fractions)!=4 or any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in fractions):
        raise ValueError('Component box must contain four finite fractions')
    x,y,w,h=fractions
    if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:
        raise ValueError('Component must stay inside the actual content placeholder')
    a,b,c,d=container
    return tuple(round(v) for v in (a+x*c,b+y*d,w*c,h*d))


def text(slide,box,value,size=20,bold=False,name='Body',family=None):
    if not isinstance(value,str) or not value.strip():raise ValueError('Empty component text')
    shape=slide.shapes.add_textbox(*box);shape.name=name
    tf=shape.text_frame;tf.word_wrap=True
    tf.margin_left=tf.margin_right=Pt(3)
    tf.margin_top=tf.margin_bottom=Pt(3)
    for i,line in enumerate(value.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text=line;p.font.size=Pt(size);p.font.bold=bold
        if family:p.font.name=family
        p.space_after=Pt(8)
        p.font.color.theme_color=MSO_THEME_COLOR.TEXT_1
    return shape


def occupied_boxes(items):
    boxes=[c['box'] for c in items]
    for i,(a,b,c,d) in enumerate(boxes):
        for x,y,w,h in boxes[i+1:]:
            if min(a+c,x+w)-max(a,x)>1e-6 and min(b+d,y+h)-max(b,y)>1e-6:
                raise ValueError('Components overlap; use a different page composition')


def expand(page):
    """Named page compositions save coordinate work without dictating the science."""
    kind=page.get('composition','free')
    if kind=='result':
        return [{**page['exhibit'],'box':[0,0,0.63,0.98]},
                {'type':'text','text':page['interpretation'],'heading':'Interpretation','box':[0.67,0,0.33,0.51]},
                {'type':'text','text':page['limitation'],'heading':'Scope','box':[0.67,0.56,0.33,0.42]}]
    if kind=='comparison':
        if len(page['panels'])!=2:raise ValueError('Comparison uses exactly two panels')
        return [{**p,'box':[i*0.52,0,0.48,0.98]} for i,p in enumerate(page['panels'])]
    if kind=='method':
        return [{'type':'steps','steps':page['steps'],'box':[0,0,1,0.58]},
                {'type':'text','text':page['scope'],'box':[0,0.65,1,0.33]}]
    if kind=='summary':
        return [{'type':'text','text':page['finding'],'heading':'Finding','box':[0,0,0.61,0.98]},
                {'type':'text','text':page['boundary'],'heading':'Boundary','box':[0.66,0,0.34,0.98]}]
    if kind=='free':return page['components']
    raise ValueError('Unknown composition')


def component(slide,container,spec,base,size,family=None):
    outer=box_in(container,spec['box']);x,y,w,h=outer
    heading=spec.get('heading')
    if heading:
        hh=Pt(size*2.0);text(slide,(x,y,w,hh),heading,size,True,'Panel heading',family)
        y+=hh;h-=hh
        if h<Pt(36):raise ValueError('Heading leaves insufficient panel height')
    kind=spec['type']; rec={'type':kind,'box_emu':list(outer),'heading':heading}
    if kind=='text':
        shape=text(slide,(x,y,w,h),spec['text'],size,family=family)
        rec.update(shape_id=shape.shape_id,text=spec['text'])
    elif kind=='steps':
        steps=spec['steps'];n=len(steps)
        if not 2<=n<=5:raise ValueError('Split methods with more than five steps across allowed pages')
        gap=round(w*.035);sw=(w-(n-1)*gap)//n;sh=round(h*.75)
        for i,value in enumerate(steps):
            shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,x+i*(sw+gap),y,sw,sh)
            shape.name='Method step '+str(i+1)
            shape.fill.solid();shape.fill.fore_color.theme_color=MSO_THEME_COLOR.ACCENT_1
            shape.line.color.theme_color=MSO_THEME_COLOR.ACCENT_1
            tf=shape.text_frame;tf.word_wrap=True;tf.text=value
            for p in tf.paragraphs:
                p.font.size=Pt(size);p.font.color.theme_color=MSO_THEME_COLOR.BACKGROUND_1
                if family:p.font.name=family
            if i:
                con=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,x+(i-1)*(sw+gap)+sw,y+sh//2,x+i*(sw+gap),y+sh//2)
                con.line.color.theme_color=MSO_THEME_COLOR.ACCENT_1
                end=OxmlElement('a:tailEnd');end.set('type','triangle');con._element.spPr.get_or_add_ln().append(end)
        rec['steps']=steps
    elif kind in ('chart','table'):
        bound=csv_data(base,spec['data']);rec['source']=bound
        if kind=='chart':
            # Compare the whole declared unit. A substring would incorrectly treat
            # seconds as milliseconds or metres as millimetres without conversion.
            axis_title=spec.get('axis_title','')
            check_axis_units(bound['columns'],axis_title)
            rec['axis_title']=axis_title
            kinds={'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}
            if spec.get('chart_type','column') not in kinds:raise ValueError('Use native tools for this chart type')
            chart_data=CategoryChartData();chart_data.categories=bound['categories']
            for label,values in zip(bound['columns'],bound['values']):chart_data.add_series(label,values)
            frame=slide.shapes.add_chart(kinds[spec.get('chart_type','column')],x,y,w,h,chart_data)
            chart=frame.chart;chart.has_title=False;chart.has_legend=len(bound['columns'])>1
            if chart.has_legend:chart.legend.position=XL_LEGEND_POSITION.BOTTOM
            chart.chart_style=2
            chart.category_axis.tick_labels.font.size=Pt(max(12,size-4))
            chart.value_axis.tick_labels.font.size=Pt(max(12,size-4))
            if family:
                chart.category_axis.tick_labels.font.name=family
                chart.value_axis.tick_labels.font.name=family
            chart.value_axis.has_title=True
            chart.value_axis.axis_title.text_frame.text=spec['axis_title']
            chart.value_axis.axis_title.text_frame.paragraphs[0].font.size=Pt(max(12,size-4))
            if family:chart.value_axis.axis_title.text_frame.paragraphs[0].font.name=family
            if spec.get('chart_type','column')=='column' and min(v for col in bound['values'] for v in col)>=0:
                chart.value_axis.minimum_scale=0
            # Display literal values using the stated source precision where requested.
            chart.plots[0].has_data_labels=True
            labels=chart.plots[0].data_labels;labels.font.size=Pt(max(12,size-4))
            if family:labels.font.name=family
            labels.number_format=spec.get('number_format','0.##')
            labels.position=XL_LABEL_POSITION.ABOVE if spec.get('chart_type')=='line' else XL_LABEL_POSITION.OUTSIDE_END
            rec['shape_id']=frame.shape_id
        else:
            matrix=[[bound['category']]+bound['columns']]+[[label]+[col[j] for col in bound['raw_values']] for j,label in enumerate(bound['categories'])]
            frame=slide.shapes.add_table(len(matrix),len(matrix[0]),x,y,w,h)
            for r,row in enumerate(matrix):
                for c,value in enumerate(row):
                    cell=frame.table.cell(r,c);cell.text=str(value)
                    for p in cell.text_frame.paragraphs:
                        p.font.size=Pt(size);p.font.bold=r==0
                        if family:p.font.name=family
            rec['shape_id']=frame.shape_id
    elif kind=='picture':
        from PIL import Image
        path=source_path(base,spec['file'])
        with Image.open(path) as im:iw,ih=im.size
        scale=min(w/iw,h/ih);rw,rh=round(iw*scale),round(ih*scale)
        shape=slide.shapes.add_picture(str(path),x+(w-rw)//2,y+(h-rh)//2,rw,rh)
        rec.update(shape_id=shape.shape_id,file=spec['file'],sha256=sha256(path.read_bytes()).hexdigest())
    else:raise ValueError('Unsupported component type')
    return rec


def add_story_page(prs,page,base,body_size=20):
    if not page.get('role') or not page.get('claim') or not page.get('notes'):
        raise ValueError('Every page needs a role, sourced claim and speaker notes')
    if type(page.get('seconds')) is not int or page['seconds']<0:raise ValueError('Page time must be nonnegative integer seconds')
    evidence=page.get('evidence',[]);checks=check_evidence(evidence,base)
    if not checks or any(c['result']!='pass' for c in checks):raise ValueError('Resolve page source locators before assembly')
    index=page['layout_index']
    if type(index) is not int or not 0<=index<len(prs.slide_layouts):raise ValueError('Choose a real template layout')
    slide=prs.slides.add_slide(prs.slide_layouts[index])
    title=slide.placeholders[page['title_slot']];body=slide.placeholders[page['content_slot']]
    if title is body or not title.has_text_frame:raise ValueError('Title and content use distinct real placeholders')
    title.text=page.get('title',page['claim'])
    container=(body.left,body.top,body.width,body.height)
    family=body.text_frame.paragraphs[0].font.name if body.has_text_frame else None
    if not family:
        layout_body=slide.slide_layout.placeholders.get(page['content_slot'])
        if layout_body is not None and layout_body.has_text_frame:family=layout_body.text_frame.paragraphs[0].font.name
    if min(container[2:])<=0 or container[0]<0 or container[1]<0 or container[0]+container[2]>prs.slide_width or container[1]+container[3]>prs.slide_height:
        raise ValueError('Content placeholder must lie inside the slide')
    specs=expand(page);occupied_boxes(specs)
    # The shared layout remains unchanged; only the empty body instance is replaced.
    body._element.getparent().remove(body._element)
    recs=[component(slide,container,item,base,body_size,family) for item in specs]
    citations='\n'.join(f"{e.get('file')}, {e.get('locator') or 'page '+str(e.get('page'))}: {e.get('quote')}" for e in evidence)
    slide.notes_slide.notes_text_frame.text=page['notes']+'\n\nSources\n'+citations
    return {'layout_index':index,'layout_name':slide.slide_layout.name,'role':page['role'],
            'claim':page['claim'],'seconds':page['seconds'],'evidence':evidence,'evidence_checks':checks,
            'components':recs,'notes':page['notes'],'scientific_review':'Agent must verify meaning, scope, selections and the rendered pages'}


def verify_charts(deck,report,base):
    checks=[]
    for number,(slide,page) in enumerate(zip(deck.slides,report),1):
        shapes={s.shape_id:s for s in slide.shapes}
        for item in page.get('components',[]):
            if item['type'] not in ('chart','table'):continue
            src=item['source'];path=source_path(base,src['file'])
            if sha256(path.read_bytes()).hexdigest()!=src['sha256']:raise ValueError('A chart/table source changed after assembly')
            shape=shapes[item['shape_id']]
            if item['type']=='chart':
                if not shape.chart.value_axis.has_title:raise ValueError('Saved chart lost its unit-bearing axis title')
                axis_title=shape.chart.value_axis.axis_title.text_frame.text
                check_axis_units(src['columns'],axis_title)
                if item.get('axis_title',axis_title)!=axis_title:raise ValueError('Saved native chart axis title changed')
                actual=[list(s.values) for s in shape.chart.series]
                labels=[c.label for c in shape.chart.plots[0].categories]
                if actual!=src['values'] or labels!=src['categories'] or [s.name for s in shape.chart.series]!=src['columns']:
                    raise ValueError('Saved native chart changed categories, columns or values')
                from openpyxl import load_workbook
                book=load_workbook(BytesIO(shape.chart.part.chart_workbook.xlsx_part.blob),data_only=True)
                ws=book.active;matrix=list(ws.values)
                if [r[0] for r in matrix[1:]]!=src['categories'] or list(matrix[0][1:])!=src['columns'] or [list(v) for v in zip(*(r[1:] for r in matrix[1:]))]!=src['values']:
                    raise ValueError('Chart embedded workbook does not match cited CSV')
            else:
                expected=[[src['category']]+src['columns']]+[[label]+[col[j] for col in src['raw_values']] for j,label in enumerate(src['categories'])]
                actual=[[c.text for c in row.cells] for row in shape.table.rows]
                if expected!=actual:raise ValueError('Saved native table differs from cited CSV')
            checks.append({'slide':number,'shape_id':shape.shape_id,'type':item['type'],'result':'pass','file':src['file'],'sha256':src['sha256']})
    return checks


def build_story(template,plan,base,out):
    pages=plan['pages'];req=plan['requirements']
    if not pages or len(pages)!=req['slide_count']:raise ValueError('Story must meet the declared fixed slide count')
    if sum(p.get('seconds',0) for p in pages)!=req['seconds']:raise ValueError('Speaking times do not match the declared budget')
    if not req.get('audience'):raise ValueError('Read the requested audience before planning')
    if not req.get('evidence') or any(c['result']!='pass' for c in check_evidence(req['evidence'],base)):
        raise ValueError('Cite the original workorder for declared count, time and audience')
    body_size=plan.get('body_font_pt',20)
    if not isinstance(body_size,(int,float)) or body_size<16 or body_size>32 or body_size*2!=int(body_size*2):
        raise ValueError('Choose a readable whole or half-point body size between 16 and 32')
    prs=Presentation(template)
    for entry in list(prs.slides._sldIdLst):
        prs.part.drop_rel(entry.rId);prs.slides._sldIdLst.remove(entry)
    report=[add_story_page(prs,p,base,body_size) for p in pages]
    prs.save(out/'presentation.pptx')
    saved=Presentation(out/'presentation.pptx')
    if len(saved.slides)!=len(pages):raise ValueError('Saved story page count mismatch')
    checks=verify_charts(saved,report,base)
    template_check=compare_template(template,out/'presentation.pptx')
    if template_check['result']!='pass':raise ValueError('Story modified the actual template masters/layouts')
    return report,{'requirements':req,'native_data_checks':checks,'template_check':template_check,
                   'source_support':'Locator and data checks only; scientific interpretation and visual quality require review.'}
