"""ARGUS review CAD, millimetres, CadQuery 2.6.1. Not manufacturing release.

Run with the included venv, or pip install cadquery==2.6.1. Change
parameters.json:thruster_count to 4 for the explicitly defined fallback.
Original SolidWorks files are never read, altered, or represented as reused.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
import time
import zipfile

import cadquery as cq
import numpy as np
from OCP.gp import gp_Trsf
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

BASE = Path(__file__).resolve().parent
P = json.loads((BASE / "parameters.json").read_text())
parser = argparse.ArgumentParser()
parser.add_argument("--count", type=int, choices=(4, 6))
parser.add_argument("--skip-step", action="store_true")
args = parser.parse_args()
COUNT = args.count or P["thruster_count"]
assert COUNT in (4, 6)
PREFIX = f"ARGUS_{COUNT}Thruster"
OUT = BASE if COUNT == 6 else BASE / "4Thruster_Fallback"
OUT.mkdir(exist_ok=True)
START = time.monotonic()

# Source coordinates determined from the downloaded manufacturer's STEP.
# Its shaft is X, nose is -X, and mounting foot points -Z.
SOURCE_X_REF = (-67.4000001 + 46.0179421) / 2
SOURCE_FOOT_X = 5.2517766
SOURCE_FOOT_Z = -49.0
SOURCE_REF = np.array([SOURCE_X_REF, 0., 0.])
COLOR = {
    "frame": "#283b4b", "mounts": "#eea23b", "housing": "#79cfe2",
    "clamps": "#e9edf1", "foam": "#e6e2cf", "ballast": "#727c89",
    "electronics": "#269c87", "battery": "#355e8b", "thrusters": "#303a43",
    "rotor": "#278acd", "hardware": "#a5adb4",
}
assembly = cq.Assembly(name=PREFIX)
records = []
meshes = {}
instances = []
rows = []


def log(message):
    print(f"[{time.monotonic()-START:6.1f}s] {message}", flush=True)


def box(x, y, z, center=(0, 0, 0)):
    return cq.Workplane("XY").box(x, y, z).val().translate(center)


def cylinder(radius, length, center=(0, 0, 0), direction=(0, 0, 1)):
    direction = np.array(direction, dtype=float)
    start = np.array(center) - direction * length / 2
    return cq.Solid.makeCylinder(radius, length, cq.Vector(*start), cq.Vector(*direction))


def color(hexcode, alpha=1):
    return cq.Color(*(int(hexcode[i:i+2], 16)/255 for i in (1, 3, 5)), alpha)


def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, b, False, False)
    return list(b.Get())


def encode_mesh(key, shape):
    if key not in meshes:
        vertices, faces = shape.tessellate(P["mesh_tolerance_mm"], P["mesh_angular_tolerance_rad"])
        meshes[key] = {
            "vertices": [round(v, 4) for vertex in vertices for v in vertex.toTuple()],
            "triangles": [i for face in faces for i in face],
        }


def add(name, shape, group, hexcode=None, alpha=1, matrix=None, mesh_key=None,
        reference=False, vendor=False):
    hexcode = hexcode or COLOR[group]
    matrix = np.eye(4) if matrix is None else matrix
    mesh_key = mesh_key or name
    encode_mesh(mesh_key, shape)
    instances.append(dict(name=name, mesh=mesh_key, group=group, color=hexcode,
                          alpha=alpha, matrix=matrix.flatten().tolist(), reference=reference))
    if reference:
        return
    transform = gp_Trsf()
    transform.SetValues(*matrix[:3, :].flatten().tolist())
    location = cq.Location(transform)
    assembly.add(shape, name=name, loc=location, color=color(hexcode, alpha))
    world = shape.moved(location)
    valid = shape.isValid()
    assert valid, f"Invalid CAD solid: {name}"
    volume = shape.Volume()
    assert volume > 0 and len(shape.Solids()) > 0, name
    records.append(dict(name=name, shape=world, group=group, vendor=vendor,
                        bbox=bbox(world), volume_mm3=volume, solids=len(shape.Solids()), valid=valid))
    rows.append([name, group, len(shape.Solids()), round(volume, 3),
                 "MANUFACTURER DATA: current T200 STEP" if vendor else "ASSUMED: concept envelope"])


def thruster_matrix(position, thrust, vertical=False):
    # Right-handed rotation: source -X points toward desired forward force;
    # source -Z is down for horizontal motors, radially outward for verticals.
    sx = -np.array(thrust, dtype=float)
    sz = np.array([0., -math.copysign(1, position[1]), 0.]) if vertical else np.array([0., 0., 1.])
    sy = np.cross(sz, sx)
    rotation = np.column_stack([sx, sy, sz])
    assert np.allclose(rotation.T @ rotation, np.eye(3))
    assert abs(np.linalg.det(rotation)-1) < 1e-10
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = np.array(position) - rotation @ SOURCE_REF
    return matrix


def point(matrix, source):
    return (matrix @ np.r_[source, 1])[:3]


log("Loading manufacturer T200 geometry")
vendor_dir = BASE / "vendor"
step = vendor_dir / "T200" / "T200.STEP"
if not step.exists():
    with zipfile.ZipFile(vendor_dir / "T200_current.zip") as archive:
        for name in archive.namelist():
            if name.lower().endswith(".step"):
                step.parent.mkdir(exist_ok=True)
                step.write_bytes(archive.read(name))
                break
if not (vendor_dir / "solid_20.brep").exists():
    for i, solid in enumerate(cq.importers.importStep(str(step)).val().Solids()):
        solid.exportBrep(str(vendor_dir / f"solid_{i:02}.brep"))
vendor_solids = [cq.Shape.importBrep(str(vendor_dir / f"solid_{i:02}.brep")) for i in range(21)]
bad_vendor = [i for i, solid in enumerate(vendor_solids) if not solid.isValid()]
assert bad_vendor == [13], f"Unexpected source revision/validation result: {bad_vendor}"
log("Source rotor 13 is invalid; preserved as a visual reference, excluded from mechanical STEP")

a = math.radians(P["vector_angle_deg"])
c, s = math.cos(a), math.sin(a)
x, y, vy = P["thruster_x_mm"], P["thruster_y_mm"], P["vertical_y_mm"]
# Source table uses starboard-positive Y. CAD is right-handed forward/port/up.
specs = [
    ("M1", (x, -y, 0), (c, s, 0)), ("M2", (x, y, 0), (c, -s, 0)),
    ("M3", (-x, -y, 0), (c, -s, 0)), ("M4", (-x, y, 0), (c, s, 0)),
    ("M5", (0, -vy, 0), (0, 0, 1)), ("M6", (0, vy, 0), (0, 0, 1)),
]
if COUNT == 4:
    specs = [(n, pos, (1., 0., 0.) if n in ("M3", "M4") else u)
             for n, pos, u in specs if n not in ("M1", "M2")]
thrusters = []
for name, display, u in specs:
    position = np.array(display) * [1, -1, 1]
    force = np.array(u) * [1, -1, 1]
    matrix = thruster_matrix(position, force, name in ("M5", "M6"))
    foot = point(matrix, [SOURCE_FOOT_X, 0, SOURCE_FOOT_Z])
    thrusters.append(dict(name=name, display_position_mm=list(display),
                          display_thrust=list(u), cad_position_mm=position.tolist(),
                          cad_thrust=force.tolist(), matrix=matrix.tolist(), foot_mm=foot.tolist()))
    log(f"{name}: project XYZ={display} mm; project unit force={tuple(round(v,6) for v in u)}")

t = P["plate_thickness_mm"]
half_l, half_w, half_h = (P[k]/2 for k in ("frame_length_mm", "frame_width_mm", "frame_height_mm"))
inner_z = half_h - t
log("Building frame, flow apertures and concept mounts")
for sign, label in ((1, "Upper"), (-1, "Lower")):
    z = sign * (half_h-t/2)
    plate = cq.Workplane("XY").box(2*half_l, 2*half_w, t).edges("|Z").fillet(P["plate_corner_radius_mm"]).val().translate((0,0,z))
    for side in (-1, 1):
        plate = plate.fuse(box(P["ear_width_x_mm"], P["ear_depth_y_mm"], t,
                               (0, side*P["ear_center_y_mm"], z)))
    if sign < 0:
        for thr in thrusters:
            if thr["name"] not in ("M5", "M6"):
                fx, fy, _ = thr["foot_mm"]
                plate = plate.fuse(box(P["mount_floor_pad_width_mm"], P["mount_floor_pad_width_mm"], t, (fx, fy, z)))
    for side in (-1, 1):
        plate = plate.cut(cylinder(P["flow_opening_diameter_mm"]/2, t+2, (0, side*vy, z)))
        for end in (-1, 1):
            slot = cq.Workplane("XY").slot2D(P["plate_lightening_length_mm"], P["plate_lightening_width_mm"]).extrude(t+2).val()
            slot = slot.translate((end*P["plate_lightening_center_x_mm"], side*P["plate_lightening_center_y_mm"], z-t/2-1))
            plate = plate.cut(slot)
    add(f"Frame_{label}_Plate", plate.clean(), "frame")

for side, label in ((1, "Port"), (-1, "Starboard")):
    for end, end_label in ((1, "Fore"), (-1, "Aft")):
        start = P["side_panel_inner_x_mm"]
        panel = box(half_l-start, t, 2*inner_z,
                    (end*(half_l+start)/2, side*(half_w-t/2), 0))
        window_start = P["side_window_inner_x_mm"]
        window = box(half_l-window_start+2, t+2, P["side_window_height_mm"],
                     (end*(half_l+window_start+2)/2, side*(half_w-t/2), 0))
        panel = panel.cut(window)
        for thr in thrusters:
            if thr["name"] not in ("M5", "M6"):
                fx, fy, _ = thr["foot_mm"]
                post_top = SOURCE_FOOT_Z-t
                clearance = P["mount_post_clearance_mm"]
                relief = box(P["horizontal_post_width_mm"]+2*clearance,
                             P["horizontal_post_width_mm"]+2*clearance,
                             inner_z+post_top+2*clearance,
                             (fx,fy,(-inner_z+post_top)/2))
                panel = panel.cut(relief)
        # Relief cuts can detach a short lower-arm offcut. It is not a frame
        # member: retain the connected C-shaped panel, not that loose offcut.
        panel = max(panel.Solids(), key=lambda solid: solid.Volume())
        add(f"Frame_{label}_{end_label}_Side", panel.clean(), "frame")

for thr in thrusters:
    name = thr["name"]
    matrix = np.array(thr["matrix"])
    fx, fy, fz = thr["foot_mm"]
    if name not in ("M5", "M6"):
        pad = box(P["horizontal_mount_length_mm"], P["horizontal_mount_width_mm"], t,
                  (SOURCE_FOOT_X, 0, SOURCE_FOOT_Z-t/2))
        add(f"Mount_{name}_Contact_Pad_UNDRILLED", pad, "mounts", matrix=matrix)
        bottom, top = -inner_z, SOURCE_FOOT_Z-t
        post = box(P["horizontal_post_width_mm"], P["horizontal_post_width_mm"], top-bottom,
                   (fx, fy, (bottom+top)/2))
        add(f"Mount_{name}_Pedestal", post, "mounts")
    else:
        side = math.copysign(1, fy)
        pad = box(P["vertical_mount_width_mm"], t, P["vertical_mount_width_mm"], (fx, fy+side*t/2, fz))
        rail_y = P["vertical_rail_center_y_mm"]
        rail_t = P["vertical_rail_thickness_y_mm"]
        rail = box(P["vertical_rail_width_x_mm"], rail_t, 2*inner_z, (fx, side*rail_y, 0))
        # Bridge ends overlap pad/rail by 1 mm to form a single connected solid.
        near, far = abs(fy)+t-1, rail_y-rail_t/2+1
        bridge = box(P["vertical_mount_width_mm"], far-near, P["vertical_bridge_thickness_z_mm"],
                     (fx, side*(near+far)/2, fz))
        add(f"Mount_{name}_Outboard_Rail_UNDRILLED", pad.fuse(bridge, rail).clean(), "mounts")

log("Building pressure-housing and internal packaging envelopes")
tube = cylinder(P["tube_od_mm"]/2, P["tube_length_mm"], direction=(1,0,0)).cut(
       cylinder(P["tube_id_mm"]/2, P["tube_length_mm"]+2, direction=(1,0,0)))
add("Housing_Clear_Tube_ENVELOPE", tube, "housing", alpha=.22)
for side, label in ((1, "Front"), (-1, "Rear")):
    cap = cylinder(P["tube_od_mm"]/2, P["endcap_thickness_mm"],
                   (side*(P["tube_length_mm"]+P["endcap_thickness_mm"])/2,0,0), (1,0,0))
    add(f"Housing_{label}_Cap_UNSEALED_CONCEPT", cap, "housing", alpha=.32 if side > 0 else 1)
    xx = side*P["clamp_x_mm"]
    ring = cylinder(P["clamp_outer_radius_mm"], P["clamp_width_mm"], (xx,0,0), (1,0,0)).cut(
           cylinder(P["tube_od_mm"]/2+P["clamp_radial_clearance_mm"], P["clamp_width_mm"]+2, (xx,0,0), (1,0,0)))
    top = P["clamp_pedestal_top_z_mm"]
    pedestal = box(P["clamp_pedestal_length_mm"], P["clamp_pedestal_width_mm"], top+inner_z,
                   (xx,0,(top-inner_z)/2))
    add(f"Housing_{label}_Clamp_And_Saddle", ring.fuse(pedestal).clean(), "clamps")
    add(f"Buoyancy_{label}_Foam_ENVELOPE", box(P["foam_length_mm"], P["foam_width_mm"], P["foam_height_mm"],
        (side*P["foam_x_mm"],0,inner_z-P["foam_height_mm"]/2)), "foam")
add("Ballast_Trim_Block_ENVELOPE", box(P["ballast_length_mm"],P["ballast_width_mm"],P["ballast_height_mm"],
    (0,0,-inner_z+P["ballast_height_mm"]/2)), "ballast")
add("Battery_4S_Pack_ENVELOPE", cylinder(P["battery_diameter_mm"]/2, P["battery_length_mm"],
    (P["battery_x_mm"],0,P["battery_z_mm"]), (1,0,0)), "battery")
add("Electronics_Tray_CONCEPT", box(P["electronics_tray_length_mm"],P["electronics_tray_width_mm"],P["electronics_tray_thickness_mm"],
    (P["electronics_tray_x_mm"],0,P["electronics_tray_z_mm"])), "electronics")
add("Pi_Navigator_ENVELOPE", box(P["controller_length_mm"],P["controller_width_mm"],P["controller_height_mm"],
    (P["controller_x_mm"],0,0)), "electronics")
for col in range(3 if COUNT == 6 else 2):
    for side in (-1,1):
        add(f"ESC_{col*2+(1 if side < 0 else 2)}_ENVELOPE", box(P["esc_length_mm"],P["esc_width_mm"],P["esc_height_mm"],
            (P["esc_first_x_mm"]+col*P["esc_pitch_x_mm"],side*P["esc_y_mm"],P["esc_z_mm"])), "electronics", hexcode="#172732")
add("Camera_ENVELOPE", box(*([P["camera_cube_mm"]]*3), (P["camera_x_mm"],0,0)), "electronics", hexcode="#172732")

log("Instancing actual T200 exterior, motor and hardware geometry")
for thr in thrusters:
    for i, solid in enumerate(vendor_solids):
        group = "rotor" if i == 13 else "hardware" if i in (1,2,4,6,7,8,9,10,12,14,15,16,17,18,19,20) else "thrusters"
        add(f"{thr['name']}_T200_{i:02}" + ("_VISUAL_ONLY_INVALID_SOURCE" if i == 13 else ""),
            solid, "thrusters", hexcode=COLOR[group], matrix=np.array(thr["matrix"]),
            mesh_key=f"T200_{i:02}", reference=i in bad_vendor, vendor=True)

log("Checking component envelopes and intersections")
collisions = []
checked = 0
for i, left in enumerate(records):
    for right in records[i+1:]:
        if left["vendor"] and right["vendor"]:
            if left["name"].split("_")[0] == right["name"].split("_")[0]:
                continue  # manufacturer's intentional internal interfaces
        a, b = left["bbox"], right["bbox"]
        if any(min(a[k+3],b[k+3])-max(a[k],b[k]) < .001 for k in range(3)):
            continue
        checked += 1
        common = left["shape"].intersect(right["shape"])
        volume = sum(solid.Volume() for solid in common.Solids())
        if volume > .1:
            collisions.append(dict(a=left["name"],b=right["name"],overlap_mm3=round(volume,3)))
            log(f"INTERFERENCE: {left['name']} / {right['name']}: {volume:.3f} mm3")
flow_checks = []
for side in (-1,1):
    corridor = cylinder(P["flow_opening_diameter_mm"]/2, P["frame_height_mm"]+2, (0,side*vy,0))
    for rec in records:
        if rec["group"] in ("frame","foam","ballast"):
            common = rec["shape"].intersect(corridor)
            volume = sum(solid.Volume() for solid in common.Solids())
            if volume > .1:
                flow_checks.append(dict(side=side,part=rec["name"],blocked_mm3=round(volume,3)))
compound = cq.Compound.makeCompound([rec["shape"] for rec in records])
bound = bbox(compound)
dimensions = [round(bound[i+3]-bound[i],3) for i in range(3)]
report = dict(cadquery_version=cq.__version__, units="mm", cad_axes="X forward, Y port, Z up (right handed)",
    project_axes="x forward, y starboard, z up (left handed); CAD Y = -project y",
    status="CONCEPT REVIEW; NOT FOR FABRICATION OR PRESSURE TEST",
    thrusters=thrusters, source_reference_mm=SOURCE_REF.tolist(),
    source_forward_axis=[-1,0,0], source_invalid_solids_excluded_from_step=bad_vendor,
    rotor_policy="Original source rotor retained in interactive preview only; excluded from mechanical STEP because two faces are unorientable. Rotor geometry has NOT been repaired or replaced.",
    source_revision_warning="Current downloaded T200 STEP, NOT the project's native R1 SLDPRT; verify hardware revision and CW/CCW configuration.",
    physical_component_count=len(records), solid_count=sum(r["solids"] for r in records),
    all_exported_components_valid=all(r["valid"] for r in records),
    envelope_xyz_mm=dimensions, bounds_mm=bound, candidate_intersection_pairs_checked=checked,
    interferences_over_0p1_mm3=collisions, vertical_flow_frame_obstructions=flow_checks,
    validation_exclusions=["Manufacturer parts within the same T200 instance are not mutually collision-tested.",
       "No seals, cable routing, connectors, fasteners for concept mounts, tolerances, load validation, thermal checks, pressure certification, buoyancy or CG/CB certification.",
       "Electronics are unconstrained packaging placeholders, not detailed mounted products.",
       "Flow test is an unobstructed cylindrical corridor test against frame/foam/ballast, not a fluid simulation."],
    parts=[{k:v for k,v in r.items() if k != "shape"} for r in records])
(OUT / "geometry_validation.json").write_text(json.dumps(report,indent=2))
with (OUT / "components.csv").open("w", newline="", encoding="utf-8-sig") as stream:
    writer=csv.writer(stream); writer.writerow(["Component","Group","Solids","Volume_mm3","Provenance"]); writer.writerows(rows)
with (OUT / "thruster_coordinates.csv").open("w",newline="",encoding="utf-8-sig") as stream:
    writer=csv.writer(stream)
    writer.writerow(["ID","project_x_mm","project_y_starboard_mm","project_z_up_mm","project_ux","project_uy","project_uz","CAD_X_mm","CAD_Y_port_mm","CAD_Z_up_mm"])
    for thr in thrusters:
        writer.writerow([thr["name"],*thr["display_position_mm"],*thr["display_thrust"],*thr["cad_position_mm"]])
data = dict(meshes=meshes, instances=instances, thrusters=thrusters, dimensions=dimensions,
            count=COUNT, physicalComponents=len(records), sourceRotorVisualOnly=True)
(OUT / "preview_geometry.json").write_text(json.dumps(data,separators=(",",":")))
template = (BASE / "viewer_template.html").read_text(encoding="utf-8")
three = (vendor_dir / "three.min.js").read_text(encoding="utf-8")
html = template.replace("__THREE_JS__",three).replace("__MODEL_JSON__",json.dumps(data,separators=(",",":")))
(OUT / f"{PREFIX}_Interactive.html").write_text(html,encoding="utf-8")
log(f"Assembly envelope: {dimensions} mm; {len(collisions)} interference(s), {len(flow_checks)} flow obstruction(s)")
assert not collisions, "Resolve mechanical overlaps before final STEP export; see geometry_validation.json"
assert not flow_checks, "Resolve vertical flow obstructions before final STEP export"
if not args.skip_step:
    log("Exporting named, colored STEP assembly")
    step_out = OUT / f"{PREFIX}_Assembly.step"
    # Reconstruct surface parameter curves on import. Carrying source pcurves
    # across the rotated T200 ducts produced invalid faces in round-trip tests.
    assembly.save(str(step_out),exportType="STEP",mode="default",write_pcurves=False)
    log(f"STEP written: {step_out.name} ({step_out.stat().st_size/1e6:.1f} MB)")
    # Separate process handles round-trip import, so destructor issues from the
    # source STEP do not masquerade as a completed validation.
log("Build complete. Run verify_export.py for independent STEP round-trip verification.")
# On this Windows installation even `import cadquery` alone exits with code 1
# during dependency teardown. All checks/exports above must succeed first.
# Files use completed write_text/closed context managers; flush console before
# bypassing the defective native-library shutdown. Exceptions still fail normally.
sys.stdout.flush()
sys.stderr.flush()
if os.name == "nt":
    os._exit(0)
