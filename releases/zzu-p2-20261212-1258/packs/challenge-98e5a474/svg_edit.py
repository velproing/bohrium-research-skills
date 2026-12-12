"""Edit an SVG by ID with preconditions and audited semantic preservation.
Inputs and outputs are explicit paths. The original file is never overwritten.
"""
import argparse, hashlib, json
from pathlib import Path
from xml.dom import minidom

def digest(raw): return hashlib.sha256(raw).hexdigest()
def find(doc, ident):
    nodes=[e for e in doc.getElementsByTagName('*') if e.hasAttribute('id') and e.getAttribute('id')==ident]
    if len(nodes)!=1: raise ValueError('id must identify exactly one element: '+ident)
    return nodes[0]
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--changes',required=True);a.add_argument('--out',required=True);a.add_argument('--audit',required=True);a.add_argument('--case-root');a=a.parse_args()
    src=Path(a.source).resolve(); out=Path(a.out).resolve(); audit=Path(a.audit).resolve(); changes=Path(a.changes).resolve()
    if len({src,out,audit,changes})!=4: raise ValueError('source, output, audit and change instructions must be distinct files')
    if out.exists() or audit.exists(): raise ValueError('Choose fresh output and audit paths')
    raw=src.read_bytes()
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper(): raise ValueError('DOCTYPE/entity declarations are unsupported')
    original=minidom.parseString(raw); doc=minidom.parseString(raw)
    payload=json.loads(changes.read_text(encoding='utf-8-sig')); operations=payload.get('operations')
    if not isinstance(operations,list) or not operations: raise ValueError('operations must be a nonempty list')
    allowed={'fill','stroke','stroke-width','x','y','font-size','opacity','visibility'}; log=[]; touched=set()
    for op in operations:
        ident=op['id']; kind=op['op']; node=find(doc,ident); key=(ident,kind,op.get('attribute'))
        if key in touched: raise ValueError('duplicate operation')
        touched.add(key)
        if not op.get('evidence'): raise ValueError('each edit requires an evidence locator')
        if isinstance(op['evidence'],dict):
            from routing import source_rows
            op['evidence']=source_rows(op,Path(a.case_root) if a.case_root else changes.parent)
        if kind=='text':
            if node.localName not in ('text','tspan') or any(c.nodeType not in (c.TEXT_NODE,c.CDATA_SECTION_NODE) for c in node.childNodes): raise ValueError('text edits require text/tspan with only direct text nodes')
            old=''.join(c.data for c in node.childNodes)
            if old != op['old']: raise ValueError('old text precondition does not match')
            for c in list(node.childNodes): node.removeChild(c)
            node.appendChild(doc.createTextNode(str(op['new'])))
            log.append({'id':ident,'op':kind,'old':old,'new':str(op['new']),'evidence':op['evidence']})
        elif kind=='attribute':
            attr=op['attribute']
            if attr not in allowed: raise ValueError('unsupported attribute: '+attr)
            old=node.getAttribute(attr) if node.hasAttribute(attr) else None
            if old != op['old']: raise ValueError('old attribute precondition does not match')
            node.setAttribute(attr,str(op['new']))
            log.append({'id':ident,'op':kind,'attribute':attr,'old':old,'new':str(op['new']),'evidence':op['evidence']})
        else: raise ValueError('unknown operation: '+str(kind))
    # Restore modified nodes in a clone and compare DOM serialization with original.
    restored=minidom.parseString(doc.toxml(encoding='utf-8'))
    for item in reversed(log):
        n=find(restored,item['id'])
        if item['op']=='text':
            for c in list(n.childNodes): n.removeChild(c)
            # Restore actual original child nodes (including CDATA boundaries).
            orig=find(original,item['id'])
            for c in orig.childNodes: n.appendChild(restored.importNode(c,True))
        elif item['old'] is None: n.removeAttribute(item['attribute'])
        else: n.setAttribute(item['attribute'],item['old'])
    if restored.toxml()!=original.toxml(): raise ValueError('preservation verification failed')
    edited=doc.toxml(encoding='utf-8');out.parent.mkdir(parents=True,exist_ok=True);audit.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(edited)
    audit.write_text(json.dumps({'source':src.name,'source_sha256':digest(raw),'output':out.name,'output_sha256':digest(edited),'edits':log,'unchanged_structure_after_reversal':True,'limitations':['Structured quotes are matched, free text is unchecked. Review the interpretation of each edit.','DOM semantics were checked; XML byte identity and external resource availability are not guaranteed.']},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': main()
