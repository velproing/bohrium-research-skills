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

## Physical connection schedules

When a source attachment lists the pipes, use its original UTF-8 CSV or TSV as the connection table. Supply five distinct column headers from that file. This illustrative mapping reads one row per pipe and uses the direction in the source even for bidirectional sockets.

```json
{"connection_table":{"file":"connections.csv","columns":{"id":"Tag","from":"Outlet socket","to":"Receiving socket","kind":"Flow class","medium":"Medium"},"flow_classes":{"水路":"material"}}}
```

Use the source's component and socket codes for the `part.port` endpoints in the part inventory. The flow classes are `material`, `energy` and `information`; map other source labels explicitly. Omit the manual `pipes` array to derive it from the full schedule. If it is supplied, its identifiers, endpoints, medium and class must agree. An empty catch-all mapping suppresses no records. The diagram and legend use source tags; the ledger retains original physical row numbers, selected headers and the source file hash. A non-ASCII or numeric tag receives an internally generated SVG ID; its printed tag stays unchanged. The renderer places short tags beside clear line segments. Other tags remain in the legend.

Connections meet at named ports. A small gap in an earlier shaft marks a proper non-junction crossing with another shaft. `pipe_crossings.json` lists these crossings when present. Check near touches, overlapping paths and crowded junctions at the requested print size. For tables with implicit endpoints, merged cells or multiple independent schedules, resolve the original layout before using the helper and record any remaining ambiguity.

## Source-bound socket fields and topology layout

If a separate original socket inventory exists, select it explicitly. Every source row must have a distinct device/socket pair, and its side, direction and normalized side fraction must agree with the declared part ports. Missing sockets, extra sockets and changed fields stop generation. The source CSV/TSV is read again on each run and its hash and rows are retained. This checks correspondence with the table, not the correctness of that table against a real device.

```json
{"port_table":{"file":"sockets.csv","columns":{"part":"Device","name":"Socket","side":"Side","direction":"Direction","fraction":"Fraction"}},"layout":{"mode":"auto","roots":["tank"],"max_columns":3,"legend":"compact","min_font_pt":7}}
```

Auto mode places components using declared material-flow topology (all flows if no material network exists), folds long paths within the specified column count, and places auxiliary devices near connected equipment. All original pipe directions and fixed socket sides remain unchanged, including return paths. Roots are drawing choices, not evidence that one apparatus is physically upstream. Use `layout.pinned` such as `{"heater":[0,2]}` only to override drawing placement; conflicting cells are rejected. With no layout settings, complete legacy `col`/`row` fields retain the old geometry; otherwise auto placement is used. Explicit `mode:"manual"` requires all cells.

In compact mode, every pipe is identified by its source tag and the figure shows a two-column flow-class/medium legend. Detailed endpoints and original evidence remain in `pipes.json`, `source_map.json` and `connection_table.json`. `print_review.json` reports physical font sizes at the requested width and unplaced pipe tags. It reports `needs review` when the diagram must be enlarged or repositioned; it does not certify visual clarity. Review actual PDF/PNG at that size, including near touches and crossing gaps. Automatic positioning may need a larger height to preserve readable type.

Optional part `symbol` may be `generic`, `tank`, `pump`, `sensor`, `junction`, `controller` or `heater`. A non-generic symbol requires its declared source term in part evidence (use `symbol_source_term` and `symbol_evidence` for another language). These are editable descriptive icons, not certified P&ID symbols or a substitute for a supplied engineering symbol library. Where the source does not establish the type, use generic. Prose-only socket sources retain an explicit `needs source review` status rather than claiming a table comparison.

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
### Correct a connection in an existing apparatus drawing

For a documented backwards signal or material arrow, first locate the printed port names, their SVG ids and the shaft id in the actual drawing. Confirm from the material which port sends and which receives. A `line` or `polyline` with one explicit, auto-oriented terminal marker can be corrected in place. This preserves all intervening bends. The helper checks that the two specified port centers coincide with the opposite old shaft ends in the same coordinate frame. The following operation is an interface example only.

```json
{"operations":[{"id":"signal-lead","op":"reverse_connection","new_from_port":"reference-out","new_to_port":"meter-in","evidence":{"file":"instrument.txt","line":2,"quote":"The reference output feeds the meter input."}}]}
```

```sh
python3 /skills/weekly-skill/svg_edit.py --source /input/apparatus.svg --changes /app/work/changes.json --case-root /input --out /app/work/revised.svg --audit /app/work/edits.json
python3 /skills/weekly-skill/run.py --case /input/case.json --edited-svg /app/work/revised.svg --audit /app/work/edits.json --dpi 300 --out /app/output
```

The output includes the original and revised SHA-256 hashes, source-checked quotation, original/revised coordinates and a reversible structural check in `edit_audit.json`. Confirm that the physical names and the quote support the changed arrow. For freehand curves, CSS-defined markers, unnamed ports, transformed coordinate frames that differ, or a separate triangle drawn by hand, use the native SVG editor and record the exact edited IDs and a before/after audit. The helper rejects ambiguous geometry.

### Preserve arrowheads in exports

The editable output retains its markers. An SVG containing markers is exported with CairoSVG or a locally installed Chromium-family browser, then the PDF is rasterized with PyMuPDF when available. A browser export requires PyMuPDF. The CairoSVG/Pillow fallback renders both formats independently. Physical print dimensions and actual output paths are recorded. External images or CSS encountered on this export path must be embedded in a derivative copy with source attribution. Compare the source and export at the arrow tip and verify the receiving port, each return loop and each line style. A correct-looking shaft alone does not establish flow direction.

### General runtime
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
