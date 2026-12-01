"""ARGUS V1 design check.

Recomputes every derived number in ARGUS_V1_Design_Guide.md from the set
numbers below: thruster positions, clearances, envelope, mass and buoyancy
budget, CG/CB, pitch at cruise, and control authority. Change a number here,
rerun, and copy the new results into the guide.

Rev B (v1/cad/detailed): frame windows, skids, formed handle and supplier
enclosure lengths are included. Cross-checked 24 Sep 2026 against the Rev B
STEP opened in SolidWorks 2025 (volume x density per body): net +0.54 kg,
BG 23.1 mm, front-silhouette centroid Y = 145.5 mm.

    python v1/calc/v1_design_check.py

Coordinates (same as the CAD): origin at the centre of the BOTTOM face of the
bottom plate. X forward, Y up, Z starboard. Millimetres, kilograms, litres.
Only the standard library is used.
"""
import math

# ---------------------------------------------------------------- set numbers
T = 12.7                 # HDPE sheet thickness (1/2 in), every frame part
PLATE_L, PLATE_W = 370.0, 260.0
CHAMFER = 50.0           # 45 deg corner chamfer, leg length
PANEL_H = 240.0          # side/corner panels and bulkheads sit between plates
SIDE_L = 250.0          # stops 10 mm short of the corner panels
CORNER_W = 50.0
BULKHEAD_X = 90.0        # bulkhead centre planes at X = +/-90
Y_MID = T + PANEL_H / 2  # 132.7, mid-height of the box

MAIN_OD, MAIN_Y, MAIN_LEN = 114.3, 187.0, 300 + 2 * 7.9 + 12.6 + 10.0   # 334.5 (Rev B supplier CAD)
BATT_OD, BATT_Y, BATT_LEN = 88.9, 67.0, 300 + 2 * 7.9 + 9.0 + 6.0      # 330.8
MAIN_CAP_OD, MAIN_CAPS_T = 120.4, 12.6 + 10.0   # end caps are wider than the tube; both caps' thickness
BATT_CAP_OD, BATT_CAPS_T = 95.0, 9.0 + 6.0
MAIN_PORTS_L, BATT_PORTS_L = 0.080, 0.031       # penetrators, vents, cap screws (Rev B CAD volume)
MAIN_HOLE, BATT_HOLE = 117.0, 92.0      # bulkhead holes (lined with 1.5 mm neoprene)

# Rev B frame changes: lightening windows (w, h, corner R, count per part) and two ground skids
PLATE_WIN = (130.0, 34.0, 8.0, 2)        # top and bottom plate
SIDE_WIN = (44.0, 62.0, 8.0, 4)          # each side panel
SKID_L, SKID_W, SKID_R, SKID_Z = 230.0, 18.0, 8.9, 105.0   # 12.7 thick, under the bottom plate
HANDLE_MASS, HANDLE_Y = 0.157, 287.9     # formed 316 rod handle (Rev B CAD)
H_THRUST_Y = Y_MID       # horizontal-thruster axis height on the corner panels (see PITCH AT CRUISE)

FOAM_L, FOAM_W, FOAM_H, FOAM_GAP = 118.0, 230.0, 30.0, 60.0   # fore + aft blocks, 60 mm gap at X=0 for the handle
FOAM_RHO = 192.0         # kg/m3, Blue Robotics R-3312 class
WATER_RHO = 997.0        # pool water at ~26 C
HDPE_RHO, LEAD_RHO = 955.0, 11340.0

# T200, measured from Blue Robotics STEP (v1/cad/vendor/T200.STEP).
# Distances along the thruster axis are from the centre of the mounting-hole
# pattern ("foot centre"). + = toward the nozzle exit (tail), - = toward nose.
T200_AXIS_OFFSET = 49.0  # mounting face to thruster axis
T200_DUCT_R = 48.3
T200_NOSE_END, T200_TAIL_END = -72.65, 40.77
T200_BODY_WIDE_FROM = -47.25            # nose-cone section (r~20) is ahead of this
T200_CENTROID = -11.3                   # volume centroid along the axis (SolidWorks, Rev B STEP)
T200_MASS, T200_WATER_WEIGHT = 0.427, 0.239

# Thrust per T200 at 14.8 V (interpolated manufacturer data, Electrical_Budget_v1)
F_FULL, R_FULL = 47.19, 36.66           # N at 1900 / 1100 us
F_LIM, R_LIM = 16.28, 12.93             # N at 1700 / 1300 us (commissioning limit)

s = math.sqrt(0.5)


def v_add(a, b, k=1.0):
    return tuple(x + k * y for x, y in zip(a, b))


# ----------------------------------------------------------------- thrusters
def horizontal(name, icd, xs, zs, nose, y=H_THRUST_Y):
    """Horizontal thruster on a corner panel. xs/zs = sign of the corner."""
    face_mid = (xs * (PLATE_L / 2 - CHAMFER / 2), zs * (PLATE_W / 2 - CHAMFER / 2))
    normal = (xs * s, zs * s)
    axis_pt = v_add(face_mid, normal, T200_AXIS_OFFSET)
    return dict(name=name, icd=icd, foot=(face_mid[0], y, face_mid[1]),
                axis=(axis_pt[0], y, axis_pt[1]), nose=(nose[0], 0.0, nose[1]))


def horizontals(y=H_THRUST_Y):
    return [
        horizontal("FP  front-port", "M1", +1, -1, (s, s), y),     # nose fwd-stbd (inboard)
        horizontal("FS  front-stbd", "M2", +1, +1, (s, -s), y),    # nose fwd-port (inboard)
        horizontal("RP  rear-port", "M3", -1, -1, (s, -s), y),     # nose fwd-port (outboard)
        horizontal("RS  rear-stbd", "M4", -1, +1, (s, s), y),      # nose fwd-stbd (outboard)
    ]


THRUSTERS = horizontals()
V_FOOT_Y = 150.0
for name, icd, zs in (("VP  vert-port", "M5", -1), ("VS  vert-stbd", "M6", +1)):
    THRUSTERS.append(dict(name=name, icd=icd,
                          foot=(0.0, V_FOOT_Y, zs * PLATE_W / 2),
                          axis=(0.0, V_FOOT_Y, zs * (PLATE_W / 2 + T200_AXIS_OFFSET)),
                          nose=(0.0, -1.0, 0.0)))        # nose DOWN


def axial_point(th, d):
    return v_add(th["axis"], th["nose"], -d)   # d>0 toward tail, nose = -axis dir


def mid_point(th):
    return axial_point(th, (T200_NOSE_END + T200_TAIL_END) / 2)


# --------------------------------------------------------------- clearances
def samples(th, step=1.0):
    """Points on the thruster's outer surface, simplified to two cylinders."""
    n = th["nose"]
    helper = (0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0)
    p1 = (n[1] * helper[2] - n[2] * helper[1], n[2] * helper[0] - n[0] * helper[2],
          n[0] * helper[1] - n[1] * helper[0])
    m = math.sqrt(sum(c * c for c in p1)); p1 = tuple(c / m for c in p1)
    p2 = (n[1] * p1[2] - n[2] * p1[1], n[2] * p1[0] - n[0] * p1[2], n[0] * p1[1] - n[1] * p1[0])
    d = T200_NOSE_END
    while d <= T200_TAIL_END:
        r = T200_DUCT_R if d >= T200_BODY_WIDE_FROM else 20.0
        c = axial_point(th, d)
        for k in range(72):
            a = 2 * math.pi * k / 72
            yield v_add(v_add(c, p1, r * math.cos(a)), p2, r * math.sin(a))
        d += step


pts = {th["name"]: list(samples(th)) for th in THRUSTERS}
allp = [p for v in pts.values() for p in v]
env = [(min(p[i] for p in allp), max(p[i] for p in allp)) for i in range(3)]

checks = []
# 1. rear horizontals must leave the straight-back service path of both tubes clear
for th in THRUSTERS[2:4]:
    behind = [abs(p[2]) for p in pts[th["name"]] if p[0] < -MAIN_LEN / 2 + 5]
    checks.append((f"{th['name']}: closest |Z| behind the rear end caps", min(behind),
                   f"> {MAIN_OD/2:.2f} so the main tube cap + tray slide straight out"))
# 2. horizontals vs the side panels (box |X|<=SIDE_L/2, PLATE_W/2-T<=|Z|<=PLATE_W/2)
def dist_to_box(p, lo, hi):
    return math.sqrt(sum(max(l - c, 0, c - h) ** 2 for c, l, h in zip(p, lo, hi)))


for th in THRUSTERS[:4]:
    zs = 1 if th["foot"][2] > 0 else -1
    lo = (-SIDE_L / 2, T, min(zs * (PLATE_W / 2 - T), zs * PLATE_W / 2))
    hi = (SIDE_L / 2, T + PANEL_H, max(zs * (PLATE_W / 2 - T), zs * PLATE_W / 2))
    checks.append((f"{th['name']}: closest distance to side panel", min(dist_to_box(p, lo, hi) for p in pts[th["name"]]), "> 0"))
# 3. vertical thrusters vs horizontals, and duct vs plate edge
vx = [p for th in THRUSTERS[4:] for p in pts[th["name"]]]
hx = [p for th in THRUSTERS[:4] for p in pts[th["name"]]]
gap_vh = min(abs(a[0]) - T200_DUCT_R for a in hx if abs(a[2]) > PLATE_W / 2 and abs(a[0]) < 150)
checks.append(("Vertical duct (|X|<=48.3) to nearest horizontal-thruster point, in X", gap_vh, "> 0"))
checks.append(("Vertical duct to plate edge / panel face", T200_AXIS_OFFSET - T200_DUCT_R, "> 0 (flush mount)"))
# 4. corner-panel inner face vs main tube where the tube ends
corner_inner_at_cap = (PLATE_W / 2 - (MAIN_LEN / 2 - (PLATE_L / 2 - CHAMFER))) - T * math.sqrt(2)
checks.append(("Corner-panel inner face |Z| at the tube end-cap X", corner_inner_at_cap, f"> {MAIN_OD/2:.2f}"))
# 5. bulkhead web between the two tube holes, and above the main hole
checks.append(("Bulkhead web between tube holes", (MAIN_Y - MAIN_HOLE / 2) - (BATT_Y + BATT_HOLE / 2), ">= 12"))
checks.append(("Bulkhead material above main hole", (T + PANEL_H) - (MAIN_Y + MAIN_HOLE / 2), ">= 6"))
checks.append(("Bulkhead material below battery hole", (BATT_Y - BATT_HOLE / 2) - T, ">= 6"))
checks.append(("Tube end caps inside plate outline (front/rear)", PLATE_L / 2 - MAIN_LEN / 2, ">= 10"))
# 6. camera view: camera ~18 mm behind the inside of the front cap, on the tube axis
CAM = (MAIN_LEN / 2 - 12.7 - 7.9 - 18, MAIN_Y, 0.0)


def camera_clearance(points):
    return min(math.degrees(math.atan2(math.hypot(p[1] - CAM[1], p[2] - CAM[2]), p[0] - CAM[0]))
               for p in points if p[0] > CAM[0] + 1)


checks.append(("Nearest thruster to camera axis, degrees off-axis", camera_clearance(hx), "> ~32 (half of ~64 deg in-water HFOV)"))

# -------------------------------------------------------------- mass budget
def cyl_vol(od, length):
    return math.pi * (od / 2) ** 2 * length / 1e6   # litres


def enclosure_vol(od, length, cap_od, caps_t, ports):
    """Sealed enclosure displaces its outer envelope (air included) plus external ports."""
    return cyl_vol(od, length - caps_t) + cyl_vol(cap_od, caps_t) + ports


def rrect(w, h, r, n=1):
    return n * (w * h - (4 - math.pi) * r * r)     # area of n rounded rectangles


# joint/bolt holes are ignored: the HDPE total runs ~1.5 % above the Rev B CAD
plate_area = PLATE_L * PLATE_W - 4 * 0.5 * CHAMFER ** 2 - rrect(*PLATE_WIN)
side_area = SIDE_L * PANEL_H - rrect(*SIDE_WIN)
bulk_area = (PLATE_W - 2 * T) * PANEL_H - math.pi / 4 * (MAIN_HOLE ** 2 + BATT_HOLE ** 2)
hdpe = {
    "Bottom plate": (plate_area * T / 1e6, T / 2),
    "Top plate": (plate_area * T / 1e6, T + PANEL_H + T / 2),
    "Side panels (2)": (2 * side_area * T / 1e6, Y_MID),
    "Corner panels (4)": (4 * CORNER_W * PANEL_H * T / 1e6, Y_MID),
    "Bulkheads (2)": (2 * bulk_area * T / 1e6, 125.0),
    "Skids (2)": (2 * rrect(SKID_L, SKID_W, SKID_R) * T / 1e6, -T / 2),
}
foam_vol = 2 * FOAM_L * FOAM_W * FOAM_H / 1e6
top = T + PANEL_H + T
items = []   # (name, mass kg, displaced volume L, y mm)
for k, (vol, y) in hdpe.items():
    items.append((f"HDPE {k}", vol * HDPE_RHO / 1000, vol, y))
items += [
    # 4in acrylic tube 746 g, 2 flanges 214 g, acrylic cap 135 g, 18-hole Al cap 196 g,
    # ~10 penetrators/vent 100 g, electronics + tray + wiring ~600 g
    ("Main enclosure 4in x 300 + electronics", 1.99,
     enclosure_vol(MAIN_OD, MAIN_LEN, MAIN_CAP_OD, MAIN_CAPS_T, MAIN_PORTS_L), MAIN_Y),
    # 3in tube 560 g, flanges 162 g, caps 58+97 g, penetrator/vent 25 g, battery 1152 g, packing 20 g
    ("Battery enclosure 3in x 300 + 18Ah pack", 2.07,
     enclosure_vol(BATT_OD, BATT_LEN, BATT_CAP_OD, BATT_CAPS_T, BATT_PORTS_L), BATT_Y),
    ("4 x T200 horizontal (1 m cable)", 4 * T200_MASS, 4 * (T200_MASS - T200_WATER_WEIGHT), H_THRUST_Y),
    ("2 x T200 vertical (1 m cable)", 2 * T200_MASS, 2 * (T200_MASS - T200_WATER_WEIGHT),
     axial_point(THRUSTERS[4], T200_CENTROID)[1]),
    ("316 SS fasteners", 0.35, 0.35 / 7.9, Y_MID),
    ("Handle (formed 316 rod)", HANDLE_MASS, HANDLE_MASS / 7.9, HANDLE_Y),
    ("Bar30, strain relief, cable ties", 0.20, 0.08, 170.0),
    ("Foam R-3312 (2 blocks)", foam_vol * FOAM_RHO / 1000, foam_vol, top + FOAM_H / 2),
]
m0 = sum(i[1] for i in items)
b0 = sum(i[2] for i in items) * WATER_RHO / 1000
TARGET_FRACTION = 0.033   # net buoyancy = 3.3 % of displaced weight (range 2-5 %)
# solve lead ballast so that (B - m) = f * B
k_lead = 1 - WATER_RHO / LEAD_RHO
lead = ((1 - TARGET_FRACTION) * b0 - m0) / (1 - (1 - TARGET_FRACTION) * (WATER_RHO / LEAD_RHO))
lead = max(lead, 0.0)
BALLAST_Y = T + 11     # two 50 x 25 x 22 mm lead bars
items.append(("Lead ballast (2 bars, in slots)", lead, lead / LEAD_RHO * 1000, BALLAST_Y))

mass = sum(i[1] for i in items)
vol = sum(i[2] for i in items)
buoy = vol * WATER_RHO / 1000
cg = sum(i[1] * i[3] for i in items) / mass
cb = sum(i[2] * i[3] for i in items) / vol
net = buoy - mass
restoring = mass * 9.80665 * (cb - cg) / 1000      # N m per rad of pitch or roll

# ----------------------------------------------------------- pitch at cruise
# At steady speed, thrust and drag are equal and opposite. If the drag acts above the
# thrust line they form a nose-up couple, and only CB-over-CG resists it (pitch is passive:
# both verticals sit at X = 0). Thrust through the CG only matters while accelerating.
# Drag centre ~ centroid of the front silhouette (Y-Z), built on a 1 mm grid.
def front_silhouette(thrusters):
    def covered(y, z):
        if abs(z) <= PLATE_W / 2 and 0 <= y <= top:                                  # box: plates, bulkhead, panels
            return True
        if abs(z) <= FOAM_W / 2 and top <= y <= top + FOAM_H:                        # foam blocks
            return True
        if abs(z) <= 75 and top + FOAM_H <= y <= top + FOAM_H + 10:                  # handle grip
            return True
        if abs(abs(z) - SKID_Z) <= SKID_W / 2 and -T <= y <= 0:                      # skids
            return True
        for th in thrusters:
            ax, ay, az = th["axis"]; nx, ny, nz = th["nose"]
            for d0, d1, r in ((T200_NOSE_END, T200_BODY_WIDE_FROM, 20.0), (T200_BODY_WIDE_FROM, T200_TAIL_END, T200_DUCT_R)):
                if abs(ny) > 0.9:                          # vertical axis: disc at every height it spans
                    y0, y1 = sorted((ay - ny * d0, ay - ny * d1))
                    if y0 <= y <= y1 and abs(z - az) <= r:
                        return True
                elif abs(y - ay) < r:                      # horizontal axis at 45 deg: slab of half-width w
                    w = math.sqrt(r * r - (y - ay) ** 2) * abs(nx)
                    z0, z1 = sorted((az - nz * d0, az - nz * d1))
                    if z0 - w <= z <= z1 + w:
                        return True
        return False

    area = ysum = 0.0
    for yi in range(-13, int(top + FOAM_H + 11)):
        for zi in range(-235, 235):
            if covered(yi + 0.5, zi + 0.5):
                area += 1; ysum += yi + 0.5
    return area / 1e6, ysum / area


front_area, drag_y = front_silhouette(THRUSTERS)
F_CRUISE = {"commissioning limit": 4 * F_LIM * s, "full throttle": 4 * F_FULL * s}


def cruise_pitch(thrust_y, force):
    m = force * (drag_y - thrust_y) / 1000
    return math.degrees(math.asin(max(-1.0, min(1.0, m / restoring))))


TETHER_Y = MAIN_Y        # tether leaves through the main tube's rear cap
raised = horizontals(drag_y)
raised_pts = [p for th in raised for p in samples(th)]

# --------------------------------------------------------- control authority
def arm(th):
    x, _, z = th["axis"]; ux, _, uz = th["nose"]
    return z * ux - x * uz     # yaw moment about +Y per newton, mm


a = abs(arm(THRUSTERS[0])) / 1000
authority = {
    "Surge fwd (N)": (4 * F_FULL * s, 4 * F_LIM * s),
    "Surge rev (N)": (4 * R_FULL * s, 4 * R_LIM * s),
    "Sway (N)": (4 * R_FULL * s, 4 * R_LIM * s),
    "Yaw (N m)": (4 * R_FULL * a, 4 * R_LIM * a),
    "Heave down (N)": (2 * F_FULL, 2 * F_LIM),
    "Heave up (N, plus buoyancy)": (2 * R_FULL, 2 * R_LIM),
    "Roll (N m)": (2 * R_FULL * (PLATE_W / 2 + T200_AXIS_OFFSET) / 1000,
                   2 * R_LIM * (PLATE_W / 2 + T200_AXIS_OFFSET) / 1000),
}

# ------------------------------------------------------------------- output
def f(v):
    return f"{v:8.1f}"


print("ARGUS V1 design check  (units: mm, kg, L, N)\n")
print("THRUSTERS  foot centre = centre of the M6 hole on the mounting face")
print(f"{'':16}{'ICD':4}{'foot X':>8}{'foot Y':>8}{'foot Z':>8}  {'axis X':>8}{'axis Z':>8}  nose dir")
for th in THRUSTERS:
    fx, fy, fz = th["foot"]; ax, _, az = th["axis"]
    print(f"{th['name']:16}{th['icd']:4}{f(fx)}{f(fy)}{f(fz)}  {f(ax)}{f(az)}  "
          f"({th['nose'][0]:+.3f}, {th['nose'][1]:+.3f}, {th['nose'][2]:+.3f})")
print(f"\nYaw arm of each horizontal thruster: {a*1000:.1f} mm")
print(f"\nENVELOPE (thrusters included, handle excluded)")
print(f"  X {env[0][0]:.0f} .. {env[0][1]:.0f}  -> length {env[0][1]-env[0][0]:.0f}")
print(f"  Z {env[2][0]:.0f} .. {env[2][1]:.0f}  -> width  {env[2][1]-env[2][0]:.0f}")
print(f"  Y 0 .. {top + FOAM_H:.0f} to top of foam; {top + 40:.0f} to top of handle")
print("\nCLEARANCE CHECKS")
for name, val, rule in checks:
    print(f"  {val:7.1f}  {name}   (need {rule})")
print("\nMASS AND BUOYANCY BUDGET")
print(f"  {'item':44}{'mass':>7}{'vol':>7}{'Y':>7}")
for n, m, v, y in items:
    print(f"  {n:44}{m:7.2f}{v:7.2f}{y:7.0f}")
print(f"  {'TOTAL':44}{mass:7.2f}{vol:7.2f}")
print(f"\n  Dry mass               {mass:6.2f} kg")
print(f"  Displaced volume       {vol:6.2f} L  -> buoyancy {buoy:.2f} kg")
print(f"  Net buoyancy           {net:+6.2f} kg = {net*9.80665:+.1f} N = {100*net/buoy:.1f} % of displaced weight")
print(f"  Lead ballast needed    {lead:6.2f} kg at Y={BALLAST_Y:.0f}")
print(f"  CG height              {cg:6.1f} mm")
print(f"  CB height              {cb:6.1f} mm")
print(f"  CB above CG (BG)       {cb-cg:6.1f} mm   restoring {restoring:.2f} N m per rad   (guide target 15-30 mm)")
print(f"  Horizontal thrust line {H_THRUST_Y:6.1f} mm  ({H_THRUST_Y-cg:+.1f} from CG)")
print("\nPITCH AT CRUISE   steady speed, thrust = drag; + = nose up")
print(f"  Front silhouette       {front_area:6.3f} m2, centroid (drag centre) Y = {drag_y:.1f} mm")
print(f"  Drag centre above thrust line {drag_y-H_THRUST_Y:+.1f} mm  (foam and handle on top are the cause)")
for k, force in F_CRUISE.items():
    print(f"  {k:22} surge {force:5.1f} N  -> {cruise_pitch(H_THRUST_Y, force):+5.1f} deg")
print(f"  Tether drag adds       {math.degrees((TETHER_Y - H_THRUST_Y) / 1000 / restoring):+.1f} deg per N of pull at the rear cap")
print(f"  Fix: thrust line at Y = {drag_y:.1f} (+{drag_y-H_THRUST_Y:.1f} mm on the corner panels) -> "
      f"{cruise_pitch(drag_y, F_CRUISE['commissioning limit']):+.1f} deg; "
      f"camera clearance {camera_clearance(raised_pts):.1f} deg (now {camera_clearance(hx):.1f}), "
      f"duct top Y {drag_y + T200_DUCT_R:.0f} < panel top {T + PANEL_H:.0f}")
print("\nCONTROL AUTHORITY   full throttle @14.8 V | commissioning limit 1300-1700 us")
for k, (full, lim) in authority.items():
    print(f"  {k:30}{full:8.1f}  | {lim:7.1f}")
