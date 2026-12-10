# Assemble and revise complete academic decks

The agent reads the source and decides the story. These commands execute that plan using actual template layouts and native objects. They do not infer conclusions or certify that a paraphrase follows from its evidence. Keep scientific uncertainty in the displayed content and notes.

Requires the existing dependencies plus `openpyxl` for checking chart workbooks. Inspect the actual template first. Choose its real layout, title placeholder and content placeholder indices. Components occupy the content placeholder; shared template masters and layouts are preserved. Explicit body font sizes are whole or half points, at least 16 pt. Inspect the rendered title, body, tables, charts and template footers before accepting the result.

```sh
python3 run.py --case /input/case.json --out /app/work/template-index --inspect-template /input/template.pptx
python3 run.py --case /input/case.json --out /app/output --template /input/template.pptx --story /app/work/story.json
```

The story contains `requirements` with `slide_count`, `seconds`, `audience` and `evidence` identifying the original workorder. The helper checks plan consistency; the agent must verify that these declared requirements faithfully reflect the workorder. The `pages` array must cover the whole requested deck. Every page needs actual `layout_index`, `title_slot`, `content_slot`, `title`, `role`, `claim`, integer `seconds`, `notes` and source `evidence` in the existing file/quote/page-or-line format. Claims and notes may be careful paraphrases. Source quotations are stored separately and verified at their locations.

Available compositions:

- `result`: `exhibit` on the left, with `interpretation` and `limitation` on the right. The exhibit is a chart, table or picture component.
- `comparison`: exactly two `panels`, using equivalent scale/units where comparison requires it.
- `method`: two to five editable `steps`, followed by `scope`. Arrows connect the steps in declared order.
- `summary`: `finding` and `boundary` in two regions. Override this with free composition if those headings do not suit the audience.
- `free`: `components`, each with `box:[x,y,w,h]` as fractions of the template content area. Component rectangles must fit and must not overlap. Use a single component for an intentionally composite image.

Components accept `type:"text"`, `"steps"`, `"chart"`, `"table"`, or `"picture"`; optional `heading` stays above the component. Pictures use an actual `file` under the case directory and retain aspect ratio. Text uses `text`. Chart and table data use exact CSV/TSV header names:

```json
{
  "type":"chart",
  "heading":"Response (mV)",
  "chart_type":"column",
  "axis_title":"Response (mV)",
  "number_format":"0.00",
  "data":{
    "file":"measurements.csv",
    "category":"Condition",
    "columns":["Response (mV)"],
    "rows":[1,2,3]
  }
}
```

This is an interface example, not a formal answer. Row numbers identify one-based data records after the header, including quoted multiline CSV records correctly. Omit `rows` to use all records. Duplicate labels/headers, missing values, nonnumeric readings, mismatched units or mixed physical units on one value axis require an explicit source decision; no aggregation, imputation or significance calculation is silently performed. Supported charts are native clustered columns and lines with markers. Bars include a zero baseline when all data are nonnegative. Tables preserve source numeric strings, while native charts store numeric values and use the requested number format. Do not use a category line chart to imply proportional spacing on an irregular numeric x axis. For scatter plots, uncertainty bands, missing-value breaks, linked workbook formulas or a different chart type, use an appropriate native chart method and document it.

The saved chart cache and embedded workbook are read back against the exact selected source rows. Final `--review` repeats native data and source-file hash checks. Actual PDF appearance, label-to-point correspondence and scientific interpretation remain review obligations. `layout_used.json` records each component and source binding; `story_audit.json` records the time/page declaration and checks. A successful assembly stays incomplete until the normal final review.

## Insert, remove or reorder pages without rebuilding untouched slides

Use `--revision` for existing text/table corrections. When the workorder permits adding/removing pages, use `--sequence` in a fresh output directory, after any separately validated content correction:

```sh
python3 run.py --case /input/case.json --out /app/output --edit-deck /input/starting.pptx --sequence /app/work/sequence.json
```

The sequence plan requires `base_sha256` of the actual starting deck, `workorder_evidence`, `requirements:{"slide_count":6,"seconds":300}` and a `sequence` array. To retain a page, use `{"original_page":1,"role":"cover","claim":"...","seconds":30,"evidence":[...]}`. To insert one, use `{"new_page":{...a complete story page...},"seconds":50}`. Its page `seconds` must match the sequence entry. Original page numbers always refer to the source deck. Do not repeat an original page. Every omitted page must have a corresponding `deletions` record with `original_page` and an explicit `reason`.

New pages inherit the starting deck's actual layouts. The command adds their native dependency parts and changes only the presentation list, its relationships and content type declarations. It checks that every original slide/resource part remains byte-identical, including retained charts and notes. Omitted slide parts intentionally remain archived inside the package for audit and are absent from the visible slide sequence. This is not a secure content-removal operation. Deletion is rejected if the source contains custom shows, internal slide relationships or presentation navigation actions; those need a native navigation-aware edit. Review printed page numbers and agendas after sequence changes. External workbook dependencies and mismatched master resources are rejected. `sequence_audit.json` binds the output hash, page changes and source evidence. The agent must decide whether the cited instruction really permits the changes; locating its words alone does not prove authorization.

Use the existing review command only after exporting the actual resulting PPTX and inspecting every page. The finalizer checks its output hash, notes, sources, final order and visible anchors. All original output contract fields must still be supplied. No helper result should be presented as an official benchmark score or an independently measured Agent gain.
