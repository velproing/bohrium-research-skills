# Academic talks with a fixed slide and time budget
Requires Python 3.9+, python-pptx 1.0.x, lxml and Pillow; install via `python3 -m pip install python-pptx Pillow lxml` when preparing the environment. Use pdftotext for PDF quotations, and LibreOffice and pdftoppm for real previews. In a fresh working directory, a complete synthetic invocation is:

```sh
python3 example.py /tmp/talk-example
python3 run.py --case /tmp/talk-example/case.json --out /tmp/talk-result --template /tmp/talk-example/template.pptx --talk /tmp/talk-example/talk.json
```

The synthetic input has three source-backed candidates and two available slides. Its 120-second total includes a 20-second Q&A. The committee profile selects the results and limitation slides on equal candidate priorities. The notes and outline share one clock; the two integer talk allocations sum to 100 seconds. The cut method page is recorded in tradeoffs.json; the Q&A references the rendered limitation slide. Example content is intentionally separate from real test inputs.

Prepare the plan from the *actual* audience, time and sources. `profile` can be peers, committee or mixed. Supply `role_weights` to describe different priorities or a custom role vocabulary. Defaults allocate peers more time for methods and results, and a mixed audience more time for background. These are planning choices; validate the actual audience's needs and override. `slide_count` is exact. Select a count within any case-defined range. `duration_seconds` includes `qa_seconds`; enter zero reserve if questions occur after the speaking slot. Counts for appendix slides must follow the real workorder. Set `fixed_seconds:0, min_seconds:0` for an included unspoken backup slide.

Each candidate has an id, role, source-grounded claim and strength, selection_reason, integer priority, evidence list, actual layout_index, editable placeholders keyed by their native index, and notes. Set `required:true` for compulsory pages. `required` pages precede prioritization; other pages compete by priority, then audience-specific role weight, then original order. Selected pages keep narrative order, selected durations respect fixed values and minimum allowances, and leftover seconds are allocated proportionally with deterministic largest-remainder rounding. Conflicting locks, budgets and duplicate IDs are reported as blocked.

Provide Q&A entries with question, answer, support (candidate ID) and optional independent evidence. Use `{"file":"paper.pdf","page":3,"quote":"..."}` or `{"file":"materials.txt","locator":"line 4","quote":"..."}`. Check answer wording and citations. If its support was cut, the answer links to original evidence and has no fictional slide number. Add a real appendix if needed. Check unsupported assumptions manually; quote matches and assigned timings cannot establish scientific correctness or actual rehearsal length.

Output includes editable deck.pptx, a PDF when rendered, speaker notes with section times, outline.json, audience.json, qa.json, tradeoffs.json and result.json. Optional `images` use a real path, x/y/w/h in inches, and evidence. Render the actual file and inspect every slide before completing the case contract.