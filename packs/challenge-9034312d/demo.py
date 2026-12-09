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
write('spec.json', '{\n  "title": "Instrument signal path",\n  "parts": [\n    {\n      "id": "source",\n      "label": "Signal source",\n      "col": 0,\n      "row": 0,\n      "ports": {\n        "data": {\n          "side": "right",\n          "direction": "out"\n        }\n      },\n      "evidence": {\n        "file": "materials.txt",\n        "line": 1,\n        "quote": "Signal source is listed in the instrument record."\n      }\n    },\n    {\n      "id": "guard",\n      "label": "Shield",\n      "col": 1,\n      "row": 0,\n      "ports": {\n        "data": {\n          "side": "left",\n          "direction": "both"\n        }\n      },\n      "evidence": {\n        "file": "materials.txt",\n        "line": 2,\n        "quote": "Shield is listed in the instrument record."\n      }\n    },\n    {\n      "id": "sensor",\n      "label": "Sensor",\n      "col": 2,\n      "row": 0,\n      "ports": {\n        "data": {\n          "side": "left",\n          "direction": "in"\n        }\n      },\n      "evidence": {\n        "file": "materials.txt",\n        "line": 3,\n        "quote": "Sensor is listed in the instrument record."\n      }\n    }\n  ],\n  "pipes": [\n    {\n      "id": "feed",\n      "from": "source.data",\n      "to": "sensor.data",\n      "kind": "information",\n      "medium": "signal",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 4,\n        "quote": "The signal output connects to the sensor input around the shield."\n      }\n    }\n  ],\n  "steps": [\n    {\n      "no": 1,\n      "stage": "Read",\n      "method": "Read sensor",\n      "output": "Signal trace",\n      "evidence": {\n        "file": "materials.txt",\n        "line": 5,\n        "quote": "Read the sensor to obtain the signal trace."\n      }\n    }\n  ],\n  "kind": "apparatus_and_technical_route",\n  "width_mm": 180\n}')
write('materials.txt', 'Signal source is listed in the instrument record.\nShield is listed in the instrument record.\nSensor is listed in the instrument record.\nThe signal output connects to the sensor input around the shield.\nRead the sensor to obtain the signal trace.')
