"""Simple BUILD drawings for the ARGUS V1 Rev E frame: one big view per page, chain dimensions that add up to
the overall size, letters + a table for holes, a few plain notes. Cover (parts, hardware, nesting on one
24 x 48 in sheet), P1 and P2 (shape page + holes page each), P3, P4, P5, P9, assembly, fit & strength summary.

Reads build_revE_cage_sketch geometry and revE_cage_sketch/{metrics,metrics_3d,fit_check,strength_fe}.json.
Output: revE_cage_sketch/ARGUS_V1_RevE_Build_Drawings.pdf and build/page_XX.png. Run with the Deliverables venv.
"""
from pathlib import Path
import json
import math
import os

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revE_cage_sketch"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".review_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle, Polygon as MplPoly
import numpy as np
from shapely import affinity
from shapely.geometry import box, LineString

import make_revE_sheets as MS            # helpers + loaded geometry/metrics (its main() is not run)
import build_revD_frame_sketch as b
import build_revE_cage_sketch as re_
from make_revD_sheets import INK, TEAL, GRAY, ORANGE, RED, FILL, BLUE, paragraph, draw_material, setup_ax, leader

M, M3, PARTS, E = MS.M, MS.M3, MS.PARTS, re_.E
F, D, T = b.FIXED, b.D, b.T
H = F["panel_y"][1] - F["panel_y"][0]
FIT = json.loads((OUT / "fit_check.json").read_text()) if (OUT / "fit_check.json").exists() else None
FE = json.loads((OUT / "strength_fe.json").read_text()) if (OUT / "strength_fe.json").exists() else None
BUILD = OUT / "build"
BUILD.mkdir(exist_ok=True)
GREEN = "#2e7d4f"
DATE = "2026-11-30"
DIM = 10.5


# ------------------------------------------------------------------ furniture
def page(title, info, n, total):
    fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
    fig.text(.035, .955, "ARGUS V1  /  REV E FRAME  /  BUILD DRAWINGS", fontsize=10, color=TEAL, weight="bold")
    fig.text(.035, .915, title, fontsize=22, weight="bold", color=INK)
    fig.text(.965, .93, info, fontsize=11, ha="right", va="center", color=INK,
             bbox=dict(boxstyle="round,pad=0.5", fc="#eef3f5", ec="#c9d6db"))
    fig.add_artist(plt.Line2D([.035, .965], [.895, .895], transform=fig.transFigure, color=TEAL, lw=1.2))
    fig.text(.035, .025, "All dimensions in mm.  HDPE 12.7 mm (1/2 in) sheet.  Sketch for the team's SolidWorks build; "
             "check every number against your parts before cutting.", fontsize=9, color=GRAY)
    fig.text(.965, .025, f"{DATE}   page {n} of {total}", fontsize=9, ha="right", color=GRAY)
    return fig


def notes(fig, x, y, head, lines, width=46, size=10.5, color=INK):
    fig.text(x, y, head, fontsize=12, weight="bold", color=TEAL)
    return paragraph(fig, x, y - .022, "\n".join(lines), width=width, size=size, color=color, spacing=1.45) - .02


def table(fig, x, y, rows, size=10, spacing=1.45):
    fig.text(x, y, "\n".join(rows), fontsize=size, va="top", family="DejaVu Sans Mono", linespacing=spacing)
    return y - len(rows) * size * spacing * 1.17 / 72 / 11.69


def hdim(ax, x0, x1, y, label, ext_from=None, size=DIM, below=True):
    """Single horizontal dimension at height y, extension lines from ext_from (y of the features)."""
    for x in (x0, x1):
        if ext_from is not None:
            ax.plot([x, x], [ext_from, y + (-3 if below else 3)], color=GRAY, lw=.5)
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", color=INK, lw=.8, shrinkA=0, shrinkB=0,
                                                      mutation_scale=8))
    ax.text((x0 + x1) / 2, y - 2 if below else y + 2, label, ha="center", va="top" if below else "bottom", fontsize=size)


def vdim(ax, y0, y1, x, label, ext_from=None, size=DIM, right=True):
    for y in (y0, y1):
        if ext_from is not None:
            ax.plot([ext_from, x + (3 if right else -3)], [y, y], color=GRAY, lw=.5)
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", color=INK, lw=.8, shrinkA=0, shrinkB=0,
                                                      mutation_scale=8))
    ax.text(x + (2 if right else -2), (y0 + y1) / 2, label, ha="left" if right else "right", va="center",
            rotation=90, fontsize=size)


def hidden_pilot(ax, x, y_edge, depth, d, up=True):
    """Edge pilot drawn as a dashed (hidden) rectangle from an edge."""
    y0, y1 = (y_edge, y_edge + depth) if up else (y_edge - depth, y_edge)
    ax.plot([x - d / 2, x - d / 2, x + d / 2, x + d / 2], [y0, y1, y1, y0] if up else [y1, y0, y0, y1],
            color=RED, lw=.9, ls=(0, (3, 2)))


def mass(key):
    return M["parts"][key]["mass_kg"]


# ------------------------------------------------------------------ pages
def page_cover(n, total):
    t = M["frame_hdpe_kg"]
    fig = page("What to make", f"Frame HDPE {t['revE']:.2f} kg  |  all parts 12.7 mm HDPE", n, total)
    rows = [f"{'part':<5}{'name':<15}{'qty':>4}  {'size (mm)':<18}{'kg each':>8}  DXF (1:1, mm)",
            f"{'P1':<5}{'Bottom ladder':<15}{1:>4}  {'380 x 270':<18}{mass('P1_BottomLadder'):>8.3f}  dxf/P1_BottomLadder_RevE.dxf",
            f"{'P2':<5}{'Top loop':<15}{1:>4}  {'380 x 270':<18}{mass('P2_TopLoop'):>8.3f}  dxf/P2_TopLoop_RevE.dxf",
            f"{'P3':<5}{'Side panel':<15}{2:>4}  {'240 x 240':<18}{mass('P3_SidePanel'):>8.3f}  dxf/P3_SidePanel_RevE.dxf",
            f"{'P4':<5}{'Corner panel':<15}{4:>4}  {'50 x 240':<18}{mass('P4_CornerPanel'):>8.3f}  dxf/P4_CornerPanel_RevE.dxf",
            f"{'P5':<5}{'Tube cradle':<15}{2:>4}  {'210 x 240':<18}{mass('P5_Cradle'):>8.3f}  dxf/P5_Cradle_RevE.dxf",
            f"{'P9':<5}{'Skid':<15}{2:>4}  {'230 x 18':<18}{0.049:>8.3f}  (simple bar, page 9)"]
    fig.text(.035, .86, "PARTS  (12 pieces, all HDPE 12.7 mm)", fontsize=12, weight="bold", color=TEAL)
    y = table(fig, .035, .835, rows, size=10.5)
    hw = [f"{'item':<34}{'qty':>4}  where",
          f"{'#8 x 1-1/4 in screw (plastic thread)':<34}{40:>4}  plates into panel edges (A, B, C holes)",
          f"{'M6 bolt + nut + 2 washers':<34}{4:>4}  foam blocks (D), large washer on the foam",
          f"{'M6 bolt + nut + 2 washers':<34}{2:>4}  handle (E)",
          f"{'M6 bolt + nut + 2 washers':<34}{2:>4}  tether strain relief (F)",
          f"{'M6 bolt + nut + 2 washers':<34}{2:>4}  ballast bars through the slots (S)",
          f"{'M5 bolt + nylon-insert nut':<34}{4:>4}  skids (G), nut on top of the ladder",
          f"{'M3 x 18 screw + M3 washer':<34}{24:>4}  T200s (4 each). NOT the supplied screws: see page 7",
          f"{'Tube stop: split collar or clamp':<34}{4:>4}  each tube, outboard of each cradle (page 8)"]
    fig.text(.035, y - .03, "HARDWARE  (lengths to suit; stainless)", fontsize=12, weight="bold", color=TEAL)
    y = table(fig, .035, y - .055, hw, size=10.5)
    notes(fig, .035, y - .03, "HOW THE PAGES WORK", [
        "Pages 2-5: each plate has a SHAPE page (outline + windows) and a HOLES page (lettered holes + table).",
        "Pages 6-9: one page per small part. Page 10: assembly + the joint detail. Page 11: fit and strength checks.",
        "Every part is symmetric about its centrelines. Chains of dimensions add up to the overall size, so you can "
        "sketch straight from them. The DXFs are the same geometry at 1:1."], width=95)
    # nesting on one sheet
    ax = fig.add_axes([.56, .30, .41, .55])
    ax.set_aspect("equal"); ax.axis("off")
    W, Hs = 1219.2, 609.6
    ax.add_patch(Rectangle((0, 0), W, Hs, fill=False, ec=INK, lw=1.2))
    gap, place = 12.0, []
    def put(key, x, y, rot=0):
        g = PARTS[key].material if key != "P9" else box(-115, -9, 115, 9).buffer(0)
        if key == "P9":
            g = LineString([(-106, 0), (106, 0)]).buffer(9, quad_segs=16)
        g = affinity.rotate(g, rot, origin=(0, 0))
        mnx, mny, _, _ = g.bounds
        g = affinity.translate(g, x - mnx, y - mny)
        place.append((key, g))
        return g.bounds
    x = 15
    for key in ("P1_BottomLadder", "P2_TopLoop"):
        bx = put(key, x, Hs - 15 - 270); x = bx[2] + gap
    bx = put("P5_Cradle", x, Hs - 15 - 240)
    x, ytop = 15, Hs - 15 - 270 - gap
    for key in ("P3_SidePanel", "P3_SidePanel", "P5_Cradle"):
        bx = put(key, x, ytop - 240); x = bx[2] + gap
    for _ in range(4):
        bx = put("P4_CornerPanel", x, ytop - 240); x = bx[2] + gap
    for _ in range(2):
        bx = put("P9", x, ytop - 230, rot=90); x = bx[2] + gap
    fits = all(g.bounds[0] >= 0 and g.bounds[2] <= W and g.bounds[1] >= 0 and g.bounds[3] <= Hs for _, g in place)
    lab = {"P1_BottomLadder": "P1", "P2_TopLoop": "P2", "P3_SidePanel": "P3", "P4_CornerPanel": "P4",
           "P5_Cradle": "P5", "P9": "P9"}
    for key, g in place:
        polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in polys:
            xs, ys = p.exterior.xy
            ax.fill(xs, ys, color=FILL, zorder=1); ax.plot(xs, ys, color=INK, lw=.6)
            for r in p.interiors:
                xs, ys = r.xy; ax.fill(xs, ys, color="white"); ax.plot(xs, ys, color=INK, lw=.4)
        c = g.centroid
        ax.text(c.x, c.y, lab[key], ha="center", va="center", fontsize=9, weight="bold", color=TEAL)
    ax.set_xlim(-20, W + 20); ax.set_ylim(-60, Hs + 20)
    used = max(g.bounds[2] for _, g in place)
    ax.text(0, -25, f"All 12 parts on ONE 24 x 48 in (610 x 1219) sheet, {gap:g} mm gaps: "
            f"{'FITS' if fits else 'DOES NOT FIT'} (uses {used:.0f} of 1219 mm).", fontsize=10, va="top")
    fig.text(.56, .865, "NESTING ON ONE SHEET", fontsize=12, weight="bold", color=TEAL)
    img = MS.load_render("iso_revE.png")
    if img is not None:
        a2 = fig.add_axes([.56, .06, .40, .22]); a2.imshow(img); a2.axis("off")
        a2.text(0, -0.02, "Assembled frame with tubes and T200s", transform=a2.transAxes, fontsize=9, color=GRAY, va="top")
    return fig


def plate_shape_page(key, n, total):
    part, m = PARTS[key], M["parts"][key]
    top = key == "P2_TopLoop"
    spec = E["top"] if top else E["bottom"]
    e0, e1, e2, e3 = spec["x"]; zi, zo = spec["z_inner"], spec["z_outer"]
    o = E["outline"]; a, bh, R = o["w"] / 2, o["h"] / 2, o["corner_r"]
    name = "P2  Top loop" if top else "P1  Bottom ladder"
    fig = page(f"{name}  -  1 / 2  SHAPE", f"QTY 1  |  HDPE 12.7  |  {m['mass_kg']:.3f} kg  |  dxf/{key}_RevE.dxf", n, total)
    ax = setup_ax(fig, [.02, .06, .68, .82], (-240, 240), (-232, 178))
    draw_material(ax, part, label=False)
    MS.centrelines(ax, (-205, 205), (-150, 150))
    for c in part.cuts:
        if c.kind == "window":
            ax.text(c.poly.centroid.x, c.poly.centroid.y + 16, c.name, ha="center", va="center", fontsize=11,
                    color=TEAL, weight="bold")
    edges = [-a, -e3, -e2, -e1, -e0, e0, e1, e2, e3, a]
    starts = [-(bh - R), -zo, -zo, -zi, -zi, -zi, -zi, -zo, -zo, -(bh - R)]
    MS.chain_h(ax, edges, -162, starts, size=DIM)
    MS.chain_h(ax, [-a, a], -194, [-165, -165], size=DIM)
    MS.chain_v(ax, [-bh, -zo, zo, bh], 208, [a - R, e3, e3, a - R], size=DIM)
    MS.chain_v(ax, [-bh, bh], 228, [211, 211], size=DIM)
    MS.inline_v(ax, e1 - 12, [-bh, -zi, zi, bh], size=DIM, side=1 if top else -1)
    leader(ax, f"R{R:g}  all 4 corners", (a - R + R * .7071, bh - R + R * .7071), (200, 160), size=10.5)
    leader(ax, "every window corner R15", (e3 - 4.4, zo - 4.4), (100, 163), size=10.5)
    leader(ax, f"scallop: circle R{o['scallop_r']:g}, centre {o['scallop_cz']:g} from the centre\n"
               f"({o['scallop_cz'] - bh:g} outside the edge, cuts {m['notes']['outline']['scallop_depth']:g} deep), "
               f"corners R{o['blend_r']:g}", (-30, 127.04), (-120, 160), size=10.5)
    x = .715
    y = notes(fig, x, .86, "HOW TO SKETCH IT  (SolidWorks)", [
        "Top Plane, origin = part centre.",
        f"1. Center Rectangle {o['w']:g} x {o['h']:g}. Sketch Fillet the 4 corners R{R:g}.",
        f"2. Circle R{o['scallop_r']:g} on the vertical centreline, {o['scallop_cz']:g} from the origin; same at "
        f"-{o['scallop_cz']:g}. Trim. Fillet the 4 sharp corners R{o['blend_r']:g}.",
        "3. Four Corner Rectangles from the table below (or the chains on the drawing). Sketch Fillet every window "
        "corner R15.",
        "4. Holes: next page.",
        "5. Extruded Boss 12.7 mm."], width=46)
    rows = [f"{'':<4}{'X from':>8}{'X to':>7}{'Z from':>8}{'Z to':>7}  size"]
    for c in part.cuts:
        if c.kind == "window":
            i = c.info
            rows.append(f"{c.name:<4}{i['x0']:>8g}{i['x1']:>7g}{i['z0']:>8g}{i['z1']:>7g}  {i['w']:g} x {i['h']:g}")
    fig.text(x, y, "WINDOWS  (all corners R15)", fontsize=12, weight="bold", color=TEAL)
    y = table(fig, x, y - .022, rows, size=10)
    notes(fig, x, y - .03, "WHAT IS SOLID", [
        f"Centre {'rib' if top else 'bar'} {2 * e0:g} wide{' (handle bolts)' if top else ''}. Bars at X +/-90 are "
        f"{e2 - e1:g} wide and sit on the two cradles.",
        f"Rim: {m['windows']['min_rim_mm']:.0f} mm or more all round ({a - e3:g} at the ends)." +
        ("" if top else " The band Z 70-100 stays solid for the ballast bars."),
        f"Front = +X (right on this page). Starboard = +Z (up on this page)."], width=46)
    return fig


HOLE_POS = {(50, 123.65): (42, 152), (95, 123.65): (102, 152), (144.9, 111.12): (165, 152), (166.12, 89.9): (212, 100),
            (90, 90): (90, 76), (120, 80): (121, 70), (0, 65): (0, 49), (70, 105): (70, 94), (-172, 40): (-205, 62)}


def plate_holes_page(key, n, total):
    part, m = PARTS[key], M["parts"][key]
    top = key == "P2_TopLoop"
    name = "P2  Top loop" if top else "P1  Bottom ladder"
    fig = page(f"{name}  -  2 / 2  HOLES", f"QTY 1  |  HDPE 12.7  |  positions from the part centre", n, total)
    ax = setup_ax(fig, [.02, .06, .66, .82], (-235, 235), (-225, 178))
    draw_material(ax, part, label=False, fill="#eef3f5", lw=.6)
    MS.centrelines(ax, (-205, 205), (-150, 150))
    q1 = {}
    for c in part.cuts:
        if c.kind == "hole":
            x, z, L = c.info["x"], c.info["z"], MS.LETTER[c.info["use"]]
            ax.add_patch(Circle((x, z), c.info["d"] / 2 + .6, fill=False, ec=INK, lw=1.4, zorder=5))
            ax.text(x + 4.5, z + 3.5, L, fontsize=10.5, color=TEAL, weight="bold", zorder=6)
            if (x >= 0 and z > 0) or (L == "F" and z > 0):
                q1.setdefault(L, []).append((x, z))
        elif c.kind == "ballast_slot":
            ax.text(-62, c.info["z"], "S", fontsize=10.5, color=TEAL, weight="bold", ha="right", va="center", zorder=6)
    for L, pts in q1.items():
        for x, z in pts:
            tx, tz = HOLE_POS[(round(x, 2), round(z, 2))]
            if abs(tx - x) + abs(tz - z) > 20:
                ax.plot([x, tx], [z, tz - 3 if tz > z else tz + 3], color=GRAY, lw=.5, zorder=4)
            ax.text(tx, tz, f"({x:g}, {z:g})", fontsize=9, color=INK, ha="center", va="center", zorder=7,
                    bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=.85))
    if not top:
        MS.inline_v  # (slot dims below, in the table)
        hdim(ax, -55, 55, 70, "110 between slot-end centres", size=9.5, below=False)
    ax.text(-233, -215, "(X, Z) is written next to one hole of each mirror set; the other three are mirror images "
            "about the centrelines.", fontsize=10, color=GRAY)
    x = .70
    fig.text(x, .86, "HOLE TABLE", fontsize=12, weight="bold", color=TEAL)
    y = table(fig, x, .838, MS.hole_rows(key), size=9.8)
    if not top:
        y = table(fig, x, y - .004, ["S  ballast slot     6.6 wide, slot-end centres", "                   X -55 and +55, Z ±85    2"], size=9.8)
    y = notes(fig, x, y - .03, "WHAT THE HOLES ARE FOR", [
        "A, B, C  D4.8: #8 x 1-1/4 screws into the edge pilots of the side panels (A), corner panels (B) and "
        "cradles (C). " + ("Screws go down into the panels." if top else "Screws go up into the panels."),
        ("D  foam bolts, E  handle, F  tether: D6.6 for M6, nut underneath." if top else
         "G  skids: D5.5 for M5, nut on top.  S  ballast bar bolts (M6) slide in the slots."),
        "A at Z ±123.65 = the middle of the side panel (11.35 in from the long edge).",
        "B = two screws per corner panel, 15 either side of (155.51, 100.51) along the 45 deg panel."], width=44)
    return fig


def page_side_panel(n, total):
    part = PARTS["P3_SidePanel"]; s = D["side"]
    L = s["half_len"]; rail, post, endp, mid = s["rail"], s["post_half"], s["end_post"], s["mid_rail"]
    fig = page("P3  Side panel  (port + starboard, identical)", f"QTY 2  |  HDPE 12.7  |  {mass('P3_SidePanel'):.3f} kg  |  "
               "dxf/P3_SidePanel_RevE.dxf", n, total)
    ax = setup_ax(fig, [.02, .06, .64, .82], (-190, 200), (-75, 300))
    draw_material(ax, part, label=False)
    ax.plot([0, 0], [-15, 255], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    for c in part.cuts:
        if c.kind == "window":
            ax.text(c.poly.centroid.x, c.poly.centroid.y, c.name, ha="center", va="center", fontsize=11, color=TEAL, weight="bold")
    xs = [-L, -(L - endp), -post, post, L - endp, L]
    MS.chain_h(ax, xs, -22, [s["corner_r"], rail, rail, rail, rail, s["corner_r"]], size=DIM)
    MS.chain_h(ax, [-L, L], -48, [-25, -25], size=DIM)
    ys = [0, rail, H / 2 - mid / 2, H / 2 + mid / 2, H - rail, H]
    MS.chain_v(ax, ys, 140, [L - s["corner_r"], L - endp, L - endp, L - endp, L - endp, L - s["corner_r"]], size=DIM)
    MS.chain_v(ax, [0, H], 165, [143, 143], size=DIM)
    for x in [sx * v for v in D["side_joint_x"] for sx in (1, -1)]:
        hidden_pilot(ax, x, 0, F["pilot_depth"], F["pilot_d"], up=True)
        hidden_pilot(ax, x, H, F["pilot_depth"], F["pilot_d"], up=False)
    hdim(ax, 0, 50, H + 14, "50", ext_from=H + 2, below=False)
    hdim(ax, 0, 95, H + 34, "95", ext_from=H + 2, below=False)
    my = 150.0 - F["panel_y"][0]
    vdim(ax, 0, my, -14, f"{my:g}", right=False)
    leader(ax, "T200 (vertical thruster) mount:\nD6.6 centre + 4 x D3.4 on a D19 circle", (9.5, my), (-110, 268), size=10.5)
    leader(ax, f"outer corners R{s['corner_r']:g}", (L - 4.4, 4.4), (165, -62), size=10.5)
    leader(ax, f"window corners R{s['win_r']:g}", (L - endp - 3.5, H - rail - 3.5), (150, 280), size=10.5)
    leader(ax, "edge pilots (red dashed)", (-95, 12), (-150, -62), size=10.5)
    x = .68
    y = notes(fig, x, .86, "HOW TO SKETCH IT", [
        "Front Plane, origin at the bottom-edge centre.",
        f"1. Center Rectangle 240 x 240 (centre at Y 120). Fillet the 4 corners R{s['corner_r']:g}.",
        f"2. Four Corner Rectangles 81 x 76: X 24 to 105 (and -24 to -105), Y 34 to 110 and 130 to 206. Fillet R{s['win_r']:g}.",
        f"3. T200 holes: D6.6 at (0, {my:g}); D3.4 at (+/-9.5, {my:g}) and (0, {my:g} +/- 9.5).",
        "4. Extrude 12.7. Then drill the edge pilots."], width=48)
    y = notes(fig, x, y - .01, "EDGE PILOTS  (8 per panel)", [
        "D3.2, 24 deep, into the top and bottom edges, centred in the 12.7 thickness, at X -95, -50, +50, +95.",
        "They line up with the A holes in both plates. Joint detail: page 10."], width=48)
    notes(fig, x, y - .01, "WHICH WAY ROUND", [
        "Panel sits at Z +/-117.3 to 130 (outer face at 130). The T200 bolts to the OUTER face; its centre is "
        "world Y 150.", "Same part for port and starboard: just flip it."], width=48)
    return fig


def page_corner_panel(n, total):
    part = PARTS["P4_CornerPanel"]
    W = F["corner_width"]
    fig = page("P4  Corner panel  (holds a horizontal T200)", f"QTY 4  |  HDPE 12.7  |  {mass('P4_CornerPanel'):.3f} kg  |  "
               "dxf/P4_CornerPanel_RevE.dxf", n, total)
    ax = setup_ax(fig, [.02, .06, .46, .82], (-115, 115), (-60, 300))
    draw_material(ax, part, label=False)
    ax.plot([0, 0], [-10, 250], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    ax.plot([-35, 35], [130, 130], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    for x in (-15, 15):
        hidden_pilot(ax, x, 0, F["pilot_depth"], F["pilot_d"], up=True)
        hidden_pilot(ax, x, H, F["pilot_depth"], F["pilot_d"], up=False)
    hdim(ax, -W / 2, W / 2, -22, "50", ext_from=-2)
    hdim(ax, -15, 15, H + 14, "30  (pilots)", ext_from=H + 2, below=False)
    hdim(ax, -9.5, 9.5, 180, "19", ext_from=143, below=False)
    vdim(ax, 0, 120, 45, "120", ext_from=12)
    vdim(ax, 120, 140, 45, "20", ext_from=12)
    vdim(ax, 0, H, 75, "240", ext_from=27)
    leader(ax, "centre slot 3.4 wide:\nslot-end centres Y 110.5 and 149.5", (0, 149.5), (-82, 205), size=10.5)
    leader(ax, "2 side slots 3.4 wide at X +/-9.5:\nslot-end centres Y 120 and 140", (-9.5, 120), (-82, 70), size=10.5)
    leader(ax, "edge pilots (red dashed)", (15, 12), (60, -40), size=10.5)
    x = .50
    y = notes(fig, x, .86, "HOW TO SKETCH IT", [
        "Front Plane, origin at the bottom-edge centre.",
        "1. Corner Rectangle 50 x 240 (X -25 to 25, Y 0 to 240). Square corners.",
        "2. Straight Slot (centre-point type), width 3.4, from (0, 110.5) to (0, 149.5).",
        "3. Two Straight Slots, width 3.4, from (+/-9.5, 120) to (+/-9.5, 140).",
        "4. Extrude 12.7. Drill 4 edge pilots D3.2 x 24 at X +/-15, top and bottom edges, centred in the thickness."],
        width=70)
    y = notes(fig, x, y - .01, "WHY SLOTS", [
        "Team decision Nov 20: the corner T200s are height-adjustable. The bolts slide 20 mm: Y 120 to 140 on this "
        "part = world Y 132.7 to 152.7. Start at the bottom (Y 120), set the height in the pool by watching pitch, "
        "then tighten.",
        "Keep the 44 x 64 area round the slots solid: the thruster foot bears there."], width=70)
    y = notes(fig, x, y - .01, "T200 SCREWS", [
        "The T200 has 4 x M3 threaded holes on a D19 circle, about 5.5 mm deep, and no centre bolt. Two screws go "
        "in the side slots and two in the centre slot.",
        "Use M3 x 18 stainless with a washer: about 4.5 mm of thread in the thruster. M3 x 16 grips too little and "
        "M3 x 20 bottoms out. Check the first one by hand before tightening."], width=70)
    notes(fig, x, y - .01, "WHERE IT GOES", [
        "One in each corner at 45 deg, outer face centred at (+/-160, +/-105) in the plate plane. The 4 B holes in each "
        "plate (2 per panel) line up with its pilots. The plates overhang it by 12-18 mm."], width=70)
    return fig


def page_cradle(n, total):
    part = PARTS["P5_Cradle"]
    hw = F["cradle_half_width"]
    tubes = {k: (y - F["panel_y"][0], hole) for k, (y, od, hole, _) in F["tubes"].items()}
    (y4, d4), (y3, d3) = tubes["4in"], tubes["3in"]
    fig = page("P5  Tube cradle  (fore + aft, identical)", f"QTY 2  |  HDPE 12.7  |  {mass('P5_Cradle'):.3f} kg  |  "
               "dxf/P5_Cradle_RevE.dxf", n, total)
    ax = setup_ax(fig, [.02, .06, .56, .82], (-185, 185), (-62, 290))
    draw_material(ax, part, label=False)
    ax.plot([0, 0], [-10, 252], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    for yc in (y4, y3):
        ax.plot([-75, 75], [yc, yc], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    for x in (-90, 90):
        hidden_pilot(ax, x, 0, F["pilot_depth"], F["pilot_d"], up=True)
        hidden_pilot(ax, x, H, F["pilot_depth"], F["pilot_d"], up=False)
    hdim(ax, -hw, hw, -22, "210", ext_from=-2)
    hdim(ax, -90, 90, H + 14, "180  (pilots at +/-90)", ext_from=H + 2, below=False)
    MS.chain_v(ax, [0, y3, y4, H], 125, [75, 70, 75, hw], size=DIM)
    vdim(ax, 0, 32, -125, "32", ext_from=-hw, right=False)
    vdim(ax, H - 32, H, -125, "32", ext_from=-hw, right=False)
    leader(ax, f"hole D{d4:g}  (4 in tube)", (d4 / 2 * .7071, y4 + d4 / 2 * .7071), (105, 270), size=10.5)
    leader(ax, f"hole D{d3:g}  (3 in tube)", (d3 / 2 * .7071, y3 - d3 / 2 * .7071), (120, -45), size=10.5)
    leader(ax, "ring 12 wide round each hole\n(circles R70.5 and R58)", (-(d4 / 2 + 12) * .94, y4 - 25), (-140, 150), size=10.5)
    leader(ax, "notch corners R8", (-hw + 5, 32), (-150, 60), size=10.5)
    x = .60
    y = notes(fig, x, .86, "HOW TO SKETCH IT", [
        "Front Plane, origin at the bottom-edge centre.",
        "1. Corner Rectangle 210 x 240 (X -105 to 105, Y 0 to 240).",
        f"2. Circles D{d4:g} at (0, {y4:g}) and D{d3:g} at (0, {y3:g}).",
        f"3. Construction circles R{d4 / 2 + 12:g} and R{d3 / 2 + 12:g} on the same centres (12 mm ring), and lines "
        "at Y 32 and Y 208 (the flanges).",
        "4. Cut away each side between the flanges and outside the rings. Fillet all notch corners R8.",
        "5. Extrude 12.7. Drill 4 edge pilots D3.2 x 24 at X +/-90, top and bottom."], width=58)
    y = notes(fig, x, y - .01, "NOTES", [
        f"Wall above the 4 in hole is {H - y4 - d4 / 2:.1f} and below the 3 in hole {y3 - d3 / 2:.1f}: fixed by the "
        "tube heights, carried over from Rev B/C. Fine for the tube weight, but handle with care.",
        "Holes are 2.7 / 3.1 bigger than the tubes: line them with neoprene.",
        "Nothing here stops a tube sliding fore and aft: fit a split collar or a cushioned clamp on each tube, "
        "just outboard of each cradle (4 in total).",
        "The end caps are wider than the holes (about 120 on the 4 in, 95 on the 3 in): put each tube in with one "
        "end cap off. Measure your caps to confirm.",
        "The X +/-90 bars of both plates sit right on this part's top and bottom edges. Nothing can hang under "
        "those bars (that is why the foam bolts are at X +/-120)."], width=58)
    return fig


def page_skid(n, total):
    fig = page("P9  Skid", "QTY 2  |  HDPE 12.7  |  0.049 kg  |  no DXF needed", n, total)
    ax = setup_ax(fig, [.03, .45, .94, .40], (-160, 160), (-40, 45))
    g = LineString([(-106, 0), (106, 0)]).buffer(9, quad_segs=24)
    xs, ys = g.exterior.xy
    ax.fill(xs, ys, color=FILL); ax.plot(xs, ys, color=INK, lw=1)
    for x in (-70, 70):
        ax.add_patch(Circle((x, 0), 2.75, fill=False, ec=INK, lw=1.2))
    ax.plot([-130, 130], [0, 0], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)))
    hdim(ax, -115, 115, -22, "230", ext_from=-10)
    hdim(ax, -70, 70, 24, "140  (2 x D5.5 at X +/-70)", ext_from=4, below=False)
    vdim(ax, -9, 9, 125, "18", ext_from=116)
    leader(ax, "ends full round (R9)", (115, 0), (140, 30), size=10.5)
    notes(fig, .035, .38, "HOW TO MAKE IT", [
        "A 230 x 18 bar of 12.7 HDPE with full-round ends (Straight Slot 212 between centres, width 18), "
        "two D5.5 holes 140 apart.",
        "It bolts UNDER the bottom ladder at Z +/-105, through the G holes: M5 bolt up through skid and ladder, "
        "nylon-insert nut on top. The skid sits fully on solid ladder (no window above it)."], width=120)
    return fig


def page_assembly(n, total):
    fig = page("Assembly  +  joint detail", "how the 12 parts go together", n, total)
    # side view (X right, Y up)
    ax = setup_ax(fig, [.02, .42, .55, .45], (-230, 230), (-40, 330))
    y0, y1 = F["panel_y"]
    ax.add_patch(Rectangle((-190, 0), 380, T, fc=FILL, ec=INK, lw=.9))
    ax.add_patch(Rectangle((-190, y1), 380, T, fc=FILL, ec=INK, lw=.9))
    ax.add_patch(Rectangle((-120, y0), 240, H, fc="#e6eef2", ec=INK, lw=.8))
    for s in (1, -1):
        ax.add_patch(Rectangle((s * 90 - T / 2, y0), T, H, fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
        ax.add_patch(Rectangle((s * 147.9 if s > 0 else -172.1, y0), 24.2, H, fc="#d8c9b4", ec=INK, lw=.6))
        ax.add_patch(Rectangle((s * 30 if s > 0 else -148, y1 + T), 118, 30, fc="#f2e6b3", ec="#b08a00", lw=.6))
    ax.add_patch(Rectangle((-115, -T), 230, T, fc=FILL, ec=INK, lw=.7))
    ax.add_patch(Rectangle((-10, y1 + T), 20, 40, fc="#9aa3a8", ec=GRAY, lw=.6))
    for lab, xy, txt in (("P2 top loop", (-150, 259), (-200, 300)), ("P1 bottom ladder", (-150, 6), (-205, -28)),
                         ("P3 side panel", (-60, 60), (-60, 30)), ("P5 cradle", (90, 200), (40, 310)),
                         ("P4 corner panel", (160, 100), (205, 300)), ("P9 skid", (60, -6), (100, -30)),
                         ("foam", (90, 280), (130, 318)), ("handle", (0, 300), (-45, 322))):
        leader(ax, lab, xy, txt, size=10)
    fig.text(.035, .875, "SIDE VIEW  (from starboard, front to the right)", fontsize=11, color=GRAY)
    vdim(ax, 0, 265.4, 215, "265.4 frame height", ext_from=190)
    # joint detail
    ax2 = setup_ax(fig, [.60, .45, .37, .40], (-30, 75), (-35, 45))
    ax2.add_patch(Rectangle((-25, 0), 50, T, fc=FILL, ec=INK, lw=1))
    ax2.add_patch(Rectangle((-T / 2, -35), T, 35, fc="#e6eef2", ec=INK, lw=1))
    ax2.add_patch(Rectangle((-2.4, 0), 4.8, T, fc="white", ec=INK, lw=.8))
    ax2.add_patch(Rectangle((-1.6, -24), 3.2, 24, fc="white", ec=RED, lw=.8, ls=(0, (3, 2))))
    ax2.add_patch(Rectangle((-2.1, T - 31.75), 4.2, 31.75, fc="#9aa3a8", ec=INK, lw=.6, alpha=.8))
    ax2.add_patch(Rectangle((-4.2, T), 8.4, 3.3, fc="#9aa3a8", ec=INK, lw=.6))
    ax2.text(29, 6, "plate 12.7\nD4.8 clearance hole", fontsize=10, va="center")
    ax2.text(10, -18, "panel 12.7 thick\nD3.2 pilot, 24 deep,\ncentred in the edge", fontsize=10, va="center")
    ax2.text(8, 26, "#8 x 1-1/4 in screw: 19 mm of thread\nin the panel, 5 mm spare below it", fontsize=10, va="center")
    fig.text(.60, .875, "JOINT DETAIL  (every A, B and C hole)", fontsize=11, weight="bold", color=TEAL)
    notes(fig, .035, .36, "ORDER", [
        "1. Lay P1 (bottom ladder) flat. Screw up into the bottom edges of: 2 cradles (C holes), 2 side panels "
        "(A holes), 4 corner panels (B holes). Do not fully tighten yet.",
        "2. Put P2 (top loop) on. Screw down into the top edges (A, B, C). Square the box, then tighten all 40 screws "
        "(snug: HDPE strips easily).",
        "3. Skids under the ladder (G, M5). Ballast bars on the strip, M6 through the slots (S).",
        "4. Thrusters: verticals on the side panels (outer face), corner T200s on the corner panels at the BOTTOM of "
        "their slots (M3 x 18 + washers). Tubes go in from the front or back with one end cap off (neoprene liner), "
        "then fit the 4 tube stops outboard of the cradles.",
        "5. Foam blocks on top (D, M6 + big washers), handle on the rib (E), tether to F."], width=150, size=10.5)
    return fig


def page_checks(n, total):
    fig = page("Does it fit and will it hold?", "automated checks on the 2D parts and the 3D model", n, total)
    rows = []
    if FIT:
        s = FIT["summary"]
        rows += s
    fig.text(.035, .86, "FIT  (check_revE_fit.py, build_revE_3d.py)", fontsize=12, weight="bold", color=TEAL)
    y = paragraph(fig, .035, .835, "\n".join(rows) if rows else "fit_check.json missing: run check_revE_fit.py",
                  width=150, size=10.5, spacing=1.5)
    fig.text(.035, y - .03, "STRENGTH", fontsize=12, weight="bold", color=TEAL)
    lines = []
    if FE:
        l1, l2 = FE["LC1"], FE["LC2"]
        va = FE["validation"]["hard_SS"]
        errs = [abs(v["error_pct"]) for v in va.values() if isinstance(v, dict) and "error_pct" in v]
        lines += [
            f"Plate FE (check_revE_plate_fe.py, 5 mm Mindlin plate elements, checked against textbook plate cases within "
            f"{max(errs):.0f}%). Design load = 3 x the vehicle's weight = {FE['design_load_N']:.0f} N.",
            f"Lifting by the handle (top loop): max stress {l1['max_vm_MPa']} MPa where the rib meets the rim next to a "
            f"scallop; sags {l1['max_deflection_mm']:.1f} mm at the rib centre (about {l1['max_deflection_mm'] / 3:.1f} mm "
            f"in a normal lift). Worst screw pull {l1['max_screw_pullout_N']:.0f} N vs ~400 N -> "
            f"{l1['pullout_factor_vs_400N']:.1f}x. Stress {l1['margin_all']['vs_yield_22']['factor']:.1f}x below yield.",
            f"Setting it down on the skids (bottom ladder): max stress {l2['max_vm_MPa']} MPa, sag "
            f"{abs(l2['max_deflection_mm']):.1f} mm -> {l2['margin_all']['vs_yield_22']['factor']:.0f}x below yield."]
    if FIT:
        c, p = FIT["strength_hand"]["corner_panel_at_120N_proof"], FIT["strength_hand"]["side_panel_post_at_120N_proof"]
        lines += [f"Corner panel at 120 N proof (T200 max is ~50 N): twist {c['torsion_shear_MPa']} MPa, bending "
                  f"{c['inplane_bending_MPa']} MPa, screw shear {c['screw_shear_N']} N each -> {c['verdict']}",
                  f"Side-panel post at 120 N proof: {p['post_bending_MPa']} MPa, screw pull {p['screw_pull_N']} N each "
                  f"-> {p['verdict']}",
                  "Allowables: HDPE yield ~22 MPa, long-term 7 MPa; #8 screw pull-out in an HDPE edge ~400 N (conservative)."]
    y = paragraph(fig, .035, y - .055, "\n".join(lines) if lines else "strength results missing", width=150, size=10.5,
                  spacing=1.5)
    from PIL import Image
    p1 = OUT / "strength_fe_LC1.png"
    if p1.exists():
        a = fig.add_axes([.035, .06, .62, max(.05, y - .09)])
        a.imshow(np.asarray(Image.open(p1).convert("RGB"))); a.axis("off")
    notes(fig, .69, max(.30, y - .04), "VERDICT", [
        "Everything lines up: every screw hole lands on its pilot, all parts bear on solid plate, the thrusters and "
        "tubes clear everything at both ends of the slot travel, and the tubes slide out both ways.",
        "It is strong enough with margin. The softest spot is the 40 mm centre rib of the top loop under the handle: "
        "fine, but if it feels springy, widen the rib to 50 (windows W1/W2 become 50 wide).",
        "Weakest link in real life: screws in HDPE edges. Drill pilots straight and centred, snug them, don't overtighten."],
        width=40, size=10.5)
    return fig


def main():
    pages = [page_cover, lambda n, t: plate_shape_page("P1_BottomLadder", n, t),
             lambda n, t: plate_holes_page("P1_BottomLadder", n, t),
             lambda n, t: plate_shape_page("P2_TopLoop", n, t), lambda n, t: plate_holes_page("P2_TopLoop", n, t),
             page_side_panel, page_corner_panel, page_cradle, page_skid, page_assembly, page_checks]
    total = len(pages)
    with PdfPages(OUT / "ARGUS_V1_RevE_Build_Drawings.pdf") as pdf:
        for i, fn in enumerate(pages, 1):
            fig = fn(i, total)
            fig.savefig(BUILD / f"page_{i:02}.png", dpi=100)
            pdf.savefig(fig)
            plt.close(fig)
    print("wrote", total, "pages")


if __name__ == "__main__":
    main()
