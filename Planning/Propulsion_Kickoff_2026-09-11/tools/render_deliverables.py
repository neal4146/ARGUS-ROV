"""Render this package's Markdown subset using installed PyMuPDF/python-docx.
Creates HTML, PDF and Word copies; source Markdown remains canonical.
"""
from pathlib import Path
import html
import re
import json
import pymupdf
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

BASE=Path(__file__).resolve().parents[1]

def blocks(text):
    lines=text.splitlines(); i=0
    while i<len(lines):
        line=lines[i]
        if not line.strip(): i+=1; continue
        if line.startswith("```"):
            code=[]; i+=1
            while i<len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i+=1
            yield "code","\n".join(code); i+=1; continue
        if line.startswith("|"):
            rows=[]
            while i<len(lines) and lines[i].startswith("|"):
                cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?",c) for c in cells): rows.append(cells)
                i+=1
            yield "table",rows; continue
        match=re.match(r"^(#{1,6}) (.*)",line)
        if match:
            yield f"h{len(match[1])}",match[2]; i+=1; continue
        match=re.match(r"^(\d+)\. (.*)",line)
        if match:
            yield "number",line; i+=1; continue
        paragraph=[line]; i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r"^(#|\||```|\d+\. )",lines[i]):
            paragraph.append(lines[i]); i+=1
        yield "p"," ".join(paragraph)

TOKEN=re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))")

def inline(value):
    result=[]
    for token in TOKEN.split(value):
        if token.startswith("`") and token.endswith("`"):
            result.append("<code>"+html.escape(token[1:-1])+"</code>")
        elif token.startswith("**") and token.endswith("**"):
            result.append("<strong>"+html.escape(token[2:-2])+"</strong>")
        elif token.startswith("[") and "](" in token:
            label,target=token[1:-1].split("](",1)
            result.append(f'<a href="{html.escape(target,quote=True)}">{html.escape(label)}</a>')
        else: result.append(html.escape(token))
    return "".join(result)

def html_body(nodes):
    output=[]
    for kind,value in nodes:
        if kind=="table":
            rows=[]
            for i,row in enumerate(value):
                tag="th" if i==0 else "td"
                rows.append("<tr>"+"".join(f"<{tag}>{inline(cell)}</{tag}>" for cell in row)+"</tr>")
            output.append("<table>"+"".join(rows)+"</table>")
        elif kind=="code": output.append("<pre>"+html.escape(value)+"</pre>")
        else:
            tag=kind if kind.startswith("h") else "p"
            output.append(f"<{tag}>{inline(value)}</{tag}>")
    return "\n".join(output)

def add_inline(paragraph,value):
    for token in TOKEN.split(value):
        if token.startswith("`") and token.endswith("`"):
            run=paragraph.add_run(token[1:-1]); run.font.name="Consolas"; run.font.size=Pt(8)
        elif token.startswith("**") and token.endswith("**"):
            paragraph.add_run(token[2:-2]).bold=True
        elif token.startswith("[") and "](" in token:
            label,target=token[1:-1].split("](",1)
            link=OxmlElement("w:hyperlink")
            link.set(qn("r:id"),paragraph.part.relate_to(target,RT.HYPERLINK,is_external=True))
            run=OxmlElement("w:r"); props=OxmlElement("w:rPr")
            color=OxmlElement("w:color"); color.set(qn("w:val"),"17647A");props.append(color)
            run.append(props); text=OxmlElement("w:t");text.text=label;run.append(text);link.append(run)
            paragraph._p.append(link)
        else: paragraph.add_run(token)

def write_word(nodes,path):
    doc=Document(); sec=doc.sections[0]
    sec.top_margin=sec.bottom_margin=Inches(.65)
    sec.left_margin=sec.right_margin=Inches(.65)
    normal=doc.styles["Normal"];normal.font.name="Calibri";normal.font.size=Pt(10)
    normal.paragraph_format.space_after=Pt(6)
    for n in range(1,5):
        doc.styles[f"Heading {n}"].font.color.rgb=RGBColor.from_string("173F52")
    for kind,value in nodes:
        if kind=="table":
            table=doc.add_table(rows=0,cols=len(value[0]));table.style="Table Grid"
            for row_index,row in enumerate(value):
                cells=table.add_row().cells
                for col,cell in enumerate(cells):
                    add_inline(cell.paragraphs[0],row[col] if col<len(row) else "")
                    for run in cell.paragraphs[0].runs:
                        run.font.size=Pt(8)
                        if row_index==0:run.bold=True
                if row_index==0:
                    repeat=OxmlElement("w:tblHeader");table.rows[0]._tr.get_or_add_trPr().append(repeat)
            doc.add_paragraph()
        elif kind=="code":
            p=doc.add_paragraph();run=p.add_run(value);run.font.name="Consolas";run.font.size=Pt(8)
        else:
            p=doc.add_paragraph(style=f"Heading {min(int(kind[1:]),4)}" if kind.startswith("h") else None)
            add_inline(p,value)
    footer=sec.footer.paragraphs[0]
    footer.add_run("ARGUS propulsion | 11 September 2026 | Provisional engineering basis")
    for run in footer.runs:run.font.size=Pt(8)
    doc.save(path)

def write_pdf(body,path,hull=False):
    page=pymupdf.paper_rect("a4")
    margin=26 if hull else 38
    rect=pymupdf.Rect(margin,margin,page.width-margin,page.height-margin-12)
    font=10.0 if hull else 9.6
    css=f"""
      body {{ font-family: sans-serif; font-size: {font}pt; color: #203641; line-height: 1.15; }}
      h1 {{ font-size: {18 if hull else 20}pt; color: #123c50; margin-bottom: 7pt; }}
      h2 {{ font-size: 14pt; color: #123c50; margin-top: 13pt; margin-bottom: 6pt; }}
      h3 {{ font-size: 11pt; color: #123c50; margin-top: 9pt; }}
      h4 {{ font-size: 10pt; }}
      p {{ margin: 4pt 0; }}
      table {{ border-collapse: collapse; width: 100%; margin: 7pt 0; font-size: {8.7 if hull else 8.0}pt; }}
      td,th {{ border: 0.5pt solid #b5c6cc; padding: {3 if hull else 4}pt; text-align: left; vertical-align: top; }}
      th {{ color: #163e50; }}
      code {{ font-family: monospace; font-size: {8.6 if hull else 8.0}pt; }}
      pre {{ font-family: monospace; font-size: 7.8pt; padding: 6pt; background-color: #f2f5f6; white-space: pre-wrap; }}
      a {{ color: #14617b; }}
    """
    story=pymupdf.Story(body,user_css=css)
    def rectangles(number,filled):return page,rect,None
    doc=story.write_with_links(rectangles)
    if hull and len(doc)!=1:
        raise RuntimeError(f"Hull interface is {len(doc)} pages; adjust rendering before release.")
    for i,p in enumerate(doc):
        p.insert_text((margin,page.height-18),f"ARGUS  |  Rev 1  |  11 September 2026  |  {i+1}/{len(doc)}",fontsize=7,color=(.25,.35,.4))
    doc.save(path,garbage=4,deflate=True)
    text="\n".join(page.get_text() for page in doc)
    count=len(doc); doc.close()
    return {"pages":count,"extracted_characters":len(text)}

summary={}
for stem in ["ARGUS_Propulsion_Review","Decision_Memo","Hull_Interface_v1","Electrical_Budget_v1"]:
    nodes=list(blocks((BASE/(stem+".md")).read_text(encoding="utf-8")))
    body=html_body(nodes)
    screen_css="body{font:16px/1.55 system-ui,sans-serif;max-width:1120px;margin:40px auto;padding:0 25px;color:#203641}h1,h2,h3{color:#123c50}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #bfd0d8;padding:9px;text-align:left;vertical-align:top}th{background:#e4eff3}pre{overflow:auto;background:#f2f5f6;padding:14px}a{color:#14617b}code{font-size:.9em}"
    (BASE/(stem+".html")).write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{stem}</title><style>{screen_css}</style><body>{body}</body></html>',encoding="utf-8")
    write_word(nodes,BASE/(stem+".docx"))
    summary[stem]=write_pdf(body,BASE/(stem+".pdf"),hull=stem=="Hull_Interface_v1")
(BASE/"calculations/render_verification.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(json.dumps(summary,indent=2))
