"""Create a portable vector PDF review book from checked CAD exports and views."""
from pathlib import Path
from collections import Counter
import json
import textwrap
import hashlib
import zipfile
import ast
import os
os.environ.setdefault("MPLCONFIGDIR",str(Path(__file__).resolve().parent/".review_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import ezdxf
from ezdxf.path import make_path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"detailed"
INK="#193946";TEAL="#168b88";GRAY="#526b75"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"text.color":INK,"axes.edgecolor":INK})


def page(title, subtitle, index):
    fig=plt.figure(figsize=(16.54,11.69),facecolor="white")
    fig.text(.035,.953,"ARGUS / V1",fontsize=24,weight="bold",color=INK)
    fig.text(.965,.957,"REV B   |   OPEN FRAME PROPOSAL",fontsize=10,ha="right",color=TEAL)
    fig.add_artist(plt.Line2D([.035,.965],[.935,.935],transform=fig.transFigure,color=TEAL,lw=1.4))
    fig.text(.035,.902,title,fontsize=19,weight="bold")
    fig.text(.035,.876,subtitle,fontsize=10,color=GRAY)
    fig.text(.035,.031,"DESIGN REVIEW ONLY  /  mm unless stated  /  X forward, Y up, Z starboard",fontsize=9,color=GRAY)
    fig.text(.965,.031,f"ARGUS V1 / REV B     {index:02}",fontsize=9,ha="right",color=GRAY)
    return fig


def paragraph(fig,x,y,text,width=48,size=11,color=INK):
    lines=[]
    for line in text.split("\n"):
        lines.extend(textwrap.wrap(line,width=width) or [""])
    fig.text(x,y,"\n".join(lines),fontsize=size,va="top",linespacing=1.5,color=color)
    return y-len(lines)*size/72/11.69*1.5


def dimension(ax,a,b,label,offset,vertical=False):
    if vertical:
        x=a[0]+offset; p=(x,a[1]);q=(x,b[1])
        ax.plot([a[0],x],[a[1],a[1]],color=GRAY,lw=.6);ax.plot([b[0],x],[b[1],b[1]],color=GRAY,lw=.6)
        ax.annotate("",p,q,arrowprops=dict(arrowstyle="<->",color=GRAY,lw=.8))
        ax.text(x-3,(a[1]+b[1])/2,label,rotation=90,va="center",ha="right",fontsize=11)
    else:
        y=a[1]+offset;p=(a[0],y);q=(b[0],y)
        ax.plot([a[0],a[0]],[a[1],y],color=GRAY,lw=.6);ax.plot([b[0],b[0]],[b[1],y],color=GRAY,lw=.6)
        ax.annotate("",p,q,arrowprops=dict(arrowstyle="<->",color=GRAY,lw=.8))
        ax.text((a[0]+b[0])/2,y+3,label,ha="center",va="bottom",fontsize=11)


NOTES={
 "P1_BottomPlate":("P1 / Bottom plate","HDPE 12.7 / QTY 1",["370 x 260 chamfered outline.","Two 130 x 34 through windows, R8. Centers X=0, Z=+/-34.","Skid holes: 4 x DIA 5.5 at X=+/-70, Z=+/-105.","Ballast slots: width 6.6; overall length 116.6; centers Z=+/-85.","Original joint and tether patterns retained.","Profile coordinates: horizontal X; vertical Z."]),
 "P2_TopPlate":("P2 / Top plate","HDPE 12.7 / QTY 1",["370 x 260 chamfered outline.","Two 130 x 34 through windows, R8. Centers X=0, Z=+/-34.","Foam holes: 4 x DIA 6.6 at X=+/-120, Z=+/-80.","Handle holes: 2 x DIA 6.6 at X=0, Z=+/-65.","Original frame joint pattern retained.","Profile coordinates: horizontal X; vertical Z."]),
 "P3_SidePanel":("P3 / Port and starboard side panels","HDPE 12.7 / QTY 2",["250 x 240 outline.","Four 44 x 62 through windows, R8. Centers X=+/-47; world Y=82 and 204.","T200 mounting center: X=0, world Y=150.","T200: central DIA 6.6; four DIA 3.4 on DIA 19 pitch circle.","Edge pilots: DIA 3.2 x 30 deep. Use part STEP for edge locations; separate drilling operation.","Profile coordinates: X, Y-12.7."]),
 "P4_CornerPanel":("P4 / Corner thruster mounting panels","HDPE 12.7 / QTY 4",["50 x 240 outline.","Retain the 45-degree corner mounting layout.","T200 center: panel width center; world Y=132.7.","T200: central DIA 6.6; four DIA 3.4 on DIA 19 pitch circle.","Edge pilots: DIA 3.2 x 30 deep; separate operation.","Router profile excludes edge pilots. Use solid part for drilling location."]),
 "P5_Bulkhead":("P5 / Enclosure support bulkheads","HDPE 12.7 / QTY 2",["234.6 x 240 outline.","Upper opening DIA 117 at world Y=187, Z=0.","Lower opening DIA 92 at world Y=67, Z=0.","Cable access DIA 25 at world Y=187, Z=+/-90.","Compressed neoprene radial thickness: 1.35 upper, 1.55 lower.","Edge pilots: DIA 3.2 x 30 deep. Profile coordinates: Z, Y-12.7."]),
 "P9_Skid_ThroughProfile":("P9 / Ground skids","HDPE 12.7 / QTY 2",["230 x 18 plan profile; R8.9 corners.","Two DIA 5.5 through holes, 140 pitch.","Separate operation: DIA 10 counterbores, 7 deep from underside.","M5 x 25 with top washer and recessed M5 nut.","Skids lie at Z=+/-105 and Y=-12.7 to 0.","DXF shows only outline and through holes. Counterbores are in the part STEP."]),
}


def profile_page(name,index):
    title,subtitle,notes=NOTES[name]
    fig=page(title,subtitle+" / REVIEW PROFILE / DO NOT SCALE",index)
    ax=fig.add_axes([.065,.14,.62,.66]);points=[]
    for ent in ezdxf.readfile(OUT/"drawings"/(name+".dxf")).modelspace():
        vertices=list(make_path(ent).flattening(.04))
        ax.plot([v.x for v in vertices],[v.y for v in vertices],color=INK,lw=.9);points.extend(vertices)
    xmin=min(p.x for p in points);xmax=max(p.x for p in points);ymin=min(p.y for p in points);ymax=max(p.y for p in points)
    dimension(ax,(xmin,ymax),(xmax,ymax),f"{xmax-xmin:g}",15)
    dimension(ax,(xmin,ymin),(xmin,ymax),f"{ymax-ymin:g}",-16,True)
    ax.set_aspect("equal");ax.set_xlim(xmin-38,xmax+12);ax.set_ylim(ymin-12,ymax+38);ax.axis("off")
    fig.text(.735,.813,"FEATURES & OPERATIONS",fontsize=11,weight="bold",color=TEAL)
    y=.775
    for i,note in enumerate(notes,1):y=paragraph(fig,.735,y,f"{i}. {note}",37,10)-.025
    paragraph(fig,.735,.15,"All cutouts are proposed. Preserve original joint lands. Confirm fastener selection, tolerances and frame strength before fabrication.",37,10,GRAY)
    return fig


def main():
    metrics=json.loads((OUT/"validation.json").read_text())
    exports=json.loads((OUT/"export_validation.json").read_text())
    viewer=json.loads((OUT/"viewer_validation.json").read_text())
    assert metrics["passed"] and exports["passed"] and viewer["passed"],"Finish validation before publishing review book"
    materials=json.loads((OUT/"materials.json").read_text());parts=json.loads((OUT/"component_manifest.json").read_text())
    page_number=1
    with PdfPages(OUT/"ARGUS_V1_RevB_Review.pdf") as pdf:
        fig=page("Detailed assembly", "Real T200s, supplier enclosure geometry, proposed open frame and visible fastening interfaces",page_number)
        ax=fig.add_axes([.03,.14,.69,.69]);ax.imshow(plt.imread(OUT/"ARGUS_V1_RevB_Model.png"));ax.axis("off")
        y=.82
        for heading,body in [("GEOMETRY",f"{metrics['component_count']} named components\n{metrics['envelope_xyz_mm'][0]:.1f} long x {metrics['envelope_xyz_mm'][2]:.1f} wide x {metrics['envelope_xyz_mm'][1]:.1f} high"),
                ("MASS ESTIMATE",f"{metrics['mass_kg']:.2f} kg\nCG Y = {metrics['cg_mm'][1]:.1f} mm\nEnclosure budgets remain estimates (+/-20%)."),
                ("OPEN FRAME", "Rounded physical cutouts preserve mounting lands and joint ribs. Frame stiffness and lifting capacity remain to be established."),
                ("CHECKED",f"{exports['solids']} STEP solids valid and closed. Material definitions and DXFs read back successfully. No unintended intersections over 1 mm3 in the modeled integration checks.")]:
            fig.text(.75,y,heading,fontsize=11,weight="bold",color=TEAL);y=paragraph(fig,.75,y-.024,body,32,11)-.035
        fig.savefig(OUT/"ARGUS_V1_RevB_Review_Cover.png",dpi=100)
        pdf.savefig(fig);plt.close(fig);page_number+=1
        for image,title,subtitle in [("ARGUS_V1_RevB_Interior.png","Access and internal layout","Top cover and buoyancy layers hidden; internal electronics remain provisional"),
                ("ARGUS_V1_RevB_Rear_service.png","Rear service and connection interfaces","Proposed port allocation; verify cable sizes, strain relief and servicing procedure"),
                ("ARGUS_V1_RevB_Exploded.png","Assembly organization","Exploded visualization; offsets are illustrative and are not installation sequences")]:
            fig=page(title,subtitle,page_number);ax=fig.add_axes([.045,.065,.91,.78]);ax.imshow(plt.imread(OUT/image));ax.axis("off")
            pdf.savefig(fig);plt.close(fig);page_number+=1
        counts=Counter(p["material"] for p in parts)
        entries=[(key,m) for key,m in materials.items() if counts[key]]
        for start in range(0,len(entries),9):
            fig=page("Material schedule", "Physical material definitions are included in the STEP, BOM and JSON; supplier-controlled densities stay unset",page_number)
            y=.82
            for key,mat in entries[start:start+9]:
                fig.text(.045,y,mat["name"],fontsize=12,weight="bold")
                fig.text(.72,y,f"{counts[key]} components",fontsize=10)
                fig.text(.945,y, f"{mat['density']:,.0f} kg/m3" if mat["density"] is not None else "Density unset",ha="right",fontsize=10)
                paragraph(fig,.045,y-.018,mat["status"],125,9,GRAY)
                y-=.081
            pdf.savefig(fig);plt.close(fig);page_number+=1
        for name in NOTES:
            fig=profile_page(name,page_number)
            if name=="P3_SidePanel":fig.savefig(OUT/"ARGUS_V1_RevB_Side_Drawing.png",dpi=100)
            pdf.savefig(fig);plt.close(fig);page_number+=1
        fig=page("Review status and next decisions","The model distinguishes supplier geometry, proposed mechanical details and unresolved interfaces",page_number)
        y=.81
        for heading,body in [("Complete in this revision","Open physical frame; six T200 assemblies; actual acrylic tubes, locking flanges and caps; frame and thruster fasteners; formed handle and recessed skids; compressed liners; proposed rear ports; material metadata; component BOM and mass roll-up; STEP, part solids, six DXFs and offline viewer."),
                ("Geometry qualification","Two invalid propeller surfaces were reconstructed from an intact repeated blade surface; propeller bounds were unchanged. Horizontal duct rotations were baked into their solid geometry, with at most 0.028 mm change to a computed duct bound. Delivered STEP solids are checked independently. The 6.5 mm fittings use proposed interface solids because their public source contains open shells."),
                ("Remaining design decisions","Structural and lifting verification; purchased fastener specifications; final board and tray mounts; enclosure O-rings, locking cords and axial retention; cable diameters and routes; pressure sensor integration; sealing details for proposed glands; strain relief and CW/CCW allocation. This package does not establish a pressure rating or fabrication release."),
                ("Validation limits","Exact interference checks exclude supplier-internal T200 and port-fit pairs, plus one explicitly recorded uncompressed seal contact. The mass and CG use estimated enclosure budgets and approximate purchased-assembly mass centers. Weighing, buoyancy trimming and leak testing remain physical integration tasks.")]:
            fig.text(.05,y,heading.upper(),fontsize=12,weight="bold",color=TEAL);y=paragraph(fig,.05,y-.03,body,150,12)-.045
        pdf.savefig(fig);plt.close(fig)
    files=[p for p in OUT.rglob("*") if p.is_file() and p.suffix.lower()!=".zip" and p.name!="SHA256SUMS.txt"]
    (OUT/"SHA256SUMS.txt").write_text("\n".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(OUT).as_posix() for p in sorted(files))+"\n")
    with zipfile.ZipFile(OUT/"ARGUS_V1_RevB_Review_Package.zip","w",zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for p in files+[OUT/"SHA256SUMS.txt"]:archive.write(p,"ARGUS_V1_RevB/cad/detailed/"+p.relative_to(OUT).as_posix())
        for name in ("build_v1.py","build_v1_detailed.py","detailed_ports.py","detailed_viewer.html","verify_v1_detailed.py","check_detailed_viewer.py","check_detailed_propeller_volume.py","make_detailed_review.py"):
            archive.write(ROOT/name,"ARGUS_V1_RevB/cad/"+name)
        archive.write(ROOT.parent/"ARGUS_V1_Design_Guide.md","ARGUS_V1_RevB/ARGUS_V1_Design_Guide.md")
        vendor_files=[ROOT/"vendor"/n for n in ("T200.STEP","three.min.js","THREE_LICENSE.txt")]
        tree=ast.parse((ROOT/"build_v1_detailed.py").read_text(encoding="utf-8"))
        source_files=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="FILES" for t in node.targets))
        vendor_files.extend(ROOT/"vendor"/"detailed"/name for name in source_files.values())
        for folder in ("WL-M10-BLANK-PUBLIC","WLP-M10-4.5MM-R1","WL-M10-NUT-R1","VENT-M10-R1","WLP-M10-6.5MM-R1"):
            vendor_files.extend(p for p in (ROOT/"vendor"/"detailed"/folder).iterdir() if p.suffix.lower()==".step")
        vendor_files.extend(ROOT/"vendor"/"detailed"/n for n in ("sources.json","port_sources.json"))
        vendor_files.append(ROOT/"vendor"/"detailed"/"T200_Propeller_Repaired.brep")
        vendor_files.extend((ROOT/"vendor"/"detailed").glob("*_T200_DuctAndFoot_Healed.step"))
        for p in vendor_files:archive.write(p,"ARGUS_V1_RevB/cad/"+p.relative_to(ROOT).as_posix())
    print(f"Created {page_number} review pages and portable CAD review package",flush=True)


if __name__=="__main__":main()
