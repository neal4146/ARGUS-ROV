"""Give the Rev E (and Rev D) 2D parts their 12.7 mm thickness: CadQuery solids in world coordinates,
a STEP assembly, viewer JSON meshes and an interference check. Run with the Deliverables venv python.
Coordinates: X forward, Y up, Z starboard, mm."""
import base64
import json
import os
import sys
from pathlib import Path

import numpy as np
import cadquery as cq

import build_v1 as base
import build_revD_frame_sketch as rd
import build_revE_cage_sketch as re_

ROOT = Path(__file__).resolve().parent
OUT = re_.OUT
T = rd.T
Y0, Y1 = rd.FIXED["panel_y"]


def extrude(part_poly, plane, depth):
    """Extrude a shapely polygon (with holes) `depth` along the plane normal."""
    # drop near-collinear vertices (chord error <= 0.02 mm) so the STEP has fewer faceted faces
    part_poly = part_poly.simplify(0.02, preserve_topology=True)
    polys = [part_poly] if part_poly.geom_type == "Polygon" else list(part_poly.geoms)
    solids = []
    for poly in polys:
        wp = cq.Workplane(plane).polyline(list(poly.exterior.coords)[:-1]).close()
        for ring in poly.interiors:
            wp = wp.polyline(list(ring.coords)[:-1]).close()
        solids.append(wp.extrude(depth).val())
    s = solids[0]
    for o in solids[1:]:
        s = s.fuse(o)
    return s.clean()


def plate_plane(y_top):
    # local x = X, local y = Z, extrude goes -Y from y_top
    return cq.Plane(origin=(0, y_top, 0), xDir=(1, 0, 0), normal=(0, -1, 0))


def side_plane(side):
    z_in = side * rd.FIXED["side_z"][0]
    return cq.Plane(origin=(0, Y0, z_in), xDir=(side, 0, 0), normal=(0, 0, side))


def cradle_plane(side):
    x = side * rd.FIXED["cradle_x"]
    return cq.Plane(origin=(x + T / 2, Y0, 0), xDir=(0, 0, 1), normal=(-1, 0, 0))


def corner_plane(sx, sz):
    cx, cz = rd.FIXED["corner_center"]
    n = (0.70711 * sx, 0.0, 0.70711 * sz)
    d = (0.70711 * sx, 0.0, -0.70711 * sz)
    normal = (-n[0], 0.0, -n[2])
    x_dir = d
    ly = np.cross(normal, x_dir)
    if ly[1] < 0:
        x_dir = (-d[0], 0.0, -d[2])
    return cq.Plane(origin=(sx * cx, Y0, sz * cz), xDir=x_dir, normal=normal)


def frame_solids(parts, bottom_key, top_key):
    s = {}
    s["P1"] = extrude(parts[bottom_key].material, plate_plane(T), T)
    s["P2"] = extrude(parts[top_key].material, plate_plane(Y1 + T), T)
    for side, tag in ((1, "s"), (-1, "p")):
        s["P3" + tag] = extrude(parts["P3_SidePanel"].material, side_plane(side), T)
        s["P5" + ("f" if side > 0 else "a")] = extrude(parts["P5_Cradle"].material, cradle_plane(side), T)
    for sx, sz, tag in ((1, 1, "FS"), (1, -1, "FP"), (-1, 1, "RS"), (-1, -1, "RP")):
        s["P4" + tag] = extrude(parts["P4_CornerPanel"].material, corner_plane(sx, sz), T)
    import build_revC_frame_sketch as rc
    s["P9s"], s["P9p"] = rc.skid(1), rc.skid(-1)
    return s


def reference_bodies():
    import build_revC_frame_sketch as rc
    return {
        "tubes": {n: rc.tube(n) for n in rc.TUBES},
        "thrusters": {sp["name"]: base.t200(sp["foot"], sp["n"], sp["nose"]) for sp in base.P["thrusters"]},
        "foam": {f"f{s}": base.foam_block(s) for s in (1, -1)},
        "ballast": {f"b{s}": base.ballast_bar(s) for s in (1, -1)},
        "handle": {"h": base.handle()},
    }


def nut_envelopes(parts, top_key, bottom_key):
    """Washer + nut + bolt tail (D12 x 15) on the inside face of every through-bolt the frame carries:
    under the top loop for foam / handle / tether bolts, above the bottom ladder for the skid screws."""
    env = {}
    h = 14.9                          # stops 0.1 short of the plate face so face contact is not a clash
    for c in parts[top_key].cuts:
        if c.kind == "hole" and c.info.get("use") in ("foam_bolt", "handle_bolt", "tether_bolt"):
            x, z = c.info["x"], c.info["z"]
            env[f"{c.info['use']}_{x:+.0f}_{z:+.0f}"] = cq.Solid.makeCylinder(
                6.0, h, cq.Vector(x, Y1 - 0.1 - h, z), cq.Vector(0, 1, 0))
    for c in parts[bottom_key].cuts:
        if c.kind == "hole" and c.info.get("use") == "skid":
            x, z = c.info["x"], c.info["z"]
            env[f"skid_{x:+.0f}_{z:+.0f}"] = cq.Solid.makeCylinder(6.0, h, cq.Vector(x, T + 0.1, z), cq.Vector(0, 1, 0))
    return env


def pack(shapes, tol=0.15, ang=0.2):
    out = []
    for name, sh in shapes.items():
        verts, tris = sh.tessellate(tol, ang)
        p = np.array([(v.x, v.y, v.z) for v in verts], dtype=np.float32)
        i = np.array(tris, dtype=np.uint32).ravel()
        out.append({"name": name, "pos": base64.b64encode(p.tobytes()).decode(),
                    "idx": base64.b64encode(i.tobytes()).decode()})
    return {"parts": out}


def main():
    parts_e = re_.build_all()
    reve = frame_solids(parts_e, "P1_BottomLadder", "P2_TopLoop")
    revd = frame_solids(rd.build_all(), "P1_BottomPlate", "P2_TopPlate")
    refs = reference_bodies()
    for n, s in reve.items():
        assert s.isValid(), n
    # self-test: a 5 mm overlap must register as a clash, so an empty list below means something
    probe = reve["P1"].intersect(reve["P1"].translate(cq.Vector(0, 5, 0))).Volume()
    assert probe > 1000, f"clash self-test failed ({probe})"
    # interference: frame parts vs each other and vs tubes / thrusters / foam
    clashes = []
    names = list(reve)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = reve[a].intersect(reve[b]).Volume()
            if v > 1.0:
                clashes.append((a, b, round(v, 1)))
        for grp in ("tubes", "thrusters", "foam"):
            for rn, rs in refs[grp].items():
                v = reve[a].intersect(rs).Volume()
                if v > 1.0:
                    clashes.append((a, rn, round(v, 1)))
    # nuts / bolt tails vs frame parts and tubes (the 3D bodies do not include fasteners)
    nut_clashes = []
    for en, es in nut_envelopes(parts_e, "P2_TopLoop", "P1_BottomLadder").items():
        others = {**reve, **refs["tubes"], **refs["thrusters"], **refs["ballast"]}
        for on, os_ in others.items():
            v = es.intersect(os_).Volume()
            if v > 1.0:
                nut_clashes.append((en, on, round(v, 1)))
    # the rejected foam-bolt spot (90, 60): its nut envelope must hit the fore cradle (documents why it moved back)
    old = cq.Solid.makeCylinder(6.0, 14.9, cq.Vector(90, Y1 - 15.0, 60), cq.Vector(0, 1, 0))
    old_foam_bolt_vs_cradle = round(old.intersect(reve["P5f"]).Volume(), 1)
    vol = sum(s.Volume() for s in reve.values())
    asm = cq.Assembly(name="ARGUS_V1_RevE_Cage_Sketch")
    for n, s in reve.items():
        asm.add(s, name=n, color=cq.Color(0.20, 0.29, 0.34))
    for grp, col in (("tubes", (0.57, 0.86, 0.91)), ("thrusters", (0.15, 0.17, 0.19)), ("foam", (0.92, 0.79, 0.33))):
        for n, s in refs[grp].items():
            asm.add(s, name=f"REF_{grp}_{n}", color=cq.Color(*col))
    asm.save(str(OUT / "ARGUS_V1_RevE_Cage_Sketch.step"))
    frame_only = cq.Assembly(name="ARGUS_V1_RevE_Frame")
    for n, s in reve.items():
        frame_only.add(s, name=n, color=cq.Color(0.20, 0.29, 0.34))
    frame_only.save(str(OUT / "ARGUS_V1_RevE_Frame_Only.step"))
    (OUT / "viewer").mkdir(exist_ok=True)
    groups = {"reve_frame": reve, "revd_frame": revd, **refs}
    for g, shapes in groups.items():
        (OUT / "viewer" / f"{g}.json").write_text(json.dumps(pack(shapes), separators=(",", ":")))
    result = {"frame_hdpe_kg_3d": round(vol * rd.RHO / 1e9, 3), "clashes_over_1mm3": clashes,
              "clash_selftest_mm3": round(probe), "solids_valid": True,
              "nut_envelope_clashes": nut_clashes,
              "rejected_foam_bolt_90_60_nut_vs_cradle_mm3": old_foam_bolt_vs_cradle,
              "parts": {n: round(s.Volume() * rd.RHO / 1e9, 3) for n, s in reve.items()},
              "bbox": [round(v, 1) for v in (lambda bb: (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))(
                  cq.Compound.makeCompound(list(reve.values())).BoundingBox())]}
    (OUT / "metrics_3d.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=1))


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
