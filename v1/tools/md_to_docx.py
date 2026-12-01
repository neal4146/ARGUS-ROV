"""Render ARGUS_V1_Design_Guide.md to a Word file (the Markdown stays the source).

    python v1/tools/md_to_docx.py      -> v1/ARGUS_V1_Design_Guide.docx
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

V1 = Path(__file__).resolve().parents[1]
SRC = V1 / "ARGUS_V1_Design_Guide.md"
OUT = V1 / "ARGUS_V1_Design_Guide.docx"

TOKEN = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|\*[^*\s][^*]*\*)")


def add_inline(par, text, bold=False, size=None):
    text = text.replace("\\|", "|")
    for tok in TOKEN.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            run = par.add_run(tok[2:-2].replace("`", "")); run.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            run = par.add_run(tok[1:-1]); run.font.name = "Consolas"
            run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
        elif tok.startswith("[") and "](" in tok:
            run = par.add_run(tok[1:tok.index("](")])
        elif tok.startswith("*") and tok.endswith("*"):
            run = par.add_run(tok[1:-1]); run.italic = True
        else:
            run = par.add_run(tok)
        if bold:
            run.bold = True
        if size:
            run.font.size = Pt(size)


def shade(cell, hex_fill):
    tc = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tc.append(shd)


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip() for c in cells]


def main():
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10)
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Inches(0.7)
        sec.top_margin = sec.bottom_margin = Inches(0.7)

    lines = SRC.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1; continue
        if line.strip() == "---":
            doc.add_paragraph("_" * 90).runs[0].font.color.rgb = RGBColor(0xBB, 0xBB, 0xBB)
            i += 1; continue
        m = re.match(r"^!\[[^\]]*\]\(([^)]+)\)", line)
        if m:
            doc.add_picture(str(V1 / m[1]), width=Inches(7.0))
            i += 1; continue
        m = re.match(r"^(#{1,4}) (.*)", line)
        if m:
            h = doc.add_heading(level=min(len(m[1]), 3) if len(m[1]) > 1 else 0)
            add_inline(h, m[2])
            i += 1; continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = split_row(lines[i])
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            ncol = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncol)
            table.style = "Table Grid"; table.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r, cells in enumerate(rows):
                for c in range(ncol):
                    cell = table.cell(r, c)
                    cell.paragraphs[0].text = ""
                    add_inline(cell.paragraphs[0], cells[c] if c < len(cells) else "", bold=(r == 0), size=8.5)
                    if r == 0:
                        shade(cell, "D9E2EC")
            doc.add_paragraph()
            continue
        m = re.match(r"^(\s*)- (.*)", line)
        if m:
            p = doc.add_paragraph(style="List Bullet" if not m[1] else "List Bullet 2")
            add_inline(p, m[2]); i += 1; continue
        m = re.match(r"^(\s*)(\d+)\. (.*)", line)
        if m:
            # literal numbers: Word's shared "List Number" style would keep counting across lists
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            p.paragraph_format.first_line_indent = Inches(-0.2)
            p.add_run(m[2] + ".  ").bold = True
            add_inline(p, m[3]); i += 1; continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|---|\s*- |\s*\d+\. )", lines[i]):
            para.append(lines[i].strip()); i += 1
        add_inline(doc.add_paragraph(), " ".join(para))
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
