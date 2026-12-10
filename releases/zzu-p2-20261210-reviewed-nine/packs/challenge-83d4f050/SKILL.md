---
name: biological-mechanism-pathway
description: Create or edit an evidence-linked biological mechanism and pathway diagram from supplied sources and deliver editable SVG, actual PDF and PNG, source maps, and a case-specific result.
---

## Workflow

Read the entire cited sentence before deciding a relation. Direct statements with named conjunctions and the adverbs "directly" or "specifically" can use the restricted grammar. For a clearly asserted complex sentence that this grammar cannot parse, use the `semantic_review` record in EXAMPLE.md: actual source hash, exact endpoint/predicate positions, voice, polarity, certainty, source condition and interpretation reason. This route records an Agent judgement; it is not an automatic scientific validation. It cannot override a question, a recognized reversal, a changed source, or a negated/hypothetical statement. Resolve pronouns and conflicting passages from original context before making native edits.

For complex pathways, read `layout_review.json` and inspect the real image. Routing accounts for previously placed edges, reserves an outer lane for explicitly flagged feedback, and marks proper crossings without connections. Long rank chains wrap into rows within the original compartment. `layout.max_columns` defaults to 3; use 2–6 only when the target print size remains readable. Inspect the reported actual print-size font estimates, feedback endpoint, all branch arrowheads, conditions and any unplaced label. The automatic layout is a heuristic; split a dense figure into source-faithful panels or edit the native SVG when required by the workorder.

For the same measured label drawn in more than one compartment, set the observation's `zone_column` when the table uses a custom heading. Check `source_zone`, data row and node in measurements.json. Inspect relation_review.json for questions and conditional or unresolved statements before interpreting directional arrows.

For quantitative node annotations, use the optional CSV/TSV `measurements` model in EXAMPLE.md. Check each displayed condition, numeric precision and unit against the exact identified source row. Preserve missing markers and use the source's definitions.

If the supplied materials do not establish the proposed edge's type or direction, include `withhold_reason` with the relevant source passage. The figure omits the arrow and saves the located evidence in `relation_review.json`. Verify the meaning of each remaining arrow against its source; locating a quotation does not establish its interpretation.
1. Open `/input/case.json`, `/input/task.md`, all referenced attachments, and `artifacts/figure-workorder.json` if present. Read actual source pages/tables and review original figures. Match the audience, size, DPI, language, requested edits and output_contract. Work in /app/work and save actual final files under /app/output.
2. Identify originals, changes requested, locators, contradictions and missing material. Write case_id, input status and an incomplete result before interpretation; then update it incrementally. Do not use a demonstration as case input.
3. Lay out documented compartments, distinguish genes, proteins and complexes, and generate the relation legend from the exact drawing styles. Record gene vs protein identity, aliases and named compartments from the actual source. Check direction against the verb, distinguish spatial movement from modification, place a membrane-associated item only in the documented band, and trace each cross-band connection to the source.
4. For a new drawing, create a normalized spec in /app/work by following EXAMPLE.md and demo.py. Match exact source passages to text lines or PDF pages. Pass the original directory containing the actual sources as the input case directory. Run `python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300` using the required resolution. A matching source-derived model embedded in a workorder may be used directly.
5. For edits, inspect labeled elements and choose precise targets in the supplied editable source. Use `svg_edit.py` on a copy with exact old/new values, review the audit, then use run.py with --edited-svg and --audit to render the edited source. Preserve untouched layers, names, styles and geometry. Reconstructing a supplied diagram wholesale can destroy edit history.
6. If a source format or graphical requirement is outside the helper's scope, inspect the native file and use appropriate installed tools to satisfy the actual workorder. Match numbers to original values and units. For realistic images and PDF figures, crop or reference the original, keeping page and panel locators. Do not fabricate a diagram to cover unavailable input.
7. Inspect the real exported PNG and PDF. Compare critical branches, labels, legends, fonts, alignment, overlap, margins, source fidelity, contrast and print dimensions. Run the reproducibility/edit check on a copy. Fix errors before marking the case complete. Persist actual files at contract-specified names.
8. Finalize result.json with the exact types and all fields from the original output_contract; the helper provides candidate paths and checks, plus an incomplete review state. Link editable sources, actual exports, locators, source hashes/versions when available, changes, limitations and missing information. Mark complete only after all mandatory requirements are genuinely fulfilled.

## Failure handling and budget
- Unavailable text extraction, missing pages, contradictory relationships or ambiguous units need an explicit exception and source location. A verified quote verifies the locator; review its scientific interpretation independently.
- A missing renderer or unreadable projection leaves the case incomplete. Explicitly distinguish an actual render from checking that a file exists.
- Allow up to 900 seconds and 64 model calls per case. Save early and use the remaining budget to inspect, fix and rerender.

Read RUNTIME.md for supported dynamic contract forms, safe fresh build directories, review continuation, and final-version public-link requirements.

## 本版本公开作品

[本题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261210-reviewed-nine/releases/zzu-p2-20261210-reviewed-nine/packs/challenge-83d4f050)。版本目录、验证范围和发布说明见 PUBLICATION.md；官方提交和得分以平台回执为准。
