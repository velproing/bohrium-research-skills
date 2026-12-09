"""Generate a clearly synthetic interface example in a NEW directory."""
import json
import sys
from pathlib import Path
from pptx import Presentation

dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=False)
def save(name, obj):
    (dest/name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
save("case.json", {"case_id":"EXAMPLE-INSTRUMENT","output_contract":["case_id","status","editable_source",
     "export_artifact","content_map","compliance_checks","exceptions"]})
(dest/"source.txt").write_text("A bench check used three probes.\nTwo probes passed the check.\nLong-term stability was not tested.\n",encoding="utf-8")
quotes=["A bench check used three probes.", "Two probes passed the check.", "Long-term stability was not tested."]
refs=[[{"file":"source.txt","locator":f"line {i+1}","quote":quote}] for i,quote in enumerate(quotes)]
deck=Presentation()
deck.save(dest/"template.pptx")
rows=[]
for i,(role,claim,why) in enumerate(zip(["method","result","limit"],quotes,
       ["Explain scope to the team","Show the measured outcome","State the unresolved uncertainty"])):
    rows.append({"id":role,"role":role,"claim":claim,"priority":1,"strength":"Direct observation, bench check only",
        "selection_reason":why,"layout_index":1,"placeholders":{"0":claim,"1":why},
        "notes":"Explain how the bench observations constrain interpretation, then move to the next point.",
        "evidence":refs[i]})
save("talk.json",{"audience":"Review committee","profile":"committee","goal":"Decide if more testing is needed",
    "slide_count":2,"duration_seconds":120,"qa_seconds":20,"candidates":rows,"qa":[{"support":"limit",
    "question":"Can stability be inferred?","answer":"The source did not test long-term stability.","evidence":refs[2]}]})

