# Synthetic example and interface

Run the commands from the tool directory, or prefix each script with its installation path. Use Python 3.10+ and PyMuPDF for PDF quotations and proofing (tested with 1.28.2). On an independent machine install with `python -m pip install PyMuPDF==1.28.2`. Use the provided runtime packages on a restricted host. CairoSVG with native Cairo is an optional fallback for simple SVGs. Its output needs independent measurement. The renderer uses system fonts. Install an appropriate licensed typeface for the target language if permitted, then verify support in the actual PDF engine.

Save these four UTF-8 inputs together. All names and values are illustrative.

**case.json**

~~~json
{"case_id":"illustration","output_contract":["editable_source","export_artifact","content_map","compliance_checks","exceptions","status"]}
~~~

**material.txt**

~~~text
The sensor activates the relay when the threshold is exceeded.
Rename the relay label to Switch.
~~~

**readings.csv**

~~~csv
id,signal,unit,channel
s,2.50,V,Input
r,4.00,V,Output
~~~

**spec.json**

~~~json
{
  "kind":"diagram","title":"Signal path","width_mm":180,
  "nodes":[
    {"id":"s","label":"Sensor","row_key":"s","evidence":{"file":"material.txt","line":1,"quote":"sensor"}},
    {"id":"r","label":"Relay","row_key":"r","evidence":{"file":"material.txt","line":1,"quote":"relay"}}
  ],
  "edges":[{"from":"s","to":"r","type":"activate","condition":"when the threshold is exceeded","evidence":{"file":"material.txt","line":1,"quote":"The sensor activates the relay when the threshold is exceeded."}}],
  "table":{"file":"readings.csv","key":"id","value":"signal","unit":"unit","category":"channel","palette":{"Input":"#086967","Output":"#a24525"}}
}
~~~

Run `python run.py --case case.json --spec spec.json --out proof --dpi 300`. The illustrative SVG shows 2.50 V and 4.00 V, an activation arrow and the threshold qualification. Inspect figure.svg, figure.pdf and figure.png together. Match entities.json, relations.json and data_map.json against the original sources. Review source_review.json for source hashes, unused rows and path conflicts. Edit the source table and rerun to a fresh folder. Unique keys keep the node assignment stable across reordering. Missing values or units, duplicate keys and unmapped categories block rendering. Review measurement plausibility and precision separately.

## Options

- Omit table and row_key together for qualitative diagrams. Structured evidence uses files relative to case.json, one-based line and optional end_line, or one-based page for searchable PDF. Check scans and figure panels visually. Legacy source/evidence strings remain unverified. Quote matching only checks presence.
- Supply groups as objects with id, label and evidence. Put the matching group ID in each contained node's group field. Supply nodes in reading order. Default rows alternate direction, with up to three nodes per row. Set snake to false for uniform rows. Optional ports such as ["bottom","left"] choose source and destination sides. Available sides are top, bottom, left and right.
- Types are flow, transport, activate, inhibit, bind, modify and sequence. Bind draws an undirected link. Its stored from and to are endpoints. Optional label, condition, qualifier, compartment and uncertainty text is printed beneath the legend. Use a custom convention for unsupported meanings or detailed nested structures. The helper accepts 1–30 nodes per schematic and excludes self-links. Recheck crowded layouts, captions, masks, colour contrast, and sentence-level scope manually.
- A narrow bar example remains available with `{"kind":"bar","csv":"readings.csv","label_column":"id","value_column":"signal","y_label":"Signal (V)"}`. Use only 1–20 finite, nonnegative, same-unit values. Add the required tick scale, full source notes and checks before using it as a final plot.

## Revision

Save **changes.json** beside the inputs.

~~~json
{"operations":[{"id":"label-r-0","op":"text","old":"Relay","new":"Switch","evidence":{"file":"material.txt","line":2,"quote":"Rename the relay label to Switch."}}]}
~~~

~~~sh
python svg_edit.py --source proof/figure.svg --changes changes.json --case-root . --out edited.svg --audit audit.json
python run.py --case case.json --edited-svg edited.svg --audit audit.json --out revised --dpi 300
~~~

Expect a selectable Switch label and unchanged measured values. The audit compares the restored DOM with the original and records hashes. For an attribute edit use op "attribute", name the attribute (for example fill), and provide its exact old value or null if absent. Use fresh edit paths. Avoid manual overrides of data-bound elements. Keep the original file and audit, render both revisions, and check unaffected areas. Reject stale changes and replace unsupported operations with an explicit native edit. The result.json draft needs final contract, source and visual review in either workflow.
