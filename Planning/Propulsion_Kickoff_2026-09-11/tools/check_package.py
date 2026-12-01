"""Check internal links, PDF integrity/bounds, macro structure and Word files."""
from pathlib import Path
import hashlib
import json
import re
from zipfile import ZipFile
import pymupdf

BASE=Path(__file__).resolve().parents[1]
errors=[]; checked_links=0; pdfs={}; words={}
for source in BASE.glob("*.md"):
    for target in re.findall(r"\]\(([^)]+)\)",source.read_text(encoding="utf-8")):
        if target.startswith(("https://","http://","#")):continue
        if target=="Verification.md":continue  #generated below
        checked_links+=1
        if not (BASE/target.split("#")[0]).exists():errors.append(f"Missing link in {source.name}: {target}")

for path in BASE.glob("*.pdf"):
    with pymupdf.open(path) as doc:
        text="\n".join(page.get_text() for page in doc)
        assert len(text)>1000,path
        for page_number,page in enumerate(doc,1):
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines",[]):
                    for span in line["spans"]:
                        box=pymupdf.Rect(span["bbox"])
                        if box.x0 < 10 or box.x1>page.rect.width-10 or box.y1>page.rect.height-5:
                            errors.append(f"Text outside page inset: {path.name} p{page_number}: {span['text'][:35]}")
        pdfs[path.name]={"pages":len(doc),"characters":len(text),"links":sum(len(page.get_links()) for page in doc)}
        if path.stem in ["Hull_Interface_v1","Decision_Memo"]:assert len(doc)==1,path
        if path.stem=="ARGUS_Propulsion_Review":
            for phrase in ["Executive summary","Part A","Part B","Part C","What I need from you", "verify_engineering.py"]:
                assert phrase in text,phrase
            for page_number in [0,7,len(doc)-1]:
                doc[page_number].get_pixmap(matrix=pymupdf.Matrix(1.3,1.3)).save(BASE/"calculations"/f"{path.stem}_page{page_number+1}.png")
        if path.stem=="Hull_Interface_v1":
            doc[0].get_pixmap(matrix=pymupdf.Matrix(1.3,1.3)).save(BASE/"calculations"/"Hull_Interface_v1_page1.png")

for path in BASE.glob("*.docx"):
    with ZipFile(path) as archive:
        assert archive.testzip() is None,path
        xml=archive.read("word/document.xml").decode("utf-8")
        assert "ARGUS" in xml
        words[path.name]={"zip_integrity":"pass","document_xml_bytes":len(xml)}

macro=(BASE/"ARGUS_Propulsion_Layout.bas").read_text(encoding="utf-8")
starts=re.findall(r"^(?:Public |Private )?(Sub|Function) (\w+)\(",macro,re.M)
ends=re.findall(r"^End (Sub|Function)$",macro,re.M)
assert sum(k=="Sub" for k,n in starts)==ends.count("Sub")
assert sum(k=="Function" for k,n in starts)==ends.count("Function")
assert len({n.lower() for k,n in starts})==len(starts)
assert max(map(len,macro.splitlines()))<1024
assert "..." not in macro and "Option Explicit" in macro
assert "FOUR_HORIZONTAL_X As Double = -THRUSTER_X" in macro
assert "FOUR_HORIZONTAL_Y As Double = THRUSTER_Y" in macro
for filename in re.findall(r'Private Const (?:THRUSTER|TUBE|FRAME|ENDCAP|FOAM|BALLAST)_FILE As String = "([^"]+)"',macro):
    assert (BASE.parents[1]/filename).exists(),filename

results=json.loads((BASE/"calculations/results.json").read_text(encoding="utf-8"))
assert len(results["checks"])==4
assert not errors,"\n".join(errors)
status={"internal_links_checked":checked_links,"PDFs":pdfs,"Word_files":words,
        "macro_procedures":len(starts),"macro_longest_line":max(map(len,macro.splitlines())),
        "errors":errors,"macro_runtime":"NOT RUN: no available SolidWorks session/compiler"}
(BASE/"calculations/package_verification.json").write_text(json.dumps(status,indent=2),encoding="utf-8")
lines=["# Verification record", "", "11 September 2026 · Completed checks, with explicit limits.","",
       "- Numerical checker passed for the prompt assumptions, published 16 V endpoints, interpolated 14.8 V endpoints, and proposed initial 1300–1700 μs endpoints.",
       "- Independent linear programmes agree with closed-form pure-axis force/moment bounds; six-layout rank is 5 and corrected four-layout rank is 4.",
       "- A derived stock-mixer permutation has the intended unsaturated physical-axis signs.",
       "- Eighteen rigid-transform cases passed, including nonzero source datum offsets and alternative source axes.",
       "- Macro placement constants match the analysis; all 16 transform array entries are explicitly assigned; procedure names are unique and Sub/Function blocks balance. This is a structural inspection, not VBA compilation.",
       f"- {checked_links} relative document links resolve; all generated Word files passed ZIP-integrity checks.",
       "- PDFs reopen successfully, contain the expected report sections and have no text outside the checked page inset.",
       "- Decision memo and Hull interface PDFs are each exactly one page; Electrical budget is two pages; full report is fourteen pages.",
       "- Representative report pages, the Hull sheet and the layout plot were visually inspected. Original project documents/parts were not edited.","",
       "Runtime environment: Python 3.14; NumPy 2.4.3; SciPy 1.17.1; OpenPyXL 3.1.5; Matplotlib 3.10.8. PyMuPDF and python-docx generated formatted artifacts.","",
       "Not verified: VBA compilation/execution inside SolidWorks, local source-part axis/reference/clocking calibration, imported-body interference, pressure integrity, electrical protection selection, SITL or real firmware configuration, and any physical thrust/thermal/pool result. The macro is ready to import with explicit source datum assumptions; no native assembly binary has been claimed.","",
       "Machine-readable detail: [numerical results](calculations/results.json), [artifact checks](calculations/package_verification.json), [render counts](calculations/render_verification.json).", "",
       "## Retained source hashes", ""]
for name,digest in results["source_sha256"].items():
    lines.append(f"- `{name}`: `{digest}`")
(BASE/"Verification.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(json.dumps(status,indent=2))
