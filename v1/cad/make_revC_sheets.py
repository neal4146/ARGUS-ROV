"""Drawing sheets for the ARGUS V1 Rev C frame sketch (PNG per part + one PDF).

Reads the router DXFs written by build_revC_frame_sketch.py. Sheets show the flat
profile, window labels, key dimensions and a feature list with coordinates.
"""
from pathlib import Path
import json
import os
import textwrap

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "revC_frame_sketch"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".review_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import ezdxf
from ezdxf.path import make_path

INK = "#193946"; TEAL = "#168b88"; GRAY = "#526b75"; ORANGE = "#c8641a"; RED = "#b03a2e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK})
M = json.loads((OUT / "metrics.json").read_text())


def page(title, subtitle, index):
    fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
    fig.text(.035, .953, "ARGUS / V1", fontsize=24, weight="bold", color=INK)
    fig.text(.965, .957, "REV C   |   OPEN FRAME SKETCH", fontsize=10, ha="right", color=TEAL)
    fig.add_artist(plt.Line2D([.035, .965], [.935, .935], transform=fig.transFigure, color=TEAL, lw=1.4))
    fig.text(.035, .902, title, fontsize=19, weight="bold")
    fig.text(.035, .876, subtitle, fontsize=10, color=GRAY)
    fig.text(.035, .031, "SKETCH FOR NATIVE SOLIDWORKS REBUILD  /  NOT A FABRICATION RELEASE  /  mm  /  X forward, Y up, Z starboard",
             fontsize=9, color=GRAY)
    fig.text(.965, .031, f"ARGUS V1 / REV C SKETCH     {index:02}", fontsize=9, ha="right", color=GRAY)
    return fig


def paragraph(fig, x, y, text, width=48, size=11, color=INK, weight="normal"):
    lines = []
    for line in text.split("\n"):
        lines.extend(textwrap.wrap(line, width=width) or [""])
    fig.text(x, y, "\n".join(lines), fontsize=size, va="top", linespacing=1.45, color=color, weight=weight)
    return y - len(lines) * size / 72 / 11.69 * 1.45


def dim(ax, a, b, label, offset, vertical=False, color=GRAY, size=10):
    if vertical:
        x = a[0] + offset
        ax.plot([a[0], x], [a[1], a[1]], color=color, lw=.5); ax.plot([b[0], x], [b[1], b[1]], color=color, lw=.5)
        ax.annotate("", (x, a[1]), (x, b[1]), arrowprops=dict(arrowstyle="<->", color=color, lw=.8, shrinkA=0, shrinkB=0))
        ax.text(x - 2.5, (a[1] + b[1]) / 2, label, rotation=90, va="center", ha="right", fontsize=size, color=INK)
    else:
        y = a[1] + offset
        ax.plot([a[0], a[0]], [a[1], y], color=color, lw=.5); ax.plot([b[0], b[0]], [b[1], y], color=color, lw=.5)
        ax.annotate("", (a[0], y), (b[0], y), arrowprops=dict(arrowstyle="<->", color=color, lw=.8, shrinkA=0, shrinkB=0))
        ax.text((a[0] + b[0]) / 2, y + 2.5, label, ha="center", va="bottom", fontsize=size, color=INK)


def profile(ax, name):
    pts = []
    for ent in ezdxf.readfile(OUT / "drawings" / f"{name}.dxf").modelspace():
        v = list(make_path(ent).flattening(.04))
        ax.plot([p.x for p in v], [p.y for p in v], color=INK, lw=1.0)
        pts.extend(v)
    return min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)


def label(ax, x, y, text, color=TEAL, size=12):
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=color, weight="bold")


def ghost_rect(ax, x0, x1, y0, y1, text=None):
    """Rev B feature that is gone (dashed red)."""
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=RED, lw=.7, ls=(0, (3, 3)))


SHEETS = {
    "P1_BottomPlate": dict(
        title="P1 / Bottom plate", sub="HDPE 12.7 (1/2 in)  /  QTY 1  /  top view, X forward to the right, Z starboard up",
        notes=[
            "Outline unchanged: 370 x 260 with 50 x 50 chamfers.",
            "W1: X -76 to 76, Z -60 to 60 (152 x 120), R10.",
            "W2 / W3: X +/-102 to +/-158, Z -62 to 62 (56 x 124), R10.",
            "Unchanged: every frame joint hole (DIA 4.8), both ballast slots (6.6 wide, centres Z +/-85), "
            "4 skid holes DIA 5.5 at X +/-70, Z +/-105.",
            "Keep the strip Z 70 to 100 solid between X -82 and 82: the lead ballast bars slide along it.",
        ]),
    "P2_TopPlate": dict(
        title="P2 / Top plate", sub="HDPE 12.7  /  QTY 1  /  top view, X forward to the right, Z starboard up",
        notes=[
            "Outline unchanged: 370 x 260 with 50 x 50 chamfers.",
            "W1: X -76 to 76, Z -46 to 46 (152 x 92), R10. Electronics tube is visible through it.",
            "W2-W5: X +/-22 to +/-76, Z +/-58 to +/-106 (54 x 48), R10.",
            "W6 / W7: X +/-102 to +/-158, Z -64 to 64 (56 x 128), R10.",
            "W2-W7 run past the edges of the foam blocks (foam sits at |X| 30 to 148, |Z| up to 115). "
            "That overlap is the air vent: do not shrink these windows to fit under the foam.",
            "Unchanged: joint holes DIA 4.8, foam bolts DIA 6.6 at X +/-120, Z +/-80, handle DIA 6.6 at X 0, Z +/-65, "
            "tether DIA 6.6 at X -172, Z +/-40.",
        ]),
    "P3_SidePanel": dict(
        title="P3 / Side panel (port and starboard)", sub="HDPE 12.7  /  QTY 2 (identical)  /  outboard view, X forward to the right, Y up from panel bottom",
        notes=[
            "Outline unchanged: 250 x 240.",
            "Two windows: X +/-20 to +/-105, Y 32 to 208 (85 x 176), R10.",
            "Leaves 32 rails top and bottom, a 40 centre post and 20 end posts.",
            "Vertical T200 mount unchanged: centre at X 0, Y 137.3 (world Y 150). DIA 6.6 centre, 4 x DIA 3.4 on a DIA 19 circle.",
            "Edge pilots DIA 3.2 x 24 deep (was 30) at X -100, 0, 100 in the top and bottom edges. "
            "A #8 x 1-1/4 in screw only engages 19 mm.",
            "Removed: the 6 bulkhead screw holes at X +/-90 (red dashed = Rev B windows). "
            "The cradles now screw only to the plates.",
        ]),
    "P5_Cradle": dict(
        title="P5 / Tube cradle (replaces the bulkhead)", sub="HDPE 12.7  /  QTY 2 (fore and aft, identical)  /  view from the front, Z starboard to the right, Y up from panel bottom",
        notes=[
            "Outline 210 x 240 (was 234.6 x 240). Stays at X +/-90.",
            "Tube holes unchanged: DIA 117 at Y 174.3 (world 187) for the 4 in tube, DIA 92 at Y 54.3 (world 67) for the 3 in. Keep the neoprene liners.",
            "12 mm ring around each hole. 32 tall flanges top and bottom. Side notches open to the edges, R8 corners.",
            "Edge pilots DIA 3.2 x 24 deep at Z +/-90 in the top and bottom edges (meet the plate holes at X +/-90, Z +/-90).",
            "Removed: the two DIA 25 cable holes (cables pass through the open sides) and the side-edge pilots.",
        ]),
}


def sheet_p1(ax):
    x0, x1, y0, y1 = profile(ax, "P1_BottomPlate")
    dim(ax, (x0, y1), (x1, y1), "370", 14)
    dim(ax, (x0, y0), (x0, y1), "260", -14, True)
    for t, (a, b, c, d) in zip(["W1", "W2", "W3"], M["bottom_windows"]):
        label(ax, (a + b) / 2, (c + d) / 2, t)
    dim(ax, (-76, -40), (76, -40), "152", 0)
    dim(ax, (102, -62), (158, -62), "56", -18)
    dim(ax, (158, -62), (158, 62), "124", 16, True)
    dim(ax, (-76, -60), (-76, 60), "120", 14, True)
    ax.add_patch(plt.Rectangle((-80, 72.5), 160, 25, fill=False, ec=ORANGE, lw=.8, ls=":"))
    ax.add_patch(plt.Rectangle((-80, -97.5), 160, 25, fill=False, ec=ORANGE, lw=.8, ls=":"))
    ax.text(0, 100.5, "ballast bar travel (keep solid)", ha="center", va="bottom", fontsize=9, color=ORANGE)
    return x0, x1, y0, y1


def sheet_p2(ax):
    x0, x1, y0, y1 = profile(ax, "P2_TopPlate")
    dim(ax, (x0, y1), (x1, y1), "370", 14)
    dim(ax, (x0, y0), (x0, y1), "260", -14, True)
    names = ["W1", "W2", "W3", "W4", "W5", "W6", "W7"]
    for t, (a, b, c, d) in zip(names, M["top_windows"]):
        label(ax, (a + b) / 2, (c + d) / 2, t)
    for s in (1, -1):  # foam footprints
        xa, xb = sorted((s * 30, s * 148))
        ax.add_patch(plt.Rectangle((xa, -115), xb - xa, 230, fill=False, ec=ORANGE, lw=.9, ls=(0, (4, 3))))
    ax.text(89, 117, "foam block footprint", ha="center", va="bottom", fontsize=9, color=ORANGE)
    dim(ax, (-76, -30), (76, -30), "152", 0)
    dim(ax, (102, -64), (158, -64), "56", -22)
    dim(ax, (158, -64), (158, 64), "128", 16, True)
    return x0, x1, y0, y1


def sheet_p3(ax):
    x0, x1, y0, y1 = profile(ax, "P3_SidePanel")
    for a, b, c, d in [(-94, -48, 10.4, 72.4 - 0), (48, 94, 10.4, 72.4), (-94, -48, 132.4, 194.4), (48, 94, 132.4, 194.4)]:
        pass
    # Rev B windows (44 x 62 at X +/-47, world Y 82 and 204 -> local 69.3 and 191.3)
    for cx in (-47, 47):
        for cy in (69.3, 191.3):
            ghost_rect(ax, cx - 22, cx + 22, cy - 31, cy + 31)
    dim(ax, (x0, y1), (x1, y1), "250", 14)
    dim(ax, (x0, y0), (x0, y1), "240", -14, True)
    dim(ax, (20, 208), (105, 208), "85", 23)
    dim(ax, (-20, 0), (20, 0), "40 post", -12)
    dim(ax, (105, 0), (125, 0), "20", -12)
    dim(ax, (105, 32), (105, 208), "176", 26, True)
    dim(ax, (-105, 0), (-105, 32), "32", 14, True)
    dim(ax, (-105, 208), (-105, 240), "32", 14, True)
    label(ax, -62.5, 120, "W1"); label(ax, 62.5, 120, "W2")
    ax.text(0, 152, "vertical T200", ha="center", fontsize=9, color=ORANGE)
    for x in (-100, 0, 100):
        for y in (0, 240):
            ax.plot([x, x], [y, y + (24 if y == 0 else -24)], color=ORANGE, lw=1.6)
    ax.text(100, -22, "edge pilots 3.2 x 24 deep at X -100 / 0 / 100", ha="center", fontsize=9, color=ORANGE)
    return x0, x1, y0, y1


def sheet_p5(ax):
    x0, x1, y0, y1 = profile(ax, "P5_Cradle")
    ghost_rect(ax, -117.3, 117.3, 0, 240)
    ax.text(117.3, 243, "Rev B bulkhead outline", ha="right", va="bottom", fontsize=9, color=RED)
    dim(ax, (x0, y0), (x1, y0), "210", -16)
    dim(ax, (x0, y0), (x0, y1), "240", -26, True)
    dim(ax, (105, 0), (105, 32), "32", 12, True)
    dim(ax, (105, 208), (105, 240), "32", 12, True)
    ax.text(0, 174.3, "DIA 117\n4 in tube", ha="center", va="center", fontsize=10, color=TEAL)
    ax.text(0, 54.3, "DIA 92\n3 in tube", ha="center", va="center", fontsize=10, color=TEAL)
    for z in (-90, 90):
        for y in (0, 240):
            ax.plot([z, z], [y, y + (24 if y == 0 else -24)], color=ORANGE, lw=1.6)
    ax.text(0, -30, "edge pilots 3.2 x 24 deep at Z +/-90", ha="center", va="top", fontsize=9, color=ORANGE)
    return x0, x1, y0, y1


DRAW = {"P1_BottomPlate": sheet_p1, "P2_TopPlate": sheet_p2, "P3_SidePanel": sheet_p3, "P5_Cradle": sheet_p5}


def part_sheet(name, index):
    s = SHEETS[name]
    fig = page(s["title"], s["sub"], index)
    ax = fig.add_axes([.05, .10, .63, .74])
    x0, x1, y0, y1 = DRAW[name](ax)
    ax.set_aspect("equal"); ax.set_xlim(x0 - 45, x1 + 35); ax.set_ylim(y0 - 32, y1 + 32); ax.axis("off")
    fig.text(.72, .83, "WHAT TO MODEL", fontsize=11, weight="bold", color=TEAL)
    y = .80
    for i, note in enumerate(s["notes"], 1):
        y = paragraph(fig, .72, y, f"{i}. {note}", 44, 10.5) - .02
    key = [("teal labels", "new windows (through)", TEAL), ("orange", "keep-solid zones and edge pilots", ORANGE),
           ("red dashed", "Rev B feature that is gone", RED)]
    y = .17
    for k, v, c in key:
        fig.text(.72, y, k, fontsize=9.5, color=c, weight="bold"); fig.text(.80, y, v, fontsize=9.5, color=GRAY); y -= .022
    return fig


def collar_sheet(index):
    fig = page("P10 / Tube stop collars (new)", "Print in PETG  /  QTY 4: two for the 4 in tube, two for the 3 in tube", index)
    ax = fig.add_axes([.05, .12, .55, .70]); ax.set_aspect("equal"); ax.axis("off")
    import math
    for cx, od, idd, lab in [(-80, 126.3, 114.3, "4 in tube collar"), (80, 100.9, 88.9, "3 in tube collar")]:
        for r, lw in ((od / 2, 1.1), (idd / 2, 1.1)):
            t = [i / 200 * 2 * math.pi for i in range(201)]
            ax.plot([cx + r * math.cos(a) for a in t], [r * math.sin(a) for a in t], color=INK, lw=lw)
        ax.plot([cx - 4, cx + 4], [od / 2 + 2, od / 2 + 2], color=ORANGE, lw=0)
        ax.text(cx, -od / 2 - 14, f"{lab}\nID {idd}  /  OD {od}  /  15 wide", ha="center", va="top", fontsize=11)
        # split + pinch ears at 3 and 9 o'clock
        for s in (-1, 1):
            ax.add_patch(plt.Rectangle((cx + s * od / 2 - (0 if s > 0 else 10), -6), 10, 12, fill=False, ec=ORANGE, lw=1))
        ax.plot([cx + od / 2 - 2, cx + od / 2 + 10], [0, 0], color=RED, lw=1.2)
    ax.set_xlim(-160, 160); ax.set_ylim(-110, 85)
    notes = [
        "Clamp one collar on each tube just in front of the FORE cradle, and one just behind the AFT cradle. "
        "The tube then cannot slide either way (Rev B had no stop: up to 17 deg pitch error from a 4 in tube shift).",
        "Make each one a split clamp: cut at one side, 2 pinch ears with an M3 screw and nut.",
        "Put the ears at the sides (3 or 9 o'clock). The 4 in collar only has 2.5 mm under the top plate.",
        "Line the bore with 1 mm rubber or neoprene tape so it grips the acrylic without scratching it.",
        f"Mass of all four in PETG: about {M['revC']['collars_kg_if_PETG'] * 1000:.0f} g.",
    ]
    fig.text(.64, .83, "WHAT TO MODEL", fontsize=11, weight="bold", color=TEAL)
    y = .80
    for i, n in enumerate(notes, 1):
        y = paragraph(fig, .64, y, f"{i}. {n}", 52, 10.5) - .02
    return fig


def summary_sheet(index):
    fig = page("Rev B vs Rev C", "Same layout and mounting points; panels opened up. Numbers from the CAD solids (HDPE 955 kg/m3).", index)
    b, c = M["revB"], M["revC"]
    rows = [("HDPE frame mass", f"{b['hdpe_kg']:.2f} kg", f"{c['hdpe_kg']:.2f} kg"),
            ("Side panels open", f"{b['side panel open %']:.0f} %", f"{c['side panel open %']:.0f} %"),
            ("Top plate open", f"{b['top plate open %']:.0f} %", f"{c['top plate open %']:.0f} %"),
            ("Bottom plate open", f"{b['bottom plate open %']:.0f} %", f"{c['bottom plate open %']:.0f} %"),
            ("Bulkhead / cradle open, tubes fitted", f"{b['bulkhead/cradle open % (tubes in)']:.0f} %", f"{c['bulkhead/cradle open % (tubes in)']:.0f} %"),
            ("Middle bay walls open (tubes + foam counted)", f"{b['middle bay walls open % (tubes in, foam counted)']:.0f} %", f"{c['middle bay walls open % (tubes in, foam counted)']:.0f} %")]
    y = .80
    fig.text(.05, y, "", fontsize=12); fig.text(.52, y, "REV B", fontsize=12, weight="bold", color=GRAY, ha="right")
    fig.text(.64, y, "REV C SKETCH", fontsize=12, weight="bold", color=TEAL, ha="right")
    y -= .045
    for k, vb, vc in rows:
        fig.text(.05, y, k, fontsize=13); fig.text(.52, y, vb, fontsize=13, ha="right", color=GRAY)
        fig.text(.64, y, vc, fontsize=13, ha="right", weight="bold", color=INK)
        fig.add_artist(plt.Line2D([.05, .65], [y - .014, y - .014], transform=fig.transFigure, color="#d5dfe2", lw=.7))
        y -= .05
    y -= .02
    for head, body in [
        ("UNCHANGED", "Envelope, plate outline, all six T200 positions, tube positions and hole sizes, corner panels (P4), foam (P6), "
                      "ballast (P7), handle (P8), skids (P9), every plate joint hole."),
        ("CHANGED", "P1 and P2 get windows. P3 gets two big windows. P5 bulkheads become tube cradles. New P10 tube stop collars. "
                    "Edge pilots 30 -> 24 mm deep. Side panels no longer screw to the bulkheads."),
        ("STILL OPEN (decide before drawing P4)", "Corner thruster height: Rev B mounts them at Y 132.7. Raising them to about Y 146 "
                    "was proposed to stop the nose-up pitch at cruise. The team has not decided."),
        ("BEFORE YOU CUT", "Re-run the hydrostatics template with Rev C masses. HDPE is nearly neutral in water, so trim should barely move, "
                           "but the frame is 1.6 kg lighter in air. Check stiffness by hand on the first cut panel."),
    ]:
        fig.text(.05, y, head, fontsize=11, weight="bold", color=TEAL); y = paragraph(fig, .05, y - .025, body, 120, 11.5) - .03
    return fig


def main():
    order = ["P1_BottomPlate", "P2_TopPlate", "P3_SidePanel", "P5_Cradle"]
    with PdfPages(OUT / "ARGUS_V1_RevC_Frame_Sketch_Sheets.pdf") as pdf:
        i = 1
        fig = summary_sheet(i); fig.savefig(OUT / "sheet_00_summary.png", dpi=110); pdf.savefig(fig); plt.close(fig); i += 1
        for n in order:
            fig = part_sheet(n, i); fig.savefig(OUT / f"sheet_{i - 1:02}_{n}.png", dpi=110); pdf.savefig(fig); plt.close(fig); i += 1
        fig = collar_sheet(i); fig.savefig(OUT / f"sheet_{i - 1:02}_P10_Collars.png", dpi=110); pdf.savefig(fig); plt.close(fig)
    print("sheets written")


if __name__ == "__main__":
    main()
