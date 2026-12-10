"""Edit an SVG by ID with preconditions and audited semantic preservation.
Inputs and outputs are explicit paths. The original file is never overwritten.
"""
import argparse, hashlib, json, math, re
from pathlib import Path
from xml.dom import minidom
from art import source_rows

def digest(raw): return hashlib.sha256(raw).hexdigest()
def find(doc, ident):
    nodes=[e for e in doc.getElementsByTagName('*') if e.hasAttribute('id') and e.getAttribute('id')==ident]
    if len(nodes)!=1: raise ValueError('id must identify exactly one element: '+ident)
    return nodes[0]


def frame(element):
    transforms = []
    while element.nodeType == element.ELEMENT_NODE:
        if element.hasAttribute('transform'):
            transforms.append(element.getAttribute('transform'))
        if element.localName == 'svg':
            transforms.append(element)
        element = element.parentNode
    return transforms


def reverse_connection(doc, node, op):
    """Reverse one directed shaft after locating both actual SVG ports."""
    if node.localName not in ('line','polyline'):
        raise ValueError('reverse_connection supports a single line or polyline')
    end = re.fullmatch(r'url\(\s*#([\w.-]+)\s*\)',node.getAttribute('marker-end'))
    if not end or node.getAttribute('marker-start') not in ('','none') or node.getAttribute('marker-mid') not in ('','none'):
        raise ValueError('Expected a single explicit terminal marker')
    marker = find(doc, end[1])
    if marker.localName!='marker' or marker.getAttribute('orient') not in ('auto','auto-start-reverse'):
        raise ValueError('Terminal marker must follow the path direction')
    styled_markers=any('marker' in ''.join(c.data for c in style.childNodes if c.nodeType in (c.TEXT_NODE,c.CDATA_SECTION_NODE))
                       for style in doc.getElementsByTagNameNS('*','style'))
    if styled_markers or 'marker' in node.getAttribute('style'):
        raise ValueError('Resolve marker style overrides before editing')
    if node.localName=='line':
        keys=('x1','y1','x2','y2')
        old={key:node.getAttribute(key) for key in keys}
        points=[(float(old['x1']),float(old['y1'])),(float(old['x2']),float(old['y2']))]
        new={k:old[j] for k,j in zip(keys,('x2','y2','x1','y1'))}
    else:
        old={'points':node.getAttribute('points')}
        vals=re.split(r'[\s,]+',old['points'].strip())
        if len(vals)<4 or len(vals)%2:
            raise ValueError('Invalid polyline')
        vertices=list(zip(vals[::2],vals[1::2]))
        points=[(float(x),float(y)) for x,y in vertices]
        new={'points':' '.join(x+','+y for x,y in reversed(vertices))}
    if points[0]==points[-1] or not all(math.isfinite(v) for pt in points for v in pt):
        raise ValueError('Connection needs distinct finite ends')
    # In the corrected drawing the previous tip is the new source.
    for port_key, expected in [('new_from_port',points[-1]),('new_to_port',points[0])]:
        port_node=find(doc,op[port_key])
        if port_node.localName not in ('circle','ellipse') or frame(port_node)!=frame(node):
            raise ValueError('Supply actual port circles in the same coordinate frame')
        actual=(float(port_node.getAttribute('cx')),float(port_node.getAttribute('cy')))
        if any(not math.isclose(v,w,rel_tol=0,abs_tol=0.001) for v,w in zip(actual,expected)):
            raise ValueError('Documented ports do not match the prior shaft endpoints')
    for key,value in new.items():
        node.setAttribute(key,value)
    return {'id':op['id'],'op':'reverse_connection','old':old,'new':new,
            'new_from_port':op['new_from_port'],'new_to_port':op['new_to_port'],
            'evidence':op['evidence']}


def main():
    a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--changes',required=True);a.add_argument('--out',required=True);a.add_argument('--audit',required=True);a.add_argument('--case-root',type=Path);a=a.parse_args()
    src=Path(a.source).resolve(); out=Path(a.out).resolve(); audit=Path(a.audit).resolve(); changes=Path(a.changes).resolve()
    if len({src,out,audit,changes})!=4: raise ValueError('source, output, audit and change instructions must be distinct files')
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
            if not a.case_root: raise ValueError('Structured evidence needs --case-root')
            op['evidence']=source_rows(op,a.case_root)
        elif kind=='reverse_connection':
            raise ValueError('Supply a source file, quote and line or page for the direction change')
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
        elif kind=='reverse_connection':
            log.append(reverse_connection(doc,node,op))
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
        elif item['op']=='reverse_connection':
            for key,value in item['old'].items(): n.setAttribute(key,value)
        elif item['old'] is None: n.removeAttribute(item['attribute'])
        else: n.setAttribute(item['attribute'],item['old'])
    if restored.toxml()!=original.toxml(): raise ValueError('preservation verification failed')
    edited=doc.toxml(encoding='utf-8');out.parent.mkdir(parents=True,exist_ok=True);audit.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(edited)
    audit.write_text(json.dumps({'source':src.name,'source_sha256':digest(raw),'output':out.name,'output_sha256':digest(edited),'edits':log,'unchanged_structure_after_reversal':True,'limitations':['Structured locators are checked for quote presence only; free-text locators require review.','DOM structure after restoration is checked; inspect the exported arrow and its scientific interpretation.']},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': main()
