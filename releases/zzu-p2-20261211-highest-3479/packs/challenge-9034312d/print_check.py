import math

def print_review(scene, spec, tags_missing):
    width_mm = float(spec.get('width_mm', scene.width * 25.4 / 96))
    minimum = float(spec.get('layout', {}).get('min_font_pt', 7))
    if not math.isfinite(minimum) or not 4 <= minimum <= 18:
        raise ValueError('layout.min_font_pt must be within [4,18]')
    texts = [e for e in scene.svg.iter() if e.tag == 'text']
    sizes = [float(e.get('font-size', 16)) * width_mm * 72 / (25.4 * scene.width) for e in texts]
    too_small = [{'id':e.get('id'), 'text':e.text, 'pt':round(size, 2)}
                 for e,size in zip(texts,sizes) if size < minimum]
    return {'width_mm':width_mm, 'height_mm':round(width_mm*scene.height/scene.width,2),
            'min_font_pt':round(min(sizes),2) if sizes else None,
            'required_font_pt':minimum, 'small_text':too_small, 'unplaced_tags':tags_missing,
            'result':'needs review' if too_small or tags_missing else 'pass',
            'limit':'Physical font-size and tag placement checks do not establish legibility or scientific correctness.'}
