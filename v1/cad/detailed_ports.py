"""Rear port layout; exact vendor parts and explicitly proposed cable interfaces."""
import math
import cadquery as cq


def build_ports(model, b):
    b.MATERIALS.update({
        "Al7075": {"name": "7075-T6 aluminum, hard anodized", "density": 2810., "color": "#2d3b44",
                   "status": "WetLink body/plug material; nominal density", "source": "https://bluerobotics.com/wp-content/uploads/2025/11/WLP-DATASHEET-v1.4-AUG2025.pdf"},
        "BunaN": {"name": "Buna-N elastomer, 70A", "density": None, "color": "#192329",
                  "status": "Vendor seal material; uncompressed seal geometry", "source": b.SOURCES["enclosure"]},
        "vent_mixed": {"name": "Vent assembly, supplier controlled materials", "density": None, "color": "#455865",
                       "status": "Supplier assembly; individual metal grades not inferred", "source": b.SOURCES["enclosure"]},
    })

    def load(folder):
        path=next(p for p in (b.VENDOR/folder).iterdir() if p.suffix.lower()==".step")
        return cq.importers.importStep(str(path)).val().Solids()

    def root_threads(shape):
        # Model external M10 thread at its root within a tapped hole. The source
        # external envelope is kept above the mounting plane (local Y=20).
        mask=b.base.box((-30,30),(20,70),(-30,30)).fuse(b.base.cylinder(8.3,(0,-1,0),(0,1,0),21))
        return shape.intersect(mask).clean()

    blank=root_threads(load("WL-M10-BLANK-PUBLIC")[0])
    small=load("WLP-M10-4.5MM-R1")
    small[0]=root_threads(small[0])
    vent=[s.rotate((0,0,0),(1,0,0),180) for s in load("VENT-M10-R1")]
    vent[0]=root_threads(vent[0])
    nut=load("WL-M10-NUT-R1")[0]

    # Public 6.5 mm STEP has three open shells. This closed interface model is
    # deliberately not represented as the exact supplier manufacturing solid.
    body=b.base.cylinder(8.3,(0,0,0),(0,1,0),20).fuse(b.base.cylinder(16,(0,20,0),(0,1,0),18))
    body=body.cut(b.base.cylinder(6.85,(0,-1,0),(0,1,0),40)).clean()
    plug=cq.Workplane("XY").polygon(6,14/math.cos(math.pi/6)).extrude(6).val()
    plug=plug.cut(cq.Solid.makeCylinder(3.425,6)).located(cq.Plane((0,38,0),(1,0,0),(0,1,0)).location)

    model.port_layout=[]
    model.expected_contact_pairs=set()
    for size in ("4","3"):
        cap=next(p for p in model.parts if p["name"]==f"E{size}_Rear_EndCap")
        source=cq.importers.importStep(str(b.VENDOR/b.FILES["rear"+size])).val()
        coords={}
        for f in source.Faces():
            if f.geomType()!="CYLINDER":continue
            c=f._geomAdaptor().Cylinder();a=c.Axis();p=a.Location();r=c.Radius()
            if abs(a.Direction().Z())>.99 and (abs(r-5.25)<.01 or abs(r-5.1)<.01):
                coords[(round(p.X(),5),round(p.Y(),5))]=abs(r-5.1)<.01
        assert len(coords)==(18 if size=="4" else 4)
        # Outer ring receives thruster cables; interior holes stay available for
        # service and future sensors. Allocation is a proposed wiring interface.
        ordered=sorted(coords, key=lambda uv:(-math.hypot(*uv),math.atan2(uv[1],uv[0])))
        for index,(u,v) in enumerate(ordered):
            if size=="4":
                role=f"Thruster_M{index+1}" if index<6 else ("Tether" if index==6 else ("BatteryPower" if index==7 else ("Vent" if index==8 else "SpareBlank")))
            else:role=("BatteryPower","Vent","SpareBlank","SpareBlank")[index]
            name=f"E{size}_Port{index+1:02}_{role}"
            y=b.P["tube_y"][size];mount_x=cap["bbox"][0]
            plane=cq.Plane((mount_x+20,y+v,u),(0,0,1),(0,-1,0))
            # Plane local +Y maps world -X; local source Y=20 is rear cap face.
            if role.startswith("Thruster") or role=="BatteryPower":
                pieces=[(body,"Body","Al7075"),(plug,"CompressionPlug","Al7075")]
                src="Proposed 6.5 mm WetLink interface: vendor mounting datum and overall length; simplified body, bore and threads. Public source has open shells."
            elif role=="Tether":
                pieces=[(small[0],"Body","Al7075"),(small[1],"CompressionPlug","Al7075"),(small[2],"BulkheadSeal","BunaN")]
                src="Manufacturer WLP-M10-4.5MM-R1; external mounting thread represented at root diameter"
            elif role=="Vent":
                pieces=[(s,label,mat) for s,label,mat in zip(vent,("Body","Plug","Seal1","Seal2"),("vent_mixed","vent_mixed","BunaN","BunaN"))]
                src="Manufacturer VENT-M10-R1; external mounting thread represented at root diameter"
            else:
                pieces=[(blank,"BlankPlug","Al7075")]
                src="Manufacturer WL-M10-BLANK-PUBLIC; external mounting thread represented at root diameter"
            for shape,label,material in pieces:
                partname=name+"_"+label
                model.add(partname,shape,material,"ports",source=src,included_in="E"+size,location=plane.location,
                          mesh_key="Port_"+("6.5" if role.startswith("Thruster") or role=="BatteryPower" else role)+"_"+label,
                          explode=(-190,0,0),mate=name)
                if label=="BulkheadSeal":model.expected_contact_pairs.add(frozenset((partname,cap["name"])))
            if coords[(u,v)]:
                # Threaded holes need no nut; plain holes use the vendor M10 nut.
                thickness=10 if size=="4" else 6
                loc=cq.Plane((mount_x+thickness+4,y+v,u),(1,0,0),(0,0,1)).location
                model.add(name+"_RetainingNut",nut,"Al7075","ports",source="Manufacturer WL-M10-NUT-R1",
                          included_in="E"+size,location=loc,mesh_key="Port_M10Nut",explode=(-120,0,0),mate=name)
            model.port_layout.append(dict(enclosure=size,port=index+1,role=role,cap_u_mm=u,cap_v_mm=v,
                                          requires_nut=coords[(u,v)],geometry_source=src))
