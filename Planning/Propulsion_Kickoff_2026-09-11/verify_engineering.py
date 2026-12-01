"""Reproduce ARGUS calculations. Python 3.14; numpy/scipy/openpyxl/matplotlib.
Run: python Planning/Propulsion_Kickoff_2026-09-11/verify_engineering.py
No hardware connections, network calls, or flight-parameter writes.
"""
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import numpy as np
from scipy.optimize import linprog
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

BASE = Path(__file__).resolve().parent
OUT = BASE / "calculations"
OUT.mkdir(exist_ok=True)
G = 9.80665
X, Y, VY, ANGLE = 200.0, 160.0, 110.0, 45.0
C, S = np.cos(np.deg2rad(ANGLE)), np.sin(np.deg2rad(ANGLE))
# Tables in requested x-forward/y-starboard/z-up display coordinates.
R6 = np.array([[X,-Y,0],[X,Y,0],[-X,-Y,0],[-X,Y,0],[0,-VY,0],[0,VY,0]])
U6 = np.array([[C,S,0],[C,-S,0],[C,-S,0],[C,S,0],[0,0,1],[0,0,1]])
# The mission-capable fallback is two parallel horizontals plus two verticals.
R4 = np.array([[-X,-Y,0],[-X,Y,0],[0,-VY,0],[0,VY,0]])
U4 = np.array([[1,0,0],[1,0,0],[0,0,1],[0,0,1]])

def allocation(r_mm, u):
    """Right-handed FRD: wrench rows Fx,Fy,Fz_down,Mx,My,Mz."""
    d = np.diag([1.,1.,-1.])
    r = r_mm @ d / 1000
    u_frd = u @ d
    return np.vstack([u_frd.T, np.cross(r, u_frd).T])

def authority(b, f, rev, preload=None):
    """Isolated axis: all OTHER wrench components constrained to preload.
    Distinguishes an achievable pure wrench from an unconstrained projection.
    """
    preload = np.zeros(6) if preload is None else np.asarray(preload)
    results = {}
    for axis, name in enumerate(["surge_N","sway_N","heave_down_N","roll_Nm","pitch_Nm","yaw_Nm"]):
        rest = [i for i in range(6) if i != axis]
        values = []
        for sign in [-1.,1.]:
            sol = linprog(-sign*b[axis], A_eq=b[rest], b_eq=preload[rest],
                          bounds=[(-rev,f)]*b.shape[1], method="highs")
            assert sol.success, sol.message
            assert np.max(np.abs(b[rest]@sol.x-preload[rest])) < 1e-7
            values.append({"value":float(b[axis]@sol.x),"thrusts_N":sol.x.tolist()})
        results[name] = {"negative":values[0],"positive":values[1]}
    return results

book_path = BASE/"evidence/T200-Public-Performance-Data-10-20V-September-2019.xlsx"
wb = openpyxl.load_workbook(book_path, data_only=True, read_only=True)
curves = {}
for volts in [10,12,14,16,18,20]:
    rows = list(wb[f"{volts} V"].values)[1:]
    curves[volts] = np.array([[r[0],r[2],r[5]*G] for r in rows if isinstance(r[0],(int,float))])
wb.close()
with ZipFile(book_path) as z:
    roots = [ET.fromstring(z.read(n)) for n in z.namelist() if n.startswith("xl/drawings/") and n.endswith(".xml")]
    notes = "\n".join("".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                      for root in roots for p in root.iter() if p.tag.endswith("}p"))
(OUT/"manufacturer_test_notes.txt").write_text(notes,encoding="utf-8")

def curve(volts):
    if volts in curves:
        return curves[volts]
    lo = max(v for v in curves if v < volts)
    hi = min(v for v in curves if v > volts)
    assert np.array_equal(curves[lo][:,0],curves[hi][:,0])
    return curves[lo]+(volts-lo)/(hi-lo)*(curves[hi]-curves[lo])

def at_pwm(volts,pwm):
    data=curve(volts)
    return [float(np.interp(pwm,data[:,0],data[:,j])) for j in (1,2)]

def current_for_force(volts,force):
    data=curve(volts)
    # Sort each signed branch on force, de-duplicate; interpolation, not an ESC model.
    data=data[data[:,0]>=1528] if force>0 else data[data[:,0]<=1472]
    data=data[np.argsort(data[:,2])]
    return float(np.interp(force,data[:,2],data[:,1]))

results={"units":"positions mm; forces N; moments N*m; current A; voltage V",
         "assumptions":{"g_m_s2":G,"dry_mass_kg":13,"freshwater_density_kg_m3":1000,
                        "buoyancy_definition":"(buoyancy-weight)/buoyancy, matching The Vehicle", "battery_usable_fraction":0.8},
         "authority":{},"power":{},"checks":[]}
B6,B4=allocation(R6,U6),allocation(R4,U4)
assert np.linalg.matrix_rank(B6)==5
assert np.linalg.matrix_rank(B4)==4
assert np.linalg.matrix_rank(B6[:,:4])==3
assert np.linalg.matrix_rank(B6[:,[0,1,4,5]])==4
# Keeping M1/M2 angled cannot produce pure yaw without sway.
assert abs(authority(B6[:,[0,1,4,5]],44,44*.78)["yaw_Nm"]["positive"]["value"])<1e-8
for name,b in [("six",B6),("four",B4)]:
    np.savetxt(OUT/f"allocation_{name}_FRD.csv",b,delimiter=",",fmt="%.9f",
               header="rows Fx Fy Fz_down Mx My Mz; unit input = 1 N per motor",comments="# ")
    results[name+"_rank"]=int(np.linalg.matrix_rank(b))
for label,f,rev in [("prompt_44N_78pct",44,44*.78),
                    ("datasheet_16V",5.25*G,4.1*G),
                    ("interpolated_14.8V",at_pwm(14.8,1900)[1],-at_pwm(14.8,1100)[1]),
                    ("initial_1300_1700us_14.8V",at_pwm(14.8,1700)[1],-at_pwm(14.8,1300)[1])]:
    results["authority"][label]={"forward_N":f,"reverse_N":rev,
        "six":authority(B6,f,rev),"four":authority(B4,f,rev),
        "six_with_5pct_positive_buoyancy":authority(B6,f,rev,[0,0,13*G*.05/.95,0,0,0]),
        "six_projection_sway_N":2*(f+rev)*S,
        "six_projection_yaw_Nm":2*(f+rev)*(X*S+Y*C)/1000,
        "six_projection_roll_Nm":VY/1000*(f+rev)}
    a=results["authority"][label]
    assert np.isclose(a["six"]["sway_N"]["positive"]["value"],4*rev*S)
    assert np.isclose(a["six"]["yaw_Nm"]["positive"]["value"],4*rev*(X*S+Y*C)/1000)
    assert np.isclose(a["four"]["yaw_Nm"]["positive"]["value"],2*Y/1000*rev)
results["checks"].append("Ranks and pure-wrench linear-program solutions agree with independent formulas.")

with (OUT/"thrust_current.csv").open("w",newline="",encoding="utf-8") as fh:
    writer=csv.writer(fh)
    writer.writerow(["voltage_V","PWM_us","DC_current_A","force_N","provenance"])
    for v in [12,14,14.8,16,16.8]:
        for pwm in [1100,1200,1300,1400,1500,1600,1700,1800,1900]:
            amps,force=at_pwm(v,pwm)
            writer.writerow([v,pwm,round(amps,5),round(force,5),"MANUFACTURER DATA" if v in curves else "DERIVED voltage interpolation"])
for v in [12,14.8,16,16.8]:
    peak=float(np.max(curve(v)[:,1]))
    results["power"][str(v)]={"peak_per_motor_A":peak,"unrestricted_6_plus_15W_A":6*peak+15/v,
        "unrestricted_4_plus_15W_A":4*peak+15/v,
        "pwm_1300_to_1700_max_A":float(np.max(curve(v)[(curve(v)[:,0]>=1300)&(curve(v)[:,0]<=1700),1]))}
results["hover"]={str(eps):{"net_up_N":13*G*eps/(1-eps),
        "reverse_per_motor_N":13*G*eps/(1-eps)/2,
        "DC_A":2*current_for_force(14.8,-13*G*eps/(1-eps)/2)+15/14.8}
        for eps in [.02,.05]}
results["runtime"]={str(amps):{"Ah_for_45min_80pct":amps*.75/.8,"Wh_nominal":14.8*amps*.75/.8,
                             "minutes_18Ah_80pct":60*18*.8/amps} for amps in [10,15,20,30,40]}
results["geometry"]={"cylinder_projected_length_mm":2*X+113*C+100*S,
                     "cylinder_projected_width_mm":2*Y+113*S+100*C,
                     "tube_vert_body_gap_mm_assuming_110OD":VY-110/2-100/2,
                     "vertical_duct_to_plate_inner_mm":(260/2-6.35)-113/2,
                     "tube_300mm_101.6ID_volume_L":np.pi*(.1016/2)**2*.3*1000}

# Verify a source-mixer -> physical-motor permutation, incl. physical orientation signs.
# Columns are roll, pitch, yaw, heave-up-command, forward, lateral; stock vectored.
Q=np.array([[0,0,1,0,-1,1],[0,0,-1,0,-1,-1],[0,0,-1,0,1,1],
            [0,0,1,0,1,-1],[1,0,0,-1,0,0],[-1,0,0,-1,0,0]])
motor_indices=[1,0,3,2,5,4]
physical_signs=np.array([-1,-1,1,1,-1,-1])
effect=B6 @ (physical_signs[:,None]*Q[motor_indices])
expected=np.zeros((6,6)); expected[0,4]=4*C; expected[1,5]=4*S
expected[2,3]=-2; expected[3,0]=2*VY/1000; expected[5,2]=4*(X*S+Y*C)/1000
assert np.allclose(effect,expected)
results["stock_vectored_mapping_effect"]=effect.tolist()
results["checks"].append("Derived stock mixer permutation gives correct physical surge/sway/heave/roll/yaw signs at small unsaturated input.")

def basis(axis,up):
    a=np.asarray(axis,dtype=float); a/=np.linalg.norm(a)
    b=np.asarray(up,dtype=float); b-=a*np.dot(a,b); b/=np.linalg.norm(b)
    return np.column_stack([a,b,np.cross(a,b)])

def sw_transform(source_axis,source_up,source_ref,position,u,up):
    rotation=basis(u,up)@basis(source_axis,source_up).T
    translation=np.asarray(position)-rotation@np.asarray(source_ref)
    return np.r_[rotation.T.flatten(),translation,1.,0.,0.,0.]

# Deliberately test nonzero source datum and non-default axes to catch hidden origin bugs.
for r,u in zip(R6,U6):
    cad_r=r*np.array([1,-1,1])/1000; cad_u=u*np.array([1,-1,1])
    up=[0,0,1] if abs(u[2])<.9 else [1,0,0]
    for axis,source_up in [([0,0,1],[0,1,0]),([1,0,0],[0,0,1]),([0,-1,0],[1,0,0])]:
        source_ref=np.array([.012,-.004,.031])
        flat=sw_transform(axis,source_up,source_ref,cad_r,cad_u,up)
        row_rotation=flat[:9].reshape(3,3)
        assert np.isclose(np.linalg.det(row_rotation),1)
        assert np.allclose(row_rotation@row_rotation.T,np.eye(3))
        assert np.allclose(source_ref@row_rotation+flat[9:12],cad_r)
        assert np.allclose(np.asarray(axis)@row_rotation,cad_u)
results["checks"].append("18 proper-rotation/translation cases pass, including nonzero source datums and both vertical thrusters.")

macro=BASE/"ARGUS_Propulsion_Layout.bas"
if macro.exists():
    source=macro.read_text(encoding="utf-8-sig")
    for key,value in [("THRUSTER_X",X),("THRUSTER_Y",Y),("VERT_Y",VY),("VECTOR_ANGLE_DEG",ANGLE)]:
        match=re.search(rf"Const {key} As Double = ([0-9.]+)",source)
        assert match and float(match[1])==value,key
    assert "Dim data(0 To 15) As Double" in source
    for i in range(16):
        assert f"data({i}) =" in source
    assert "comp.Transform2 = transform" in source and "assembly.FixComponent" in source
    results["checks"].append("VBA geometry constants match this analysis; transform array contains all 16 assignments. This is NOT a VBA compilation or SolidWorks execution test.")

fig,ax=plt.subplots(figsize=(9,7))
ax.add_patch(Rectangle((-230,-170),460,340,fill=False,ls="--",label="Proposed frame 460 x 340 mm"))
ax.add_patch(Rectangle((-150,-55),300,110,facecolor="#77bedb",alpha=.35,label="Assumed 300 x 110 mm tube"))
for i,(r,u) in enumerate(zip(R6,U6),1):
    x,y=r[0],-r[1]; ux,uy=u[0],-u[1]
    ax.add_patch(Circle((x,y),50,fill=False,color="#234b64"))
    if i<5:
        ax.arrow(x,y,ux*80,uy*80,width=2,head_width=12,color="#c95136",length_includes_head=True)
    else:
        ax.text(x,y,"UP",ha="center",va="center",color="#c95136")
    ax.text(x+5,y+55,f"M{i}")
ax.set(xlabel="Forward x (mm)",ylabel="Port = -project y (mm)",title="ARGUS proposed layout: positions and force directions\n100 mm circles show duct diameter, not full horizontal body envelopes")
ax.set_aspect("equal",adjustable="box"); ax.set_xlim(-310,330); ax.set_ylim(-280,280); ax.grid(alpha=.25); ax.legend(loc="lower left")
fig.tight_layout(); fig.savefig(OUT/"layout_top_view.png",dpi=170); plt.close(fig)
fig,ax=plt.subplots(figsize=(8,5))
for volts in [12,14,16,16.8]:
    data=curve(volts)
    for positive in [False,True]:
        mask=data[:,0]>1500 if positive else data[:,0]<1500
        ax.plot(np.abs(data[mask,2]),data[mask,1],ls="-" if positive else "--",
                label=f"{volts} V {'forward' if positive else 'reverse'}")
ax.set(xlabel="Absolute bollard force per thruster (N)",ylabel="DC current per thruster/ESC (A)",
       title="T200 published 2019 data; 16.8 V interpolated\nCable, ESC, water inflow and revision affect applicability")
ax.grid(alpha=.25);ax.legend(ncol=2);fig.tight_layout();fig.savefig(OUT/"thrust_current.png",dpi=170);plt.close(fig)
results["source_sha256"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE/"evidence").iterdir() if p.is_file()}
(OUT/"results.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
print("Ranks: six=5, four=4. Wrench order: Fx,Fy,Fz_down,Mx,My,Mz.")
for label,a in results["authority"].items():
    print(label,"forward/reverse N",a["forward_N"],a["reverse_N"])
    print("six pure positive axes",{k:round(v["positive"]["value"],3) for k,v in a["six"].items()})
    print("four pure yaw Nm",round(a["four"]["yaw_Nm"]["positive"]["value"],3))
print("Power:",results["power"])
print("Hover:",results["hover"])
print("Geometry:",results["geometry"])
print("Checks:",*results["checks"],sep="\n")
