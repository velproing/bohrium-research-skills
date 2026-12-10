"""Add/drop/reorder slides while keeping every retained original package part byte-identical."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import posixpath
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as ET
from pptx import Presentation
from quality import check_evidence
from story import add_story_page,verify_charts

P='http://schemas.openxmlformats.org/presentationml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'

def xml(data):return ET.fromstring(data)
def dump(tree):return ET.tostring(tree,encoding='utf-8',xml_declaration=True,standalone=True)
def sha(path):return sha256(path.read_bytes()).hexdigest()
def relfile(name):
    p=PurePosixPath(name);return str(p.parent/'_rels'/(p.name+'.rels'))
def resolve(name,target):return posixpath.normpath(posixpath.join(posixpath.dirname(name),target)).lstrip('/')

def assemble(case,source,plan,out):
    source=Path(source);out=Path(out);base=Path(case).parent
    if plan.get('base_sha256')!=sha(source):raise ValueError('Sequence plan identifies a different starting deck')
    approval=plan.get('workorder_evidence',[])
    if not approval or any(c['result']!='pass' for c in check_evidence(approval,base)):
        raise ValueError('Cite the original instruction allowing the requested slide sequence changes')
    original=Presentation(source);n=len(original.slides);sequence=plan['sequence']
    kept=[x['original_page'] for x in sequence if 'original_page' in x]
    if any(type(x) is not int or not 1<=x<=n for x in kept) or len(kept)!=len(set(kept)):
        raise ValueError('Retained original pages must be valid and unique')
    deleted=sorted(set(range(1,n+1))-set(kept))
    drops=plan.get('deletions',[])
    if sorted(d.get('original_page') for d in drops)!=deleted or any(not d.get('reason') for d in drops):
        raise ValueError('Every omitted original page requires an explicit deletion and reason')
    req=plan['requirements']
    if len(sequence)!=req['slide_count'] or sum(x.get('seconds',0) for x in sequence)!=req['seconds']:
        raise ValueError('Requested sequence violates its declared page/time budget')
    maps=[]
    for x in sequence:
        if ('original_page' in x)==('new_page' in x):raise ValueError('Each sequence item retains an original OR supplies a new page')
        p=x if 'original_page' in x else x['new_page']
        if p.get('seconds')!=x.get('seconds') or not p.get('role') or not p.get('claim') or not p.get('evidence'):
            raise ValueError('Every sequence entry needs role, claim, evidence and matching seconds')
        if any(c['result']!='pass' for c in check_evidence(p['evidence'],base)):raise ValueError('Unresolved page source')
        if 'original_page' in x:
            slide=original.slides[x['original_page']-1]
            if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame.text.strip():raise ValueError('Retained source page needs actual speaker notes')
        maps.append({k:p[k] for k in ('role','claim','evidence','seconds')})
    with ZipFile(source) as z:old={k:z.read(k) for k in z.namelist()}
    if any(k.startswith('_xmlsignatures/') for k in old):raise ValueError('Cannot modify signed presentations')
    if deleted:
        # These structures can retain a route to a slide removed from the normal
        # sequence. Do not silently make a partially updated navigation model.
        if xml(old['ppt/presentation.xml']).find('.//{'+P+'}custShowLst') is not None:
            raise ValueError('Deletion with custom shows requires a native navigation-aware edit')
        for name,data in old.items():
            if name.startswith('ppt/slides/_rels/') and name.endswith('.rels'):
                if any(r.get('Type')==R+'/slide' for r in xml(data)):
                    raise ValueError('Deletion with internal slide links requires a native navigation-aware edit')
            elif name.startswith('ppt/slides/') and name.endswith('.xml'):
                if any((e.get('action') or '').startswith('ppaction://') for e in xml(data).iter()):
                    raise ValueError('Deletion with presentation navigation actions requires a native edit')
    merged=dict(old);changes={'ppt/presentation.xml','ppt/_rels/presentation.xml.rels','[Content_Types].xml'}
    deckxml=xml(old['ppt/presentation.xml']);entries=deckxml.find('{'+P+'}sldIdLst');nodes=list(entries)
    relations=xml(old['ppt/_rels/presentation.xml.rels']);ct=xml(old['[Content_Types].xml'])
    maxid=max([int(x.get('id')) for x in nodes]+[255]);newrels={r.get('Id') for r in relations}
    retained_parts=[];inserted=[]
    with tempfile.TemporaryDirectory(dir=out) as td:
        temp=Path(td);donor=Presentation(source)
        for x in list(donor.slides._sldIdLst):donor.part.drop_rel(x.rId);donor.slides._sldIdLst.remove(x)
        newitems=[x['new_page'] for x in sequence if 'new_page' in x]
        report=[add_story_page(donor,p,base,plan.get('body_font_pt',20)) for p in newitems]
        donor.save(temp/'inserted.pptx')
        with ZipFile(temp/'inserted.pptx') as z:parts={k:z.read(k) for k in z.namelist()}
        ctypes=xml(parts['[Content_Types].xml'])
        overrides={v.get('PartName').lstrip('/'):v.get('ContentType') for v in ctypes if v.tag.endswith('Override')}
        defaults={v.get('Extension'):v.get('ContentType') for v in ctypes if v.tag.endswith('Default')}
        mapped={};counter=0
        def copy_part(name):
            nonlocal counter
            if name in mapped:return mapped[name]
            if name.startswith(('ppt/slideLayouts/','ppt/slideMasters/','ppt/theme/','ppt/notesMasters/')):
                if name not in old or old[name]!=parts[name]:raise ValueError('Insertion must use identical existing master/layout/theme parts')
                mapped[name]=name;return name
            if name not in parts:raise ValueError('Inserted slide has a missing relationship target')
            counter+=1;p=PurePosixPath(name);target=str(p.parent/f'added{counter}_{p.name}')
            while target in merged:counter+=1;target=str(p.parent/f'added{counter}_{p.name}')
            mapped[name]=target;merged[target]=parts[name]
            content_type=overrides.get(name) or defaults.get(p.suffix[1:])
            if not content_type:raise ValueError('Unknown inserted part content type')
            override=ET.SubElement(ct,'{'+CT+'}Override');override.set('PartName','/'+target);override.set('ContentType',content_type)
            rf=relfile(name)
            if rf in parts:
                rt=xml(parts[rf])
                for rel in rt:
                    if rel.get('TargetMode')=='External':
                        # Preserve actual cited hyperlinks, but external data workbooks must not be silently portable.
                        if rel.get('Type','').endswith('/hyperlink'):continue
                        raise ValueError('External data dependency in inserted slide requires native review')
                    child=copy_part(resolve(name,rel.get('Target')))
                    rel.set('Target',posixpath.relpath(child,posixpath.dirname(target)))
                merged[relfile(target)]=dump(rt)
            return target
        new_index=0
        for x in list(entries):entries.remove(x)
        for output_no,item in enumerate(sequence,1):
            rec=maps[output_no-1];rec['output_page']=output_no
            if 'original_page' in item:
                node=nodes[item['original_page']-1];entries.append(node)
                rec['source_page']=item['original_page'];rec['source_slide_id']=int(node.get('id'))
                part=str(original.slides[item['original_page']-1].part.partname).lstrip('/')
                retained_parts.append(part)
            else:
                slide=donor.slides[new_index];name=str(slide.part.partname).lstrip('/');target=copy_part(name)
                rid='rIdAdded'+str(new_index+1)
                while rid in newrels:rid+='x'
                newrels.add(rid);r=ET.SubElement(relations,'{'+REL+'}Relationship')
                r.set('Id',rid);r.set('Type',R+'/slide');r.set('Target',posixpath.relpath(target,'ppt'))
                maxid+=1;node=ET.SubElement(entries,'{'+P+'}sldId');node.set('id',str(maxid));node.set('{'+R+'}id',rid)
                rec.update(report[new_index]);rec['output_page']=output_no;rec['source_page']=None
                inserted.append(target);new_index+=1
    merged['ppt/presentation.xml']=dump(deckxml);merged['ppt/_rels/presentation.xml.rels']=dump(relations);merged['[Content_Types].xml']=dump(ct)
    # Old omitted slide parts deliberately remain in the package for audit/rollback; they are not in the presentation sequence.
    untouched=[k for k in old if k not in changes]
    if any(old[k]!=merged[k] for k in untouched):raise ValueError('An original slide or resource changed')
    dest=out/'presentation.pptx'
    with ZipFile(dest,'w',compression=ZIP_DEFLATED) as z:
        for k,v in merged.items():z.writestr(k,v)
    saved=Presentation(dest)
    if len(saved.slides)!=len(sequence):raise ValueError('Sequence readback failed')
    for i,x in enumerate(sequence):
        if 'original_page' in x and saved.slides[i].part.blob!=original.slides[x['original_page']-1].part.blob:
            raise ValueError('Retained slide changed on readback')
    data_checks=verify_charts(saved,maps,base)
    audit={'source_sha256':sha(source),'output_sha256':sha(dest),'retained_original_parts_byte_identical':True,
           'unchanged_original_parts':len(untouched),'changed_original_parts':sorted(changes),
           'inserted_slide_parts':inserted,'deletions':drops,'workorder_evidence':approval,
           'native_data_checks':data_checks,'requirements':req,
           'limitations':'Omitted parts remain inside package; visible page numbers and agenda are not automatically rewritten.'}
    return maps,audit
