---
name: source-bound-schematic
description: Generate or revise editable scientific schematics, mechanism and process figures from primary materials. Map relations and data to grouped SVG, preserve original layers during edits, and verify PDF and PNG exports.
---

## Workflow
1. Read /input/case.json, /input/task.md and every actual relevant attachment. Inspect PDF pages or native editable assets; do not infer contents from filenames. Check environment/resources.yaml for available tools. Work under /app/work; save deliverables under /app/output.
2. Save /app/output/result.json early with the actual case_id and all output_contract fields. Separate input parsing from task completion. Fill contract fields with actual valid values; never copy schema descriptions as answers.
3. Build a source ledger with exact file, page/table/sheet/row/column and quote or value for each entity, relation, visual mark, label, unit and quantitative statement. For a mechanism read the primary paper, corresponding panel, legend and methods together. Resolve aliases locally. Split coordinated clauses, reverse passive constructions carefully, retain compartment, state, negation, dose, thresholds and organism. Check each predicate against the ledger in both directions for omissions and unsupported arrows. Keep observations, hypotheses and established causal links distinct. Report conflicts and identify any unresolved link explicitly.
4. Inspect existing source files before editing; preserve originals, unrelated layers, labels and geometry. Produce a change log with before/after and source. For a new drawing, make a semantic layout plan. Separate visual appearance from evidence. Do not misstate correlation as causation.
5. Produce editable SVG or the requested native format. Keep text selectable. For a new relationship schematic see EXAMPLE.md, then run `python /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300` using the requested resolution. Use explicit groups for containment and the keyed table join for measured values. Preserve conditional language in captions. For nested compartments, multi-panel illustrations, uncertain semantics or specialised charts, write case-specific rendering code in /app/work. Preserve native chart data and axes. Deliver the requested exports plus real PDF/PNG proofs.
6. Independently inspect rendered output for truncation, overlap, direction, sequence, units, fonts, and requested size/resolution. Verify a sample of marks against source by re-reading it; compare actual and requested export formats. Do not call nonexistent tools or claim checks that were not performed.
7. Finish result.json according to the actual output_contract with output paths, source/evidence mapping, version/change records, verification, uncertainty and honest status. Reconcile the helper draft against each required field and its type, replace placeholders with verified content, and update status after genuine review. Preserve the actual spec or change request for repeatability. If data, software, or a format is unavailable, preserve partial work and report the specific missing information.

## Task-specific deliverables
- Create entities.json and relations.json with source locations and evidence; validate each edge endpoint and direction. Choose edge shapes that distinguish activation, inhibition, binding, modification, containment and sequence; do not invent missing semantics.
- Preserve original editable layers for edit requests; map every changed element to its requested revision and source. Independently check editable text and grouped element IDs.

## Editing an existing SVG
- For narrowly scoped label or style edits, prepare JSON operations with exact element IDs, old values, new values and source evidence locators, then run `python /skills/weekly-skill/svg_edit.py --source original.svg --changes changes.json --out edited.svg --audit edit_audit.json`. See EXAMPLE.md. The tool rejects missing IDs, mismatched old values and unsupported operations; it never overwrites the source. It checks that restoring changed nodes reproduces the original DOM and records source/output hashes. Evidence locators and scientific meaning remain the agent's responsibility.
- Export with `run.py --case /input/case.json --edited-svg edited.svg --audit edit_audit.json --out /app/output`. Render the original at identical size, compare pixels outside the requested edit bounds, and reopen the edited SVG. Include inherited provenance and audit fields. For complex text or non-SVG files use native editing and inspect equivalent changes.

## Validation and failure handling
- Scientific judgment, source mapping, relationship direction and consistency are mandatory, not established by a successful export.
- Keep labels and source values faithful; record units, changes, inferred choices and contradictions.
- Inspect export_checks.json and reopen the actual files. Match PDF dimensions, smallest font and line widths, embedded fonts, and PNG pixel dimensions to the brief (pixels = mm × dpi / 25.4, allowing rounding). Check glyphs, linked resources, colour profile and journal-specific constraints separately. Inspect source_review.json for shared paths and unresolved evidence. Reorder nodes, change ports or draw manually where paths collide. Log every unresolved requirement.
- Reopen the editable source and inspect real previews; confirm all output paths exist. Adjust overlaps or switch renderer rather than ship an unreadable image.
- Do not make up unavailable source data, formal cases, claims, results or benchmark improvements. Mark blocked/incomplete when required material or export is missing.
- Budget: 900 seconds and 64 model calls per case. Save work incrementally.

## 本次公开作品

[第 1 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/packs/challenge-98e5a474) · [可编辑示例及验证材料](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/examples/challenge-98e5a474)
