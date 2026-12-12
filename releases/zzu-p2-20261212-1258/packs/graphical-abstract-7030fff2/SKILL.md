---
name: graphical-abstract
description: Create or edit an evidence-linked editable graphical abstract from supplied sources and deliver editable SVG, actual PDF and PNG, source maps, and a case-specific result.
---

## Workflow
1. Open `/input/case.json`, `/input/task.md`, all referenced attachments, and `artifacts/figure-workorder.json` if present. Read actual source pages/tables and review original figures. Match the audience, size, DPI, language, requested edits and output_contract. Work in /app/work and save actual final files under /app/output.
2. Identify originals, changes requested, locators, contradictions and missing material. Write case_id, input status and an incomplete result before interpretation; then update it incrementally. Do not use a demonstration as case input.
3. Compose a question, method, primary result and bounded conclusion. Keep the population, comparator, timing, sample unit and measurement conditions visible when relevant. Distinguish an observed difference from a mechanism. Preserve uncertainty even when an estimate looks decisive. For an ordered protocol use the method panel's `steps` with evidence for each arrow. For comparable CSV or TSV observations use `magnitude` with explicit units, source labels and optional `interval`. These fields drive the visual method route and signed plot. Read [EXAMPLE.md](EXAMPLE.md) before preparing the spec.
4. For a new drawing, create a normalized spec in /app/work by following EXAMPLE.md and demo.py. Match exact source passages to text lines or PDF pages. Pass the original directory containing the actual sources as the input case directory. Run `python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300` using the required resolution. A matching source-derived model embedded in a workorder may be used directly.
5. For edits, inspect labeled elements and choose precise targets in the supplied editable source. Use `svg_edit.py` on a copy with exact old/new values, review the audit, then use run.py with --edited-svg and --audit to render the edited source. Preserve untouched layers, names, styles and geometry. Reconstructing a supplied diagram wholesale can destroy edit history.
6. If a source format or graphical requirement is outside the helper's scope, inspect the native file and use appropriate installed tools to satisfy the actual workorder. Match numbers to original values and units. For realistic images and PDF figures, crop or reference the original, keeping page and panel locators. Do not fabricate a diagram to cover unavailable input.
7. Inspect the actual PNG, PDF and grayscale preview. Check connector direction, zero, endpoints, legends, font substitution, margins and print dimensions. Compare the plotted position of one extreme and one near-zero value against the axis. Check whether the conclusion still holds across the displayed uncertainty. Confirm each scale bar against the actual calibration. Run the reproducibility/edit check on a copy. Fix errors before marking the case complete. Persist actual files at contract-specified names.
8. Finalize result.json with the exact types and all fields from the original output_contract; the helper provides candidate paths and checks, plus an incomplete review state. Link editable sources, actual exports, locators, source hashes/versions when available, changes, limitations and missing information. Mark complete only after all mandatory requirements are genuinely fulfilled.

## Choosing the representation
- Use the default layout for a single comparison or a qualitative finding. Keep one main claim per section. Optional panel items can carry a necessary qualifier. An ordered method route only conveys documented temporal order. List unordered groups separately. Do not draw arrows between groups just because they occur in adjacent rows.
- For compartment boundaries, spatial hierarchy or mechanism diagrams, use a dedicated editable inset or the original figure. Record each object's ID, position or parent, edge direction, meaning, and exact source. Use separate symbols for association, transfer, activation or inhibition as the source warrants. Keep an explicit key. If geometry is schematic, say so. A text list cannot substitute for a required spatial drawing.
- Use original estimates and reported bounds. Missing values stay missing. Separate dissimilar units, study arms, times, or denominators. Where a confidence interval, range or error is undefined, seek the method or caption and report the unresolved ambiguity. Never infer significance from visual overlap alone.
- Every exported SVG includes editable text and shapes in the default layout. It also carries the quoted passages and source locators used for provenance. Before external sharing, check permission to disclose those passages. In a runtime case only write outputs where requested.

## Failure handling and budget
- Unavailable text extraction, missing pages, contradictory relationships or ambiguous units need an explicit exception and source location. A verified quote verifies the locator; review its scientific interpretation independently.
- A missing renderer or unreadable projection leaves the case incomplete. Explicitly distinguish an actual render from checking that a file exists.
- Allow up to 900 seconds and 64 model calls per case. Save early and use the remaining budget to inspect, fix and rerender.

## 本次公开作品

[第 5 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/packs/graphical-abstract-7030fff2) · [可编辑示例及验证材料](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261212-1258/releases/zzu-p2-20261212-1258/examples/graphical-abstract-7030fff2)
