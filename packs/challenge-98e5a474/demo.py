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
write('spec.json', '{\n  "title": "Optical measurement",\n  "nodes": [\n    {\n      "id": "input",\n      "label": "Incident light",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 1,\n        "quote": "The incident light enters the filter."\n      }\n    },\n    {\n      "id": "pass",\n      "label": "Filtered light",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 2,\n        "quote": "Filtered light is detected after transmission."\n      }\n    },\n    {\n      "id": "offset",\n      "label": "Offset estimate",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 3,\n        "quote": "The offset estimate is recorded separately."\n      }\n    }\n  ],\n  "edges": [\n    {\n      "id": "first",\n      "from": "input",\n      "to": "pass",\n      "type": "sequence",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 4,\n        "quote": "Incident light enters before filtered light is detected."\n      }\n    },\n    {\n      "id": "assoc",\n      "from": "offset",\n      "to": "pass",\n      "type": "associate",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 5,\n        "quote": "The offset estimate is associated with the detected reading."\n      }\n    }\n  ],\n  "kind": "editable_relationship_schematic",\n  "width_mm": 180\n}')
write('materials.txt', 'The incident light enters the filter.\nFiltered light is detected after transmission.\nThe offset estimate is recorded separately.\nIncident light enters before filtered light is detected.\nThe offset estimate is associated with the detected reading.')
