"""Read project Office/PDF/archive context; do not alter source documents."""
from pathlib import Path
from zipfile import ZipFile
import json
import xml.etree.ElementTree as ET
import pymupdf
import openpyxl

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "evidence" / "local_context"
OUT.mkdir(parents=True, exist_ok=True)
inventory = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file() or OUT.parents[1] in path.parents or path.name.startswith("~$"):
        continue
    rel = str(path.relative_to(ROOT))
    suffix = path.suffix.lower()
    text = None
    try:
        if suffix == ".docx":
            with ZipFile(path) as archive:
                root = ET.fromstring(archive.read("word/document.xml"))
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            text = "\n".join("".join(t.text or "" for t in p.findall(".//w:t", ns))
                             for p in root.findall(".//w:p", ns))
        elif suffix == ".pdf":
            with pymupdf.open(path) as pdf:
                text = "\n".join(f"PAGE {i+1}\n{page.get_text()}" for i, page in enumerate(pdf))
        elif suffix == ".pptx":
            with ZipFile(path) as archive:
                names = sorted(n for n in archive.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
                text = "\n".join(n + "\n" + "\n".join(t.text or "" for t in ET.fromstring(archive.read(n)).iter()
                                                        if t.tag.endswith("}t")) for n in names)
        elif suffix == ".xlsx":
            wb = openpyxl.load_workbook(path, data_only=False, read_only=True)
            text = "\n".join("SHEET " + sheet.title + "\n" + "\n".join(
                " | ".join(str(value) if value is not None else "" for value in row)
                for row in sheet.iter_rows(values_only=True)) for sheet in wb)
            wb.close()
        elif suffix == ".zip":
            with ZipFile(path) as archive:
                text = "\n".join(f"{item.filename}\t{item.file_size}" for item in archive.infolist())
        elif suffix == ".url":
            text = path.read_text(encoding="utf-8-sig")
        if text is not None:
            target = OUT / (rel.replace("\\", "__").replace("/", "__") + ".txt")
            target.write_text(text, encoding="utf-8")
        inventory.append({"file": rel, "bytes": path.stat().st_size, "text_characters": len(text) if text is not None else None})
    except Exception as exc:
        inventory.append({"file": rel, "error": str(exc)})
(OUT.parent / "local_inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
print(json.dumps(inventory, indent=2))
