"""Drawing sheets for the ARGUS V1 Rev E cage frame sketch: overview (with the 3D iso render), P1 bottom ladder,
P2 top loop, P3 / P4 (Rev D sheets, carried over), P5 cradle, checks. One PDF, one PNG per sheet, README.md.

Reuses make_revD_sheets.py: imports it, swaps its globals (M, PARTS, OUT) and its page / title_block furniture so
the reused sheets say REV E. New sheet functions only for the loop, the ladder, the overview, the cradle notes and
the checks. Run after build_revE_cage_sketch.py, build_revE_3d.py and render_revE_iso.py.
"""
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revE_cage_sketch"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".review_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Rectangle, Polygon as MplPoly
import numpy as np
from PIL import Image
from shapely.geometry import box

import make_revD_sheets as S
import build_revD_frame_sketch as b
import build_revE_cage_sketch as re_
from make_revD_sheets import (INK, TEAL, GRAY, ORANGE, RED, FILL, BLUE, paragraph, dim, leader, draw_material,
                              dashed_rect, setup_ax)

M = json.loads((OUT / "metrics.json").read_text())
M3 = json.loads((OUT / "metrics_3d.json").read_text())
MD = json.loads((ROOT / "revD_frame_sketch" / "metrics.json").read_text())
PARTS = re_.build_all()
E = re_.E
F, D = b.FIXED, b.D
FOAM = "#b08a00"

# reused Rev D sheet functions read these module globals at call time
S.M, S.PARTS, S.OUT = M, PARTS, OUT
S.SHAPE = re_.outline()[0]              # P4 placement sketch draws the plate outline


# ------------------------------------------------------------------ sheet furniture (REV E)
def page(title, subtitle, index, total):
    fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
    fig.text(.035, .953, "ARGUS / V1", fontsize=24, weight="bold", color=INK)
    fig.text(.965, .957, "REV E   |   CAGE FRAME SKETCH", fontsize=10, ha="right", color=TEAL)
    fig.add_artist(plt.Line2D([.035, .965], [.935, .935], transform=fig.transFigure, color=TEAL, lw=1.4))
    fig.text(.035, .902, title, fontsize=19, weight="bold")
    fig.text(.035, .876, subtitle, fontsize=10, color=GRAY)
    if title.startswith(("P3", "P4")):
        fig.text(.965, .905, "CARRIED OVER UNCHANGED FROM REV D", fontsize=10, ha="right", color=ORANGE, weight="bold")
    fig.text(.035, .031, "DESIGN PROPOSAL FOR NATIVE SOLIDWORKS REBUILD  /  NOT A FABRICATION RELEASE  /  mm  /  "
             "X forward, Y up, Z starboard  /  datum = part centre", fontsize=9, color=GRAY)
    fig.text(.965, .031, f"ARGUS V1 / REV E SKETCH / {b.DATE}     sheet {index:02} of {total:02}", fontsize=9,
             ha="right", color=GRAY)
    return fig


def title_block(fig, part_name, qty, extra=""):
    x0, y0, w, h = .70, .058, .265, .10
    fig.add_artist(Rectangle((x0, y0), w, h, transform=fig.transFigure, fill=False, ec=INK, lw=1))
    dxf = extra.replace("DXF: ", "").replace("RevD", "RevE")
    rows = [("PART", part_name), ("REV / DATE", f"E  /  {b.DATE}"), ("MATERIAL", "HDPE sheet 12.7 mm (1/2 in)"),
            ("QTY / SCALE", f"{qty}  /  DXF 1:1, sheet NTS"), ("OWNER", "ARGUS Propulsion (sketch, unchecked)"),
            ("DXF", dxf)]
    for i, (k, v) in enumerate(rows):
        y = y0 + h - (i + 1) * h / (len(rows) + .3)
        fig.text(x0 + .008, y, k, fontsize=7.5, color=GRAY, va="center")
        fig.text(x0 + .075, y, v, fontsize=8.5, va="center")


S.page, S.title_block = page, title_block

# two labels on the carried-over Rev D sheets sit on a dimension line; move them without touching Rev D files
_leader, _dim = S.leader, S.dim
LEADER_MOVES = {"edge pilots D3.2 x 24 at X +/-50": (-60, -54), "edge pilots D3.2 x 24 at X +/-15": (80, -30)}


def _leader_e(ax, text, xy, xytext, size=8.5, color=INK):
    for k, v in LEADER_MOVES.items():
        if text.startswith(k):
            xytext = v
    return _leader(ax, text, xy, xytext, size=size, color=color)


def _dim_e(ax, a, b_, label, offset, vertical=False, color=GRAY, size=9):
    if label == "15" and not vertical and a[1] == -8:      # P3 end-post dim: move to the top chain, off the R15 corner
        L, H = D["side"]["half_len"], F["panel_y"][1] - F["panel_y"][0]
        return _dim(ax, (L - D["side"]["end_post"], H + 12), (L, H + 12), "15", 8, color=color, size=size)
    return _dim(ax, a, b_, label, offset, vertical=vertical, color=color, size=size)


S.leader, S.dim = _leader_e, _dim_e


def mono(fig, x, y, lines, size=8, spacing=1.35):
    """Like make_revD_sheets.mono, but returns the real block height (DejaVu line height ~1.17 x size)."""
    fig.text(x, y, "\n".join(lines), fontsize=size, va="top", family="DejaVu Sans Mono", linespacing=spacing)
    return y - len(lines) * size * spacing * 1.17 / 72 / 11.69


# ------------------------------------------------------------------ helpers
def plate_context_e(ax, foam=False, corridors=True):
    """Mating parts (orange dashed), thruster corridors (blue), foam footprint (yellow) on a loop / ladder sheet."""
    L = D["side"]["half_len"]
    for s in (1, -1):
        dashed_rect(ax, -L, L, s * F["side_z"][0], s * F["side_z"][1])
        dashed_rect(ax, s * F["cradle_x"] - b.T / 2, s * F["cradle_x"] + b.T / 2, -F["cradle_half_width"], F["cradle_half_width"])
    for sx in (1, -1):
        for sz in (1, -1):
            face, nrm = b.corner_panel_face(sx, sz)
            (x0, y0), (x1, y1) = face.coords
            ax.plot([x0, x1, x1 - nrm[0] * b.T, x0 - nrm[0] * b.T, x0], [y0, y1, y1 - nrm[1] * b.T, y0 - nrm[1] * b.T, y0],
                    color=ORANGE, lw=.7, ls=(0, (4, 3)), zorder=2.5)
        if corridors:   # D120 corridor round the vertical duct, drawn only where it meets the plate band
            th = np.linspace(0, 2 * np.pi, 361)
            cx, cz = F["corridor_r"] * np.cos(th), sx * F["vertical_thruster"]["axis_z"] + F["corridor_r"] * np.sin(th)
            cz = np.where(np.abs(cz) <= 145, cz, np.nan)
            ax.plot(cx, cz, color=BLUE, lw=.7, ls=(0, (2, 2)), zorder=2.5)
    if foam:
        for s in (1, -1):
            dashed_rect(ax, s * F["foam_x"][0], s * F["foam_x"][1], -F["foam_z"], F["foam_z"], color=FOAM)


def arrow_dim(ax, p0, p1, label, off=(0, 2.5), size=8.5, rot=0, ha="center", va="bottom"):
    ax.annotate("", p0, p1, arrowprops=dict(arrowstyle="<->", color=INK, lw=.8, shrinkA=0, shrinkB=0), zorder=6)
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], label, ha=ha, va=va, fontsize=size,
            rotation=rot, zorder=7, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=.85))


def load_render(name, pad=12):
    p = OUT / name
    if not p.exists():
        return None
    im = np.asarray(Image.open(p).convert("RGB"))
    bg = im[8, im.shape[1] // 2].astype(int)
    mask = np.abs(im.astype(int) - bg).sum(axis=2) > 45
    mask[:4, :] = mask[-4:, :] = False
    mask[:, :4] = mask[:, -4:] = False
    ys, xs = np.nonzero(mask)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, im.shape[0])
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, im.shape[1])
    return im[y0:y1, x0:x1]


def image_ax(fig, rect, img, caption):
    ax = fig.add_axes(rect)
    ax.axis("off")
    if img is None:
        ax.text(.5, .5, "render missing: run render_revE_iso.py", ha="center", va="center", color=RED)
    else:
        ax.imshow(img, interpolation="lanczos")
    ax.text(0, -0.015, caption, transform=ax.transAxes, fontsize=8.5, color=GRAY, va="top")
    return ax


def vent_check(part_name):
    """Every top-loop window must reach past a foam edge so no air pocket is sealed under the foam."""
    foam = box(F["foam_x"][0], -F["foam_z"], F["foam_x"][1], F["foam_z"]).union(
        box(-F["foam_x"][1], -F["foam_z"], -F["foam_x"][0], F["foam_z"]))
    out = []
    for c in PARTS[part_name].cuts:
        if c.kind == "window" and c.poly.intersects(foam):
            out.append((c.name, round(c.poly.difference(foam).area)))
    return out


def mass_lines():
    lines = [f"{'part':<17}{'qty':>3}{'Rev E':>8}{'Rev D':>8}{'Rev C':>8}{'E-D x qty':>11}"]
    for r in M["mass_table"]:
        d = round((r["revE_each_kg"] - r["revD_each_kg"]) * r["qty"], 3)
        lines.append(f"{r['part']:<17}{r['qty']:>3}{r['revE_each_kg']:>8.3f}{r['revD_each_kg']:>8.3f}"
                     f"{r['revC_each_kg']:>8.3f}{d:>+11.3f}")
    t = M["frame_hdpe_kg"]
    lines.append(f"{'frame total':<17}{'':>3}{t['revE']:>8.2f}{t['revD']:>8.2f}{t['revC']:>8.2f}{t['revE'] - t['revD']:>+11.2f}")
    lines.append(f"{'3D solids (CAD)':<17}{'':>3}{M3['frame_hdpe_kg_3d']:>8.3f}   (Rev B was {t['revB']:.2f})")
    return lines


# ------------------------------------------------------------------ sheets
def sheet_overview(index, total):
    t = M["frame_hdpe_kg"]
    fig = page("Rev E overview: cage frame, every part 12.7 mm thick",
               "3D iso renders of the CadQuery model (build_revE_3d.py; same view in revE_cage_sketch/index.html). "
               "Only the two plates changed: top plate -> top loop, bottom plate -> bottom ladder.", index, total)
    image_ax(fig, [.025, .30, .47, .555], load_render("iso_revE_frame.png"),
             "ISO, frame only. Front-starboard corner nearest; corner panel P4 in front, starboard side panel P3 on the left.")
    image_ax(fig, [.515, .585, .25, .27], load_render("iso_revE.png"),
             "ISO with tubes (blue) and T200 stand-ins.")
    image_ax(fig, [.78, .585, .185, .27], load_render("iso_revD.png"), "Rev D, same view, for comparison.")
    for rect, key, lab in (([.515, .30, .225, .25], "P2_TopLoop", "P2 TOP LOOP (top view)"),
                           ([.75, .30, .225, .25], "P1_BottomLadder", "P1 BOTTOM LADDER (top view)")):
        ax = setup_ax(fig, rect, (-200, 200), (-150, 150))
        draw_material(ax, PARTS[key], label=False)
        plate_context_e(ax, corridors=False)
        ax.text(-198, 148, lab, fontsize=8.5, color=GRAY, va="top")
        ax.text(0, -147, f"{M['parts'][key]['mass_kg']:.3f} kg, {M['parts'][key]['open_pct']}% open", fontsize=8,
                ha="center", va="bottom", color=INK)
    # mass
    x, y = .035, .265
    fig.text(x, y, "MASS  (HDPE 955 kg/m3, 12.7 mm)", fontsize=10, weight="bold")
    yy = mono(fig, x, y - .018, mass_lines(), size=8.2)
    dm = t["revD"] - t["revE"]
    paragraph(fig, x, yy - .006, f"HDPE (955 kg/m3) floats slightly, so {dm:.2f} kg less HDPE costs only "
              f"~{dm * 45 / .955:.0f} g of buoyancy in fresh water.", width=72, size=8, color=GRAY)
    # why + flags
    x = .37
    fig.text(x, y, "WHAT CHANGED", fontsize=10, weight="bold", color=TEAL)
    paragraph(fig, x, y - .018,
              "Plates opened into a Phantom-L6-style cage: a 380 x 270 rectangle with R60 corners (no equation curve), "
              "four rectangular R15 windows, a centre rib / bar and 30 mm bars at X +/-90 sitting on the cradles. "
              "Side panels, corner panels, cradles, "
              "skids and every joint are Rev D. A full-height side ring was rejected: at mid-height it would run through "
              "the corner thruster ducts (Y 84..181).\n"
              "Foam bolts stay at (+/-120, +/-80). The (+/-90, +/-60) spot on the bars was dropped: the cradle top "
              "flange is directly under the bar, so there is no room for the nut (3D check, sheet 06).",
              width=72, size=8.4)
    x = .70
    fig.text(x, y, "FLAG TO THE TEAM", fontsize=10, weight="bold", color=ORANGE)
    paragraph(fig, x, y - .018,
              "1. Side-panel pilots at X +/-50 and +/-95 (Rev C: 0 and +/-100), side panels 240 long (was 250). "
              "Carried over from Rev D.\n"
              "2. Foam blocks: no change. Bolts stay at (+/-120, +/-80) as in Rev C/D.\n\n"
              "Plan views: orange dashed = mating frame parts (side panels, cradles, corner panels).",
              width=58, size=8.4)
    return fig


# ------------------------------------------------------------------ simple dimensioning for the loop / ladder
LETTER = {"joint_side": "A", "joint_corner": "B", "joint_cradle": "C", "foam_bolt": "D", "handle_bolt": "E",
          "tether_bolt": "F", "skid": "G"}
WHAT = {"A": "side-panel screw", "B": "corner-panel screw", "C": "cradle screw", "D": "foam bolt M6",
        "E": "handle bolt M6", "F": "tether bolt M6", "G": "skid screw"}


def hole_rows(key):
    """Grouped hole table: one row per (letter, |X|, |Z|) pattern, coordinates from the part centre."""
    rows = {}
    for c in M["parts"][key]["cut_list"]:
        if c["kind"] != "hole":
            continue
        k = (LETTER[c["use"]], c["d"], abs(c["x"]), abs(c["z"]))
        r = rows.setdefault(k, {"signs": set(), "n": 0})
        r["signs"].add(int(np.sign(c["x"])))
        r["n"] += 1
    lines = [f"   {'hole':<19}{'dia':<6}{'X':<10}{'Z':<10}qty"]
    for (L, d, ax_, az), r in sorted(rows.items(), key=lambda kv: (kv[0][0], -kv[0][3])):
        xs = "0" if ax_ == 0 else (f"±{ax_:g}" if len(r["signs"]) > 1 else f"{ax_ * next(iter(r['signs'])):g}")
        lines.append(f"{L}  {WHAT[L]:<19}{d:<6g}{xs:<10}{'±' + format(az, 'g'):<10}{r['n']:>2}")
    return lines


def centrelines(ax, xr, zr):
    ax.plot([0, 0], zr, color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)), zorder=3.6)
    ax.plot(xr, [0, 0], color=GRAY, lw=.6, ls=(0, (12, 3, 2, 3)), zorder=3.6)
    ax.text(xr[1], 2, "CL", fontsize=7, color=GRAY, ha="right", va="bottom")
    ax.text(2, zr[1], "CL", fontsize=7, color=GRAY, ha="left", va="top")


def chain_h(ax, edges, at, starts, size=8.5):
    """Horizontal edge-to-edge chain at height `at`; starts[i] = Z where the extension line leaves edge i."""
    for x, z0 in zip(edges, starts):
        ax.plot([x, x], [z0, at - 3], color=GRAY, lw=.5, zorder=3.5)
    for x0, x1 in zip(edges[:-1], edges[1:]):
        ax.annotate("", (x0, at), (x1, at), arrowprops=dict(arrowstyle="<->", color=INK, lw=.7, shrinkA=0,
                                                            shrinkB=0, mutation_scale=7), zorder=6)
        ax.text((x0 + x1) / 2, at - 1.8, f"{x1 - x0:g}", ha="center", va="top", fontsize=size, zorder=7)


def chain_v(ax, edges, at, starts, size=8.5):
    """Vertical edge-to-edge chain at x = `at`; starts[i] = X where the extension line leaves edge i."""
    for z, x0 in zip(edges, starts):
        ax.plot([x0, at + 3], [z, z], color=GRAY, lw=.5, zorder=3.5)
    for z0, z1 in zip(edges[:-1], edges[1:]):
        ax.annotate("", (at, z0), (at, z1), arrowprops=dict(arrowstyle="<->", color=INK, lw=.7, shrinkA=0,
                                                            shrinkB=0, mutation_scale=7), zorder=6)
        ax.text(at + 2, (z0 + z1) / 2, f"{z1 - z0:g}", ha="left", va="center", rotation=90, fontsize=size, zorder=7)


def inline_v(ax, x, edges, size=8.5, side=1):
    """Vertical chain drawn inside the part at x (window height + rim above and below); side=-1 puts labels left."""
    for z0, z1 in zip(edges[:-1], edges[1:]):
        ax.annotate("", (x, z0), (x, z1), arrowprops=dict(arrowstyle="<->", color=INK, lw=.7, shrinkA=0,
                                                          shrinkB=0, mutation_scale=7), zorder=6)
        ax.text(x + 1.8 * side, (z0 + z1) / 2, f"{z1 - z0:g}", ha="left" if side > 0 else "right", va="center",
                rotation=90, fontsize=size, zorder=7,
                bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=.85))


def sheet_plate(key, index, total):
    part, m = PARTS[key], M["parts"][key]
    top = key == "P2_TopLoop"
    spec = E["top"] if top else E["bottom"]
    e0, e1, e2, e3 = spec["x"]
    zi, zo = spec["z_inner"], spec["z_outer"]
    o = E["outline"]
    a, bh, R = o["w"] / 2, o["h"] / 2, o["corner_r"]
    geo = m["notes"]["outline"]
    md = {r["part"]: r["revD_each_kg"] for r in MD["mass_table"]}["P2_TopPlate" if top else "P1_BottomPlate"]
    title = "P2 / Top loop" if top else "P1 / Bottom ladder"
    fig = page(title, "HDPE 12.7  /  QTY 1  /  top view, X forward to the right, Z starboard up  /  every size in mm, "
               f"positions from the part centre  /  {m['mass_kg']} kg, {m['open_pct']}% open (Rev D plate {md:.3f} kg)",
               index, total)

    # ---- view 1: shape (outline + windows), chains that add up to 380 and 270
    ax = setup_ax(fig, [.02, .285, .49, .56], (-245, 245), (-212, 165))
    fig.text(.035, .845, "1   SHAPE  (outline + windows)", fontsize=10.5, weight="bold", color=TEAL)
    draw_material(ax, part, label=False)
    centrelines(ax, (-205, 205), (-150, 150))
    for c in part.cuts:
        if c.kind == "window":
            ax.text(c.poly.centroid.x, c.poly.centroid.y + (12 if c.name in ("W1", "W2") else 0), c.name,
                    ha="center", va="center", fontsize=9, color=TEAL, weight="bold", zorder=4)
    edges = [-a, -e3, -e2, -e1, -e0, e0, e1, e2, e3, a]
    starts = [-(bh - R), -zo, -zo, -zi, -zi, -zi, -zi, -zo, -zo, -(bh - R)]
    chain_h(ax, edges, -160, starts)
    chain_h(ax, [-a, a], -187, [-163, -163])
    chain_v(ax, [-bh, -zo, zo, bh], 210, [a - R, e3, e3, a - R])
    chain_v(ax, [-bh, bh], 230, [213, 213])
    inline_v(ax, e1 - 12, [-bh, -zi, zi, bh], side=1 if top else -1)   # ladder: keep labels off the skid holes
    leader(ax, f"R{R:g}  (4 corners)", (a - R + R * .7071, bh - R + R * .7071), (205, 151))
    leader(ax, "window corners R15", (e3 - 4.4, zo - 4.4), (105, 153))
    leader(ax, f"scallop R{o['scallop_r']:g}, centre {o['scallop_cz']:g} from CL\n"
               f"({o['scallop_cz'] - bh:g} outside the edge, {geo['scallop_depth']:g} deep), corners R{o['blend_r']:g}",
           (-30, 127.04), (-120, 151))
    ax.text(-243, -207, f"Symmetric about both centrelines. Bars between the windows: centre "
            f"{'rib' if top else 'bar'} {2 * e0:g}, X-bars {e2 - e1:g} (on the cradles).", fontsize=8, color=GRAY)

    # ---- view 2: holes, lettered
    ax2 = setup_ax(fig, [.515, .285, .465, .56], (-232, 232), (-205, 165))
    fig.text(.53, .845, "2   HOLES  (letters = hole table below)", fontsize=10.5, weight="bold", color=TEAL)
    draw_material(ax2, part, label=False, fill="#eef3f5", lw=.6)
    centrelines(ax2, (-205, 205), (-150, 150))
    q1 = {}
    for c in part.cuts:
        if c.kind == "hole":
            x, z, L = c.info["x"], c.info["z"], LETTER[c.info["use"]]
            ax2.add_patch(Circle((x, z), c.info["d"] / 2 + .6, fill=False, ec=INK, lw=1.3, zorder=5))
            ax2.text(x + 4.5, z + 3.5, L, fontsize=8.5, color=TEAL, weight="bold", zorder=6)
            if (x >= 0 and z > 0) or (L == "F" and z > 0):
                q1.setdefault(L, []).append((x, z))
        elif c.kind == "ballast_slot":
            ax2.text(0, c.info["z"] + 6.5 * np.sign(c.info["z"]), "S  ballast slot", fontsize=8, color=TEAL,
                     weight="bold", ha="center", va="center", zorder=6)
    # coordinates written next to the holes in the top-right quarter (the rest are mirror images)
    pos = {(50, 123.65): (42, 150), (95, 123.65): (100, 150), (144.9, 111.12): (160, 150), (166.12, 89.9): (208, 100),
           (90, 90): (90, 77), (120, 80): (121, 71), (0, 65): (0, 50), (70, 105): (70, 95), (-172, 40): (-205, 60)}
    for L, pts in q1.items():
        for x, z in pts:
            tx, tz = pos[(round(x, 2), round(z, 2))]
            if abs(tx - x) + abs(tz - z) > 20:
                ax2.plot([x, tx], [z, tz - 3 if tz > z else tz + 3], color=GRAY, lw=.5, zorder=4)
            ax2.text(tx, tz, f"({x:g}, {z:g})", fontsize=7, color=INK, ha="center", va="center", zorder=7,
                     bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=.85))
    ax2.text(-230, -200, "(X, Z) written for one hole of each mirror set; the others are mirror images.",
             fontsize=8, color=GRAY)

    # ---- bottom band: SolidWorks steps, hole table, checks
    x, y = .035, .262
    fig.text(x, y, "HOW TO SKETCH IT  (SolidWorks, Top Plane, origin = part centre)", fontsize=10, weight="bold", color=TEAL)
    steps = [
        f"1. Center Rectangle {o['w']:g} x {o['h']:g}. Sketch Fillet the 4 corners R{R:g}.",
        f"2. Scallops: Circle R{o['scallop_r']:g} centred on the vertical centreline, {o['scallop_cz']:g} from the "
        f"origin (top and bottom). Trim. Sketch Fillet the sharp corners R{o['blend_r']:g}.",
        "3. Windows: 4 Corner Rectangles placed with the chains in view 1. Sketch Fillet every window corner R15.",
        "4. Holes: circles from the hole table (view 2)." +
        ("" if top else " Ballast slots: Straight Slot, centres X -55 and +55, Z ±85, width 6.6."),
        "5. Extruded Boss 12.7 mm. No equation curves, no offsets: every edge is a line or an arc.",
    ]
    paragraph(fig, x, y - .02, "\n".join(steps), width=74, size=8.3, spacing=1.32)
    x = .37
    fig.text(x, y, "HOLE TABLE  (X, Z from the part centre)", fontsize=10, weight="bold", color=TEAL)
    yy = mono(fig, x, y - .02, hole_rows(key), size=7.6, spacing=1.3)
    paragraph(fig, x, yy - .004, "A at Z ±123.65 = middle of the side panel (11.35 in from the long edge). B = two "
              "screws per corner panel, 15 apart either side of (155.51, 100.51) on the 45 deg line. D4.8 = #8 screw "
              "into a D3.2 x 24 edge pilot; D6.6 = M6 clearance.", width=74, size=7.6, color=GRAY, spacing=1.3)
    x = .70
    w = m["windows"]
    fig.text(x, y, "CHECKS", fontsize=10, weight="bold", color=TEAL)
    paragraph(fig, x, y - .02,
              f"Window to nearest hole: {w['min_web_window_to_hole_mm']:.1f} mm (rule 12). Rim: {w['min_rim_mm']:.0f} mm min"
              f"{' (next to the scallops)' if top else ''}, {a - e3:g} at the ends. Every hole >= 2 x dia from an edge "
              f"(min {m['hole_edge_min']} mm). DXF matches the model within {abs(m['dxf']['area_diff_pct']):.2f} %.",
              width=60, size=8.2, spacing=1.3)
    title_block(fig, "P2 Top loop" if top else "P1 Bottom ladder", 1,
                f"DXF: dxf/{key}_RevE.dxf")
    return fig


def sheet_top_loop(index, total):
    return sheet_plate("P2_TopLoop", index, total)


def sheet_bottom_ladder(index, total):
    return sheet_plate("P1_BottomLadder", index, total)


def sheet_corner(index, total):
    """Rev D P4 sheet; its placement note quotes Rev D's plate overhang, so swap in the Rev E numbers."""
    fig = S.sheet_corner(index, total)
    o = M["outline"]
    for t in fig.texts:
        if "plate overhang 6-13 mm" in t.get_text():
            t.set_text(t.get_text().replace("plate overhang 6-13 mm", f"plate overhang "
                       f"{o['corner_face_overhang_min_mm']:.0f}-{o['corner_face_overhang_max_mm']:.0f} mm"))
    return fig


def sheet_cradle(index, total):
    part = PARTS["P5_Cradle"]; m = M["parts"]["P5_Cradle"]
    H = F["panel_y"][1] - F["panel_y"][0]
    fig = page("P5 / Tube cradle  +  what goes in the middle", "HDPE 12.7  /  QTY 2 (fore and aft at X +/-90, identical)  /  "
               f"view from the front, Z starboard to the right, Y up  /  UNCHANGED from Rev C/D  /  {m['mass_kg']} kg each",
               index, total)
    ax = setup_ax(fig, [.03, .08, .50, .78], (-250, 250), (-45, 290))
    draw_material(ax, part, label=False)
    hw = F["cradle_half_width"]
    dim(ax, (-hw, -18), (hw, -18), "210", -10)
    dim(ax, (-hw - 22, 0), (-hw - 22, H), "240", -12, vertical=True)
    dim(ax, (hw + 10, 0), (hw + 10, 32), "32 flange", 10, vertical=True)
    for name, (y, od, hole, _) in F["tubes"].items():
        yl = y - F["panel_y"][0]
        leader(ax, f"D{hole:.0f} hole for the {name} tube\n(centre Y {yl:.1f}, world {y:.0f}); ring 12 wide",
               (hole / 2 * .7, yl + hole / 2 * .7), (185, yl + 40))
    leader(ax, "edge pilots D3.2 x 24 at Z +/-90,\ntop and bottom edges", (90, H), (-40, 278))
    leader(ax, "notch corners R8", (-70, 200), (-170, 258))
    # rejected foam-bolt spot: the nut would sit inside the top flange
    ax.add_patch(Rectangle((60 - 6, H - 15), 12, 15, fc=RED, alpha=.35, ec=RED, lw=.8, zorder=5))
    leader(ax, "NOT a foam-bolt spot:\nan M6 nut at Z 60 would\nsit inside this flange", (66, H - 7), (190, 262), color=RED)
    x, y = .56, .86
    fig.text(x, y, "MIDDLE STRUCTURE: KEEP THE TWO CRADLES, ADD NOTHING", fontsize=10, weight="bold", color=TEAL)
    notes = [
        "Cradles are unchanged (Rev C geometry): 210 x 240 I-shape, 32 mm flanges, 12 mm rings round the D117 and D92 "
        "tube holes, R8 notch corners, pilots at Z +/-90 into both plates.",
        "Rev E puts the 30 mm X +/-90 bars of the top loop and the bottom ladder directly on the cradle edges. Each "
        "cradle plus its two bars is now one closed transverse ring, the Phantom-style hoop, and the cradle joints "
        "(+/-90, +/-90) pass through the bars.",
        "Because the cradle sits under those bars across their full width (Z +/-105), nothing can hang below the bars: "
        "the foam bolts stay at (+/-120, +/-80) beside the outer windows. Checked in 3D with a D12 x 15 nut envelope: "
        f"{M3['rejected_foam_bolt_90_60_nut_vs_cradle_mm3']:.0f} mm3 overlap at (90, 60), none at (120, 80).",
        "No mid-deck, no cross-braces: electronics and battery live in the tubes; shear in the box is carried by the "
        "rim-to-bar corners of the loop and ladder, the side panels and the clamped aluminium tubes.",
        "Thin walls above the 4 in hole (7.2 mm) and below the 3 in hole (8.3 mm) are inherited from Rev B (fixed tube "
        "centres, fixed 240 panel height). Check them with a 2 g handling load on the tubes.",
    ]
    paragraph(fig, x, y - .025, "\n\n".join(notes), width=70, size=8.5)
    title_block(fig, "P5 Cradle (Rev C geometry)", 2, "DXF: dxf/P5_Cradle_RevC_unchanged.dxf")
    return fig


def sheet_checks(index, total):
    fig = page("Fixed interfaces, checks and risks", "What Rev E was built around, what was verified automatically "
               "(2D and 3D), and what to look at in SolidWorks Simulation.", index, total)
    c = M["corridors"]; o = M["outline"]
    x, y = .035, .85
    fig.text(x, y, "FIXED INTERFACES (unchanged from Rev D)", fontsize=10, weight="bold", color=TEAL)
    lines = [
        "tubes          4 in: Y 187, OD 114.3, hole D117, X +/-169.25   3 in: Y 67, OD 88.9, hole D92, X +/-165.4",
        "cradles        X +/-90, 210 x 240, joints (+/-90, +/-90) D4.8 in both plates, pilots D3.2 x 24",
        "corner panels  50 wide at 45 deg, centres (+/-160, +/-105); slotted T200 mount from Y 132.7 (+20 travel)",
        "               plate joints (+/-166.12, +/-89.90), (+/-144.90, +/-111.12)",
        "vertical T200  foot (0, 150, +/-130) on the side panel; D6.6 + 4 x D3.4 on D19; duct axis Z +/-179",
        "side panels    240 x 240, Z 117.3..130, plate joints at X +/-50 and +/-95, Z +/-123.65 (Rev D change)",
        "other holes    foam M6 (+/-120, +/-80); handle (0, +/-65); tether (-172, +/-40); skids (+/-70, +/-105) D5.5",
        "               ballast slots 6.6 x 116.6 at Z +/-85; ballast strip |X| < 82, Z 70..100 kept solid",
        "envelope       plates 12.7 at Y 0..12.7 and 252.7..265.4; foam |X| 30..148, |Z| < 115, Y 265.4..295.4",
    ]
    y = mono(fig, x, y - .022, lines, size=7.8)
    fig.text(x, y - .012, "AUTOMATED CHECKS  (build_revE_cage_sketch.py -> metrics.json, build_revE_3d.py -> metrics_3d.json)",
             fontsize=10, weight="bold", color=TEAL)
    chk = []
    for n in ("P1_BottomLadder", "P2_TopLoop", "P3_SidePanel", "P4_CornerPanel", "P5_Cradle"):
        p = M["parts"][n]
        thin = "none" if not p["thin_regions_under_web"] else \
            "; ".join(f"{a:.0f}mm2 at ({xx:.0f},{zz:.0f})" for a, xx, zz in p["thin_regions_under_web"][:2])
        he = "n/a" if p["hole_edge_min"] >= 999 else f"{p['hole_edge_min']:.1f}"
        chk.append(f"{n:<16} webs<12: {thin:<34} hole edge min {he:>5} (req 2xD)  DXF area diff "
                   f"{p['dxf']['area_diff_pct']:+.3f}%  max outline dev {p['dxf']['outline_max_deviation_mm']} mm")
    vent = vent_check("P2_TopLoop")
    chk += [
        f"windows          rectangles, corners R15 (exact arcs in the DXF); window to hole min "
        f"{min(M['parts'][n]['windows']['min_web_window_to_hole_mm'] for n in ('P1_BottomLadder', 'P2_TopLoop'))} mm (rule 12); "
        f"rim min {min(M['parts'][n]['windows']['min_rim_mm'] for n in ('P1_BottomLadder', 'P2_TopLoop'))} mm",
        f"vent (top loop)  windows under the foam: {', '.join(f'{n} ({a} mm2 outside the foam)' for n, a in vent)} -> 0 sealed",
        f"outline          380 x 270, R60 corners, R60 scallops 16 deep, R10 blends; corner-panel overhang "
        f"{o['corner_face_overhang_min_mm']}..{o['corner_face_overhang_max_mm']} mm; side panels covered except |X| < "
        f"{o['side_panel_uncovered_at_scallop_abs_x_below_mm']} at the scallops (as Rev D)",
        f"corridors        plates in vertical D120 corridor: {c['plate_in_vertical_corridor_S_mm2']} mm2; "
        f"corner corridor to side panel {c['corner_corridor_to_side_panel_min_radial_mm']} mm radial (60 req., Rev D as-is)",
        f"3D solids        12 bodies valid; frame total {M3['frame_hdpe_kg_3d']} kg vs 2D {M['frame_hdpe_kg']['revE']} kg; "
        f"bbox X {M3['bbox'][0]}..{M3['bbox'][1]}, Y {M3['bbox'][2]}..{M3['bbox'][3]}, Z {M3['bbox'][4]}..{M3['bbox'][5]}",
        f"3D clashes       frame-frame and frame vs tubes / thrusters / foam > 1 mm3: {len(M3['clashes_over_1mm3'])} "
        f"(self-test: a 5 mm overlap reads {M3['clash_selftest_mm3'] / 1000:.0f} cm3)",
        f"nut envelopes    D12 x 15 under every top-loop bolt and above every skid screw vs frame, tubes, thrusters, "
        f"ballast: {len(M3['nut_envelope_clashes'])} clashes",
        f"rejected         foam bolt at (+/-90, +/-60): nut envelope hits the cradle top flange "
        f"({M3['rejected_foam_bolt_90_60_nut_vs_cradle_mm3']:.0f} mm3) -> bolts kept at (+/-120, +/-80)",
        "cradle thin      7.2 / 8.3 mm walls at the tube holes are Rev B/C geometry, flagged, not changed.",
    ]
    y = mono(fig, x, y - .036, chk, size=7.6)
    fig.text(x, y - .012, "RISKS TO CHECK IN SOLIDWORKS SIMULATION", fontsize=10, weight="bold", color=TEAL)
    risks = [
        "1. Top-loop stiffness under the handle lift: 130 N at (0, +/-65) on the 40 mm rib, tube and thruster masses on "
        "the cradles, fixtures at the handle. The 40 mm rib runs between two 190 mm windows and meets the rest of the "
        "plate only at the scallops; Rev D had a full plate here. Look at rib deflection and rim stress; if soft, widen the rib to 50.",
        "2. Top-loop rim next to the scallops: the 30 mm rim wrapping the R60 scallop carries the rib load out to the "
        "side-panel screws at X +/-50 and takes the vertical-thruster reaction where the side panel pushes on the plate. "
        "Check stress at the R10 blends and the R15 window corners next to them.",
        "3. Corner-panel screw pull-out: 120 N proof at 45 deg on each corner panel goes into the loop and ladder "
        "through 2 + 2 #8 screws in 24 mm pilots. The plate there is 35+ mm of solid (Rev D 15), but check pull-out per screw.",
        "4. Foam bolts (low): kept at (+/-120, +/-80) on the solid band beside W2/W3 with 12.7 mm web; check the band "
        "under foam buoyancy plus a 2 g handling load.",
    ]
    y = paragraph(fig, x, y - .036, "\n".join(risks), width=150, size=8.5)
    fig.text(x, y - .03, "FLAG TO THE TEAM", fontsize=10, weight="bold", color=ORANGE)
    paragraph(fig, x, y - .054,
              "1. Side-panel pilots at X +/-50 and +/-95 (Rev C: 0 and +/-100) and side panels 240 long (was 250). "
              "Carried over from Rev D, still to be agreed.\n"
              "2. Foam blocks: no change. Bolts stay at (+/-120, +/-80); the (+/-90, +/-60) move proposed in the last "
              "handoff is withdrawn (cradle flange under the bar).", width=150, size=8.5)
    return fig


# ------------------------------------------------------------------ README
EXPLANATION = """**Why a cage.** Rev D's plates were mostly solid lattice: slow to model, slow to cut, and the heaviest Rev yet
(3.48 kg). A Phantom-L6-style cage (open loops joined by a few straight bars) is simpler in SolidWorks and on the
router, and lighter. A full-height side ring was rejected: at mid-height it would run through the corner thruster
ducts (Y 84..181). So Rev D's side panels, corner panels, cradles and skids stay, and only the two plates change.

**What changed.** The top plate becomes a top loop and the bottom plate a bottom ladder. Both are a 380 x 270
rectangle with R60 corners and two R60 scallops for the vertical thrusters: no equation curve, every edge is a line or
an arc. Each has four rectangular windows with R15 corners, a centre rib or bar, and 30 mm bars at X +/-90 that sit on
the cradles. Every joint, tube seat, thruster mount and bolt hole is at its Rev D position. Frame HDPE drops from
3.48 to 3.39 kg (Rev C 3.13).

**Foam bolts.** The last handoff moved them to (+/-90, +/-60) on the bars. That can't be built: the cradle top
flange sits right under the bar, so there is no room for the nut (3D check: 1,685 mm3 overlap). They stay at
(+/-120, +/-80), and the two outer top windows stop at Z +/-64 so the bolts keep 12.7 mm of web. The
foam blocks don't change.

**Check in SolidWorks Simulation.** (1) Top-loop stiffness under the handle lift: the 40 mm rib runs between
two 190 mm windows, where Rev D had a full plate. (2) The rim next to the scallops, which carries that load to
the side-panel screws and takes the vertical-thruster reaction. (3) Corner-panel screw pull-out at 120 N proof."""


def write_readme():
    t = M["frame_hdpe_kg"]
    rows = "\n".join(f"| {r['part']} | {r['qty']} | {r['revE_each_kg']:.3f} | {r['revD_each_kg']:.3f} | "
                     f"{r['revC_each_kg']:.3f} | {round((r['revE_each_kg'] - r['revD_each_kg']) * r['qty'], 3):+.3f} |"
                     for r in M["mass_table"])
    md = f"""# ARGUS V1 Rev E cage frame sketch ({b.DATE})

Design proposal: Rev D with the two plates opened into a **top loop** and a **bottom ladder** (Phantom L6 style), every
part given its 12.7 mm in 3D. Sheets + 1:1 DXFs for a native SolidWorks rebuild. Not a fabrication release.
Rev B / C / D files are untouched.

## Files
- `ARGUS_V1_RevE_Cage_Sketch_Sheets.pdf`: all 7 sheets; `sheet_00_overview.png` .. `sheet_06_checks.png`: the same, one PNG each.
- `iso_revE.png` (frame + tubes + thrusters), `iso_revE_frame.png`, `iso_revD.png`, `top_revE.png`: renders of the 3D model.
- `ARGUS_V1_RevE_Cage_Sketch.step` (frame + reference tubes, thrusters, foam) and `ARGUS_V1_RevE_Frame_Only.step`:
  faceted reference solids in world coordinates (X forward, Y up, Z starboard). Use them to check fit; model the parts
  natively from the sheets and DXFs.
- `index.html` + `viewer/*.json`: 3D viewer with a Rev D / Rev E toggle. Serve the folder
  (`.claude/launch.json` entry `reve-cage`, port 8767) and open it in a browser.
- `dxf/P1_BottomLadder_RevE.dxf`, `dxf/P2_TopLoop_RevE.dxf`, `dxf/P3_SidePanel_RevE.dxf`, `dxf/P4_CornerPanel_RevE.dxf`,
  `dxf/P5_Cradle_RevE.dxf` (+ `P5_Cradle_RevC_unchanged.dxf`): 1:1, mm, layers OUTLINE / CUTOUTS / HOLES.
- `metrics.json` (2D: every cutout and hole, checks, mass table), `metrics_3d.json` (3D: mass, clashes, nut envelopes).

Scripts in `v1/cad/` (run with `Deliverables/ARGUS_3D_CAD/.venv`, in this order): `build_revE_cage_sketch.py` (2D parts,
checks, DXFs), `build_revE_3d.py` (12.7 mm solids, STEP, viewer meshes, clash check; ends with `os._exit` because the
interpreter segfaults on exit), `render_revE_iso.py` (headless Chrome screenshots of the viewer; needs network for the
three.js CDN), `make_revE_sheets.py` (this sheet set and README).

## Mass (HDPE 955 kg/m3, 12.7 mm)
| Part | Qty | Rev E each kg | Rev D each kg | Rev C each kg | E - D total kg |
|---|---|---|---|---|---|
{rows}
| **Frame total** | | **{t['revE']:.2f}** | **{t['revD']:.2f}** | **{t['revC']:.2f}** | **{t['revE'] - t['revD']:+.2f}** |

3D check: the CadQuery solids weigh {M3['frame_hdpe_kg_3d']} kg (2D {t['revE']:.2f}). Rev B was {t['revB']:.2f} kg.

## Explanation
{EXPLANATION}

## Flag to the team
1. Side-panel pilots at X +/-50 and +/-95 (Rev C: 0 and +/-100) and side panels 240 long (was 250). Carried over from Rev D.
2. Foam blocks: **no change**. Bolts stay at (+/-120, +/-80); the (+/-90, +/-60) move from the last handoff is withdrawn.

## Checks run
- 2D (shapely): webs >= 12 mm on P1-P4 (P5 keeps its Rev B 7.2 / 8.3 mm tube-hole walls), hole edge >= 2 x dia
  (min {min(M['parts'][n]['hole_edge_min'] for n in ('P1_BottomLadder', 'P2_TopLoop')):.1f} mm vs 9.6 for D4.8), window corners R15 / boss blends R6, every top window
  vents past a foam edge, DXF round trip within 0.02 % area.
- 3D (CadQuery): 12 valid solids; no frame-frame or frame vs tube / thruster / foam overlap > 1 mm3 (with a self-test
  that a 5 mm overlap is caught); D12 x 15 nut envelopes under every top-loop bolt and above the skid screws clear the
  frame, tubes, thrusters and ballast; 3D mass = 2D mass.

## Sheets
00 overview (iso renders, plan views, mass) / 01 P1 bottom ladder / 02 P2 top loop / 03 P3 side panel (Rev D) /
04 P4 corner panel (Rev D) / 05 P5 cradle / 06 interfaces, checks, risks.
"""
    (OUT / "README.md").write_text(md, encoding="utf-8")


def main():
    sheets = [("sheet_00_overview", sheet_overview), ("sheet_01_P1_BottomLadder", sheet_bottom_ladder),
              ("sheet_02_P2_TopLoop", sheet_top_loop), ("sheet_03_P3_SidePanel", S.sheet_side),
              ("sheet_04_P4_CornerPanel", sheet_corner), ("sheet_05_P5_Cradle", sheet_cradle),
              ("sheet_06_checks", sheet_checks)]
    total = len(sheets)
    with PdfPages(OUT / "ARGUS_V1_RevE_Cage_Sketch_Sheets.pdf") as pdf:
        for i, (name, fn) in enumerate(sheets):
            fig = fn(i, total)
            fig.savefig(OUT / f"{name}.png", dpi=110)
            pdf.savefig(fig)
            plt.close(fig)
            print("wrote", name)
    write_readme()
    words = len(EXPLANATION.replace("**", "").split())
    print("wrote README.md; explanation words:", words)


if __name__ == "__main__":
    main()
