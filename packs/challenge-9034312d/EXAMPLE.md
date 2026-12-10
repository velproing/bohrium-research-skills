# Apparatus and technical route

**Illustrative example only.** The bundled demo creates a small, invented input directory for testing the interface:

```sh
python3 demo.py /tmp/figure-demo
python3 run.py --case /tmp/figure-demo/case.json --spec /tmp/figure-demo/spec.json --out /tmp/figure-demo/out --dpi 200
```
The example outputs source_map.json, the per-type layout/relationship tables, figure.svg, figure.pdf, figure.png and result.json. Enter a new directory name for the next demonstration. The status is initially `incomplete` pending inspection of real source material and any additional runtime contract fields. File names and actual value types in the official workorder take precedence.

## Normalized input
See the generated `spec.json` and `materials.txt` for concrete field names and values. `kind="apparatus_and_technical_route"` selects this tool. Use alphanumeric ASCII ids beginning with a letter; display labels may use other scripts. Optional width_mm sets the printed width and preserves aspect ratio. Every evidence object includes a case-relative file and quote. For plain UTF-8 text provide 1-based line (end_line optional); for PDF use 1-based page. Text quotes are compared after whitespace normalization. For scanned pages inspect originals and OCR manually with page references; retain OCR as a derived source with map back to the original. The algorithm cannot verify a claim from its citation alone.

Earlier normalized `kind=bar` and `kind=diagram` specs remain accepted by the same command. For a small single-series nonnegative data panel use a bar spec with keys `csv` (actual source file path), `label_column`, `value_column`, and `y_label` with the documented unit. Legacy marks record source rows and values. Inspect real previews and check labels, scale and statistics against the source; use a custom renderer for complex charts.

A pipe must terminate at real ports and link out→in or bidirectional ports. Distinguish information, energy and material. Encode return paths explicitly; omitted pipes cannot be inferred. Include a numbered methods-only route when no physical apparatus is requested.

## Parallel stages and decision paths

The optional `stage_links` array draws an editable workflow above the numbered step table. Supply the evidence-bearing `steps` with consecutive numbers and their original `stage`, `method` and `output`. Use the directed links for actual dependencies. For example, suppose line 4 of your text reads “Archive after both the timing check and the repeatability check.” Give the archive stage number 4 and set its `join` to `"all"`. Two entries of `stage_links` would look like this:

```json
[
  {"id":"timing_archive","from":2,"to":4,"evidence":{"file":"protocol.txt","line":4,"quote":"Archive after both the timing check and the repeatability check."}},
  {"id":"repeat_archive","from":3,"to":4,"evidence":{"file":"protocol.txt","line":4,"quote":"Archive after both the timing check and the repeatability check."}}
]
```

Declare the links into stages 2 and 3 separately when supported by the source. The diagram labels an explicit `all` or `any` join. If the source leaves the rule open, omit `join` and record that uncertainty in the case review. Give a feedback connection `kind: "return"` and a `condition` copied from its evidence quotation. The return target must be the same or an upstream stage. A conditional forward link can describe a release or exit criterion with the same `condition` field. Read `stage_links.json` alongside the SVG and confirm the prerequisites and stop/return criteria against the protocol. A successful source match verifies the quoted location; a reader must still verify its interpretation.

Use a short affirmative source clause for a join, with an explicit expression such as “after both”, “either”, “均完成” or “任一”. You may supply a separate locator and quote in the stage's `join_evidence`. The lexical check catches some conflicting or unsupported labels; complex negation and conditional scope need human review.

## Verifying procedure order
For stages named “Optical alignment” and “Reference measurement”, the clause “Complete optical alignment before starting the reference measurement” supports the former as the predecessor. Swapping the endpoints stops generation. Direct “after”, “before”, “requires”, “return from … to …” and selected Chinese expressions such as “先…再…” are checked against the source sentence. Stage `aliases` are optional, source-derived names. A locator by itself does not establish order. Less explicit wording, negation, unsupported constructions and ambiguous aliases leave the link in the source-order review ledger without a directional arrow.

## Editable input

Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
