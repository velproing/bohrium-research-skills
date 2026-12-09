# Minimal example (illustrative only, not an official test case)

Create `case.json` containing `{ "case_id": "demo", "output_contract": {} }`.
Create `spec.json` containing:
```json
{"kind":"diagram","nodes":[{"id":"a","label":"A","source":"example.txt:1","evidence":"A activates B"},{"id":"b","label":"B","source":"example.txt:1","evidence":"A activates B"}],"edges":[{"from":"a","to":"b","type":"activate","source":"example.txt:1","evidence":"A activates B"}]}
```
Run `python run.py --case case.json --spec spec.json --out out`. `out/figure.svg`, `data_map.json` and an honest incomplete `result.json` are expected. PDF/PNG require CairoSVG and its native libraries, or PyMuPDF; if unavailable, result reports the limitation. For a simple positive bar chart use `{"kind":"bar","csv":"data.csv","label_column":"category","value_column":"value","y_label":"Value (unit)"}`. The CSV path must exist and rows must contain the specified columns. Other charts, negative values, complex diagrams, and edit-preserving operations require a different implementation. This helper does not perform scientific extraction, verify source quotes, handle rich text, prevent overlaps, satisfy arbitrary output contracts; the agent must do those tasks and review the result.

Example edit request (synthetic): `{"operations":[{"id":"label-a","op":"text","old":"A","new":"B","evidence":"source.txt:1"}]}`. An attribute edit uses `"op":"attribute","attribute":"fill","old":"red","new":"blue"`. The exact old value is mandatory; absent attributes use JSON null. Run `python svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json`. The output and audit paths must differ from the original and the request. Scientific evidence and output rendering must be checked separately.
