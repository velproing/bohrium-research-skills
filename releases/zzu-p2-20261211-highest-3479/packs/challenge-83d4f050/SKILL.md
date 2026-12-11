---
name: biological-mechanism-pathway
description: Build or edit source-grounded biological mechanism and pathway figures, preserving relation direction, compartments, source data and editable SVG with actual PDF/PNG exports.
---

## Complete the actual workorder

Read `/input/case.json`, `/input/task.md`, `environment/resources.yaml` and referenced source files. If present, read `artifacts/figure-workorder.json`. Original materials and the output contract control the result. Work in `/app/work`; deliver actual files under `/app/output`. These helpers support the task; they do not replace scientific interpretation or the requested native source format.

1. Identify the requested figure, source version, audience, physical size, edit instructions and output names. Read original paragraphs, captions, tables and panels. Build the complete entity/edge list before layout: distinguish source-supported genes/proteins/complexes; use type `unknown` when the material does not specify identity, never infer it merely from words such as ligand/receptor. Preserve aliases, compartments, direction, modification, transport, conditions and evidence strength. An entity observed in two compartments does not localize every reaction: record any chosen event placement in edge `layout_assumption`, which is shown in the figure and source map. A pathway with omitted required branches is incomplete even when all remaining arrows are correct.
2. **Existing editable figure:** preserve the supplied source and untouched objects. `svg_edit.py` applies exact ID-based changes with a reversible audit; `run.py --edited-svg ... --audit ...` exports it. Check changed and unchanged scientific content. Use the installed native editor when the format or requested edit is outside the helper's scope.
3. **New figure:** derive a normalized model using EXAMPLE.md and the illustrative schema in demo.py. Every entity, compartment and edge cites a real input file and page/line. Run:

   ```sh
   python3 /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output --dpi 300
   ```

   Use the required resolution and fresh output directory. The generator saves an honest partial result early. Actual SVG/PDF/PNG files must exist; software error messages are not exports.
4. Review `relations.json` and `relation_review.json` against the complete source. Direct clauses, named conjunctions and shared-subject predicates are supported; global experimental conditions are retained. Questions, negation, uncertain scope and unsupported relations remain explicit review items. A located quote is not proof of scientific entailment. Other source-located prose retains the baseline agent-interpretation route, is drawn with an explicit source-context review requirement, and needs no character-offset form. Inspect the original context or edit natively. Resolve every required missing relation; do not silently discard it to obtain a cleaner diagram. For data annotations, map the actual source cells and their units into native editable text; the baseline helper does not compute measurements.
5. Inspect the actual PNG and PDF at the requested size. Follow every branch and feedback terminal. Check compartment placement, modification captions, non-junction crossings, labels, legend, units, glyphs and readability. `layout_review.json` helps locate problems but does not replace inspection. Bands compact their occupied levels; optional `layout.align_global_ranks=true` retains shared horizontal levels. Feedback uses a full outer lane. Use source-faithful panels or edit the SVG if density still defeats the layout.
6. Demonstrate editability on a copy by changing one requested label and rerendering. Populate every original output-contract field with actual results, source locations, changes and uncertainty. To finalize supported normalized output, run `finalize.py --case ... --out ... --review ...` with an actual review record described in RUNTIME.md. Only record passing review after checking the source, saved figure and exports. Handle unsupported contract forms directly according to the original case.

## Boundaries and runtime

Python 3.10+; standard library for SVG/model processing; PyMuPDF or CairoSVG + Pillow for real rendering. Check preinstalled tools first. See EXAMPLE.md for dependencies, schema, locators and a clearly synthetic demo. Maximum helper panel size is 40 nodes/100 edges; split larger content without losing relations. The actual case budget is 900 seconds and 64 model requests: prioritize a complete readable source-grounded figure, then verify it. Distinguish missing input, uncertain science and unavailable rendering in the partial result.

This exact release and its historical baseline are identified in PUBLICATION.md. Official receipt and scoring are recorded separately by Playground.

## 本次公开作品

[第 3 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/packs/challenge-83d4f050)。完整本地示例见 [本版本示例](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/examples/challenge-83d4f050)；示例为合成资料验证，不是预制的正式评测答案。正式提交包与该公开目录逐文件一致。
