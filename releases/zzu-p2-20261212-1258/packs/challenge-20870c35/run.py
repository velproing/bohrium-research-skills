import json, argparse, subprocess, shutil, sys
from pathlib import Path
from quality import compare_template, text_checks, replace_across_runs, check_evidence

def save(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding='utf-8')

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def layouts(prs):
    return [{'index': i, 'name': l.name, 'placeholders': [{'idx': p.placeholder_format.idx, 'name': p.name, 'type': str(p.placeholder_format.type)} for p in l.placeholders]} for i,l in enumerate(prs.slide_layouts)]

def remove_slides(prs):
    for rel in list(prs.slides._sldIdLst):
        prs.part.drop_rel(rel.rId)
        prs.slides._sldIdLst.remove(rel)

def export(pptx, out):
    soffice=shutil.which('libreoffice') or shutil.which('soffice')
    pdftoppm=shutil.which('pdftoppm')
    if not soffice: return {'status':'unavailable','reason':'LibreOffice/soffice not found; no preview fabricated'}
    try:
        r=subprocess.run([soffice,'--headless','--convert-to','pdf','--outdir',str(out),str(pptx)],capture_output=True,text=True,timeout=180)
        pdf=out/(pptx.stem+'.pdf')
        if r.returncode or not pdf.exists() or not pdf.stat().st_size: return {'status':'failed','reason':r.stderr[-2000:]}
        ret={'status':'partial','pdf':pdf.name,'pdf_bytes':pdf.stat().st_size,'notes':'PDF rendered; visual inspection and font verification required'}
        if pdftoppm:
            q=subprocess.run([pdftoppm,'-png','-r','110',str(pdf),str(out/'page')],capture_output=True,text=True,timeout=180)
            pages=sorted(x.name for x in out.glob('page-*.png') if x.stat().st_size>0)
            ret['png_pages']=pages
            if q.returncode: ret['png_error']=q.stderr[-2000:]
        return ret
    except Exception as e: return {'status':'failed','reason':str(e)}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--case',required=True); p.add_argument('--out',required=True); p.add_argument('--template'); p.add_argument('--pages'); p.add_argument('--edit-deck'); p.add_argument('--edits'); p.add_argument('--inspect-template'); p.add_argument('--talk'); a=p.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        p.error('Output directory must be empty; write each revision to its own directory')
    result={'case_id':None,'parse':{'status':'failed','notes':[]},'case_status':'incomplete','missing_information':[],'verification':[],'artifacts':{}}
    try:
        case=load(a.case); result['case_id']=case.get('case_id',case.get('id')); result['parse']['status']='ok'
        if not result['case_id']: result['missing_information'].append('case identifier missing')
        result['output_contract']=case.get('output_contract')
        contract=result['output_contract']
        from runtime_contract import fields
        keys=fields(contract)
        for key in keys:
            if isinstance(key,str): result.setdefault(key,None)
        if 'status' in keys: result['status']='incomplete'
        if 'exceptions' in keys: result['exceptions']=['Work in progress; required evidence and artifacts have not been verified.']
        save(out/'result.json',result)
        from pptx import Presentation
        if a.inspect_template:
            prs=Presentation(a.inspect_template); save(out/'layout_map.json',layouts(prs)); result['artifacts']['layout_map']='layout_map.json'
        talk_pages = None
        if a.talk:
            from agenda import prepare
            if a.pages or a.edit_deck or not a.template:
                raise ValueError('--talk requires --template and is exclusive with --pages and --edit-deck')
            talk_pages, outline, issues = prepare(a.case, load(a.talk), out)
            result['content_map']=outline
            result['missing_information'].extend(issues)
            result['artifacts'].update({'agenda':'audience.json','page_map':'outline.json','qa':'qa.json','cuts':'tradeoffs.json'})
        if a.edit_deck:
            if not a.edits: raise ValueError('editing requires explicit, source-grounded edits JSON')
            prs=Presentation(a.edit_deck); edits=load(a.edits); changes=[]
            for edit in edits:
                si,shi=int(edit['slide'])-1,int(edit['shape'])
                if si < 0 or shi < 0: raise ValueError('Invalid slide or shape index')
                shape=prs.slides[si].shapes[shi]; old,new=edit['old'],edit['new']
                change=replace_across_runs(shape,old,new); changes.append({**edit,**change})
            prs.save(out/'deck.pptx'); save(out/'diff.json',changes); save(out/'text_checks.json',text_checks(prs)); result['artifacts'].update({'editable_source':'deck.pptx','changes':'diff.json'})
        elif a.pages or talk_pages is not None:
            if not a.template: raise ValueError('building requires actual template; no default template silently substituted')
            prs=Presentation(a.template); save(out/'layout_map.json',layouts(prs)); remove_slides(prs)
            pages=talk_pages if talk_pages is not None else load(a.pages); report=[]
            if not isinstance(pages,list) or not pages: raise ValueError('pages must be nonempty JSON array')
            for page in pages:
                idx=int(page['layout_index'])
                if not 0 <= idx < len(prs.slide_layouts): raise ValueError('Layout index out of range')
                slide=prs.slides.add_slide(prs.slide_layouts[idx]); mapped=[]
                for key,text in page.get('placeholders',{}).items():
                    ph=slide.placeholders[int(key)]
                    if not ph.has_text_frame: raise ValueError('placeholder is not text')
                    ph.text=str(text); mapped.append({'idx':int(key),'text':str(text)})
                if page.get('_table'):
                    from source_table import insert_table
                    mapped.append(insert_table(slide,page['_table']))
                for item in page.get('images',[]):
                    from PIL import Image
                    from pptx.util import Inches
                    from pptx.enum.shapes import MSO_SHAPE_TYPE
                    img=Path(item['path'])
                    if not img.is_absolute() and (Path(a.case).parent/img).is_file():
                        img=Path(a.case).parent/img
                    with Image.open(img) as im: iw,ih=im.size
                    x,y,w,h=(float(item[k]) for k in ('x','y','w','h'))
                    if iw<=0 or ih<=0 or w<=0 or h<=0: raise ValueError('invalid image or container dimensions')
                    scale=min(w/iw,h/ih); rw,rh=iw*scale,ih*scale
                    slide.shapes.add_picture(str(img), Inches(x+(w-rw)/2), Inches(y+(h-rh)/2), width=Inches(rw), height=Inches(rh))
                    mapped.append({'image':str(img),'container_inches':[x,y,w,h],'evidence':item.get('evidence')})
                if page.get('notes'): slide.notes_slide.notes_text_frame.text=page['notes']
                report.append({'layout_index':idx,'layout_name':slide.slide_layout.name,'placeholders':mapped,'evidence':page.get('evidence',[])})
            prs.save(out/'deck.pptx'); save(out/'layout_used.json',report)
            # Verify persisted layout and content after reopening.
            check=Presentation(out/'deck.pptx')
            for i,(s,rec) in enumerate(zip(check.slides,report)):
                expected_notes=pages[i].get('notes')
                if expected_notes and s.notes_slide.notes_text_frame.text!=expected_notes:
                    raise ValueError(f'Slide {i+1}: presenter notes did not persist')
                if s.slide_layout.name!=rec['layout_name']: raise ValueError('layout mismatch after save')
                for item in rec['placeholders']:
                    if 'native_table' in item:
                        from source_table import verify_table
                        verify_table(s,item)
                    if 'idx' not in item: continue
                    if s.placeholders[item['idx']].text!=item['text']: raise ValueError('placeholder mismatch after save')
                if a.talk:
                    for ctx in pages[i]['_context_lines']:
                        target=ctx['target']
                        actual=(s.notes_slide.notes_text_frame.text if target=='notes'
                                else s.placeholders[int(target)].text)
                        if ctx['line'] not in actual.splitlines():
                            raise ValueError(f"Slide {i+1}: decision context missing after save")
            result['artifacts'].update({'editable_source':'deck.pptx','layout_map':'layout_map.json','layout_used':'layout_used.json'})
            result['verification'].append({'check':'layout and placeholder text persisted','result':'pass','slides':len(check.slides)})
            if a.talk and any(page['_context_lines'] for page in pages):
                result['verification'].append({'check':'declared decision context present in saved placeholder or speaker notes by its dependent page',
                                               'result':'pass','details':'outline.json'})
            result['verification'].append(compare_template(a.template,out/'presentation.pptx' if (out/'presentation.pptx').exists() else out/'deck.pptx'))
            text_audit=text_checks(check); save(out/'text_checks.json',text_audit)
            all_evidence=[e for page in pages for e in page.get('evidence',[]) if isinstance(e,dict)]
            evidence_audit=check_evidence(all_evidence,Path(a.case).parent); save(out/'evidence_checks.json',evidence_audit)
            result['verification'].append({'check':'text overflow estimation','result':'fail' if any(x['result']=='fail' for x in text_audit) else 'unknown','reason':'Approximate metrics; inspect rendered slides', 'details':'text_checks.json'})
            result['verification'].append({'check':'source quotation checks','result':'fail' if any(x['result']=='fail' for x in evidence_audit) else 'unknown','reason':'Does not establish scientific correctness or coverage','details':'evidence_checks.json'})
        if (out/'deck.pptx').exists():
            result['verification'].append({'check':'render','result':export(out/'deck.pptx',out)})
        result['missing_information'].append('Agent must validate source evidence, visual layout, output contract and required preview before declaring complete.')
        keys=fields(result.get('output_contract', []))
        if 'editable_source' in keys and (out/'deck.pptx').is_file(): result['editable_source']='deck.pptx'
        if 'export_artifact' in keys and (out/'deck.pdf').is_file(): result['export_artifact']='deck.pdf'
        if 'content_map' in keys and not a.talk and (out/'layout_used.json').is_file():
            result['content_map']=load(out/'layout_used.json')
            result['missing_information'].append('Content map has not been validated against original sources.')
        if 'compliance_checks' in keys: result['compliance_checks']=result['verification']
        for k in keys:
            if isinstance(k,str) and result.get(k) is None: result['missing_information'].append('Output contract field requires agent mapping: '+k)
    except Exception as e:
        result['case_status']='blocked'; result['missing_information'].append(str(e))
    from runtime_contract import fields, validate
    try:
        keys=fields(result.get('output_contract', []))
    except ValueError:
        keys=[]  # Preserve the blocked result even for a malformed contract.
    if 'status' in keys: result['status']=result['case_status']
    if 'exceptions' in keys: result['exceptions']=result['missing_information'][:]
    try:
        validate(result,result.get('output_contract',[]))
    except ValueError as exc:
        result['missing_information'].append(str(exc))
        if 'exceptions' in keys: result['exceptions']=result['missing_information'][:]
    save(out/'result.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
