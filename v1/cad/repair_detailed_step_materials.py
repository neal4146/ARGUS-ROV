"""Preserve physical materials on STEP files with nested one-solid wrappers.

Migration for the first Rev B export. The builder now normalizes each physical
part to a Solid and does not need this pass for subsequent builds.
"""
from pathlib import Path
import json
import os
import sys
import traceback
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_HAsciiString
from OCP.TDF import TDF_Label, TDF_LabelSequence, TDF_ChildIterator
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static


def main():
    root=Path(__file__).resolve().parent/"detailed"
    parts={p["name"]:p for p in json.loads((root/"component_manifest.json").read_text())}
    materials=json.loads((root/"materials.json").read_text())
    doc=TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    reader=STEPCAFControl_Reader();reader.SetNameMode(True);reader.SetColorMode(True);reader.SetMatMode(True)
    path=root/"ARGUS_V1_RevB_Detailed.step"
    print("Reading nested STEP material assignments...",flush=True)
    assert reader.ReadFile(str(path))==IFSelect_RetDone and reader.Transfer(doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());mt=XCAFDoc_DocumentTool.MaterialTool_s(doc.Main())
    ml={k:mt.AddMaterial(TCollection_HAsciiString(m["name"]),TCollection_HAsciiString(m["status"]),
                        (m["density"] or 0)/1000,TCollection_HAsciiString("g/cm^3"),TCollection_HAsciiString("mass density")) for k,m in materials.items()}
    assigned=set()

    def apply(label,mat):
        referred=TDF_Label()
        if st.GetReferredShape_s(label,referred):label=referred
        mt.SetMaterial(label,ml[mat])
        children=TDF_LabelSequence()
        if st.GetComponents_s(label,children):
            for i in range(1,children.Length()+1):apply(children.Value(i),mat)

    iterator=TDF_ChildIterator(doc.Main(),True)
    matches=[]
    while iterator.More():
        label=iterator.Value();attr=TDataStd_Name()
        if label.FindAttribute(TDataStd_Name.GetID_s(),attr):
            name=attr.Get().ToExtString()
            if name in parts:matches.append((label,name))
        iterator.Next()
    for label,name in matches:apply(label,parts[name]["material"]);assigned.add(name)
    assert assigned==set(parts),sorted(set(parts)-assigned)
    print(f"Propagated materials for {len(assigned)} components; writing corrected STEP...",flush=True)
    writer=STEPCAFControl_Writer();writer.SetMaterialMode(True);writer.SetNameMode(True);writer.SetColorMode(True)
    Interface_Static.SetIVal_s("write.surfacecurve.mode",1)
    assert writer.Transfer(doc,STEPControl_AsIs)
    temporary=root/"ARGUS_V1_RevB_Detailed.materials.step"
    assert writer.Write(str(temporary))==IFSelect_RetDone
    temporary.replace(path)
    print("Material assignment migration complete",flush=True)


if __name__=="__main__":
    code=0
    try:main()
    except Exception:traceback.print_exc();code=1
    sys.stdout.flush();sys.stderr.flush()
    if os.name=="nt":os._exit(code)
    raise SystemExit(code)
