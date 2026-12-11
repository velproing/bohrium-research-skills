# Synthetic example

Create a synthetic source deck and target template in a new directory, enumerate both and adapt one page.

```sh
python3 demo.py /tmp/adapt-example
python3 run.py inspect /tmp/adapt-example/starting.pptx /tmp/adapt-example/template.pptx /tmp/adapt-example/inventory.json
python3 run.py adapt --case /tmp/adapt-example/case.json --plan /tmp/adapt-example/plan.json --out /tmp/adapt-example/out
```

The example output contains editable text, the original note and a transfer ledger with a source slide/shape, target slot and persisted value for both mapped shapes. Examples describe synthetic data only.

The plan contains `source`, `template` relative to the directory containing case.json and an ordered `slides` array. Each entry has `source_slide` (one-based), `master` and `layout` (zero-based target indices), `evidence` (actual source locators) and `assign`. Each assignment has a source `shape` ID and a target placeholder `idx`, or a documented `skip` reason. Meaningful omissions keep the audit incomplete. The inventory enumerates all masters and shape IDs; slot types and shape extents should be checked visually.

Tables transfer as editable PowerPoint tables and supported embedded charts remain native charts. Text assignments keep individual runs and direct scientific typography, including upper and lower indices, italic variables and external hyperlinks. The ledger records those values and compares them after reopening. A rectangular photograph stays editable with its source bytes and original four crop fractions. Its visible pixels determine the destination aspect ratio. Verify that the panel label and scale bar remain visible at presentation size. Slide actions and inherited source styles that encode meaning require native inspection. Compound figures, inline equations, rotated/flipped pictures and merged tables use native XML transfer; inspect their final appearance and editability.

For an existing native chart, map its source shape ID to the desired target slot just like a picture or table. The result stays a PowerPoint chart. In the source and target, compare the direction and units of both axes, log base, error bars and legend, then open Edit Data and check that the underlying workbook belongs to that chart. Two charts on different slides may contain different workbooks. `transfer_map.json` records the chart XML and each internal resource separately. This transfer preserves native chart settings, including explicit source styling; apply a requested appearance change in PowerPoint and verify the science again. Charts linked to outside files or dependent on additional unsupported resources need a self-contained source or native editing.

## Paper and template without a starting deck

Read the original paper, supplementary files and the work order, then select one question, method, result or limitation per slide. Pick actual master, layout and placeholder IDs from the template inventory. An excerpt item names a selectable quote on an actual PDF page; its optional shorter displayed excerpt must occur in that quote. For a supported paraphrase use the summary mode below. For an original figure place a crop in a separate slot or region and reference its caption on the same page. Crop bounds are fractions of the upright visible page from its top-left corner. Preserve axes, contrast and scale bars. Check scientific interpretation and the quality of the crop in the exported PDF. Speaker notes can connect the point to its scope and limitations.

```json
{"template":"template.pptx","slides":[{"master":0,"layout":1,"notes":"Explain the measurement conditions.","items":[
  {"idx":0,"source":{"file":"paper.pdf","page":2,"quote":"Calibration under constant load"}},
  {"idx":1,"source":{"file":"paper.pdf","page":2,"quote":"Figure 1. Reference response."},"crop":[0.12,0.30,0.83,0.72]}
]}]}
```

Use your own original pages and quotes. Run `python3 run.py compose --case case.json --plan paper-plan.json --out output`. The ledger records the original paper hashes, page, quote, crop and image hash. For scanned text, equations or requests for an editable data chart, inspect the source and use OCR or a native chart workflow as appropriate.

## Several objects in a real template region

Add a `containers` list to a slide. The following named layout reserves two figure areas, two caption areas and one common legend. Assignment IDs remain the actual IDs from the source inventory; the numbers below are illustrative only.

```json
{"layout":1,"containers":[{"idx":1,"layout":"two_panels","gap":0.025,"caption_height":0.14,"legend_height":0.10}],
 "assign":[{"shape":2,"idx":0},
 {"shape":3,"idx":1,"cell":"left_figure"},
 {"shape":4,"idx":1,"cell":"left_caption","font_pt":18},
 {"shape":5,"idx":1,"cell":"right_figure"},
 {"shape":6,"idx":1,"cell":"right_caption","font_pt":18},
 {"shape":7,"idx":1,"cell":"legend","font_pt":16}]}
```

Alternatively give each assignment `region: [x, y, width, height]`, expressed as fractions of its target placeholder. Paper `items` accept the same cells and regions. A repeated slot requires nonoverlapping regions for every item in that slot. Out-of-bounds, zero-size, unknown cells and overlaps fail before saving. Captions stay separate editable text, and each native chart retains its own embedded workbook. Template masters and layouts remain unchanged. Detached text regions materialize the target's inherited text typography. Optional `font_pt` uses whole/half points from 12 through 60; this is an input guard, not a claim that a given size is readable. Inspect the actual render. The helper neither drops content nor adds slides to make it fit. For a dense page, choose a better permitted layout or document a native editing step.

## Source-linked summary wording

Use `mode: "summary"` when a paper's supported content needs a conclusion-style title, compression, translation or cross-sentence synthesis. Supply `sources` (one or more real PDF quotations), displayed `text`, and an explicit review. Each claim span must occur in the displayed text and map to zero-based source indices. Every displayed word must be covered by a claim. This synthetic example illustrates the structure only:

```json
{"idx":1,"mode":"summary",
 "text":"Under the 20 degC bench condition, the detector responded in 24 ms.",
 "sources":[{"file":"paper.pdf","page":1,"quote":"The detector response was 24 ms under the 20 degC bench condition."}],
 "review":{"reviewer":"runtime Agent","rationale":"Same detector, observation, value and bench condition; active phrasing only.",
 "claims":[{"display":"Under the 20 degC bench condition, the detector responded in 24 ms.","sources":[0],
 "qualifiers":[{"source":0,"source_text":"under the 20 degC bench condition","display_text":"Under the 20 degC bench condition","reason":"Same condition with sentence capitalization."}]}]}}
```

The program verifies quotations against the real PDF, literal numeric tokens and their complete following unit/count tokens, claim coverage and declared qualifier spans. Unit exponents and compound suffixes are compared as part of the unit, so `24 ms` cannot become `24 ms²`, `24 ms/s`, `24 s`, an unknown unit or a bare `24`. A finite unit grammar and common count nouns are supported; unknown or ambiguous numerical suffixes stop the summary for explicit source review, rather than silently passing. Equivalent source-unit spelling is required; mathematical conversions are not inferred. Purely verbal summaries can still be reviewed without numeric unit rules. Common English caution words and unsupported certainty/causality terms trigger review errors. Explicit wording mappings can preserve a translated condition, but their meaning must be reviewed by the Agent. These guards do not establish scientific entailment, understand all units/languages/negations, or verify arbitrary causal claims. Do not invent a review declaration to bypass an error. Read the source and final slide, protect population, baseline, time, units, uncertainty and limitations. Derived values/unit conversions need a separately verified calculation and native authoring route; do not force them into the literal quantity guard. The ledger labels semantic support as requiring actual scientific review, and the CLI retains incomplete status until final case review.

## Layouts without usable placeholders

Use the actual layout index and explicit canvas boxes when a blank/custom layout does not expose a required placeholder. This keeps its master and theme intact. Fractions describe x, y, width, height of the full slide. Choose boxes from the observed template margins; do not assume the example coordinates fit every template.

```json
{"source_slide":1,"layout":6,"evidence":[{"file":"source.pptx","page":1}],
 "assign":[{"shape":2,"box":[0.05,0.04,0.90,0.12],"role":"title","font_pt":28},
           {"shape":3,"box":[0.05,0.22,0.90,0.66],"role":"body"}]}
```

For a paper composition item, the same box replaces idx. The resulting text box uses the target master text style; it is a real editable object, not a placeholder. Check that it does not cover template branding or footer objects.

## Native compound figures and merged tables

Map a group as one object. Its internal connectors remain attached to the remapped child IDs, and its labels and embedded resources stay editable. Native copying preserves table merges, text and styles, picture crops, rotation/flip and any supported related chart/workbook resources. It does not recolor semantic encodings or translate text. Placement preserves the aspect ratio, accounting for the rotated outer bounding box. Large source text or small target regions still require visual review. A connector attached outside the group must be grouped with its endpoints or explicitly remapped with native tools. Internal slide navigation and external linked files require a separate verified edit; they are never silently discarded.
