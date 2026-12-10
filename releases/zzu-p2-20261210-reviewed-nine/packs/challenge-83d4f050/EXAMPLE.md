# Biological mechanism and pathway diagram

**Illustrative example only.** The bundled demo creates a small, invented input directory for testing the interface:

```sh
python3 demo.py /tmp/figure-demo
python3 run.py --case /tmp/figure-demo/case.json --spec /tmp/figure-demo/spec.json --out /tmp/figure-demo/out --dpi 200
```
The example outputs source_map.json, the per-type layout/relationship tables, figure.svg, figure.pdf, figure.png and result.json. Enter a new directory name for the next demonstration. The status is initially `incomplete` pending inspection of real source material and any additional runtime contract fields. File names and actual value types in the official workorder take precedence.

## Normalized input

### Numeric node annotations

If the workorder asks for measured values on nodes, supply `measurements` in the input spec. For the illustrative table below, `tag` names the existing Reporter tag node.

```csv
entity,condition,relative signal,unit
Reporter tag,light,1.20,a.u.
Reporter tag,dark,ND,a.u.
```

```json
{"node":"tag","file":"readings.csv","where":{"entity":"Reporter tag","condition":"light"},"entity_column":"entity","value_column":"relative signal","condition_column":"condition","unit_column":"unit"}
```

Place the object above inside a `measurements` array. The figure uses editable text inside the node. It retains the source precision, condition and unit. Add a second object for the dark condition to show its source marker `ND` without assigning a number. The audit in `measurements.json` preserves file hash, 1-based data-row ordinal excluding header and value column. Missing or repeated key matches block the build. Use a more specific key, such as replicate, when multiple rows match. No means, folds or unit conversions are computed by this reader. For qualitative cases omit the array. If a workorder specifies quantitative fill or stroke, translate the actual source scale into the requested encoding and review the legend independently.
See the generated `spec.json` and `materials.txt` for concrete field names and values. `kind="biological_mechanism_pathway"` selects this tool. Use alphanumeric ASCII ids beginning with a letter; display labels may use other scripts. Optional width_mm sets the printed width and preserves aspect ratio. Every evidence object includes a case-relative file and quote. For plain UTF-8 text provide 1-based line (end_line optional); for PDF use 1-based page. Text quotes are compared after whitespace normalization. For scanned pages inspect originals and OCR manually with page references; retain OCR as a derived source with map back to the original. The algorithm cannot verify a claim from its citation alone.

Earlier normalized `kind=bar` and `kind=diagram` specs remain accepted by the same command. For a small single-series nonnegative data panel use a bar spec with keys `csv` (actual source file path), `label_column`, `value_column`, and `y_label` with the documented unit. Legacy marks record source rows and values. Inspect real previews and check labels, scale and statistics against the source; use a custom renderer for complex charts.

Record gene vs protein identity, aliases and named compartments from the actual source. Check direction against the verb, distinguish spatial movement from modification, place a membrane-associated item only in the documented band, and trace each cross-band connection to the source.

## Verify relationships

A reporter may appear in several compartments on the same diagram. If a measurement file includes a column named `compartment`, `zone`, `区室` or `细胞区室`, the node's declared zone is part of selecting its row. For another column name, set `zone_column` explicitly. Use the exact zone ID, label or a source-defined alias in that column. Match the entity and condition as before. For instance, when the same tracer is recorded in Upper and Lower layers during daylight, each row belongs only to its matching layer. Two replicates in one layer still require an additional key. Without a compartment column the audit records an unspecified source zone. Check localization against the material before using those values.

The relationship checker reads sentence endings from the cited file. A question about movement is kept in the review ledger even when the supplied excerpt omits the question mark. If the original material separately answers the question, cite that complete declarative observation.

For each proposed edge, cite the full source sentence at its actual page or lines. The helper checks a restricted grammar of direct active and passive statements, including named object lists, directly/specifically adverbs, simple English regulation and English/Chinese movement between named compartments. Set source-derived aliases on nodes or zones when the labels differ. An explicit reversal or different relation blocks generation. Ambiguous observations, qualified claims and unsupported wording produce a partial diagram with an on-page review notice. Inspect `relation_review.json` and the original passage. If additional evidence resolves a relation, cite it and regenerate. If its support depends on a complex statement or a source figure, inspect it in context, make the editorial decision explicitly and record the source and basis alongside any native edit. Keep unresolved directions visible in the review ledger. The generic legacy and existing-SVG edit paths require their own manual content check.

## Conditional statements

A direct source sentence can include a short experimental condition. For example, “Under amber illumination, the tagged reporter moves from the outer to the inner compartment.” uses the same transport edge as the demo. Cite that entire sentence at its physical page or lines. The renderer copies “Under amber illumination” to a numbered caption linked to the arrow and records it on the source-map entry. It also recognizes simple time or setting phrases such as “during imaging” and “在观察条件下，…”. Predictions, uncertain observations and clipped clauses stay in the review queue. Check conditions spanning other sentences in the original material. An optional edge `condition` must exactly match the extracted wording.

## Reviewed complex statements

The sentence "Complex D, in the cytoplasm, activates Effector E." has explicit named endpoints, but the intervening location phrase lies outside the restricted grammar. The Agent can inspect its context and add `semantic_review` to this edge. Its `evidence` still points to the **whole** sentence and its original page/line. Build positions from the whitespace-normalized complete statement with the final punctuation removed; positions are zero-based Python character offsets with an exclusive end.

```python
import hashlib
statement = "Complex D, in the cytoplasm, activates Effector E"
def span(text):
    start = statement.index(text)
    return {"text": text, "start": start, "end": start + len(text)}
review = {
    "reviewer": "agent",  # or human only when a human actually reviewed it
    "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
    "relation": "activate", "polarity": "affirmative", "certainty": "asserted",
    "voice": "active",
    "subject": span("Complex D"), "object": span("Effector E"),
    "predicate": span("activates"), "condition": "in the cytoplasm",
    "reason": "The complete source sentence explicitly makes Complex D the active subject and Effector E the object. The inserted phrase states location and does not negate or qualify this relation."
}
edge["semantic_review"] = review
```

This record does not prove that a scientific interpretation is correct. It makes the judgement inspectable and binds it to the current file. The tool checks positions, known predicate type, active/passive ordering, declared endpoint aliases, source bytes and condition text. It blocks recognized negation, questions, uncertainty and predictions. Use `voice="passive"` only with source ordering object–predicate–by–subject. Predicates use the documented relation vocabulary. Transport still uses the explicit compartment-movement grammar. Cross-sentence pronouns, unknown predicates, multi-modal evidence and conflicting passages require independent source-context review/native editing; do not invent positions or a digest to force acceptance. A hash records byte identity, not truth. The source map marks this route as `agent_interpretation`/`human_interpretation`, distinct from `restricted_grammar`.

Every relation drawn through this explicit interpretation route is also listed in `semantic_review_required.json` and in top-level `result.json.semantic_review_required`. The diagram states that scientific review remains pending, and the corresponding compliance check returns `needs scientific review`, not `pass`. Do not mark the workorder complete solely because a review object validates. Expressions such as "unclear whether", "evidence is absent", "reportedly" and "remains to be determined" are conservatively blocked. This guard is not an exhaustive natural-language uncertainty detector; the actual scientific context still needs review.

## Layout and print-size review

Optional `"layout": {"max_columns": 3}` limits horizontal rank columns before a path wraps into another row in the same documented compartment. It does not change the scientific edges or compartment order. Explicit feedback edges require `"feedback": true`; a feedback flag affects geometry only and must agree with the original mechanism. Each uses a separate outer vertical routing lane. Long branches are routed first, shorter paths account for occupied edges, and arrow/condition annotations use separate collision checks. Proper non-junction crossings receive a visible gap and an explanatory legend. Inhibition bars end just outside the target node, remaining visible after node fill is drawn.

Inspect `layout_review.json`: saved paths and node boxes, overlap length, proper crossings, node penetrations, condition labels that could not fit, nominal node/small-annotation font sizes at the requested width, printed height and feedback lanes. The routing is a deterministic heuristic, not a globally optimal layout or a guarantee of readability. Some crossings remain. Check all gap marks and terminal shapes in the PDF. If a small label is under 6 pt, a node label under 7 pt, an annotation cannot fit, or the target page/column height is exceeded, widen only if permitted or reorganize the editable source into panels. A completed export alone leaves the case status incomplete until an Agent has reviewed scientific content and every original output-contract requirement.

## Editable input
Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
