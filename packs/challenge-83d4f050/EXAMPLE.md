# Biological mechanism and pathway diagram

**Illustrative example only.** The bundled demo creates a small, invented input directory for testing the interface:

```sh
python3 demo.py /tmp/figure-demo
python3 run.py --case /tmp/figure-demo/case.json --spec /tmp/figure-demo/spec.json --out /tmp/figure-demo/out --dpi 200
```
The example outputs source_map.json, the per-type layout/relationship tables, figure.svg, figure.pdf, figure.png and result.json. Enter a new directory name for the next demonstration. The status is initially `incomplete` pending inspection of real source material and any additional runtime contract fields. File names and actual value types in the official workorder take precedence.

## Normalized input
See the generated `spec.json` and `materials.txt` for concrete field names and values. `kind="biological_mechanism_pathway"` selects this tool. Use alphanumeric ASCII ids beginning with a letter; display labels may use other scripts. Optional width_mm sets the printed width and preserves aspect ratio. Every evidence object includes a case-relative file and quote. For plain UTF-8 text provide 1-based line (end_line optional); for PDF use 1-based page. Text quotes are compared after whitespace normalization. For scanned pages inspect originals and OCR manually with page references; retain OCR as a derived source with map back to the original. The algorithm cannot verify a claim from its citation alone.

Earlier normalized `kind=bar` and `kind=diagram` specs remain accepted by the same command. For a small single-series nonnegative data panel use a bar spec with keys `csv` (actual source file path), `label_column`, `value_column`, and `y_label` with the documented unit. Legacy marks record source rows and values. Inspect real previews and check labels, scale and statistics against the source; use a custom renderer for complex charts.

Record gene vs protein identity, aliases and named compartments from the actual source. Check direction against the verb, distinguish spatial movement from modification, place a membrane-associated item only in the documented band, and trace each cross-band connection to the source.

## Verify relationships

For each proposed edge, cite the full source sentence at its actual page or lines. The helper checks a small grammar of direct active and passive statements, including simple English regulation and English/Chinese movement between named compartments. Set source-derived aliases on nodes or zones when the labels differ. An explicit reversal or different relation blocks generation. Ambiguous observations, qualified claims and unsupported wording produce a partial diagram with an on-page review notice. Inspect `relation_review.json` and the original passage. If additional evidence resolves a relation, cite it and regenerate. If its support depends on a complex statement or a source figure, inspect it in context, make the editorial decision explicitly and record the source and basis alongside any native edit. Keep unresolved directions visible in the review ledger. The generic legacy and existing-SVG edit paths require their own manual content check.

## Conditional statements

A direct source sentence can include a short experimental condition. For example, “Under amber illumination, the tagged reporter moves from the outer to the inner compartment.” uses the same transport edge as the demo. Cite that entire sentence at its physical page or lines. The renderer copies “Under amber illumination” to a numbered caption linked to the arrow and records it on the source-map entry. It also recognizes simple time or setting phrases such as “during imaging” and “在观察条件下，…”. Predictions, uncertain observations and clipped clauses stay in the review queue. Check conditions spanning other sentences in the original material. An optional edge `condition` must exactly match the extracted wording.

## Editable input

Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
