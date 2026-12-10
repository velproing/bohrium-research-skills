# Academic talks with a fixed slide and time budget

Q&A stays in the native presenter notes. Provide an independent, exact `evidence` locator if the answer needs a different source from the slide claim. A retained page carries its own questions. A cut supporting page routes its Q&A to the closing notes and is identified as source-only. Source location and answer support are checked separately: numeric contradictions are withheld, complete source statements can be delivered, and paraphrases need a source-specific editorial review. Unresolved evidence or unreviewed answers remain visible as review issues. See QA_REVIEW.md. These checks do not prove arbitrary scientific inferences.

For UTF-8 text use `"locator":"line 3"` or `"locator":"lines 3–5"`. For Markdown use e.g. `"locator":"section: Limitations"` to check exactly one heading and its contents. For a native PPTX use `"locator":"slide 2"` for ordinary editable text and tables. For PDF use a numeric 1-based `page`. Quotes outside the requested region do not verify. To supply a spoken transition between slides, set an optional `transition` string on the candidate.
Requires Python 3.10+, python-pptx 1.0.x, lxml and Pillow; install via `python3 -m pip install python-pptx Pillow lxml pypdf` when preparing the environment. Use pdftotext or pypdf for PDF quotations, and LibreOffice and pdftoppm for real previews. In a fresh working directory, a complete synthetic invocation is:

```sh
python3 example.py /tmp/talk-example
python3 run.py --case /tmp/talk-example/case.json --out /tmp/talk-result --template /tmp/talk-example/template.pptx --talk /tmp/talk-example/talk.json
```

The synthetic input has three source-backed candidates and two available slides. Its 120-second total includes a 20-second Q&A. The committee profile selects the results and limitation slides on equal candidate priorities. The notes and outline share one clock; the two integer talk allocations sum to 100 seconds. The cut method page is recorded in tradeoffs.json; the Q&A references the rendered limitation slide. Example content is intentionally separate from real test inputs.

Prepare the plan from the *actual* audience, time and sources. `profile` can be peers, committee or mixed. Supply `role_weights` to describe different priorities or a custom role vocabulary. Defaults allocate peers more time for methods and results, and a mixed audience more time for background. These are planning choices; validate the actual audience's needs and override. `slide_count` is exact. Select a count within any case-defined range. `duration_seconds` includes `qa_seconds`; enter zero reserve if questions occur after the speaking slot. Counts for appendix slides must follow the real workorder. Set `fixed_seconds:0, min_seconds:0` for an included unspoken backup slide.

Each candidate has an id, role, source-grounded claim and strength, selection_reason, integer priority, evidence list, actual layout_index, editable placeholders keyed by their native index, and notes. Set `required:true` for compulsory pages. `required` pages precede prioritization; other pages compete by priority, then audience-specific role weight, then original order. Selected pages keep narrative order, selected durations respect fixed values and minimum allowances, and leftover seconds are allocated proportionally with deterministic largest-remainder rounding. Conflicting locks, budgets and duplicate IDs are reported as blocked.

Provide Q&A entries with question, answer, support (candidate ID) and optional independent evidence. Use `{"file":"paper.pdf","page":3,"quote":"..."}` or `{"file":"materials.txt","locator":"line 4","quote":"..."}`. Check answer wording and citations. If its support was cut, the answer links to original evidence and has no fictional slide number. Add a real appendix if needed. Check unsupported assumptions manually; quote matches and assigned timings cannot establish scientific correctness or actual rehearsal length.

Output includes editable deck.pptx, a PDF when rendered, speaker notes with section times, outline.json, audience.json, qa.json, tradeoffs.json and result.json. Optional `images` use a real path, x/y/w/h in inches, and evidence. Render the actual file and inspect every slide before completing the case contract.

## Feasible agendas and background for decisions

With per-slide time constraints, explicit reading rates, a peer or custom-weight profile, or declared decision prerequisites, the planner selects a feasible set of slides jointly. For an ordinary unconstrained committee or mixed talk, candidate priority is evaluated before audience role. The output records the selection method.

After reserving 20 seconds of a two-minute talk for questions, the speaking budget is 100 seconds. Three candidates require at least 90, 40 and 30 seconds respectively. If two pages are required, only the last two fit. If the first page is compulsory, the planner reports the conflict. Inspect the scores, time floors, source references and cuts in outline.json and tradeoffs.json.

**Speaking time.** Use `notes_mode: "script"` for verbatim delivery. Its estimated reading time becomes a minimum in addition to `min_seconds`. For notes containing prompts, use the default `"cues"`; prompts that exceed the slot if read in full produce a specific review note. Source citations and timestamps added by the builder are excluded from the counts. The estimate counts Latin words and Han characters separately, adds their durations and rounds up once. Defaults are planning assumptions of 130 words and 240 Han characters per minute. Set, for example, `"reading_rates": {"words_per_minute": 115, "han_per_minute": 200}` for your speaker. Other writing systems, formula-heavy slides, silent figures and pauses need rehearsal. A measured `rehearsed_seconds` for a page supersedes its text estimate. An unsupported verbatim script needs that measurement. `min_seconds` includes any non-speaking time such as a figure walkthrough. Explicitly set a large enough floor if the walkthrough is additional to reading.


### Putting criteria on the slide

Suppose two lots measured 0.08 and 0.12. A committee deciding on release needs the source's definition and release rule to interpret those values. If the complete statement below occurs on line 1, this plan fragment lets a result slide carry it in an existing body placeholder:

```json
{
  "context_items": [{
    "id": "drift_rule",
    "delivery": "visible",
    "explain_seconds": 8,
    "evidence": {"file": "protocol.txt", "locator": "line 1", "quote": "The drift ratio D must not exceed 0.10 for lot release."}
  }]
}
```

Add `"include_context": {"drift_rule": "1"}` to the result candidate when index 1 is its actual body placeholder. Add `"requires_context": ["drift_rule"]` to the release-decision candidate. The planner can keep both in a two-page budget. Another candidate such as a definitions slide may offer the same item. A prerequisite must be delivered by the time the dependent claim occurs. A later appendix and a Q&A-only citation do not qualify. When several items are required, declare all their IDs. For an independently justified decision in a plan with context items, give its reason in `independent_decision`.

The delivered line is taken verbatim from its own evidence. Use a complete, concise source sentence with the actual page or one-based text line range. Preserve the comparator, unit, eligible population and exceptions. Use the original source; have a reader check the enclosing paragraph for conditions that cross sentence boundaries. A visible rule is written into a native placeholder. With `"delivery": "visible_or_spoken"`, the provider can instead set `"include_context": {"drift_rule":"notes"}`; the statement then appears in the delivered speaker notes. `explain_seconds` is additional to the provider's original minimum or rehearsal time. Count silent backup pages separately. Rehearse again after adding context.

Reopen the deck and inspect `provided_context` and `required_context` in `outline.json` for delivery page, channel, source and timing. The generator checks the persisted PPTX text. It can flag an undeclared threshold in a decision plan for review. A participant must still identify all applicable scientific prerequisites and determine whether the recommendation follows from the measurements.
