"""ARGUS V1 Rev E "cage" frame SKETCH: the Rev D frame with the plates opened into a top loop and a
bottom ladder, Phantom-L6 style. Same joints, tubes, thrusters, side panels, corner panels and cradles as Rev D.

Everything on the two new parts is a line or an arc, so it can be sketched and dimensioned directly in SolidWorks:
  outline  = 380 x 270 rectangle, R60 corners, two R60 scallops (centres 44 beyond the long edges) with R10 blends
  windows  = plain rectangles with R15 corners, edges at round X / Z values (chains on the sheets add up to 380 / 270)
  holes    = the Rev D positions (fixed interfaces)

Pure 2D (shapely) for the parts and checks; build_revE_3d.py extrudes them to 12.7 mm for the STEP and the viewer.
Run with Deliverables/ARGUS_3D_CAD/.venv python. Outputs: v1/cad/revE_cage_sketch/
"""
from pathlib import Path
from itertools import product
import json
import math
import shutil

from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

from build_revD_frame_sketch import (Part, hole_cut, slot_cut, zslot_cut, rounded_cut, keepout_r, circle, plate_joint_holes,
                                     side_panel, corner_panel, cradle, corner_panel_face, min_web_check,
                                     hole_edge_check, corridor_checks, write_dxf, dxf_roundtrip, FIXED, D, T, RHO, DATE)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revE_cage_sketch"
(OUT / "dxf").mkdir(parents=True, exist_ok=True)
(OUT / "viewer").mkdir(parents=True, exist_ok=True)

E = {
    # outline: rounded rectangle (replaces Rev D's super-ellipse, which needed an Equation Driven Curve)
    "outline": {"w": 380.0, "h": 270.0, "corner_r": 60.0, "scallop_r": 60.0, "scallop_cz": 179.0, "blend_r": 10.0},
    "win_r": 15.0,                       # every window corner
    "bars_x": 90.0, "bar_w": 30.0,       # transverse bars X 75..105, centred on the cradles (both parts)
    # window edges, right half (mirror for the left): inner window X e0..e1, outer window X e2..e3
    "top": {"x": (20.0, 75.0, 105.0, 155.0), "z_inner": 95.0, "z_outer": 64.0},
    #   top: 40 rib (handle bolts); outer windows stop at Z 64 -> 12.7 web to the foam bolts at Z 80
    "bottom": {"x": (15.0, 75.0, 105.0, 155.0), "z_inner": 69.0, "z_outer": 90.0},
    #   bottom: 30 centre bar; inner windows stop at Z 69 -> 12.7 web to the ballast slots (centre Z 85, 6.6 wide)
    # foam bolts: Rev D position kept. (90, 60) on the X +/-90 bar was tried and rejected: the cradle top flange
    # sits directly under that bar (X 83.65..96.35, Z +/-105), so there is no room for the nut.
    "foam_bolt": (120.0, 80.0),
}


# ------------------------------------------------------------------ outline (lines + arcs only)
def _arc_points(p0, p1, bulge, step_deg=1.0):
    """Points along a DXF bulge arc from p0 to p1 (p1 excluded)."""
    th = 4 * math.atan(bulge)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    k = (L / 2) * (1 - bulge ** 2) / (2 * bulge)
    cx, cy = (p0[0] + p1[0]) / 2 - dy / L * k, (p0[1] + p1[1]) / 2 + dx / L * k
    a0, r = math.atan2(p0[1] - cy, p0[0] - cx), math.hypot(p0[0] - cx, p0[1] - cy)
    n = max(2, int(abs(math.degrees(th)) / step_deg))
    return [(cx + r * math.cos(a0 + th * i / n), cy + r * math.sin(a0 + th * i / n)) for i in range(n)]


def outline():
    """380 x 270 rounded rectangle with R60 corners and two R60 scallops (R10 blends). Returns (polygon, bulge verts)."""
    o = E["outline"]
    a, b, R = o["w"] / 2, o["h"] / 2, o["corner_r"]
    rs, cz, rb = o["scallop_r"], o["scallop_cz"], o["blend_r"]
    zc = b - rb                                          # blend centre height
    xc = math.sqrt((rs + rb) ** 2 - (cz - zc) ** 2)      # blend centre X (tangent to the edge and to the scallop)
    s = rs / (rs + rb)
    tx, tz = xc * s, cz + (zc - cz) * s                  # blend / scallop tangent point
    q = math.tan(math.pi / 8)                            # 90 deg corner
    bf = math.tan((math.atan2(tz - zc, tx - xc) - math.pi / 2) / 4)        # blend sweep (CCW)
    bs = -math.tan((math.pi - 2 * math.atan2(cz - tz, tx)) / 4)            # scallop sweep (CW)
    v = [(a, -(b - R), 0), (a, b - R, q), (a - R, b, 0), (xc, b, bf), (tx, tz, bs), (-tx, tz, bf),
         (-xc, b, 0), (-(a - R), b, q), (-a, b - R, 0), (-a, -(b - R), q), (-(a - R), -b, 0), (-xc, -b, bf),
         (-tx, -tz, bs), (tx, -tz, bf), (xc, -b, 0), (a - R, -b, q)]
    pts = []
    for i, (x, z, bulge) in enumerate(v):
        nx, nz, _ = v[(i + 1) % len(v)]
        pts += [(x, z)] if abs(bulge) < 1e-12 else _arc_points((x, z), (nx, nz), bulge)
    poly = Polygon(pts)
    assert poly.is_valid
    geo = {"blend_centre": (round(xc, 2), zc), "scallop_tangent": (round(tx, 2), round(tz, 2)),
           "scallop_depth": round(b - (cz - rs), 2), "scallop_chord_at_edge": round(2 * math.sqrt(rs ** 2 - (cz - b) ** 2), 1)}
    return poly, v, geo


def rect_window(name, x0, x1, z0, z1, info=None):
    verts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return rounded_cut(name, verts, E["win_r"], "window",
                       info={"x0": x0, "x1": x1, "z0": z0, "z1": z1, "w": x1 - x0, "h": z1 - z0, **(info or {})})


def _windows(part, spec):
    e0, e1, e2, e3 = spec["x"]
    zi, zo = spec["z_inner"], spec["z_outer"]
    part.add(rect_window("W1", e0, e1, -zi, zi, {"where": "fore inner"}),
             rect_window("W2", -e1, -e0, -zi, zi, {"where": "aft inner"}),
             rect_window("W3", e2, e3, -zo, zo, {"where": "fore outer"}),
             rect_window("W4", -e3, -e2, -zo, zo, {"where": "aft outer"}))
    a = E["outline"]["w"] / 2
    part.notes["chain_x"] = [a - e3, e3 - e2, e2 - e1, e1 - e0, 2 * e0, e1 - e0, e2 - e1, e3 - e2, a - e3]
    b = E["outline"]["h"] / 2
    part.notes["chain_z_inner"] = [b - zi, 2 * zi, b - zi]
    part.notes["chain_z_outer"] = [b - zo, 2 * zo, b - zo]


def top_loop():
    shape, bulges, geo = outline()
    part = Part("P2_TopLoop", shape, ("lwpoly", bulges))
    jd, m6 = FIXED["joint_d"], FIXED["m6"]
    holes = [(x, z, jd, f"joint_{k}") for x, z, k in plate_joint_holes()]
    fx, fz = E["foam_bolt"]
    holes += [(sx * fx, sz * fz, m6, "foam_bolt") for sx, sz in product((1, -1), repeat=2)]
    holes += [(0.0, s * FIXED["handle_bolt_z"], m6, "handle_bolt") for s in (1, -1)]
    tx, tz = FIXED["tether_bolt"]
    holes += [(tx, s * tz, m6, "tether_bolt") for s in (1, -1)]
    for i, (x, z, d, k) in enumerate(holes):
        part.add(hole_cut(f"H{i + 1}", x, z, d, info={"use": k}))
    _windows(part, E["top"])
    part.notes.update({"outline": geo, "foam_bolt": E["foam_bolt"]})
    return part


def bottom_ladder():
    shape, bulges, geo = outline()
    part = Part("P1_BottomLadder", shape, ("lwpoly", bulges))
    jd = FIXED["joint_d"]
    holes = [(x, z, jd, f"joint_{k}") for x, z, k in plate_joint_holes()]
    kx, kz, kd = FIXED["skid_hole"]
    holes += [(sx * kx, sz * kz, kd, "skid") for sx, sz in product((1, -1), repeat=2)]
    for i, (x, z, d, k) in enumerate(holes):
        part.add(hole_cut(f"H{i + 1}", x, z, d, info={"use": k}))
    sl_x, sl_z = FIXED["ballast_slot"]
    for s in (1, -1):
        part.add(slot_cut(f"BS{'1' if s > 0 else '2'}", -sl_x, sl_x, s * sl_z, FIXED["m6"], kind="ballast_slot"))
    _windows(part, E["bottom"])
    part.notes.update({"outline": geo, "strips": (FIXED["ballast_strip"][0], FIXED["ballast_strip"][1])})
    return part


def corner_panel_revE():
    """Rev D corner panel with the centre slot narrowed from 6.6 to 3.4 (2026-11-30 review): the real T200 has no
    centre bolt, only 4 x M3 on D19, and an M3 washer (D7) has nothing to bear on across a 6.6 slot. Slot-end
    centres stay at Y 110.5 and 149.5 (upper/lower M3 over the 20 mm travel)."""
    part = corner_panel()
    c = D["corner"]
    t, r, m3 = c["travel"], FIXED["mount_r"], FIXED["m3"]
    yc = c["mount_y"] - FIXED["panel_y"][0] + t / 2
    assert sum(k.name == "C" for k in part.cuts) == 1
    part.cuts = [k for k in part.cuts if k.name != "C"]
    part.add(zslot_cut("C", yc - (r + t / 2 + m3 / 2), yc + (r + t / 2 + m3 / 2), 0.0, m3, kind="mount_slot",
                       info={"use": "upper/lower M3, travel 20"}))
    return part


def build_all():
    return {"P2_TopLoop": top_loop(), "P1_BottomLadder": bottom_ladder(), "P3_SidePanel": side_panel(),
            "P4_CornerPanel": corner_panel_revE(), "P5_Cradle": cradle()}


# ------------------------------------------------------------------ checks specific to the new outline
def outline_checks(shape):
    margins = []
    for sx, sz in product((1, -1), repeat=2):
        face, nrm = corner_panel_face(sx, sz)
        for k in range(21):
            p = face.interpolate(k / 20, normalized=True)
            ray = LineString([(p.x, p.y), (p.x + nrm[0] * 80, p.y + nrm[1] * 80)])
            hit = ray.intersection(shape.exterior)
            margins.append(p.distance(hit) if not hit.is_empty else -1)
    z0, z1 = FIXED["side_z"]
    L = D["side"]["half_len"]
    o = E["outline"]
    scallop_half = math.sqrt(o["scallop_r"] ** 2 - (o["scallop_cz"] - o["h"] / 2) ** 2) + o["blend_r"]
    covered = all(box(x0, z0, x1, z1).within(shape) for x0, x1 in ((scallop_half, L), (-L, -scallop_half)))
    return {"corner_face_overhang_min_mm": round(min(margins), 2), "corner_face_overhang_max_mm": round(max(margins), 2),
            "side_panel_covered": covered, "side_panel_uncovered_at_scallop_abs_x_below_mm": round(scallop_half, 1),
            "outline_min_radius_mm": o["blend_r"], "corner_radius_mm": o["corner_r"],
            "footprint": (o["w"], o["h"]), "area_mm2": round(shape.area, 0)}


def window_checks(part):
    """Distance from every window to every hole edge (>= 12 web) and to the outline (rim)."""
    wins = [c for c in part.cuts if c.kind == "window"]
    holes = [c for c in part.cuts if c.kind in ("hole", "ballast_slot")]
    web = min(w.poly.distance(h.poly) for w in wins for h in holes)
    rim = min(w.poly.distance(part.outline.exterior) for w in wins)
    return {"min_web_window_to_hole_mm": round(web, 2), "min_rim_mm": round(rim, 2)}


def vent_check(part):
    fx0, fx1 = FIXED["foam_x"]; fz = FIXED["foam_z"]
    foam = unary_union([box(fx0, -fz, fx1, fz), box(-fx1, -fz, -fx0, fz)])
    return {c.name: round(c.poly.difference(foam).area) for c in part.cuts
            if c.kind == "window" and c.poly.intersects(foam)}


def main():
    parts = build_all()
    shape, _, _ = outline()
    revc = json.loads((ROOT / "revC_frame_sketch" / "metrics.json").read_text())
    revd = json.loads((ROOT / "revD_frame_sketch" / "metrics.json").read_text())
    corr = corridor_checks()
    for s, tag in ((1, "S"), (-1, "P")):   # recompute against the Rev E outline (corridor_checks uses Rev D's)
        corr[f"plate_in_vertical_corridor_{tag}_mm2"] = round(
            shape.intersection(circle(0, s * FIXED["vertical_thruster"]["axis_z"], FIXED["corridor_r"])).area, 1)
    report = {"date": DATE, "params": {"revD": D, "revE": E}, "outline": outline_checks(shape),
              "corridors": corr, "vent_top_loop_mm2_outside_foam": vent_check(parts["P2_TopLoop"]), "parts": {}}
    for name, part in parts.items():
        path = OUT / "dxf" / f"{name}_RevE.dxf"
        write_dxf(part, path)
        holes = hole_edge_check(part)
        entry = {"area_mm2": round(part.area, 0), "mass_kg": round(part.mass, 3),
                 "outline_area_mm2": round(part.outline.area, 0),
                 "open_pct": round(100 * (1 - part.area / part.outline.area), 1),
                 "cutouts": len([c for c in part.cuts if c.kind != "hole"]),
                 "holes": len([c for c in part.cuts if c.kind == "hole"]),
                 "thin_regions_under_web": min_web_check(part, D["web"]),
                 "hole_edge_fail": [h for h in holes if not h["ok"]],
                 "hole_edge_min": min([h["edge_dist"] for h in holes] + [999]),
                 "dxf": dxf_roundtrip(part, path),
                 "notes": {k: v for k, v in part.notes.items() if k != "web_mask"},
                 "cut_list": [{"name": c.name, "kind": c.kind, **{k: (round(v, 2) if isinstance(v, float) else v)
                                                                  for k, v in c.info.items()}} for c in part.cuts]}
        if name in ("P1_BottomLadder", "P2_TopLoop"):
            entry["windows"] = window_checks(part)
        report["parts"][name] = entry
    rc, rdm = revc["part_masses_kg"], {r["part"]: r["revD_each_kg"] for r in revd["mass_table"]}
    masses = {
        "P1_BottomLadder": (parts["P1_BottomLadder"].mass, rdm["P1_BottomPlate"], rc["P1_BottomPlate"], 1),
        "P2_TopLoop": (parts["P2_TopLoop"].mass, rdm["P2_TopPlate"], rc["P2_TopPlate"], 1),
        "P3_SidePanel": (parts["P3_SidePanel"].mass, rdm["P3_SidePanel"], rc["P3_SidePanel_Starboard"], 2),
        "P4_CornerPanel": (parts["P4_CornerPanel"].mass, rdm["P4_CornerPanel"], rc["P4_CornerPanel_FS"], 4),
        "P5_Cradle": (parts["P5_Cradle"].mass, rdm["P5_Cradle"], rc["P5_Cradle_Fore"], 2),
        "P9_Skid": (rc["P9_Skid_Starboard"], rc["P9_Skid_Starboard"], rc["P9_Skid_Starboard"], 2),
    }
    table, te, td, tc = [], 0.0, 0.0, 0.0
    for n, (me, md, mc, q) in masses.items():
        table.append({"part": n, "qty": q, "revE_each_kg": round(me, 3), "revD_each_kg": round(md, 3),
                      "revC_each_kg": round(mc, 3), "delta_vs_D_total_kg": round((me - md) * q, 3)})
        te += me * q; td += md * q; tc += mc * q
    report["mass_table"] = table
    report["frame_hdpe_kg"] = {"revE": round(te, 2), "revD": round(td, 2), "revC": round(tc, 2), "revB": revc["revB"]["hdpe_kg"]}
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2, default=str))
    shutil.copy(ROOT / "revC_frame_sketch" / "drawings" / "P5_Cradle.dxf", OUT / "dxf" / "P5_Cradle_RevC_unchanged.dxf")
    summary = {k: {kk: vv for kk, vv in v.items() if kk in ("mass_kg", "open_pct", "thin_regions_under_web",
                                                           "hole_edge_fail", "hole_edge_min", "windows", "dxf")}
               for k, v in report["parts"].items()}
    print(json.dumps({"parts": summary, "outline": report["outline"], "vent": report["vent_top_loop_mm2_outside_foam"],
                      "corridor": {k: v for k, v in corr.items() if "plate_in" in k},
                      "totals": report["frame_hdpe_kg"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
