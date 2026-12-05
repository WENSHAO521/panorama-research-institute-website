import docx, glob, os, re, copy, sys
from docx import Document
from docx.shared import Pt, Mm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC=os.environ.get('TEMPLATE_SRC','/tmp/tpl/src')  # original v1.1 structure docx files (git show fb15f80:public/templates/...)
OUT=sys.argv[1] if len(sys.argv)>1 else '/tmp/tpl/out'
os.makedirs(OUT, exist_ok=True)
INK=RGBColor(0x1F,0x23,0x26); BODY=RGBColor(0x5C,0x63,0x68); MUTED=RGBColor(0x8A,0x91,0x96); GHOST=RGBColor(0x8A,0x91,0x96); RED=INK
LANG={
 'EN':dict(ea='Calibri', ser='Georgia', lang='en-US', guide='Guidance — delete before submission', howto='How to use this template', instr='INSTRUCTIONS', delpage='Delete this page before you submit. Replace every [bracketed] placeholder, keep the heading order, and do not change the styles.', org='Panorama Research Institute', group='Panorama Scholarly Group', official='Official Template', issued='ISSUED BY', ver='VERSION', part='PART {n}', tno='TEMPLATE', site='research.panorama-sg.com'),
 'CN-TW':dict(ea='Microsoft JhengHei', ser_ea='PMingLiU', ser='Georgia', lang='zh-TW', guide='撰寫說明 — 提交前請刪除', howto='範本使用說明', instr='使用說明', delpage='提交前請刪除本頁。請替換所有［］內的提示文字，保持標題順序，勿更改樣式。', org='全景研究院', group='全景學術集團', official='官方範本', issued='發布機構', ver='版本', part='第{n}部分', tno='範本', site='research.panorama-sg.com'),
 'CN':dict(ea='Microsoft YaHei', ser_ea='SimSun', ser='Georgia', lang='zh-CN', guide='撰写说明 — 提交前请删除', howto='模板使用说明', instr='使用说明', delpage='提交前请删除本页。请替换所有［］内的提示文字，保持标题顺序，勿更改样式。', org='全景研究院', group='全景学术集团', official='官方模板', issued='发布机构', ver='版本', part='第{n}部分', tno='模板', site='research.panorama-sg.com'),
}
EN_NUM=['ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE','TEN','ELEVEN','TWELVE','THIRTEEN','FOURTEEN','FIFTEEN','SIXTEEN']
ZH_NUM=['〇','一','二','三','四','五','六','七','八','九','十','十一','十二','十三','十四','十五','十六']
def partlabel(L,n): return L['part'].format(n=EN_NUM[n] if L['lang']=='en-US' else ZH_NUM[n])
def text(el):
    out=[]
    for x in el.iter():
        if x.tag==qn('w:t'): out.append(x.text or '')
        elif x.tag in (qn('w:br'),qn('w:cr')): out.append('\n')
    return ''.join(out)
def parse(path):
    d=docx.Document(path); els=list(d.element.body.iterchildren())
    ps=[]; out=dict(details=[], sections=[])
    stage=0; pend=[]
    for el in els:
        tag=el.tag.split('}')[1]
        if tag=='p':
            t=text(el).strip()
            if not t: continue
            if stage==0: out['title']=t; stage=1
            elif stage==1: out['version']=t; stage=2
            elif stage==2: out['details_label']=t; stage=3
            elif stage==3: out['intro']=t; stage=4
            elif stage==4: out['structure_label']=t; stage=5
            else: pend.append(t)
        elif tag=='tbl':
            rows=[[ [l.strip() for p in c.findall(qn('w:p')) for l in text(p).split('\n') if l.strip()] for c in r.findall(qn('w:tc'))] for r in el.findall(qn('w:tr'))]
            if stage==3: out['details']=[(r[0][0], r[1][0]) for r in rows]
            elif stage>=5:
                lines=[l for r in rows for c in r for l in c]
                out['sections'].append(dict(title=pend[0] if pend else '', guide=pend[1] if len(pend)>1 else '', lines=lines)); pend=[]
    return out

def set_font(run_or_style, size=None, bold=None, color=None, ea=None, italic=None, latin='Calibri'):
    f=run_or_style.font
    if size: f.size=Pt(size)
    if bold is not None: f.bold=bold
    if italic is not None: f.italic=italic
    if color is not None: f.color.rgb=color
    rpr=run_or_style.element.get_or_add_rPr() if hasattr(run_or_style,'element') and run_or_style.element.tag.endswith('}r') else run_or_style.element.get_or_add_rPr()
    rf=rpr.find(qn('w:rFonts'))
    if rf is None: rf=OxmlElement('w:rFonts'); rpr.insert(0,rf)
    for a in ('w:asciiTheme','w:hAnsiTheme','w:eastAsiaTheme','w:cstheme'):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    rf.set(qn('w:ascii'),latin); rf.set(qn('w:hAnsi'),latin); rf.set(qn('w:cs'),latin)
    if ea: rf.set(qn('w:eastAsia'),ea)
def pborder(p, side='top', sz=24, color='111111', space=8):
    ppr=p._p.get_or_add_pPr(); b=ppr.find(qn('w:pBdr'))
    if b is None: b=OxmlElement('w:pBdr'); ppr.append(b)
    e=OxmlElement(f'w:{side}'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz)); e.set(qn('w:space'),str(space)); e.set(qn('w:color'),color); b.append(e)
def pshade(p, fill='F2F2F2'):
    ppr=p._p.get_or_add_pPr(); s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),fill); ppr.append(s)
def pind(p, left=0, right=0):
    p.paragraph_format.left_indent=Mm(left); p.paragraph_format.right_indent=Mm(right)
def field(p, instr, size=8, color=MUTED, ea='Calibri', latin='Consolas'):
    r=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'begin'); r._r.append(fc)
    r2=p.add_run(); it=OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text=instr; r2._r.append(it)
    r3=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'separate'); r3._r.append(fc)
    r4=p.add_run('1'); r5=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'end'); r5._r.append(fc)
    for r in (r,r2,r3,r4,r5): set_font(r,size=size,color=color,ea=ea,latin=latin)
def cell_border(cell, **kw):
    tcPr=cell._tc.get_or_add_tcPr(); b=OxmlElement('w:tcBorders')
    for side,(sz,color) in kw.items():
        e=OxmlElement(f'w:{side}'); e.set(qn('w:val'),'single' if sz else 'nil'); e.set(qn('w:sz'),str(sz)); e.set(qn('w:color'),color); b.append(e)
    tcPr.append(b)
def no_table_borders(t):
    tblPr=t._tbl.tblPr; b=OxmlElement('w:tblBorders')
    for side in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement(f'w:{side}'); e.set(qn('w:val'),'nil'); b.append(e)
    tblPr.append(b)

def mono(p, t, L, size=8, color=MUTED, bold=False):
    r=p.add_run(t); set_font(r,size=size,color=color,ea=L['ea'],latin='Consolas',bold=bold); return r
def serif(p, t, L, size, color=INK, bold=True):
    r=p.add_run(t); set_font(r,size=size,color=color,ea=L.get('ser_ea',L['ea']),latin=L['ser'],bold=bold); return r

def styles(doc, L):
    st=doc.styles
    n=st['Normal']; set_font(n,size=10,color=INK,ea=L['ea'])
    n.paragraph_format.space_after=Pt(6); n.paragraph_format.line_spacing=1.4
    rpr=n.element.get_or_add_rPr(); lg=OxmlElement('w:lang'); lg.set(qn('w:val'),L['lang']); lg.set(qn('w:eastAsia'),L['lang']); rpr.append(lg)
    sea=L.get('ser_ea',L['ea'])
    for name,size,sp_b,sp_a,color,bold in [('Title',34,0,4,INK,True),('Subtitle',19,0,10,MUTED,False),('Heading 1',19,0,14,INK,True),('Heading 2',13,14,6,INK,True),('Heading 3',11,10,4,INK,True)]:
        s=st[name]; set_font(s,size=size,bold=bold,color=color,ea=sea,italic=False,latin=L['ser'])
        s.paragraph_format.space_before=Pt(sp_b); s.paragraph_format.space_after=Pt(sp_a); s.paragraph_format.line_spacing=1.15
        s.paragraph_format.keep_with_next=True
        pp=s.element.get_or_add_pPr()
        ob=pp.find(qn('w:pBdr'))
        if ob is not None: pp.remove(ob)
        if name=='Heading 1':
            b=OxmlElement('w:pBdr'); e=OxmlElement('w:bottom'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'10'); e.set(qn('w:space'),'8'); e.set(qn('w:color'),'1F2326'); b.append(e); pp.append(b)
    from docx.enum.style import WD_STYLE_TYPE
    g=st.add_style('PRI Guidance', WD_STYLE_TYPE.PARAGRAPH); g.base_style=n
    set_font(g,size=9,color=BODY,ea=L['ea'],italic=True); g.paragraph_format.space_after=Pt(10); g.paragraph_format.line_spacing=1.35
    pp=g.element.get_or_add_pPr()
    s_=OxmlElement('w:shd'); s_.set(qn('w:val'),'clear'); s_.set(qn('w:color'),'auto'); s_.set(qn('w:fill'),'F1F2F2'); pp.append(s_)
    b=OxmlElement('w:pBdr')
    for side in ('top','left','bottom','right'):
        e=OxmlElement(f'w:{side}'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:space'),'6'); e.set(qn('w:color'),'F1F2F2'); b.append(e)
    pp.append(b)
    ind=OxmlElement('w:ind'); ind.set(qn('w:left'),'120'); ind.set(qn('w:right'),'120'); pp.append(ind)
    ph=st.add_style('PRI Placeholder', WD_STYLE_TYPE.PARAGRAPH); ph.base_style=n; set_font(ph,color=MUTED,ea=L['ea'])
    lab=st.add_style('PRI Label', WD_STYLE_TYPE.PARAGRAPH); lab.base_style=n; set_font(lab,size=8,color=MUTED,ea=L['ea'],latin='Consolas'); lab.paragraph_format.space_after=Pt(2); lab.paragraph_format.keep_with_next=True

def rule(doc, color='DADDDD', sz=6, after=6):
    p=doc.add_paragraph(); pborder(p,'bottom',sz,color,1); p.paragraph_format.space_after=Pt(after)
    r=p.add_run(); r.font.size=Pt(2); p.paragraph_format.line_spacing=Pt(2); return p

def cover(doc, d, L, kind, en_title):
    for _ in range(2): doc.add_paragraph()
    p=doc.add_paragraph(); p.add_run().add_picture(os.path.join(os.path.dirname(__file__),'form-logo-stacked.png'), width=Emu(1296000))
    for _ in range(7): doc.add_paragraph()
    cov=d['sections'][0]['lines'] if d['sections'] else []
    sub=[l for l in cov if 'YYYY' in l]
    p=doc.add_paragraph(style='PRI Label'); mono(p,(sub[0].strip('［］[]') if sub else L['tno']).upper() if L['lang']=='en-US' else (sub[0].strip('［］[]') if sub else L['tno']),L)
    p=doc.add_paragraph(style='Title'); p.add_run(kind)
    p=doc.add_paragraph(style='Subtitle'); p.add_run(en_title if L['lang']!='en-US' else 'Template')
    rule(doc,'1F2326',10,10)
    p=doc.add_paragraph(); r=p.add_run(d['intro'].split('. ')[0].rstrip('.')+'.' if L['lang']=='en-US' else d['intro'].split('。')[0]+'。'); set_font(r,size=10,color=BODY,ea=L['ea'])
    for _ in range(4): doc.add_paragraph()
    t=doc.add_table(rows=2, cols=2); no_table_borders(t)
    for c in t.rows[0].cells: cell_border(c, top=(6,'DADDDD'))
    mono(t.cell(0,0).paragraphs[0], L['issued'], L); p=t.cell(0,1).paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.RIGHT; mono(p, L['ver'], L)
    for c in t.rows[0].cells: c.paragraphs[0].paragraph_format.space_before=Pt(6)
    r=t.cell(1,0).paragraphs[0].add_run(f"{L['org']} · {L['group']}"); set_font(r,size=10,color=INK,ea=L['ea'])
    p=t.cell(1,1).paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.RIGHT; r=p.add_run(re.sub(r'^.*?(v\d)',r'\1',d['version'])); set_font(r,size=10,color=INK,ea=L['ea'])

def part_head(doc, L, n, title):
    p=doc.add_paragraph(style='PRI Label'); mono(p, partlabel(L,n), L)
    doc.add_paragraph(title, style='Heading 1')

def field_rows(doc, L, labels):
    t=doc.add_table(rows=0, cols=1); no_table_borders(t)
    for l in labels:
        c=t.add_row().cells[0]; cell_border(c, bottom=(6,'DADDDD'))
        p=c.paragraphs[0]; p.paragraph_format.space_before=Pt(6); p.paragraph_format.space_after=Pt(14)
        mono(p, l.strip('［］[]'), L)
    doc.add_paragraph()

def howto(doc, d, L):
    p=doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
    p=doc.add_paragraph(style='PRI Label'); mono(p, L['instr'], L)
    doc.add_paragraph(L['howto'], style='Heading 1')
    p=doc.add_paragraph(d['intro']); p.runs[0].font.color.rgb=BODY
    t=doc.add_table(rows=0, cols=2); no_table_borders(t)
    for k,v in d['details']:
        cells=t.add_row().cells
        for c in cells: cell_border(c, bottom=(6,'DADDDD'))
        mono(cells[0].paragraphs[0], k, L)
        r=cells[1].paragraphs[0].add_run(v); set_font(r,size=10,color=INK,ea=L['ea'])
        for c in cells: c.paragraphs[0].paragraph_format.space_before=Pt(5); c.paragraphs[0].paragraph_format.space_after=Pt(5)
        cells[0].width=Mm(50); cells[1].width=Mm(110)
    doc.add_paragraph()
    p=doc.add_paragraph(style='PRI Guidance'); p.add_run(L['delpage'])
    doc.add_paragraph(d['structure_label'], style='Heading 2')
    for i,s in enumerate(d['sections']):
        p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(3)
        mono(p, f"{i+1:02d}   ", L)
        r=p.add_run(s['title']); set_font(r,size=10,bold=True,ea=L['ea'])
        if s['guide']:
            r=p.add_run(f"   {s['guide']}"); set_font(r,size=9,color=BODY,ea=L['ea'])

def body(doc, d, L):
    n=0
    for idx,s in enumerate(d['sections']):
        if s['title']=='': continue
        n+=1
        p=doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE) if n==1 else None
        if n==1: p.paragraph_format.space_after=Pt(0)
        else: p.paragraph_format.space_before=Pt(14)
        part_head(doc, L, n, s['title'])
        if s['guide']:
            p=doc.add_paragraph(style='PRI Guidance'); mono(p, L['guide']+'\n', L, size=7.5)
            p.add_run(s['guide'])
        if idx==0:
            field_rows(doc, L, s['lines']); continue
        if s['title'].strip() in ('Table of Contents','目錄','目录'):
            p=doc.add_paragraph(); field(p,'TOC \\o "1-2" \\h \\z \\u',size=10,color=INK,ea=L['ea'],latin='Calibri')
            continue
        standard = all(not re.match(r'^[\[［]', l.strip()) for l in s['lines']) and s['lines']
        for l in s['lines']:
            doc.add_paragraph(l, style='Normal' if standard else 'PRI Placeholder')

def header_footer(doc, d, L, kind):
    sec=doc.sections[0]
    for sn in ('Header','Footer'):
        ts=doc.styles[sn].paragraph_format.tab_stops; ts.clear_all(); ts.add_tab_stop(Mm(160), 2)
    hp=sec.header.paragraphs[0]; hp.text=''
    hp.add_run().add_picture(os.path.join(os.path.dirname(__file__),'form-logo-wordmark.png'), width=Emu(1224000))
    mono(hp, '\t'+L['official'], L, size=8)
    pborder(hp,'bottom',6,'DADDDD',8)
    fp=sec.footer.paragraphs[0]; pborder(fp,'top',6,'DADDDD',8)
    mono(fp, f"{L['org']}  ·  {L['site']}  ·  {L['official']}", L, size=7.5)
    mono(fp, f"\t{kind} · ", L, size=7.5)
    field(fp,'PAGE',size=7.5,color=INK,ea=L['ea'])

def build(src, lang):
    d=parse(src); L=LANG[lang]
    fix=lambda t: t.replace('v1.1 (2026-10-05)','v1.2 (2026-12-05)').replace('v1.1（2026-10-05）','v1.2（2026-12-05）')
    d['version']=fix(d['version']); d['details']=[(k,fix(v)) for k,v in d['details']]
    kind=re.sub(r'\s*(Template|範本|范本|模板)\s*$','',d['title'])
    doc=Document()
    sec=doc.sections[0]; sec.page_width=Mm(210); sec.page_height=Mm(297)
    sec.left_margin=Mm(25); sec.right_margin=Mm(25); sec.top_margin=Mm(25); sec.bottom_margin=Mm(22)
    sec.header_distance=Mm(12); sec.footer_distance=Mm(10)
    styles(doc,L)
    en_title=re.sub(r'\s*Template\s*$','',parse(src.replace('_CN-TW.docx','_EN.docx').replace('_CN.docx','_EN.docx'))['title'])
    cover(doc,d,L,kind,en_title); howto(doc,d,L); body(doc,d,L); header_footer(doc,d,L,kind)
    cp=doc.core_properties; cp.title=d['title']; cp.author=L['org']; cp.comments=d['version']
    stg=doc.settings.element; uf=OxmlElement('w:updateFields'); uf.set(qn('w:val'),'true'); stg.append(uf)
    out=os.path.join(OUT, os.path.basename(src)); doc.save(out); return out

files=sorted(glob.glob(SRC+'/PRI_*.docx'))
only=os.environ.get('ONLY')
for f in files:
    if only and only not in f: continue
    lang=re.search(r'_(EN|CN-TW|CN)\.docx$',f).group(1)
    print(build(f,lang))
