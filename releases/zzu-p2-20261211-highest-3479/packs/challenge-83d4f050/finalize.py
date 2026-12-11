"""Finalize a reviewed figure delivery without substituting schema checks for review."""
import argparse
import hashlib
import json
from pathlib import Path
from runtime_contract import validate


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def finalize(case_path, out, review_path):
    case, review, result=read(case_path),read(review_path),read(out/'result.json')
    # A failed re-review must not leave an older acceptance on changed files.
    result.update(status='incomplete',case_status='incomplete')
    result.pop('review',None)
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if case['case_id']!=result['case_id'] or review.get('case_id')!=case['case_id']:
        raise ValueError('case_id mismatch')
    if not result.get('export_artifact') or result.get('exceptions'):
        raise ValueError('Repair failed generation/export before finalization')
    for name in ['figure.svg','figure.pdf','figure.png']:
        if review.get('artifacts',{}).get(name)!=digest(out/name):
            raise ValueError('Review must bind the current '+name+' bytes')
    for field in ['scientific_content','visual_layout','editability','task_coverage']:
        check=review.get(field,{})
        if check.get('pass') is not True or len(str(check.get('evidence','')).strip())<20:
            raise ValueError('A substantive actual review is required for '+field)
    unresolved=read(out/'relation_review.json') if (out/'relation_review.json').exists() else []
    if unresolved:
        raise ValueError('Resolve the omitted proposed relations or revise the spec to exclude unsupported edges before completion')
    pending=read(out/'semantic_review_required.json') if (out/'semantic_review_required.json').exists() else []
    if set(review.get('reviewed_interpretations',[]))!={row['edge'] for row in pending}:
        raise ValueError('Every explicitly interpreted edge must be included in actual scientific review')
    geometry=read(out/'layout_review.json') if (out/'layout_review.json').exists() else {}
    if geometry.get('node_penetrations') or geometry.get('condition_labels_without_space') or geometry.get('edge_annotations_without_space'):
        raise ValueError('Repair omitted annotations or edge/node penetrations before completion')
    result.update(review.get('contract_values',{}))
    result.update(case_id=case['case_id'],status='complete',case_status='complete',review=review,
                  uncertainty=review.get('uncertainty',[]),review_required=[])
    # Preserve the original interpretation records as provenance, with the actual
    # review alongside them. Never claim the grammar independently proved science.
    validate(result,case.get('output_contract',{}))
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--review',type=Path,required=True)
    a=p.parse_args()
    finalize(a.case,a.out,a.review)
