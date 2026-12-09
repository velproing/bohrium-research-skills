# Synthetic example

Run `python3 demo.py /tmp/paper-example` to make a one-page synthetic paper, a template, a case and a plan. The demo generator uses reportlab (`python -m pip install reportlab`); production builds do not require it.

```sh
python3 run.py index /tmp/paper-example/paper.pdf /tmp/paper-example/index.json
python3 run.py layouts /tmp/paper-example/template.pptx /tmp/paper-example/layouts.json
python3 run.py build --case /tmp/paper-example/case.json --plan /tmp/paper-example/plan.json --out /tmp/paper-example/out
```

This produces an editable single slide, the original PDF page locator and a speaker note extending the on-slide point. If a renderer is installed, the same command exports the actual deck. An example output locator is `{"slide":1,"source":"paper.pdf","evidence":[{"page":1,"quote":"The instrument recorded 8 units.","locator":"Results"}]}`.

Plan structure: `paper`, `template` paths relative to case.json; `slide_count`, optional `time_limit_seconds` and ordered `slides`. Each slide has `role, claim, points, notes, seconds, evidence, master, layout, title_idx, body_idx`. A figure-bearing slide also needs separate `figure_idx` and `caption_idx`, and `figure:{page,locator,quote,box}`. The locator must actually occur in the caption quote on that physical PDF page. The crop rectangle is normalized [left, top, right, bottom] over the visible rotated cropbox. Preview the source figure and set bounds yourself, including axes and legend. Select a different real template layout or use a native editor if slots are insufficient.
