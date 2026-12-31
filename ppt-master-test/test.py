"""Self-written synthetic test only; no patient records or model calls."""
import sys, pathlib, tempfile, zipfile, json, traceback, os
from xml.etree import ElementTree as E
from xml.sax.saxutils import escape
O=pathlib.Path('/output')
roots=list(pathlib.Path('/opt/release').rglob('SKILL.md'))
roots=[p.parent for p in roots if (p.parent/'scripts/svg_to_pptx.py').is_file()]
assert len(roots)==1, roots
root=roots[0]
sys.path.insert(0,str(root/'scripts'))
from attribution_guard import require_skill_integrity
require_skill_integrity()
from svg_to_pptx.pptx_package.builder import create_pptx_with_native_svg
from pptx import Presentation
N={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
def text(x,y,s,size=26,color='#17364D'):
    return f'<text x="{x}" y="{y}" font-family="Noto Sans CJK TC" font-size="{size}" fill="{color}">{escape(s)}</text>'
def rect(x,y,w,h,fill='#E8F3F7'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#2D728F" stroke-width="2"/>'
def line(x,y,X,Y,color='#245E75'):
    return f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{color}" stroke-width="4"/>'
def circle(x,y,r=8):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#0D766E"/>'
def arrow(x,y,X,Y):
    return line(x,y,X,Y)+f'<polygon points="{X},{Y} {X-15},{Y-8} {X-15},{Y+8}" fill="#245E75"/>'
def wrap(body):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720"><rect width="1280" height="720" fill="#FFFFFF"/>'+body+'</svg>'
def marker(kind,name,payload,fallback):
    payload=dict(payload,name=name)
    return f'<g id="{name}" data-pptx-replace-with="{kind}" data-pptx-native-authority="json"><metadata type="application/json">{escape(json.dumps(payload,ensure_ascii=False))}</metadata>{fallback}</g>'
def export(name,body,language='en-US',native=False):
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)
        s=path/'slide.svg'; s.write_text(wrap(body),encoding='utf-8')
        out=O/(name+'.pptx')
        assert create_pptx_with_native_svg([s],out,resource_root=path,canvas_format='ppt169',transition=None,verbose=False,pptx_structure='flat',structure_name='Synthetic medical smoke',primary_language=language,native_objects=native,workers=1)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
            xml=E.fromstring(z.read('ppt/slides/slide1.xml'))
        p=Presentation(str(out))
        assert len(p.slides)==1 and abs(p.slide_width/p.slide_height-16/9)<0.001
        return out,xml,p
def texts(xml):
    return [x.text or '' for x in xml.findall('.//a:t',N)]
def pa():
    body=text(60,75,'Primary aldosteronism | illustrative pathway',36)+text(60,125,'Synthetic schematic · not a clinical model',23)
    for x,label in [(75,'Aldosterone'),(470,'MR activation'),(860,'Renal response')]:
        body+=rect(x,260,300,120)+text(x+25,330,label,27)
    body+=arrow(375,320,470,320)+arrow(770,320,860,320)
    body+=rect(475,460,290,70,'#F2F6F8')+text(500,505,'MR antagonist',25)+line(620,460,620,380)
    out,x,p=export('pa_mechanism',body)
    assert all(t in texts(x) for t in ['Aldosterone','MR activation','Renal response','MR antagonist'])
    assert len(x.findall('.//p:sp',N))>=8 and not x.findall('.//p:pic',N)
    return 'Editable text, nodes and arrows verified in DrawingML; 16:9'
def forest():
    rows=[('Simulated A',0.72,0.55,0.94),('Simulated B',0.91,0.70,1.18),('Simulated C',1.05,0.81,1.36)]
    import math
    def pos(v): return 480+((math.log(v)-math.log(.5))/(math.log(1.5)-math.log(.5)))*450
    body=text(55,70,'AKI / SGLT2i | synthetic forest plot',36)+text(55,120,'Illustrative values only — no clinical inference',24)
    body+=line(pos(1),180,pos(1),530,'#A9B1B6')
    for i,(label,hr,lo,hi) in enumerate(rows):
        y=240+i*110
        body+=text(55,y+8,label,24)+line(pos(lo),y,pos(hi),y)+circle(pos(hr),y)+text(960,y+8,f'{hr:.2f} ({lo:.2f}–{hi:.2f})',22)
    for v in [.5,.75,1,1.25,1.5]: body+=text(pos(v)-15,580,str(v),20)
    body+=text(570,642,'Hazard ratio (log scale)',24)
    out,x,p=export('aki_forest',body)
    assert all(f'{a:.2f} ({b:.2f}–{c:.2f})' in texts(x) for _,a,b,c in rows)
    assert not x.findall('.//p:pic',N)
    return 'Editable forest plot shapes and exact synthetic HR/CI labels; no statistical estimation performed'
def native_data():
    # Documented JSON replacement contract; verify actual native objects and embedded workbook.
    rows=[['Group A','12'],['Group B','18']]
    chart={'x':60,'y':190,'width':600,'height':400,'type':'column','title':'Synthetic events','categories':['Group A','Group B'],'series':[{'name':'Events','values':[12,18]}],'show_legend':False,'style':{'font_family':'Noto Sans CJK TC'}}
    tab={'schema':'ppt-master.semantic-table.v2','x':720,'y':190,'width':500,'height':240,'columns':['Group','Events'],'rows':rows,'style':{'font_family':'Noto Sans CJK TC'}}
    body=text(55,70,'Synthetic data | native chart and table',36)+text(55,120,'Arbitrary counts, not clinical findings',24)
    body+=marker('chart','event-chart',chart,rect(60,190,600,400)+text(85,230,'Synthetic events',25)+rect(200,340,100,200)+rect(400,240,100,300)+text(190,570,'Group A',20)+text(390,570,'Group B',20))
    body+=marker('table','event-table',tab,rect(720,190,500,240)+text(740,230,'Group         Events',25)+text(740,300,'Group A       12',25)+text(740,370,'Group B       18',25))
    out,x,p=export('aki_native_data',body,native=True)
    assert x.findall('.//a:tbl',N) and x.findall('.//c:chart',N)
    with zipfile.ZipFile(out) as z:
        assert any(n.startswith('ppt/embeddings/') and n.endswith('.xlsx') for n in z.namelist())
        chart_parts=[z.read(n) for n in z.namelist() if n.startswith('ppt/charts/chart') and n.endswith('.xml')]
        assert any(b'12' in a and b'18' in a for a in chart_parts)
    assert all(any(sh.has_table and sh.table.cell(1,1).text=='12' and sh.table.cell(2,1).text=='18' for sh in s.shapes) for s in p.slides)
    return 'Native table, native chart and embedded Excel verified'
def chinese():
    # Use the Taiwan Office locale, test the previous script-tag conversion, and render offline.
    import subprocess, re
    from fontTools.ttLib import TTFont
    from PIL import Image
    from language_tags import office_language_tag
    expected=['急性腎損傷與研究設計','模擬資料，僅供測試','研究族群','治療分組','結果評估']
    font_info=subprocess.check_output(['fc-match','-f','%{file}\\n%{index}\\n%{family}\\n','Noto Sans CJK TC'],text=True).splitlines()
    assert len(font_info)>=3 and 'Noto Sans CJK TC' in font_info[2],font_info
    font=TTFont(font_info[0],fontNumber=int(font_info[1]))
    cmap=font.getBestCmap()
    clauses=''.join(expected)
    missing=[c for c in sorted(set(clauses)) if not c.isspace() and ord(c) not in cmap]
    assert not missing, f'missing glyphs: {missing}'
    font.close()
    assert office_language_tag('zh-Hant')=='zh-TW'
    body=text(75,90,expected[0],46)+text(75,150,expected[1],25)
    for i,t in enumerate(expected[2:]):
        y=230+130*i
        body+=rect(90,y,1050,90)+text(125,y+57,t,32)
    out,x,p=export('traditional_chinese',body,'zh-Hant')
    assert all(t in texts(x) for t in expected),texts(x)
    languages=sorted({n.get('lang') for n in x.iter() if n.get('lang')})
    print('OOXML languages:',languages)
    assert 'zh-TW' in languages and 'zh-Hant' not in languages and 'zh-CN' not in languages,languages
    for run in x.findall('.//a:r',N):
        label=run.find('a:t',N)
        if label is not None and label.text and any(ord(c)>127 for c in label.text):
            props=run.find('a:rPr',N)
            assert props is not None and props.get('lang')=='zh-TW',(label.text,props.attrib if props is not None else None)
    faces=sorted({n.get('typeface') for n in x.iter() if n.get('typeface')})
    print('OOXML font faces:',faces)
    assert 'Noto Sans CJK TC' in faces,faces
    assert not x.findall('.//p:pic',N), 'Unexpected flattened slide'
    pdf=O/'traditional_chinese.pdf'
    png=O/'traditional_chinese.png'
    with tempfile.TemporaryDirectory() as d:
        profile=pathlib.Path(d)/'lo_profile'
        subprocess.run(['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(O),str(out)],check=True,timeout=90)
        assert pdf.is_file()
        raw=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
        normalize=lambda s: re.sub(r'\s+','',s)
        print('PDF text:',raw.strip())
        assert all(normalize(t) in normalize(raw) for t in expected),raw
        assert '\ufffd' not in raw,'Replacement glyph found'
        fonts=subprocess.check_output(['pdffonts',str(pdf)],text=True)
        print('PDF fonts:',fonts)
        normalized_fonts=re.sub(r'[^a-z0-9]','',fonts.lower())
        assert 'notosanscjktc' in normalized_fonts,fonts
        font_rows=[row for row in fonts.splitlines()[2:] if row.strip()]
        assert font_rows and all(re.search(r'\byes\s+(?:yes|no)\s+(?:yes|no)\s+\d+\s+\d+\s*$',row) for row in font_rows),fonts
        bbox=pathlib.Path(d)/'bbox.html'
        subprocess.run(['pdftotext','-bbox-layout',str(pdf),str(bbox)],check=True,timeout=30)
        b=E.parse(bbox)
        pages=b.findall('.//{*}page'); assert len(pages)==1
        page=pages[0]
        W,H=float(page.get('width')),float(page.get('height'))
        assert abs(W/H-16/9)<0.01,(W,H)
        lines=page.findall('.//{*}line')
        assert lines
        boxes=[]
        for ln in lines:
            val=''.join(''.join(w.itertext()) for w in ln.findall('{*}word'))
            coords=tuple(float(ln.get(k)) for k in ('xMin','yMin','xMax','yMax'))
            print('PDF line bbox:',val,coords)
            assert 0<=coords[0]<coords[2]<=W and 0<=coords[1]<coords[3]<=H,(val,coords,W,H)
            boxes.append((val,*coords))
        # Combine lines at the same height (some PDF CJK words are segmented)
        rows=[]
        for box in sorted(boxes,key=lambda q:(q[2],q[1])):
            if rows and abs(rows[-1][0][2]-box[2])<4:
                rows[-1].append(box)
            else: rows.append([box])
        assert len(rows)==5,rows
        for i,g in enumerate(rows):
            label=''.join(q[0] for q in sorted(g,key=lambda q:q[1]))
            assert normalize(expected[i])==normalize(label),(expected[i],label)
            if i:
                assert max(q[4] for q in rows[i-1])<min(q[2] for q in g),(rows[i-1],g)
            if i>=2:
                # Expected panel bounds: source SVG pixels scaled to actual PDF points.
                top=(230+130*(i-2))*H/720
                bottom=top+90*H/720
                assert min(q[2] for q in g)>=top-3 and max(q[4] for q in g)<=bottom+3,(g,top,bottom)
        subprocess.run(['pdftoppm','-scale-to','1280','-png','-singlefile',str(pdf),str(png.with_suffix(''))],check=True,timeout=30)
        with Image.open(png) as im:
            assert im.size==(1280,720),im.size
            im.load()
            assert len(im.getcolors(maxcolors=1000000))>10,'Blank or invalid preview'
    return 'zh-TW Office tag, all 5 editable Traditional Chinese strings, installed Noto Sans CJK TC glyph coverage, embedded PDF font, offline 16:9 render, exact PDF text, 5 non-overlapping text rows within page/panels, PNG verified'
results={}
for name,fn,output in [('PA mechanism',pa,'pa_mechanism'),('AKI forest plot',forest,'aki_forest'),('Native chart/table',native_data,'aki_native_data'),('Traditional Chinese',chinese,'traditional_chinese')]:
    try:
        results[name]={'status':'PASS','detail':fn()}
    except Exception as e:
        traceback.print_exc()
        results[name]={'status':'FAIL','detail':str(e)[:400]}
        (O/(output+'.pptx')).unlink(missing_ok=True)
        if output=='traditional_chinese':
            (O/'traditional_chinese.pdf').unlink(missing_ok=True)
            (O/'traditional_chinese.png').unlink(missing_ok=True)
    print(name,results[name],flush=True)
(O/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
,row) for row in font_rows),fonts
        bbox=pathlib.Path(d)/'bbox.html'
        subprocess.run(['pdftotext','-bbox-layout',str(pdf),str(bbox)],check=True,timeout=30)
        b=E.parse(bbox)
        pages=b.findall('.//{*}page'); assert len(pages)==1
        page=pages[0]
        W,H=float(page.get('width')),float(page.get('height'))
        assert abs(W/H-16/9)<0.01,(W,H)
        lines=page.findall('.//{*}line')
        assert lines
        boxes=[]
        for ln in lines:
            val=''.join(''.join(w.itertext()) for w in ln.findall('{*}word'))
            coords=tuple(float(ln.get(k)) for k in ('xMin','yMin','xMax','yMax'))
            print('PDF line bbox:',val,coords)
            assert 0<=coords[0]<coords[2]<=W and 0<=coords[1]<coords[3]<=H,(val,coords,W,H)
            boxes.append((val,*coords))
        # Combine lines at the same height (some PDF CJK words are segmented)
        rows=[]
        for box in sorted(boxes,key=lambda q:(q[2],q[1])):
            if rows and abs(rows[-1][0][2]-box[2])<4:
                rows[-1].append(box)
            else: rows.append([box])
        assert len(rows)==5,rows
        for i,g in enumerate(rows):
            label=''.join(q[0] for q in sorted(g,key=lambda q:q[1]))
            assert normalize(expected[i])==normalize(label),(expected[i],label)
            if i:
                assert max(q[4] for q in rows[i-1])<min(q[2] for q in g),(rows[i-1],g)
            if i>=2:
                # Expected panel bounds: source SVG pixels scaled to actual PDF points.
                top=(230+130*(i-2))*H/720
                bottom=top+90*H/720
                assert min(q[2] for q in g)>=top-3 and max(q[4] for q in g)<=bottom+3,(g,top,bottom)
        subprocess.run(['pdftoppm','-scale-to','1280','-png','-singlefile',str(pdf),str(png.with_suffix(''))],check=True,timeout=30)
        with Image.open(png) as im:
            assert im.size==(1280,720),im.size
            im.load()
            assert len(im.getcolors(maxcolors=1000000))>10,'Blank or invalid preview'
    return 'zh-TW Office tag, all 5 editable Traditional Chinese strings, installed Noto Sans CJK TC glyph coverage, embedded PDF font, offline 16:9 render, exact PDF text, 5 non-overlapping text rows within page/panels, PNG verified'
results={}
for name,fn,output in [('PA mechanism',pa,'pa_mechanism'),('AKI forest plot',forest,'aki_forest'),('Native chart/table',native_data,'aki_native_data'),('Traditional Chinese',chinese,'traditional_chinese')]:
    try:
        results[name]={'status':'PASS','detail':fn()}
    except Exception as e:
        traceback.print_exc()
        results[name]={'status':'FAIL','detail':str(e)[:400]}
        (O/(output+'.pptx')).unlink(missing_ok=True)
        if output=='traditional_chinese':
            (O/'traditional_chinese.pdf').unlink(missing_ok=True)
            (O/'traditional_chinese.png').unlink(missing_ok=True)
    print(name,results[name],flush=True)
(O/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
