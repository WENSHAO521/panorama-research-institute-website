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
INK=RGBColor(0x11,0x11,0x11); RED=RGBColor(0xD5,0x0F,0x1D); MUTED=RGBColor(0x5A,0x5A,0x5A); GHOST=RGBColor(0x8A,0x8A,0x8A)
LANG={
 'EN':dict(ea='Arial', lang='en-US', guide='Guidance · delete before submission', howto='How to use this template', delpage='Delete this page before you submit. Replace every [bracketed] placeholder, keep the heading order, and do not change the styles.', org='Panorama Research Institute', group='Panorama Scholarly Group', page='Page', cover_note='Official template', std='Standard text · do not alter'),
 'CN-TW':dict(ea='Microsoft JhengHei', lang='zh-TW', guide='撰寫說明・提交前請刪除', howto='範本使用說明', delpage='提交前請刪除本頁。請替換所有［］內的提示文字，保持標題順序，勿更改樣式。', org='全景研究院', group='全景學術集團', page='頁', cover_note='官方範本', std='標準文本・請勿修改'),
 'CN':dict(ea='Microsoft YaHei', lang='zh-CN', guide='撰写说明・提交前请删除', howto='模板使用说明', delpage='提交前请删除本页。请替换所有［］内的提示文字，保持标题顺序，勿更改样式。', org='全景研究院', group='全景学术集团', page='页', cover_note='官方模板', std='标准文本・请勿修改'),
}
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

def set_font(run_or_style, size=None, bold=None, color=None, ea=None, italic=None):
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
    rf.set(qn('w:ascii'),'Arial'); rf.set(qn('w:hAnsi'),'Arial'); rf.set(qn('w:cs'),'Arial')
    if ea: rf.set(qn('w:eastAsia'),ea)
def pborder(p, side='top', sz=24, color='111111', space=8):
    ppr=p._p.get_or_add_pPr(); b=ppr.find(qn('w:pBdr'))
    if b is None: b=OxmlElement('w:pBdr'); ppr.append(b)
    e=OxmlElement(f'w:{side}'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz)); e.set(qn('w:space'),str(space)); e.set(qn('w:color'),color); b.append(e)
def pshade(p, fill='F2F2F2'):
    ppr=p._p.get_or_add_pPr(); s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),fill); ppr.append(s)
def pind(p, left=0, right=0):
    p.paragraph_format.left_indent=Mm(left); p.paragraph_format.right_indent=Mm(right)
def field(p, instr, size=8, color=MUTED, ea='Arial'):
    r=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'begin'); r._r.append(fc)
    r2=p.add_run(); it=OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text=instr; r2._r.append(it)
    r3=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'separate'); r3._r.append(fc)
    r4=p.add_run('1'); r5=p.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'end'); r5._r.append(fc)
    for r in (r,r2,r3,r4,r5): set_font(r,size=size,color=color,ea=ea)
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

def styles(doc, L):
    st=doc.styles
    n=st['Normal']; set_font(n,size=10.5,color=INK,ea=L['ea'])
    n.paragraph_format.space_after=Pt(6); n.paragraph_format.line_spacing=1.4
    rpr=n.element.get_or_add_rPr(); lg=OxmlElement('w:lang'); lg.set(qn('w:val'),L['lang']); lg.set(qn('w:eastAsia'),L['lang']); rpr.append(lg)
    for name,size,sp_b,sp_a,color in [('Title',30,0,12,INK),('Subtitle',13,0,6,MUTED),('Heading 1',16,24,8,INK),('Heading 2',12.5,16,6,INK),('Heading 3',10.5,12,4,RED)]:
        s=st[name]; set_font(s,size=size,bold=name!='Subtitle',color=color,ea=L['ea'],italic=False)
        s.paragraph_format.space_before=Pt(sp_b); s.paragraph_format.space_after=Pt(sp_a); s.paragraph_format.line_spacing=1.15
        s.paragraph_format.keep_with_next=True
        pp=s.element.get_or_add_pPr()
        if name=='Heading 1':
            b=OxmlElement('w:pBdr'); e=OxmlElement('w:top'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'18'); e.set(qn('w:space'),'8'); e.set(qn('w:color'),'111111'); b.append(e); pp.append(b)
        if name=='Title':
            ob=pp.find(qn('w:pBdr'))
            if ob is not None: pp.remove(ob)
        if name=='Heading 1':
            pass
    # placeholder + guidance styles
    from docx.enum.style import WD_STYLE_TYPE
    g=st.add_style('PRI Guidance', WD_STYLE_TYPE.PARAGRAPH); g.base_style=n
    set_font(g,size=9,color=MUTED,ea=L['ea']); g.paragraph_format.space_after=Pt(8); g.paragraph_format.line_spacing=1.3
    pp=g.element.get_or_add_pPr()
    b=OxmlElement('w:pBdr'); e=OxmlElement('w:left'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'24'); e.set(qn('w:space'),'8'); e.set(qn('w:color'),'D50F1D'); b.append(e); pp.append(b)
    s=OxmlElement('w:shd'); s.set(qn('w:val'),'clear'); s.set(qn('w:color'),'auto'); s.set(qn('w:fill'),'F4F4F4'); pp.append(s)
    ind=OxmlElement('w:ind'); ind.set(qn('w:left'),'227'); ind.set(qn('w:right'),'113'); pp.append(ind)
    ph=st.add_style('PRI Placeholder', WD_STYLE_TYPE.PARAGRAPH); ph.base_style=n; set_font(ph,color=GHOST,ea=L['ea'])
    lab=st.add_style('PRI Label', WD_STYLE_TYPE.PARAGRAPH); lab.base_style=n; set_font(lab,size=8.5,bold=True,color=RED,ea=L['ea']); lab.paragraph_format.space_after=Pt(2)

def cover(doc, d, L, kind):
    sec=doc.sections[0]
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(0)
    p.add_run().add_picture('os.path.join(os.path.dirname(__file__),'template-logo.png')', width=Mm(52))
    for _ in range(5): doc.add_paragraph().paragraph_format.space_after=Pt(6)
    p=doc.add_paragraph(style='PRI Label'); pborder(p,'top',24,'111111',10); r=p.add_run(kind); set_font(r,ea=L['ea'])
    p.paragraph_format.space_after=Pt(14)
    cov=d['sections'][0]['lines'] if d['sections'] else []
    title=cov[0] if cov else '[Title]'; rest=cov[1:]
    p=doc.add_paragraph(style='Title'); p.add_run(title)
    # series number line (contains YYYY) as subtitle, others as metadata
    sub=[l for l in rest if 'YYYY' in l]; meta=[l for l in rest if 'YYYY' not in l]
    for l in sub:
        p=doc.add_paragraph(style='Subtitle'); r=p.add_run(l); set_font(r,bold=True,color=RED,ea=L['ea'])
    for _ in range(3): doc.add_paragraph()
    t=doc.add_table(rows=0, cols=1); no_table_borders(t)
    for l in meta:
        c=t.add_row().cells[0]; cell_border(c, bottom=(4,'BFBFBF'))
        cp=c.paragraphs[0]; cp.paragraph_format.space_before=Pt(5); cp.paragraph_format.space_after=Pt(5)
        r=cp.add_run(l); set_font(r,size=11,color=INK,ea=L['ea'])
    # bottom line
    for _ in range(2): doc.add_paragraph()
    p=doc.add_paragraph(); pborder(p,'top',12,'D50F1D',8)
    r=p.add_run(f"{L['org']}  ·  {L['group']}"); set_font(r,size=8.5,bold=True,color=INK,ea=L['ea'])
    p=doc.add_paragraph(); r=p.add_run(d['version']); set_font(r,size=8.5,color=MUTED,ea=L['ea'])

def howto(doc, d, L):
    p=doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
    p=doc.add_paragraph(style='PRI Label'); p.add_run(L['cover_note'])
    doc.add_paragraph(L['howto'], style='Heading 1')
    p=doc.add_paragraph(d['intro'])
    t=doc.add_table(rows=0, cols=2); no_table_borders(t)
    for k,v in d['details']:
        cells=t.add_row().cells
        for c in cells: cell_border(c, bottom=(4,'BFBFBF'))
        r=cells[0].paragraphs[0].add_run(k); set_font(r,size=9,color=MUTED,ea=L['ea'])
        r=cells[1].paragraphs[0].add_run(v); set_font(r,size=10,bold=True,color=INK,ea=L['ea'])
        for c in cells: c.paragraphs[0].paragraph_format.space_before=Pt(4); c.paragraphs[0].paragraph_format.space_after=Pt(4)
        cells[0].width=Mm(45); cells[1].width=Mm(115)
    doc.add_paragraph()
    p=doc.add_paragraph(style='PRI Guidance'); r=p.add_run(L['delpage']); set_font(r,bold=True,color=RED,ea=L['ea'])
    # outline
    doc.add_paragraph(d['structure_label'], style='Heading 2')
    for i,s in enumerate(d['sections']):
        p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(2)
        r=p.add_run(f"{i+1:02d}   "); set_font(r,size=9,bold=True,color=RED,ea=L['ea'])
        r=p.add_run(s['title']); set_font(r,size=10,bold=True,ea=L['ea'])
        if s['guide']:
            r=p.add_run(f"   {s['guide']}"); set_font(r,size=9,color=MUTED,ea=L['ea'])

def body(doc, d, L):
    p=doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)
    first=True
    for s in d['sections'][1:]:
        if s['title']=='' : continue
        h=doc.add_paragraph(s['title'], style='Heading 1')
        if first: h.paragraph_format.space_before=Pt(0); first=False
        if s['guide']:
            p=doc.add_paragraph(style='PRI Guidance'); r=p.add_run(L['guide']+'\n'); set_font(r,size=7.5,bold=True,color=RED,ea=L['ea'])
            r=p.add_run(s['guide']); set_font(r,ea=L['ea'])
        if s['title'].strip() in ('Table of Contents','目錄','目录'):
            p=doc.add_paragraph(); field(p,'TOC \\o "1-2" \\h \\z \\u',size=10.5,color=INK,ea=L['ea'])
            continue
        standard = all(not re.match(r'^[\[［]', l.strip()) for l in s['lines']) and s['lines']
        for l in s['lines']:
            sty='Normal' if standard else 'PRI Placeholder'
            p=doc.add_paragraph(l, style=sty)

def header_footer(doc, d, L, kind):
    sec=doc.sections[0]; sec.different_first_page_header_footer=True
    hp=sec.header.paragraphs[0]; hp.text=''
    r=hp.add_run(L['org']); set_font(r,size=8,bold=True,color=INK,ea=L['ea'])
    r=hp.add_run('\t\t'+kind); set_font(r,size=8,color=MUTED,ea=L['ea'])
    pborder(hp,'bottom',6,'111111',4)
    fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    field(fp,'PAGE',ea=L['ea'])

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
    cover(doc,d,L,kind); howto(doc,d,L); body(doc,d,L); header_footer(doc,d,L,kind)
    cp=doc.core_properties; cp.title=d['title']; cp.author=L['org']; cp.comments=d['version']
    stg=doc.settings.element; uf=OxmlElement('w:updateFields'); uf.set(qn('w:val'),'true'); stg.append(uf)
    out=os.path.join(OUT, os.path.basename(src)); doc.save(out); return out

files=sorted(glob.glob(SRC+'/PRI_*.docx'))
only=os.environ.get('ONLY')
for f in files:
    if only and only not in f: continue
    lang=re.search(r'_(EN|CN-TW|CN)\.docx$',f).group(1)
    print(build(f,lang))
