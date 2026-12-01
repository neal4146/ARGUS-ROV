"""ARGUS V1 Rev C frame SKETCH: the Rev B frame opened up. Python 3.12 / CadQuery 2.6.1.

Same envelope, plate outline, thruster mounts, tube positions and plate joint holes
as Rev B. Changes: big side windows, bulkheads cut down to I-shaped tube cradles,
top/bottom plate windows (top ones cross the foam edges so air can vent), edge
pilots 30 -> 24 mm deep, side-panel-to-bulkhead screws dropped, tube stop collars added.

This is a design sketch for Neal and Evan to model natively in SolidWorks. Not a
fabrication release. Run with Deliverables/ARGUS_3D_CAD/.venv python.
Outputs: v1/cad/revC_frame_sketch/
"""
from pathlib import Path
from itertools import product
import json
import math
import sys

import cadquery as cq
import build_v1 as base

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revC_frame_sketch"
(OUT / "parts").mkdir(parents=True, exist_ok=True)
(OUT / "drawings").mkdir(parents=True, exist_ok=True)
(OUT / "viewer").mkdir(parents=True, exist_ok=True)

T = base.P["t"]
Y0, Y1 = base.P["panel_y"]            # 12.7, 252.7: upright panel bottom/top
RHO_HDPE = 955.0                       # kg/m3, same as Rev B
base.P["pilot_depth"] = 24.0           # #8 x 1-1/4 screw engages 19.05 mm; 5 mm spare

C = {
    "rail": 32.0,                      # top/bottom rails on side panels and cradles
    "side_post_half": 20.0,            # centre post (vertical T200 mount) is 40 wide
    "side_end_x": 105.0,               # windows run x = 20..105, end posts 20 wide
    "side_window_r": 10.0,
    "cradle_half_width": 105.0,        # was 117.3; plate joints at z = +/-90 kept
    "ring": 12.0,                      # HDPE ring around each tube hole
    "cradle_notch_r": 8.0,
    "plate_window_r": 10.0,
    # (x0, x1, z0, z1) windows; mirrored where noted
    "top_windows": [(-76, 76, -46, 46)]
                   + [(sx * a, sx * b, sz * c, sz * d) for (a, b, c, d) in [(22, 76, 58, 106)]
                      for sx, sz in product((1, -1), repeat=2)]
                   + [(sx * 102, sx * 158, -64, 64) for sx in (1, -1)],
    "bottom_windows": [(-76, 76, -60, 60)] + [(sx * 102, sx * 158, -62, 62) for sx in (1, -1)],
    "collar_radial": 6.0, "collar_width": 15.0,
}
TUBES = {  # name: (y, od, hole_d, x_extent)
    "4in": (187.0, 114.3, 117.0, (-169.25, 169.25)),
    "3in": (67.0, 88.9, 92.0, (-165.4, 165.4)),
}
BULK_X = base.P["bulkhead_center_x"]   # 90


def rbox(x, y, z, r, axis):
    """Axis-aligned box with its edges parallel to `axis` filleted (a rounded window cutter)."""
    s = base.box(x, y, z)
    return cq.Workplane(obj=s).edges("|" + axis).fillet(r).val()


def norm(lo, hi):
    return (min(lo, hi), max(lo, hi))


# ---------------------------------------------------------------- parts
def plate_windows(shape, y_bounds, windows):
    o = base.P["cut_overrun"]
    tools = [rbox(norm(x0, x1), (y_bounds[0] - o, y_bounds[1] + o), norm(z0, z1),
                  C["plate_window_r"], "Y") for x0, x1, z0, z1 in windows]
    return base.cut(shape, tools)


def bottom_plate_c():
    shape = base.bottom_plate()
    shape = base.cut(shape, [base.through_tool((sx * 70, T / 2, sz * 105), (0, 1, 0), T, 5.5)
                             for sx, sz in product((-1, 1), repeat=2)])   # skid holes (Rev B)
    return plate_windows(shape, base.P["bottom_y"], C["bottom_windows"])


def top_plate_c():
    return plate_windows(base.top_plate(), base.P["top_y"], C["top_windows"])


def side_panel_c(side, pilots=True):
    z = side * base.P["side_center_z"]
    zb = base.signed_interval(base.P["side_z_abs"], side)
    shape = base.box(base.P["side_x"], (Y0, Y1), zb)
    tools = base.mount_tools((0, base.P["vertical_mount_y"], z), (0, 0, 1), (1, 0, 0))
    o = base.P["cut_overrun"]
    for sx in (-1, 1):
        x = norm(sx * C["side_post_half"], sx * C["side_end_x"])
        tools.append(rbox(x, (Y0 + C["rail"], Y1 - C["rail"]), (zb[0] - o, zb[1] + o), C["side_window_r"], "Z"))
    if pilots:
        for x in base.P["side_joint_x"]:
            tools += [base.pilot_tool((x, Y0, z), (0, 1, 0)), base.pilot_tool((x, Y1, z), (0, -1, 0))]
    return base.cut(shape, tools)


def cradle_c(side, pilots=True):
    """Bulkhead replaced by an I-shaped tube cradle: top/bottom flanges + figure-8 tube rings."""
    x = side * BULK_X
    xb = (x - T / 2, x + T / 2)
    hw = C["cradle_half_width"]
    shape = base.box(xb, (Y0, Y1), (-hw, hw))
    o = base.P["cut_overrun"]
    tools = [base.through_tool((x, y, 0), (1, 0, 0), T, hole) for y, _, hole, _ in TUBES.values()]
    for sz in (-1, 1):
        # notch runs past the panel edge so its own outer corners round off outside the part
        notch = base.box((xb[0] - o, xb[1] + o), (Y0 + C["rail"], Y1 - C["rail"]),
                         norm(0, sz * (hw + 20)))
        for y, _, hole, _ in TUBES.values():
            notch = notch.cut(base.cylinder(hole + 2 * C["ring"], (xb[0] - 2 * o, y, 0), (1, 0, 0), T + 4 * o))
        notch = notch.clean()
        notch = cq.Workplane(obj=notch).edges("|X").fillet(C["cradle_notch_r"]).val()
        tools.append(notch)
    if pilots:
        for sz in (-1, 1):
            z = sz * base.P["bulkhead_joint_z"]
            tools += [base.pilot_tool((x, Y0, z), (0, 1, 0)), base.pilot_tool((x, Y1, z), (0, -1, 0))]
    return base.cut(shape, tools)


def collar(name, side):
    """Tube stop collar (print in PETG as a split clamp). Sits against the outer face of a cradle."""
    y, od, _, _ = TUBES[name]
    x_face = side * (BULK_X + T / 2)
    start = (x_face, y, 0)
    outer = base.cylinder(od + 2 * C["collar_radial"], start, (side, 0, 0), C["collar_width"])
    return outer.cut(base.cylinder(od, (x_face - side, y, 0), (side, 0, 0), C["collar_width"] + 2)).clean()


def tube(name):
    y, od, _, (x0, x1) = TUBES[name]
    return base.cylinder(od, (x0, y, 0), (1, 0, 0), x1 - x0)


def skid(side):
    z = side * 105.0
    return rbox((-115, 115), (-T, 0), (z - 9, z + 9), 8.9, "Y")


# ---------------------------------------------------------------- Rev B reference (frame only)
def revb_frame():
    sys.path.insert(0, str(ROOT))
    import build_v1_detailed as revb
    saved = base.P["pilot_depth"]
    base.P["pilot_depth"] = 30.0
    parts, _ = revb.frame_parts()
    base.P["pilot_depth"] = saved
    return parts


# ---------------------------------------------------------------- metrics
def area_of(shape):
    return shape.Volume() / T


def clip(shape, x=None, y=None, z=None):
    big = 1e4
    b = base.box(x or (-big, big), y or (-big, big), z or (-big, big))
    common = shape.intersect(b)
    return common.Volume() / T if common.Volume() > 0 else 0.0


def main():
    revc = {
        "P1_BottomPlate": bottom_plate_c(),
        "P2_TopPlate": top_plate_c(),
        "P3_SidePanel_Starboard": side_panel_c(1),
        "P3_SidePanel_Port": side_panel_c(-1),
        "P5_Cradle_Fore": cradle_c(1),
        "P5_Cradle_Aft": cradle_c(-1),
    }
    for c in base.P["corners"]:
        revc["P4_CornerPanel_" + c] = base.corner_panel(c)          # unchanged (pilot depth now 24)
    revc["P9_Skid_Starboard"] = skid(1)
    revc["P9_Skid_Port"] = skid(-1)
    collars = {f"P10_Collar_{n}_{'Fore' if s > 0 else 'Aft'}": collar(n, s) for n in TUBES for s in (1, -1)}

    for name, s in list(revc.items()) + list(collars.items()):
        assert s.isValid(), name
        assert len(s.Solids()) == 1, f"{name} split into {len(s.Solids())} solids"

    # --- interference check against the tubes and the other frame parts
    tubes = {n: tube(n) for n in TUBES}
    clashes = []
    allp = {**revc, **collars}
    names = list(allp)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = allp[a].intersect(allp[b]).Volume()
            if v > 1.0:
                clashes.append((a, b, round(v, 1)))
        for tn, ts in tubes.items():
            v = allp[a].intersect(ts).Volume()
            if v > 1.0 and not a.startswith("P10"):
                clashes.append((a, tn, round(v, 1)))

    # --- exports: unique part STEPs (world coordinates) and router DXFs (no edge pilots)
    unique = ["P1_BottomPlate", "P2_TopPlate", "P3_SidePanel_Starboard", "P5_Cradle_Fore"]
    for n in unique:
        revc[n].exportStep(str(OUT / "parts" / f"{n}.step"))
    for n in ("P10_Collar_4in_Fore", "P10_Collar_3in_Fore"):
        collars[n].exportStep(str(OUT / "parts" / f"{n}.step"))
    router = {
        "P1_BottomPlate": (revc["P1_BottomPlate"], cq.Plane((0, 0, 0), (1, 0, 0), (0, -1, 0))),
        "P2_TopPlate": (revc["P2_TopPlate"], cq.Plane((0, base.P["top_y"][0], 0), (1, 0, 0), (0, -1, 0))),
        "P3_SidePanel": (side_panel_c(1, False), cq.Plane((0, Y0, base.P["side_z_abs"][1]), (1, 0, 0), (0, 0, 1))),
        "P5_Cradle": (cradle_c(1, False), cq.Plane((BULK_X - T / 2, Y0, 0), (0, 0, 1), (-1, 0, 0))),
    }
    dxf_check = {}
    for n, (shape, plane) in router.items():
        face = base.router_face(shape, plane)
        path = OUT / "drawings" / f"{n}.dxf"
        cq.exporters.exportDXF(face, str(path), approx="arc", tolerance=0.01, doc_units=4)
        back = cq.importers.importDXF(str(path)).val()
        dxf_check[n] = dict(valid=back.isValid(), faces=len(back.Faces()),
                            area_mm2=round(face.Area(), 1))

    # assembly STEP (frame + collars + skids)
    asm = cq.Assembly(name="ARGUS_V1_RevC_Frame_Sketch")
    for n, s in revc.items():
        asm.add(s, name=n, color=cq.Color(0.20, 0.29, 0.34))
    for n, s in collars.items():
        asm.add(s, name=n, color=cq.Color(0.90, 0.45, 0.10))
    asm.save(str(OUT / "ARGUS_V1_RevC_Frame_Sketch.step"))

    # --- viewer meshes (GLB): Rev C frame, Rev B frame, context (tubes, foam, thrusters, ballast)
    def glb(parts, path, color):
        a = cq.Assembly()
        for n, s in parts.items():
            a.add(s, name=n, color=cq.Color(*color))
        a.save(str(path), tolerance=0.08, angularTolerance=0.15)

    revb = revb_frame()
    glb(revc, OUT / "viewer" / "revc_frame.glb", (0.20, 0.29, 0.34))
    glb(collars, OUT / "viewer" / "revc_collars.glb", (0.90, 0.45, 0.10))
    glb(revb, OUT / "viewer" / "revb_frame.glb", (0.20, 0.29, 0.34))
    glb({"skid_s": skid(1), "skid_p": skid(-1)}, OUT / "viewer" / "revb_skids.glb", (0.20, 0.29, 0.34))
    glb(tubes, OUT / "viewer" / "tubes.glb", (0.57, 0.86, 0.91))
    glb({f"foam_{s}": base.foam_block(s) for s in (1, -1)}, OUT / "viewer" / "foam.glb", (0.92, 0.79, 0.33))
    glb({sp["name"]: base.t200(sp["foot"], sp["n"], sp["nose"]) for sp in base.P["thrusters"]},
        OUT / "viewer" / "thrusters.glb", (0.15, 0.17, 0.19))
    glb({f"ballast_{s}": base.ballast_bar(s) for s in (1, -1)}, OUT / "viewer" / "ballast.glb", (0.33, 0.36, 0.40))

    # --- metrics
    def mass(parts):
        return sum(s.Volume() for s in parts.values()) * RHO_HDPE / 1e9

    revb_hdpe = {k: v for k, v in revb.items()}
    revb_hdpe["P9_Skid_Starboard"] = skid(1); revb_hdpe["P9_Skid_Port"] = skid(-1)
    oct_area = 370 * 260 - 4 * 0.5 * 50 * 50
    tube_sections = sum(math.pi / 4 * od ** 2 for _, od, _, _ in TUBES.values())

    def faces(parts, bulk_key, bulk_outline):
        side = parts["P3_SidePanel_Starboard"]
        bulk = parts[bulk_key]
        return {
            "side panel open %": 100 * (1 - area_of(side) / (250 * 240)),
            "top plate open %": 100 * (1 - area_of(parts["P2_TopPlate"]) / oct_area),
            "bottom plate open %": 100 * (1 - area_of(parts["P1_BottomPlate"]) / oct_area),
            "bulkhead/cradle open % (tubes in)": 100 * (1 - (area_of(bulk) + tube_sections) / bulk_outline),
        }

    full_bulk = 234.6 * 240
    # Middle bay (between the bulkheads/cradles): how open are its walls with tubes fitted?
    def middle_bay(parts, bulk_key):
        wall = 2 * (180 * 240) + 2 * (180 * 234.6) + 2 * full_bulk
        solid = 2 * clip(parts["P3_SidePanel_Starboard"], x=(-BULK_X, BULK_X))
        top = clip(parts["P2_TopPlate"], x=(-BULK_X, BULK_X), z=(-117.3, 117.3))
        foam_over_holes = 0.0
        # foam sits on top plate from |x| 30..148, |z| <= 115: count the plate holes it covers as blocked
        plate_holes = base.box((-BULK_X, BULK_X), base.P["top_y"], (-117.3, 117.3)).cut(parts["P2_TopPlate"])
        for s in (1, -1):
            fb = base.box(base.signed_interval((30, 148), s), base.P["top_y"], (-115, 115))
            foam_over_holes += plate_holes.intersect(fb).Volume() / T
        bot = clip(parts["P1_BottomPlate"], x=(-BULK_X, BULK_X), z=(-117.3, 117.3))
        bulk = 2 * (area_of(parts[bulk_key]) + tube_sections)
        blocked = solid + top + foam_over_holes + bot + bulk
        return 100 * (1 - blocked / wall)

    metrics = {
        "revB": {"hdpe_kg": round(mass(revb_hdpe), 2),
                 **{k: round(v, 1) for k, v in faces(revb, "P5_Bulkhead_Fore", full_bulk).items()},
                 "middle bay walls open % (tubes in, foam counted)": round(middle_bay(revb, "P5_Bulkhead_Fore"), 1)},
        "revC": {"hdpe_kg": round(mass(revc), 2),
                 **{k: round(v, 1) for k, v in faces(revc, "P5_Cradle_Fore", full_bulk).items()},
                 "middle bay walls open % (tubes in, foam counted)": round(middle_bay(revc, "P5_Cradle_Fore"), 1),
                 "collars_kg_if_PETG": round(sum(s.Volume() for s in collars.values()) * 1270 / 1e9, 3)},
        "part_masses_kg": {n: round(s.Volume() * RHO_HDPE / 1e9, 3) for n, s in revc.items()},
        "revB_part_masses_kg": {n: round(s.Volume() * RHO_HDPE / 1e9, 3) for n, s in revb_hdpe.items()},
        "clashes_over_1mm3": clashes,
        "dxf_roundtrip": dxf_check,
        "params": {k: v for k, v in C.items() if not k.endswith("windows")},
        "top_windows": C["top_windows"], "bottom_windows": C["bottom_windows"],
        "pilot_depth_mm": base.P["pilot_depth"],
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({k: metrics[k] for k in ("revB", "revC", "clashes_over_1mm3", "dxf_roundtrip")}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        os_exit = __import__("os")._exit
        os_exit(1)
    sys.stdout.flush()
    __import__("os")._exit(0)
