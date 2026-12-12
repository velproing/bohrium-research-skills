# Sensor drift · synthetic illustration

All values are invented for this example. The three assemblies illustrate why a negative mean and a range crossing zero must be shown together. These are summary values supplied in a table. No raw runs, significance tests or claims of device performance are implied.

Open [the one-page PDF](result/figure.pdf), [the editable SVG](result/figure.svg) or [the color preview](result/figure.png). Compare the [grayscale preview](result/preview_gray.png), [source passages](input/materials.txt) and [data](input/values.csv). The [source map](result/source_map.json) records the source location and geometry of each plotted value. The [edited copy](edited/figure.pdf) changes the section heading as requested in the [change instructions](input/changes.json). The [audit](edited/audit.json) records the original and modified file hashes.

Run from this example directory with Python 3.10+, PyMuPDF and Pillow. Set SKILL to the directory containing the supplied run.py. Use new output directories to keep the reviewed originals intact.

```sh
python3 "$SKILL/run.py" --case input/case.json --spec input/spec.json --out fresh --dpi 300
python3 "$SKILL/svg_edit.py" --source fresh/figure.svg --changes input/changes.json --out revision/figure.svg --audit revision/audit.json
python3 "$SKILL/run.py" --case input/case.json --edited-svg revision/figure.svg --audit revision/audit.json --out revision --dpi 300
```

The helper intentionally leaves new results pending review. The displayed examples include a subsequent visual and source review. The PDF renderer chose Times fonts here. Check local font substitution, page size, direct labels and the position of all six reported endpoints on any new render.
