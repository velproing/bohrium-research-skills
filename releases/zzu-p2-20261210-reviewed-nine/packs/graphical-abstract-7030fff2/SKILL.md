---
name: graphical-abstract
description: Create or edit an evidence-linked editable graphical abstract from supplied sources and deliver editable SVG, actual PDF and PNG, source maps, and a case-specific result.
---

## Workflow

Inspect comparison_checks.json and the final PDF together. A direct comparison must agree with the two named categories, the sourced values and the complete cited statement. Address withheld or contradictory text before declaring the abstract complete.

For data-scaled marks, `magnitude.unit` is the source unit. The helper checks a CSV column header, an explicitly named CSV unit column, or a verified measurement declaration. Set `display_unit` only when the requested figure calls for conversion. Confirm both source and displayed quantities in `source_map.json` and in the rendered PDF.

1. Open `/input/case.json`, `/input/task.md`, all referenced attachments, and `artifacts/figure-workorder.json` if present. Read actual source pages/tables and review original figures. Match the audience, size, DPI, language, requested edits and output_contract. Work in /app/work and save actual final files under /app/output.
2. Identify originals, changes requested, locators, contradictions and missing material. Write case_id, input status and an incomplete result before interpretation; then update it incrementally. Do not use a demonstration as case input.
3. Compose four evidence-backed panels in reading order and encode quantitative results directly from original CSV records with a signed length axis and explicit units. Use one main claim per role. State the experimental condition in the source-backed claim. All compared marks must share a measured field and unit. Verify marks in the graded preview; choose an appropriate alternate representation for incomparable scales or nonnumeric outcomes.
   Keep study conditions and limitations on the page. A source's literal leading `At ...`, `Under ...` or `During ...` condition is retained with a verified direct comparison, including when the abbreviated workorder omitted it. A changed condition blocks export; complex prose stays pending review. Do not convert two observations into significance, causality or broad generalization.
4. For a new drawing, create a normalized spec in /app/work by following EXAMPLE.md and demo.py. Match exact source passages to text lines or PDF pages. Pass the original directory containing the actual sources as the input case directory. Run `python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300` using the required resolution. A matching source-derived model embedded in a workorder may be used directly.
5. For edits, inspect labeled elements and choose precise targets in the supplied editable source. Use `svg_edit.py` on a copy with exact old/new values, review the audit, then use run.py with --edited-svg and --audit to render the edited source. Preserve untouched layers, names, styles and geometry. Reconstructing a supplied diagram wholesale can destroy edit history.
6. If a source format or graphical requirement is outside the helper's scope, inspect the native file and use appropriate installed tools to satisfy the actual workorder. Match numbers to original values and units. For realistic images and PDF figures, crop or reference the original, keeping page and panel locators. Do not fabricate a diagram to cover unavailable input.
7. Inspect the real exported PNG and PDF. Compare critical branches, labels, legends, fonts, alignment, overlap, margins, source fidelity, contrast and print dimensions. Run the reproducibility/edit check on a copy. Fix errors before marking the case complete. Persist actual files at contract-specified names.
8. Finalize result.json with the exact types and all fields from the original output_contract; the helper provides candidate paths and checks, plus an incomplete review state. Link editable sources, actual exports, locators, source hashes/versions when available, changes, limitations and missing information. Mark complete only after all mandatory requirements are genuinely fulfilled.

## Failure handling and budget
- Unavailable text extraction, missing pages, contradictory relationships or ambiguous units need an explicit exception and source location. A verified quote verifies the locator; review its scientific interpretation independently.
- A missing renderer or unreadable projection leaves the case incomplete. Explicitly distinguish an actual render from checking that a file exists.
- Allow up to 900 seconds and 64 model calls per case. Save early and use the remaining budget to inspect, fix and rerender.

Use a new empty output directory for every build. The helper refuses to mix an earlier output with a new case. Supported output-contract structure is checked before success; missing or unsupported fields require an explicit repair. The incomplete state remains until actual scientific and visual review is finished.

## 本版本公开作品

[本题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261210-reviewed-nine/releases/zzu-p2-20261210-reviewed-nine/packs/graphical-abstract-7030fff2)。版本目录、验证范围和发布说明见 PUBLICATION.md；官方提交和得分以平台回执为准。
