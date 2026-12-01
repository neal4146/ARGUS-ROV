"""ARGUS V1 Rev D frame SKETCH: 2D design of the rounded, latticed frame.

Pure 2D (shapely + ezdxf). Produces 1:1 DXFs, a metrics/check report and the geometry
the sheet script draws. Not a 3D model, not a fabrication release.

Fixed interfaces are taken from build_v1.py (Rev B) and build_revC_frame_sketch.py (Rev C):
tube positions/holes, thruster mounts (4xM3 on D19 + D6.6 centre), corner-panel geometry,
cradle joint holes, foam/handle/tether/ballast/skid holes. The ONE joint change in Rev D is
the side-panel centre pilot (X 0) -> two pilots at X +/-50, which frees the plate edge for
the vertical-thruster corridor scallop.

Coordinates: X forward, Y up, Z starboard (world, mm). Plates are drawn in the XZ plane
(X right, Z up on the sheet). Side panel in XY (panel-local Y, 0 at the panel bottom edge).
Run with Deliverables/ARGUS_3D_CAD/.venv python.  Outputs: v1/cad/revD_frame_sketch/
"""
from pathlib import Path
from itertools import product
import json
import math
import shutil
import sys

import numpy as np
import ezdxf
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
import shapely

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revD_frame_sketch"
(OUT / "dxf").mkdir(parents=True, exist_ok=True)

T = 12.7                     # HDPE 1/2 in
RHO = 955.0                  # kg/m3
DATE = "2026-11-22"

# ------------------------------------------------------------------ fixed interfaces (Rev B/C)
FIXED = {
    "side_center_z": 123.65,               # side panel mid-thickness (panel Z 117.3..130)
    "side_z": (117.3, 130.0),
    "corner_plate_holes": ((166.12, 89.90), (144.90, 111.12)),
    "corner_center": (160.0, 105.0),       # corner panel outer-face centre, 50 wide at 45 deg
    "corner_width": 50.0,
    "cradle_x": 90.0, "cradle_joint_z": 90.0, "cradle_half_width": 105.0,
    "joint_d": 4.8, "m6": 6.6, "m3": 3.4, "mount_r": 9.5, "pilot_d": 3.2, "pilot_depth": 24.0,
    "tubes": {"4in": (187.0, 114.3, 117.0, 169.25), "3in": (67.0, 88.9, 92.0, 165.4)},  # y, od, hole, +/-x
    "vertical_thruster": {"foot": (0.0, 150.0, 130.0), "axis_z": 179.0, "duct_r": 48.3,
                          "duct_y": (102.75, 190.77)},
    "corner_thruster_axis": ((194.6, 132.7, 139.6), (-0.70711, 0.0, 0.70711)),  # FS; mirror others
    "corridor_r": 60.0, "corridor_ext": 100.0,
    "foam_x": (30.0, 148.0), "foam_z": 115.0, "foam_bolt": (120.0, 80.0),
    "handle_bolt_z": 65.0, "tether_bolt": (-172.0, 40.0),
    "ballast_slot": (55.0, 85.0), "ballast_strip": (82.0, 70.0, 100.0),  # |x|<=82 solid, z 70..100
    "skid_hole": (70.0, 105.0, 5.5),
    "panel_y": (12.7, 252.7),
}

# ------------------------------------------------------------------ Rev D design parameters
D = {
    "outline": {"a": 190.0, "b": 135.0, "n": 5.0},   # super-ellipse |x/a|^n + |z/b|^n = 1
    "rim": 15.0,                                       # solid rim inside the outline (>= web_load)
    "bite_fillet": 10.0,                               # corridor scallop blends into the outline
    "web": 12.0,                                       # minimum web anywhere
    "web_load": 15.0,                                  # thruster load-path members
    "win_r": 8.0,                                      # window corner fillet
    "side_joint_x": (50.0, 95.0),                      # NEW: was (0, 100); 95 keeps 8 mm round the pilot beside the R15 corner
    "top": {"slot_w": 20.0, "slot_rows": (0.0, 32.0, 64.0, 96.0), "center_rib_half": 20.0,
            "min_piece": 30.0},
    "corner": {"mount_y": 132.7, "travel": 20.0, "pilot_offset": 15.0},   # slotted mount, team decision 2026-11-20
    "bottom": {"pitches": (56.0, 60.0, 64.0, 68.0, 72.0, 76.0, 80.0), "min_cells": 7,
               "end_slot_w": 22.0, "end_slot_x": (128.0, 162.0), "min_piece": 30.0},
    "side": {"half_len": 120.0, "rail": 34.0, "end_post": 15.0, "post_half": 24.0,
             "mid_rail": 20.0, "corner_r": 15.0, "win_r": 12.0},
}


# ------------------------------------------------------------------ 2D helpers
def superellipse(a, b, n, npts=720):
    t = np.linspace(0, 2 * math.pi, npts, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    x = a * np.sign(c) * np.abs(c) ** (2 / n)
    z = b * np.sign(s) * np.abs(s) ** (2 / n)
    return Polygon(np.c_[x, z])


def circle(cx, cz, r):
    return Point(cx, cz).buffer(r, quad_segs=48)


def opening(poly, r):
    """Round the convex corners of `poly` (material side) with radius r."""
    return poly.buffer(-r, quad_segs=32).buffer(r, quad_segs=32)


def closing(poly, r):
    """Round the concave corners of `poly` with radius r."""
    return poly.buffer(r, quad_segs=32).buffer(-r, quad_segs=32)


def _simplify_ring(coords, tol=1e-6):
    """Drop repeated / collinear vertices of a closed ring (list of (x,y), first != last)."""
    pts = [tuple(p) for p in coords]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        if math.dist(p0, p1) < 1e-9:
            continue
        cross = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])
        if abs(cross) < tol * max(1.0, math.dist(p0, p1) * math.dist(p1, p2)):
            continue
        out.append(p1)
    return out


def fillet_polygon(verts, r_convex, r_concave=None, seg=12):
    """Fillet every corner of a simple polygon. Returns (bulge_vertices, dense_points, min_r_used).

    bulge_vertices: [(x, y, bulge), ...] for a closed LWPOLYLINE (lines + exact arcs).
    Corners whose adjacent edges are too short get a reduced radius (reported).
    Convex corner = corner of the *window* polygon that is convex (material is concave there).
    """
    if r_concave is None:
        r_concave = r_convex
    pts = _simplify_ring(verts)
    # force counter-clockwise
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                for i in range(len(pts)))
    if area2 < 0:
        pts = pts[::-1]
    n = len(pts)
    # tangent lengths per corner (cap by half of each adjacent edge, shared with the neighbour)
    rad, tang = [], []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1 = (p0[0] - p1[0], p0[1] - p1[1]); v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        cosang = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))
        ang = math.acos(cosang)                       # interior angle
        cross = v1[0] * v2[1] - v1[1] * v2[0]
        convex = cross < 0                             # CCW ring: left turn => convex corner
        r = r_convex if convex else r_concave
        tl = r / math.tan(ang / 2) if ang > 1e-6 else 0.0
        rad.append([r, ang, convex]); tang.append(tl)
    # shrink radii where two fillets would overlap on one edge
    for _ in range(4):
        for i in range(n):
            j = (i + 1) % n
            edge = math.dist(pts[i], pts[j])
            if tang[i] + tang[j] > edge + 1e-9:
                k = edge / (tang[i] + tang[j])
                for m in (i, j):
                    tang[m] *= k
                    rad[m][0] *= k
    min_r = min(r[0] for r in rad)
    bulge_vertices, dense = [], []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        r, ang, convex = rad[i]
        tl = tang[i]
        u1 = ((p0[0] - p1[0]), (p0[1] - p1[1])); l1 = math.hypot(*u1); u1 = (u1[0] / l1, u1[1] / l1)
        u2 = ((p2[0] - p1[0]), (p2[1] - p1[1])); l2 = math.hypot(*u2); u2 = (u2[0] / l2, u2[1] / l2)
        t1 = (p1[0] + u1[0] * tl, p1[1] + u1[1] * tl)
        t2 = (p1[0] + u2[0] * tl, p1[1] + u2[1] * tl)
        if r < 1e-6:
            bulge_vertices.append((p1[0], p1[1], 0.0)); dense.append(p1); continue
        turn = math.pi - ang                            # arc sweep
        bulge = math.tan(turn / 4) * (1 if convex else -1)
        bulge_vertices.append((t1[0], t1[1], bulge))
        bulge_vertices.append((t2[0], t2[1], 0.0))
        # dense arc: centre along the bisector
        bis = (u1[0] + u2[0], u1[1] + u2[1]); lb = math.hypot(*bis); bis = (bis[0] / lb, bis[1] / lb)
        dc = r / math.sin(ang / 2)
        c = (p1[0] + bis[0] * dc, p1[1] + bis[1] * dc)
        a1 = math.atan2(t1[1] - c[1], t1[0] - c[0]); a2 = math.atan2(t2[1] - c[1], t2[0] - c[0])
        da = a2 - a1
        if convex:
            while da < 0: da += 2 * math.pi
        else:
            while da > 0: da -= 2 * math.pi
        for k in range(seg + 1):
            a = a1 + da * k / seg
            dense.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    # merge coincident vertices (a fillet pair that consumes a whole edge, e.g. a stadium end)
    def merged(seq):
        out = []
        for v in seq:
            v = (round(v[0], 6), round(v[1], 6)) + tuple(v[2:])
            if out and abs(out[-1][0] - v[0]) < 1e-5 and abs(out[-1][1] - v[1]) < 1e-5:
                if len(v) == 3 and v[2] != 0.0:
                    out[-1] = v
                continue
            out.append(v)
        if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-5 and abs(out[0][1] - out[-1][1]) < 1e-5:
            if len(out[0]) == 3 and out[0][2] == 0.0:
                out[0] = out[-1]
            out.pop()
        return out
    return merged(bulge_vertices), merged(dense), min_r


class Cut:
    """One cutout: shapely polygon + DXF representation."""
    def __init__(self, name, poly, dxf, kind, info=None):
        self.name, self.poly, self.dxf, self.kind, self.info = name, poly, dxf, kind, info or {}


def rounded_cut(name, verts, r, kind, r_concave=None, info=None):
    bv, dense, rmin = fillet_polygon(verts, r, r_concave)
    poly = Polygon(dense)
    assert poly.is_valid, name
    i = dict(info or {}); i["fillet_min"] = round(rmin, 2)
    return Cut(name, poly, ("lwpoly", bv), kind, i)


def hole_cut(name, cx, cz, d, kind="hole", info=None):
    return Cut(name, circle(cx, cz, d / 2), ("circle", (cx, cz, d / 2)), kind,
               {"x": cx, "z": cz, "d": d, **(info or {})})


def slot_cut(name, x0, x1, zc, w, kind="slot", info=None):
    x0, x1 = min(x0, x1), max(x0, x1)
    verts = [(x0, zc - w / 2), (x1, zc - w / 2), (x1, zc + w / 2), (x0, zc + w / 2)]
    return rounded_cut(name, verts, w / 2, kind, info={"x0": x0, "x1": x1, "z": zc, "w": w, **(info or {})})


def diamond_cut(name, cx, cz, h, r, info=None):
    verts = [(cx + h, cz), (cx, cz + h), (cx - h, cz), (cx, cz - h)]
    return rounded_cut(name, verts, r, "diamond", info={"x": cx, "z": cz, "h": h, **(info or {})})


class Part:
    def __init__(self, name, outline, outline_dxf, frame="XZ"):
        self.name, self.outline, self.outline_dxf, self.frame = name, outline, outline_dxf, frame
        self.cuts = []
        self.notes = {}

    def add(self, *cuts):
        self.cuts.extend(cuts)

    @property
    def material(self):
        return self.outline.difference(unary_union([c.poly for c in self.cuts])) if self.cuts else self.outline

    @property
    def area(self):
        return self.material.area

    @property
    def mass(self):
        return self.area * T * RHO / 1e9


# ------------------------------------------------------------------ plate outline
def plate_outline():
    o = D["outline"]
    se = superellipse(o["a"], o["b"], o["n"])
    vt = FIXED["vertical_thruster"]
    bites = [circle(0, s * vt["axis_z"], FIXED["corridor_r"]) for s in (1, -1)]
    shape = se.difference(unary_union(bites))
    shape = opening(shape, D["bite_fillet"])          # R10 at the scallop corners
    return se, shape


def outline_dxf_points(shape, step=1.5):
    ring = shape.exterior
    n = max(200, int(ring.length / step))
    return [ring.interpolate(i / n, normalized=True).coords[0] for i in range(n)]


def corner_panel_face(sx, sz):
    """Outer face segment of a corner panel (world XZ) and its inner-face corners."""
    cx, cz = FIXED["corner_center"]
    d = (0.70711 * sx, -0.70711 * sz)                 # along the panel
    nrm = (0.70711 * sx, 0.70711 * sz)               # outward normal
    hw = FIXED["corner_width"] / 2
    p0 = (sx * cx - d[0] * hw, sz * cz - d[1] * hw)
    p1 = (sx * cx + d[0] * hw, sz * cz + d[1] * hw)
    return LineString([p0, p1]), nrm


def plate_joint_holes():
    holes = []
    for x in D["side_joint_x"]:
        for sx, sz in product((1, -1), repeat=2):
            holes.append((sx * x, sz * FIXED["side_center_z"], "side"))
    for x, z in FIXED["corner_plate_holes"]:
        for sx, sz in product((1, -1), repeat=2):
            holes.append((sx * x, sz * z, "corner"))
    for sx, sz in product((1, -1), repeat=2):
        holes.append((sx * FIXED["cradle_x"], sz * FIXED["cradle_joint_z"], "cradle"))
    return holes


def keepout_r(d):
    """Solid radius around a fastener hole: the larger of 2 x dia (edge distance) and web past the hole."""
    return max(2 * d, d / 2 + D["web"])


def boss(cx, cz, d):
    return circle(cx, cz, keepout_r(d))


# ------------------------------------------------------------------ top plate
def top_plate():
    se, shape = plate_outline()
    part = Part("P2_TopPlate", shape, ("spline", outline_dxf_points(shape)))
    jd, m6 = FIXED["joint_d"], FIXED["m6"]
    holes = [(x, z, jd, f"joint_{k}") for x, z, k in plate_joint_holes()]
    fx, fz = FIXED["foam_bolt"]
    holes += [(sx * fx, sz * fz, m6, "foam_bolt") for sx, sz in product((1, -1), repeat=2)]
    holes += [(0.0, s * FIXED["handle_bolt_z"], m6, "handle_bolt") for s in (1, -1)]
    tx, tz = FIXED["tether_bolt"]
    holes += [(tx, s * tz, m6, "tether_bolt") for s in (1, -1)]
    for i, (x, z, d, k) in enumerate(holes):
        part.add(hole_cut(f"H{i + 1}", x, z, d, info={"use": k}))
    keep = unary_union([boss(x, z, d) for x, z, d, _ in holes])
    part.notes["bosses"] = [(x, z, 2 * d) for x, z, d, _ in holes]
    # slot rows
    tp = D["top"]; w = tp["slot_w"]; web = D["web"]
    interior = shape.buffer(-D["rim"], quad_segs=32)
    blocked = keep
    rows = sorted({s * z for z in tp["slot_rows"] for s in (1, -1)})
    k = 0
    for zc in rows:
        for sx in (1, -1):
            band = box(min(sx * tp["center_rib_half"], sx * 400), zc - w / 2,
                       max(sx * tp["center_rib_half"], sx * 400), zc + w / 2)
            for xa, xb in slot_pieces(band, interior.difference(blocked), zc, w, tp["min_piece"]):
                k += 1
                part.add(slot_cut(f"S{k}", xa, xb, zc, w))
    return part


def slot_pieces(band, allowed, c, w, min_len, axis="x"):
    """Longest full-width runs of `band` (centre c, width w) inside `allowed`; returns [(a, b), ...]."""
    region = band.intersection(allowed)
    pieces = [region] if region.geom_type == "Polygon" else list(getattr(region, "geoms", []))
    out = []
    for piece in pieces:
        if piece.is_empty:
            continue
        b = piece.bounds
        lo, hi = (b[0], b[2]) if axis == "x" else (b[1], b[3])
        ts = np.linspace(lo, hi, int((hi - lo) / 0.5) + 2)
        ok = []
        for tv in ts:
            seg = LineString([(tv, c - w / 2), (tv, c + w / 2)]) if axis == "x" else                   LineString([(c - w / 2, tv), (c + w / 2, tv)])
            ok.append(seg.within(piece.buffer(1e-6)))
        runs, cur = [], None
        for idx, flag in enumerate(ok):
            if flag and cur is None:
                cur = idx
            if (not flag or idx == len(ok) - 1) and cur is not None:
                end = idx if flag else idx - 1
                runs.append((ts[cur], ts[end]))
                cur = None
        for a, bnd in runs:
            if bnd - a >= min_len:
                out.append((round(float(a), 1), round(float(bnd), 1)))
    return out


def zslot_cut(name, zc0, zc1, xc, w, kind="slot", info=None):
    z0, z1 = min(zc0, zc1), max(zc0, zc1)
    verts = [(xc - w / 2, z0), (xc + w / 2, z0), (xc + w / 2, z1), (xc - w / 2, z1)]
    return rounded_cut(name, verts, w / 2, kind, info={"x": xc, "z0": z0, "z1": z1, "w": w, "axis": "z", **(info or {})})


# ------------------------------------------------------------------ bottom plate
def bottom_plate():
    se, shape = plate_outline()
    part = Part("P1_BottomPlate", shape, ("spline", outline_dxf_points(shape)))
    jd, m6 = FIXED["joint_d"], FIXED["m6"]
    holes = [(x, z, jd, f"joint_{k}") for x, z, k in plate_joint_holes()]
    kx, kz, kd = FIXED["skid_hole"]
    holes += [(sx * kx, sz * kz, kd, "skid") for sx, sz in product((1, -1), repeat=2)]
    for i, (x, z, d, k) in enumerate(holes):
        part.add(hole_cut(f"H{i + 1}", x, z, d, info={"use": k}))
    sl_x, sl_z = FIXED["ballast_slot"]
    for s in (1, -1):
        part.add(slot_cut(f"BS{'1' if s > 0 else '2'}", -sl_x, sl_x, s * sl_z, m6, kind="ballast_slot"))
    strip_x, z0, z1 = FIXED["ballast_strip"]
    strips = unary_union([box(-strip_x, z0, strip_x, 400), box(-strip_x, -400, strip_x, -z0)])
    web, r = D["web"], D["win_r"]
    keep = unary_union([boss(x, z, d) for x, z, d, _ in holes] + [strips.buffer(web, quad_segs=16)]
                       + [c.poly.buffer(web, quad_segs=16) for c in part.cuts if c.kind == "ballast_slot"])
    part.notes["bosses"] = [(x, z, 2 * d) for x, z, d, _ in holes]
    part.notes["strips"] = (strip_x, z0)
    interior = shape.buffer(-D["rim"], quad_segs=32)
    bt = D["bottom"]; ws = bt["end_slot_w"]
    k = 0
    for xc in sorted({s * x for x in bt["end_slot_x"] for s in (1, -1)}):
        band = box(xc - ws / 2, -400, xc + ws / 2, 400)
        for za, zb in slot_pieces(band, interior.difference(keep), xc, ws, bt["min_piece"], axis="z"):
            k += 1
            part.add(zslot_cut(f"S{k}", za, zb, xc, ws))
    keep = unary_union([keep] + [c.poly.buffer(web, quad_segs=16) for c in part.cuts if c.kind == "slot"])
    allowed = interior.difference(keep)
    best = None
    trials = []
    for p in D["bottom"]["pitches"]:
        h = (p - web * math.sqrt(2)) / 2
        for ox, oz in ((0.0, 0.0), (p / 2, 0.0), (0.0, p / 2)):   # mirror-symmetric placements only
            cells = []
            for i, j in product(range(-5, 6), range(-5, 6)):
                for off in (0.0, p / 2):
                    cx, cz = i * p + off + ox, j * p + off + oz
                    if abs(cx) > 200 or abs(cz) > 140:
                        continue
                    cell = diamond_cut("", cx, cz, h, r)
                    if cell.poly.within(allowed):
                        cells.append((cx, cz))
            open_area = len(cells) * diamond_cut("", 0, 0, h, r).poly.area
            trials.append({"pitch": p, "offset": (ox, oz), "cells": len(cells), "open_mm2": round(open_area)})
            if len(cells) >= D["bottom"]["min_cells"] and (best is None or open_area > best[0]):
                best = (open_area, p, h, (ox, oz), cells)
    _, p, h, (ox, oz), cells = best
    part.notes["lattice_trials"] = trials
    cells.sort(key=lambda c: (-c[1], c[0]))
    for k, (cx, cz) in enumerate(cells):
        part.add(diamond_cut(f"D{k + 1}", cx, cz, h, r))
    part.notes["lattice"] = {"pitch": p, "offset": (ox, oz), "half_diag": round(h, 2), "across_corners": round(2 * h, 1),
                             "side": round(h * math.sqrt(2), 1), "web": web, "fillet": r, "count": len(cells)}
    return part


# ------------------------------------------------------------------ side panel (local: X, Y 0..240)
def side_panel():
    """Rounded-corner square, 34 rails, 15 end posts, 48 centre post, 20 mid-rail: four identical windows."""
    s = D["side"]
    L, H = s["half_len"], FIXED["panel_y"][1] - FIXED["panel_y"][0]
    bv, dense, _ = fillet_polygon([(-L, 0), (L, 0), (L, H), (-L, H)], s["corner_r"])
    outline = Polygon(dense)
    part = Part("P3_SidePanel", outline, ("lwpoly", bv), frame="XY")
    my = 150.0 - FIXED["panel_y"][0]            # vertical T200 mount, local Y 137.3
    part.add(hole_cut("M0", 0.0, my, FIXED["m6"], info={"use": "T200 centre"}))
    rr = FIXED["mount_r"]
    for k, (dx, dy) in enumerate(((rr, 0), (-rr, 0), (0, rr), (0, -rr))):
        part.add(hole_cut(f"M{k + 1}", dx, my + dy, FIXED["m3"], info={"use": "T200 M3"}))
    rail, post, endp, mid = s["rail"], s["post_half"], s["end_post"], s["mid_rail"]
    bays = [(rail, H / 2 - mid / 2), (H / 2 + mid / 2, H - rail)]
    k = 0
    for y0, y1 in bays[::-1]:
        for sx in (-1, 1):
            x0, x1 = sorted((sx * post, sx * (L - endp)))
            k += 1
            part.add(rounded_cut(f"W{k}", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], s["win_r"], "window",
                                 info={"x0": x0, "x1": x1, "y0": y0, "y1": y1}))
    part.notes["pilots"] = [(sx * x, "bottom/top") for x in D["side_joint_x"] for sx in (1, -1)]
    part.notes["window"] = {"w": L - endp - post, "h": bays[0][1] - bays[0][0], "r": s["win_r"]}
    return part


# ------------------------------------------------------------------ corner panel (local: X along the panel, Y 0..240)
def corner_panel():
    """50 x 240 bar at 45 deg in each corner; T200 bolts to its outer face. Rev D adopts the Nov 20 team decision:
    slotted mount, M6 centre anywhere from Y 132.7 to 152.7 (20 mm travel), 44 x 64 pad kept solid."""
    c = D["corner"]
    W, H = FIXED["corner_width"], FIXED["panel_y"][1] - FIXED["panel_y"][0]
    outline = box(-W / 2, 0, W / 2, H)
    part = Part("P4_CornerPanel", outline, ("lwpoly", [(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, H, 0), (-W / 2, H, 0)]), frame="XY")
    y0 = c["mount_y"] - FIXED["panel_y"][0]            # 120.0 local = world 132.7 (bottom of travel)
    t, r = c["travel"], FIXED["mount_r"]
    m6, m3 = FIXED["m6"], FIXED["m3"]
    yc = y0 + t / 2
    # centre slot covers the M6 and the upper/lower M3 over the whole travel; side slots the fore/aft M3
    part.add(zslot_cut("C", yc - (r + t / 2 + m6 / 2), yc + (r + t / 2 + m6 / 2), 0.0, m6, kind="mount_slot",
                       info={"use": "M6 centre + upper/lower M3, travel 20"}))
    for sx in (1, -1):
        part.add(zslot_cut(f"S{'F' if sx > 0 else 'A'}", yc - (t / 2 + m3 / 2), yc + (t / 2 + m3 / 2), sx * r, m3, kind="mount_slot",
                           info={"use": "fore/aft M3, travel 20"}))
    part.notes["pilots"] = [(sx * c["pilot_offset"], "bottom/top") for sx in (1, -1)]
    part.notes["pad"] = (44.0, 44.0 + t, yc)
    part.notes["web_mask"] = box(-22, yc - (22 + t / 2), 22, yc + (22 + t / 2))   # vendor bolt pattern, not a web
    part.notes["travel"] = (c["mount_y"], c["mount_y"] + t)
    return part


# ------------------------------------------------------------------ cradle (unchanged from Rev C, regenerated in 2D for the sheet)
def cradle():
    hw, H = FIXED["cradle_half_width"], FIXED["panel_y"][1] - FIXED["panel_y"][0]
    y0 = FIXED["panel_y"][0]
    outline = box(-hw, 0, hw, H)
    part = Part("P5_Cradle", outline, ("lwpoly", [(-hw, 0, 0), (hw, 0, 0), (hw, H, 0), (-hw, H, 0)]), frame="ZY")
    rail, ring, r = 32.0, 12.0, 8.0
    for name, (y, od, hole, _) in FIXED["tubes"].items():
        part.add(hole_cut(f"T_{name}", 0.0, y - y0, hole, info={"use": f"{name} tube"}))
    rings = unary_union([circle(0, y - y0, hole / 2 + ring) for y, od, hole, _ in FIXED["tubes"].values()])
    for s in (1, -1):
        notch = box(min(0, s * (hw + 20)), rail, max(0, s * (hw + 20)), H - rail).difference(rings)
        notch = closing(opening(notch, r), r)
        notch = notch.intersection(box(-hw - 1, -1, hw + 1, H + 1))
        pts = list(notch.exterior.coords)
        part.add(Cut(f"N{'S' if s > 0 else 'P'}", notch, ("poly_dense", pts), "notch"))
    part.notes["pilots"] = [(s * FIXED["cradle_joint_z"], "bottom/top") for s in (1, -1)]
    return part


# ------------------------------------------------------------------ checks
def min_web_check(part, w):
    """Regions of material thinner than w (morphological opening). Returns list of (area, centroid)."""
    m = part.material
    r = w / 2 - 0.05
    thin = m.difference(m.buffer(-r, quad_segs=24).buffer(r + 0.02, quad_segs=24))
    if part.notes.get("web_mask") is not None:
        thin = thin.difference(part.notes["web_mask"])
    out = []
    geoms = [thin] if thin.geom_type == "Polygon" else list(getattr(thin, "geoms", []))
    fasteners = [(c.info["x"], c.info["z"], c.info["d"]) for c in part.cuts if c.kind == "hole" and c.info["d"] <= 20]
    for g in geoms:
        if g.area <= 10.0:          # opening leaves (1-pi/4) r^2 = 7.7 mm2 slivers at sharp convex corners
            continue
        c = g.centroid
        # ligaments beside fastener holes are governed by the 2 x dia edge-distance rule, not the web rule
        if any(math.dist((c.x, c.y), (x, z)) <= keepout_r(d) + 3 for x, z, d in fasteners):
            continue
        out.append((round(g.area, 1), round(c.x, 1), round(c.y, 1)))
    return sorted(out, reverse=True)


def hole_edge_check(part):
    """Centre-to-edge distance for every round hole, against 2 x diameter."""
    res = []
    others = unary_union([c.poly for c in part.cuts if c.kind != "hole"])
    mat_no_holes = part.outline.difference(others) if not others.is_empty else part.outline
    for c in part.cuts:
        if c.kind != "hole" or c.info["d"] > 20:
            continue
        p = Point(c.info["x"], c.info["z"])
        d = mat_no_holes.boundary.distance(p)
        res.append({"hole": c.name, "use": c.info.get("use"), "d": c.info["d"], "edge_dist": round(d, 2),
                    "req": 2 * c.info["d"], "ok": d >= 2 * c.info["d"] - 1e-6})
    return res


def vent_check(part):
    """Top plate: every window must reach outside the foam footprint (|x| 30..148, |z|<=115)."""
    fx0, fx1 = FIXED["foam_x"]; fz = FIXED["foam_z"]
    foam = unary_union([box(sx * fx0, -fz, sx * fx1, fz) for sx in (1, -1)])
    for s in (1, -1):
        pass
    res = []
    for c in part.cuts:
        if c.kind in ("hole",):
            continue
        outside = c.poly.difference(foam).area
        under = c.poly.intersection(foam).area
        res.append({"cut": c.name, "under_foam_mm2": round(under, 0), "outside_mm2": round(outside, 0),
                    "vents": outside > 20 or under < 1})
    return res


def outline_checks(se, shape):
    """Corner-panel coverage margin, side-panel coverage, min radius of curvature."""
    out = {}
    margins = []
    for sx, sz in product((1, -1), repeat=2):
        face, nrm = corner_panel_face(sx, sz)
        for k in range(21):
            p = face.interpolate(k / 20, normalized=True)
            # how far beyond the panel face does the plate extend along the normal?
            ray = LineString([(p.x, p.y), (p.x + nrm[0] * 60, p.y + nrm[1] * 60)])
            hit = ray.intersection(shape.exterior)
            dist = p.distance(hit) if not hit.is_empty else -1
            margins.append(dist)
    out["corner_face_overhang_min_mm"] = round(min(margins), 2)
    out["corner_face_overhang_max_mm"] = round(max(margins), 2)
    z0, z1 = FIXED["side_z"]
    sp = box(-D["side"]["half_len"], z0, D["side"]["half_len"], z1)
    out["side_panel_covered"] = sp.within(se)
    # curvature of the super-ellipse
    o = D["outline"]; a, b, n = o["a"], o["b"], o["n"]
    t = np.linspace(1e-3, math.pi / 2 - 1e-3, 4000)
    c, s = np.cos(t), np.sin(t)
    x = a * c ** (2 / n); z = b * s ** (2 / n)
    dx = np.gradient(x, t); dz = np.gradient(z, t); ddx = np.gradient(dx, t); ddz = np.gradient(dz, t)
    kappa = np.abs(dx * ddz - dz * ddx) / (dx ** 2 + dz ** 2) ** 1.5
    out["outline_min_radius_mm"] = round(float(1 / kappa.max()), 1)
    out["bite_corner_fillet_mm"] = D["bite_fillet"]
    out["footprint"] = (2 * a, 2 * b)
    out["area_mm2"] = round(shape.area, 0)
    out["octagon_area_mm2"] = 370 * 260 - 2 * 50 * 50
    return out


def corridor_checks():
    """3D distance checks of Rev D parts against thruster corridors / bodies (simple analytic)."""
    res = {}
    # vertical thrusters vs plates: plate edge inside the R60 corridor?
    se, shape = plate_outline()
    vt = FIXED["vertical_thruster"]
    for s in (1, -1):
        corr = circle(0, s * vt["axis_z"], FIXED["corridor_r"])
        res[f"plate_in_vertical_corridor_{'S' if s > 0 else 'P'}_mm2"] = round(shape.intersection(corr).area, 1)
    # vertical duct body vs side panel outer face
    res["vertical_duct_to_side_panel_face_mm"] = round(vt["axis_z"] - vt["duct_r"] - FIXED["side_z"][1], 2)
    # corner thruster corridor vs side panel (worst point: panel end, mid height, outer face)
    (ax, ay, az), (dx, dy, dz) = FIXED["corner_thruster_axis"]
    L = D["side"]["half_len"]
    worst = 1e9
    for X in np.linspace(L - 20, L, 41):
        for Z in np.linspace(FIXED["side_z"][0], FIXED["side_z"][1], 7):
            for Y in np.linspace(FIXED["panel_y"][0], FIXED["panel_y"][1], 49):
                v = (X - ax, Y - ay, Z - az)
                along = v[0] * dx + v[1] * dy + v[2] * dz
                perp = math.sqrt(max(0.0, v[0] ** 2 + v[1] ** 2 + v[2] ** 2 - along ** 2))
                if -47.25 - FIXED["corridor_ext"] <= along <= 40.77 + FIXED["corridor_ext"]:
                    worst = min(worst, perp)
    res["corner_corridor_to_side_panel_min_radial_mm"] = round(worst, 1)
    res["corner_corridor_radius_mm"] = FIXED["corridor_r"]
    # plates vs corner thruster ducts: separated in Y
    res["corner_duct_y_range"] = (round(132.7 - 48.3, 1), round(132.7 + 48.3, 1))
    res["plates_y_ranges"] = ((0, 12.7), (252.7, 265.4))
    return res


# ------------------------------------------------------------------ DXF
def write_dxf(part, path):
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.layers.add("OUTLINE", color=7)
    doc.layers.add("CUTOUTS", color=3)
    doc.layers.add("HOLES", color=1)
    msp = doc.modelspace()
    kind, data = part.outline_dxf
    if kind == "spline":
        # control-point B-spline interpolated through the sampled outline (start point repeated to close it);
        # control-point splines import in SolidWorks and in CadQuery, fit-point-only splines do not everywhere
        from ezdxf.math import global_bspline_interpolation
        pts = [(x, y, 0) for x, y in data] + [(data[0][0], data[0][1], 0)]
        bs = global_bspline_interpolation(pts, degree=3)
        sp = msp.add_spline(dxfattribs={"layer": "OUTLINE"})
        sp.apply_construction_tool(bs)
    elif kind == "lwpoly":
        msp.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in data], format="xyseb", close=True,
                           dxfattribs={"layer": "OUTLINE"})
    for c in part.cuts:
        k, d = c.dxf
        layer = "HOLES" if c.kind == "hole" else "CUTOUTS"
        if k == "circle":
            msp.add_circle((d[0], d[1]), d[2], dxfattribs={"layer": layer})
        elif k == "lwpoly":
            msp.add_lwpolyline([(x, y, 0, 0, b) for x, y, b in d], format="xyseb", close=True,
                               dxfattribs={"layer": layer})
        elif k == "poly_dense":
            msp.add_lwpolyline([(x, y) for x, y in d], close=True, dxfattribs={"layer": layer})
    doc.saveas(path)


def dxf_roundtrip(part, path):
    """Re-read the DXF, rebuild the material polygon from it and compare areas."""
    from ezdxf.path import make_path
    doc = ezdxf.readfile(path)
    polys = {"OUTLINE": [], "CUTOUTS": [], "HOLES": []}
    for e in doc.modelspace():
        pts = [(v.x, v.y) for v in make_path(e).flattening(0.05)]
        if len(pts) >= 3:
            polys[e.dxf.layer].append(Polygon(pts).buffer(0))
    outline = unary_union(polys["OUTLINE"])
    cuts = unary_union(polys["CUTOUTS"] + polys["HOLES"])
    mat = outline.difference(cuts)
    dev = max(part.outline.exterior.distance(Point(p)) for p in outline.exterior.coords[::3])
    return {"entities": sum(len(v) for v in polys.values()), "dxf_area_mm2": round(mat.area, 1),
            "model_area_mm2": round(part.area, 1), "area_diff_pct": round(100 * (mat.area / part.area - 1), 3),
            "outline_max_deviation_mm": round(dev, 3)}


# ------------------------------------------------------------------ main
def build_all():
    return {"P2_TopPlate": top_plate(), "P1_BottomPlate": bottom_plate(),
            "P3_SidePanel": side_panel(), "P4_CornerPanel": corner_panel(), "P5_Cradle": cradle()}


def main():
    parts = build_all()
    se, shape = plate_outline()
    revc = json.loads((ROOT / "revC_frame_sketch" / "metrics.json").read_text())
    report = {"date": DATE, "params": D, "outline": outline_checks(se, shape), "corridors": corridor_checks(),
              "parts": {}}
    for name, part in parts.items():
        path = OUT / "dxf" / f"{name}_RevD.dxf"
        write_dxf(part, path)
        thin = min_web_check(part, D["web"])
        holes = hole_edge_check(part)
        entry = {"area_mm2": round(part.area, 0), "mass_kg": round(part.mass, 3),
                 "outline_area_mm2": round(part.outline.area, 0),
                 "open_pct": round(100 * (1 - part.area / part.outline.area), 1),
                 "cutouts": len([c for c in part.cuts if c.kind != "hole"]),
                 "holes": len([c for c in part.cuts if c.kind == "hole"]),
                 "thin_regions_under_web": thin,
                 "hole_edge_fail": [h for h in holes if not h["ok"]],
                 "hole_edge_min": min([h["edge_dist"] for h in holes] + [999]),
                 "fillet_min": min([c.info.get("fillet_min", 99) for c in part.cuts if c.kind != "hole"] + [99]),
                 "dxf": dxf_roundtrip(part, path),
                 "notes": {k: v for k, v in part.notes.items() if k != "web_mask"}}
        if name == "P2_TopPlate":
            entry["vent"] = vent_check(part)
            entry["vent_fail"] = [v for v in entry["vent"] if not v["vents"]]
        entry["cut_list"] = [{"name": c.name, "kind": c.kind, **{k: (round(v, 2) if isinstance(v, float) else v)
                                                                 for k, v in c.info.items()}} for c in part.cuts]
        report["parts"][name] = entry
    # Rev C masses & unchanged parts
    rc = revc["part_masses_kg"]
    masses = {
        "P1_BottomPlate": (parts["P1_BottomPlate"].mass, rc["P1_BottomPlate"], 1),
        "P2_TopPlate": (parts["P2_TopPlate"].mass, rc["P2_TopPlate"], 1),
        "P3_SidePanel": (parts["P3_SidePanel"].mass, rc["P3_SidePanel_Starboard"], 2),
        "P5_Cradle": (parts["P5_Cradle"].mass, rc["P5_Cradle_Fore"], 2),
        "P4_CornerPanel": (parts["P4_CornerPanel"].mass, rc["P4_CornerPanel_FS"], 4),
        "P9_Skid": (rc["P9_Skid_Starboard"], rc["P9_Skid_Starboard"], 2),
    }
    table = []
    tot_d = tot_c = 0.0
    for n, (md, mc, q) in masses.items():
        table.append({"part": n, "qty": q, "revD_each_kg": round(md, 3), "revC_each_kg": round(mc, 3),
                      "delta_total_kg": round((md - mc) * q, 3)})
        tot_d += md * q; tot_c += mc * q
    report["mass_table"] = table
    report["frame_hdpe_kg"] = {"revD": round(tot_d, 2), "revC": round(tot_c, 2), "revB": revc["revB"]["hdpe_kg"]}
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2, default=str))
    # unchanged parts: copy the existing Rev B/C DXFs for completeness (read-only copies)
    shutil.copy(ROOT / "revC_frame_sketch" / "drawings" / "P5_Cradle.dxf", OUT / "dxf" / "P5_Cradle_RevC_unchanged.dxf")
    shutil.copy(ROOT / "out" / "P4_CornerPanel.dxf", OUT / "dxf" / "P4_CornerPanel_RevB_unchanged.dxf")
    summary = {k: {kk: vv for kk, vv in v.items() if kk in ("mass_kg", "open_pct", "cutouts", "thin_regions_under_web",
                                                           "hole_edge_fail", "hole_edge_min", "fillet_min", "dxf", "vent_fail")}
               for k, v in report["parts"].items()}
    print(json.dumps({"outline": report["outline"], "corridors": report["corridors"], "parts": summary,
                      "mass": report["mass_table"], "totals": report["frame_hdpe_kg"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
