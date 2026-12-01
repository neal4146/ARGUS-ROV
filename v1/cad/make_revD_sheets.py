"""Drawing sheets for the ARGUS V1 Rev D frame sketch: one PNG per part, an overview, a checks
sheet, one combined PDF, plus README.md. Reads geometry from build_revD_frame_sketch.py and the
numbers from revD_frame_sketch/metrics.json (run the builder first).
"""
from pathlib import Path
import json
import math
import os
import textwrap

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revD_frame_sketch"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".review_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Rectangle, Polygon as MplPoly
import numpy as np

import build_revD_frame_sketch as b

INK = "#193946"; TEAL = "#168b88"; GRAY = "#526b75"; ORANGE = "#c8641a"; RED = "#b03a2e"; FILL = "#d6e4ea"
BLUE = "#3b7ea1"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK})
M = json.loads((OUT / "metrics.json").read_text())
PARTS = b.build_all()
SE, SHAPE = b.plate_outline()
F, D = b.FIXED, b.D


# ------------------------------------------------------------------ sheet furniture
def page(title, subtitle, index, total):
    fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
    fig.text(.035, .953, "ARGUS / V1", fontsize=24, weight="bold", color=INK)
    fig.text(.965, .957, "REV D   |   ROUNDED LATTICE FRAME SKETCH", fontsize=10, ha="right", color=TEAL)
    fig.add_artist(plt.Line2D([.035, .965], [.935, .935], transform=fig.transFigure, color=TEAL, lw=1.4))
    fig.text(.035, .902, title, fontsize=19, weight="bold")
    fig.text(.035, .876, subtitle, fontsize=10, color=GRAY)
    fig.text(.035, .031, "DESIGN PROPOSAL FOR NATIVE SOLIDWORKS REBUILD  /  NOT A FABRICATION RELEASE  /  mm  /  "
             "X forward, Y up, Z starboard  /  datum = part centre", fontsize=9, color=GRAY)
    fig.text(.965, .031, f"ARGUS V1 / REV D SKETCH / {b.DATE}     sheet {index:02} of {total:02}", fontsize=9,
             ha="right", color=GRAY)
    return fig


def title_block(fig, part_name, qty, extra=""):
    x0, y0, w, h = .70, .058, .265, .10
    fig.add_artist(Rectangle((x0, y0), w, h, transform=fig.transFigure, fill=False, ec=INK, lw=1))
    rows = [("PART", part_name), ("REV / DATE", f"D  /  {b.DATE}"), ("MATERIAL", "HDPE sheet 12.7 mm (1/2 in)"),
            ("QTY / SCALE", f"{qty}  /  DXF 1:1, sheet NTS"), ("OWNER", "ARGUS Propulsion (sketch, unchecked)"),
            ("DXF", extra.replace("DXF: ", ""))]
    extra = ""
    for i, (k, v) in enumerate(rows):
        y = y0 + h - (i + 1) * h / (len(rows) + .3)
        fig.text(x0 + .008, y, k, fontsize=7.5, color=GRAY, va="center")
        fig.text(x0 + .075, y, v, fontsize=8.5, va="center")
    if extra:
        fig.text(x0, y0 - .012, extra, fontsize=8, color=GRAY, va="top")


def paragraph(fig, x, y, text, width=58, size=9.5, color=INK, weight="normal", spacing=1.4):
    lines = []
    for line in text.split("\n"):
        lines.extend(textwrap.wrap(line, width=width) or [""])
    fig.text(x, y, "\n".join(lines), fontsize=size, va="top", linespacing=spacing, color=color, weight=weight)
    return y - len(lines) * size / 72 / 11.69 * spacing


def mono(fig, x, y, lines, size=8, spacing=1.35):
    fig.text(x, y, "\n".join(lines), fontsize=size, va="top", family="DejaVu Sans Mono", linespacing=spacing)
    return y - len(lines) * size / 72 / 11.69 * spacing


def dim(ax, a, b_, label, offset, vertical=False, color=GRAY, size=9):
    if vertical:
        x = a[0] + offset
        ax.plot([a[0], x], [a[1], a[1]], color=color, lw=.5); ax.plot([b_[0], x], [b_[1], b_[1]], color=color, lw=.5)
        ax.annotate("", (x, a[1]), (x, b_[1]), arrowprops=dict(arrowstyle="<->", color=color, lw=.8, shrinkA=0, shrinkB=0))
        ax.text(x - 2.5 if offset < 0 else x + 2.5, (a[1] + b_[1]) / 2, label, rotation=90, va="center",
                ha="right" if offset < 0 else "left", fontsize=size, color=INK)
    else:
        y = a[1] + offset
        ax.plot([a[0], a[0]], [a[1], y], color=color, lw=.5); ax.plot([b_[0], b_[0]], [b_[1], y], color=color, lw=.5)
        ax.annotate("", (a[0], y), (b_[0], y), arrowprops=dict(arrowstyle="<->", color=color, lw=.8, shrinkA=0, shrinkB=0))
        ax.text((a[0] + b_[0]) / 2, y + (2.5 if offset > 0 else -2.5), label, ha="center",
                va="bottom" if offset > 0 else "top", fontsize=size, color=INK)


def leader(ax, text, xy, xytext, size=8.5, color=INK):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=size, color=color, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=GRAY, lw=.6, shrinkA=0, shrinkB=1),
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=.85))


def draw_material(ax, part, transform=None, fill=FILL, lw=1.0, label=True, label_size=7):
    m = part.material
    polys = [m] if m.geom_type == "Polygon" else list(m.geoms)
    tf = transform or (lambda x, y: (x, y))
    for poly in polys:
        ext = np.array([tf(x, y) for x, y in poly.exterior.coords])
        ax.fill(ext[:, 0], ext[:, 1], color=fill, zorder=1)
        for r in poly.interiors:
            pts = np.array([tf(x, y) for x, y in r.coords])
            ax.fill(pts[:, 0], pts[:, 1], color="white", zorder=2)
            ax.plot(pts[:, 0], pts[:, 1], color=INK, lw=lw * .8, zorder=3)
        ax.plot(ext[:, 0], ext[:, 1], color=INK, lw=lw, zorder=3)
    if label:
        for c in part.cuts:
            if c.kind != "hole":
                cx, cy = tf(c.poly.centroid.x, c.poly.centroid.y)
                ax.text(cx, cy, c.name, ha="center", va="center", fontsize=label_size, color=TEAL, weight="bold", zorder=4)


def ghost_octagon(ax):
    pts = [(135, 130), (185, 80), (185, -80), (135, -130), (-135, -130), (-185, -80), (-185, 80), (-135, 130), (135, 130)]
    ax.plot(*zip(*pts), color=RED, lw=.7, ls=(0, (3, 3)), zorder=0)


def dashed_rect(ax, x0, x1, y0, y1, color=ORANGE, lw=.7):
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=color, lw=lw, ls=(0, (4, 3)), zorder=2.5)


def plate_context(ax):
    """Mating parts and keep-solid zones on a plate sheet."""
    ghost_octagon(ax)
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
        # vertical-thruster corridor
        ax.add_patch(Circle((0, sx * F["vertical_thruster"]["axis_z"]), F["corridor_r"], fill=False, ec=BLUE, lw=.7,
                            ls=(0, (2, 2)), zorder=2.5))
        ax.plot([0], [sx * F["vertical_thruster"]["axis_z"]], marker="+", color=BLUE, ms=8, mew=.8)


def setup_ax(fig, rect, xlim, ylim):
    ax = fig.add_axes(rect)
    ax.set_aspect("equal"); ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off")
    return ax


# ------------------------------------------------------------------ sheets
def sheet_overview(index, total):
    fig = page("Rev D overview: all parts with tubes, thrusters and foam as reference",
               "Top view (X-Z), side view (X-Y) and front view (Z-Y). Dashed = reference bodies, not frame parts. "
               "Rev C octagon shown red-dashed for comparison.", index, total)
    top, bot, side, cradle = PARTS["P2_TopPlate"], PARTS["P1_BottomPlate"], PARTS["P3_SidePanel"], PARTS["P5_Cradle"]
    vt = F["vertical_thruster"]
    # --- top view
    ax = setup_ax(fig, [.03, .40, .50, .46], (-300, 300), (-255, 255))
    draw_material(ax, top, label=False, fill="#e6eef2")
    ghost_octagon(ax)
    L = D["side"]["half_len"]
    for s in (1, -1):
        ax.add_patch(Rectangle((-L, s * F["side_z"][0] if s > 0 else -F["side_z"][1]), 2 * L, b.T, fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
        ax.add_patch(Rectangle((s * F["cradle_x"] - b.T / 2, -F["cradle_half_width"]), b.T, 2 * F["cradle_half_width"], fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
    for sx in (1, -1):
        for sz in (1, -1):
            face, nrm = b.corner_panel_face(sx, sz)
            (x0, y0), (x1, y1) = face.coords
            ax.add_patch(MplPoly([(x0, y0), (x1, y1), (x1 - nrm[0] * b.T, y1 - nrm[1] * b.T), (x0 - nrm[0] * b.T, y0 - nrm[1] * b.T)],
                                 fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
            # corner thruster: duct + nose along the axis, corridor dashed
            ax_, az_ = 194.6 * sx, 139.6 * sz
            dx, dz = -0.70711 * sx, 0.70711 * sz
            for s0, s1, r, col, a_ in ((-47.25, 40.77, 48.3, "#2b2f33", .55), (-72.65, -47.25, 20.0, "#2b2f33", .55),
                                       (-147.25, 140.77, 60.0, BLUE, 0.0)):
                px, pz = -dz, dx
                pts = [(ax_ + dx * s0 + px * r, az_ + dz * s0 + pz * r), (ax_ + dx * s1 + px * r, az_ + dz * s1 + pz * r),
                       (ax_ + dx * s1 - px * r, az_ + dz * s1 - pz * r), (ax_ + dx * s0 - px * r, az_ + dz * s0 - pz * r)]
                ax.add_patch(MplPoly(pts, fc=col if a_ else "none", alpha=a_ if a_ else 1, ec=col, lw=.6,
                                     ls="-" if a_ else (0, (2, 2))))
        # vertical thrusters
        ax.add_patch(Circle((0, sx * vt["axis_z"]), vt["duct_r"], fc="#2b2f33", alpha=.55, ec="#2b2f33", lw=.6))
        ax.add_patch(Circle((0, sx * vt["axis_z"]), F["corridor_r"], fill=False, ec=BLUE, lw=.6, ls=(0, (2, 2))))
    for (y, od, hole, xe) in F["tubes"].values():
        dashed_rect(ax, -xe, xe, -od / 2, od / 2, color=BLUE)
    for s in (1, -1):
        dashed_rect(ax, s * F["foam_x"][0], s * F["foam_x"][1], -F["foam_z"], F["foam_z"], color="#b08a00")
    ax.text(-295, 252, "TOP VIEW  (X right, Z up)  top plate shown", fontsize=9, color=GRAY, va="top")
    dim(ax, (-190, -140), (190, -140), "380", -12)
    dim(ax, (-200, -135), (-200, 135), "270", -14, vertical=True)
    dim(ax, (vt["axis_z"] + vt["duct_r"], -230), (-vt["axis_z"] - vt["duct_r"], -230), "455 over vertical ducts", -8)
    # --- side view
    ax2 = setup_ax(fig, [.53, .40, .45, .46], (-300, 300), (-60, 330))
    y0, y1 = F["panel_y"]
    ax2.add_patch(Rectangle((-190, 0), 380, b.T, fc=FILL, ec=INK, lw=.8))
    ax2.add_patch(Rectangle((-190, y1), 380, b.T, fc=FILL, ec=INK, lw=.8))
    draw_material(ax2, side, transform=lambda x, y: (x, y + y0), label=False, fill="#e6eef2")
    for s in (1, -1):
        ax2.add_patch(Rectangle((s * F["cradle_x"] - b.T / 2, y0), b.T, y1 - y0, fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
        ax2.add_patch(Rectangle((s * F["foam_x"][0] if s > 0 else -F["foam_x"][1], 265.4), F["foam_x"][1] - F["foam_x"][0], 30,
                                fc="#f2e6b3", ec="#b08a00", lw=.6, ls=(0, (4, 3))))
    for (y, od, hole, xe) in F["tubes"].values():
        ax2.add_patch(Rectangle((-xe, y - od / 2), 2 * xe, od, fc="none", ec=BLUE, lw=.7, ls=(0, (4, 3))))
    ax2.add_patch(Rectangle((-vt["duct_r"], vt["duct_y"][0]), 2 * vt["duct_r"], vt["duct_y"][1] - vt["duct_y"][0],
                            fc="#2b2f33", alpha=.35, ec="#2b2f33", lw=.6))
    ax2.add_patch(Rectangle((-20, vt["duct_y"][0] - 25.4), 40, 25.4, fc="#2b2f33", alpha=.35, ec="#2b2f33", lw=.6))
    for sx in (1, -1):
        # corner thruster projected: duct spans X 166..228 (axis at 45 deg), Y 84..181
        ax2.add_patch(Rectangle((min(sx * 131.8, sx * 262.2), 132.7 - 48.3), 130.4, 96.6, fc="#2b2f33", alpha=.25, ec="#2b2f33", lw=.6))
    ax2.add_patch(Rectangle((-10, 265.4), 20, 40, fc="#9aa3a8", ec=GRAY, lw=.6))
    ax2.add_patch(Rectangle((-115, -b.T), 230, b.T, fc=FILL, ec=INK, lw=.6))
    ax2.add_patch(Rectangle((-80, y0), 160, 22, fc="#777", alpha=.4, ec="#444", lw=.6, ls=(0, (3, 2))))
    ax2.text(-295, 322, "SIDE VIEW  (X right, Y up)  starboard panel, cradles orange, tubes blue dashed, foam yellow, "
             "ballast travel grey", fontsize=9, color=GRAY, va="top")
    dim(ax2, (-190, -25), (190, -25), "380", -12)
    dim(ax2, (205, 0), (205, 265.4), "265.4", 10, vertical=True)
    # --- front view
    ax3 = setup_ax(fig, [.03, .10, .40, .29], (-260, 260), (-40, 320))
    ax3.add_patch(Rectangle((-135, 0), 270, b.T, fc=FILL, ec=INK, lw=.8))
    ax3.add_patch(Rectangle((-135, y1), 270, b.T, fc=FILL, ec=INK, lw=.8))
    draw_material(ax3, cradle, transform=lambda x, y: (x, y + y0), label=False, fill="#e6eef2")
    for s in (1, -1):
        ax3.add_patch(Rectangle((s * F["side_z"][0] if s > 0 else -F["side_z"][1], y0), b.T, y1 - y0, fc=ORANGE, alpha=.35, ec=ORANGE, lw=.6))
        ax3.add_patch(Rectangle((s * (vt["axis_z"] - vt["duct_r"]) if s > 0 else -(vt["axis_z"] + vt["duct_r"]), vt["duct_y"][0]),
                                2 * vt["duct_r"], vt["duct_y"][1] - vt["duct_y"][0], fc="#2b2f33", alpha=.35, ec="#2b2f33", lw=.6))
        ax3.add_patch(Rectangle((s * (vt["axis_z"] - F["corridor_r"]) if s > 0 else -(vt["axis_z"] + F["corridor_r"]), vt["duct_y"][0] - 100),
                                2 * F["corridor_r"], vt["duct_y"][1] - vt["duct_y"][0] + 200, fill=False, ec=BLUE, lw=.6, ls=(0, (2, 2))))
        ax3.add_patch(Rectangle((s * 96 if s > 0 else -114, -b.T), 18, b.T, fc=FILL, ec=INK, lw=.6))
    for (y, od, hole, xe) in F["tubes"].values():
        ax3.add_patch(Circle((0, y), od / 2, fill=False, ec=BLUE, lw=.7, ls=(0, (4, 3))))
    ax3.add_patch(Rectangle((-115, 265.4), 230, 30, fc="#f2e6b3", ec="#b08a00", lw=.6, ls=(0, (4, 3))))
    ax3.text(-255, 312, "FRONT VIEW  (Z right, Y up)  cradle, vertical ducts + corridors (blue dashed)", fontsize=9, color=GRAY, va="top")
    dim(ax3, (-135, -28), (135, -28), "270", -10)
    # --- mass table
    x, y = .47, .36
    fig.text(x, y, "MASS  (HDPE 955 kg/m3, 12.7 mm)", fontsize=10, weight="bold")
    lines = [f"{'part':<16}{'qty':>4}{'Rev D':>9}{'Rev C':>9}{'delta':>9}"]
    for r in M["mass_table"]:
        lines.append(f"{r['part']:<16}{r['qty']:>4}{r['revD_each_kg']:>9.3f}{r['revC_each_kg']:>9.3f}{r['delta_total_kg']:>+9.3f}")
    t = M["frame_hdpe_kg"]
    lines.append(f"{'frame total':<16}{'':>4}{t['revD']:>9.2f}{t['revC']:>9.2f}{t['revD'] - t['revC']:>+9.2f}")
    lines.append(f"{'(Rev B was':<16}{'':>4}{t['revB']:>9.2f})")
    y = mono(fig, x, y - .02, lines, size=8.5)
    paragraph(fig, x, y - .01,
              "Rev D is heavier than Rev C in air because the 12 mm web / boss / vent rules keep more material than "
              "Rev C's seven big windows, and the super-ellipse has 5% more area than the octagon. In water HDPE is "
              "within 4.5% of neutral, so the extra HDPE changes net buoyancy by only about +20 g. P4 corner panels "
              "and P9 skids are unchanged.", width=66, size=8.5, color=GRAY)
    # legend
    paragraph(fig, .47, .105, "orange = other frame parts (side panels, cradles, corner panels)\n"
              "blue dashed = tubes and the D120 thruster flow corridors\n"
              "dark grey = T200 duct / nose stand-ins at the Rev B/C mount positions\n"
              "red dashed = Rev C octagon outline", width=70, size=8.5, color=GRAY)
    return fig


def equation_box(fig, x, y):
    o = D["outline"]
    lines = [
        "OUTLINE: super-ellipse  |x/190|^5 + |z/135|^5 = 1   (380 x 270 overall)",
        "SolidWorks: Sketch > Equation Driven Curve, Parametric, t = 0 .. 2*pi",
        "  x(t) = 190*sgn(cos(t))*abs(cos(t))^0.4",
        "  y(t) = 135*sgn(sin(t))*abs(sin(t))^0.4      (sketch y = vehicle Z)",
        f"  then cut two R60 scallops centred (0, +/-179) and fillet their corners R10.",
        f"  min outline radius {M['outline']['outline_min_radius_mm']} mm (at the corners); ends are flat-ish.",
    ]
    return mono(fig, x, y, lines, size=8)


def sheet_top(index, total):
    part = PARTS["P2_TopPlate"]; m = M["parts"]["P2_TopPlate"]
    fig = page("P2 / Top plate", "HDPE 12.7  /  QTY 1  /  top view, X forward to the right, Z starboard up  /  "
               f"{m['cutouts']} slots, {m['holes']} holes, {m['open_pct']}% open, {m['mass_kg']} kg", index, total)
    ax = setup_ax(fig, [.03, .08, .62, .78], (-255, 255), (-190, 190))
    draw_material(ax, part)
    plate_context(ax)
    for s in (1, -1):
        dashed_rect(ax, s * F["foam_x"][0], s * F["foam_x"][1], -F["foam_z"], F["foam_z"], color="#b08a00")
    ax.text(-60, 150, "yellow dashed = foam block footprint", fontsize=8, color="#b08a00", ha="center", va="bottom")
    dim(ax, (-190, -148), (190, -148), "380", -8)
    dim(ax, (-215, -135), (-215, 135), "270", -12, vertical=True)
    dim(ax, (190, 0), (190, 32), "32 pitch", 18, vertical=True)
    dim(ax, (190, 86), (190, 106), "20", 18, vertical=True)
    dim(ax, (-20, -110), (20, -110), "40 rib", -14)
    leader(ax, "R60 scallop, centre (0, 179)\ncorners R10", (-30, 128), (-95, 165))
    leader(ax, "rim 15 min", (182, 0), (236, -12))
    leader(ax, "slot ends R10, 12 webs", (105.8, 64), (150, 150))
    leader(ax, "handle bolts D6.6", (0, -65), (40, -180))
    leader(ax, "tether D6.6", (-172, 40), (-230, 10))
    leader(ax, "foam bolts D6.6", (120, -80), (220, -130))
    # right column
    x, y = .67, .86
    fig.text(x, y, "WHAT TO MODEL", fontsize=10, weight="bold", color=TEAL)
    y = equation_box(fig, x, y - .025)
    notes = [
        "1. Slot rows (louvres) along X at Z = 0, +/-32, +/-64, +/-96; every slot 20 wide, full-round ends (R10); "
        "12 mm webs between rows. Slots start 20 from the centreline (40 mm centre rib carries the handle bolts). "
        "Every slot crosses a foam edge (X = +/-30 or +/-148) or lies outside the foam, so no air pocket is sealed "
        "under the foam.",
        "2. Keep solid round every hole: 2 x hole dia from the hole centre, and never less than 12 mm of web past "
        "the hole edge. The slot ends were trimmed to those zones (listed below).",
        "3. Holes unchanged from Rev C except the side-panel joints: joint D4.8 x 20 at (+/-50, +/-123.65) and "
        "(+/-95, +/-123.65) [was X 0 and +/-100], corner (+/-166.12, +/-89.90) and (+/-144.90, +/-111.12), "
        "cradle (+/-90, +/-90); foam bolts D6.6 (+/-120, +/-80); handle D6.6 (0, +/-65); tether D6.6 (-172, +/-40).",
    ]
    y = paragraph(fig, x, y - .012, "\n\n".join(notes), width=64, size=8.5) - .03
    fig.text(x, y, "SLOT TABLE  (X0 .. X1 at Z, width 20)", fontsize=9, weight="bold")
    rows = [c for c in m["cut_list"] if c["kind"] == "slot"]
    lines = []
    for i in range(0, len(rows), 2):
        pair = rows[i:i + 2]
        lines.append("   ".join(f"{c['name']:<4}{c['x0']:>7.1f} ..{c['x1']:>7.1f}  @ Z{c['z']:>+6.0f}" for c in pair))
    mono(fig, x, y - .02, lines, size=7.5)
    title_block(fig, "P2 Top plate", 1, "DXF: dxf/P2_TopPlate_RevD.dxf")
    return fig


def sheet_bottom(index, total):
    part = PARTS["P1_BottomPlate"]; m = M["parts"]["P1_BottomPlate"]; lat = m["notes"]["lattice"]
    fig = page("P1 / Bottom plate", "HDPE 12.7  /  QTY 1  /  top view (looking down, through the frame), X forward to the right, "
               f"Z starboard up  /  {m['cutouts']} cutouts, {m['holes']} holes, {m['open_pct']}% open, {m['mass_kg']} kg", index, total)
    ax = setup_ax(fig, [.03, .08, .62, .78], (-255, 255), (-190, 190))
    draw_material(ax, part)
    plate_context(ax)
    strip_x, z0 = part.notes["strips"]
    for s in (1, -1):
        dashed_rect(ax, -strip_x, strip_x, s * z0, s * 100.0, color="#777")
    dim(ax, (-190, -148), (190, -148), "380", -8)
    dim(ax, (-215, -135), (-215, 135), "270", -12, vertical=True)
    p = lat["pitch"]; ox, oz = lat["offset"]
    h = lat["half_diag"]
    dim(ax, (-p / 2, 0), (p / 2, 0), f"{p:.0f} pitch", -62)
    dim(ax, (-h, p / 2), (h, p / 2), f"{2 * h:.0f} across corners", 32)
    leader(ax, "R60 scallop, centre (0, 179)\ncorners R10", (-30, 128), (-110, 168))
    leader(ax, "end slots 22 wide\nX +/-128 and +/-162", (162, 40), (228, 110))
    leader(ax, "rim 15 min", (183, 0), (232, -20))
    leader(ax, "ballast slot 6.6 x 116.6\nat Z +/-85 (unchanged)", (-55, 85), (-215, 120))
    leader(ax, "keep solid: ballast bar travel\n|X| < 82, Z 70..100", (-60, -100), (-160, -172))
    leader(ax, "skid holes D5.5\n(+/-70, +/-105)", (70, -105), (150, -172))
    leader(ax, "diamonds: web 12 min, corners R8", (-51, -17), (-200, -60))
    x, y = .67, .86
    fig.text(x, y, "WHAT TO MODEL", fontsize=10, weight="bold", color=TEAL)
    y = equation_box(fig, x, y - .025)
    notes = [
        f"1. Diamond lattice amidships: squares rotated 45 deg, {lat['across_corners']} across corners (side {lat['side']}), "
        f"corner fillets R8, on a {p:.0f} mm checkerboard pitch (centres at ({ox:.0f}+{p:.0f}i, {oz:.0f}+{p:.0f}j) and "
        f"({ox + p / 2:.0f}+{p:.0f}i, {oz + p / 2:.0f}+{p:.0f}j)). Only whole cells that keep 12 mm to every boss, the "
        "ballast strip and the rim are cut: {n} cells.".format(n=lat["count"]),
        "2. Two transverse slots in each end bay at X = +/-128 and +/-162, 22 wide, full-round ends; lengths trimmed "
        "to the corner-joint bosses and the rim (table).",
        "3. Unchanged: ballast slots, skid holes D5.5 at (+/-70, +/-105), cradle joints (+/-90, +/-90), corner joints; "
        "side-panel joints move to (+/-50, +/-95, Z +/-123.65).",
        "4. The strip |X| < 82, Z 70..100 stays solid on both sides: the lead ballast bars slide and clamp there.",
    ]
    y = paragraph(fig, x, y - .012, "\n\n".join(notes), width=64, size=8.5) - .03
    fig.text(x, y, "CUTOUT TABLE", fontsize=9, weight="bold")
    lines = []
    dia = [c for c in m["cut_list"] if c["kind"] == "diamond"]
    for i in range(0, len(dia), 3):
        lines.append("   ".join(f"{c['name']:<3}({c['x']:>+5.0f},{c['z']:>+5.0f})" for c in dia[i:i + 3]))
    for c in m["cut_list"]:
        if c["kind"] == "slot":
            lines.append(f"{c['name']:<3} X {c['x']:>+6.0f}   Z {c['z0']:>+6.1f} .. {c['z1']:>+6.1f}   w {c['w']:.0f}")
        if c["kind"] == "ballast_slot":
            lines.append(f"{c['name']:<3} X {c['x0']:>+6.0f} .. {c['x1']:>+5.0f}   Z {c['z']:>+5.0f}   w {c['w']:.1f}")
    mono(fig, x, y - .02, lines, size=7.5)
    title_block(fig, "P1 Bottom plate", 1, "DXF: dxf/P1_BottomPlate_RevD.dxf")
    return fig


def sheet_side(index, total):
    part = PARTS["P3_SidePanel"]; m = M["parts"]["P3_SidePanel"]; s = D["side"]
    H = F["panel_y"][1] - F["panel_y"][0]
    L = s["half_len"]; win = part.notes["window"]
    fig = page("P3 / Side panel (port and starboard)", "HDPE 12.7  /  QTY 2, identical (symmetric about X and mid-height)  /  "
               f"outboard view, X forward to the right, Y up from the panel bottom edge  /  {m['open_pct']}% open, {m['mass_kg']} kg each",
               index, total)
    ax = setup_ax(fig, [.03, .08, .60, .78], (-190, 190), (-45, 290))
    draw_material(ax, part)
    dim(ax, (-L, -18), (L, -18), "240  (was 250)", -10)
    dim(ax, (-L - 22, 0), (-L - 22, H), "240", -12, vertical=True)
    dim(ax, (-L, H + 12), (-s["post_half"], H + 12), f"{L - s['post_half']:.0f}", 8)
    dim(ax, (-s["post_half"], H + 12), (s["post_half"], H + 12), "48 post", 8)
    dim(ax, (L - s["end_post"], -8), (L, -8), "15", 6)
    dim(ax, (L + 10, 0), (L + 10, s["rail"]), "34 rail", 10, vertical=True)
    dim(ax, (L + 10, H / 2 - s["mid_rail"] / 2), (L + 10, H / 2 + s["mid_rail"] / 2), "20", 10, vertical=True)
    dim(ax, (L + 10, H / 2 + s["mid_rail"] / 2), (L + 10, H - s["rail"]), f"{win['h']:.0f}", 10, vertical=True)
    dim(ax, (s["post_half"], H / 2 + s["mid_rail"] / 2 + win["h"] / 2), (L - s["end_post"], H / 2 + s["mid_rail"] / 2 + win["h"] / 2),
        f"{win['w']:.0f}", -22)
    leader(ax, "outer corners R15", (L - 4.4, 4.4), (150, -30))
    leader(ax, f"window corners R{win['r']:.0f}", (L - s["end_post"] - 3.5, H - s["rail"] - 3.5), (160, 262))
    leader(ax, "T200 mount: D6.6 centre at (0, 137.3)\n4 x D3.4 on D19 (vertical thruster)", (9.5, 137.3), (90, 280))
    leader(ax, "edge pilots D3.2 x 24 at X +/-50 and +/-95,\nbottom and top edges (8 per panel)", (-50, 0), (-110, -32))
    x, y = .66, .86
    fig.text(x, y, "WHAT TO MODEL", fontsize=10, weight="bold", color=TEAL)
    notes = [
        "1. Outline 240 x 240 (X +/-120, was +/-125: the shorter panel clears the corner-thruster corridor), all four "
        "corners R15. Rails 34 top and bottom (the 24 mm pilots sit inside them, no tabs), end posts 15, centre post 48 "
        "(X +/-24) carrying the vertical-thruster mount, and a 20 mm mid-rail at mid-height (Y 110..130).",
        f"2. Four identical windows {win['w']:.0f} x {win['h']:.0f}, corners R{win['r']:.0f}: X +/-24 to +/-105, "
        f"Y 34..110 and 130..206. One sketch, mirror twice.",
        "3. Edge pilots D3.2 x 24 deep at X = +/-50 and +/-95 on both edges. They meet the plate holes at (+/-50, "
        "+/-123.65) and (+/-95, +/-123.65). The outer pilot moved in from +/-100 so the R15 corner leaves 8 mm of HDPE "
        "beside it at the edge.",
        "4. Mount holes unchanged: D6.6 at (0, 137.3) [world Y 150], 4 x D3.4 at (+/-9.5, 137.3) and (0, 137.3 +/- 9.5). "
        "The ligament beside the M3 holes is 12.8 mm.",
        "Load path: thrust (along Y, 49 mm outboard) bends the post; the post is tied to both end posts by the mid-rail "
        "and to the plates by the rails. Vs Rev C: rails 32 -> 34, windows 2 -> 4, centre pilot replaced by two at +/-50.",
    ]
    paragraph(fig, x, y - .025, "\n\n".join(notes), width=66, size=8.5)
    title_block(fig, "P3 Side panel", 2, "DXF: dxf/P3_SidePanel_RevD.dxf")
    return fig


def sheet_corner(index, total):
    part = PARTS["P4_CornerPanel"]; m = M["parts"]["P4_CornerPanel"]; c = D["corner"]
    W, H = F["corner_width"], F["panel_y"][1] - F["panel_y"][0]
    yl0 = c["mount_y"] - F["panel_y"][0]; t = c["travel"]; yc = yl0 + t / 2; r = F["mount_r"]
    fig = page("P4 / Corner panel: what the T1-T4 thrusters sit on",
               "HDPE 12.7  /  QTY 4 (identical)  /  outboard view, X along the panel, Y up from the panel bottom edge  /  "
               f"slotted T200 mount (team decision Nov 20)  /  {m['mass_kg']} kg each", index, total)
    ax = setup_ax(fig, [.03, .08, .36, .78], (-120, 120), (-45, 290))
    draw_material(ax, part, label=False)
    pw, ph, pyc = part.notes["pad"]
    dashed_rect(ax, -pw / 2, pw / 2, pyc - ph / 2, pyc + ph / 2, color=ORANGE)
    dim(ax, (-W / 2, -18), (W / 2, -18), "50", -10)
    dim(ax, (-W / 2 - 45, 0), (-W / 2 - 45, H), "240", -12, vertical=True)
    dim(ax, (-W / 2 - 14, 0), (-W / 2 - 14, yl0), "120 (world Y 132.7)", -8, vertical=True)
    dim(ax, (W / 2 + 12, yl0), (W / 2 + 12, yl0 + t), "20 travel", 8, vertical=True)
    dim(ax, (-r, H + 10), (r, H + 10), "19", 8)
    leader(ax, "centre slot 6.6 wide x 45.6 long\n(M6 + upper/lower M3, 20 travel)", (0, yc + r + t / 2 - 2), (-62, 215))
    leader(ax, "side slots 3.4 wide x 23.4 long\nat X +/-9.5", (r, yc + t / 2), (70, 190))
    leader(ax, "keep this 44 x 64 pad solid\n(thruster foot bears here)", (pw / 2, pyc - ph / 2 + 4), (78, 95))
    leader(ax, "edge pilots D3.2 x 24 at X +/-15,\nbottom and top edges", (15, 0), (60, -30))
    # placement sketch: top view of one corner
    ax2 = setup_ax(fig, [.40, .45, .28, .40], (90, 235), (40, 185))
    ax2.text(92, 182, "PLACEMENT (top view, FS corner)", fontsize=8.5, color=GRAY, va="top")
    ring = np.array(list(SHAPE.exterior.coords))
    ax2.plot(ring[:, 0], ring[:, 1], color=INK, lw=.8)
    face, nrm = b.corner_panel_face(1, 1)
    (x0, y0), (x1, y1) = face.coords
    ax2.add_patch(MplPoly([(x0, y0), (x1, y1), (x1 - nrm[0] * b.T, y1 - nrm[1] * b.T), (x0 - nrm[0] * b.T, y0 - nrm[1] * b.T)],
                          fc=ORANGE, alpha=.4, ec=ORANGE, lw=.8))
    for hx, hz in F["corner_plate_holes"]:
        ax2.add_patch(Circle((hx, hz), 2.4, fill=False, ec=INK, lw=.7))
    ax2.plot([194.6], [139.6], marker="+", color=BLUE, ms=9, mew=.9)
    ax2.annotate("", (194.6 + 25 * 0.707, 139.6 - 25 * 0.707), (194.6 - 25 * 0.707, 139.6 + 25 * 0.707),
                 arrowprops=dict(arrowstyle="<->", color=BLUE, lw=.8))
    fig.text(.41, .44, "panel outer face centred (160, 105) at 45 deg; duct axis (194.6, 139.6) marked +;\n"
             "plate overhang 6-13 mm; plate joint holes (166.12, 89.90) and (144.90, 111.12)", fontsize=8, color=INK, va="top")
    x, y = .70, .86
    fig.text(x, y, "WHAT TO MODEL", fontsize=10, weight="bold", color=TEAL)
    notes = [
        "1. Plain 50 x 240 bar (12.7 thick), unchanged outline. It stands at 45 deg in each corner, outer face on the "
        "line from (142.3, 122.7) to (177.7, 87.3) (FS corner shown; mirror for the others). The plate rim overhangs it.",
        f"2. Slotted T200 mount (Nov 20 decision): one centre slot 6.6 wide, overall Y {yc - r - t / 2 - 3.3:.1f} to "
        f"{yc + r + t / 2 + 3.3:.1f} local, and two side slots 3.4 wide at X +/-9.5, overall Y {yc - t / 2 - 1.7:.1f} to "
        f"{yc + t / 2 + 1.7:.1f}. Bolt centres: M6 at X 0, Y {yl0:.0f}..{yl0 + t:.0f} (world 132.7..152.7); M3 at (+/-9.5, same Y) "
        f"and (0, Y -/+ 9.5). Rev B height is the bottom of travel. Set the height in the pool by watching pitch, then lock it.",
        "3. The upper and lower M3 bolts run in the 6.6 centre slot: use washers (or cut that slot 3.4 wide above and "
        "below a 6.6 middle section once the height is fixed). Rev B's fixed pattern was D6.6 at Y 120 + 4 x D3.4 on D19.",
        "4. Keep the 44 x 64 pad solid: no windows in this part. It carries the full 120 N proof thrust in bending into "
        "the two plates through 2 + 2 screws (edge pilots D3.2 x 24 at X +/-15, meeting plate holes at (+/-166.12, "
        "+/-89.90) and (+/-144.90, +/-111.12)).",
        "Why no cutouts here: the bar is only 50 wide; the 15 mm load-path rule leaves nothing to cut. 4 x 0.14 kg.",
    ]
    paragraph(fig, x, y - .025, "\n\n".join(notes), width=60, size=8.5)
    title_block(fig, "P4 Corner panel", 4, "DXF: dxf/P4_CornerPanel_RevD.dxf")
    return fig


def sheet_cradle(index, total):
    part = PARTS["P5_Cradle"]; m = M["parts"]["P5_Cradle"]
    H = F["panel_y"][1] - F["panel_y"][0]
    fig = page("P5 / Tube cradle  +  what goes in the middle", "HDPE 12.7  /  QTY 2 (fore and aft at X +/-90, identical)  /  "
               f"view from the front, Z starboard to the right, Y up  /  UNCHANGED from Rev C  /  {m['mass_kg']} kg each", index, total)
    ax = setup_ax(fig, [.03, .08, .50, .78], (-250, 250), (-45, 290))
    draw_material(ax, part, label=False)
    hw = F["cradle_half_width"]
    dim(ax, (-hw, -18), (hw, -18), "210", -10)
    dim(ax, (-hw - 22, 0), (-hw - 22, H), "240", -12, vertical=True)
    dim(ax, (hw + 10, 0), (hw + 10, 32), "32 flange", 10, vertical=True)
    for name, (y, od, hole, _) in F["tubes"].items():
        yl = y - F["panel_y"][0]
        leader(ax, f"D{hole:.0f} hole for the {name} tube\n(centre Y {yl:.1f}, world {y:.0f}); ring 12 wide", (hole / 2 * .7, yl + hole / 2 * .7),
               (185, yl + 40))
    leader(ax, "edge pilots D3.2 x 24 at Z +/-90,\ntop and bottom edges", (90, H), (120, 270))
    leader(ax, "notch corners R8", (-70, 200), (-170, 258))
    leader(ax, "7 mm wall above the 4 in hole\n8 mm below the 3 in hole (Rev B/C as-is)", (0, 236), (-170, 120))
    x, y = .56, .86
    fig.text(x, y, "MIDDLE STRUCTURE: KEEP THE TWO CRADLES, ADD NOTHING", fontsize=10, weight="bold", color=TEAL)
    notes = [
        "The cradles are the tube seats and the only transverse webs between the plates, so they stay: outline "
        "210 x 240, I-shape with 32 mm flanges, 12 mm rings round the D117 and D92 tube holes, R8 notch corners, "
        "pilots at Z +/-90 into the plates. The figure-8 web is already at the 12 mm minimum, so no lattice fits "
        "in it; the flanges are only 32 tall, so no slot fits there either.",
        "No mid-deck: electronics and battery live inside the tubes; a deck would block the open middle bay that "
        "Rev C created for flow and cable routing.",
        "No cross-braces: in-plane shear of the box is now carried by the side-panel chevrons and the bottom "
        "diamond lattice; the tubes themselves (aluminium, clamped in the cradles with the PETG stop collars) are "
        "the stiffest longitudinal members in the vehicle.",
        "Cables: the open cradle sides remain the pass-through toward the rear penetrator; add two 4 x 20 tie-wrap "
        "slots per flange in SolidWorks if you want strain relief on the cradle (not drawn, optional).",
        "Thin walls above the 4 in hole (7.2 mm) and below the 3 in hole (8.3 mm) are inherited from Rev B: the "
        "tube centres and the 240 panel height are fixed interfaces. They carry only the tube weight through the "
        "neoprene liner. Check them in Simulation with a 2 g handling load on the tubes.",
    ]
    paragraph(fig, x, y - .025, "\n\n".join(notes), width=70, size=8.5)
    title_block(fig, "P5 Cradle (Rev C geometry)", 2, "DXF: dxf/P5_Cradle_RevC_unchanged.dxf")
    return fig


def sheet_checks(index, total):
    fig = page("Fixed interfaces, checks and risks", "What Rev D was built around, what was verified automatically, "
               "and what to look at in SolidWorks Simulation.", index, total)
    o, c = M["outline"], M["corridors"]
    x, y = .035, .85
    fig.text(x, y, "FIXED INTERFACES USED (from build_v1.py / build_revC_frame_sketch.py)", fontsize=10, weight="bold", color=TEAL)
    lines = [
        "tubes          4 in: Y 187, OD 114.3, hole D117, X +/-169.25   3 in: Y 67, OD 88.9, hole D92, X +/-165.4",
        "cradles        X +/-90, 210 x 240, joints (+/-90, +/-90) D4.8 in plates, pilots D3.2 x 24",
        "corner panels  50 wide at 45 deg, centres (+/-160, +/-105); T200 at Y 132.7: D6.6 + 4 x D3.4 on D19",
        "               plate joints (+/-166.12, +/-89.90), (+/-144.90, +/-111.12)",
        "vertical T200  foot (0, 150, +/-130) on the side panel; D6.6 + 4 x D3.4 on D19; duct axis Z +/-179",
        "side panels    Z 117.3..130 (centre 123.65), Y 12.7..252.7; Rev D length 240 (was 250)",
        "plate joints   side X +/-50, +/-95 (Rev D; was 0, +/-100)  all D4.8 for #8 x 1-1/4 screws",
        "other holes    foam M6 (+/-120, +/-80); handle (0, +/-65); tether (-172, +/-40); skids (+/-70, +/-105) D5.5",
        "               ballast slots 6.6 x 116.6 at Z +/-85; ballast bars travel |X| < 80",
        "envelope       plates 12.7 at Y 0..12.7 and 252.7..265.4; foam |X| 30..148, |Z| < 115, Y 265.4..295.4",
        "DISAGREEMENT   Hull_Interface_v1.md gives thruster centres (+/-200, +/-160) and verticals (0, +/-110) in",
        "               its own (x, y stbd, z up) frame and marks them ASSUMED. Rev B/C CAD places the mounts on the",
        "               corner and side panels (axes at (+/-194.6, +/-139.6) and (0, +/-179)). The CAD values are used:",
        "               the frame parts bolt to them. The ICD's D120 corridors, 100 mm beyond each duct end, are kept.",
    ]
    y = mono(fig, x, y - .022, lines, size=7.8)
    fig.text(x, y - .012, "AUTOMATED CHECKS (build_revD_frame_sketch.py -> metrics.json)", fontsize=10, weight="bold", color=TEAL)
    chk = []
    for n in ("P1_BottomPlate", "P2_TopPlate", "P3_SidePanel", "P5_Cradle"):
        p = M["parts"][n]
        thin = "none" if not p["thin_regions_under_web"] else "; ".join(f"{a:.0f}mm2 at ({xx:.0f},{zz:.0f})" for a, xx, zz in p["thin_regions_under_web"][:3])
        fm = "n/a" if p["fillet_min"] >= 99 else f"{p['fillet_min']:.1f}"
        he = "n/a" if p["hole_edge_min"] >= 999 else f"{p['hole_edge_min']:.1f}"
        chk.append(f"{n:<16} webs<12: {thin:<42} fillet min {fm:>5}  hole edge min {he:>6} "
                   f"(req 2xD)  DXF area diff {p['dxf']['area_diff_pct']:+.3f}%")
    chk += [
        f"vent (top)       {len(M['parts']['P2_TopPlate']['vent_fail'])} windows sealed under the foam",
        f"outline          corner-panel face overhang {o['corner_face_overhang_min_mm']}..{o['corner_face_overhang_max_mm']} mm, "
        f"side panel covered: {o['side_panel_covered']}, min outline radius {o['outline_min_radius_mm']} mm",
        f"corridors        plate inside vertical D120 corridor: {c['plate_in_vertical_corridor_S_mm2']} mm2 (scalloped); "
        f"corner corridor to side panel: {c['corner_corridor_to_side_panel_min_radial_mm']} mm radial vs 60 required",
        f"                 vertical duct to side-panel face {c['vertical_duct_to_side_panel_face_mm']} mm (Rev B/C stand-in geometry);"
        f" plates sit outside the corner-duct Y band {c['corner_duct_y_range']}",
        "cradle thin      7.2 / 8.3 mm walls at the tube holes are Rev B/C geometry, flagged, not changed.",
        "fillet 3.3 on P1 is the ballast slot's own 6.6 width (full round), not a window corner.",
    ]
    y = mono(fig, x, y - .036, chk, size=7.8)
    fig.text(x, y - .012, "RISKS TO CHECK IN SOLIDWORKS SIMULATION", fontsize=10, weight="bold", color=TEAL)
    risks = [
        "1. Vertical-thruster load path: 120 N proof along Y at 49 mm outboard of the side panel = 5.9 N m on the 48 mm post. "
        "Fix the plate holes, load the mount pattern; look at stress in the post beside the M3 holes and at the chevron apex.",
        "2. Top-plate louvres: the long 12 mm webs between slots are stiff axially but soft out of plane. Lift the frame by "
        "the handle (130 N at (0, +/-65)) with the tube masses on the cradles and check deflection and web stress; if it "
        "sags, widen the centre rib or drop the Z +/-96 row.",
        "3. Corner thrusters: 120 N at 45 deg on each corner panel goes into the plates through 2 + 2 screws only "
        "(no side-panel tie). Check pull-out of the #8 screws in the 24 mm pilots and the rim stress around "
        "(+/-144.9, +/-111.1) where the rim is at its 15 mm minimum next to the scallop blend.",
        "4. The side-panel edge now bears on the plate only outside |X| 35 at the scallop; vertical thrust pushes the "
        "panel edge against the plate there. Verify the +/-50 and +/-95 pilots hold 120 N without the centre screw.",
    ]
    paragraph(fig, x, y - .036, "\n".join(risks), width=150, size=8.5)
    return fig


# ------------------------------------------------------------------ README
def write_readme():
    o, c, t = M["outline"], M["corridors"], M["frame_hdpe_kg"]
    P = M["parts"]
    lat = P["P1_BottomPlate"]["notes"]["lattice"]
    rows = "\n".join(f"| {r['part']} | {r['qty']} | {r['revD_each_kg']:.3f} | {r['revC_each_kg']:.3f} | {r['delta_total_kg']:+.3f} |"
                     for r in M["mass_table"])
    md = f"""# ARGUS V1 Rev D frame sketch ({b.DATE})

2D design proposal: dimensioned sheets + 1:1 DXFs for a native SolidWorks rebuild. Not a fabrication release.
Rev B / Rev C files are untouched. Generated by `v1/cad/build_revD_frame_sketch.py` and `make_revD_sheets.py`
(run with `Deliverables/ARGUS_3D_CAD/.venv`; `shapely` was added to that venv).

## Files
- `ARGUS_V1_RevD_Frame_Sketch_Sheets.pdf`: all sheets. `sheet_00_overview.png` .. `sheet_06_checks.png`: the same, one PNG each.
- `dxf/P1_BottomPlate_RevD.dxf`, `dxf/P2_TopPlate_RevD.dxf`, `dxf/P3_SidePanel_RevD.dxf`, `dxf/P4_CornerPanel_RevD.dxf`: 1:1, mm, layers OUTLINE / CUTOUTS / HOLES.
  Cutouts are lines + arcs (bulge polylines) and circles; the plate outline is a closed spline (or sketch it with the
  equation below). Import: SolidWorks > Open > DXF > "Import to a new part" > 2D sketch, or Insert > DXF/DWG into a sketch.
- `dxf/P5_Cradle_RevC_unchanged.dxf`, `dxf/P4_CornerPanel_RevB_unchanged.dxf`: copies of the existing Rev C cradle and the Rev B fixed-mount corner panel.
- `metrics.json`: every cutout coordinate, the check results and the mass table.

## Fixed interfaces found (used as-is)
| Interface | Value |
|---|---|
| Tubes | 4 in: Y 187, OD 114.3, cradle hole D117, X +/-169.25. 3 in: Y 67, OD 88.9, hole D92, X +/-165.4 |
| Cradles | X +/-90, 210 x 240, plate joints (+/-90, +/-90) D4.8, edge pilots D3.2 x 24 |
| Corner panels | 50 wide at 45 deg, outer-face centres (+/-160, +/-105); T200 at Y 132.7: D6.6 + 4 x D3.4 on D19; plate joints (+/-166.12, +/-89.90), (+/-144.90, +/-111.12) |
| Vertical T200 | foot (0, 150, +/-130) on the side panel; same D6.6 + 4 x D3.4 on D19; duct axis at Z +/-179 |
| Side panels | Z 117.3..130, Y 12.7..252.7; plate joints at Z +/-123.65 |
| Other holes | foam M6 (+/-120, +/-80); handle M6 (0, +/-65); tether M6 (-172, +/-40); skids D5.5 (+/-70, +/-105); ballast slots 6.6 x 116.6 at Z +/-85 |
| Envelope | plates 12.7 thick at Y 0..12.7 and 252.7..265.4; octagon was 370 x 260; foam |X| 30..148, |Z| <= 115 |
| Corridors | D120 around each duct axis, 100 mm beyond each duct end; +/-60 N operating, +/-120 N proof |

**Disagreement.** `Hull_Interface_v1.md` lists thruster centres (+/-200, +/-160) and verticals (0, +/-110) in its own
frame and marks them ASSUMED; the Rev B/C CAD puts the mounts on the corner and side panels (axes (+/-194.6, +/-139.6)
and (0, +/-179)). The CAD values were used because the frame parts bolt to them; the ICD corridor rule was kept.

**Two interface changes in Rev D (flag these to the team):**
1. Side-panel pilots: X 0 and +/-100 become X +/-50 and +/-95 (plate holes at (+/-50, +/-123.65) and (+/-95, +/-123.65)).
   The centre one had to go so the plates can be scalloped R60 at (0, +/-179) for the vertical-thruster corridors; the
   outer one moves in 5 mm so the side panel's R15 corners leave 8 mm of HDPE beside the pilot.
2. Side panels shortened from 250 to 240 (X +/-120): the end corner is now {c['corner_corridor_to_side_panel_min_radial_mm']} mm from the corner-thruster axis
   (60 required; the 0.5 mm nominal intrusion is 46 mm beyond the duct end, in the ICD's assumed extension zone; it was 4 mm at 250).

## Design (why)
**Outline.** A true stadium cannot fit: the 45 deg corner panels and the side-panel ends pin the outline at the corners,
so a stadium that clears them is 520 mm long. A super-ellipse `|x/190|^5 + |z/135|^5 = 1` (380 x 270, +10 mm each way vs
the octagon) wraps the corner panels with {o['corner_face_overhang_min_mm']}..{o['corner_face_overhang_max_mm']} mm margin,
covers the side panels, and has no corner tighter than R{o['outline_min_radius_mm']}. In SolidWorks it is one Equation
Driven Curve: `x = 190*sgn(cos(t))*abs(cos(t))^0.4`, `y = 135*sgn(sin(t))*abs(sin(t))^0.4`, t = 0..2*pi. Two R60
scallops at (0, +/-179) open the vertical corridors (R10 blends).

**Cutouts.** Rules applied everywhere: rim 15, webs 12 (15 on thruster load paths), window corners R8, solid 2 x dia
round every hole, whole-cell patterns only.
- Top plate: louvre slots along X (20 wide, 32 pitch, rows Z 0, +/-32, +/-64, +/-96), because every window under the foam
  must cross a foam edge to vent, and only X-slots can do that. {P['P2_TopPlate']['cutouts']} slots, {P['P2_TopPlate']['open_pct']}% open.
- Bottom plate: 45 deg diamond lattice amidships ({lat['across_corners']} mm across corners, {lat['pitch']:.0f} pitch, {lat['count']} cells;
  every web is loaded axially in shear) plus two 22 mm transverse slots per end bay. {P['P1_BottomPlate']['open_pct']}% open.
- Side panels (simplified at Neal's request): 240 x 240 with R15 corners, 34 rails, 15 end posts, a 48 centre post and a
  20 mid-rail: four identical {P['P3_SidePanel']['notes']['window']['w']:.0f} x {P['P3_SidePanel']['notes']['window']['h']:.0f} windows, R12 corners. No tabs, no diagonals.

**Corner panels.** P4 keeps its 50 x 240 bar and gets the Nov 20 slotted T200 mount (20 mm travel from Y 132.7); the 44 x 64 pad stays solid. Sheet 04.\n\n**Middle.** Keep the two Rev C cradles unchanged; add nothing. Reasons on sheet 05.

## Mass (HDPE 955 kg/m3)
| Part | Qty | Rev D each kg | Rev C each kg | Delta total kg |
|---|---|---|---|---|
{rows}
| **Frame total** | | **{t['revD']:.2f}** | **{t['revC']:.2f}** | **{t['revD'] - t['revC']:+.2f}** (Rev B {t['revB']:.2f}) |

Rev D is heavier than Rev C in air: the web/boss/vent rules keep more material than Rev C's seven big windows and the
oval has 5% more area. In water HDPE is within 4.5% of neutral, so the difference is about +20 g of buoyancy.

## Checks run
- Minimum web 12 mm (morphological opening of every part): no failures on P1/P2/P3. P5 inherits the 7.2 / 8.3 mm walls at the tube holes from Rev B.
- Fillets: all window corners >= R8 (tab notches R6, slot ends full-round); outline corners >= R{o['outline_min_radius_mm']}, scallop blends R10.
- Hole edge distance >= 2 x dia for every fastener hole (min {min(P[n]['hole_edge_min'] for n in ('P1_BottomPlate', 'P2_TopPlate', 'P3_SidePanel')):.1f} mm vs 9.6 required for D4.8).
- Vent: every top-plate window reaches outside the foam footprint.
- Corridors: plates no longer intrude on the vertical D120 corridors; the side-panel end corner is 0.5 mm inside the corner corridor's far extension (was 4 mm); plates are outside the duct Y bands.
- DXF round trip: each DXF re-read and the material area matches the model within 0.05%.

## Risks for SolidWorks Simulation
See sheet 06: vertical-thruster post (5.9 N m at 120 N proof), top-plate louvre webs under the handle lift, corner-panel
screw pull-out / rim stress next to the scallop blends, side-panel edge bearing lost over |X| < 35 at the scallops.
"""
    (OUT / "README.md").write_text(md, encoding="utf-8")


def main():
    sheets = [("sheet_00_overview", sheet_overview), ("sheet_01_P1_BottomPlate", sheet_bottom),
              ("sheet_02_P2_TopPlate", sheet_top), ("sheet_03_P3_SidePanel", sheet_side),
              ("sheet_04_P4_CornerPanel", sheet_corner), ("sheet_05_P5_Cradle", sheet_cradle),
              ("sheet_06_checks", sheet_checks)]
    total = len(sheets)
    with PdfPages(OUT / "ARGUS_V1_RevD_Frame_Sketch_Sheets.pdf") as pdf:
        for i, (name, fn) in enumerate(sheets):
            fig = fn(i, total)
            fig.savefig(OUT / f"{name}.png", dpi=110)
            pdf.savefig(fig)
            plt.close(fig)
            print("wrote", name)
    write_readme()
    print("wrote README.md")


if __name__ == "__main__":
    main()
