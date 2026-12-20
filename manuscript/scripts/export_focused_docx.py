"""Export the certificate-lineage article using its IEEE numbering and editable Word math.

Run with uv run --no-project --with pypandoc-binary --with python-docx python manuscript/scripts/export_focused_docx.py
"""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.opc.part import Part
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from lxml import etree

from export_docx import ROOT, FONT, MATHFONT, embed_fonts, canonicalize_properties, xml, borders


def roman(n):
    return ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X')[n - 1]


def word_source(aux):
    def read(path):
        return re.sub(r'\\input\{([^}]+)\}', lambda m: read(ROOT / (m[1] + '.tex')), path.read_text())
    s = read(ROOT / 'certificate_lineage.tex')
    labels = dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]+)\}', aux.read_text()))
    entries = re.findall(r'\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})',
                         aux.with_suffix('.bbl').read_text(), re.S)
    nums = {key: i for i, (key, _) in enumerate(entries, 1)}
    s = re.sub(r'\\ref\{([^}]+)\}', lambda m: labels[m[1]], s)
    s = re.sub(r'\\cite\{([^}]+)\}', lambda m: ', '.join(f'[{i}]' for i in sorted(nums[k.strip()] for k in m[1].split(','))), s)
    title = re.search(r'\\title\{(.+)\}', s)[1]
    author = re.search(r'\\author\{(.+)\}', s)[1]
    s = s.split(r'\maketitle', 1)[1].split(r'\bibliography{', 1)[0]
    s = s.replace(r'\begin{abstract}', '\nQAbstract ').replace(r'\end{abstract}', '')
    s = s.replace(r'\begin{IEEEkeywords}', '\nQKeywords ').replace(r'\end{IEEEkeywords}', '')
    s = re.sub(r'\\begin\{figure\*\}.*?\\includegraphics\[[^]]*\]\{([^}]+)\}.*?\\caption\{([^\n]+)\}.*?\\end\{figure\*\}',
               lambda m: '\n\nQImage '+str(Path(m[1]).with_suffix(''))+'\n\nQFigure Fig. 1. '+m[2]+'\n\n', s, flags=re.S)
    def table(m):
        label = re.search(r'\\label\{([^}]+)\}', m[0])[1]
        return '\n\nQTable TABLE '+labels[label]+'\n\nQTableText '+m[1]+'\n\n'+r'\begin{tabular}{'+'l'*(m[2].split(r'\\')[0].count('&')+1)+'}'+m[2]+r'\end{tabular}'+'\n\n'
    s = re.sub(r'\\begin\{table\}.*?\\caption\{([^\n]+)\}.*?\\begin\{tabularx\}[^\n]*?\\toprule(.*?)\\end\{tabularx\}\s*\\end\{table\}', table, s, flags=re.S)
    sec = sub = para = 0
    def heading(m):
        nonlocal sec, sub, para
        level, star, headingtext = m.groups()
        if star:
            return '\n\nQHead '+headingtext+'\n\n'
        if level == 'section':
            sec += 1
            sub = para = 0
            return '\n\nQHead '+roman(sec)+'. '+headingtext+'\n\n'
        if level == 'subsection':
            sub += 1
            para = 0
            return '\n\nQSub '+chr(64+sub)+'. '+headingtext+'\n\n'
        para += 1
        return '\n\nQPara '+str(para)+') '+headingtext+'\n\n'
    s = re.sub(r'\\(subsection|section|paragraph)(\*?)\{([^}]+)\}', heading, s)
    bib = []
    for i, (_, entry) in enumerate(entries, 1):
        entry = re.sub(r'\\BIBentry(?:ALT|STD)interwordspacing', '', entry)
        entry = re.sub(r'\\hskip.*?\\relax', ' ', entry, flags=re.S)
        entry = re.sub(r'\\nolinkurl\{([^}]+)\}', r'\1', entry)
        bib.append(f'QRef [{i}] '+entry.strip())
    return '\n\n'.join(['QTitle '+title, 'QAuthor '+author, s, 'QHead References', *bib])


def configure(doc):
    sec = doc.sections[0]
    if sec._sectPr.find(qn('w:cols')) is None:
        sec._sectPr.append(OxmlElement('w:cols'))
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(.625)
    sec.top_margin = Inches(.75)
    sec.bottom_margin = Inches(.98)
    sec.header_distance = Inches(.39)
    header = sec.header.paragraphs[0]
    header.paragraph_format.tab_stops.add_tab_stop(Inches(7.25), WD_TAB_ALIGNMENT.RIGHT)
    header.add_run('CERTGRAPH: MANUSCRIPT FOR REVIEW\t')
    field = xml('w:fldSimple', instr='PAGE')
    header._p.append(field)
    for r in header.runs:
        r.font.name, r.font.size = FONT, Pt(8)
    base = doc.styles['Normal']
    base.font.name, base.font.size, base.font.color.rgb = FONT, Pt(10), RGBColor(0,0,0)
    fmt = base.paragraph_format
    fmt.space_after, fmt.space_before = Pt(0), Pt(0)
    fmt.first_line_indent, fmt.line_spacing = Inches(.13), Pt(12)
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.widow_control = True
    for name in ('First Paragraph','Body Text','Compact'):
        if name in doc.styles:
            doc.styles[name]._element.remove(doc.styles[name]._element.find(qn('w:pPr'))) if doc.styles[name]._element.find(qn('w:pPr')) is not None else None
    return sec


def break_after(paragraph, template, count):
    from copy import deepcopy
    props = deepcopy(template)
    cols = props.find(qn('w:cols'))
    cols.set(qn('w:num'), str(count))
    cols.set(qn('w:space'), '350')
    props.get_or_add_type().set(qn('w:val'), 'continuous')
    paragraph._p.get_or_add_pPr().append(props)


def add_figure(p, basename):
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    source = ROOT / basename
    run = p.add_run()
    run.add_picture(str(source.with_suffix('.png')), width=Inches(6.8))
    # Word desktop displays the vector. Other readers can display the PNG fallback.
    part = Part(PackURI('/word/media/lineage.svg'), 'image/svg+xml', source.with_suffix('.svg').read_bytes(), p.part.package)
    rel = p.part.relate_to(part, RT.IMAGE)
    extlist = OxmlElement('a:extLst')
    ext = OxmlElement('a:ext')
    ext.set('uri', '{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
    svg = etree.SubElement(ext, '{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip')
    svg.set(qn('r:embed'), rel)
    extlist.append(ext)
    run._r.xpath('.//a:blip')[0].append(extlist)


def format_word(raw, output):
    doc = Document(raw)
    sec = configure(doc)
    pars = list(doc.paragraphs)
    for i, p in enumerate(pars):
        if not p.text.startswith('Q'):
            p.style = doc.styles['Normal']
            continue
        tag, _, rest = p.text.partition(' ')
        r = p.runs[0]
        r.text = re.sub('^'+tag+r'\s*', '', r.text)
        f = p.paragraph_format
        f.first_line_indent = Inches(0)
        p.style = doc.styles['Normal']
        if tag == 'QImage':
            break_after(pars[i-1], sec._sectPr, 2)
            add_figure(p, rest)
            continue
        if tag in ('QHead','QSub','QPara','QTable','QTableText','QTitle'):
            f.keep_with_next = True
        if tag in ('QHead','QTable','QTableText','QTitle','QAuthor'):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if tag in ('QAbstract','QKeywords'):
            r = p.add_run('Abstract—' if tag == 'QAbstract' else 'Index Terms—')
            p._p.insert(1, r._r)
            r.italic = True
            f.space_after = Pt(5)
        if tag == 'QAuthor':
            break_after(p, sec._sectPr, 1)
            f.space_after = Pt(15)
        if tag == 'QFigure':
            break_after(p, sec._sectPr, 1)
            f.space_after = Pt(8)
        if tag == 'QTitle':
            f.space_before, f.space_after = Pt(7), Pt(7)
        if tag in ('QHead','QSub','QPara'):
            f.space_before, f.space_after = Pt(7), Pt(3)
        if tag == 'QRef':
            f.left_indent = Inches(.18)
            f.first_line_indent = Inches(-.18)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        size = {'QTitle':24,'QAuthor':11,'QAbstract':9,'QKeywords':9,'QTable':8,'QTableText':8,'QFigure':8,'QRef':8}.get(tag,10)
        f.line_spacing = Pt(size * 1.13)
        for run in p.runs:
            run.font.name, run.font.size = FONT, Pt(size)
            if tag in ('QHead','QTableText'):
                run.font.small_caps = True
            if tag in ('QAbstract','QKeywords'):
                run.bold = True
            if tag in ('QSub','QPara'):
                run.italic = True
    cols = sec._sectPr.find(qn('w:cols'))
    cols.set(qn('w:num'), '2')
    cols.set(qn('w:space'), '350')
    sec._sectPr.get_or_add_type().set(qn('w:val'), 'continuous')
    for table in doc.tables:
        # Allocate a full word to each header, especially "Snapshots" and "Rejected".
        fractions = {
            "Cohort": [.47, .18, .16, .19],
            "CA mappings": [.44, .20, .18, .18],
            "Source": [.48, .20, .16, .16],
            "Time and fields": [.34, .17, .15, .17, .17],
        }.get(table.cell(0, 0).text.strip(), [.55, .15, .14, .16] if len(table.columns) == 4
              else [.08, .14, .19, .27, .32])
        width = 3.5
        table.autofit = False
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(table, booktabs=True)
        for col, fraction in zip(table.columns, fractions, strict=True):
            col.width = Inches(width*fraction)
        for ri, row in enumerate(table.rows):
            for ci, cell in enumerate(row.cells):
                cell.width = Inches(width*fractions[ci])
                for p in cell.paragraphs:
                    p.paragraph_format.left_indent = p.paragraph_format.first_line_indent = Inches(0)
                    # Keep each of these small result tables in one column.
                    p.paragraph_format.keep_with_next = ri + 1 < len(table.rows)
                    p.paragraph_format.keep_together = True
                    p.paragraph_format.line_spacing = Pt(10)
                    p.paragraph_format.space_after = Pt(1)
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:
                        run.font.name, run.font.size = FONT, Pt(8)
                        run.bold = ri == 0
    mathfont = doc.settings.element.find('.//'+qn('m:mathFont'))
    if mathfont is not None:
        mathfont.set(qn('m:val'), MATHFONT)
    doc.core_properties.author = 'Anonymous Authors'
    doc.core_properties.title = pars[0].text
    doc.save(output)
    embed_fonts(output)
    canonicalize_properties(output)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output', type=Path, default=ROOT/'certificate_lineage.docx')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(['tectonic','--reruns','3','--keep-intermediates','-o',str(tmp),'certificate_lineage.tex'], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        tex = tmp / 'focused.tex'
        tex.write_text(word_source(tmp/'certificate_lineage.aux'))
        raw = tmp/'raw.docx'
        subprocess.run([pypandoc.get_pandoc_path(),str(tex),'-f','latex','-t','docx','-o',str(raw)],check=True)
        format_word(raw,args.output)


if __name__ == '__main__':
    main()
