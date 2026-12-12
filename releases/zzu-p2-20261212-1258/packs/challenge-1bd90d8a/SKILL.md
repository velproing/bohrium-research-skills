---
name: source-bound-chart
description: Create or edit a scientifically faithful editable source_value_chart using original source materials, data and requested export constraints.
---

## Workflow
1. Read /input/case.json, /input/task.md and every actual relevant attachment. Inspect PDF pages or native editable assets; do not infer contents from filenames. Check environment/resources.yaml for available tools. Work under /app/work; save deliverables under /app/output.
2. Save /app/output/result.json early with the actual case_id and all output_contract fields. Separate input parsing from task completion. Fill contract fields with actual valid values; never copy schema descriptions as answers.
3. Build a source ledger with exact file, page/table/sheet/row/column and quote or value for each entity, relation, visual mark, label, unit and quantitative statement. Record ambiguity rather than inventing facts. Read actual source tables; map every mark to table, sheet, row, column and value. Check units, axes, legend, error type, significance and sample sizes; never infer statistics.
4. Inspect existing source files before editing; preserve originals, unrelated layers, labels and geometry. Produce a change log with before/after and source. For a new drawing, make a semantic layout plan. Separate visual appearance from evidence. Do not misstate correlation as causation.
5. Produce an editable SVG (text as text, named elements and layers) or the requested native format. Make a real rendered PDF and PNG preview. Read EXAMPLE.md and use `python /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output` with a NEW output directory. For charts, prefer `kind: source_chart`: reads original CSV/TSV/XLSX, supports 1–8 line/scatter/grouped-bar series, log axes, given error bounds or magnitudes, explicit missing gaps, sample-size source fields and source-to-mark IDs. It checks exact units without implicit conversions. A source quote verifies location, not scientific interpretation. The older single-series route remains available. Use native custom code for unsupported chart types, multi-panel composition, existing Office sources or journal rules; preserve provenance and the same inspection requirements.
6. Independently inspect rendered output for truncation, overlap, direction, sequence, units, fonts, and requested size/resolution. Verify a sample of marks against source by re-reading it; compare actual and requested export formats. Do not call nonexistent tools or claim checks that were not performed.
7. Finish result.json according to the actual output_contract with output paths, source/evidence mapping, version/change records, verification, uncertainty and honest status. A helper-generated result is deliberately incomplete: update only after genuine review and fulfillment of all requirements. If data, software, or a format is unavailable, preserve partial work and report the specific missing information.

## Chart-specific deliverables
- Determine whether one column represents each series (wide) or rows share a value column and carry a group name (long). For long tables set `source.group_column` and every `series[].group` to exact source strings. Keep source order and account for every group. Distinguish unreported combinations from explicit missing cells. Never pool replicates or impute unrecorded values.
- For grouped bars, compare every exported category label with the source. Check zero baseline, negative values, edge widths and uncertainty direction. Use the full names even when they need angled ticks. Verify that mixed uncertainty types and sample sizes are associated with the correct legend entries. If the target size cannot fit the labels, propose separate panels or a larger export when the task permits it.
- Inspect the saved SVG check in `annotation_check.json`. Look up a physical row and column in `source_row_column_to_marks`, open the named SVG object and follow its `data_map.json` record back to the original digits. Confirm meaning using the actual definitions. The numeric check covers mark positions, bar extents and error stems, and cannot establish correct study design or rule out a legend overlapping the data.
- Write data_map.json mapping each visible mark to the exact source file, sheet, row, field and unrounded value. Include transformations and formulae for any derived values.
- Write annotation_check.json with individually evidenced pass/fail/not-applicable checks for axes and units, tick scale, legend, error-bar meaning, significance and sample size; never guess missing labels or statistics.

## Editing an existing SVG
- For a source_chart-generated figure title, use chart_edit.py as documented in EXAMPLE.md. Its original-data hashes, unchanged-scientific-DOM check and native export prevent an arbitrary SVG converter from silently changing fonts. Other scientific changes need explicit provenance and a reviewed native workflow.
- For narrowly scoped label or style edits, prepare JSON operations with exact element IDs, old values, new values and source evidence locators, then run `python /skills/weekly-skill/svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json`. See EXAMPLE.md. The tool rejects missing IDs, mismatched old values and unsupported operations; it never overwrites the source. It checks that restoring changed nodes reproduces the original DOM and records source/output hashes. Evidence locators and scientific meaning remain the agent's responsibility.
- Render the edited file and inspect pixels; use a different method for unsupported edits, complex text nodes, or a non-SVG source. Record unverified requirements honestly.

## Validation and failure handling
- Scientific judgment, source mapping, relationship direction and consistency are mandatory, not established by a successful export.
- Keep labels and source values faithful; record units, changes, inferred choices and contradictions.
- Record font availability or substitution and export failures. Never claim font embedding, clipping, resolution or color-space compliance without checking.
- Reopen the editable source and inspect real previews; confirm all output paths exist. Adjust overlaps or switch renderer rather than ship an unreadable image.
- Do not make up unavailable source data, formal cases, claims, results or benchmark improvements. Mark blocked/incomplete when required material or export is missing.
- Budget: 900 seconds and 64 model calls per case. Save work incrementally.

## Dependencies, reuse and limitations
- Python 3.10+ for the scripts; the local development check used Python 3.12. Core advanced rendering needs Matplotlib and Pillow; XLSX additionally needs openpyxl, PDF evidence additionally needs pypdf. Inspect the supplied environment before installing anything. Reuse installed compatible packages where possible; requirements.txt gives supported major ranges. Local checks used Matplotlib 3.11.2, Pillow 13.0.0, openpyxl 3.1.5 and pypdf 6.21.4. These are recorded test versions, not claims about the platform environment.
- Text-mode vector SVG, named plotted marks and raw row values are reusable resources. No downloaded artwork, private fonts or author-specific paths are required. Use source-appropriate installed fonts; record their actual names.
- Boxes/violins, heatmaps, multi-panel design, significance inference and arbitrary existing-chart editing are outside this helper's scope. Use appropriate native plotting/code when demanded by the real case. No source omission is acceptable merely because the helper is narrow.
- A structural contract check cannot establish a correct scientific chart. Re-read original rows, uncertainty definitions, requested comparisons and output constraints; inspect the actual exported pages. Only then fill the original output_contract and set an honest final status.
- The exact public version for this package is identified in GITHUB_URL.txt and PUBLICATION.md. Verify anonymous access and matching file hashes before formal submission; never use an older release link for changed files.

## 本次公开作品

[第 2 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/packs/challenge-1bd90d8a) · [可编辑示例及验证材料](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/examples/challenge-1bd90d8a)
