"""Move a native chart with its scientific encodings and editable workbook intact."""
from hashlib import sha256
from pathlib import PurePosixPath
import re

from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.oxml import CT_Relationships
from pptx.opc.packuri import PackURI
from pptx.parts.chart import ChartPart


CHART_STYLE = "http://schemas.microsoft.com/office/2011/relationships/chartStyle"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def supported_parts(chart_part):
    for rel in chart_part.rels.values():
        if rel.is_external:
            raise ValueError("Chart uses an external resource; supply a self-contained editable chart")
        part = rel.target_part
        allowed = (
            (rel.reltype == RT.PACKAGE and part.content_type == XLSX)
            or (rel.reltype == RT.IMAGE and part.content_type.startswith("image/"))
            or rel.reltype in (CHART_STYLE, RT.CHART_COLOR_STYLE, RT.THEME_OVERRIDE)
        )
        if not allowed or part.rels:
            raise ValueError("Chart includes additional related objects; preserve them with a native editor")
        yield rel, part


def chart_state(shape):
    chart = shape.chart.part
    resources = {rel.rId: {"relationship": rel.reltype, "content_type": part.content_type,
                           "sha256": sha256(part.blob).hexdigest()}
                 for rel, part in supported_parts(chart)}
    rel_namespace = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    for element in chart._element.iter():
        for attr, value in element.attrib.items():
            if attr.startswith(rel_namespace) and value not in resources:
                raise ValueError("Chart references a missing source resource")
    return {"chart_xml_sha256": sha256(chart.blob).hexdigest(), "linked_parts": resources,
            "embedded_workbooks": sum(info["content_type"] == XLSX for info in resources.values())}


def allocate_name(original, used):
    path = PurePosixPath(original)
    name = str(path)
    stem = re.sub(r"\d+$", "", path.stem)
    number = 1
    while name in used:
        name = str(path.with_name(f"{stem}{number}{path.suffix}"))
        number += 1
    used.add(name)
    return PackURI(name)


def copy_chart(source, slide, placeholder):
    original = source.chart.part
    expected = chart_state(source)
    package = slide.part.package
    chart = ChartPart.load(package.next_partname(ChartPart.partname_template),
                           original.content_type, package, original.blob)
    used = {str(part.partname) for part in package.iter_parts()}
    used.add(str(chart.partname))
    references = CT_Relationships.new()
    parts = {}
    copies = {}
    for rel, source_part in supported_parts(original):
        if source_part.partname not in copies:
            name = allocate_name(source_part.partname, used)
            copies[source_part.partname] = type(source_part).load(
                name, source_part.content_type, package, source_part.blob
            )
        target_part = copies[source_part.partname]
        parts[target_part.partname] = target_part
        references.add_rel(rel.rId, rel.reltype, target_part.partname.relative_ref(chart.partname.baseURI))
    chart.load_rels_from_xml(references, parts)
    chart_id = slide.part.relate_to(chart, RT.CHART)
    target = slide.shapes._add_chart_graphicFrame(chart_id, placeholder.left, placeholder.top,
                                                  placeholder.width, placeholder.height)
    shape = slide.shapes._shape_factory(target)
    shape.name = source.name
    return shape, expected
