"""Create an explicitly synthetic source and normalized schematic input."""
import json,sys
from pathlib import Path

def main():
    root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
    lines=['SYNTHETIC interface demonstration only.',
           'Sensor measures the signal; Recorder stores the signal.',
           'Sensor sends a directed flow to Recorder.']
    (root/'materials.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    def evidence(line):return {'file':'materials.txt','line':line,'quote':lines[line-1]}
    spec={'kind':'editable_relationship_schematic','title':'Synthetic sensing flow','width_mm':160,
          'nodes':[{'id':key,'label':label,'evidence':evidence(2)} for key,label in [('sensor','Sensor'),('recorder','Recorder')]],
          'edges':[{'id':'signal','from':'sensor','to':'recorder','type':'flow','evidence':evidence(3)}]}
    for name,obj in [('case.json',{'case_id':'synthetic_demo','output_contract':['editable_source','export_artifact','content_map','exceptions']}),('spec.json',spec)]:
        (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
