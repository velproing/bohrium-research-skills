---
name: source-bound-chart
description: Create or edit a scientifically faithful editable source_value_chart using original source materials, data and requested export constraints.
---

## Workflow
1. Read /input/case.json, /input/task.md and every actual relevant attachment. Inspect PDF pages or native editable assets; do not infer contents from filenames. Check environment/resources.yaml for available tools. Work under /app/work; save deliverables under /app/output.
2. Save /app/output/result.json early with the actual case_id and all output_contract fields. Separate input parsing from task completion. Fill contract fields with actual valid values; never copy schema descriptions as answers.
3. Build a source ledger with exact file, page/table/sheet/row/column and quote or value for each entity, relation, visual mark, label, unit and quantitative statement. Record ambiguity rather than inventing facts. Read actual source tables; map every mark to table, sheet, row, column and value. Check units, axes, legend, error type, significance and sample sizes; never infer statistics.
4. Inspect existing source files before editing; preserve originals, unrelated layers, labels and geometry. Produce a change log with before/after and source. For a new drawing, make a semantic layout plan. Separate visual appearance from evidence. Do not misstate correlation as causation.
5. Produce an editable SVG (text as text, named elements and layers) or the requested native format. Make a real rendered PDF and PNG preview. Use tools available in the environment. For simple drawings an optional helper is supplied: read EXAMPLE.md then run python /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output. It supports single-series bar, line and scatter charts and simple diagrams. It is not a full scientific renderer; use custom code when its limits or the source require another technique.
6. Independently inspect rendered output for truncation, overlap, direction, sequence, units, fonts, and requested size/resolution. Verify a sample of marks against source by re-reading it; compare actual and requested export formats. Do not call nonexistent tools or claim checks that were not performed.
7. Finish result.json according to the actual output_contract with output paths, source/evidence mapping, version/change records, verification, uncertainty and honest status. A helper-generated result is deliberately incomplete: update only after genuine review and fulfillment of all requirements. If data, software, or a format is unavailable, preserve partial work and report the specific missing information.

## Chart-specific deliverables
- Write data_map.json mapping each visible mark to the exact source file, sheet, row, field and unrounded value. Include transformations and formulae for any derived values.
- Write annotation_check.json with individually evidenced pass/fail/not-applicable checks for axes and units, tick scale, legend, error-bar meaning, significance and sample size; never guess missing labels or statistics.

## Editing an existing SVG
- For narrowly scoped label or style edits, prepare JSON operations with exact element IDs, old values, new values and source evidence locators, then run `python /skills/weekly-skill/svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json`. See EXAMPLE.md. The tool rejects missing IDs, mismatched old values and unsupported operations; it never overwrites the source. It checks that restoring changed nodes reproduces the original DOM and records source/output hashes. Evidence locators and scientific meaning remain the agent's responsibility.
- Render the edited file and inspect pixels; use a different method for unsupported edits, complex text nodes, or a non-SVG source. Record unverified requirements honestly.

## Validation and failure handling
- Scientific judgment, source mapping, relationship direction and consistency are mandatory, not established by a successful export.
- Keep labels and source values faithful; record units, changes, inferred choices and contradictions.
- Record font availability or substitution and export failures. Never claim font embedding, clipping, resolution or color-space compliance without checking.
- Reopen the editable source and inspect real previews; confirm all output paths exist. Adjust overlaps or switch renderer rather than ship an unreadable image.
- Do not make up unavailable source data, formal cases, claims, results or benchmark improvements. Mark blocked/incomplete when required material or export is missing.
- Budget: 900 seconds and 64 model calls per case. Save work incrementally.
