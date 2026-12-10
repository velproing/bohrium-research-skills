# Source-bound schematic interface

The example is synthetic and demonstrates an interface, not a contest answer.

```sh
python3 demo.py /tmp/schematic-demo
python3 run.py --case /tmp/schematic-demo/case.json --spec /tmp/schematic-demo/spec.json --out /tmp/schematic-demo/output --dpi 200
```

Use a new, empty output directory. Earlier artifacts are never removed or overwritten automatically. The result starts as `incomplete`: source interpretation, actual preview inspection and all case-specific output fields still need review. `runtime_contract.py` checks supported structural rules; it does not certify scientific correctness.

`kind` is `editable_relationship_schematic` (also accepts legacy `diagram`). `nodes` contain unique ASCII IDs, display labels and evidence. `edges` contain unique IDs, `from`, `to`, a semantic `type`, and evidence. Every endpoint must exist. Evidence is `{ "file": "materials.txt", "line": 3, "quote": "Sensor sends a directed flow to Recorder." }`; PDF evidence uses a 1-based `page`. Read the actual page and surrounding context before selecting a quote. A quoted source at a valid location is not proof that the assigned relation is correct.

Optional `groups` contain IDs, labels and evidence; node `group` fields refer to these IDs. Only one grouping level is automated. Do not flatten nested compartments if it changes meaning; customize the native source instead. `width_mm` sets printed width (25–500); optional `canvas_height` is a minimum height in SVG units. Thirty nodes is the mechanical maximum, not a readability guarantee. Labels wrap to at most three lines; inspect their actual target-size rendering.

Relation grammar: `activate` is a directed solid arrow; `inhibit` terminates at a bar; `bind` is an undirected dashed association; `transport` is a dashed directed arrow; `flow` is a directed solid arrow. Legends enumerate exactly the used types. Other mechanisms, modification sites, uncertainty and reversible reactions need an explicitly defined graphic grammar. Do not silently map them to a different relation. Export terminals and dashes are explicit vector primitives, so the new drawing does not depend on SVG marker support. Ports are separated, headings are protected routing obstacles, and proper nonjunction crossings have gaps. Review `source_review.json` for crossings and any remaining shared shafts; dense layouts still require visual correction.

Outputs include editable `figure.svg`, actual `figure.pdf`/`figure.png`, source mapping, source file hashes, relation semantics and honest checks in `result.json`. The helper leaves text editable and keeps background, connections, objects, annotations and legend in named layers. Exact journal constraints such as CMYK, embedded fonts, TIFF/EPS, native PPTX or specified stroke widths require actual checks and appropriate installed tools; PNG/PDF success does not establish them.

## Preserve an existing drawing

Read the original SVG and choose the actual target IDs. A change file contains `operations`, for example:

```json
{"operations":[{"id":"caption","op":"text","old":"Observed","new":"Measured","evidence":{"file":"changes.txt","line":1,"quote":"Replace Observed with Measured in the caption."}}]}
```

```sh
python3 svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json --case-root /input
python3 run.py --case /input/case.json --edited-svg edited.svg --audit edit_audit.json --out /app/output-next --dpi 300
```

The tool verifies exact old text/attributes, source quotes and IDs, then restores edits in a clone and compares the complete DOM. It records source/output hashes and never overwrites the source. Nested text, arbitrary geometry transforms or unsupported native formats need another source-preserving editor. `reverse_connection` is limited to one marker-ended line/polyline with known actual port-circle IDs; supply `new_from_port` and `new_to_port`. Recheck direction in the exported preview. Reversibility is not a scientific correctness test.

## Dependencies and bounds

Python 3.10+. The new geometry and audit routines use the standard library. Real export uses PyMuPDF (locally checked with 1.28.2). Imported SVG markers require CairoSVG or the supplied `marker_export.py` Chromium fallback; see available tools and fonts in `environment/resources.yaml`. For a fresh permitted environment: `python3 -m pip install PyMuPDF==1.28.2 Pillow`. Do not assume fonts or install tools without checking the environment.

The original `kind=bar` helper remains for compatibility with small nonnegative CSV charts; it does not gain the new diagram source checks. Verify units and data provenance manually or use a case-appropriate renderer. Source statements, scientific inference and final output-contract completion remain the calling Agent's responsibilities.
