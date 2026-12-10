---
name: apparatus-and-technical-route
description: Create or edit an evidence-linked apparatus and technical route from supplied sources and deliver editable SVG, actual PDF and PNG, source maps, and a case-specific result.
---

## Workflow
1. Open `/input/case.json`, `/input/task.md`, all referenced attachments, and `artifacts/figure-workorder.json` if present. Read actual source pages/tables and review original figures. Match the audience, size, DPI, language, requested edits and output_contract. Work in /app/work and save actual final files under /app/output.
2. Identify originals, changes requested, locators, contradictions and missing material. Write case_id, input status and an incomplete result before interpretation; then update it incrementally. Do not use a demonstration as case input.
3. Separate physical connections from stage dependencies. Place components on a grid with documented side ports and identify each medium. For the numbered procedure, read the source for prerequisites, parallel work, join conditions, returns and exits. Supply `stage_links` with evidence for each declared connection as shown in EXAMPLE.md. Include `join: "all"` or `"any"` only when the source supports that rule. The graph and the method/output table share stage numbers. Stage numbering alone supplies no evidence for an arrow. Inspect both outputs at the requested print size; co-located physical links may be intentional.
4. For a new drawing, create a normalized spec in /app/work by following EXAMPLE.md and demo.py. Match exact source passages to text lines or PDF pages. Pass the original directory containing the actual sources as the input case directory. Run `python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300` using the required resolution. A matching source-derived model embedded in a workorder may be used directly.
5. For edits, inspect labeled elements and choose precise targets in the supplied editable source. Use `svg_edit.py` on a copy with exact old/new values, review the audit, then use run.py with --edited-svg and --audit to render the edited source. Preserve untouched layers, names, styles and geometry. Reconstructing a supplied diagram wholesale can destroy edit history.
6. If a source format or graphical requirement is outside the helper's scope, inspect the native file and use appropriate installed tools to satisfy the actual workorder. Match numbers to original values and units. For realistic images and PDF figures, crop or reference the original, keeping page and panel locators. Do not fabricate a diagram to cover unavailable input.
7. Inspect the real exported PNG and PDF. Compare critical branches, labels, legends, fonts, alignment, overlap, margins, source fidelity, contrast and print dimensions. Run the reproducibility/edit check on a copy. Fix errors before marking the case complete. Persist actual files at contract-specified names.
8. Finalize result.json with the exact types and all fields from the original output_contract; the helper provides candidate paths and checks, plus an incomplete review state. Link editable sources, actual exports, locators, source hashes/versions when available, changes, limitations and missing information. Mark complete only after all mandatory requirements are genuinely fulfilled.

## Failure handling and budget
- For each stage link, use the actual source clause and source-grounded stage names or aliases. An unambiguous reverse order blocks the render. Inspect gray connections marked for review in the diagram and in `stage_order_review.json`; a gray line has no directional terminal. Re-read the original paragraph or figure before making an editorial correction.
- Unavailable text extraction, missing pages, contradictory relationships or ambiguous units need an explicit exception and source location. A verified quote verifies the locator; review its scientific interpretation independently.
- A missing renderer or unreadable projection leaves the case incomplete. Explicitly distinguish an actual render from checking that a file exists.
- Allow up to 900 seconds and 64 model calls per case. Save early and use the remaining budget to inspect, fix and rerender.

[本次提交的 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/review-2026-12-10-r3/packs/challenge-9034312d)
