"""Create a tiny synthetic input bundle in a separate directory, for demonstration only."""
import argparse
import json
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
out=parser.parse_args().directory
out.mkdir(parents=True,exist_ok=False)
def write(name, data):
    (out/name).write_text(data,encoding='utf-8')
write('case.json', '{\n  "case_id": "illustrative-demo",\n  "output_contract": [\n    "case_id",\n    "status",\n    "editable_source",\n    "export_artifact",\n    "content_map",\n    "compliance_checks",\n    "exceptions"\n  ]\n}')
write('spec.json', '{\n  "title": "Reporter location",\n  "zones": [\n    {\n      "id": "outer",\n      "label": "Outer compartment",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 1,\n        "quote": "The example marks an outer compartment."\n      }\n    },\n    {\n      "id": "inner",\n      "label": "Inner compartment",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 2,\n        "quote": "An inner compartment is marked independently."\n      }\n    }\n  ],\n  "nodes": [\n    {\n      "id": "tag",\n      "label": "Reporter tag",\n      "type": "protein",\n      "zone": "outer",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 3,\n        "quote": "Reporter tag is observed in the outer compartment."\n      }\n    },\n    {\n      "id": "tagIn",\n      "label": "Reporter tag",\n      "type": "protein",\n      "zone": "inner",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 4,\n        "quote": "The tag is also observed in the inner compartment."\n      }\n    }\n  ],\n  "edges": [\n    {\n      "id": "travel",\n      "from": "tag",\n      "to": "tagIn",\n      "type": "transport",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 5,\n        "quote": "The tagged reporter moves from the outer to the inner compartment."\n      }\n    }\n  ],\n  "kind": "biological_mechanism_pathway",\n  "width_mm": 180\n}')
write('materials.txt', 'The example marks an outer compartment.\nAn inner compartment is marked independently.\nReporter tag is observed in the outer compartment.\nThe tag is also observed in the inner compartment.\nThe tagged reporter moves from the outer to the inner compartment.')
