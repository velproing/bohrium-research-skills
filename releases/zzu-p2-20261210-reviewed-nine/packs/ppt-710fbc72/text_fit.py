import shutil, subprocess
from pathlib import Path

def font_file(name):
    fc=shutil.which('fc-match')
    if fc:
        try:
            q=subprocess.run([fc,'-f','%{file}\n%{family}',name or 'sans'],capture_output=True,text=True,timeout=8)
            lines=q.stdout.splitlines()
            if q.returncode==0 and lines and Path(lines[0]).is_file(): return lines[0], lines[1] if len(lines)>1 else ''
        except Exception: pass
    candidates=[Path('C:/Windows/Fonts/arial.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    for p in candidates:
        if p.is_file(): return str(p),'fallback'
    return None,None

def text_checks(prs):
    """Conservative approximation, not a PowerPoint layout engine; uncertainty is explicit."""
    checks=[]
    try: from PIL import ImageFont
    except ImportError: return [{'check':'text overflow estimation','result':'unknown','reason':'Pillow unavailable; render and inspect'}]
    for si,slide in enumerate(prs.slides,1):
        for hi,shape in enumerate(slide.shapes):
            if not shape.has_text_frame or not shape.text.strip(): continue
            tf=shape.text_frame
            width=(shape.width-tf.margin_left-tf.margin_right)/914400*72
            height=(shape.height-tf.margin_top-tf.margin_bottom)/914400*72
            if width<=0 or height<=0:
                checks.append({'slide':si,'shape':hi,'result':'fail','reason':'text area has nonpositive size'});continue
            used=0.; assumptions=[]; unavailable=False
            for para in tf.paragraphs:
                runs=list(para.runs); maxpt=max([r.font.size.pt for r in runs if r.font.size]+[para.font.size.pt if para.font.size else 0])
                if not maxpt:
                    maxpt=24.; assumptions.append('inherited font size unknown; assumed 24 pt')
                family=next((r.font.name for r in runs if r.font.name),None) or para.font.name
                path,matched=font_file(family)
                if not path: unavailable=True;break
                if not family or (matched and family.lower() not in matched.lower()): assumptions.append('font resolved to '+str(matched)+'; exact metrics not established')
                font=ImageFont.truetype(path,max(1,round(maxpt*2)))
                maxw=width*2
                lines=1; current=''
                for word in para.text:
                    if word=='\n': lines+=1;current='';continue
                    candidate=current+word
                    if current and font.getlength(candidate)>maxw: lines+=1;current=word
                    else: current=candidate
                used+=lines*maxpt*1.2
                if para.space_before: used+=para.space_before.pt
                if para.space_after: used+=para.space_after.pt
            state='unknown' if unavailable else ('fail' if used>height else ('estimated' if assumptions else 'pass'))
            checks.append({'slide':si,'shape':hi,'result':state,'available_height_pt':round(height,1),'estimated_height_pt':round(used,1),'assumptions':list(dict.fromkeys(assumptions)),'reason':'Approximate only; inspect rendered slide.'})
            if shape.left<0 or shape.top<0 or shape.left+shape.width>prs.slide_width or shape.top+shape.height>prs.slide_height:
                checks.append({'slide':si,'shape':hi,'result':'fail','reason':'text shape extends beyond slide canvas'})
    return checks

