"""Preserve editable compound figures, merged tables and rotated images.

Only the outer placement changes. Internal coordinates, scientific text,
connector attachment, picture crops and table merges remain native XML.
"""
from copy import deepcopy
from hashlib import sha256
import math

from lxml import etree
from pptx.oxml.ns import qn
from pptx.opc.oxml import CT_Relationships
from native_chart import allocate_name

R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def fingerprint(part, seen=None):
    seen = set() if seen is None else seen
    if id(part) in seen:
        raise ValueError("Cyclic embedded object requires a native application")
    seen = seen | {id(part)}
    return {"type": part.content_type, "sha256": sha256(part.blob).hexdigest(),
            "resources": {rel.rId: {"type": rel.reltype,
                "target": rel.target_ref if rel.is_external else fingerprint(rel.target_part, seen)}
                for rel in part.rels.values()}}


def state(shape):
    node = deepcopy(shape._element)
    for ph in node.xpath("./p:nvSpPr/p:nvPr/p:ph | ./p:nvPicPr/p:nvPr/p:ph | ./p:nvGraphicFramePr/p:nvPr/p:ph"):
        ph.getparent().remove(ph)
    transforms = node.xpath("./p:spPr/a:xfrm | ./p:grpSpPr/a:xfrm | ./p:xfrm")
    for transform in transforms:
        # Parent placement is the intended template adaptation, not source science.
        for child in list(transform):
            if child.tag in (qn("a:off"), qn("a:ext")):
                transform.remove(child)
    if shape.has_table:
        # Table grid/row dimensions and type size change uniformly to fit the
        # target region. Cell values, merges, run semantics and other styling stay.
        for el in node.xpath(".//a:gridCol"):
            el.attrib.pop("w", None)
        for el in node.xpath(".//a:tr"):
            el.attrib.pop("h", None)
        for el in node.xpath(".//a:rPr | .//a:defRPr | .//a:endParaRPr"):
            el.attrib.pop("sz", None)
        for el in node.xpath(".//a:tcPr"):
            for attr in ("marL", "marR", "marT", "marB"):
                el.attrib.pop(attr, None)
    ids = {el.get("id"): str(i) for i, el in enumerate(node.xpath(".//p:cNvPr"), 1)}
    for el in node.xpath(".//p:cNvPr"):
        el.set("id", ids[el.get("id")])
    for el in node.xpath(".//a:stCxn | .//a:endCxn"):
        if el.get("id") in ids:
            el.set("id", ids[el.get("id")])
    resources = {}
    for el in node.iter():
        for attr, rid in list(el.attrib.items()):
            if attr.startswith(R):
                rel = shape.part.rels[rid]
                data = {"type": rel.reltype, "target": rel.target_ref if rel.is_external else fingerprint(rel.target_part)}
                digest = sha256(repr(data).encode()).hexdigest()
                resources[digest] = data
                el.set(attr, digest)
    return {"native_xml_sha256": sha256(etree.tostring(node, method="c14n")).hexdigest(),
            "resources": resources,
            "text": node.xpath(".//a:t/text()")}


def copy_part(part, package, used, cache):
    if id(part) in cache:
        return cache[id(part)]
    # A slide relationship would bring unrelated slides and masters into the template.
    if "presentationml.slide" in part.content_type or "vbaProject" in part.content_type:
        raise ValueError("Internal slide navigation or macros require explicit native remapping")
    new = type(part).load(allocate_name(part.partname, used), part.content_type, package, part.blob)
    cache[id(part)] = new
    refs = CT_Relationships.new()
    parts = {}
    for rel in part.rels.values():
        if rel.is_external:
            if rel.reltype.rsplit("/", 1)[-1] != "hyperlink":
                raise ValueError("Embedded object depends on an external file; supply a self-contained source")
            refs.add_rel(rel.rId, rel.reltype, rel.target_ref, is_external=True)
        else:
            target = copy_part(rel.target_part, package, used, cache)
            parts[target.partname] = target
            refs.add_rel(rel.rId, rel.reltype, target.partname.relative_ref(new.partname.baseURI))
    new.load_rels_from_xml(refs, parts)
    return new


def copy_native(source, slide, box):
    expected = state(source)
    node = deepcopy(source._element)
    package = slide.part.package
    used = {str(part.partname) for part in package.iter_parts()}
    cache = {}
    for el in node.iter():
        for attr, rid in list(el.attrib.items()):
            if not attr.startswith(R):
                continue
            rel = source.part.rels[rid]
            if rel.is_external:
                if rel.reltype.rsplit("/", 1)[-1] != "hyperlink":
                    raise ValueError("Source figure links an external file; embed that file first")
                target = slide.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
            else:
                target = slide.part.relate_to(copy_part(rel.target_part, package, used, cache), rel.reltype)
            el.set(attr, target)
    next_id = max([int(el.get("id")) for el in slide._element.xpath(".//p:cNvPr")] + [0]) + 1
    ids = {}
    for el in node.xpath(".//p:cNvPr"):
        ids[el.get("id")] = str(next_id)
        el.set("id", str(next_id)); next_id += 1
    for el in node.xpath(".//a:stCxn | .//a:endCxn"):
        old_id = el.get("id")
        if old_id not in ids:
            raise ValueError("Connector attaches outside its group; group connected objects before transfer")
        el.set("id", ids[old_id])
    # Detach the old placeholder identity while preserving the real source object.
    for ph in node.xpath("./p:nvSpPr/p:nvPr/p:ph | ./p:nvPicPr/p:nvPr/p:ph | ./p:nvGraphicFramePr/p:nvPr/p:ph"):
        ph.getparent().remove(ph)
    slide.shapes._spTree.insert_element_before(node, "p:extLst")
    target = slide.shapes._shape_factory(node)
    rotation = math.radians(source.rotation or 0)
    c, s = abs(math.cos(rotation)), abs(math.sin(rotation))
    bw, bh = c*source.width+s*source.height, s*source.width+c*source.height
    scale = min(box.width/max(bw, 1), box.height/max(bh, 1))
    target.width, target.height = round(source.width*scale), round(source.height*scale)
    target.left = round(box.left+(box.width-target.width)/2)
    target.top = round(box.top+(box.height-target.height)/2)
    if source.has_table:
        # Office derives table geometry from gridCol/tr, ignoring a lone outer
        # frame resize. Scale those native dimensions too, with proportional type.
        for el in node.xpath(".//a:gridCol"):
            el.set("w", str(max(1, round(int(el.get("w"))*scale))))
        for el in node.xpath(".//a:tr"):
            el.set("h", str(max(1, round(int(el.get("h"))*scale))))
        for el in node.xpath(".//a:rPr | .//a:defRPr | .//a:endParaRPr"):
            if el.get("sz"):
                el.set("sz", str(max(100, round(int(el.get("sz"))*scale/50)*50)))
        for el in node.xpath(".//a:tcPr"):
            for attr in ("marL", "marR", "marT", "marB"):
                if el.get(attr): el.set(attr, str(round(int(el.get(attr))*scale)))
    if state(target) != expected:
        raise ValueError("Native transfer changed internal object content")
    return target, expected
