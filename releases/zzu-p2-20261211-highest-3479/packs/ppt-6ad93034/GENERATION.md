# Native exhibits in the existing pages interface

Keep the baseline `--template TEMPLATE --pages pages.json` route. Every page carries role, claim, seconds, notes and source evidence in addition to real layout/placeholder indices. Optional `placeholder_boxes` maps a placeholder index to `[x,y,w,h]` in inches; use it only to reposition a body region for actual exhibits, retaining the supplied master. Inspect overlap and template footers in the rendered deck.

Each optional `exhibits` item accepts `type: chart` or `table`, `box_inches: [x,y,w,h]`, and `data: {file, category, columns, rows}`. Rows are optional one-based data-record numbers, not assumed labels. `file` is an original CSV/TSV under the case root. Charts accept `chart_type: column` or `line`, `axis_title`, and `number_format`. Match physical units exactly. `font` and `font_pt` specify legible exhibit typography compatible with the template.

Synthetic example:

```json
{"type":"chart","chart_type":"column","box_inches":[0.55,1.55,7.7,5.1],"axis_title":"Response (mV)","font":"Arial","font_pt":16,"number_format":"0.00","data":{"file":"observations.csv","category":"Condition","columns":["Response (mV)"]}}
```

Chart caches and embedded XLSX are read back against the source; tables retain literal source strings. Line charts are categorical: use an actual XY scatter chart for irregular numerical x spacing. Do not invent uncertainty/error bars or fill missing observations. The source reader rejects ambiguous headers/categories, nonfinite data and unit mismatches; use a deliberate scientifically justified transform or a cited original figure when required.

Plan every page from actual source material, preserve required content and provide a spoken explanation/transition. Choose native blocks/arrows or appropriate editable graphics when a method diagram adds value; this helper only covers data exhibits. The Agent can author those objects directly. Inspect all pages, export real PDF/PNG, check notes/time and complete the actual result contract after review. No predefined case answers are included.
