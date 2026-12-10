"""Evidence-bound title edit with identical scientific SVG structure and native export.

For charts created by source_chart only. Other existing SVGs use svg_edit and a
separately checked converter; never assume an arbitrary converter keeps fonts.
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from xml.dom import minidom
from source_chart import build,evidence,save

def scientific_dom(path):
    doc=minidom.parse(str(path))
    targets=[n for n in doc.getElementsByTagName('text') if n.getAttribute('id')=='chart-title']
    if len(targets)!=1:raise ValueError('A unique editable chart title is required')
    node=targets[0]
    for child in list(node.childNodes):node.removeChild(child)
    node.appendChild(doc.createTextNode('<reviewed title>'))
    return doc.toxml()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--case',required=True);ap.add_argument('--source-dir',required=True);ap.add_argument('--changes',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
    source=Path(a.source_dir);out=Path(a.out);root=Path(a.case).resolve().parent
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):print('Use a new edit output directory');return 2
    record={'status':'blocked','artifacts':[],'exceptions':[]}
    try:
        ops=json.loads(Path(a.changes).read_text(encoding='utf-8'))['operations']
        if len(ops)!=1 or ops[0].get('id')!='chart-title' or ops[0].get('op')!='text':raise ValueError('Native chart export supports one title edit; use another reviewed route for other edits')
        op=ops[0];ev=evidence(root,op['evidence'])
        if op['new'] not in ev['quote']:raise ValueError('New title must occur in the located workorder/source quote')
        spec=json.loads((source/'chart_spec.json').read_text(encoding='utf-8'))
        if spec.get('title')!=op['old']:raise ValueError('Original title differs from edit precondition')
        original=hashlib.sha256((source/'figure.svg').read_bytes()).hexdigest()
        previous=json.loads((source/'data_map.json').read_text(encoding='utf-8'))
        for m in previous:
            path=(root/m['file']).resolve();path.relative_to(root)
            if hashlib.sha256(path.read_bytes()).hexdigest()!=m['sha256']:raise ValueError('Original data changed since source chart generation')
        spec['title']=op['new'];build(spec,root,out)
        if scientific_dom(source/'figure.svg')!=scientific_dom(out/'figure.svg'):raise ValueError('Native re-export changed non-title SVG structure; keep partial work for review, not accepted export')
        request=subprocess.run([sys.executable,str(Path(__file__).with_name('svg_edit.py')),'--source',str(source/'figure.svg'),'--changes',a.changes,'--out',str(out/'edited-source.svg'),'--audit',str(out/'edit_audit.json')],capture_output=True,text=True)
        if request.returncode:raise ValueError('Source-preserving SVG edit failed')
        if minidom.parse(str(out/'edited-source.svg')).toxml()!=minidom.parse(str(out/'figure.svg')).toxml():raise ValueError('Re-exported editable source differs from requested SVG edit')
        if original!=hashlib.sha256((source/'figure.svg').read_bytes()).hexdigest():raise ValueError('Original source changed')
        record.update(status='incomplete',artifacts=['figure.svg','figure.pdf','figure.png','edit_audit.json','data_map.json','annotation_check.json','chart_spec.json'],source_preserved=True,unchanged_scientific_dom=True,evidence=ev,review_required='Inspect the real PDF/PNG, fonts and source; this helper does not perform scientific review')
    except Exception as exc:record['exceptions'].append(str(exc).replace(str(root),'<case>'))
    save(out/'edit_result.json',record)
    return 0 if record['status']=='incomplete' else 2

if __name__=='__main__':raise SystemExit(main())
