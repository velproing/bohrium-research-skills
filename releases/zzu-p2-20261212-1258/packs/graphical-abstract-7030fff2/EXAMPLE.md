# Editable graphical abstract

**Illustrative example only.** The bundled demo creates a small, invented input directory for testing the interface:

```sh
python3 demo.py /tmp/figure-demo
python3 run.py --case /tmp/figure-demo/case.json --spec /tmp/figure-demo/spec.json --out /tmp/figure-demo/out --dpi 200
```
The example outputs source_map.json, the per-type layout/relationship tables, figure.svg, figure.pdf, figure.png and result.json. Enter a new directory name for the next demonstration. The status is initially `incomplete` pending inspection of real source material and any additional runtime contract fields. File names and actual value types in the official workorder take precedence.

## Normalized input
See the generated `spec.json` and `materials.txt` for concrete field names and values. `kind="graphical_abstract"` selects this tool. Use alphanumeric ASCII ids beginning with a letter; display labels may use other scripts. Optional width_mm sets the printed width and preserves aspect ratio. Every evidence object includes a case-relative file and quote. For plain UTF-8 text provide 1-based line (end_line optional); for PDF use 1-based page. Text quotes are compared after whitespace normalization. For scanned pages inspect originals and OCR manually with page references; retain OCR as a derived source with map back to the original. The algorithm cannot verify a claim from its citation alone.

Earlier normalized `kind=bar` and `kind=diagram` specs remain accepted by the same command. For a small single-series nonnegative data panel use a bar spec with keys `csv` (actual source file path), `label_column`, `value_column`, and `y_label` with the documented unit. Legacy marks record source rows and values. Inspect real previews and check labels, scale and statistics against the source; use a custom renderer for complex charts.

Use one main claim per role. State the experimental condition in the source-backed claim. All compared marks must share a measured field and unit. Verify marks in the graded preview; choose an appropriate alternate representation for incomparable scales or nonnumeric outcomes.

## Sourced method order and measured intervals
Use `title_evidence` for a factual title. Editorial titles must be supported by their panels. Give every panel a stable `id`, its `role`, a concise `claim` and `evidence`. Set each `heading` in the requested language. Optional items have id, label and evidence. The method panel may include two to four ordered `steps`. Each step uses id, label and evidence. For each incoming edge, include `order_evidence` if the step citation itself does not establish order. Example fragments below refer to an invented protocol.

```json
{"steps":[
  {"id":"start","label":"Set baseline","evidence":{"file":"notes.txt","line":1,"quote":"Set baseline then take readings."}},
  {"id":"read","label":"Take readings","evidence":{"file":"notes.txt","line":1,"quote":"Set baseline then take readings."}}
]}
```

Omit magnitude for qualitative findings. For quantitative data supply one to six comparable observations, indexed from 1 after the header. Every mark points to the same table, measured field and grouping field. Preserve the reported statistic in the label. Set `expected_label` to catch a shifted source row. A bracketed unit suffix in a measured column and the optional `unit_column` are checked against the declared unit. When these are absent, verify the unit in the cited passage manually.

```json
{"magnitude":{
  "label":"Mean drift","unit":"mV","unit_column":"unit",
  "evidence":{"file":"notes.txt","line":2,"quote":"Mean drift and observed range in mV."},
  "interval":{"label":"observed range","lower_column":"min [mV]","upper_column":"max [mV]",
              "evidence":{"file":"notes.txt","line":2,"quote":"Mean drift and observed range in mV."}},
  "marks":[{"id":"groupA","table":"data.csv","record":1,"column":"mean [mV]",
            "label_column":"group","expected_label":"A"}]
}}
```

Reported lower and upper endpoints must bracket the estimate and come from that record. Quote the interval type exactly. Use an alternate plot if the statistic, log scale or non-bracketing limits demand it. Never treat a standard deviation column as an endpoint. Without interval data the helper uses signed bars from zero. The optional `layout="classic"` reproduces the compact four-box view for simple legacy material.

The default output records source hashes in `source_versions.json`, observed estimates and plotted coordinates in `source_map.json`, and chart and sequence semantics in `encodings.json` and `method_order.json`. Review the PDF page measurements, actual font names, minimum text size and unmatched runs in `result.json`. The 7 pt alert is a screening heuristic. Text extraction cannot establish glyph appearance or visibility. If fonts are substituted or text is clipped, select an appropriate installed renderer and font, rerender and recheck the final files. Regenerate hashes if you modify any artifact.

## Editable input
Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

Preserve `abstract-provenance` for figures from the default renderer. The edit result keeps inherited source records with the original input hashes and adds the new evidence and change log. Supply an evidence object with file, locator and quote to verify a change instruction against its source. A simple string remains an unverified locator. For chained edits retain each intermediate audit. If measurement values change, regenerate the chart from original rows and compare the unaffected groups. A text-only value change would invalidate its position on the scale.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
