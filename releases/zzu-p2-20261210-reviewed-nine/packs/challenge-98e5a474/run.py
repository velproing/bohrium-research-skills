"""Build or preserve-edit one source-bound schematic, with real PDF/PNG exports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from runtime_contract import fields, validate

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['case','out','spec','edited-svg','audit']:p.add_argument('--'+key,required=key in ['case','out'],type=Path)
    p.add_argument('--dpi',type=int,default=200);args=p.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        print('Choose an empty output directory to preserve earlier artifacts.');return 2
    args.out.mkdir(parents=True,exist_ok=True);contract_ok=False;bar_mode=False
    result={'case_id':None,'case_status':'blocked','status':'blocked','artifacts':[],'editable_source':None,
            'export_artifact':[],'content_map':[],'compliance_checks':[],'exceptions':[],'change_log':[]}
    try:
        case=read(args.case);result['case_id']=case['case_id']
        contract=case.get('output_contract',{})
        for key in fields(contract):result.setdefault(key,None)
        save(args.out/'result.json',result)
        if not 72<=args.dpi<=600:raise ValueError('DPI must be between 72 and 600')
        if args.edited_svg:
            if not args.audit:raise ValueError('An edited source needs its actual preservation audit')
            audit=read(args.audit)
            if sha256(args.edited_svg.read_bytes()).hexdigest()!=audit.get('output_sha256') or not audit.get('unchanged_structure_after_reversal'):
                raise ValueError('Edited SVG does not match a verified preservation audit')
            if args.edited_svg.resolve()!=(args.out/'figure.svg').resolve():shutil.copyfile(args.edited_svg,args.out/'figure.svg')
            result['change_log']=audit['edits'];save(args.out/'edit_audit.json',audit)
        else:
            spec=read(args.spec) if args.spec else read(args.case.parent/'artifacts/figure-workorder.json')
            spec=spec.get('model',spec)
            if spec.get('kind')=='bar':
                from legacy import render
                result['content_map']=render(spec,args.out);bar_mode=True
                result['review_required']=['Legacy numeric renderer: independently check units, source and all labels.']
            else:
                if spec.get('kind') not in ('diagram','editable_relationship_schematic'):raise ValueError('Use a source-derived diagram specification')
                from diagram import draw
                scene,mapping,review=draw(spec,args.case.parent)
                width=float(spec.get('width_mm',200))
                if not 25<=width<=500:raise ValueError('Printed width must be 25 to 500 mm')
                scene.svg.set('width',str(width)+'mm');scene.svg.set('height',str(width*scene.height/scene.width)+'mm')
                ET.ElementTree(scene.svg).write(args.out/'figure.svg',encoding='utf-8',xml_declaration=True)
                result['content_map']=mapping;save(args.out/'source_review.json',review);save(args.out/'data_map.json',mapping)
        result['editable_source']='figure.svg';result['case_status']=result['status']='incomplete';result['artifacts']=['figure.svg']
        svg=args.out/'figure.svg'
        if not bar_mode and any(e.tag.rsplit('}',1)[-1]=='marker' for e in ET.parse(svg).iter()):
            from marker_export import export
            details=export(svg,args.out,args.dpi)
        else:
            import fitz
            with fitz.open(svg) as original:pdf=original.convert_to_pdf()
            (args.out/'figure.pdf').write_bytes(pdf)
            with fitz.open('pdf',pdf) as doc:
                pix=doc[0].get_pixmap(dpi=args.dpi,alpha=False)
                if pix.is_monochrome:raise ValueError('Rendered image appears blank')
                pix.save(str(args.out/'figure.png'))
                details={'renderer':'PyMuPDF','dpi':args.dpi,'pixels':[pix.width,pix.height]}
        result['export_artifact']=['figure.pdf','figure.png'];result['artifacts']+=result['export_artifact']
        result['compliance_checks'].append({'check':'actual editable source exported','result':'pass','details':details})
        result.setdefault('review_required',[]).append('Read every relation against its source context, inspect actual labels/legend/arrows and complete the original output contract.')
        validate(result,contract);contract_ok=True
    except Exception as error:
        message=str(error).replace(str(Path.cwd()),'[workspace]')
        result['exceptions'].append(message)
    save(args.out/'result.json',result)
    return 0 if result['export_artifact'] and contract_ok else 2

if __name__=='__main__':raise SystemExit(main())
