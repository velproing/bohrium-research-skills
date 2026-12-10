import json, argparse, subprocess, shutil, sys
from pathlib import Path
from quality import compare_template, text_checks, replace_across_runs, check_evidence
from runtime_contract import fields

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
    p=argparse.ArgumentParser(); p.add_argument('--case',required=True); p.add_argument('--out',required=True); p.add_argument('--template'); p.add_argument('--pages'); p.add_argument('--story'); p.add_argument('--sequence'); p.add_argument('--edit-deck'); p.add_argument('--edits'); p.add_argument('--inspect-template'); p.add_argument('--revision'); p.add_argument('--inventory'); p.add_argument('--review'); a=p.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    if a.review:
        if any((a.template,a.pages,a.story,a.sequence,a.edit_deck,a.edits,a.inspect_template,a.revision,a.inventory)):
            p.error('Use --review separately after building and rendering the deck')
        from finish import review_result
        try:
            review_result(Path(a.case),out,load(a.review))
        except Exception as exc:
            manifest=out/'result.json'
            if manifest.is_file():
                state=load(manifest)
                if state.get('case_status')=='complete':
                    state['status']=state['case_status']='incomplete'
                    state['exceptions']=state['missing_information']=[f'Review requires correction: {exc}']
                    state['verification']=[v for v in state.get('verification',[]) if v.get('check') not in
                                           ('corrected native table cells','page order, editable and rendered text anchors, notes and source citations')]
                    state['compliance_checks']=state['verification']
                    if isinstance(state.get('content_map'),list):
                        state['content_map']=[{k:v for k,v in page.items() if k not in
                                               ('review','evidence_checks','quantitative_text_review')}
                                              if isinstance(page,dict) else page for page in state['content_map']]
                    temporary=out/'result.review.tmp'
                    save(temporary,state)
                    temporary.replace(manifest)
            p.exit(2,f'Review incomplete: {exc}\n')
        return 0
    if any(out.iterdir()):
        p.error('Output directory must be empty; write each revision to its own directory')
    result={'case_id':None,'parse':{'status':'failed','notes':[]},'case_status':'incomplete','missing_information':[],'verification':[],'artifacts':{}}
    try:
        case=load(a.case); result['case_id']=case.get('case_id',case.get('id')); result['parse']['status']='ok'
        if not result['case_id']: result['missing_information'].append('case identifier missing')
        result['output_contract']=case.get('output_contract')
        # Public interface uses a list; some cases may express a mapping.
        contract=result['output_contract']
        keys=fields(contract)
        for key in keys:
            if isinstance(key,str): result.setdefault(key,None)
        if 'status' in keys: result['status']='incomplete'
        if 'exceptions' in keys: result['exceptions']=['Work in progress; required evidence and artifacts have not been verified.']
        save(out/'result.json',result)
        input_root=Path(a.case).parent
        inventory={}
        for rel in ('material.json','artifacts/slide-workorder.json','artifacts/target-template.pptx','artifacts/starting-deck.pptx'):
            path=input_root/rel
            entry={'path':rel,'exists':path.is_file()}
            if path.is_file() and path.suffix=='.json':
                try:
                    obj=load(path); entry['top_level_keys']=list(obj) if isinstance(obj,dict) else []
                except (ValueError,OSError) as e: entry['error']=str(e)
            inventory[rel]=entry
        save(out/'input_inventory.json',inventory)
        result['artifacts']['input_inventory']='input_inventory.json'
        from pptx import Presentation
        if a.inspect_template:
            prs=Presentation(a.inspect_template); save(out/'layout_map.json',layouts(prs)); result['artifacts']['layout_map']='layout_map.json'
        if a.inventory:
            from revision import inventory, sha
            save(out/'deck_inventory.json', {'sha256':sha(Path(a.inventory).read_bytes()),'slides':inventory(a.inventory)})
            result['artifacts']['inventory']='deck_inventory.json'
        if a.sequence:
            if not a.edit_deck or any((a.story,a.template,a.pages,a.revision,a.edits)):
                raise ValueError('Use --sequence with --edit-deck and no other build mode')
            from sequence import assemble
            report,audit=assemble(a.case,a.edit_deck,load(a.sequence),out)
            save(out/'layout_used.json',report);save(out/'sequence_audit.json',audit)
            result['content_map']=report
            result['artifacts'].update({'editable_source':'presentation.pptx','layout_used':'layout_used.json','sequence_audit':'sequence_audit.json'})
            result['verification'].append({'check':'retained original parts byte-identical after sequence edit','result':'pass','details':'sequence_audit.json'})
        elif a.story:
            if not a.template or any((a.pages,a.revision,a.edit_deck,a.edits)):
                raise ValueError('Use --story with the actual --template and no editing or --pages arguments')
            from story import build_story
            report,audit=build_story(a.template,load(a.story),input_root,out)
            save(out/'layout_used.json',report);save(out/'story_audit.json',audit)
            result['content_map']=report
            result['artifacts'].update({'editable_source':'presentation.pptx','layout_used':'layout_used.json','story_audit':'story_audit.json'})
            result['verification'].extend([audit['template_check'],{'check':'source-bound native chart and table data','result':'pass','details':audit['native_data_checks']}])
            text_audit=text_checks(Presentation(out/'presentation.pptx'));save(out/'text_checks.json',text_audit)
            result['verification'].append({'check':'text overflow estimation','result':'fail' if any(x['result']=='fail' for x in text_audit) else 'unknown','reason':'Approximate only; inspect actual rendered pages','details':'text_checks.json'})
        elif a.revision:
            from revision import revise
            if not a.edit_deck:
                raise ValueError('Pass the actual starting deck via --edit-deck')
            mapped, audit = revise(a.case, a.edit_deck, load(a.revision), out)
            result['content_map']=mapped
            result['verification'].append({'check':'untargeted package parts and saved page order',
                                           'result':'pass','details':'diff.json'})
            result['artifacts'].update({'editable_source':'presentation.pptx','changes':'diff.json','page_map':'content_map.json'})
            if any(c['result'] != 'pass' for page in mapped for c in page['evidence_checks']):
                result['missing_information'].append('One or more source locators require review; see content_map.json')
        elif a.edit_deck:
            if not a.edits: raise ValueError('editing requires explicit, source-grounded edits JSON')
            prs=Presentation(a.edit_deck); edits=load(a.edits); changes=[]
            for edit in edits:
                si,shi=int(edit['slide'])-1,int(edit['shape'])
                if si < 0 or shi < 0: raise ValueError('Invalid slide or shape index')
                shape=prs.slides[si].shapes[shi]; old,new=edit['old'],edit['new']
                change=replace_across_runs(shape,old,new); changes.append({**edit,**change})
            prs.save(out/'presentation.pptx'); save(out/'diff.json',changes); save(out/'text_checks.json',text_checks(prs)); result['artifacts'].update({'editable_source':'presentation.pptx','changes':'diff.json'})
        elif a.pages:
            if not a.template: raise ValueError('building requires actual template; no default template silently substituted')
            prs=Presentation(a.template); save(out/'layout_map.json',layouts(prs)); remove_slides(prs)
            pages=load(a.pages); report=[]
            if not isinstance(pages,list) or not pages: raise ValueError('pages must be nonempty JSON array')
            for page in pages:
                idx=int(page['layout_index'])
                if not 0 <= idx < len(prs.slide_layouts): raise ValueError('Layout index out of range')
                slide=prs.slides.add_slide(prs.slide_layouts[idx]); mapped=[]
                for key,text in page.get('placeholders',{}).items():
                    ph=slide.placeholders[int(key)]
                    if not ph.has_text_frame: raise ValueError('placeholder is not text')
                    ph.text=str(text); mapped.append({'idx':int(key),'text':str(text)})
                for item in page.get('images',[]):
                    from PIL import Image
                    from pptx.util import Inches
                    from pptx.enum.shapes import MSO_SHAPE_TYPE
                    img=Path(item['path'])
                    with Image.open(img) as im: iw,ih=im.size
                    x,y,w,h=(float(item[k]) for k in ('x','y','w','h'))
                    if iw<=0 or ih<=0 or w<=0 or h<=0: raise ValueError('invalid image or container dimensions')
                    scale=min(w/iw,h/ih); rw,rh=iw*scale,ih*scale
                    slide.shapes.add_picture(str(img), Inches(x+(w-rw)/2), Inches(y+(h-rh)/2), width=Inches(rw), height=Inches(rh))
                    mapped.append({'image':str(img),'container_inches':[x,y,w,h],'evidence':item.get('evidence')})
                if page.get('notes'): slide.notes_slide.notes_text_frame.text=page['notes']
                report.append({'layout_index':idx,'layout_name':slide.slide_layout.name,'placeholders':mapped,
                               'evidence':page.get('evidence',[]),'role':page.get('role'),'claim':page.get('claim'),
                               'seconds':page.get('seconds')})
            prs.save(out/'presentation.pptx'); save(out/'layout_used.json',report)
            # Verify persisted layout and content after reopening.
            check=Presentation(out/'presentation.pptx')
            for i,(s,rec) in enumerate(zip(check.slides,report)):
                if s.slide_layout.name!=rec['layout_name']: raise ValueError('layout mismatch after save')
                for item in rec['placeholders']:
                    if 'idx' not in item: continue
                    if s.placeholders[item['idx']].text!=item['text']: raise ValueError('placeholder mismatch after save')
            result['artifacts'].update({'editable_source':'presentation.pptx','layout_map':'layout_map.json','layout_used':'layout_used.json'})
            result['verification'].append({'check':'layout and placeholder text persisted','result':'pass','slides':len(check.slides)})
            result['verification'].append(compare_template(a.template,out/'presentation.pptx' if (out/'presentation.pptx').exists() else out/'deck.pptx'))
            text_audit=text_checks(check); save(out/'text_checks.json',text_audit)
            all_evidence=[e for page in pages for e in page.get('evidence',[]) if isinstance(e,dict)]
            evidence_audit=check_evidence(all_evidence,Path(a.case).parent); save(out/'evidence_checks.json',evidence_audit)
            result['verification'].append({'check':'text overflow estimation','result':'fail' if any(x['result']=='fail' for x in text_audit) else 'unknown','reason':'Approximate metrics; inspect rendered slides', 'details':'text_checks.json'})
            result['verification'].append({'check':'source quotation checks','result':'fail' if any(x['result']=='fail' for x in evidence_audit) else 'unknown','reason':'Does not establish scientific correctness or coverage','details':'evidence_checks.json'})
        if (out/'presentation.pptx').exists():
            result['verification'].append({'check':'render','result':export(out/'presentation.pptx',out)})
        result['missing_information'].append('Agent must validate source evidence, visual layout, output contract and required preview before declaring complete.')
        keys=fields(result.get('output_contract', []))
        if 'editable_source' in keys and (out/'presentation.pptx').is_file(): result['editable_source']='presentation.pptx'
        if 'export_artifact' in keys and (out/'presentation.pdf').is_file(): result['export_artifact']='presentation.pdf'
        if 'content_map' in keys and (out/'layout_used.json').is_file():
            result['content_map']=load(out/'layout_used.json')
            result['missing_information'].append('Content map has not been validated against original sources.')
        if 'compliance_checks' in keys: result['compliance_checks']=result['verification']
        for k in keys:
            if isinstance(k,str) and result.get(k) is None: result['missing_information'].append('Output contract field requires agent mapping: '+k)
    except Exception as e:
        result['case_status']='blocked'; result['missing_information'].append(str(e))
    try:keys=fields(result.get('output_contract', []))
    except ValueError:keys=[]
    if 'status' in keys: result['status']=result['case_status']
    if 'exceptions' in keys: result['exceptions']=result['missing_information'][:]
    save(out/'result.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 2 if result['case_status']=='blocked' else 0

if __name__=='__main__': sys.exit(main())
