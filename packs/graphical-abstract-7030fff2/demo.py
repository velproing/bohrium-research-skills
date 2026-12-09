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
write('spec.json', '{\n  "title": "Signal noise comparison",\n  "panels": [\n    {\n      "id": "problem",\n      "role": "problem",\n      "claim": "Does a cover change measured noise?",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 1,\n        "quote": "Does a cover change measured noise?"\n      }\n    },\n    {\n      "id": "method",\n      "role": "method",\n      "claim": "Compare the same sensor in two cover conditions.",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 2,\n        "quote": "Compare the same sensor in two cover conditions."\n      }\n    },\n    {\n      "id": "result",\n      "role": "result",\n      "claim": "The covered condition has lower measured noise.",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 3,\n        "quote": "The covered condition has lower measured noise."\n      }\n    },\n    {\n      "id": "conclusion",\n      "role": "conclusion",\n      "claim": "This comparison is limited to the two recordings.",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 4,\n        "quote": "This comparison is limited to the two recordings."\n      }\n    }\n  ],\n  "magnitude": {\n    "label": "Noise",\n    "unit": "mV",\n    "evidence": {\n      "file": "materials.txt",\n      "line": 5,\n      "quote": "Noise was measured in mV."\n    },\n    "marks": [\n      {\n        "id": "open",\n        "table": "values.csv",\n        "record": 1,\n        "column": "noise",\n        "label_column": "condition"\n      },\n      {\n        "id": "cover",\n        "table": "values.csv",\n        "record": 2,\n        "column": "noise",\n        "label_column": "condition"\n      }\n    ]\n  },\n  "kind": "graphical_abstract",\n  "width_mm": 180\n}')
write('materials.txt', 'Does a cover change measured noise?\nCompare the same sensor in two cover conditions.\nThe covered condition has lower measured noise.\nThis comparison is limited to the two recordings.\nNoise was measured in mV.')
write('values.csv','condition,noise\nOpen,4.2\nCovered,2.7\n')
