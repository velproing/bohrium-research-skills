# Correct a native chart while retaining the complete deck

Use `run.py --inventory` to find original page, chart shape ID, categories, series and cached values. This extends the same `--revision` interface used for text, notes and table cells; the plan has `base_sha256`, all original page evidence/roles/times, and an `edits` list.

A synthetic interface example (replace every value with actual inventory/source):

```json
{
  "page": 3,
  "target": "chart_data",
  "shape_id": 4,
  "reason": "Apply corrected source readings while retaining groups and units.",
  "expected": {"categories":["Low","Medium","High"],"series":["Response (mV)"],"values":[[8.4,12.6,16.8]]},
  "data": {"file":"observations.csv","category":"Condition","columns":["Response (mV)"]}
}
```

The helper reads actual CSV/TSV and updates both chart cache and embedded workbook. Categories and series must match the inventoried version; units must match the value-axis title (or explicit `axis_unit` if no title). It reopens the saved package and checks cache/workbook against source. `diff.json` records changed parts and verifies every unrelated part byte-for-byte. Before delivery, repeat chart_revision.verify_saved against diff.json edits and inspect the actual rendered chart.

Update any dependent table cells, captions, quantitative takeaway and notes in the same revision. The helper cannot infer those semantic dependencies and never silently rewrites them. Inspect the actual rendered chart: label precision, colors, scale bounds and axes may need a separate native edit after a substantial range change.

Scope: one ordinary category-chart plot, unchanged categories/series, uniquely owned embedded XLSX. Combination/scatter/bubble charts, shared/external workbooks, fixed custom data labels and custom error bars need coordinated native editing. Ordinary slide inventory remains available for unsupported charts. A rejected helper operation does not mean the whole task is impossible; preserve the draft and use native tools.

```sh
python3 /skills/weekly-skill/run.py --case /input/case.json --out /app/output --edit-deck /input/starting.pptx --revision /app/work/revision.json
```

This is interface documentation, not a prepared answer. Local acceptance uses the historical 73.6667-point package as its origin and compares the same six-page source correction with an explicit native-edit control. It establishes an operation and preservation behavior, not a no-Skill Agent study or official score.
