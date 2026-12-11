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
from hashlib import sha256
pages=[]
for i,(claim,role) in enumerate(zip(quotes,["method","result","limit"]),1):
    slide=deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text=claim
    slide.placeholders[1].text=f"Example excerpt {i}"
    slide.notes_slide.notes_text_frame.text=f"Refer to line {i} when explaining this observation."
    pages.append({"page":i,"claim":claim,"role":role,"seconds":30,"evidence":refs[i-1]})
deck.save(dest/"starting.pptx")
save("revision.json",{"base_sha256":sha256((dest/"starting.pptx").read_bytes()).hexdigest(),
     "order":[2,1,3],"order_reason":"Lead with the result requested by the audience.",
     "pages":pages,"edits":[{"page":2,"shape_id":deck.slides[1].placeholders[1].shape_id,"old":"Example excerpt 2",
         "new":"Two of the three probes passed.","reason":"State the result from the source."},
     {"page":2,"target":"notes","old":"Refer to line 2","new":"Refer to the second observation","reason":"Give the speaker a more natural transition."}]})

