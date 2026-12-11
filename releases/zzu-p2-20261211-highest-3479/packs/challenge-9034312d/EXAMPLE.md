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

## Editable input
Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.


## Complete labels, parameters and source numbering
The component `label` is retained and wrapped; long labels expand the row instead of blocking the complete drawing. Optional `annotations: ["30 mL/min", "24 V"]` adds source-supported quantitative text inside that component. Cite these facts in the component evidence and check their meaning and units against the original. Unknown values are not inferred. Preserve distinct positive source step numbers such as 10, 20, 40; labels and all stage links use those same numbers. The input `steps` order controls the method ledger; dependency arrows use the explicit stage links.

The full endpoint and medium legend from the 73.33-point baseline is retained. Full connection metadata remains in pipes.json. At a fixed print width, long content can still need another panel or a larger page; inspect print_review.json and actual exports.

## Finalizing an inspected delivery
`run.py` leaves an honest draft. After inspecting source and output, write a review with the true case_id, SHA256 of `figure.svg`, `figure.pdf`, `figure.png`, `source_map.json`, and these five checks: `source_fidelity`, `connections`, `visual_layout`, `editable_source`, `exports`. Each check is an object `{"passed":true,"evidence":"what was actually inspected and found"}`. Record actual remaining case-specific values in `contract_values` where needed. Do not manufacture inspection evidence. Invoke:

```sh
python3 finalize.py --case /input/case.json --out /app/output --review /app/work/review.json
```

This validates current files, binds review to hashes and checks supported contract structure. It does not grade source interpretation. A failed subsequent review withdraws acceptance to incomplete. For output_contract representations this helper does not support, complete the case-specific result explicitly instead of forcing a different schema.


## Explicit workflow dependencies
Optional stage_links contains objects with id, from, to (the source stage numbers), evidence, and optionally kind="return" and a source-quoted condition. Forward links form a DAG. Return links name the documented upstream target and condition. Source wording is checked as an advisory, with explicit reversed clauses rejected. An unknown construction leaves its declared arrow visibly marked for review. There is no requirement to manufacture pipe/socket CSV tables. The original normalized parts/pipes/steps interface remains valid.

For a source-explicit prerequisite join, the destination step may contain `"join": "all"` (or `"any"`), `"join_evidence": {"file": "protocol.txt", "line": 23, "quote": "Assay is enabled by successful Calibrate and Stabilize."}`, and `"join_condition": "successful Calibrate and Stabilize"`. Use the actual source locator and names. These fields display the gate and literal condition inside the stage; they do not infer an ALL/ANY gate from multiple incoming arrows. Ambiguous source wording requires manual source review and an appropriate literal label.

## Source-checked editing and review
svg_edit.py accepts --case-root for structured source evidence; the same text/attribute interface from the baseline remains valid. New reverse_connection edits require the real endpoint circles and source direction. Marker exports use marker_export.py to retain terminal geometry. Use the installed appropriate native editor for unsupported SVG constructs.
