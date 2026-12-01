"""ARGUS V1 - extra checks for the PDR and the $300 float-test article.

v1_design_check.py gives the baseline (mass, volume, CG, CB, BG, pitch at
cruise). This script takes those results and answers the questions the
design review has to close before the frame is cut:

  1. How far off level does each "loose" item tip the vehicle?
     (tube sliding in the bulkheads, battery sliding in its tube)
  2. How much pitch can the sliding ballast correct?
  3. What should the float test, inclining test and tow test read?
  4. What should each dummy part weigh in water?
  5. Rough frame-strength and power numbers.

Coordinates: X forward, Y up, Z starboard, origin at the bottom face of the
bottom plate (same as the CAD). Units: mm, kg, L, N. Standard library only.

    python v1/calc/pdr_checks.py
"""
import math

G, RHO = 9.81, 997.0                      # pool water at ~26 C

# ------------------------------------------- baseline from v1_design_check.py
MASS, VOL_L = 13.20, 13.69                # kg, L  (Rev B)
CG_Y, CB_Y = 129.2, 152.9                 # mm
BG = CB_Y - CG_Y                          # 23.7 mm
W = MASS * G                              # N
K = W * BG / 1000                         # restoring stiffness, N m per rad (pitch = roll when submerged)

# ------------------------------------------------ geometry read from Rev B CAD
# component_manifest.json bounding boxes (X ranges)
BULKHEAD_FACE_X = 96.3                    # outer faces of the fore/aft bulkheads, +/-
MAIN_CAP_INNER_X = (154.6, -157.2)        # front / rear end-cap faces nearest the bulkheads
MAIN_SLIP = (MAIN_CAP_INNER_X[0] - BULKHEAD_FACE_X, -MAIN_CAP_INNER_X[1] - BULKHEAD_FACE_X)
BATT_FREE_LEN = 129.4 - (-132.4)          # between the 3" flange pistons
BATT_LEN, BATT_MASS = 146.0, 1.152        # Blue Robotics 4S6P 18 Ah
BATT_SLIP = (BATT_FREE_LEN - BATT_LEN) / 2

MAIN_ENC_MASS, MAIN_ENC_VOL = 1.99, 3.58  # 4" tube + electronics (estimate, +/-20 %)
BATT_ENC_MASS, BATT_ENC_VOL = 2.07, 2.10  # 3" tube + battery
T200_MASS, T200_WATER = 0.427, 0.239
FOAM_VOL_L, FOAM_RHO = 1.63, 192.0
BALLAST_MASS, BALLAST_SLIDE = 0.73, 55.0  # two lead bars, slots allow +/-55 mm in X
LEAD_RHO, STEEL_RHO, XPS_RHO = 11340.0, 7850.0, 30.0

DRAG_AREA, DRAG_CD = 0.098, 1.0           # front silhouette m2 (CAD), bluff-box Cd guess
DRAG_ABOVE_THRUST = 13.3                  # mm, drag centre above the thrust line (CAD)
F_LIMIT, F_FULL = 46.0, 133.5             # N surge, commissioning limit / full throttle


def tilt_deg(moment_nm):
    """Steady tilt from a pitching/rolling moment, using the exact tan form."""
    return math.degrees(math.atan(moment_nm / K))


def in_water(mass_kg, vol_l):
    """Apparent weight in water, kg. Negative = it floats (lift)."""
    return mass_kg - RHO * vol_l / 1000


def line(label, value, unit="", note=""):
    print(f"  {label:<46}{value:>9} {unit:<6}{note}")


print("ARGUS V1 - PDR checks   (baseline: Rev B, v1_design_check.py)\n")
print("STABILITY BASELINE")
line("Dry mass", f"{MASS:.2f}", "kg")
line("BG (CB above CG)", f"{BG:.1f}", "mm", "target 15-30")
line("Restoring stiffness W*BG", f"{K:.2f}", "N m/rad")
line("Tilt per 1 mm of CG offset in X or Z", f"{tilt_deg(W * 0.001):.1f}", "deg", "level +/-3 deg needs CG within ~1.2 mm of CB")

print("\nTRIM ADJUSTMENT RANGE  (sliding lead in the bottom-plate slots)")
m_ballast = in_water(BALLAST_MASS, BALLAST_MASS / LEAD_RHO * 1000) * G * BALLAST_SLIDE / 1000
line("Ballast moment at full slide", f"{m_ballast:.2f}", "N m")
line("Pitch it can correct", f"+/-{tilt_deg(m_ballast):.1f}", "deg")

print("\nLOOSE ITEMS  (what tilts the vehicle if it is not positively located)")
main_net = -in_water(MAIN_ENC_MASS, MAIN_ENC_VOL)       # net upward force, kg
line("Main enclosure net lift", f"{main_net:.2f}", "kg")
line("Main tube free travel fwd / aft (end cap to bulkhead)", f"{MAIN_SLIP[0]:.0f} / {MAIN_SLIP[1]:.0f}", "mm", "only neoprene friction holds it")
for d in (5, 10, max(MAIN_SLIP)):
    line(f"  main tube slides {d:.0f} mm -> pitch", f"{tilt_deg(main_net * G * d / 1000):.1f}", "deg")
batt_net = -in_water(BATT_ENC_MASS, BATT_ENC_VOL)
line("Battery enclosure net lift", f"{batt_net:.2f}", "kg", "almost neutral, so tube slip barely matters")
line("Battery pack free travel inside 3\" tube", f"+/-{BATT_SLIP:.0f}", "mm", f"{BATT_FREE_LEN:.0f} mm free vs {BATT_LEN:.0f} mm pack")
for d in (10, 25, BATT_SLIP):
    line(f"  pack slides {d:.0f} mm -> pitch", f"{tilt_deg(BATT_MASS * G * d / 1000):.1f}", "deg")
line("Electronics CG 20 mm off the tube centre", f"{tilt_deg(MAIN_ENC_MASS * 0.5 * G * 0.020):.1f}", "deg", "if half the 1.99 kg sits 20 mm off-centre")

print("\nPITCH AT CRUISE  (drag centre above thrust line -> nose up)")
for v in (0.3, 0.5, 0.75, 1.0):
    drag = 0.5 * RHO * DRAG_CD * DRAG_AREA * v * v
    line(f"  {v:.2f} m/s: drag {drag:4.1f} N -> pitch", f"{tilt_deg(drag * DRAG_ABOVE_THRUST / 1000):.1f}", "deg")
for label, f in (("commissioning limit", F_LIMIT), ("full throttle", F_FULL)):
    v = math.sqrt(2 * f / (RHO * DRAG_CD * DRAG_AREA))
    line(f"  {label}: {f:.0f} N -> speed {v:.2f} m/s, pitch", f"{tilt_deg(f * DRAG_ABOVE_THRUST / 1000):.1f}", "deg")
for cd in (0.8, 1.2):
    v = math.sqrt(2 * F_LIMIT / (RHO * cd * DRAG_AREA))
    line(f"  speed at commissioning limit if Cd = {cd}", f"{v:.2f}", "m/s", "requirement >= 0.3")

print("\nFLOAT TEST PREDICTIONS  (test article with matched dummies)")
net_kg = RHO * VOL_L / 1000 - MASS
line("Net buoyancy (design)", f"+{net_kg:.2f}", "kg", "pass band +0.28 to +0.70 (2-5 %)")
foam_lift_r3312 = FOAM_VOL_L * (RHO - FOAM_RHO) / 1000
xps_vol = foam_lift_r3312 / ((RHO - XPS_RHO) / 1000)
line("If R-3312 is swapped for pink/blue XPS: same lift needs", f"{xps_vol:.2f}", "L", f"vs {FOAM_VOL_L} L (or keep the size, add {(xps_vol and (FOAM_VOL_L * (RHO - XPS_RHO) / 1000 - foam_lift_r3312)):.2f} kg)")
for w_air in (0.2, 0.5):
    w_wet = in_water(w_air, w_air / STEEL_RHO * 1000)
    line(f"Inclining test: {w_air*1000:.0f} g steel hung at side panel (Z=130)", f"{tilt_deg(w_wet * G * 0.130):.1f}", "deg", "roll; BG = w*d/(W*tan(angle))")
print("  Tie-down line correction: a line of tension T at depth h below CB adds T*h to the")
print("  stiffness. With T = net buoyancy (4.4 N) at the skid (h ~ 166 mm) that is",
      f"+{4.4 * 0.166 / K * 100:.0f} %. Trim to within +/-50 g of neutral first.")

print("\nDUMMY TARGETS  (weigh each one hanging under a luggage scale in a bucket)")
line("Main 4\" enclosure dummy, in-water weight", f"{in_water(MAIN_ENC_MASS, MAIN_ENC_VOL):+.2f}", "kg", "(negative = floats; 4\" Sch 40 PVC is the same 114.3 mm OD)")
line("Battery 3\" enclosure dummy, in-water weight", f"{in_water(BATT_ENC_MASS, BATT_ENC_VOL):+.2f}", "kg", "(3\" Sch 40 PVC is the same 88.9 mm OD)")
line("Each T200 dummy, in-water weight", f"{T200_WATER:+.3f}", "kg", f"= {T200_WATER / (1 - RHO / STEEL_RHO):.3f} kg of steel in air if pure steel")
line("Foam (both blocks), in-water weight", f"{in_water(FOAM_VOL_L * FOAM_RHO / 1000, FOAM_VOL_L):+.2f}", "kg")

print("\nFRAME STRENGTH  (rough hand checks; coupon and proof tests confirm)")
lift = 3 * W
line("Handle design load (3 x weight)", f"{lift:.0f}", "N", "~40 kg on a luggage scale")
n_top = 6 + 8 + 4
line(f"Per top-plate edge screw ({n_top} screws)", f"{lift / n_top:.0f}", "N", "#8 in HDPE edge, expect several hundred N pull-out")
b, t, arm = 0.060, 0.0127, 0.052          # strip under one handle foot, foot to side panel
sigma = 6 * (lift / 2) * arm / (b * t * t) / 1e6
line("Top-plate bending under a handle foot (pessimistic)", f"{sigma:.1f}", "MPa", f"HDPE yield ~22 -> margin {22 / sigma:.1f}x")
engage = 31.75 - 12.7
line("#8 x 1-1/4\" thread engagement in the mating edge", f"{engage:.1f}", "mm", "pilot is 30 deep; screw only reaches this far")
line("Thruster thrust per mount (full throttle)", "47", "N", "4 x M3 + 1 x M6 -> negligible")

print("\nPOWER  (from Planning/.../Electrical_Budget_v1.md, 14.8 V)")
i_lim = 6 * 4.172 + 15 / 14.8
line("6 thrusters at the 1300-1700 us limit + 15 W aux", f"{i_lim:.0f}", "A", "cap 40 A")
line("Endurance, 18 Ah pack, 20 % reserve, at 19 A avg", f"{18 * 0.8 / 19 * 60:.0f}", "min", "requirement 45")
line("Unrestricted 6-thruster peak", "134", "A", "battery is 60 A continuous -> limits are mandatory")
