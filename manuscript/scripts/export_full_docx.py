"""Export the full CertGraph IEEE LaTeX article to an editable Word document.

Requires Tectonic, python-docx and pypandoc-binary. Reuses the journal's Word
font assets and typography helpers. Use --aux only for a matching TeX build.
"""
from pathlib import Path
from collections import Counter
import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile

import pypandoc
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree


def roman(n):
    result = ''
    for value, token in [(10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]:
        copies, n = divmod(n, value)
        result += token * copies
    return result


def block(tag, value=''):
    return '\n\n' + tag + ' ' + value + '\n\n'


def replace_argument(source, command, change):
    pattern = re.compile(command + r'(?=\s*\{)')
    index = 0
    parts = []
    for match in pattern.finditer(source):
        if match.start() < index:
            continue
        value, end = shared.group(source, match.end())
        parts.extend([source[index:match.start()], change(match, value)])
        index = end
    return ''.join(parts) + source[index:]


def prepare(root, aux):
    def flatten(path):
        return re.sub(r'\\input\{([^}]+)\}', lambda m: flatten(root / (m[1] + '.tex')), path.read_text())
    src = flatten(root / 'main.tex')
    src = re.sub(r'(?m)^\s*%[^\n]*$', '', src)
    labels = dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]+)\}', aux.read_text()))
    entries = re.findall(r'\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})',
                         aux.with_suffix('.bbl').read_text(), re.S)
    numbers = {key: i for i, (key, _) in enumerate(entries, 1)}
    def cite(m):
        vals = sorted({numbers[k.strip()] for k in m[1].split(',')})
        parts = []
        for val in vals:
            if parts and val == parts[-1][-1] + 1:
                parts[-1].append(val)
            else:
                parts.append([val])
        return ', '.join('[' + '], ['.join(map(str, group)) + ']' if len(group) <= 2 else
                         f'[{group[0]}]--[{group[-1]}]' for group in parts)
    src = re.sub(r'\\cite\{([^}]+)\}', cite, src)
    src = re.sub(r'\\(eqref|ref)\{([^}]+)\}', lambda m: ('(' + labels[m[2]] + ')') if m[1] == 'eqref' else labels[m[2]], src)
    title = shared.group(src, src.index(r'\title')+6)[0]
    author = shared.group(src, src.index(r'\author')+7)[0]
    src = src.split(r'\maketitle', 1)[1].split(r'\bibliography{', 1)[0]
    for env, tag in [('abstract', 'QAbstract'), ('IEEEkeywords','QKeywords')]:
        src = re.sub(r'\\begin\{'+env+r'\}(.*?)\\end\{'+env+r'\}',
                     lambda m: block(tag, m[1].strip()), src, flags=re.S)
    figures, tables, listings, algorithms = [], [], [], []
    def flot(m):
        kind, star, body = m.groups()
        caption = shared.group(body, body.index(r'\caption')+8)[0]
        key = re.search(r'\\label\{([^}]+)\}', body)[1]
        number = labels[key]
        # The uncertainty entries are unbreakable native equations in Word.
        star = star or key == 'tab:literal_bilinear'
        if kind == 'figure':
            image = re.search(r'\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}', body)[1]
            figures.append((root / image, bool(star)))
            result = block('QImage', str(len(figures))) + block('QFig', 'Fig. '+number+'. '+caption)
        else:
            pos = body.index(r'\begin{tabularx}')+len(r'\begin{tabularx}')
            _, pos = shared.group(body,pos)
            spec, pos = shared.group(body,pos)
            cells = body[pos:body.index(r'\end{tabularx}')].strip()
            cells = replace_argument(cells,r'\\makecell(?:\[[^]]*\])?',lambda m,v:v.replace(r'\\',' QCellBreak '))
            cells = re.sub(r'\\(?:toprule|midrule|bottomrule|addlinespace)(?:\[[^]]*\])?', '', cells)
            rows = [row.strip() for row in cells.split(r'\\') if row.strip()]
            cols = rows[0].count('&')+1
            if not all(row.count('&')+1 == cols for row in rows):
                raise ValueError(f'Unequal cell counts in table {number}')
            tables.append((len(rows), cols, bool(star), spec))
            result = (block('QTab', 'TABLE '+number) + block('QTabcap', caption)
                      + '\n'+r'\begin{tabular}{'+'l'*cols+'}\n'+cells+'\n'+r'\end{tabular}'+'\n')
        return (block('QWideStart') + result + block('QWideEnd')) if star else result
    src = re.sub(r'\\begin\{(figure|table)(\*?)\}(.*?)\\end\{\1\2\}',flot,src,flags=re.S)
    def listing(m):
        caption = shared.group(m[1],m[1].index('caption=')+8)[0]
        number = labels[re.search(r'label=([^,\]]+)',m[1])[1]]
        listings.append(m[2].strip('\n'))
        caption_block = block('QListcap','Listing '+number+'. '+caption)
        code_block = block('QListing',str(len(listings)))
        return code_block + caption_block if 'captionpos=b' in m[1].split(',') else caption_block + code_block
    src = re.sub(r'\\begin\{lstlisting\}\[(.*?)\](.*?)\\end\{lstlisting\}',listing,src,flags=re.S)
    def algorithm(m):
        body = m[1]
        caption = shared.group(body,body.index(r'\caption')+8)[0]
        num = labels[re.search(r'\\label\{([^}]+)\}',body)[1]]
        out=[block('QAlgcap','Algorithm '+num+' '+caption)]
        nested = step = 0
        for line in re.search(r'\\begin\{algorithmic\}\[1\](.*?)\\end\{algorithmic\}',body,re.S)[1].splitlines():
            if not line.strip():
                continue
            key, value = re.fullmatch(r'\s*\\(Require|EndFor|EndIf|Else|If|For|State)\s*(.*?)\s*',line).groups()
            if key in ('EndIf','EndFor','Else'):
                nested -= 1
            if key in ('For','If'):
                value=shared.group(value,0)[0]
            prefix={'For':'for ', 'If':'if ', 'Else':'else', 'EndFor':'end for', 'EndIf':'end if','Require':'Require: ', 'State':''}[key]
            suffix={'If':' then','For':' do'}.get(key,'')
            if key!='Require':
                step+=1
            out.append(block('QAlg'+str(nested), (str(step)+': ' if step else '')+
                             ('\\textbf{'+prefix+'}' if prefix else '')+value+
                             ('\\textbf{'+suffix+'}' if suffix else '')))
            if key in ('For','If','Else'):
                nested+=1
        assert nested == 0
        algorithms.append(step)
        return ''.join(out)
    src=re.sub(r'\\begin\{algorithm\}(.*?)\\end\{algorithm\}',algorithm,src,flags=re.S)
    src=re.sub(r'(?m)^\\(?:setcounter|renewcommand|providecommand)\{[^\n]*$','',src)
    src=re.sub(r'\\label\{[^}]+\}','',src)
    src=replace_argument(src,r'\\fitmath',lambda m,v:v)
    # Render multi-character upright identifiers as intact names. Pandoc otherwise
    # emits a separate math run per letter and Word-compatible engines can add
    # identifier spacing between the letters.
    src = re.sub(r'\\mathrm\{([A-Za-z]{2,})\}', r'\\text{\1}', src)
    src = re.sub(r'\\begin\{aligned\}(.*?)\\end\{aligned\}',
                 lambda m:r'\begin{gathered}'+m[1].replace('&','')+r'\end{gathered}', src,flags=re.S)
    # Preserve the literal delimiters and ordering while wrapping long lists
    # of identifiers at syntactic boundaries for a 3.5-inch journal column.
    src=src.replace(r'\text{GenericAll},\text{GenericWrite}', r'\text{GenericAll},\\ \text{GenericWrite}')
    src=src.replace(r'\text{CertificateTemplate}, \text{EnterpriseCA}',r'\text{CertificateTemplate},\\ \text{EnterpriseCA}')
    src=src.replace(r'\text{CertSerialNumber},\text{CertThumbprint}',r'\text{CertSerialNumber},\\ \text{CertThumbprint}')
    src=src.replace(r'\pi_{\text{CA}}=\{\text{RequestId},\text{Requester},\text{Subject},\text{Attributes}\}.',
                    r'\begin{gathered}\pi_{\text{CA}}=\{\text{RequestId},\text{Requester},\\\text{Subject},\text{Attributes}\}.\end{gathered}')
    # The three independent disruption-cost ranges may break at commas in
    # prose. Use three native equations so Word can wrap between assignments.
    src=src.replace(r'], c(\text{',r']$, $c(\text{')
    eqn = 0
    def equation(m):
        nonlocal eqn
        eqn += 1
        formula = m[1].strip()
        if formula.startswith(r'\sigma_{\min} \left(') and r' \ge \prod_' in formula:
            formula = r'\begin{gathered}' + formula.replace(r' \ge \prod_', r' \\ \ge \prod_', 1) + r'\end{gathered}'
        display = block('QEquation', str(eqn)) + '\n\\[' + formula + '\\]\n\n'
        # These appendix displays require both columns to retain legible native math.
        if r'c(e)=\begin{cases}' in m[1] or r'\mathcal{U}_{\text{def}}' in m[1]:
            return block('QWideStart') + display + block('QWideEnd')
        return display
    src=re.sub(r'\\begin\{equation\}(.*?)\\end\{equation\}',equation,src,flags=re.S)
    src=src.replace(r'\par\smallskip', '\n\n').replace(r'\noindent','')
    # Parse the headings and theorem markers in stream order so appendix and
    # local theorem counters have the same scope as in IEEEtran.
    index=section=sub=subsub=0
    app=False
    secval=''
    heads=Counter()
    thms=Counter()
    pieces=[]
    scope=re.compile(r'\\(appendices)\b|\\(section|subsection|subsubsection|paragraph)(\*?)(?=\{)|\\(begin|end)\{(theorem|proposition|definition|proof)\}(?:\[([^\]]*)\])?')
    for m in scope.finditer(src):
        if m.start()<index:continue
        pieces.append(src[index:m.start()])
        index=m.end()
        if m[1]:
            app=True
            section=0
        elif m[2]:
            h, index = shared.group(src,index)
            level=m[2]
            heads[level]+=1
            if level=='section':
                prefix=''
                if not m[3]:
                    section+=1
                    sub=subsub=0
                    thms.clear()
                    secval=chr(64+section) if app else roman(section)
                    prefix=('Appendix '+secval+' — ') if app else secval+'. '
                pieces.append(block('QHead',prefix+h))
            elif level=='subsection':
                sub+=1
                subsub=0
                pieces.append(block('QSub',chr(64+sub)+'. '+h))
            else:
                prefix=''
                if level=='subsubsection':
                    subsub+=1
                    prefix=str(subsub)+') '
                pieces.append('\n\n\\textit{'+prefix+h+':} ')
                # IEEEtran run-in headings are joined with the next paragraph.
                while index < len(src) and src[index].isspace():
                    index+=1
        else:
            kind=m[5]
            if m[4]=='end':
                pieces.append(' $\\square$\n\n' if kind=='proof' else '\n\n')
            elif kind=='proof':
                pieces.append('\n\n\\textit{Proof.} ')
            else:
                thms[kind]+=1
                name=kind.title()+' '+secval+'.'+str(thms[kind])+(' ('+m[6]+')' if m[6] else '')
                pieces.append('\n\n\\textbf{'+name+'.} ')
    pieces.append(src[index:])
    bib=[]
    for i, (_, entry) in enumerate(entries,1):
        entry=re.sub(r'\\BIBentry(?:ALT|STD)interwordspacing','',entry)
        entry=re.sub(r'\\hskip.*?\\relax',' ',entry,flags=re.S)
        entry=re.sub(r'\\nolinkurl\{([^}]+)\}',r'\1',entry)
        bib.append(block('QRef',f'[{i}] '+entry.strip()))
    src=block('QTitle',title)+block('QAuthor',author)+''.join(pieces)+block('QHead','References')+''.join(bib)
    stats=dict(headings=dict(heads),figures=len(figures),tables=len(tables),display_equations=eqn,
               bibliography=len(entries),listings=len(listings),algorithm_numbered_steps=algorithms)
    return src, figures, tables, listings, stats


def cell_widths(table, spec, wide):
    # Respect fixed-width LaTeX columns, dividing remaining space among the
    # text, numeric and flexible columns according to their actual contents.
    n = len(table.columns)
    parts = re.match(r'@\{\}(.*?)@\{\}$', spec)[1]
    parts=re.sub(r'>\{[^}]*\}', '', parts)
    def expand(m):
        return m[2]*int(m[1])
    parts=re.sub(r'\*\{(\d+)\}\{(p\{[.\d]+\\linewidth\}|[YClr])\}',expand,parts)
    tokens=re.findall(r'p\{([.\d]+)\\linewidth\}|([CYlrc])',parts)
    if len(tokens)!=n:
        raise ValueError('Unsupported column layout: '+spec)
    fixed = [float(value) if value else None for value,_ in tokens]
    remaining = 1 - sum(value or 0 for value in fixed)
    weights=[]
    for i,(value,kind) in enumerate(tokens):
        if value:
            weights.append(0)
            continue
        # X-like C columns share available space. A Y column beside natural
        # width r columns receives the spare width for descriptive labels.
        if kind=='C':
            weights.append(9)
        else:
            width=max((len(segment.strip()) for row in table.rows for segment in
                       (row.cells[i].text.replace('QCellBreak','\n').splitlines() or [''])), default=1)
            if kind=='Y':width=max(width,13)
            weights.append(min(max(5,width),43))
    weight=sum(weights)
    return [x if x is not None else remaining*w/weight for x,w in zip(fixed,weights)]


def vector_image(p, path, wide):
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next=True
    p.paragraph_format.line_spacing=1
    run=p.add_run()
    run.add_picture(str(path.with_suffix('.png')),width=Inches(7.05 if wide else 3.45))
    part=Part(PackURI('/word/media/'+path.stem+'.svg'), 'image/svg+xml',path.with_suffix('.svg').read_bytes(),p.part.package)
    rel=p.part.relate_to(part,RT.IMAGE)
    extlist=OxmlElement('a:extLst')
    ext=OxmlElement('a:ext')
    ext.set('uri','{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
    svg=etree.SubElement(ext,'{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip')
    svg.set(qn('r:embed'),rel)
    extlist.append(ext)
    run._r.xpath('.//a:blip')[0].append(extlist)
    run._r.xpath('.//wp:docPr')[0].set('descr',path.stem.replace('_',' '))


def format_document(raw,out,figures,tables,listings,stats,expected_math):
    from docx.enum.style import WD_STYLE_TYPE
    d=Document(raw)
    sec=focused.configure(d)
    base=d.styles['Normal']
    # Minimum line height lets multi-line inline and display math expand.
    from docx.enum.text import WD_LINE_SPACING
    base.paragraph_format.line_spacing=Pt(11.6)
    base.paragraph_format.line_spacing_rule=WD_LINE_SPACING.AT_LEAST
    for name, size in [('Journal Display Equation', 8.5), ('Journal Data Cell', 8.0)]:
        style=d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
        style.base_style=base
        style.font.name,style.font.size=shared.FONT,Pt(size)
    pars=d.paragraphs
    equations=0
    floatcols=2
    refcount=0
    tagcounts=Counter()
    for i,p in enumerate(pars):
        txt=p.text
        f=p.paragraph_format
        # Preserve list numbering (including Pandoc's paragraph XML).
        p.style=d.styles['Normal']
        if not txt.startswith('Q'):
            if p._p.xpath('./m:oMathPara'):
                p.style=d.styles['Journal Display Equation']
                f.left_indent=f.right_indent=f.first_line_indent=Pt(0)
                f.line_spacing=1
            continue
        tag,_,rest=txt.partition(' ')
        if not re.fullmatch(r'Q(?:Abstract|Keywords|Title|Author|Image|Fig|Tab|Tabcap|WideStart|WideEnd|Listcap|Listing|Algcap|Alg\d+|Head|Sub|Ref|Equation)',tag):
            continue
        tagcounts[tag]+=1
        f.first_line_indent=Pt(0)
        # A non-ideal first-run split should be an error, rather than
        # replacing paragraph.text and flattening its OMML/hyperlinks.
        first=p.runs[0]
        if not first.text.startswith(tag):
            raise ValueError('Unexpected marker split: '+txt[:60])
        first.text=re.sub('^'+tag+r'\s*','',first.text)
        if tag in ('QWideStart','QWideEnd'):
            p.clear()
            # A section's column count describes the section ending here.
            focused.break_after(p,sec._sectPr,floatcols)
            floatcols=1 if tag=='QWideStart' else 2
            f.space_before=f.space_after=Pt(0)
            f.line_spacing=Pt(1)
            continue
        if tag=='QImage':
            vector_image(p,*figures[int(rest)-1])
            continue
        if tag=='QListing':
            p.clear()
            f.line_spacing=1
            f.space_before=f.space_after=Pt(2)
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT
            f.keep_together=True
            f.keep_with_next = i + 1 < len(pars) and pars[i+1].text.startswith('QListcap ')
            for j,line in enumerate(listings[int(rest)-1].splitlines(),1):
                run=p.add_run(f'{j:2d}  '+line)
                if j<len(listings[int(rest)-1].splitlines()):run.add_break()
                run.font.name='Latin Modern Mono'
                run.font.size=Pt(7)
            continue
        if tag=='QEquation':
            equations+=1
            eqp = pars[i+1]
            formulas = eqp._p.xpath('./m:oMathPara/m:oMath')
            if len(formulas)!=1:
                raise ValueError('Numbered equation lost its object: '+rest)
            # Use Word's native display math array and retain the number as
            # editable math text. Explicit native matrix cells prevent number
            # labels wrapping onto another line at the column boundary.
            wrapper=eqp._p.xpath('./m:oMathPara')[0]
            math=OxmlElement('m:oMath')
            matrix=OxmlElement('m:m')
            props=OxmlElement('m:mPr')
            colspec=OxmlElement('m:mcs')
            for align in ('center','right'):
                mc=OxmlElement('m:mc')
                mcp=OxmlElement('m:mcPr')
                jc=OxmlElement('m:mcJc')
                jc.set(qn('m:val'),align)
                mcp.append(jc)
                mc.append(mcp)
                colspec.append(mc)
            props.append(colspec)
            matrix.append(props)
            row=OxmlElement('m:mr')
            for_formula=OxmlElement('m:e')
            for child in list(formulas[0]):for_formula.append(child)
            row.append(for_formula)
            num=OxmlElement('m:e')
            mr=OxmlElement('m:r')
            mt=OxmlElement('m:t')
            mt.text='('+rest+')'
            mr.append(mt)
            num.append(mr)
            row.append(num)
            matrix.append(row)
            math.append(matrix)
            wrapper.replace(formulas[0],math)
            for r in math.iter(qn('m:r')):
                props=r.find(qn('w:rPr'))
                if props is None:
                    props=OxmlElement('w:rPr')
                    r.insert(len(r.findall(qn('m:rPr'))),props)
                sz=OxmlElement('w:sz')
                sz.set(qn('w:val'),'17')
                props.append(sz)
            eqp.paragraph_format.space_before=eqp.paragraph_format.space_after=Pt(2)
            p._p.getparent().remove(p._p)
            continue
        if tag in ('QHead','QSub','QTab','QTabcap','QTitle','QAlgcap') or (tag == 'QListcap' and i+1 < len(pars) and pars[i+1].text.startswith('QListing ')):
            f.keep_with_next=True
        if tag in ('QHead','QTab','QTabcap','QTitle','QAuthor','QListcap'):
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if tag in ('QAbstract','QKeywords'):
            r=p.add_run('Abstract—' if tag=='QAbstract' else 'Index Terms—')
            p._p.insert(1,r._r)
            r.italic=True
            f.space_after=Pt(5)
        if tag=='QAuthor':
            focused.break_after(p,sec._sectPr,1)
            f.space_after=Pt(12)
        if tag=='QTitle':
            f.space_before=f.space_after=Pt(7)
        if tag=='QFig':
            f.space_after=Pt(6)
        if tag in ('QHead','QSub','QAlgcap','QListcap','QTab'):
            f.space_before,f.space_after=Pt(6),Pt(3)
        if tag in ('QHead','QSub'):
            outline=OxmlElement('w:outlineLvl')
            outline.set(qn('w:val'),'0' if tag=='QHead' else '1')
            p._p.get_or_add_pPr().append(outline)
        if tag=='QRef':
            refcount+=1
            f.left_indent=Inches(.20)
            f.first_line_indent=Inches(-.20)
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT
        if re.fullmatch(r'QAlg\d+',tag):
            f.left_indent=Inches(.09*int(tag[4:]))
            p.alignment=WD_ALIGN_PARAGRAPH.LEFT
        size={'QTitle':24,'QAuthor':11,'QAbstract':9,'QKeywords':9,'QTab':8,
              'QTabcap':8,'QFig':8,'QRef':8,'QListcap':8}.get(tag,9 if tag.startswith('QAlg') else 10)
        f.line_spacing=Pt(size*1.13)
        f.line_spacing_rule=WD_LINE_SPACING.AT_LEAST
        for r in p.runs:
            r.font.name,r.font.size=shared.FONT,Pt(size)
            if tag in ('QHead','QTabcap'):r.font.small_caps=True
            if tag in ('QAbstract','QKeywords'):r.bold=True
            if tag=='QSub':r.italic=True
    cols=sec._sectPr.find(qn('w:cols'))
    cols.set(qn('w:num'),'2')
    cols.set(qn('w:space'),'350')
    sec._sectPr.get_or_add_type().set(qn('w:val'),'continuous')
    assert len(d.tables)==len(tables)
    for table,(rows,columns,wide,spec) in zip(d.tables,tables,strict=True):
        assert (len(table.rows),len(table.columns))==(rows,columns)
        usable=7.22 if wide else 3.48
        fractions=cell_widths(table,spec,wide)
        table.alignment=WD_TABLE_ALIGNMENT.CENTER
        table.autofit=False
        shared.borders(table,booktabs=True)
        margins=shared.xml('w:tblCellMar')
        for side,size in [('left',22),('right',22),('top',10),('bottom',10)]:
            margins.append(shared.xml('w:'+side,w=size,type='dxa'))
        table._tbl.tblPr.append(margins)
        for col,frac in zip(table.columns,fractions,strict=True):col.width=Inches(usable*frac)
        for ri,row in enumerate(table.rows):
            prop=row._tr.get_or_add_trPr()
            prop.append(shared.xml('w:cantSplit'))
            if ri==0:prop.append(shared.xml('w:tblHeader'))
            for ci,cell in enumerate(row.cells):
                cell.width=Inches(usable*fractions[ci])
                for p in cell.paragraphs:
                    p.style=d.styles['Journal Data Cell']
                    f=p.paragraph_format
                    f.left_indent=f.right_indent=f.first_line_indent=Pt(0)
                    f.line_spacing=1
                    f.space_before=f.space_after=Pt(.6)
                    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if ci==0 or len(cell.text)>24 else WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:
                        if 'QCellBreak' in run.text:
                            run.text=re.sub(r' *QCellBreak *','\n',run.text)
                        run.font.name,run.font.size=shared.FONT,Pt(8)
                        if ri==0:run.bold=True
                    for r in p._p.xpath('.//m:r'):
                        wpr=r.find(qn('w:rPr'))
                        if wpr is None:
                            wpr=OxmlElement('w:rPr')
                            r.insert(len(r.findall(qn('m:rPr'))),wpr)
                        wpr.append(shared.xml('w:sz',val=15))
    settings=d.settings.element.find('.//'+qn('m:mathFont'))
    if settings is not None:settings.set(qn('m:val'),shared.MATHFONT)
    d.core_properties.author='Anonymous Authors'
    d.core_properties.title=pars[0].text
    d.save(out)
    shared.embed_fonts(out)
    shared.canonicalize_properties(out)
    with zipfile.ZipFile(out) as z:
        tree=etree.fromstring(z.read('word/document.xml'))
        ns={'w':qn('w:t').split('}')[0][1:],'m':qn('m:t').split('}')[0][1:]}
        math=len(tree.xpath('//m:oMath',namespaces=ns))
        assert math==expected_math,(math,expected_math)
        assert not re.search(r'Q(?:CellBreak|WideStart|WideEnd|Image\b|Ref\b|Equation\b|Head\b|Tabcap\b)',
                             ''.join(tree.itertext()))
        assert len([x for x in z.namelist() if x.startswith('word/media/') and x.endswith('.svg')])==len(figures)
    assert equations==stats['display_equations'] and refcount==stats['bibliography']
    assert tagcounts['QHead']==stats['headings']['section']+1
    assert tagcounts['QSub']==stats['headings']['subsection']
    stats.update(native_math_objects=math, table_shapes=[x[:2] for x in tables],
                 embedded_vectors=[path.name.replace('.pdf','.svg') for path,_ in figures])
    return stats


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--manuscript',type=Path,default=Path(__file__).resolve().parents[1])
    cli.add_argument('--aux',type=Path)
    cli.add_argument('--output',type=Path)
    args=cli.parse_args()
    root=args.manuscript.resolve()
    sys.path.insert(0,str(root/'scripts'))
    global focused,shared
    import export_docx as shared
    import export_focused_docx as focused
    with tempfile.TemporaryDirectory() as scratch:
        scratch=Path(scratch)
        aux=args.aux
        if aux is None:
            subprocess.run(['tectonic','--keep-intermediates','--outdir',str(scratch),'main.tex'],cwd=root,check=True)
            aux=scratch/'main.aux'
        src,figures,tables,listings,stats=prepare(root,aux)
        pandoc=pypandoc.get_pandoc_path()
        ast=json.loads(subprocess.check_output([pandoc,'-f','latex+raw_tex','-t','json'],input=src.encode()))
        def items(node):
            if isinstance(node,list):
                for item in node:yield from items(item)
            if isinstance(node,dict):
                yield node
                for item in node.values():yield from items(item)
        raw_nodes=[n for n in items(ast['blocks']) if n.get('t') in ('RawBlock','RawInline')]
        if raw_nodes:
            raise ValueError('Unconverted TeX: '+str(raw_nodes)[:2000])
        expected=sum(n.get('t')=='Math' for n in items(ast['blocks']))
        raw=scratch/'pandoc.docx'
        subprocess.run([pandoc,'-f','json','-t','docx','-o',str(raw)],
                       input=json.dumps(ast).encode(),check=True)
        output=args.output or root/'main.docx'
        stats=format_document(raw,output,figures,tables,listings,stats,expected)
        print(json.dumps(stats,indent=2))


if __name__=='__main__':
    main()
