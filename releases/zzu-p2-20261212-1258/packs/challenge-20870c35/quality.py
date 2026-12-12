import json, math, hashlib, subprocess, shutil, zipfile, re
from pathlib import Path

def template_parts(path):
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if n.startswith(('ppt/slideMasters/', 'ppt/slideLayouts/', 'ppt/theme/')) and n.endswith('.xml'))
        return {n:hashlib.sha256(z.read(n)).hexdigest() for n in names}

def compare_template(source, result):
    try:
        expected=template_parts(source); actual=template_parts(result)
        changed=[n for n,v in expected.items() if actual.get(n)!=v]
        return {'check':'master, layout and theme XML retained', 'result':'pass' if expected and not changed else 'fail', 'source_parts':len(expected), 'changed_or_missing':changed}
    except Exception as e: return {'check':'master, layout and theme XML retained','result':'unknown','detail':str(e)}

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

def replace_across_runs(shape, old, new):
    if not old or not shape.has_text_frame: raise ValueError('nonempty old text and a text shape are required')
    paras=[]
    for paragraph in shape.text_frame.paragraphs:
        runs=list(paragraph.runs); full=''.join(r.text for r in runs)
        pos=full.find(old)
        while pos>=0:
            paras.append((runs,full,pos));pos=full.find(old,pos+1)
    if len(paras)!=1: raise ValueError('old text must occur exactly once within a paragraph')
    runs,full,start=paras[0]; end=start+len(old); offsets=[]; at=0
    for r in runs: offsets.append((at,at+len(r.text)));at+=len(r.text)
    touched=[i for i,(a,b) in enumerate(offsets) if b>start and a<end]
    if not touched: raise ValueError('no editable runs')
    first,last=touched[0],touched[-1]
    left=runs[first].text[:start-offsets[first][0]]
    right=runs[last].text[end-offsets[last][0]:]
    if first==last: runs[first].text=left+new+right
    else:
        runs[first].text=left+new
        for i in range(first+1,last): runs[i].text=''
        runs[last].text=right
    return {'original':old,'replacement':new,'runs_touched':len(touched),'format_note':'replacement inherits first touched run formatting; unaffected runs retained'}

def check_evidence(entries, base, *, complete_statement=False):
    from answer_numbers import enclosing_context
    import hashlib
    checks=[]
    for e in entries:
        file=e.get('file') or e.get('source_file'); quote=e.get('quote'); page=e.get('page')
        row={'file':file,'page':page,'quote':quote,'result':'unknown'}
        if not file or not quote:
            row['reason']='file and quote required'; checks.append(row); continue
        path=Path(file)
        if not path.is_absolute(): path=Path(base)/path
        if not path.resolve().is_relative_to(Path(base).resolve()):
            row['reason']='source location is outside the case directory'; checks.append(row); continue
        if not path.is_file(): row['reason']='source file not found'; checks.append(row); continue
        try:
            bounds=None
            if path.suffix.lower()=='.pdf':
                exe=shutil.which('pdftotext')
                if type(page) is not int or page < 1: row['reason']='PDF quote verification requires a positive physical page number'; checks.append(row); continue
                if exe:
                    q=subprocess.run([exe,'-f',str(page),'-l',str(page),'-layout',str(path),'-'],capture_output=True,timeout=30)
                    if q.returncode: row['reason']='PDF text extraction failed'; checks.append(row);continue
                    text=q.stdout.decode('utf-8',errors='replace')
                else:
                    from pypdf import PdfReader
                    document=PdfReader(path)
                    if page>len(document.pages): row.update(result='fail',reason='Physical page outside source');checks.append(row);continue
                    text=document.pages[page-1].extract_text() or ''
                context=text
            elif path.suffix.lower()=='.pptx':
                from pptx import Presentation
                slide_locator=re.fullmatch(r'slide\s+(\d+)',str(e.get('locator','')).strip(),re.I)
                if not slide_locator:
                    row['reason']='Provide a 1-based slide N locator'; checks.append(row); continue
                prs=Presentation(path)
                number=int(slide_locator[1])
                if not 1<=number<=len(prs.slides):
                    row.update(result='fail',reason='Slide outside source deck'); checks.append(row); continue
                slide=prs.slides[number-1]
                fragments=[]
                for shape in slide.shapes:
                    if shape.has_text_frame: fragments.append(shape.text)
                    if shape.has_table:
                        fragments.extend(cell.text for cell in shape.table.iter_cells())
                text='\n'.join(fragments)
                context=text
                bounds=(0,len(text))
                row['locator']=e['locator']
            elif path.suffix.lower() in ('.txt','.md','.json','.csv'):
                text=path.read_text(encoding='utf-8-sig')
                context=text
                locator=str(e.get('locator','')).strip()
                row['locator']=locator
                line_range=re.fullmatch(r'lines?\s+(\d+)(?:\s*[-–]\s*(\d+))?',locator,re.I)
                if line_range:
                    lo=int(line_range[1]); hi=int(line_range[2] or lo)
                    lines=text.splitlines(keepends=True)
                    if not 1<=lo<=hi<=len(lines):
                        row['result']='fail'; row['reason']='locator outside source'; checks.append(row); continue
                    start=sum(map(len,lines[:lo-1]))
                    text=''.join(lines[lo-1:hi])
                    bounds=(start,start+len(text))
                elif path.suffix.lower()=='.md' and locator.lower().startswith('section:'):
                    lines=text.splitlines()
                    name=locator.split(':',1)[1].strip()
                    headings=[(i,len(m[1]),m[2].strip()) for i,line in enumerate(lines)
                              if (m:=re.match(r'^(#{1,6})\s+(.+?)\s*#*$',line))]
                    matches=[(i,level) for i,level,title in headings if title==name]
                    if len(matches)!=1:
                        row.update(result='fail',reason='Missing or ambiguous section heading'); checks.append(row); continue
                    start,level=matches[0]
                    end=next((i for i,lvl,_ in headings if i>start and lvl<=level),len(lines))
                    text='\n'.join(lines[start+1:end])
                    context=text
                    bounds=(0,len(text))
                else:
                    row['reason']='Unsupported locator; page or source region needs review'; checks.append(row); continue
            else: row['reason']='source format requires manual verification'; checks.append(row);continue
            snippet=' '.join(quote.split())
            row['result']='pass' if snippet in ' '.join(text.split()) else 'fail'
            row['method']='exact text match after whitespace normalization'
            row['source_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            if row['result']=='pass':
                row['source_contexts']=enclosing_context(' '.join(context.split()),snippet)
            if complete_statement and row['result']=='pass':
                # Retain the original sentence boundaries, including wrapped PDF lines.
                # Requiring the entire sentence avoids clipping a negation or qualifier.
                lower,upper=bounds or (0,len(context))
                start=0
                matched=False
                for stop in re.finditer(r'(?<=[。！？])|(?<=[.!?])\s+|\n\s*\n|\Z',context):
                    sentence=context[start:stop.start()]
                    lo=start+len(sentence)-len(sentence.lstrip())
                    hi=start+len(sentence.rstrip())
                    if lower<=lo<hi<=upper and ' '.join(sentence.split())==snippet:
                        matched=True
                        break
                    start=stop.end()
                if not matched or (path.suffix.lower()!='.pdf' and bounds is None):
                    row['result']='fail'
                    row['reason']='decision context needs a complete source statement and a precise page or line locator'
                row['method']='complete source statement at cited location'
        except Exception as ex: row['reason']='Source verification failed: '+type(ex).__name__
        checks.append(row)
    return checks
