# Minimal example (illustrative only, not an official test case)

Create `case.json` containing `{ "case_id": "demo", "output_contract": {} }`.
Create `spec.json` containing:
```json
{"kind":"diagram","nodes":[{"id":"a","label":"A","source":"example.txt:1","evidence":"A activates B"},{"id":"b","label":"B","source":"example.txt:1","evidence":"A activates B"}],"edges":[{"from":"a","to":"b","type":"activate","source":"example.txt:1","evidence":"A activates B"}]}
```
Run `python run.py --case case.json --spec spec.json --out out`. `out/figure.svg`, `data_map.json`, `annotation_check.json` and an honest incomplete `result.json` are expected. PDF/PNG require CairoSVG and its native libraries, or PyMuPDF; if unavailable, result reports the limitation. For a simple bar chart use `{"kind":"bar","csv":"data.csv","label_column":"category","value_column":"value","x_label":"Category","y_label":"Value","y_unit":"mm"}`. The CSV path must exist and rows must contain the specified columns. Other charts, complex diagrams, and edit-preserving operations require a different implementation. This helper does not perform scientific extraction, verify source quotes, handle rich text, prevent overlaps, satisfy arbitrary output contracts; the agent must do those tasks and review the result.

For bar charts, set `x_label` and `y_label` from the task or source; optional `x_unit` and `y_unit` are included only if explicitly provided. The bar chart uses a zero baseline and ticks covering positive and negative values. For numeric x values, change `kind` to `line` or `scatter`; line input must be ordered by x and is not sorted silently. All annotations remain subject to source review. The helper cannot produce log axes, multiple series, error bars, legends, statistical annotations, or label-overlap checks.

Example edit request (synthetic): `{"operations":[{"id":"label-a","op":"text","old":"A","new":"B","evidence":"source.txt:1"}]}`. An attribute edit uses `"op":"attribute","attribute":"fill","old":"red","new":"blue"`. The exact old value is mandatory; absent attributes use JSON null. Run `python svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json`. The output and audit paths must differ from the original and the request. Scientific evidence and output rendering must be checked separately.
