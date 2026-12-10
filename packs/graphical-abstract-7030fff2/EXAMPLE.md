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

## Source and display units

In the normalized four-panel model, `magnitude.unit` identifies the source scale independently verified against the CSV header (e.g. `Noise [mV]`), cells in a named `magnitude.unit_column`, or a field-specific cited statement (e.g. `Noise was measured in mV.`). More than one declaration must agree. To display volts for a millivolt source, set `"unit":"mV", "display_unit":"V"`. Both label and geometry then use the converted values, while the source-map entries retain the original values, units and multiplier. Built-in conversions cover the explicit voltage, mass, length and time prefixes in units.py. Other units can be plotted without conversion if the source unit is documented. Handle compound conversions and nonlinear scales separately. For an edited SVG or generic legacy chart, compare existing text and mark geometry to the native data manually.

## Direct comparisons

For a quantitative result or conclusion, use the actual category labels and measured field. The demo's “The covered condition has lower measured noise.” resolves to Covered versus Open because there are exactly two categories. For additional categories state the comparator explicitly, e.g. “Covered has lower noise than Open.” Cite a full source comparison for the same two categories. “Open and Covered have equal noise” requires equal underlying numbers. `comparison_checks.json` names the two mark IDs, values, field, unit and direction for the claim and citation. A contradictory checked sentence stops the export. Unsupported comparative prose is withheld and recorded for source review. The rule checks direct ordering of displayed observations. Claims about statistical significance, temporal trends, uncertainty or causality require analysis of the original evidence.

## Editable input

Call `python3 svg_edit.py --source input.svg --changes changes.json --out edited.svg --audit audit.json`. A changes file holds `{"operations":[{"id":"label-example","op":"text","old":"Observed","new":"Measured","evidence":"input.txt line 4"}]}`. Substitute the real ID, exact text and locator. Scalar attribute edits use op=attribute and a permitted attribute name. The audit checks the original hash, changed fields and semantic equality after reversible restoration. Then run `python3 run.py --case case.json --edited-svg edited.svg --audit audit.json --out output`. Link remaining unmodified elements to their sources from the original as required by the workorder.

## Dependencies and boundaries
Use Python 3.10+; geometry and SVG editing use the standard library. Real previews use PyMuPDF (locally tested with 1.28.2) or CairoSVG + Pillow. Install only in an authorized environment, e.g. `python3 -m pip install PyMuPDF==1.28.2 Pillow`; in the hosted runner use preinstalled tools reported by environment/resources.yaml. Select and inspect installed fonts for the case language. Dense graphs or long labels may need manual repositioning or a split into panels; inspect actual renders. Use the requested native source format if SVG is insufficient.
