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
def text(x,y,s,size=26,color='#12334A'):
    return f'<text x="{x}" y="{y}" font-family="Noto Sans CJK TC" font-size="{size}" fill="{color}">{escape(s)}</text>'
def rect(x,y,w,h,fill='#E8F3F2'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#D1E1E2" stroke-width="2"/>'
def line(x,y,X,Y,color='#007F83'):
    return f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{color}" stroke-width="4"/>'
def circle(x,y,r=8):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#007F83"/>'
def arrow(x,y,X,Y):
    return line(x,y,X,Y)+f'<polygon points="{X},{Y} {X-15},{Y-8} {X-15},{Y+8}" fill="#007F83"/>'
def wrap(body):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720"><rect width="1280" height="720" fill="#FFFFFF"/>'+body+'</svg>'
def marker(kind,name,payload,fallback):
    payload=dict(payload,name=name)
    return f'<g id="{name}" data-pptx-replace-with="{kind}" data-pptx-native-authority="json"><metadata type="application/json">{escape(json.dumps(payload,ensure_ascii=False))}</metadata>{fallback}</g>'
def export(name,body,language='zh-Hant',native=False):
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)
        s=path/'slide.svg'; s.write_text(wrap(body),encoding='utf-8')
        out=O/(name+'.pptx')
        assert create_pptx_with_native_svg([s],out,resource_root=path,canvas_format='ppt169',transition=None,verbose=False,pptx_structure='flat',structure_name='Officer medical synthetic test',primary_language=language,native_objects=native,workers=1)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
            xml=E.fromstring(z.read('ppt/slides/slide1.xml'))
        p=Presentation(str(out))
        assert len(p.slides)==1 and abs(p.slide_width/p.slide_height-16/9)<0.001
        return out,xml,p
def texts(xml):
    return [x.text or '' for x in xml.findall('.//a:t',N)]

import subprocess,re,math,hashlib,io
from fontTools.ttLib import TTFont
from PIL import Image
from language_tags import office_language_tag
assert office_language_tag('zh-Hant')=='zh-TW'
FONT='Noto Sans CJK TC'
STYLE={'background':'#FFFFFF','navy':'#12334A','teal':'#007F83','red':'#B42332','font':FONT,'canvas':[1280,720]}
SOURCE='來源：自建模擬資料，非臨床研究或正式準則'
FONTINFO=subprocess.check_output(['fc-match','-f','%{file}\n%{index}\n%{family}\n',FONT],text=True).splitlines()
assert len(FONTINFO)>=3 and FONT in FONTINFO[2],FONTINFO
font=TTFont(FONTINFO[0],fontNumber=int(FONTINFO[1]))
cmap=font.getBestCmap()
font.close()
def header(title,sub):
    return text(56,75,title,44)+text(56,127,sub,27,'#51616A')
def footer():
    return line(56,650,1224,650,'#D7E1E4')+text(56,682,SOURCE,18,'#51616A')
def normalize(s): return re.sub(r'\s+','',s)
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def notes(out,p,cue):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    for sh in p.slides[0].shapes:
        if sh.has_table:
            for i,row in enumerate(sh.table.rows):
                for j,cell in enumerate(row.cells):
                    for paragraph in cell.text_frame.paragraphs:
                        paragraph.alignment=PP_ALIGN.RIGHT if out.stem.endswith('omics') and i>0 and j>0 else PP_ALIGN.LEFT
                        for run in paragraph.runs:
                            run.font.name=FONT
                            run.font.size=Pt(18 if out.stem.endswith('omics') else 20)
                            run.font.bold=(i==0)
                            run.font.color.rgb=RGBColor.from_string('12334A')
        if sh.has_chart:
            chart=sh.chart
            for series in chart.series:
                series.format.fill.solid()
                series.format.fill.fore_color.rgb=RGBColor.from_string('007F83')
            for axis in [chart.category_axis,chart.value_axis]:
                axis.tick_labels.font.name=FONT
                axis.tick_labels.font.size=Pt(13)
                axis.tick_labels.font.color.rgb=RGBColor.from_string('12334A')
            chart.value_axis.minimum_scale=0
            chart.value_axis.maximum_scale=3
            chart.value_axis.major_unit=1
            if chart.has_title:
                for para in chart.chart_title.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.name=FONT
                        run.font.size=Pt(17)
                        run.font.color.rgb=RGBColor.from_string('12334A')
    tf=p.slides[0].notes_slide.notes_text_frame
    assert tf is not None
    tf.text='Notes\n'+cue+'\n\nSources\n'+SOURCE
    p.save(str(out))
    q=Presentation(str(out))
    assert cue in q.slides[0].notes_slide.notes_text_frame.text and SOURCE in q.slides[0].notes_slide.notes_text_frame.text
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        return E.fromstring(z.read('ppt/slides/slide1.xml')),q
def render_check(out,expected,x):
    names=texts(x)
    joined=normalize(' '.join(names))
    assert all(normalize(t) in joined for t in expected),(expected,names)
    missing=[c for c in set(''.join(names)) if not c.isspace() and ord(c) not in cmap]
    assert not missing,missing
    langs={t.get('lang') for t in x.iter() if t.get('lang')}
    assert 'zh-TW' in langs and not {'zh-Hant','zh-CN'} & langs,langs
    for run in x.findall('.//a:r',N):
        label=run.find('a:t',N)
        if label is not None and label.text and any('\u3400'<=c<='\u9fff' for c in label.text):
            prop=run.find('a:rPr',N)
            # Native table cells generated by the official builder can inherit the
            # language from paragraph defaults. Require TC at run or paragraph.
            if prop is not None and prop.get('lang') is not None:
                assert prop.get('lang')=='zh-TW', (label.text,prop.attrib)
    faces={t.get('typeface') for t in x.iter() if t.get('typeface')}
    assert FONT in faces,faces
    assert not x.findall('.//p:pic',N),'Unexpected whole-slide picture'
    pdf=out.with_suffix('.pdf');png=out.with_suffix('.png')
    with tempfile.TemporaryDirectory() as d:
        profile=pathlib.Path(d)/'profile'
        subprocess.run(['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(O),str(out)],check=True,timeout=90)
        raw=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
        assert all(normalize(t) in normalize(raw) for t in expected),(expected,raw)
        assert '\ufffd' not in raw,raw
        fonts=subprocess.check_output(['pdffonts',str(pdf)],text=True)
        assert 'notosanscjktc' in re.sub(r'[^a-z0-9]','',fonts.lower()),fonts
        font_rows=[r for r in fonts.splitlines()[2:] if r.strip()]
        assert font_rows and all(re.search(r'\byes\s+(?:yes|no)\s+(?:yes|no)\s+\d+\s+\d+\s*$',r) for r in font_rows),fonts
        bbox=pathlib.Path(d)/'bbox.html'
        subprocess.run(['pdftotext','-bbox-layout',str(pdf),str(bbox)],check=True,timeout=30)
        pages=E.parse(bbox).findall('.//{*}page');assert len(pages)==1
        page=pages[0];W,H=map(float,[page.get('width'),page.get('height')])
        assert abs(W/H-16/9)<.01
        boxes=[]
        for ln in page.findall('.//{*}line'):
            for word in ln.findall('{*}word'):
                val=''.join(word.itertext())
                b=tuple(float(word.get(k)) for k in ('xMin','yMin','xMax','yMax'))
                assert -0.3<=b[0]<b[2]<=W+.3 and -.3<=b[1]<b[3]<=H+.3,(val,b,W,H)
                boxes.append((val,b))
        overlaps=[]
        for i,(a,b) in enumerate(boxes):
            for c,e in boxes[i+1:]:
                if min(b[2],e[2])-max(b[0],e[0])>1.2 and min(b[3],e[3])-max(b[1],e[1])>1.2:
                    overlaps.append((a,c))
        assert not overlaps,overlaps
        subprocess.run(['pdftoppm','-scale-to','1280','-png','-singlefile',str(pdf),str(png.with_suffix(''))],check=True,timeout=30)
        with Image.open(png) as im:
            assert im.size==(1280,720);im.load();assert len(im.getcolors(maxcolors=1000000))>10
    return {'slide_count':1,'canvas':'16:9','font':FONT,'glyph_coverage':'PASS','embedded_pdf_fonts':len(font_rows),'office_languages':sorted(langs),'rendered_word_boxes':len(boxes),'text_overlaps':overlaps,'out_of_bounds':0,'editable_text':True,'notes':'PASS'}
def pa_study():
    data={'groups':['模擬 A 組','模擬 B 組'],'n':[40,40],'change':[-6,-2],'unit':'mmHg','followup':'12 週'}
    title='PA 模擬研究：兩組血壓變化'
    sub='假設研究設計與結果，僅用於簡報測試'
    body=header(title,sub)
    body+=text(56,213,'研究設計',32)+line(56,230,410,230,'#007F83')
    for yy,lab in [(292,'假設隨機分組'),(366,'每組 40 人'),(440,'追蹤 12 週')]:
        body+=text(66,yy,lab,29)
    body+=line(430,192,430,552,'#D7E1E4')
    body+=text(482,213,'收縮壓平均變化（mmHg）',32)+line(482,230,1224,230,'#007F83')
    # Common 0-to-negative scale with visible zero. Right edge zero.
    axis=1090
    body+=line(axis,270,axis,505,'#12334A')
    for i,(lab,v) in enumerate(zip(data['groups'],data['change'])):
        y=305+116*i;a=abs(v)*67
        body+=text(485,y+31,lab,26)
        body+=f'<rect x="{axis-a}" y="{y}" width="{a}" height="58" fill="{["#007F83","#A2B4BB"][i]}"/>'
        body+=text(1112,y+36,f'{v} mmHg',23)
    body+=text(1075,548,'0',23)+text(56,606,'僅描述模擬變化，未檢定組間差異',26,'#B42332')+footer()
    out,x,p=export('medppt_pa',body)
    expected=[title,sub,'研究設計','每組 40 人','追蹤 12 週','收縮壓平均變化（mmHg）','模擬 A 組','模擬 B 組','-6 mmHg','-2 mmHg','僅描述模擬變化，未檢定組間差異',SOURCE]
    x,p=notes(out,p,'比較兩組平均變化時，不能在沒有信賴區間及檢定的情況下推論療效。')
    assert len(x.findall('.//p:sp',N))>=12
    return {'input':data,'sha256':digest(data),'checks':render_check(out,expected,x)}
def guideline():
    title='AKI 與 CKD 準則比較版型'
    sub='假設文件 A、B，不代表任何學會正式建議'
    rows=[['適用族群','急性腎損傷','慢性腎臟病'],['評估時點','依假設文件 A','依假設文件 B'],['證據等級','未提供','未提供'],['建議強度','未提供','未提供']]
    columns=['比較項目','假設文件 A','假設文件 B']
    tab={'schema':'ppt-master.semantic-table.v2','x':56,'y':194,'width':1168,'height':350,'columns':columns,'rows':rows,'style':{'font_family':FONT}}
    fallback=rect(56,194,1168,350)+text(90,235,'比較項目',26)
    body=header(title,sub)+marker('table','guideline-table',tab,fallback)+text(56,606,'正式使用前須核對文件版本、適用族群與原文推薦',26,'#B42332')+footer()
    out,x,p=export('medppt_guideline',body,native=True)
    x,p=notes(out,p,'這是空白比較框架。正式演講應查證原文及推薦強度，不得把此頁當成臨床指引。')
    t=[sh.table for sh in p.slides[0].shapes if sh.has_table]
    assert len(t)==1
    assert [[t[0].cell(i,j).text for j in range(3)] for i in range(5)]==[columns]+rows
    data={'columns':columns,'rows':rows,'status':'fictional template'}
    expected=[title,sub,*columns,'適用族群','急性腎損傷','慢性腎臟病','證據等級','未提供','建議強度','正式使用前須核對文件版本、適用族群與原文推薦',SOURCE]
    return {'input':data,'sha256':digest(data),'native_table':True,'checks':render_check(out,expected,x)}
def omics():
    title='OMICS：陰性與陽性結果均完整保留'
    sub='FDR < 0.05 為分類門檻，不作為繪圖驗收條件'
    proteins=['P01','P02','P03','P04','P05','P06']
    null=[.20,.32,.48,.55,.68,.86];positive=[.01,.03,.48,.55,.68,.86]
    assert len(proteins)==len(null)==len(positive) and all(0<v<=1 for v in null+positive)
    counts=[sum(v<.05 for v in a) for a in [null,positive]]
    assert counts==[0,2]
    chart={'x':56,'y':218,'width':570,'height':330,'type':'column','title':'顯著蛋白質數','categories':['陰性情境','陽性情境'],'series':[{'name':'顯著蛋白質數','values':counts}],'show_legend':False,'style':{'font_family':FONT}}
    columns=['蛋白質','陰性 FDR','陽性 FDR']
    rows=[[k,f'{n:.2f}',f'{p:.2f}'] for k,n,p in zip(proteins,null,positive)]
    tab={'schema':'ppt-master.semantic-table.v2','x':655,'y':190,'width':569,'height':385,'columns':columns,'rows':rows,'style':{'font_family':FONT}}
    body=header(title,sub)
    body+=marker('chart','omics-count-chart',chart,rect(56,218,570,330)+text(80,260,'顯著蛋白質數',28)+rect(425,350,100,150))
    body+=marker('table','omics-fdr-table',tab,rect(655,190,569,385)+text(680,230,'所有模擬蛋白質 FDR',26))
    body+=text(56,608,'陰性 0/6     陽性 2/6     完整保留 12 筆 FDR',26,'#007F83')+footer()
    out,x,p=export('medppt_omics',body,native=True)
    x,p=notes(out,p,'零顯著結果也是有效資料。圖中計數來自右側全部 12 筆模擬 FDR，並非生物學發現。')
    tables=[sh.table for sh in p.slides[0].shapes if sh.has_table]
    charts=[sh.chart for sh in p.slides[0].shapes if sh.has_chart]
    assert len(tables)==len(charts)==1
    t=tables[0]
    assert [[t.cell(i,j).text for j in range(3)] for i in range(7)]==[columns]+rows
    assert list(charts[0].series[0].values)==counts
    with zipfile.ZipFile(out) as z:
        names=[n for n in z.namelist() if n.startswith('ppt/embeddings/') and n.endswith('.xlsx')]
        assert len(names)==1
        with zipfile.ZipFile(io.BytesIO(z.read(names[0]))) as book:
            xml=E.fromstring(book.read('xl/worksheets/sheet1.xml'))
            numeric=[float(v.text) for c in xml.findall('.//{*}c') if c.get('t','n')=='n' for v in c.findall('{*}v')]
            assert numeric==[0,2],numeric
    data={'protein':proteins,'null_fdr':null,'positive_fdr':positive,'threshold':.05,'counts':counts}
    expected=[title,sub,*columns,*proteins,'陰性 0/6','陽性 2/6','完整保留 12 筆 FDR',SOURCE]+[t for row in rows for t in row]
    return {'input':data,'sha256':digest(data),'native_chart':True,'native_table':True,'embedded_workbook_values':counts,'checks':render_check(out,expected,x)}
results={}
for name,fn,output in [('PA clinical research',pa_study,'medppt_pa'),('AKI CKD guideline',guideline,'medppt_guideline'),('OMICS null and positive',omics,'medppt_omics')]:
    try:
        details=fn()
        results[name]={'status':'PASS',**details}
    except Exception as e:
        traceback.print_exc()
        results[name]={'status':'FAIL','detail':str(e)[:900] or type(e).__name__}
        for ext in ['pptx','pdf','png']:(O/(output+'.'+ext)).unlink(missing_ok=True)
    print(name,results[name],flush=True)
(O/'verification.json').write_text(json.dumps({'edition':'MEDPPT Officer v1.0.1','upstream':'v8.5.1','style':STYLE,'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
