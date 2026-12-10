"""Generate synthetic inputs to demonstrate the interface; not formal case outputs."""
from pathlib import Path
import sys
from deck_io import write

def example(folder):
    from pptx import Presentation
    from reportlab.pdfgen.canvas import Canvas
    folder.mkdir(parents=True,exist_ok=False)
    c=Canvas(str(folder/"paper.pdf"));c.drawString(40,700,"The instrument recorded 8 units.");c.save()
    Presentation().save(folder/"template.pptx")
    write(folder/"case.json",{"case_id":"demo","output_contract":["case_id","status","editable_source","content_map","export_artifact","exceptions"]})
    write(folder/"plan.json",{"paper":"paper.pdf","template":"template.pptx","slide_count":1,"time_limit_seconds":30,
      "slides":[{"master":0,"layout":1,"title_idx":0,"body_idx":1,"role":"result","claim":"The reading was 8 units",
                 "points":["One instrument reading"],"notes":"Explain the single-observation limitation before discussing replication.",
                 "seconds":25,"evidence":[{"page":1,"locator":"Results","quote":"The instrument recorded 8 units."}]}]})

if __name__=="__main__":example(Path(sys.argv[1]))
