---
name: apparatus-and-technical-route
description: Turn original research material into an editable apparatus or technical-route figure, or revise a supplied diagram while preserving its source. Deliver SVG and inspected PDF/PNG with source-linked components, directions, stages and units.
---

## Start with the actual workorder
Read `/input/case.json`, `task.md`, supplied originals and `environment/resources.yaml`. Inspect figures as well as extracted text. The actual material and requested change take precedence over the challenge label. Do not turn a biological diagram, data panel or an existing editable drawing into an invented plumbing system.

Choose the shortest applicable route:
- **Existing editable figure:** copy it and change only requested objects. `svg_edit.py` supports exact text/style edits and source-checked reversal of simple shafts. Keep untargeted geometry and relations. For unsupported grouped text, paths or native formats, edit the original with an installed appropriate tool and record changed IDs; a helper limitation does not mean the task is impossible.
- **New apparatus:** extract an inventory plus directed connections, their media, parameters/units and source locators. Draw only documented interfaces. Use named ports when source data supplies them; otherwise name schematic attachment points and state that their geometry is a drawing choice, not measured hardware geometry.
- **Technical route:** record source stage identifiers, methods, inputs/outputs and explicitly stated dependencies, branches, joins, return conditions and terminal states. When the source explicitly requires all prerequisites, set the destination step's `join: "all"`, cite `join_evidence`, and preserve any success condition in the literal `join_condition`; the figure must show it. Do not infer ALL from multiple arrows or add arrows solely because rows are numbered. A route-only task needs no apparatus components.
- **Another source-grounded diagram/data panel:** use `legacy.py` only within its documented small-diagram/bar limits or build a suitable editable drawing with installed tools. Preserve scientific relations, quantities, units and evidence; do not force the apparatus schema.

## Build and inspect
1. Work under `/app/work`; final actual artifacts belong under `/app/output`. Save a draft result with the true case_id early. Read the actual output_contract before choosing file names and field types.
2. Use the relevant schema and commands in EXAMPLE.md. A minimal source-derived apparatus/route spec has `kind`, `title`, `parts`, `pipes`, `steps`; examples are interface demonstrations, not formal case answers. Each component, connection and stage cites an original file plus line/page and quote. Keep a ledger of requested items, their source and their SVG ID so omissions remain visible. Quantitative annotations belong next to their component with the original value and unit.
3. For an original connection/socket CSV, read its actual rows and normalize the source-supported entries into parts/pipes. Do not manufacture tables merely to satisfy the helper. For prose, have the Agent interpret actual relation scope; quotation matching alone does not prove meaning. The supplied grid or simple default grid and full endpoint legend are drawing aids, not scientific inference.
4. Generate:
   `python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300`
   Use the requested resolution, physical width and a fresh directory. For an existing SVG use `--edited-svg` and `--audit` instead of `--spec`. Read result.json immediately, repair actionable errors and rerun into a fresh directory. If a specialized helper is unsuitable, retain the actual source and complete the drawing using a simpler supported route.
5. Inspect the actual PDF and PNG at intended print size. Compare every component, connection direction, return, condition, quantitative annotation, stage and output against the original. Check crossings versus junctions, overlapping text, title/legend clipping, readable fonts and Chinese glyphs. The source-order lexical check is only an advisory: an unrecognized phrase retains the Agent's declared arrow and is marked for review. Re-read the clause and correct any interpretation; do not silently replace a directed relation with an undirected line.
6. Demonstrate one requested edit on a copy and confirm that labels, connectors and unrelated layers remain independently editable. Record which source facts are unresolved. A blocked subproblem must not erase the usable deliverables for the rest of the workorder.
7. Populate every actual output_contract field and save the reviewed final files. `finalize.py --case /input/case.json --out /app/output --review /app/work/review.json` supports the common structural contract forms after explicit source and visual review (review format in EXAMPLE.md). Its check only binds the review to exact artifacts; it cannot certify scientific truth. For other contract shapes, construct the exact requested result separately and retain the same real artifact/source evidence.

## Runtime and delivery
Python 3.10+; geometry/editing use the standard library. PyMuPDF or CairoSVG/Pillow produce real exports; use installed resources first. The final review/finalize route requires both PyMuPDF (fitz) and Pillow even when a different exporter is used. Optional install: `python3 -m pip install PyMuPDF Pillow`. Marker-bearing SVG needs a marker-capable renderer; do not substitute a blank or shaft-only export. A missing tool is reported honestly with usable partial files.

Prioritize an end-to-end artifact within the 900-second / 64-model-request budget, then use remaining time to inspect and repair. Avoid spending the budget on additional ledgers that do not improve the requested figure. Do not claim official evaluation gains from local tests.

This exact release has a version-specific public URL in GITHUB_URL.txt and PUBLICATION.md. Historical links identify historical versions only.

## 本次公开作品

[第 4 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/packs/challenge-9034312d)。完整本地示例见 [本版本示例](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/examples/challenge-9034312d)；示例为合成资料验证，不是预制的正式评测答案。正式提交包与该公开目录逐文件一致。
