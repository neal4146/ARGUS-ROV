"""Independent STEP/material and DXF round-trip checks of the delivered files."""
import json
import os
import sys
import time
import traceback
from pathlib import Path
import cadquery as cq
import ezdxf
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_Material
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from build_v1_detailed import bbox


def main():
    root=Path(__file__).resolve().parent/"detailed"
    # These source geometry values are written immediately after STEP export,
    # so export checking can run independently of the assembly fit calculations.
    manifest=json.loads((root/"component_manifest.json").read_text())
    expected={"solid_count":len(manifest),"sum_solid_volumes_mm3":sum(p["volume_mm3"] for p in manifest),
              "bbox":[min(p["bbox"][i] for p in manifest) for i in range(3)]+[max(p["bbox"][i] for p in manifest) for i in range(3,6)]}
    path=root/"ARGUS_V1_RevB_Detailed.step"
    print("Reading delivered STEP geometry and material table...",flush=True)
    start=time.monotonic()
    doc=TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    reader=STEPCAFControl_Reader();reader.SetColorMode(True);reader.SetNameMode(True);reader.SetMatMode(True)
    assert reader.ReadFile(str(path))==IFSelect_RetDone
    assert reader.Transfer(doc)
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());roots=TDF_LabelSequence();tool.GetFreeShapes(roots)
    shape=cq.Compound.makeCompound([cq.Shape.cast(tool.GetShape_s(roots.Value(i))) for i in range(1,roots.Length()+1)])
    solids=shape.Solids()
    print(f"Imported {len(solids)} solids; checking topology...",flush=True)
    invalid=[i for i,s in enumerate(solids) if not s.isValid() or not all(shell.Closed() for shell in s.Shells())]
    bound=bbox(shape)
    delta=max(abs(a-b) for a,b in zip(bound,expected["bbox"]))
    print("Checking imported solid volumes...",flush=True)
    assert len(solids)==len(manifest),"STEP component count changed"
    # Use the same explicit adaptive integration as the source for the curved
    # blades. The kernel's default quadrature varies with STEP parameterization.
    volumes=[s.Volume(p.get("volume_integration_tolerance")) for s,p in zip(solids,manifest)];volume=sum(volumes)
    volume_delta=abs(volume-expected["sum_solid_volumes_mm3"])
    mattool=XCAFDoc_DocumentTool.MaterialTool_s(doc.Main());labels=TDF_LabelSequence();mattool.GetMaterialLabels(labels)
    materials=[]
    for i in range(1,labels.Length()+1):
        attr=XCAFDoc_Material()
        assert labels.Value(i).FindAttribute(XCAFDoc_Material.GetID_s(),attr)
        materials.append(dict(name=attr.GetName().ToCString(),density_g_cm3=attr.GetDensity()))
    required={m["name"] for m in json.loads((root/"materials.json").read_text()).values()}
    # Unused material definitions may legitimately not survive STEP export.
    volume_diagnostics=[]
    if volume_delta>=1 and len(manifest)==len(volumes):
        volume_diagnostics=sorted([dict(index=i,name=p["name"],source_mm3=p["volume_mm3"],imported_mm3=v,delta_mm3=v-p["volume_mm3"])
                                  for i,(p,v) in enumerate(zip(manifest,volumes))],key=lambda x:abs(x["delta_mm3"]),reverse=True)[:15]
    defs=json.loads((root/"materials.json").read_text())
    required={defs[p["material"]]["name"] for p in manifest}
    material_missing=sorted(required-{m["name"] for m in materials})
    density_errors=[]
    for mat in materials:
        original=next((m for m in defs.values() if m["name"]==mat["name"]),None)
        if original and original["density"] is not None and abs(mat["density_g_cm3"]-original["density"]/1000)>1e-8:
            density_errors.append(mat)
    drawings=[]
    for name,ref in json.loads((root/"drawing_manifest.json").read_text()).items():
        f=root/"drawings"/(name+".dxf");d=ezdxf.readfile(f)
        imported=cq.importers.importDXF(str(f)).wires().toPending().extrude(1).val()
        difference=abs(imported.Volume()-ref["area_mm2"])
        drawings.append(dict(file=f.name,units=d.units,area_difference_mm2=difference,
                             passed=d.units==4 and difference<.001))
    custom_parts=[];by_name={p["name"]:p for p in manifest}
    for f in sorted((root/"parts").glob("*.step")):
        ref=by_name[f.stem];s=cq.importers.importStep(str(f)).val();sv=s.Solids()
        difference=max(abs(a-b) for a,b in zip(bbox(s),ref["bbox"]))
        material_present=defs[ref["material"]]["name"] in f.read_text(errors="replace")
        custom_parts.append(dict(file=f.name,bbox_difference_mm=difference,material_present=material_present,
                                 passed=len(sv)==1 and s.isValid() and all(sh.Closed() for sh in s.Shells()) and difference<.01 and material_present))
    materials=list({(m["name"],m["density_g_cm3"]):m for m in materials}.values())
    print("Checking DXF profiles and material records complete",flush=True)
    report=dict(solids=len(solids),expected_solids=expected["solid_count"],invalid_solids=invalid,
                bbox_difference_mm=delta,volume_difference_mm3=volume_delta,volume_diagnostics=volume_diagnostics,
                adaptive_volume_integration={p["name"]:p["volume_integration_tolerance"] for p in manifest if p.get("volume_integration_tolerance")},
                material_definitions=materials,missing_materials=material_missing,density_errors=density_errors,
                drawings=drawings,custom_parts=custom_parts,elapsed_seconds=round(time.monotonic()-start,2))
    report["passed"]=not invalid and len(solids)==expected["solid_count"] and delta<.01 and volume_delta<1 and not material_missing and not density_errors and all(d["passed"] for d in drawings+custom_parts)
    (root/"export_validation.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)
    assert report["passed"],"Delivered export integrity check failed"


if __name__=="__main__":
    status=0
    try:main()
    except Exception:traceback.print_exc();status=1
    sys.stdout.flush();sys.stderr.flush()
    if os.name=="nt":os._exit(status)
    raise SystemExit(status)
