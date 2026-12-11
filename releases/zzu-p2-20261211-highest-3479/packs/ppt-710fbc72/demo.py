"""Generate synthetic inputs to demonstrate the interface."""
from pathlib import Path
import sys
from deck_io import write

def example(folder):
    from pptx import Presentation
    folder.mkdir(parents=True,exist_ok=False)
    src=Presentation();s=src.slides.add_slide(src.slide_layouts[1])
    s.shapes.title.text="Calibration result";s.placeholders[1].text="One measurement: 8 units"
    s.notes_slide.notes_text_frame.text="Discuss the calibration method before interpreting the reading."
    src.save(folder/"starting.pptx")
    target=Presentation();target.slide_layouts[1].name="Demo research content";target.save(folder/"template.pptx")
    write(folder/"case.json",{"case_id":"demo","output_contract":["case_id","status","editable_source","content_map","export_artifact","exceptions"]})
    write(folder/"plan.json",{"source":"starting.pptx","template":"template.pptx","slides":[
        {"source_slide":1,"master":0,"layout":1,"evidence":[{"source":"starting.pptx","page":1}],
         "assign":[{"shape":s.shapes.title.shape_id,"idx":0},{"shape":s.placeholders[1].shape_id,"idx":1}]}]})

if __name__=="__main__":example(Path(sys.argv[1]))
