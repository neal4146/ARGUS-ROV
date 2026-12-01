# Analysis: stability, buoyancy, strength, power

Every number here is printed by a script in this repo. Change an input, rerun, and the numbers update.

| Script | Output | Covers |
|---|---|---|
| [`v1/calc/v1_design_check.py`](../v1/calc/v1_design_check.py) | [`v1_design_check_results.txt`](../v1/calc/v1_design_check_results.txt) | Thruster positions, envelope, clearances, mass/buoyancy budget, CG/CB, pitch at cruise, control authority |
| [`v1/calc/pdr_checks.py`](../v1/calc/pdr_checks.py) | [`pdr_checks_results.txt`](../v1/calc/pdr_checks_results.txt) | Trim range, loose items, float-test predictions, dummy targets, hand strength checks, power |
| [`v1/cad/check_revE_fit.py`](../v1/cad/check_revE_fit.py) | [`fit_check.json`](../v1/cad/revE_cage_sketch/fit_check.json) | Rev E joints, pilots, bearing, thruster and tube clearances |
| [`v1/cad/check_revE_plate_fe.py`](../v1/cad/check_revE_plate_fe.py) | [`strength_fe.json`](../v1/cad/revE_cage_sketch/strength_fe.json) | Mindlin plate FE of the Rev E top loop and bottom ladder |
| [`v1/calc/ARGUS_Hydrostatics_Template.xlsx`](../v1/calc/ARGUS_Hydrostatics_Template.xlsx) | — | Fill-in budget for weighing real parts; gated compare against the design numbers |

[← back to README](../README.md)

---

## Mass and buoyancy (Rev B baseline)

| Item | Mass (kg) | Volume (L) | Height Y (mm) |
|---|---|---|---|
| HDPE frame (plates, panels, bulkheads, skids) | 4.82 | 5.05 | ~130 |
| Electronics enclosure + electronics | 1.99 | 3.58 | 187 |
| Battery enclosure + 18 Ah pack | 2.07 | 2.10 | 67 |
| 6 × T200 | 2.56 | 1.13 | 133–139 |
| Fasteners, handle, Bar30, strain relief | 0.71 | 0.14 | — |
| Foam (R-3312, 2 blocks) | 0.31 | 1.63 | 280 |
| Lead ballast (2 bars, sliding) | 0.73 | 0.06 | 24 |
| **Total** | **13.20** | **13.69** | |

- **Net buoyancy +0.45 kg (+4.4 N, +3.3 %)**, inside the +2 % to +5 % band → floats up on power loss.
- **CG Y 129.2 · CB Y 152.9 · BG 23.7 mm** (target 15–30), restoring stiffness 3.07 N·m/rad.
- The Rev B STEP opened in SolidWorks Mass Properties agrees: BG 23.1 mm, net +0.54 kg.
- The foam supplies 61 % of BG; the battery tube is almost neutral in water.
- Enclosure and electronics masses are ±20 % estimates, which move BG between 21 and 25 mm. That is why the ballast slides and the foam can be trimmed: final numbers are set in the tank.
- The lighter Rev C/D/E frames (3.1–3.5 kg vs 4.75) change mass and volume almost equally, because HDPE is close to neutral in water.

## Trim and loose items

| Check | Result |
|---|---|
| Tilt per 1 mm of CG offset (X or Z) | 2.4° → level ±3° needs CG within ~1.2 mm of CB |
| Sliding-lead correction range | ±6.7° pitch |
| Main tube net lift | 1.58 kg — free travel 58 / 61 mm fwd / aft on Rev B |
| Main tube slides 5 / 10 / 61 mm | 1.4° / 2.9° / **17.1°** pitch |
| Battery pack slides 10 / 25 / 58 mm inside its tube | 2.1° / 5.3° / **12.0°** pitch |
| Electronics CG 20 mm off the tube centre | 3.6° |

**Conclusion:** the tubes and the battery pack need positive axial stops. Rev C added cradles and stop collars; Rev E's hardware list includes four tube stops. The battery pack also has to be located inside its tube.

## Pitch at cruise

See [PROPULSION.md → Pitch at cruise](PROPULSION.md#pitch-at-cruise). The drag centre sits 13.3 mm above the thrust line → ~11° nose-up at the PWM limit, fixed by the slotted corner-thruster mounts.

## Float test predictions (this semester's test)

The $300 plan builds the real frame and hangs dummies matched to each real part's **in-water weight** (weigh each one under a luggage scale in a bucket).

| Dummy | In-water weight target | Note |
|---|---|---|
| Main 4" enclosure | −1.58 kg (floats) | 4" Sch 40 PVC has the same 114.3 mm OD |
| Battery 3" enclosure | −0.02 kg | 3" Sch 40 PVC has the same 88.9 mm OD |
| Each T200 | +0.239 kg | ≈ 0.274 kg of steel in air |
| Foam (both blocks) | −1.31 kg | |

| Prediction | Value |
|---|---|
| Net buoyancy | +0.45 kg (pass band +0.28 to +0.70) |
| Swapping R-3312 for pink/blue XPS foam | 1.36 L gives the same lift (vs 1.63 L) |
| Inclining test, 200 g at the side panel (Z = 130) | 4.1° roll → BG = w·d / (W·tan θ) |
| Inclining test, 500 g | 10.3° roll |
| Tie-down line correction | A line at the skid adds ~24 % to the stiffness; trim to within ±50 g of neutral first |

## Clearances (Rev A/B)

| Check | Result | Needed |
|---|---|---|
| Rear thrusters vs end-cap slide-out path | 77.0 mm from centreline | > 57.2 |
| Horizontal thrusters to side panels | ≥ 7.8 mm | > 0 |
| Vertical duct to nearest horizontal thruster | 79.2 mm | > 0 |
| Corner-panel inner face at the end caps | 77.8 mm | > 57.2 |
| Bulkhead web between / above / below tube holes | 15.5 / 7.2 / 8.3 mm | ≥ 12 / 6 / 6 |
| End caps inside plate outline | 15.8 mm each end | ≥ 10 |
| Nearest thruster to the camera axis | 39.3° | > ~32° (in-water half FOV) |

Rev E fit audit (Nov 30): every hole lands on a pilot, thrusters clear at both ends of the slot travel, both tubes slide out both ways.

## Strength

**Hand checks (pdr_checks):**

| Check | Result |
|---|---|
| Handle design load (3 × weight) | 388 N (~40 kg on a luggage scale) |
| Per top-plate edge screw (18 screws) | 22 N — a #8 in an HDPE edge holds several hundred N |
| Top-plate bending under a handle foot (pessimistic) | 6.3 MPa vs ~22 MPa yield → 3.5× |
| #8 × 1-1/4" thread engagement | 19.1 mm |
| Thrust per mount at full throttle | 47 N on 4 × M3 → negligible |

**Plate finite elements, Rev E** ([`check_revE_plate_fe.py`](../v1/cad/check_revE_plate_fe.py)): a self-written Mindlin–Reissner Q4 plate element (5 mm mesh, selective reduced integration, direct Cholesky solve) validated against a simply supported square plate within 5 % of the Timoshenko / exact Mindlin answers. HDPE E = 800 MPa (lower-bound short-term), ν = 0.46, yield 22 MPa, long-term creep allowable 7 MPa.

| Load case | Max deflection | Max von Mises | Factor vs yield | Factor vs creep |
|---|---|---|---|---|
| LC1: top loop lifted by the handle, 388 N over the two handle bolts, held at the 20 joint screws | 4.3 mm | 4.16 MPa | 5.3× | 1.7× |
| LC2: bottom ladder on its skids, 388 N over the 20 joint holes | 0.6 mm | 1.43 MPa | 15.4× | 4.9× |

| LC1 top loop | LC2 bottom ladder |
|---|---|
| ![](../v1/cad/revE_cage_sketch/strength_fe_LC1.png) | ![](../v1/cad/revE_cage_sketch/strength_fe_LC2.png) |

A SolidWorks Simulation cross-check is still planned (top-loop stiffness, the rim by the scallops, corner-panel screw pull-out at 120 N proof).

## Power

| Case | Value |
|---|---|
| 6 thrusters at the 1300–1700 µs limit + 15 W aux | 26 A (cap 40 A) |
| 45 min endurance on the 18 Ah pack with 20 % reserve | Met at averages up to 19.2 A |
| Pool profile | ~8.6 A average → ~100 min |
| Unrestricted 6-thruster peak | 134 A vs 60 A continuous battery rating → limits are mandatory |

## Design depth

Every purchased pressure part exceeds the 10 m design depth (2× the 5 m operating depth): 4" tube 100 m, 3" tube 135 m, T200 300 m, Bar30 300 m, R-3312 foam 182 m. Each enclosure is vacuum-tested at −15 inHg (≈ 5 m of water) for 15 min, ≤ 1 inHg loss, on arrival and after every reassembly.
