"""Finalize a reviewed drawing, binding acceptance to its current file hashes.

This checks deliverables and the caller's review record, not scientific truth.
"""
import argparse
import hashlib
import json
from pathlib import Path
from runtime_contract import validate


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finalize(case_path, output, review_path):
    case, review = load(case_path), load(review_path)
    result_path = output/'result.json'
    result = load(result_path)
    if result.get('case_id') != case['case_id']:
        raise ValueError('case_id mismatch')
    # Never leave a prior acceptance active after a failed subsequent review.
    result['status'] = result['case_status'] = 'incomplete'
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2),encoding='utf-8')
    if review.get('case_id') != case['case_id']:
        raise ValueError('review case_id mismatch')
    for name in ('figure.svg','figure.pdf','figure.png','source_map.json'):
        path=output/name
        if not path.is_file() or review.get('sha256',{}).get(name)!=sha(path):
            raise ValueError('missing or stale reviewed artifact: '+name)
    for category in ('source_fidelity','connections','visual_layout','editable_source','exports'):
        entry=review.get('checks',{}).get(category,{})
        if entry.get('passed') is not True or not isinstance(entry.get('evidence'),str) or not entry['evidence'].strip():
            raise ValueError('explicit completed review required: '+category)
    if result.get('exceptions'):
        raise ValueError('resolve generation exceptions before completion')
    import fitz
    from PIL import Image
    with fitz.open(output/'figure.pdf') as pdf:
        if len(pdf)!=1: raise ValueError('unexpected PDF page count')
    with Image.open(output/'figure.png') as image:
        image.verify()
    additions=review.get('contract_values',{})
    if not isinstance(additions,dict): raise ValueError('contract_values must be an object')
    protected={'case_id','editable_source','export_artifact','content_map','compliance_checks','exceptions'}
    if set(additions)&protected: raise ValueError('contract_values cannot replace measured artifact evidence')
    result.update(additions)
    result.update(status='complete',case_status='complete',review_required=[],review_record='review.json')
    result['compliance_checks'].append({'check':'source and visual inspection of exact delivered files',
                                       'result':'reviewed','detail':review['checks']})
    # Custom field types/names remain the actual case's contract, not a fixed output guess.
    validate(result,case.get('output_contract',{}))
    (output/'review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
    result_path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--review',required=True,type=Path)
    a=p.parse_args()
    finalize(a.case,a.out,a.review)
