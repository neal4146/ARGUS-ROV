"""Rev E fit audit + hand strength checks.

Does every plate hole land on a pilot in the middle of its mating panel? Does every pilot stay inside solid
material? Does every mating edge sit on solid plate? Do the thrusters fit at both ends of the corner-thruster slot
travel, can the tubes slide out, do the foam, handle, skids and ballast sit where they should? Plus simple hand
checks of the thruster mounts and the screws. Writes revE_cage_sketch/fit_check.json.

Run with Deliverables/ARGUS_3D_CAD/.venv python after build_revE_cage_sketch.py. Ends with os._exit (CadQuery
segfaults on interpreter exit here).
"""
import json
import math
import os
import sys
from itertools import product

import cadquery as cq
from shapely.geometry import box, Polygon
from shapely.ops import unary_union

import build_v1 as base
import build_revD_frame_sketch as rd
import build_revE_cage_sketch as re_
import build_revE_3d as r3

OUT = re_.OUT
F, D, T = rd.FIXED, rd.D, rd.T
H = F["panel_y"][1] - F["panel_y"][0]                     # 240, panel height between the plates
PD, PDEPTH = F["pilot_d"], F["pilot_depth"]               # D3.2 x 24 edge pilots
SCREW_L = 31.75                                           # #8 x 1-1/4 in
PULLOUT_N = 400.0                                         # conservative pull-out, #8 in HDPE edge, ~19 mm engagement
YIELD, CREEP = 22.0, 7.0                                  # MPa, HDPE short-term yield / long-term allowable
PROOF_N = 120.0                                           # thruster proof load (T200 max ~50 N)


def ok(cond):
    return "PASS" if cond else "CHECK"


def corner_mid(sx, sz):
    """Mid-thickness centre and unit direction along a corner panel, in the plate plane."""
    face, nrm = rd.corner_panel_face(sx, sz)
    (x0, z0), (x1, z1) = face.coords
    L = math.hypot(x1 - x0, z1 - z0)
    return ((x0 + x1) / 2 - nrm[0] * T / 2, (z0 + z1) / 2 - nrm[1] * T / 2), ((x1 - x0) / L, (z1 - z0) / L), nrm


def expected_joints():
    """Where the pilots of the mating panels are, seen in the plate plane: {use: [(x, z), ...]}."""
    side = [(sx * x, sz * F["side_center_z"]) for x in D["side_joint_x"] for sx, sz in product((1, -1), repeat=2)]
    cradle = [(sx * F["cradle_x"], sz * F["cradle_joint_z"]) for sx, sz in product((1, -1), repeat=2)]
    corner = []
    for sx, sz in product((1, -1), repeat=2):
        (cx, cz), d, _ = corner_mid(sx, sz)
        corner += [(cx + k * D["corner"]["pilot_offset"] * d[0], cz + k * D["corner"]["pilot_offset"] * d[1]) for k in (1, -1)]
    return {"joint_side": side, "joint_cradle": cradle, "joint_corner": corner}


def footprints():
    """Plate-plane footprint of each mating panel's edge (what bears on the plate)."""
    L = D["side"]["half_len"]
    z0, z1 = F["side_z"]
    out = {"P3 side panels": [box(-L, z0, L, z1), box(-L, -z1, L, -z0)],
           "P5 cradles": [box(s * F["cradle_x"] - T / 2, -F["cradle_half_width"], s * F["cradle_x"] + T / 2,
                              F["cradle_half_width"]) for s in (1, -1)],
           "P4 corner panels": []}
    for sx, sz in product((1, -1), repeat=2):
        face, nrm = rd.corner_panel_face(sx, sz)
        (x0, y0), (x1, y1) = face.coords
        out["P4 corner panels"].append(Polygon([(x0, y0), (x1, y1), (x1 - nrm[0] * T, y1 - nrm[1] * T),
                                                (x0 - nrm[0] * T, y0 - nrm[1] * T)]))
    return out


def pilot_check(part, xs):
    """Edge pilots (D3.2 x 24 from the bottom and top edges) inside the mating part's solid, with wall to spare."""
    walls = []
    m = part.material
    from shapely.ops import unary_union
    cuts = unary_union([c.poly for c in part.cuts if c.kind != "hole"]) if part.cuts else None
    for x in xs:
        for y0, y1, ye in ((0, PDEPTH, 0), (H - PDEPTH, H, H)):
            r = box(x - PD / 2, y0, x + PD / 2, y1)
            inside = r.buffer(-0.01).within(m)
            # in-plane wall: from the pilot to any window, and to the outline except the edge it is drilled from
            other_edges = part.outline.exterior.difference(box(x - 25, ye - 0.5, x + 25, ye + 0.5))
            d = r.distance(other_edges)
            if cuts is not None and not cuts.is_empty:
                d = min(d, r.distance(cuts))
            walls.append((inside, round(d, 2)))
    return {"all_inside_solid": all(w[0] for w in walls), "min_in_plane_wall_mm": min(w[1] for w in walls),
            "wall_across_thickness_mm": round((T - PD) / 2, 2)}


def solid_distance(a, b):
    return a.distance(b) if hasattr(a, "distance") else None


def main():
    parts = re_.build_all()
    res = {"joints": {}, "pilots": {}, "bearing": {}, "thrusters": {}, "tubes": {}, "foam_handle_skids_ballast": {},
           "strength_hand": {}, "summary": []}

    # ---- 1. every plate joint hole sits on a pilot at the mid-thickness of its mating panel (both plates)
    exp = expected_joints()
    for key in ("P2_TopLoop", "P1_BottomLadder"):
        holes = [c for c in parts[key].cuts if c.kind == "hole" and c.info["use"] in exp]
        worst, unmatched = 0.0, 0
        for use, pts in exp.items():
            hs = [(c.info["x"], c.info["z"]) for c in holes if c.info["use"] == use]
            for px, pz in pts:
                d = min(math.hypot(px - hx, pz - hz) for hx, hz in hs) if hs else 99
                worst = max(worst, d)
                unmatched += d > 0.05
        res["joints"][key] = {"holes": len(holes), "pilots_expected": sum(len(v) for v in exp.values()),
                              "max_offset_hole_to_pilot_mm": round(worst, 3), "unmatched": unmatched}
    res["joints"]["screw"] = {"screw": "#8 x 1-1/4 in (31.75)", "through_plate_mm": T,
                              "engagement_mm": round(SCREW_L - T, 2), "pilot_depth_mm": PDEPTH,
                              "spare_depth_mm": round(PDEPTH - (SCREW_L - T), 2)}

    # ---- 2. pilots inside solid material of the mating parts
    res["pilots"]["P3 side panel"] = pilot_check(parts["P3_SidePanel"], [s * x for x in D["side_joint_x"] for s in (1, -1)])
    res["pilots"]["P4 corner panel"] = pilot_check(parts["P4_CornerPanel"], [s * D["corner"]["pilot_offset"] for s in (1, -1)])
    res["pilots"]["P5 cradle"] = pilot_check(parts["P5_Cradle"], [s * F["cradle_joint_z"] for s in (1, -1)])

    # ---- 3. mating edges bear on solid plate
    fps = footprints()
    def solid_no_holes(part):
        return part.outline.difference(unary_union([c.poly for c in part.cuts if c.kind != "hole"]))
    for key in ("P2_TopLoop", "P1_BottomLadder"):
        m = solid_no_holes(parts[key])
        res["bearing"][key] = {n: round(min(100 * fp.intersection(m).area / fp.area for fp in fl), 1) for n, fl in fps.items()}

    # ---- 3D bodies
    frame = r3.frame_solids(parts, "P1_BottomLadder", "P2_TopLoop")
    refs = r3.reference_bodies()
    thr = refs["thrusters"]
    corner_names = [n for n in thr if n[:2] in ("M1", "M2", "M3", "M4")]
    travel = D["corner"]["travel"]
    thr_top = {n: (s.translate(cq.Vector(0, travel, 0)) if n in corner_names else s) for n, s in thr.items()}
    tubes, foam, handle, ballast = refs["tubes"], refs["foam"], refs["handle"]["h"], refs["ballast"]

    def clashes(group_a, group_b, tol=1.0):
        out = []
        for an, a in group_a.items():
            for bn, b in group_b.items():
                v = a.intersect(b).Volume()
                if v > tol:
                    out.append((an, bn, round(v, 1)))
        return out

    # ---- 4. thrusters at the bottom and the top of the corner-mount slot travel
    mount = {"M1_FP": "P4FP", "M2_FS": "P4FS", "M3_RP": "P4RP", "M4_RS": "P4RS", "M5_VP": "P3p", "M6_VS": "P3s"}
    for label, tset in (("bottom_of_travel_Y132.7", thr), ("top_of_travel_Y152.7", thr_top)):
        cl = clashes(tset, {**frame, **tubes, **foam, "handle": handle, **ballast})
        gaps = {}
        for n, s in tset.items():
            others = {k: v for k, v in frame.items() if k != mount[n]}
            g = min(s.distance(v) for v in list(others.values()) + list(tubes.values()))
            gaps[n] = round(g, 1)
        res["thrusters"][label] = {"clashes": cl, "min_gap_to_frame_or_tubes_mm": gaps}
    p4 = parts["P4_CornerPanel"].notes
    res["thrusters"]["corner_mount_slot_travel_world_Y"] = p4["travel"]
    res["thrusters"]["vertical_mount_world_Y"] = 150.0
    # vertical-thruster flow corridors (D120, 100 mm past each duct end) vs plates, foam, handle
    vt = F["vertical_thruster"]
    y0c, y1c = vt["duct_y"][0] - F["corridor_ext"], vt["duct_y"][1] + F["corridor_ext"]
    corr = {f"corridor_{'S' if s > 0 else 'P'}": cq.Solid.makeCylinder(F["corridor_r"], y1c - y0c,
            cq.Vector(0, y0c, s * vt["axis_z"]), cq.Vector(0, 1, 0)) for s in (1, -1)}
    vc = clashes(corr, {**{k: v for k, v in frame.items() if not k.startswith("P3")}, **foam, "handle": handle})
    res["thrusters"]["vertical_corridor_clashes"] = [c for c in vc if c[2] > 50]
    res["thrusters"]["vertical_corridor_tangent_to_scallops_mm3"] = [c for c in vc if c[2] <= 50]
    res["thrusters"]["vertical_corridor_note"] = ("the side panel each vertical T200 bolts to runs alongside the duct, "
                                                  "parallel to the flow (0.7 mm gap, as Rev B/C/D); plates: scallop "
                                                  "R60 = corridor R60, so they touch it and do not cross it")
    res["thrusters"]["vertical_corridor_gap_to_foam_mm"] = round(min(c.distance(f) for c in corr.values() for f in foam.values()), 1)
    m3d = json.loads((OUT / "metrics.json").read_text())["corridors"]
    res["thrusters"]["corner_corridor_to_side_panel_radial_mm"] = m3d["corner_corridor_to_side_panel_min_radial_mm"]
    res["thrusters"]["vertical_duct_to_side_panel_face_mm"] = m3d["vertical_duct_to_side_panel_face_mm"]

    # ---- 5. tubes: clearance in the cradles and sliding out the front or the back
    res["tubes"]["radial_clearance_mm"] = {n: round((hole - od) / 2, 2) for n, (y, od, hole, _) in F["tubes"].items()}
    for n, (y, od, hole, xe) in F["tubes"].items():
        out = {}
        for d, lab in ((1, "slide_out_forward"), (-1, "slide_out_aft")):
            x_from = -xe if d > 0 else xe
            ln = 2 * xe + 450                            # the tube moved 450 mm along its axis
            sweep = cq.Solid.makeCylinder(od / 2, ln, cq.Vector(x_from, y, 0), cq.Vector(d, 0, 0))
            blockers = clashes({n: sweep}, {**frame, **thr, **foam, "handle": handle, **ballast})
            blockers_top = clashes({n: sweep}, {k: v for k, v in thr_top.items() if k in corner_names})
            out[lab] = {"clear": not blockers and not blockers_top, "blocked_by": blockers + blockers_top}
        res["tubes"][n] = out

    # ---- 6. foam, handle, skids, ballast
    top_m, bot_m = solid_no_holes(parts["P2_TopLoop"]), solid_no_holes(parts["P1_BottomLadder"])
    hb = handle.BoundingBox()
    hfp = box(hb.xmin, hb.zmin, hb.xmax, hb.zmax)
    fx0, fx1 = F["foam_x"]
    foam_fp = box(fx0, -F["foam_z"], fx1, F["foam_z"])
    skid_fp = box(-115, 96, 115, 114)
    fh = res["foam_handle_skids_ballast"]
    fh["handle_footprint_XZ"] = [round(v, 1) for v in (hb.xmin, hb.xmax, hb.zmin, hb.zmax)]
    fh["handle_footprint_on_solid_pct"] = round(100 * hfp.intersection(top_m).area / hfp.area, 1)
    fh["foam_footprint_on_solid_pct"] = round(100 * foam_fp.intersection(top_m).area / foam_fp.area, 1)
    fh["foam_bolts_inside_foam"] = all(foam_fp.contains(box(x - 3.3, z - 3.3, x + 3.3, z + 3.3))
                                       for x, z in [(F["foam_bolt"][0], s * F["foam_bolt"][1]) for s in (1, -1)])
    fh["skid_footprint_on_solid_pct"] = round(100 * skid_fp.intersection(bot_m).area / skid_fp.area, 1)
    fh["ballast_clashes"] = clashes(ballast, {**frame, **tubes})
    bb = list(ballast.values())[0].BoundingBox()
    fh["ballast_bar_box"] = [round(v, 1) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]
    fh["handle_foam_clashes"] = clashes({"handle": handle}, foam)
    m3 = json.loads((OUT / "metrics_3d.json").read_text())
    fh["nut_envelope_clashes"] = m3["nut_envelope_clashes"]
    fh["frame_clashes_3d"] = m3["clashes_over_1mm3"]

    # ---- 7. hand strength checks (thruster mounts, screws)
    (ax_, ay_, az_), _ = F["corner_thruster_axis"]
    face, nrm = rd.corner_panel_face(1, 1)
    (fx, fz) = face.coords[0]
    lever = abs((ax_ - fx) * nrm[0] + (az_ - fz) * nrm[1])            # axis to the panel's outer face
    Tq = PROOF_N * lever                                             # N mm, twists the 50 x 12.7 bar
    b_, t_ = F["corner_width"], T
    alpha = 1 / 3 * (1 - 0.63 * t_ / b_)                             # rectangular torsion constant (Roark)
    tau = (Tq / 2) / (alpha * b_ * t_ ** 2)                          # half the torque to each end
    sig_inplane = (PROOF_N * H / 4) / (t_ * b_ ** 2 / 6)             # in-plane bending, load at mid-span
    shear_per_screw = (Tq / 2) / (2 * D["corner"]["pilot_offset"])   # torque couple on the 2 screws at each end
    res["strength_hand"]["corner_panel_at_120N_proof"] = {
        "lever_mm": round(lever, 1), "torsion_shear_MPa": round(tau, 2), "inplane_bending_MPa": round(sig_inplane, 2),
        "screw_shear_N": round(shear_per_screw, 1), "screw_pull_N": round(PROOF_N / 2 / 2, 1),
        "verdict": ok(max(tau * 2, sig_inplane) < CREEP and shear_per_screw < PULLOUT_N)}
    lv = vt["axis_z"] - F["side_z"][1]                               # vertical axis 49 mm outboard of the panel
    Mv = PROOF_N * lv
    post = 2 * D["side"]["post_half"]
    sig_post = (Mv / 2) / (post * T ** 2 / 6)
    res["strength_hand"]["side_panel_post_at_120N_proof"] = {
        "lever_mm": round(lv, 1), "post_bending_MPa": round(sig_post, 2),
        "screw_pull_N": round(PROOF_N / 4 + Mv / H / 4, 1),
        "verdict": ok(sig_post < CREEP and PROOF_N / 4 + Mv / H / 4 < PULLOUT_N)}
    res["strength_hand"]["allowables"] = {"HDPE_yield_MPa": YIELD, "HDPE_long_term_MPa": CREEP,
                                          "screw_pullout_N": PULLOUT_N, "proof_load_N": PROOF_N,
                                          "T200_max_thrust_N": "about 50 (16 V)"}

    # ---- summary lines
    s = res["summary"]
    j = res["joints"]
    s.append(f"holes vs pilots: {ok(all(j[k]['unmatched'] == 0 for k in ('P2_TopLoop', 'P1_BottomLadder')))} "
             f"(max offset {max(j[k]['max_offset_hole_to_pilot_mm'] for k in ('P2_TopLoop', 'P1_BottomLadder'))} mm, "
             f"{j['P2_TopLoop']['holes']} + {j['P1_BottomLadder']['holes']} joint holes)")
    s.append(f"screw depth: {ok(j['screw']['spare_depth_mm'] > 2)} ({j['screw']['engagement_mm']} mm in a "
             f"{PDEPTH:g} mm pilot, {j['screw']['spare_depth_mm']} spare)")
    s.append(f"pilots in solid: {ok(all(v['all_inside_solid'] for v in res['pilots'].values()))} "
             f"(min wall {min(v['min_in_plane_wall_mm'] for v in res['pilots'].values())} mm in-plane, "
             f"{res['pilots']['P3 side panel']['wall_across_thickness_mm']} across)")
    s.append("edge bearing on plate: " + "; ".join(f"{k}: " + ", ".join(f"{n} {v}%" for n, v in d.items())
                                                   for k, d in res["bearing"].items()))
    for lab in ("bottom_of_travel_Y132.7", "top_of_travel_Y152.7"):
        t_ = res["thrusters"][lab]
        s.append(f"thrusters {lab}: {ok(not t_['clashes'])} ({len(t_['clashes'])} clashes, "
                 f"min gap {min(t_['min_gap_to_frame_or_tubes_mm'].values())} mm)")
    s.append(f"vertical T200 flow corridors (D120): {ok(not res['thrusters']['vertical_corridor_clashes'])} "
             f"(plates just touch at the scallops, foam {res['thrusters']['vertical_corridor_gap_to_foam_mm']} mm away)")
    for n in F["tubes"]:
        s.append(f"tube {n} slide-out: fwd {res['tubes'][n]['slide_out_forward']['clear']}, "
                 f"aft {res['tubes'][n]['slide_out_aft']['clear']}")
    s.append(f"handle on the rib: {ok(fh['handle_footprint_on_solid_pct'] > 99)} ({fh['handle_footprint_on_solid_pct']}% on solid)")
    s.append(f"skids under the ladder: {ok(fh['skid_footprint_on_solid_pct'] > 99)} ({fh['skid_footprint_on_solid_pct']}% on solid)")
    s.append(f"ballast: {ok(not fh['ballast_clashes'])}; foam bolts inside foam: {ok(fh['foam_bolts_inside_foam'])}")
    s.append(f"corner mount at 120 N: {res['strength_hand']['corner_panel_at_120N_proof']['verdict']}; "
             f"side post at 120 N: {res['strength_hand']['side_panel_post_at_120N_proof']['verdict']}")
    (OUT / "fit_check.json").write_text(json.dumps(res, indent=2, default=str))
    print("\n".join(s))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
    sys.stdout.flush()
    os._exit(0)
