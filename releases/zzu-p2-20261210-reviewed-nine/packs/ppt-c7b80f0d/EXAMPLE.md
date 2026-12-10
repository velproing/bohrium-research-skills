# Synthetic example

The numeric ledger retains the full surrounding physical-page sentence for a short quotation. For example, a paper that says “We did not confirm that the reading reached 8 mV.” cannot support “The reading reached 8 mV.” Keep the qualification in the title. Document ambiguous paraphrases through the page-level numeric review in REVIEW.md. Check neighboring sentences and notes yourself. The textual check recognizes common bounds, approximations and restrictions; it does not interpret arbitrary logic or evidence encoded only in a figure.

Run `python3 demo.py /tmp/paper-example` to make a one-page synthetic paper, a template, a case and a plan. The demo generator uses reportlab (`python -m pip install reportlab`); production builds do not require it.

```sh
python3 run.py index /tmp/paper-example/paper.pdf /tmp/paper-example/index.json
python3 run.py layouts /tmp/paper-example/template.pptx /tmp/paper-example/layouts.json
python3 run.py build --case /tmp/paper-example/case.json --plan /tmp/paper-example/plan.json --out /tmp/paper-example/out
```

This produces an editable single slide, the original PDF page locator and a speaker note extending the on-slide point. If a renderer is installed, the same command exports the actual deck. An example output locator is `{"slide":1,"source":"paper.pdf","evidence":[{"page":1,"quote":"The instrument recorded 8 units.","locator":"Results"}]}`.

Plan structure: `paper`, `template` paths relative to case.json; `slide_count`, optional `time_limit_seconds` and ordered `slides`. Each slide has `role, claim, points, notes, seconds, evidence, master, layout, title_idx, body_idx`. A figure-bearing slide also needs separate `figure_idx` and `caption_idx`, and `figure:{page,locator,quote,box}`. The locator must actually occur in the caption quote on that physical PDF page. The crop rectangle is normalized [left, top, right, bottom] over the visible rotated cropbox. Preview the source figure and set bounds yourself, including axes and legend. Select a different real template layout or use a native editor if slots are insufficient.

For comparisons, cite one result row per group. For example, if the paper actually says `Control: 8 mV; Treated: 12 mV.`, include two evidence entries such as `{"page":2,"locator":"Table 1, control row","group":"Control","quote":"Control: 8 mV"}` and its Treated counterpart. Preserve group labels in visible comparisons. `Control: 0.008 V` is an exact supported conversion; `Control: 12 mV` contradicts its source row. The claim ledger records the visible field, excerpt index and numeric check. A quotation must occur on the stated physical page.

Direct scalar checks cover voltage, mass, elapsed time, length, liquid volume, percent and generic "units" for the explicitly listed units in quantities.py. Each unit is case-sensitive. For a genuinely derived value attach a slide-level `derived_review` item, e.g. `{"field":"points[0]","text":"Difference: 4 mV","evidence_indices":[1,2],"calculation":"12 mV (treated) minus 8 mV (control) = 4 mV."}`. Its text must match the normalized visible clause without its final period. The ledger records this as requiring editorial review, and finalization requires its individual review even when the proposed formula looks plausible. Check group order, units, denominator and rounding. Unsupported compound units, translated claims, ratios and identifiers also require scientific review when they cannot be verified verbatim. Check numbers written out as words, figures and notes during the page review.

A supplementary evidence entry can be {"source":"supplement/figures.pdf","page":2,"locator":"Figure S1","quote":"Figure S1. Bench calibration."}. A figure object supports the same source field alongside box. Without source, the main paper in the plan remains the default. Page indices start at 1 in each PDF, including covers. Index the supplement first and check the cited material actually exists there.
