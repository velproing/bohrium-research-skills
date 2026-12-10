"""Transfer semantic run properties into the typography of the target placeholder."""
from pptx.oxml.ns import qn


SEMANTIC_ATTRIBUTES = ("baseline", "i", "b", "u", "strike", "lang", "altLang")


def text_stream(shape):
    """Describe editable paragraphs, soft breaks, and the actual external link targets."""
    result = []
    for paragraph in shape.text_frame.paragraphs:
        level = paragraph.level
        spans = []
        for child in paragraph._p:
            if child.tag in (qn("a:pPr"), qn("a:endParaRPr")):
                continue
            if child.tag == qn("a:br"):
                spans.append({"break": True})
                continue
            if child.tag != qn("a:r"):
                raise ValueError("Source contains an inline field, equation or extension requiring native transfer")
            props = child.find(qn("a:rPr"))
            segment = {"text": child.findtext(qn("a:t"), default=""), "attributes": {}}
            if props is not None:
                segment["attributes"] = {k: props.get(k) for k in SEMANTIC_ATTRIBUTES if props.get(k) is not None}
                if props.find(qn("a:sym")) is not None or props.find(qn("a:hlinkMouseOver")) is not None:
                    raise ValueError("Source uses a symbol font or hover action; retain it in a native editor")
                link = props.find(qn("a:hlinkClick"))
                if link is not None:
                    rid = link.get(qn("r:id"))
                    if link.get("action") or not rid or not shape.part.rels[rid].is_external:
                        raise ValueError("Internal slide links and actions require remapping in a native editor")
                    segment["url"] = shape.part.rels[rid].target_ref
            spans.append(segment)
        result.append({"level": level, "spans": spans})
    return result


def copy_runs(source, target):
    paragraphs = text_stream(source)
    frame = target.text_frame
    frame.clear()
    for i, content in enumerate(paragraphs):
        paragraph = frame.add_paragraph() if i else frame.paragraphs[0]
        paragraph.level = content["level"]
        for segment in content["spans"]:
            if segment.get("break"):
                paragraph.add_line_break()
                continue
            run = paragraph.add_run()
            run.text = segment["text"]
            if segment["attributes"]:
                props = run._r.get_or_add_rPr()
                for key, value in segment["attributes"].items():
                    props.set(key, value)
            if "url" in segment:
                run.hyperlink.address = segment["url"]
    return paragraphs
