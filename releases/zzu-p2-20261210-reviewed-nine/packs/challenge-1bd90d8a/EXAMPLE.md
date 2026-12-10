# Runnable source-bound chart example

This small example is synthetic and is not an official test answer. Create these
three files in one input folder. Do not put pre-generated figures in the Skill.

`case.json`:
```json
{"case_id":"demo-chart","output_contract":{"editable_source":"path","export_artifact":"paths","content_map":"mapping","compliance_checks":"checks","exceptions":"issues"}}
```

`data.csv`:
```csv
Time (ms),Response (mV),Lower (mV),Upper (mV),n
1,1.20,1.00,1.45,6
2,2.30,2.00,2.70,6
5,NA,NA,NA,6
10,9.40,8.00,10.90,6
```

`definitions.txt`: `Error bounds are 95% CI. n is the number of independent samples per observed point.`

`spec.json` (the actual Agent creates this from the real case, rather than copying these numbers):
```json
{
  "kind":"source_chart", "source":{"file":"data.csv"},
  "chart":"line", "title":"Measured response", "missing":"gap",
  "width_mm":180, "height_mm":125, "dpi":300,
  "x":{"column":"Time (ms)","label":"Time","unit":"ms","scale":"log"},
  "y":{"label":"Response","unit":"mV","scale":"linear"},
  "series":[{"id":"response","label":"Response","column":"Response (mV)","n_column":"n",
    "error":{"mode":"bounds","lower":"Lower (mV)","upper":"Upper (mV)","meaning":"95% CI",
      "evidence":{"file":"definitions.txt","line":1,"quote":"Error bounds are 95% CI."}}}]
}
```

Run `python /skills/weekly-skill/run.py --case /input/case.json --spec /app/work/spec.json --out /app/output` with a new output directory. Source paths are relative to the folder containing case.json. Other chart choices are `scatter` and `bar` (grouped categories). Add distinct entries to `series` for up to eight series. Bar charts require linear axes and include zero. CSV/TSV and XLSX with an explicit `sheet` are supported; XLSX formula cells need existing cached values. Line x values must increase strictly. No silent sorting, conversion, interpolation, imputation, significance calculation or uncertainty calculation occurs.

The source columns must contain exact units in terminal parentheses or brackets. For unitless columns, omit the unit or use an empty string. `ms`, `s` and `ms²` differ. `error.mode` can be `bounds` or `delta` with a `column` containing a nonnegative magnitude. The source definition must state the meaning. If source format or units do not match, prepare a reviewed transformation with an explicit ledger or use another native workflow; do not relabel the original values.

Outputs: `figure.svg` (editable text and named marks), `figure.pdf`, `figure.png`, `data_map.json`, `annotation_check.json`, `chart_spec.json`, `result.json`. The helper checks literal sources, dimensions and contract structure. It intentionally returns `incomplete` pending scientific, visual and contract review. Unknown required fields remain unresolved and are reported; schema words such as `properties` are not treated as output fields. A failed build returns status `blocked` and exit 2. Reusing an occupied output directory is rejected without altering it. Partial newly generated files after an export failure must not be mistaken for accepted work.

Select an installed font with all requested glyphs, e.g. an available CJK font for Chinese text. Missing glyphs are rejected. The tested default is DejaVu Sans. Font substitution, CMYK, print transparency, PDF embedding and arbitrary journal requirements still require inspection; this helper does not certify them.

## Source-preserving edit

For example, when the source/workorder explicitly requests a new figure title:
```json
{"operations":[{"id":"chart-title","op":"text","old":"Measured response","new":"Response versus time","evidence":{"file":"request.txt","line":1}}]}
```
For a title edit on a chart created by `source_chart`, add the exact new title's `quote` to the evidence locator, and run `python chart_edit.py --case /input/case.json --source-dir /app/work/original-chart --changes /app/work/changes.json --out /app/output`. It uses the same native Matplotlib export, refuses changed input data, and proves the SVG DOM is unchanged except for the requested title. Original files remain intact; output `edit_result.json` records the proof and requests final inspection. It supports only one title edit; other modifications require a suitable reviewed workflow.

For a general narrow SVG edit run `python svg_edit.py --source figure.svg --changes changes.json --out edited.svg --audit edit_audit.json`. The tool checks the exact old value and verifies that reversing the edited node recovers the original DOM. Evidence interpretation is reviewed separately. Re-render using a real SVG converter, inspect fonts as well as geometry, then update result paths and hashes. A PyMuPDF conversion changed DejaVu Sans to a serif font in the local demonstration, so it is not an accepted font-preserving export for that file. Do not assume converter success implies fidelity. SVG edits that require rich text or statistics require a more capable native workflow.

## Basic renderer retained

The old lightweight `kind: bar`, `line` or `scatter` route remains for single-series linear plots, e.g. `{"kind":"bar","csv":"data.csv","label_column":"category","value_column":"value","x_label":"Category","y_label":"Value","y_unit":"mm"}`. It has fewer automatic checks and uses CairoSVG or PyMuPDF for previews. Prefer `source_chart` for multiple series, error bars, log scales and explicit units. The old `diagram` route is only a fallback for small entity/relationship drawings; it is not a substitute for source-bound numeric charts.
