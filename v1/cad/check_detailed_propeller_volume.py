"""Compare adaptive volume integration of source and delivered propellers."""
import json
import os
import sys
import traceback
import cadquery as cq
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IFSelect import IFSelect_RetDone
import build_v1_detailed as b


def main():
    source=cq.Shape.importBrep(str(b.VENDOR/'T200_Propeller_Repaired.brep'))
    report={'source':{}}
    for tolerance in (None,1e-6,1e-8):
        value=source.Volume(tolerance)
        report['source'][str(tolerance)]=value
        print('Source volume',tolerance,value,flush=True)
    doc=TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
    reader=STEPCAFControl_Reader();reader.SetNameMode(True)
    assert reader.ReadFile(str(b.OUT/'ARGUS_V1_RevB_Detailed.step'))==IFSelect_RetDone and reader.Transfer(doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());roots=TDF_LabelSequence();st.GetFreeShapes(roots)
    children=TDF_LabelSequence();st.GetComponents_s(roots.Value(1),children)
    for index in range(1,children.Length()+1):
        label=children.Value(index);attribute=TDataStd_Name()
        assert label.FindAttribute(TDataStd_Name.GetID_s(),attribute)
        name=attribute.Get().ToExtString()
        if name!='M1_FP_T200_Propeller':continue
        referred=TDF_Label();assert st.GetReferredShape_s(label,referred)
        local=cq.Shape.cast(st.GetShape_s(referred)).Solids()[0]
        report['export']={}
        for tolerance in (None,1e-6,1e-8):
            value=local.Volume(tolerance)
            report['export'][str(tolerance)]=value
            print('Export volume',tolerance,value,flush=True)
        report['local_bounds']=b.bbox(local)
        report['source_bounds']=b.bbox(source.translate(b.base.vec(b.P['source_t200_foot'])*-1))
        break
    (b.OUT/'propeller_volume_integration.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':
    code=0
    try:main()
    except Exception:traceback.print_exc();code=1
    sys.stdout.flush();sys.stderr.flush()
    if os.name=='nt':os._exit(code)
    raise SystemExit(code)
