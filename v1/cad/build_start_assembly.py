"""ARGUS V1 starter assembly: every bought/locked component at its final position, plus
mount markers and keep-out zones, and NO frame. Neal and Evan design the frame around it
natively in SolidWorks. Python 3.12 / CadQuery 2.6.1 (Deliverables/ARGUS_3D_CAD/.venv).

Positions are the Rev B ones (propulsion PDR thruster layout, hydrostatics BG ~24 mm).
Corner thrusters at Y 132.7 (the raise to ~146 is still undecided).
Thrusters are named by the PDR / ArduSub motor map: T1 front-stbd, T2 front-port,
T3 rear-stbd, T4 rear-port, T5 stbd vertical, T6 port vertical.
Outputs: v1/cad/start_assembly/
"""
from pathlib import Path
import csv
import json
import math
import sys

import cadquery as cq
import build_v1 as base
import build_v1_detailed as det

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "start_assembly"
OUT.mkdir(exist_ok=True)

PDR = {  # PDR name -> (Rev B CAD name, description)
    "T1_FrontStbd": ("M2_FS", "front starboard, 45 deg"),
    "T2_FrontPort": ("M1_FP", "front port, 45 deg"),
    "T3_RearStbd": ("M4_RS", "rear starboard, 45 deg"),
    "T4_RearPort": ("M3_RP", "rear port, 45 deg"),
    "T5_VertStbd": ("M6_VS", "starboard vertical"),
    "T6_VertPort": ("M5_VP", "port vertical"),
}
SPEC = {s["name"]: s for s in base.P["thrusters"]}
AXIS_OFF = base.P["t200_axis_offset"]           # thrust axis is 49 mm outboard of the mount face
DUCT_S = base.P["t200_duct_s"]                  # duct along local x (= -nose): -47.25 .. 40.77
WASH_D, WASH_L = 100.0, 100.0                   # rule of thumb: ~1 duct diameter each side

TUBES = {  # name: (y, od, center_x, overall x extent incl caps, clamp band)
    "E4_ElectronicsTube": (187.0, 114.3, -3.35, (-169.25, 169.25)),
    "E3_BatteryTube": (67.0, 88.9, -1.5, (-165.4, 165.4)),
}
CAMERA_LENS_X, CAM_HALF_ANGLE, CAM_REACH = 129.0, 32.0, 120.0   # ~64 deg in-water horizontal FOV (80 deg in air), as in the design guide

COLORS = {
    "thruster": cq.Color(0.16, 0.18, 0.20), "tube": cq.Color(0.62, 0.85, 0.92, 0.55),
    "foam": cq.Color(0.92, 0.79, 0.33), "lead": cq.Color(0.36, 0.39, 0.43),
    "marker": cq.Color(0.10, 0.60, 0.55), "origin": cq.Color(0.10, 0.10, 0.10),
    "keepout": cq.Color(0.85, 0.15, 0.12, 0.25),
}


def v(t):
    return cq.Vector(*t)


def compound(solids):
    return cq.Compound.makeCompound([s for s in solids])


# ---------------------------------------------------------------- components
def t200_local():
    """Manufacturer T200 (21 solids) as one multibody shape with the mount foot at the origin."""
    solids = cq.importers.importStep(str(ROOT / "vendor" / "T200.STEP")).val().Solids()
    assert len(solids) == 21
    solids[13], _ = det.propeller_repair(solids[13])
    solids = [s.translate(base.vec(det.P["source_t200_foot"]) * -1) for s in solids]
    return compound(solids)


def thruster_frame(spec):
    foot, n, nose = v(spec["foot"]), base.unit(spec["n"]), base.unit(spec["nose"])
    return foot, n, nose, foot + n * AXIS_OFF


def enclosure(name):
    size = "4" if name.startswith("E4") else "3"
    y = det.P["tube_y"][size]; cx = det.P["tube_center_x"][size]
    L, ins, fl = det.P["tube_length"], det.P["flange_insertion"], det.P["flange_length"]
    imp = lambda key: cq.importers.importStep(str(det.VENDOR / det.FILES[key + size])).val()
    parts = [imp("tube").translate((cx + L / 2, y, 0))]
    flange = imp("flange")
    for sign in (1, -1):
        parts.append(flange.moved(cq.Plane((cx + sign * (L / 2 - ins), y, 0), (0, 0, 1), (sign, 0, 0)).location))
    for kind, sign in (("front", 1), ("rear", -1)):
        face_x = cx + sign * (L / 2 + fl - ins)
        parts.append(imp(kind).moved(cq.Plane((face_x, y, 0), (0, 0, 1), (sign, 0, 0)).location))
    solids = [s for p in parts for s in p.Solids()]
    return compound(solids)


# ---------------------------------------------------------------- markers (teal)
TRAVEL = 20.0   # slotted corner mounts: M6 centre anywhere from Y 132.7 up to Y 152.7 (team decision 2026-11-20)
Y_UP = cq.Vector(0, 1, 0)


def is_corner(spec):
    return abs(spec["n"][1]) < 0.5 and abs(spec["nose"][1]) < 0.5


def slotted_marker(spec):
    """0.5 mm pad on the frame side of a corner mount, with the slotted bolt pattern
    (centre slot: M6 + upper/lower M3; side slots: fore/aft M3), plus thrust-axis rods at both ends of travel."""
    foot, n, nose, axis_c = thruster_frame(spec)
    h = nose * -1
    if h.cross(Y_UP).dot(n) > 0:
        h = nose
    plane = cq.Plane(foot, h, h.cross(Y_UP))          # local x = along the panel, local y = world up, z into the frame
    r = base.P["mount_pitch_radius"]
    cut =(cq.Workplane(plane).center(0, TRAVEL / 2)
           .slot2D(2 * r + TRAVEL + base.P["m6_clearance_d"], base.P["m6_clearance_d"], 90)
           .extrude(0.5))
    for sx in (-1, 1):
        cut = cut.union(cq.Workplane(plane).center(sx * r, TRAVEL / 2)
                        .slot2D(TRAVEL + base.P["m3_clearance_d"], base.P["m3_clearance_d"], 90).extrude(0.5))
    disc = cq.Workplane(plane).center(0, TRAVEL / 2).rect(44, 44 + TRAVEL).extrude(0.5).edges(cq.selectors.ParallelDirSelector(plane.zDir)).fillet(10).cut(cut).val()
    rods = [base.cylinder(2.0, axis_c + Y_UP * dy - nose * 160, nose, 320) for dy in (0, TRAVEL)]
    return compound(disc.Solids() + rods)


def mount_marker(spec):
    """0.5 mm disc on the frame side of the T200 mount face, with the real hole pattern, plus a thrust-axis rod."""
    if is_corner(spec):
        return slotted_marker(spec)
    foot, n, nose, axis_c = thruster_frame(spec)
    plane = cq.Plane(foot, nose * -1, n * -1)          # z points into the frame
    disc = cq.Workplane(plane).circle(22).extrude(0.5).val()
    holes = [base.cylinder(base.P["m6_clearance_d"], foot + n, n * -1, 3)]
    lateral = n.cross(nose * -1)
    for vec in (nose, lateral):
        for sgn in (-1, 1):
            holes.append(base.cylinder(base.P["m3_clearance_d"], foot + vec * (sgn * base.P["mount_pitch_radius"]) + n, n * -1, 3))
    disc = disc.cut(*holes).clean()
    rod = base.cylinder(2.0, axis_c - nose * 160, nose, 320)
    return compound(disc.Solids() + [rod])


def clamp_band(name):
    y, od, cx, _ = TUBES[name]
    L, ins = det.P["tube_length"], det.P["flange_insertion"]
    x0, x1 = cx - L / 2 + ins + 10, cx + L / 2 - ins - 10
    ring = base.cylinder(od + 1.0, (x0, y, 0), (1, 0, 0), x1 - x0).cut(
        base.cylinder(od, (x0 - 1, y, 0), (1, 0, 0), x1 - x0 + 2)).clean()
    return ring, (round(x0, 1), round(x1, 1))


def foam_bolt_marker():
    y_top = base.P["foam_y"][0]
    return compound([base.cylinder(20, (sx * 120, y_top - 0.5, sz * 80), (0, 1, 0), 0.5)
                     for sx in (-1, 1) for sz in (-1, 1)])


def origin_triad():
    return compound([base.cylinder(3, (0, 0, 0), (1, 0, 0), 90),     # X forward: longest
                     base.cylinder(3, (0, 0, 0), (0, 1, 0), 60),     # Y up
                     base.cylinder(3, (0, 0, 0), (0, 0, 1), 35),     # Z starboard: shortest
                     cq.Solid.makeSphere(4)])


# ---------------------------------------------------------------- keep-out zones (red)
def stadium_prism(start, direction, rise):
    """Cylinder of DIA WASH_D swept upward by `rise` (a stadium cross-section), extruded WASH_L along `direction`."""
    plane = cq.Plane(start, Y_UP.cross(direction), direction)        # local y = world up
    return (cq.Workplane(plane).center(0, rise / 2)
            .slot2D(WASH_D + rise, WASH_D, 90).extrude(WASH_L).val())


def wash(spec):
    foot, n, nose, c = thruster_frame(spec)
    u = nose * -1
    if is_corner(spec):   # covers every height the slotted mount allows
        return compound([stadium_prism(c + u * DUCT_S[1], u, TRAVEL), stadium_prism(c + u * DUCT_S[0], u * -1, TRAVEL)])
    back = base.cylinder(WASH_D, c + u * DUCT_S[1], u, WASH_L)
    front = base.cylinder(WASH_D, c + u * DUCT_S[0], u * -1, WASH_L)
    return compound([back, front])


def tube(name):
    """Plain cylinder envelope of a whole enclosure, for fast clearance checks."""
    y, od, cx, (x0, x1) = TUBES[name]
    return base.cylinder(od, (x0, y, 0), (1, 0, 0), x1 - x0)


def slide_out(name):
    y, od, cx, (x0, x1) = TUBES[name]
    return base.cylinder(od + 2.7, (x0, y, 0), (-1, 0, 0), x1 - x0)


def rear_service(name):
    y, od, cx, (x0, x1) = TUBES[name]
    return base.cylinder(od + 30, (x0, y, 0), (-1, 0, 0), 80)


def camera_cone():
    y = TUBES["E4_ElectronicsTube"][0]
    x_face = TUBES["E4_ElectronicsTube"][3][1]
    t = math.tan(math.radians(CAM_HALF_ANGLE))
    r1 = (x_face - CAMERA_LENS_X) * t
    r2 = (x_face + CAM_REACH - CAMERA_LENS_X) * t
    return cq.Solid.makeCone(r1, r2, CAM_REACH, v((x_face, y, 0)), v((1, 0, 0)))


# ---------------------------------------------------------------- build
def main():
    asm = cq.Assembly(name="ARGUS_V1_Start")
    comp = cq.Assembly(name="Components")
    mark = cq.Assembly(name="Markers")
    keep = cq.Assembly(name="KeepOut")
    rows = []

    t200 = t200_local()
    for pdr, (cad, desc) in PDR.items():
        s = SPEC[cad]
        foot, n, nose, c = thruster_frame(s)
        loc = cq.Plane(s["foot"], base.unit(s["nose"]) * -1, base.unit(s["n"])).location
        # one shared T200 part, wrapped in a named sub-assembly per thruster so the tree reads T1..T6
        sub = cq.Assembly(name=pdr)
        sub.add(t200, name="T200_Thruster", color=COLORS["thruster"])
        comp.add(sub, name=pdr, loc=loc)
        mark.add(mount_marker(s), name="MOUNT_" + pdr, color=COLORS["marker"])
        keep.add(wash(s), name="WASH_" + pdr, color=COLORS["keepout"])
        rows.append([pdr, "thruster mount face (frame surface)", *[round(x, 2) for x in s["foot"]],
                     "normal " + str(tuple(round(x, 3) for x in s["n"])),
                     f"thrust axis through {tuple(round(x, 1) for x in c.toTuple())}, nose dir {tuple(round(x, 3) for x in s['nose'])}; "
                     f"bolts: M6 centre + 4 x M3 on DIA 19; was {cad} in Rev B CAD"
                     + (f"; SLOTTED: M6 centre anywhere from Y {s['foot'][1]} to Y {s['foot'][1] + TRAVEL:.1f} "
                        f"(centre slot 6.6 wide, side slots 3.4 wide at +/-9.5); thruster shown at the bottom of the slot"
                        if is_corner(s) else "")])

    for name, (y, od, cx, (x0, x1)) in TUBES.items():
        comp.add(enclosure(name), name=name, color=COLORS["tube"])
        band, (b0, b1) = clamp_band(name)
        mark.add(band, name="CLAMPZONE_" + name.split("_")[0], color=COLORS["marker"])
        keep.add(slide_out(name), name="SLIDEOUT_" + name.split("_")[0], color=COLORS["keepout"])
        keep.add(rear_service(name), name="REARSERVICE_" + name.split("_")[0], color=COLORS["keepout"])
        rows.append([name, "tube axis (along X)", round(cx, 2), y, 0, f"OD {od}",
                     f"overall X {x0} to {x1} incl. caps; clamp anywhere in X {b0} to {b1} (clear of flanges)"])

    for sign, side in ((1, "Fore"), (-1, "Aft")):
        comp.add(base.foam_block(sign), name=f"Foam_{side}", color=COLORS["foam"])
    for sign, side in ((1, "Stbd"), (-1, "Port")):
        comp.add(base.ballast_bar(sign), name=f"Ballast_{side}", color=COLORS["lead"])
    rows.append(["Foam blocks (2)", "R-3312, 118 x 30 x 230", "+/-30..148", "265.4..295.4", "-115..115", "",
                 "bolt down with 4 x M6 at X +/-120, Z +/-80 (teal discs at the foam's underside)"])
    rows.append(["Ballast bars (2)", "lead 50 x 22 x 25", "-25..25 (slides +/-55)", "12.7..34.7", "+/-72.5..97.5", "",
                 "Rev B bolted these to a bottom plate; give them a bottom crossbar or plate strip to bolt to"])
    mark.add(foam_bolt_marker(), name="MOUNT_FoamBolts", color=COLORS["marker"])
    mark.add(origin_triad(), name="ORIGIN_Xlong_Yup_Zshort", color=COLORS["origin"])
    keep.add(camera_cone(), name="CAMERA_View", color=COLORS["keepout"])
    rows.append(["CAMERA_View", "+/-32 deg cone (in-water view of an 80 deg camera) from the lens at X 129, Y 187", 169.25, 187, 0, "",
                 "frame must not cross this; check against the actual camera's field of view"])
    rows.append(["WASH_T*", f"DIA {WASH_D:g} x {WASH_L:g} mm off both ends of each duct (T1-T4: stretched 20 mm up to cover the slot travel)", "", "", "", "",
                 "rule of thumb ~1 duct diameter; anything inside costs thrust"])
    rows.append(["SLIDEOUT_E*", "tube silhouette (+1.35 mm liner gap) extended rearward one tube length", "", "", "", "",
                 "delete if you choose lift-out clamps instead of sliding the tubes out the back"])
    rows.append(["REARSERVICE_E*", "tube OD + 30, 80 mm behind each rear end cap", "", "", "", "",
                 "room for cable glands, cable bend radius and fingers"])

    asm.add(comp, name="Components")
    asm.add(mark, name="Markers")
    asm.add(keep, name="KeepOut")

    # --- interference sanity: no keep-out may hit a component it isn't attached to
    clashes = []
    world = {}
    for ch in comp.children:
        shape = ch.obj if ch.obj is not None else ch.children[0].obj
        world[ch.name] = shape.moved(ch.loc)
    for ch in keep.children:
        for cn, cs in world.items():
            if ch.name == "WASH_" + cn:          # a thruster's own wash zone wraps its own nose
                continue
            vol = ch.obj.intersect(cs).Volume()
            if vol > 1.0:
                clashes.append((ch.name, cn, round(vol, 1)))

    # --- top-of-travel check: corner thrusters raised 20 mm must still clear everything
    raised = {}
    # Simple stand-ins (duct + nose + foot, plain tube cylinders, foam boxes): fast and conservative.
    for pdr, (cad, _) in PDR.items():
        s = SPEC[cad]
        if is_corner(s):
            raised[pdr] = base.t200(tuple(v(s["foot"]) + Y_UP * TRAVEL), s["n"], s["nose"])
    others = {n: tube(n) for n in TUBES} | {f"Foam_{sd}": base.foam_block(sg) for sg, sd in ((1, "Fore"), (-1, "Aft"))}
    others |= {"CAMERA_View": camera_cone()}
    others |= {pdr: base.t200(SPEC[cad]["foot"], SPEC[cad]["n"], SPEC[cad]["nose"])
               for pdr, (cad, _) in PDR.items() if not is_corner(SPEC[cad])}
    for rn, rs in raised.items():
        for on, os_ in others.items():
            vol = rs.intersect(os_).Volume()
            if vol > 1.0:
                clashes.append(("RAISED_" + rn, on, round(vol, 1)))
    # camera: smallest angle off the lens axis to the raised front ducts (needs > ~32 deg, half the in-water HFOV)
    lens = v((CAMERA_LENS_X, TUBES["E4_ElectronicsTube"][0], 0))
    cam_min = 90.0
    for pdr in ("T1_FrontStbd", "T2_FrontPort"):
        s = SPEC[PDR[pdr][0]]
        foot, n, nose, c = thruster_frame(s)
        c = c + Y_UP * TRAVEL
        u = nose * -1; a = Y_UP; b = u.cross(a)
        rings = [(DUCT_S[0] + (DUCT_S[1] - DUCT_S[0]) * k / 20, base.P["t200_duct_r"]) for k in range(21)]
        ns = base.P["t200_nose_s"]
        rings += [(ns[0] + (ns[1] - ns[0]) * k / 10, base.P["t200_nose_r"]) for k in range(11)]
        rings += [(ns[0], rr) for rr in (0, 5, 10, 15)]
        for sv, rad in rings:
            for deg in range(0, 360, 3):
                t = math.radians(deg)
                p = c + u * sv + a * (rad * math.cos(t)) + b * (rad * math.sin(t))
                d = p - lens
                if d.x > 1:
                    cam_min = min(cam_min, math.degrees(math.atan2(math.hypot(d.y, d.z), d.x)))
    camera_deg_top_of_travel = round(cam_min, 1)

    step = OUT / "ARGUS_V1_Start.step"
    asm.export(str(step), exportType="STEP", mode="default")
    with (OUT / "ARGUS_V1_Start_Coordinates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item", "what", "X (fwd)", "Y (up)", "Z (stbd)", "size / direction", "notes"])
        w.writerows(rows)
    result = {"keepout_vs_component_clashes_mm3": clashes, "corner_travel_mm": TRAVEL,
              "camera_min_angle_deg_at_top_of_travel": camera_deg_top_of_travel,
              "step_MB": round(step.stat().st_size / 1e6, 1)}
    (OUT / "build_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        __import__("os")._exit(1)
    sys.stdout.flush()
    __import__("os")._exit(0)
