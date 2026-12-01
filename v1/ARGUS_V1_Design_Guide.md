# ARGUS V1: Design Guide and Set Numbers

**Pool vehicle, 5 m max depth · Rev A · 21 Sep 2026 · Neal Mehta (Propulsion / Systems)**
**Status: proposed baseline for the Week 5 configuration freeze. Get Hull lead (Evan) and PM (Luke) to sign off before anything is cut or ordered.**

Everything V1 lives in this folder:

| File | What it is |
|---|---|
| `ARGUS_V1_Design_Guide.md` (this file) | The plan, the set numbers, and the design |
| `ARGUS_V1_Layout.png` | Top, side, and front views, drawn to scale from the numbers below |
| `GPT_Prompt_V1_CAD.md` | Paste this into ChatGPT to get the CAD model built |
| `calc/v1_design_check.py` | Recomputes every derived number here (mass, CG/CB, clearances, thrust). Change a number, rerun |
| `calc/v1_design_check_results.txt` | Output of the last run |
| `cad/vendor/T200.STEP` | Blue Robotics' current T200 model (copied from `Deliverables/ARGUS_3D_CAD/vendor/T200/`) |
| `cad/` | Put your SolidWorks files for V1 here |

---

## 0. Start here: the next five things to do

1. **Read section 1 (5 min).** It answers the T200 question and the "whole model or just mounts" question.
2. **Send section 3 (the set-numbers table) to Evan and Luke today.** Ask for yes or no by Wednesday 23 Sep. Ask Luke for the budget in writing, because it decides 6 vs 4 thrusters (section 9).
3. **Open `cad/vendor/T200.STEP` in SolidWorks and check two numbers yourself (15 min):** the mounting face is 49.0 mm from the thruster axis, and the 4 M3 holes sit on a Ø19 mm circle around a center M6 hole. Everything in this design hangs off those two numbers.
4. **Build the CAD.** Either paste `GPT_Prompt_V1_CAD.md` into ChatGPT and run the script it returns, or model the 5 flat parts by hand (section 8). Both routes end in the same SolidWorks assembly.
5. **Run Interference Detection and Mass Properties in SolidWorks** and compare them to section 6. If they match within about 10%, the design is ready for the PDR this week.

---

## 1. Your questions, answered

### "The T200 won't work for V1, right?"
**It will. Keep the T200.** Blue Robotics tests it to 300 m, and V1 goes to 5 m. It is the thruster on the BlueROV2, ArduSub supports it out of the box, and it carries forward unchanged to V2 and V3. Nothing about a shallower vehicle calls for a different thruster.

What *doesn't* work is the old CAD around it:

| Old model (Spring + 11 Sep concept) | Reality for V1 |
|---|---|
| `T200-ASM-CCW-THRUSTER-R1.SLDPRT` is the 2014 R1 revision | Current T200 (R2) adds a center M6 mounting insert. Use `cad/vendor/T200.STEP` |
| Hull ICD rev 1 assumed the M3 holes are a 19 mm **square** | Measured from the vendor STEP: 4× M3 on a **Ø19 mm circle** + 1× M6 in the center |
| Tube drawn at Ø110 mm | Real 4" Blue Robotics acrylic tube is **Ø114.3 mm** OD |
| Vertical thrusters 5 mm from the tube (really 2.85 mm with the real tube) | Moved outside the side panels, so the flow is completely clear |
| Frame plates 6.35 mm | V1 frame is 1/2" (12.7 mm) HDPE |
| Battery packed inside the electronics tube | Doesn't fit next to 6 ESCs + Navigator + Pi. It gets its own 3" tube (section 5) |
| Mounts were undrilled blocks | Thrusters bolt flat to the frame panels. No brackets at all |
| "460 × 400 mm" envelope | Real envelope with thrusters: **519 × 455 × 295 mm** |

### "Do I change the whole model or just the thruster mounts?"
**Start a new V1 assembly, and reuse the pieces that are still right.** Changing only the mounts won't work: the thruster positions depend on the tube size, the frame thickness, and where the battery goes, and all three changed. Building the new frame is fast anyway. It is **5 unique flat parts** (plate, side panel, corner panel, bulkhead, foam block), each one a 2D outline extruded 12.7 mm.

- **Keep:** the T200 (vendor STEP, never edited), the 6-thruster vectored layout, the flat-HDPE-frame idea, the clear 4" tube, and the electronics choice (Navigator + Pi 4, Bar30, Basic ESCs).
- **Replace:** the frame, the enclosure model, the thruster mounts (they become holes in the panels), and the foam/ballast placement.
- **Retire (don't delete, just stop using):** `Frame.SLDPRT`, `PressureHousing_Tube/EndCap.SLDPRT`, `Ballast.SLDPRT`, `BuoyancyFoam.SLDPRT`, `ARGUS_Layout.SLDPRT`, `Thruster_Placeholder.SLDPRT`, `T200-ASM-CCW-THRUSTER-R1.SLDPRT`, and the 11 Sep concept STEP in `Deliverables/ARGUS_3D_CAD/`.

### "How do I get started at all?"
Section 0 is the list. The short version: agree the numbers, check the T200 file, then build 5 flat parts and drop the thrusters and tubes onto them. You are not designing a pressure vessel, a thruster, or a bracket. Those are all bought.

---

## 2. What V1 is

A tethered ROV about the size of a carry-on bag, flown by one person on a laptop and gamepad at the edge of a pool, 3 to 5 m down. Two clear acrylic tubes keep the electronics and the battery dry. Six T200s bolt directly to a flat HDPE frame. A camera streams video up a 25 m tether. If power or comms are lost, it floats up on its own.

**Definition of done (unchanged from the V1 plan):** stays dry for a 45-minute session; responds without noticeable lag; moves forward/back/turn/up/down on command; holds depth hands-off for 60 s; streams usable video; floats up on power or comms loss; opened, serviced, and resealed in under 20 min; does all of that 3 dives in a row without repair.

**Not in V1:** lights, camera tilt, tools, sonar, autonomy, surface power, anything deeper than 5 m.

---

## 3. Set numbers

**Target** is what we design to. **Limit** is the pass/fail line. Numbers marked *calc* come out of `calc/v1_design_check.py`; rerun it if an input changes.

### Mission and environment
| Parameter | Target | Limit | Basis |
|---|---|---|---|
| Max operating depth | 5 m | 5 m | Pool only. V1 is rated to what we test, nothing more |
| Design depth (purchased parts) | ≥ 10 m | — | 2× safety factor. Every bought part exceeds it: 4" tube 100 m, 3" tube 135 m, T200 300 m, Bar30 300 m, foam 182 m |
| Water | Fresh, chlorinated, 997 kg/m³ | — | Pool at ~24–29 °C |
| Current to hold station in | 0 m/s | — | Pool |
| Inspection standoff | 0.5–1.5 m | — | Camera focus, pool lighting |

### Size and mass
| Parameter | Target | Limit | Basis |
|---|---|---|---|
| Overall length (with thrusters) | 519 mm *calc* | ≤ 560 mm | Front/rear corner thrusters |
| Overall width (with thrusters) | 455 mm *calc* | ≤ 480 mm | Vertical thrusters outboard |
| Overall height | 295 mm to foam, 305 mm to handle *calc* | ≤ 350 mm | |
| Frame (plates) | 370 × 260 × 265.4 mm | — | Set number |
| Dry mass | 13.2 kg *calc* | ≤ 16 kg | One person can lift it; two carry it comfortably |
| Net buoyancy | +0.45 kg (+4.4 N) = +3.3 % *calc* | +2 % to +5 % (+0.28 to +0.70 kg) | Floats up on power loss |
| CB above CG | 24 mm *calc* | 15–30 mm | Passive roll and pitch stability |
| Trim at rest | level ±3° | ±5° | Set with sliding ballast in the tank |

### Performance
| Parameter | Target | Limit | Basis |
|---|---|---|---|
| Forward speed | 0.5 m/s | ≥ 0.3 m/s | Estimate ~0.9 m/s even at the conservative 1300–1700 µs output limit (Cd ≈ 1.0, frontal area ≈ 0.11 m²) |
| Vertical speed | 0.25 m/s | ≥ 0.15 m/s | |
| Yaw rate | 30 °/s | ≥ 20 °/s | |
| Depth hold | ±0.10 m for 60 s | ±0.20 m | Definition of done #4 |
| Heading hold | ±5° for 60 s | ±10° | |
| Endurance | 45-min session (3 dives) on one pack | — | 18 Ah pack allows ≤ 19 A average with 20 % reserve |
| Tether length | 25 m | ≥ 20 m | 5 m depth + ~15 m reach + slack |

### Propulsion
| Parameter | Set number |
|---|---|
| Thrusters | 6 × Blue Robotics T200 + Basic ESC (4 horizontal vectored at 45°, 2 vertical) |
| ArduSub frame | Vectored (`FRAME_CONFIG = 1`, verify against the installed ArduSub version) |
| Controlled axes | Surge, sway, heave, yaw, roll (5). Pitch is passive, held by CB above CG. Don't call it "6-DOF" |
| Thruster mass | 427 g in air, 239 g in water (1 m cable) |
| Mounting interface | 4× M3×0.5 on Ø19 mm circle (6 mm deep) + 1× M6×1.0 center (8 mm deep). Mounting face is 49.0 mm from the thruster axis, flush-mounted (duct clears the face by 0.7 mm) |
| Screws | M3 × 18 mm and M6 × 20 mm, 316 SS, with washers, through 12.7 mm HDPE. Longer M3s bottom out in the 6 mm insert |
| Supply | 14.8 V nominal (12.0–16.8 V) |
| PWM | 1100–1900 µs full range; **1300–1700 µs for first dives**; 40 A total current cap |
| Thrust per T200 at 14.8 V | 47.2 N forward / 36.7 N reverse at full throttle; 16.3 / 12.9 N at the 1300–1700 µs limit |
| Vertical thrusters | Mounted **nose down**, so the stronger forward thrust is the one pushing down against buoyancy for the whole dive |

**Control authority** *calc* (reverse-limited, pure axis):

| Axis | Full throttle, 14.8 V | 1300–1700 µs limit |
|---|---|---|
| Surge forward | 133.5 N | 46.0 N |
| Sway | 103.7 N | 36.6 N |
| Yaw | 34.7 N·m | 12.2 N·m |
| Heave down / up | 94.4 / 73.3 N (+4.5 N buoyancy helps up) | 32.6 / 25.9 N |
| Roll | 13.1 N·m | 4.6 N·m |

### Hull
| Parameter | Set number |
|---|---|
| Frame material | 1/2" (12.7 mm) HDPE sheet, every frame part. 316 stainless fasteners only |
| Frame joints | #8 × 1-1/4" 316 SS pan-head sheet-metal screws through Ø4.8 mm holes into Ø3.2 mm × 30 mm pilot holes in the mating panel's edge |
| Electronics enclosure | Blue Robotics 4" locking series: cast acrylic tube 300 mm (ID 101.6, OD 114.3, rated 100 m), 2 aluminum O-ring flanges, **front: clear acrylic end cap 12.7 mm** (camera looks through it), **rear: aluminum 18-hole M10 end cap 10 mm** (every penetrator lives here). Body length 338.5 mm |
| Battery enclosure | Blue Robotics 3" locking series: cast acrylic tube 300 mm (ID 76.2, OD 88.9, rated 135 m), 2 flanges, front blank acrylic cap 9 mm, rear aluminum 4-hole M10 cap 6 mm. Body length 330.8 mm |
| Penetrators, main rear cap | 10 of 18 holes: 6 thrusters, 1 tether, 1 battery power, 1 Bar30, 1 vent plug. 8 spares |
| Penetrators, battery rear cap | 1 power cable + 1 vent plug (2 spare) |
| Tube retention | Slides through Ø117 / Ø92 holes in two bulkheads lined with 1.5 mm neoprene, plus a strap behind the front bulkhead |
| Vacuum test | −15 inHg (−51 kPa ≈ 5 m of water), hold 15 min, loss ≤ 1 inHg. On arrival and after every reassembly |
| Buoyancy foam | Blue Robotics R-3312 (192 kg/m³, tested to 182 m coated), 2 blocks 118 × 230 × 30 mm = 1.63 L |
| Ballast | 0.63 kg lead *calc* as 2 bars 50 × 25 × 22 mm, sliding ±55 mm in bottom-plate slots. Adjustable range 0–1.0 kg |
| Handle rating | ≥ 400 N (3× vehicle weight) |
| Tether strain relief | ≥ 250 N taken into the top plate, never into the penetrator |

### Electrical (Electrical subteam owns these; listed so the CAD has the right parts)
| Parameter | Set number |
|---|---|
| Architecture | Onboard battery, comms-only tether |
| Battery | Blue Robotics Li-ion 4S6P 14.8 V 18 Ah (266 Wh), 60 A continuous / 132 A for 10 s, Ø74.2 × 146 mm, 1.15 kg |
| Main fuse | 50 A candidate (Electrical selects the part) |
| Flight controller | Blue Robotics Navigator on a Raspberry Pi 4, BlueOS + ArduSub |
| Depth sensor | Bar30 in the main rear end cap |
| Camera | Blue Robotics Low-Light HD USB, fixed, forward, behind the clear front cap |
| Leak sensing | Probe in the main tube (required); battery tube recommended |
| Tether comms | Plain 100 Mbit Ethernet over 2 twisted pairs. No Fathom-X needed at 25 m (Ethernet is good to 100 m) |

---

## 4. The design

![V1 layout](ARGUS_V1_Layout.png)

### Coordinate system (used everywhere: CAD, script, GPT prompt)
- **Origin:** center of the **bottom face of the bottom plate**. The vehicle sits on the table at Y = 0.
- **+X forward** (camera end), **+Y up**, **+Z starboard** (right, when looking forward). Right-handed.
- In SolidWorks this means **Top Plane = the plates**. The "Front" view looks at the vehicle from starboard, and the "Right" view looks at its nose.
- Propulsion ICD rev 1 used x forward, y starboard, z up. Its x = our X, its y = our Z, its z = our Y.

### How it goes together
A flat HDPE box. Two plates (top and bottom) are held apart by two side panels, four 45° corner panels, and two bulkheads. The two tubes slide through holes in the bulkheads: the 4" electronics tube on top, the 3" battery tube under it. The four horizontal thrusters bolt flat to the outside of the corner panels, which angles them at 45° automatically. The two vertical thrusters bolt flat to the outside of the side panels. Foam sits on the top plate, lead ballast sits low on the bottom plate, and a handle sits between the foam blocks. The front of the frame is open so the camera can see, and the rear is open so the end caps come straight out for service.

### Frame parts (all 12.7 mm HDPE)
| # | Part | Qty | Size | Location |
|---|---|---|---|---|
| P1 | Bottom plate | 1 | 370 (X) × 260 (Z), 50 × 50 mm 45° chamfer on all 4 corners | Y 0 → 12.7 |
| P2 | Top plate | 1 | Same outline | Y 252.7 → 265.4 |
| P3 | Side panel | 2 | 250 (X) × 240 (Y) | X −125 → +125; outer face at Z = ±130 (panel spans \|Z\| 117.3 → 130); Y 12.7 → 252.7 |
| P4 | Corner panel | 4 | 50 wide × 240 tall | Outer face flush with the plate chamfer, centered on the chamfer midpoint (X ±160, Z ±105); Y 12.7 → 252.7 |
| P5 | Bulkhead | 2 | 234.6 (Z) × 240 (Y) | Center planes at X = ±90; spans between the side panels; Y 12.7 → 252.7 |
| P6 | Foam block (R-3312) | 2 | 118 (X) × 230 (Z) × 30 (Y) | X +30 → +148 and −148 → −30; Z ±115; Y 265.4 → 295.4 |
| P7 | Lead ballast bar | 2 | 50 (X) × 25 (Z) × 22 (Y), M6 hole in center | On the bottom plate at Z = ±85, X = 0 nominal (slides ±55) |
| P8 | Handle (bought) | 1 | ~150 mm long, 130 mm hole centers | X = 0, running along Z, feet at Z = ±65 on the top plate |

### Holes and features
**Both plates (P1, P2): joint holes Ø4.8 mm through**
- Side panels: X = −100, 0, +100 at Z = ±123.65 (6 holes)
- Corner panels: 2 per panel on the panel centerline. Front-starboard corner: (X 166.12, Z 89.90) and (X 144.90, Z 111.12). Mirror the signs for the other three corners (8 holes)
- Bulkheads: X = ±90, Z = ±90 (4 holes)

**Bottom plate only:** 2 ballast slots 6.6 mm wide, X −55 → +55, centered at Z = ±85, round ends.

**Top plate only:**
- Foam bolts: Ø6.6 at X = ±120, Z = ±80 (4 holes; nylon M6 + 30 mm fender washers + marine adhesive)
- Handle: Ø6.6 at X = 0, Z = ±65
- Tether anchor: Ø6.6 at X = −172, Z = ±40 for a stainless U-bolt clamp on the tether's strain-relief grip. Check the U-bolt legs against the rear-cap penetrators in CAD

**Side panels (P3):**
- Vertical-thruster pattern centered at (X 0, Y 150): Ø6.6 center hole, 4× Ø3.4 at (0, ±9.5) and (±9.5, 0) from that center (axis vertical)
- Bulkhead joint holes Ø4.8 at X = ±90, Y = 50, 130, 210
- Pilot holes Ø3.2 × 30 deep in the top and bottom edges at X = −100, 0, +100

**Corner panels (P4):**
- Horizontal-thruster pattern at the panel center (Y 132.7): Ø6.6 center hole, 4× Ø3.4 at ±9.5 along the panel width (the thruster axis) and ±9.5 vertically
- Pilot holes Ø3.2 × 30 deep in the top and bottom edges at ±15 from the panel center

**Bulkheads (P5):**
- Electronics tube hole Ø117 centered at (Y 187, Z 0)
- Battery tube hole Ø92 centered at (Y 67, Z 0)
- Cable pass-throughs Ø25 at (Y 187, Z ±90), for the front thruster cables to reach the rear cap
- Pilot holes Ø3.2 × 30 deep: top and bottom edges at Z = ±90; side edges at Y = 50, 130, 210

### Purchased parts and where they go
| Part | Position | Notes |
|---|---|---|
| 4" electronics enclosure | Axis along X at Y = 187, Z = 0, centered at X = 0 (X −169.25 → +169.25) | Clear cap forward, 18-hole cap rear |
| 3" battery enclosure | Axis along X at Y = 67, Z = 0, centered at X = 0 (X −165.4 → +165.4) | Penetrator cap rear |
| T200 × 6 | Table below | Mounting face flat on the panel's outer face. M6 center on the panel's center hole |

**Thruster table** *calc*. "Foot" = center of the M6 hole, which sits on the panel face. "Nose" = the nose-cone end, and the direction the thruster pushes the vehicle at positive (forward) throttle.

| ID | Position | Foot (X, Y, Z) | Axis passes through (X, Z) at Y | Nose points | Mounted on |
|---|---|---|---|---|---|
| M1 FP | front-port | (160, 132.7, −105) | (194.6, −139.6) at 132.7 | forward-starboard (+0.707, 0, +0.707), inboard | Front-port corner panel |
| M2 FS | front-starboard | (160, 132.7, +105) | (194.6, +139.6) at 132.7 | forward-port (+0.707, 0, −0.707), inboard | Front-stbd corner panel |
| M3 RP | rear-port | (−160, 132.7, −105) | (−194.6, −139.6) at 132.7 | forward-port (+0.707, 0, −0.707), outboard | Rear-port corner panel |
| M4 RS | rear-starboard | (−160, 132.7, +105) | (−194.6, +139.6) at 132.7 | forward-stbd (+0.707, 0, +0.707), outboard | Rear-stbd corner panel |
| M5 VP | vertical port | (0, 150, −130) | (0, −179) | **down** (0, −1, 0) | Port side panel |
| M6 VS | vertical stbd | (0, 150, +130) | (0, +179) | **down** (0, −1, 0) | Stbd side panel |

The T200's body is not centered on its foot. Measured from the vendor STEP, it runs 72.65 mm toward the nose and 40.77 mm toward the tail from the M6 center, and the duct radius is 48.3 mm. The script uses these numbers for every clearance check.

### Clearance checks (all pass) *calc*
| Check | Result | Needed |
|---|---|---|
| Rear thrusters vs the path the end caps slide out on | 77.0 mm from centerline | > 57.2 mm (tube radius) |
| Horizontal thrusters to side panels | ≥ 7.8 mm | > 0 |
| Vertical thrusters to horizontal thrusters | 79 mm | > 0 |
| Corner panels to tube end caps | 77.8 mm from centerline | > 57.2 mm |
| Bulkhead web between tube holes / above / below | 15.5 / 7.2 / 8.3 mm | ≥ 12 / 6 / 6 mm |
| End caps inside the plate outline | 15.8 mm each end | ≥ 10 mm |
| Thrusters vs camera view | nearest is 39° off-axis | > ~32° (in-water half-FOV) |

---

## 5. Why these choices

- **Separate 3" battery tube.** A 4" × 300 mm tube is full with Navigator, Pi, 6 ESCs, power module, and camera; that is exactly what the BlueROV2 puts in one. Moving the 1.15 kg battery into its own tube under the main tube (a) puts the heaviest part low, which is most of why CB is above CG; (b) keeps battery heat and any battery failure out of the electronics tube; and (c) lets you swap packs between dives without opening the electronics. Cost is about +$250.
- **Thrusters bolt flat to 45° corner panels.** No brackets to design, machine, or have fail. The panel angle *is* the vector angle. The horizontal thrust line sits at Y = 132.7, 3.5 mm above the CG, so *accelerating* doesn't pitch the nose. **Open item (24 Sep):** at steady speed the pitch comes from thrust vs. drag, not thrust vs. CG. The drag centre (front-silhouette centroid) is at Y ≈ 146, 13 mm above the thrust line, because the foam and handle sit on top. That predicts ≈ 11° nose-up at the 1300–1700 µs limit, plus ≈ 1° per newton of tether pull, and pitch has no thruster to correct it. Cheapest fix before cutting: move the corner-panel thruster holes up ~13 mm to Y ≈ 146 (camera clearance stays at 38°). Or cut a spare set of corner panels at each height and compare them in the tank. *calc*
- **Verticals outboard on the side panels.** The water column above and below them is completely open, so there are no holes in the plates and nothing sits in the flow.
- **Open front and rear.** The camera sees forward, and each end cap slides straight back out with its tray for service. The rear thrusters stay 77 mm off the centerline, so they don't block it.
- **Bulkheads with holes.** They hold both tubes, locate them, and stiffen the box. The tubes just slide in.
- **All flat parts, one sheet thickness.** One 24 × 48 in sheet of 1/2" HDPE. Cut on a CNC router or waterjet from DXFs, or by hand with a bandsaw and drill press. HDPE is nearly neutral in water and doesn't corrode.
- **Body is cheap, brains carry forward.** T200s, ESCs, Navigator + Pi, Bar30, camera, and battery all move to V2 unchanged. The acrylic tubes, HDPE frame, foam, and tether are the V1 "body" that V2 replaces with aluminum and a long tether.

### What changed from the earlier docs (tell the team)
1. Battery gets its own 3" tube (earlier: inside the 4" tube).
2. T200 bolt pattern is a Ø19 mm **circle** + center M6 (Hull ICD rev 1 said a 19 mm square).
3. Thruster positions are new: horizontals have their axes at (±194.6, ±139.6), verticals at Z = ±179 (ICD rev 1: (±200, ±160) and ±110). Yaw arm goes from 255 to 236 mm. **Hull ICD and the decision memo need a rev 2 with these numbers.**
4. Vertical thrusters are nose down.
5. The envelope is 519 × 455 × 295 mm. Retire "460 × 400".
6. Tether is 25 m (was 15 m). Vacuum test is at −15 inHg (≈ 5 m), not −10 inHg.

This closes the three open items from the 13 Sep Propulsion brief: T200 datums (now measured), the 5 mm tube clearance (gone), and the envelope conflict (real number above).

---

## 6. Mass and buoyancy budget *calc*

| Item | Mass (kg) | Volume (L) | Height Y (mm) |
|---|---|---|---|
| HDPE frame (plates, panels, bulkheads, skids; Rev B windows) | 4.82 | 5.05 | ~130 |
| Electronics enclosure + electronics | 1.99 | 3.58 | 187 |
| Battery enclosure + 18 Ah pack | 2.07 | 2.10 | 67 |
| 6 × T200 | 2.56 | 1.13 | 133–139 |
| Fasteners, handle, Bar30, strain relief | 0.71 | 0.14 | — |
| Foam (R-3312) | 0.31 | 1.63 | 280 |
| Lead ballast | 0.73 | 0.06 | 24 |
| **Total** | **13.20** | **13.69** | |

**Net buoyancy +0.45 kg (+3.3 %) · CG at Y = 129.2 · CB at Y = 152.9 · CB above CG = 24 mm** (Rev B, 24 Sep). The Rev B STEP opened in SolidWorks gives the same answer: BG 23.1 mm, and net +0.54 kg with the 0.61 kg of lead modeled. The ±20 % enclosure-mass uncertainty moves BG between 21 and 25 mm.

The enclosure and electronics masses are estimates (±20 %). That's why ballast slides and the foam can be trimmed: the real numbers get set in the tank in Week 10, not in CAD. In SolidWorks, set HDPE density to 0.955 g/cm³ and override the masses of the bought parts with this table, so Mass Properties gives a CG you can compare against it.

---

## 7. Buy list

| Item | Qty | Price seen 21 Sep 2026 | Carries to V2? |
|---|---|---|---|
| T200 thruster + Basic ESC | 6 (+1 spare recommended) | $270 per pair + $27.60 US tariff surcharge ≈ $298 | Yes |
| Navigator flight controller | 1 | from $220 | Yes |
| Raspberry Pi 4 (4 GB) + microSD + heatsink | 1 | check | Yes |
| Li-ion battery 14.8 V 18 Ah | 1 (+ charger) | $425 | Yes |
| Bar30 depth sensor | 1 | $80–90 | Yes |
| Low-Light HD USB camera | 1 | $120 | Yes |
| 4" locking enclosure: acrylic tube 300, 2 flanges, clear acrylic cap, 18-hole Al cap, penetrators, vent | 1 set | check (end caps $16–110, flanges $34–166 by size) | Parts do |
| 3" locking enclosure: acrylic tube 300, 2 flanges, acrylic cap, 4-hole Al cap, penetrator, vent | 1 set | check | Parts do |
| Power sense module, leak probe(s), WetLink penetrators (M10) | — | check | Yes |
| 1/2" HDPE sheet 24 × 48 in | 1 | ~$80–120 | No |
| R-3312 foam | ~2 L | check | No |
| 316 SS screws (M3 × 18, M6 × 20, #8 × 1-1/4"), washers | kit | ~$60 | — |
| Lead bar, neoprene strip, handle, tether 25 m | — | ~$100 | No |

**Rough total ≈ $3.9k before tax, shipping, and the spare thruster.** That lines up with the earlier ≈ $4.4k all-in estimate. It's at or above the top of the unconfirmed $2–4k budget, which is exactly why Luke's number decides 6 vs 4 (section 9).

---

## 8. How to build the CAD

**Route A, with GPT (what you asked for):**
1. Open `GPT_Prompt_V1_CAD.md`, copy the whole thing into ChatGPT, and attach `ARGUS_V1_Layout.png`.
2. It returns a CadQuery Python script. Save it as `v1/cad/build_v1.py`.
3. Run it with the CadQuery environment that already exists in the repo (from the `ARGUS_ROV` folder):
   `Deliverables\ARGUS_3D_CAD\.venv\Scripts\python.exe v1\cad\build_v1.py`
4. It writes `v1/cad/out/ARGUS_V1_Assembly.step`, one STEP per part, and a DXF per flat part. It also prints its own clearance and mass checks. If an assert fails, paste the error back into GPT.
5. Open the assembly STEP in SolidWorks (File → Open → STEP, keep the assembly structure), then **Save As** native parts into `v1/cad/`.
6. Swap the thruster stand-ins for `cad/vendor/T200.STEP`: mate its mounting face coincident with the panel face, its M6 hole concentric with the center hole, and one M3 hole concentric. Check that the nose points where the thruster table says.

**Route B, by hand in SolidWorks (about 3–4 hours, and you'll own every feature):**
1. Units MMGS. Model each flat part as a 2D sketch plus a 12.7 mm extrude, using the part and hole tables in section 4.
2. New assembly. Put the bottom plate's bottom face on the Top Plane with its center at the origin. Mate the other parts to the positions in section 4.
3. Insert `cad/vendor/T200.STEP` six times and mate each one as in Route A step 6.
4. Enclosures: download the 4" and 3" locking-series STEPs from Blue Robotics, or use plain cylinders for now (Ø114.3 × 338.5 at Y 187; Ø88.9 × 330.8 at Y 67).

**Either way, finish with:** Evaluate → Interference Detection (should be zero), Mass Properties (compare to section 6), and a measured bounding box (compare to 519 × 455 × 295). Then export a DXF of each flat part for the shop.

---

## 9. Plan: Week 5 to Week 13

| Week | Dates | Propulsion / Systems (you) | Whole team |
|---|---|---|---|
| **W5** | Sep 21–27 | Numbers signed off (Wed); CAD rev A; Hull ICD rev 2 + decision memo rev 2 with these positions; PDR slides | **Config freeze.** Budget in writing (Luke) → 6 or 4 |
| **W6** | Sep 28–Oct 4 | CAD rev B from PDR comments; DXFs; thrust stand dry calibration | **Purchase order placed.** Hull test-cuts a scrap of HDPE: drill the Ø19 pattern and check that M3 × 18 holds |
| **W7** | Oct 5–11 | Drawings released; ArduSub Vectored config sheet; SITL flying | Frame cut |
| **W8** | Oct 12–18 | Measure the real T200 and tubes against CAD on arrival | Vacuum-test both enclosures the day they arrive; frame dry-assembled |
| **W9** | Oct 19–25 | Each thruster spun in a bucket; direction map recorded; thrust stand wet test | Harness built; electronics tray fitted |
| **W10** | Oct 26–Nov 1 | First power-on (restrained); set ballast and foam in the tank, then record final positions | Closed-tube thermal run |
| **W11–12** | Nov 2–15 | Pool: Manual → Stabilize → Depth Hold → Heading Hold, tuning | Checklists, go/no-go |
| **W13** | Nov 16–22 | Definition-of-done trial: 3 dives, one session | |

**If the budget only covers 4 thrusters:** Rev A does not include a 4-thruster layout. The memo's fallback (two aft thrusters pointing straight forward, ArduSub SimpleROV-4) has no clean spot on this frame. A quick check found that forward-facing thrusters on the rear corners hit the ends of the side panels, and on the side panels they crowd the vertical thrusters' intake. If Luke's number forces 4, do a separate "Rev A-4" layout (likely shorter side panels plus a wedge adapter) and run it through `calc/v1_design_check.py` before anything is cut. Don't let this block the CAD: six is the configuration the decision memo prefers.

### Open items that don't block the CAD
| Item | Owner | Needed by |
|---|---|---|
| Budget in writing → 6 vs 4 | Luke | W5 |
| Pool access, date, and actual depth | Luke | W6 |
| Power on/off method, fuse part, battery cable size (sets the penetrator size) | Electrical | W7 |
| Electronics tray layout on Blue Robotics RAILS inside the 4" tube | Electrical + Hull | W7 |
| Who can cut 1/2" HDPE, and how (CNC router, waterjet, or bandsaw) | Hull | W6 |
| CW/CCW propeller per thruster, ArduSub output map | Propulsion | W8 |

---

## Sources
- Blue Robotics T200 specifications and CAD, current revision (retrieved 21 Sep 2026): thrust, mass, M3/M6 mounting, 300 m tested depth.
- Blue Robotics locking-series tubes, O-ring flanges, and end caps (retrieved 21 Sep 2026): tube ID/OD/ratings, flange 27.0 mm overall / 19.1 mm piston, cap thicknesses.
- Blue Robotics Li-ion 14.8 V 18 Ah battery (retrieved 21 Sep 2026): Ø74.2 × 146 mm, 1152 g, 60 A / 132 A.
- Blue Robotics R-3312 foam product page and forum: tested to 182 m with coating.
- `cad/vendor/T200.STEP`: mounting face 49.0 mm, duct radius 48.3 mm, M3 inserts on a Ø19 circle, body −72.65 / +40.77 mm from the M6 center (measured from the solids).
- `Planning/Propulsion_Kickoff_2026-09-11/Electrical_Budget_v1.md`: 14.8 V thrust and current interpolation, 40 A cap, 1300–1700 µs limit.
- `Deliverables/ARGUS_V1_Development_Plan.docx` and `Planning/ARGUS_V1_The_Vehicle.docx`: definition of done, net buoyancy and CB–CG requirements.
