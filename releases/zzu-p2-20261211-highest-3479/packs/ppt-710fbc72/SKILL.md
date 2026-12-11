---
name: adapt-to-research-template
description: Adapt complete research slides or a source paper to an actual PowerPoint template. Preserve scientific claims, editable figures and chart data, speaker notes, and real master/layout inheritance. 学术 PPT 模板与格式适配。
---

## Complete the actual presentation

Read `/input/case.json`, `task.md`, the real source files and `environment/resources.yaml` first. Extract audience, time, page count, template rules, requested changes and the original `output_contract`. Final artifacts and result.json belong under `/app/output`; use `/app/work` for intermediates. The actual case requirements govern the work.

Read every source slide or the relevant original paper pages. Identify the research question, methods, results and limitations, then decide what each target page needs to say. Preserve the full existing content and notes unless substantive editing is requested. For paper-to-template work, write a supported main point per slide, separate figures/captions and presenter cues that explain the evidence. Do not paste whole paragraphs just because they fit the parser.

## Use the real template

Let `S=/skills/weekly-skill`. For existing slides:

```sh
python3 "$S/run.py" inspect /input/starting.pptx /input/template.pptx /app/work/inventory.json
python3 "$S/run.py" adapt --case /input/case.json --plan /app/work/transfer.json --out /app/work/build1
```

Use the actual source filenames. The inventory lists shape IDs and real target masters, layouts and placeholder indices. Read only the relevant mode in EXAMPLE.md to write the transfer plan. Account for every meaningful object and every page. Select target layouts by content: cover, methods, results comparison and conclusion can use different layouts.

- Several objects may share a real placeholder through `two_panels` or explicit fractional `region` boxes. Keep charts, captions and legends independent and editable.
- If a target layout has no usable placeholder, use an explicit canvas `box: [x,y,w,h]` and `role: title|body`. Fractions refer to the full slide; choose boxes inside its visible content area. These boxes retain the selected master/layout and materialize its text style. They do not invent placeholders or replace the template.
- Editable groups with internal connectors, merged tables and rotated/flipped images are preserved as native objects. Transfer changes outer position/scale while preserving internal XML, crops, merges and resources. Ordinary text adopts target typography while retaining scientific superscripts, subscripts, emphasis and links. Inspect the render for style-dependent meaning.
- Internal slide navigation, cross-group connector attachments, linked external files and macros need explicit native editing/remapping. Do not omit content to make a helper succeed. When a necessary object is unsupported, use available native tools or authoring libraries to complete that part, then apply the same source and render checks.

For paper plus template, inspect the template and use `run.py compose` with original PDF references as described in EXAMPLE.md. A summary must retain population, conditions, comparison, quantities/units, uncertainty and causal strength. Quote verification and token guards catch some mistakes but cannot establish semantic support. Use verified source data for editable charts; paper figure crops remain embedded images.

## Inspect the whole deck and deliver

Save the editable deck early, then render the actual PPTX to PDF and page previews with the available native renderer. Inspect every page, including the last: no clipped title/axis, unreadable legend, stretched image, lost Chinese glyph or missing note. Compare each page against its source and evidence map. If content is dense, reorganize within the page limit before reducing font size. Preserve units, legends and limitations during shortening.

The helpers reopen the file and write transfer_map.json, layout_map.json and slide_audit.json. These checks are engineering evidence, not proof of scientific correctness. Resolve issues and populate all original contract fields with actual case-specific values. REVIEW.md describes finalize.py and reviewed result fields. Copy reviewed actual artifacts into /app/output and use their current paths in result.json. Record remaining uncertainty and honest partial status when a required artifact or fact is unresolved.

Dependencies: Python 3.10+, python-pptx 1.x, Pillow 10+, pypdf for PDF text. Rendering uses available PowerPoint/LibreOffice and PDF tools; inspect environment/resources.yaml before installing anything. If a helper dependency is absent, use the provided environment tools. Keep the 900-second/64-call case budget for completing the work, not repeated diagnostics. Runtime and schema details are in RUNTIME.md.

The exact public release URL is in GITHUB_URL.txt and PUBLICATION.md. Include this version-specific URL in the formal submission.

## 本次公开作品

[第 9 题 GitHub 公开作品](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/packs/ppt-710fbc72)。完整本地示例见 [本版本示例](https://github.com/velproing/bohrium-research-skills/tree/zzu-p2-20261211-highest-3479/releases/zzu-p2-20261211-highest-3479/examples/ppt-710fbc72)；示例为合成资料验证，不是预制的正式评测答案。正式提交包与该公开目录逐文件一致。
