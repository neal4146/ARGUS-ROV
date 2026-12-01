"""Draw the ARGUS V1 layout (top, side, front views) from v1_design_check.py.

    python v1/calc/v1_layout_drawing.py      -> v1/ARGUS_V1_Layout.png
"""
import contextlib
import io
import math
import runpy
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(HERE / "v1_design_check.py"))

T, L, W, C = g["T"], g["PLATE_L"], g["PLATE_W"], g["CHAMFER"]
PH, SL, BX, YM = g["PANEL_H"], g["SIDE_L"], g["BULKHEAD_X"], g["Y_MID"]
TOP = T + PH + T
FOAM_H, FOAM_L, FOAM_W, GAP = g["FOAM_H"], g["FOAM_L"], g["FOAM_W"], g["FOAM_GAP"]
TH = g["THRUSTERS"]
NOSE, TAIL, WIDE, R = g["T200_NOSE_END"], g["T200_TAIL_END"], g["T200_BODY_WIDE_FROM"], g["T200_DUCT_R"]

C_FRAME, C_TUBE, C_BATT, C_THR, C_FOAM, C_BAL = "#2b3a4a", "#4aa3c7", "#7f8c8d", "#e08a1e", "#f2d95c", "#555555"
fig, axes = plt.subplots(1, 3, figsize=(19, 7.2), gridspec_kw={"width_ratios": [1.15, 1.15, 0.95]})


def rect(ax, x0, x1, y0, y1, color, alpha=0.9, **kw):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=color, edgecolor="black",
                           linewidth=0.6, alpha=alpha, **kw))


def rot_rect(ax, cx, cy, ux, uy, a0, a1, half_w, color, alpha=0.9):
    """Rectangle along unit vector (ux,uy) from a0..a1, half width half_w."""
    px, py = -uy, ux
    pts = [(cx + ux * a + px * s * half_w, cy + uy * a + py * s * half_w)
           for a, s in ((a0, -1), (a1, -1), (a1, 1), (a0, 1))]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="black", linewidth=0.6, alpha=alpha))


# ------------------------------------------------------------------ TOP VIEW
ax = axes[0]
ax.set_title("TOP VIEW  (looking down;  X forward -> right,  +Z starboard = down)", fontsize=10)
# page coords: x = X, y = -Z (so starboard is down on the page)
outline = [(L / 2 - C, W / 2), (L / 2, W / 2 - C), (L / 2, -W / 2 + C), (L / 2 - C, -W / 2),
           (-L / 2 + C, -W / 2), (-L / 2, -W / 2 + C), (-L / 2, W / 2 - C), (-L / 2 + C, W / 2)]
ax.add_patch(Polygon([(x, -z) for x, z in outline], closed=True, facecolor="#dfe6ec",
                     edgecolor=C_FRAME, linewidth=1.2, label="Top/bottom plate 370x260"))
for zs in (1, -1):
    rect(ax, -SL / 2, SL / 2, -zs * W / 2, -zs * (W / 2 - T), C_FRAME)
for xs in (1, -1):
    rect(ax, xs * BX - T / 2, xs * BX + T / 2, -(W / 2 - T), W / 2 - T, C_FRAME, alpha=0.6)
    for zs in (1, -1):
        cx, cz = xs * (L / 2 - C / 2), zs * (W / 2 - C / 2)
        nx, nz = xs * math.sqrt(0.5), zs * math.sqrt(0.5)
        ux, uz = nz, -nx
        ccx, ccz = cx - nx * T / 2, cz - nz * T / 2
        rot_rect(ax, ccx, -ccz, ux, -uz, -25, 25, T / 2, C_FRAME)
rect(ax, -g["MAIN_LEN"] / 2, g["MAIN_LEN"] / 2, -g["MAIN_OD"] / 2, g["MAIN_OD"] / 2, C_TUBE, alpha=0.55)
ax.text(0, 0, "4in main tube\n(battery tube below)", ha="center", va="center", fontsize=8)
for xs in (1, -1):
    rect(ax, xs * GAP / 2, xs * (GAP / 2 + FOAM_L), -FOAM_W / 2, FOAM_W / 2, C_FOAM, alpha=0.35)
rect(ax, -10, 10, -75, 75, "#999999", alpha=0.8)
for th in TH:
    ax_x, _, ax_z = th["axis"]
    nx, ny, nz = th["nose"]
    if abs(ny) > 0.5:
        ax.add_patch(Circle((ax_x, -ax_z), R, facecolor=C_THR, edgecolor="black", alpha=0.9))
        ax.text(ax_x, -ax_z, th["name"].split()[0] + "\n" + th["icd"] + "\nnose down",
                ha="center", va="center", fontsize=7.5)
        continue
    ux, uz = -nx, -nz   # +axial = toward tail
    rot_rect(ax, ax_x, -ax_z, ux, -uz, WIDE, TAIL, R, C_THR)
    rot_rect(ax, ax_x, -ax_z, ux, -uz, NOSE, WIDE, 20, C_THR)
    tip = (ax_x + nx * 110, -(ax_z + nz * 110))
    ax.annotate("", xy=tip, xytext=(ax_x, -ax_z), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.4))
    ax.text(ax_x - ux * 0 + (35 if ax_x > 0 else -35), -ax_z + (-58 if ax_z > 0 else 58),
            th["name"].split()[0] + " " + th["icd"], ha="center", fontsize=8)
ax.annotate("camera view", xy=(300, 0), xytext=(185, 0), va="center",
            arrowprops=dict(arrowstyle="-|>", color=C_TUBE, lw=2), fontsize=8, color="#1f5f7a")
ax.text(-300, 0, "rear:\npenetrators\n+ tether", ha="center", va="center", fontsize=8)
ax.text(0, W / 2 + 115, "PORT (-Z)", ha="center", fontsize=9, weight="bold")
ax.text(0, -W / 2 - 125, "STARBOARD (+Z)", ha="center", fontsize=9, weight="bold")
ax.text(0, -W / 2 - 150, "arrows = thruster nose = direction of FORWARD thrust on the vehicle", ha="center", fontsize=7.5)
ax.set_xlim(-345, 330); ax.set_ylim(-285, 265)

# ----------------------------------------------------------------- SIDE VIEW
ax = axes[1]
ax.set_title("SIDE VIEW  (from starboard = SolidWorks 'Front' view;  X forward -> right)", fontsize=10)
rect(ax, -L / 2, L / 2, 0, T, C_FRAME)
rect(ax, -L / 2, L / 2, T + PH, TOP, C_FRAME)
rect(ax, -SL / 2, SL / 2, T, T + PH, "#dfe6ec", alpha=0.5)
for xs in (1, -1):
    rect(ax, xs * BX - T / 2, xs * BX + T / 2, T, T + PH, C_FRAME, alpha=0.5)
rect(ax, -g["MAIN_LEN"] / 2, g["MAIN_LEN"] / 2, g["MAIN_Y"] - g["MAIN_OD"] / 2, g["MAIN_Y"] + g["MAIN_OD"] / 2, C_TUBE, alpha=0.7)
ax.text(0, g["MAIN_Y"], "4in x 300 acrylic  (electronics)\nOD 114.3, axis Y=187", ha="center", va="center", fontsize=8)
rect(ax, -g["BATT_LEN"] / 2, g["BATT_LEN"] / 2, g["BATT_Y"] - g["BATT_OD"] / 2, g["BATT_Y"] + g["BATT_OD"] / 2, C_BATT, alpha=0.7)
ax.text(0, g["BATT_Y"], "3in x 300 acrylic  (battery)\nOD 88.9, axis Y=67", ha="center", va="center", fontsize=8)
for xs in (1, -1):
    rect(ax, xs * GAP / 2, xs * (GAP / 2 + FOAM_L), TOP, TOP + FOAM_H, C_FOAM)
ax.text(89, TOP + FOAM_H + 8, "foam 118x230x30", ha="center", fontsize=7.5)
ax.text(-89, TOP + FOAM_H + 8, "foam 118x230x30", ha="center", fontsize=7.5)
rect(ax, -10, 10, TOP, TOP + 40, "#999999")
ax.text(0, TOP + 46, "handle", ha="center", fontsize=7.5)
rect(ax, -25, 25, T, T + 22, C_BAL)
ax.text(0, -22, "lead ballast bars, slide X +/-55 in slots", ha="center", fontsize=7.5)
vt = TH[5]
rect(ax, -R, R, vt["foot"][1] + NOSE, vt["foot"][1] + TAIL, C_THR, alpha=0.95)
ax.annotate("VS (M6), bolted to the\noutside of the side panel", xy=(R, vt["foot"][1] - 40), xytext=(215, 20),
            fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.8))
for th in TH[:4:2]:
    x = th["axis"][0]
    rect(ax, x - 40, x + 40, YM - R, YM + R, C_THR, alpha=0.35)
ax.axhline(YM, color="red", lw=0.8, ls="--")
ax.text(-300, YM + 4, f"horizontal thrust line Y={YM:.1f}", fontsize=7.5, color="red")
ax.axhline(g["cg"], color="black", lw=0.8, ls=":")
ax.text(-300, g["cg"] - 12, f"CG Y={g['cg']:.0f}", fontsize=7.5)
ax.axhline(g["cb"], color="blue", lw=0.8, ls=":")
ax.text(-300, g["cb"] + 4, f"CB Y={g['cb']:.0f}", fontsize=7.5, color="blue")
for y, lab in ((0, "Y=0 (origin)"), (T + PH, f"Y={T+PH:.1f}"), (TOP, f"Y={TOP:.1f}")):
    ax.text(305, y, lab, fontsize=7, va="center")
ax.set_xlim(-330, 370); ax.set_ylim(-40, 360)

# ---------------------------------------------------------------- FRONT VIEW
ax = axes[2]
ax.set_title("FRONT VIEW  (from ahead;  port on the right)", fontsize=10)
# page x = -Z (port right)
rect(ax, -W / 2, W / 2, 0, T, C_FRAME)
rect(ax, -W / 2, W / 2, T + PH, TOP, C_FRAME)
for zs in (1, -1):
    rect(ax, -zs * W / 2, -zs * (W / 2 - T), T, T + PH, C_FRAME)
    rect(ax, -zs * 72.5, -zs * 97.5, T, T + 22, C_BAL)
    th = TH[5] if zs > 0 else TH[4]
    rect(ax, -zs * (W / 2 + 49 - R), -zs * (W / 2 + 49 + R), th["foot"][1] + NOSE, th["foot"][1] + TAIL, C_THR)
    ax.annotate("", xy=(-zs * (W / 2 + 49), th["foot"][1] + NOSE - 30),
                xytext=(-zs * (W / 2 + 49), th["foot"][1] + NOSE + 20),
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.2))
rect(ax, -FOAM_W / 2, FOAM_W / 2, TOP, TOP + FOAM_H, C_FOAM)
rect(ax, -75, 75, TOP + FOAM_H, TOP + 40, "#999999")
ax.add_patch(Circle((0, g["MAIN_Y"]), g["MAIN_OD"] / 2, facecolor=C_TUBE, edgecolor="black", alpha=0.7))
ax.add_patch(Circle((0, g["BATT_Y"]), g["BATT_OD"] / 2, facecolor=C_BATT, edgecolor="black", alpha=0.7))
ax.text(0, g["MAIN_Y"], "camera\nlooks\nout here", ha="center", va="center", fontsize=7.5)
ax.text(W / 2 + 49, 200, "VP  M5", ha="center", fontsize=8)
ax.text(-W / 2 - 49, 200, "VS  M6", ha="center", fontsize=8)
ax.text(0, 330, "arrows = forward thrust (nose down)", ha="center", fontsize=7.5)
ax.text(0, -28, f"width over vertical thrusters = {2*(W/2+49+R):.0f} mm", ha="center", fontsize=7.5)
ax.set_xlim(-250, 250); ax.set_ylim(-40, 360)

for a in axes:
    a.set_aspect("equal"); a.grid(alpha=0.25); a.tick_params(labelsize=7)
    a.set_xlabel("mm", fontsize=8)
fig.suptitle("ARGUS V1 pool vehicle — layout rev A (all numbers from v1/calc/v1_design_check.py)", fontsize=12, weight="bold")
fig.tight_layout()
out = HERE.parent / "ARGUS_V1_Layout.png"
fig.savefig(out, dpi=150)
print("wrote", out)
