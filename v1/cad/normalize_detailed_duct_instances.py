"""Normalize the remaining three duct instances without rebuilding checked parts."""
import csv
import json
import os
import sys
import traceback
from types import SimpleNamespace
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
    root=b.OUT
    manifest=json.loads((root/"component_manifest.json").read_text())
    by_name={p["name"]:p for p in manifest}
    b.MATERIALS=json.loads((root/"materials.json").read_text())
    changed={n+"_T200_DuctAndFoot" for n in ("M2_FS","M3_RP","M4_RS")}
    normalized={}
    notes=json.loads((root/"placed_geometry_repairs.json").read_text())
    for name in sorted(changed):
        shape=cq.importers.importStep(str(b.VENDOR/(name+"_Healed.step"))).val().Solids()[0]
        assert shape.isValid() and all(s.Closed() for s in shape.Shells())
        delta=max(abs(a-c) for a,c in zip(b.bbox(shape),by_name[name]["bbox"]))
        assert delta<b.P["duct_normalization_bbox_tol"]
        normalized[name]=shape
        notes.append(dict(part=name,method="Mounting rotation baked through standalone STEP pcurve normalization",
                          bbox_difference_mm=delta,valid=True,closed=True))
    print("Reading the checked assembly and its named component placements...",flush=True)
    path=root/"ARGUS_V1_RevB_Detailed.step"
    doc=TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    reader=STEPCAFControl_Reader();reader.SetNameMode(True);reader.SetColorMode(True);reader.SetMatMode(True)
    assert reader.ReadFile(str(path))==IFSelect_RetDone and reader.Transfer(doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());roots=TDF_LabelSequence();st.GetFreeShapes(roots)
    assert roots.Length()==1
    children=TDF_LabelSequence();assert st.GetComponents_s(roots.Value(1),children)
    assert children.Length()==len(manifest)
    model=SimpleNamespace(assembly=cq.Assembly(name="ARGUS_V1_RevB_Detailed"),parts=manifest)
    worlds={};seen=set()
    for index in range(1,children.Length()+1):
        label=children.Value(index);attribute=TDataStd_Name()
        assert label.FindAttribute(TDataStd_Name.GetID_s(),attribute)
        name=attribute.Get().ToExtString();assert name in by_name and name not in seen,name
        seen.add(name);p=by_name[name]
        if name in normalized:shape=normalized[name];loc=cq.Location()
        else:
            referred=TDF_Label();assert st.GetReferredShape_s(label,referred)
            solids=cq.Shape.cast(st.GetShape_s(referred)).Solids();assert len(solids)==1
            shape=solids[0];loc=cq.Location(st.GetLocation_s(label))
        world=shape.moved(loc);worlds[name]=world
        if name not in changed:assert max(abs(a-c) for a,c in zip(b.bbox(world),p["bbox"]))<.01,name
        mat=b.MATERIALS[p["material"]];rgb=[int(mat["color"][i:i+2],16)/255 for i in (1,3,5)]
        model.assembly.add(shape,name=name,loc=loc,color=cq.Color(*rgb,mat.get("alpha",1)))
    assert seen==set(by_name)
    print("Rechecking the three normalized ducts against external components...",flush=True)
    tested=0;conflicts=[];plane_separated=[]
    world_bounds={name:b.bbox(shape) for name,shape in worlds.items()}
    for name in sorted(changed):
        shape=worlds[name];a=b.bbox(shape);mate=by_name[name]["mass_included_in"]
        spec=next(t for t in b.base.P["thrusters"] if t["name"]==mate)
        mounting_plane=cq.Plane(spec["foot"],b.base.unit(spec["nose"])*-1,b.base.unit(spec["n"]))
        duct_min_normal=b.bbox(mounting_plane.toLocalCoords(shape))[2]
        for other,p in by_name.items():
            if p["group"]=="thrusters" and p["mass_included_in"]==mate:continue
            c=world_bounds[other]
            if any(min(a[i+3],c[i+3])-max(a[i],c[i])<=b.P["tol"] for i in range(3)):continue
            # A common mounting plane is an exact separating plane for the
            # frame and the exterior duct. This avoids ill-conditioned Boolean
            # calculations on coplanar contact faces, without ignoring a part.
            other_max_normal=b.bbox(mounting_plane.toLocalCoords(worlds[other]))[5]
            if duct_min_normal>=-b.P["tol"] and other_max_normal<=b.P["tol"]:
                plane_separated.append(dict(a=name,b=other,duct_min_normal_mm=duct_min_normal,other_max_normal_mm=other_max_normal));continue
            print("Boolean check: "+name+" / "+other,flush=True)
            tested+=1;volume=shape.intersect(worlds[other],tol=b.P["tol"]).Volume()
            if volume>b.P["collision_mm3"]:conflicts.append(dict(a=name,b=other,mm3=volume))
        print(f"Checked {name}",flush=True)
    assert not conflicts,conflicts
    for name,shape in normalized.items():
        p=by_name[name];p["bbox"]=b.bbox(shape);p["volume_mm3"]=shape.Volume()
        p["source"]+="; mounting rotation baked through standalone STEP pcurve normalization"
    print("Writing the assembly with normalized duct geometry and all materials...",flush=True)
    temporary=root/"ARGUS_V1_RevB_Normalized.step"
    b.export_material_step(model,temporary)
    temporary.replace(path)
    metrics=json.loads((root/"validation.json").read_text())
    bounds=[min(p["bbox"][i] for p in manifest) for i in range(3)]+[max(p["bbox"][i] for p in manifest) for i in range(3,6)]
    metrics.update(bbox=bounds,envelope_xyz_mm=[bounds[i+3]-bounds[i] for i in range(3)],
                   sum_solid_volumes_mm3=sum(p["volume_mm3"] for p in manifest),
                   duct_normalization=dict(changed_components=sorted(changed),additional_pairs_tested=tested,
                                           separating_plane_checks=plane_separated,boolean_fuzzy_tolerance_mm=b.P["tol"],collisions=conflicts,
                                           max_component_bbox_change_mm=max(n["bbox_difference_mm"] for n in notes),
                                           note="Purchased T200 mass budgets retained; changes to computed local bounds are recorded."))
    (root/"component_manifest.json").write_text(json.dumps(manifest,indent=2))
    (root/"validation.json").write_text(json.dumps(metrics,indent=2))
    (root/"placed_geometry_repairs.json").write_text(json.dumps(notes,indent=2))
    params=json.loads((root/"design_parameters.json").read_text());params["RevB"]["duct_normalization_bbox_tol"]=b.P["duct_normalization_bbox_tol"]
    (root/"design_parameters.json").write_text(json.dumps(params,indent=2))
    bom=root/"ARGUS_V1_RevB_Materials_BOM.csv"
    with bom.open(encoding="utf-8-sig",newline="") as stream:rows=list(csv.DictReader(stream))
    for row in rows:
        if row["name"] in changed:row["source"]=by_name[row["name"]]["source"]
    with bom.open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)
    print("Updating the three duct meshes in the offline viewer...",flush=True)
    viewer=root/"ARGUS_V1_RevB_Interactive.html";html=viewer.read_text(encoding="utf-8")
    start=html.index("const MODEL=")+len("const MODEL=");end=html.index(";\n",start)
    data=json.loads(html[start:end]);data["metrics"]=metrics
    for instance in data["instances"]:
        name=instance["name"]
        if name not in changed:continue
        vertices,triangles=normalized[name].tessellate(b.P["mesh_tol"],b.P["mesh_angle"])
        data["meshes"][name]={"vertices":[round(v,5) for vertex in vertices for v in vertex.toTuple()],"triangles":[i for face in triangles for i in face]}
        instance.update(mesh=name,matrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],source=by_name[name]["source"])
    viewer.write_text(html[:start]+json.dumps(data,separators=(",",":"))+html[end:],encoding="utf-8")
    print(json.dumps(metrics["duct_normalization"],indent=2),flush=True)


if __name__=="__main__":
    code=0
    try:main()
    except Exception:traceback.print_exc();code=1
    sys.stdout.flush();sys.stderr.flush()
    if os.name=="nt":os._exit(code)
    raise SystemExit(code)
