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

When identity is not stated, use node `type="unknown"`; a located citation alone does not justify a protein classification. If an entity appears in multiple compartments but the reaction location is unspecified, add a concise edge `layout_assumption`. This is displayed as an explicit assumption caption and retained in source_map.json and layout_assumptions.json, separate from source-confirmed localization.

## Editable input
Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.


## High-score-baseline improvements

The original schema and source-preserving edit path remain supported. Optional
`layout.max_columns` (2–6, default 3) wraps long chains; occupied levels compact
within each compartment unless `layout.align_global_ranks=true`. Explicit
`feedback: true` reserves a full outer vertical lane. Optional edge `label`
preserves a short exact phrase from its source quote, using a numbered caption
when the edge is crowded.

The relation helper recognizes direct and coordinated clauses and retains global
experimental conditions. It withholds recognized contradiction/negation/question
or uncertainty. Other source-located scientific prose retains the high-score
baseline's agent interpretation route: the edge is drawn and explicitly recorded
in semantic_review_required.json until actual source-context review. No artificial
character-offset form is required. This does not certify its scientific meaning.
Original source/figure context is authoritative; do not mark omitted or unchecked
relations complete. `condition` on a manually interpreted edge must be an exact
phrase of its cited source. `withhold_reason` records an explicitly unsupported
relation without aborting the valid rest of the figure.

Inspect layout_review.json and every actual PNG/PDF; see RUNTIME.md for actual
review finalization. This exact release URL is in GITHUB_URL.txt; historical URLs identify historical versions only.
