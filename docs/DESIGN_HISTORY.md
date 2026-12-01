# Design history

How ARGUS got from a seabed-mining idea to a pool ROV frame that is ready to cut. Dates are 2026.

[← back to README](../README.md)

---

## Spring 2026: NOMAD → ARGUS

**NOMAD** (Nodule Ocean Mining and Design) was the first pitch: a vehicle to collect polymetallic nodules from the sea floor. Early in the semester the team re-evaluated it and found it technically and economically unrealistic for the time, people and money available.

The team rescoped to **ARGUS**, an inspection and light-repair ROV for subsea infrastructure (oil rigs, cables, pipelines). Most of the semester went into groundwork:

- **Market and technology research**: commercial divers, ROVs, AUVs, human-occupied vehicles and construction support vessels, to find where current systems are slow, costly or risky.
- **Feasibility study and cost analysis**: the rescoped project was judged economically and technically feasible.
- **Subsystem concepts**: modular tool attachments, underwater power transfer, future inspection and manipulation.
- **Low-fidelity CAD**: a first SolidWorks frame, pressure housing, foam, ballast and an R1 T200 placeholder.

The team shrank from eight members to three by the end of the semester. The planned PDR was replaced with the feasibility study because the team had no electrical expertise yet. Key lesson recorded in the final report: settle scope and feasibility early.

## Fall 2026: V1, the pool demonstrator

With a larger team (ten members across Hull, Propulsion, Electronics and PM), the goal became a Preliminary Design Review and the start of prototyping. A **staged roadmap** was proposed: V1 pool (3–5 m) → V2 open water (~76 m) → V3 deep sea. Only V1 is being designed now.

### Sep 11: propulsion kickoff

[`Planning/Propulsion_Kickoff_2026-09-11/`](../Planning/Propulsion_Kickoff_2026-09-11/)

- **Decision memo, 6 vs 4 thrusters.** Six vectored T200s are preferred: they add sideways translation at a fixed heading and more planar authority. The credible fallback is two parallel aft horizontals plus two verticals. The memo also corrected several claims from earlier drafts (for example "six motors means four controlled axes" and "the assembly fits 460 × 400 mm").
- **Hull interface v1** and **electrical budget v1**: T200 thrust and current interpolated to 14.8 V, the 40 A cap and the 1300–1700 µs first-dive limit.
- **Concept CAD** ([`Deliverables/ARGUS_3D_CAD/`](../Deliverables/ARGUS_3D_CAD/)): a parametric six-thruster STEP model built around the real vendor T200 geometry, with a four-thruster fallback and an offline 3D viewer.

![Sep 11 concept](../Deliverables/ARGUS_3D_CAD/ARGUS_6Thruster_Preview.png)

### Sep 21: Rev A design guide (T200 locked)

[`v1/ARGUS_V1_Design_Guide.md`](../v1/ARGUS_V1_Design_Guide.md)

The question "will the T200 work for V1?" was answered yes: it is tested to 300 m, it is what the BlueROV2 uses, ArduSub supports it, and it carries forward to V2 and V3. What didn't work was the old CAD around it:

| Old assumption | Rev A fix |
|---|---|
| 2014 R1 T200 model | Current R2 T200 (adds a centre M6 insert) |
| M3 holes on a 19 mm square | Measured: 4 × M3 on a **Ø19 mm circle** + M6 centre |
| Tube drawn at Ø110 mm | Real 4" tube is **Ø114.3 mm** OD |
| Battery inside the electronics tube | Doesn't fit next to 6 ESCs + Navigator + Pi → **own 3" tube** underneath |
| Undrilled mount blocks | Thrusters **bolt flat** to 45° corner panels: no brackets |
| Vertical thrusters 2.85 mm from the tube | Moved **outboard** of the side panels, mounted nose-down |
| 6.35 mm plates | **½" (12.7 mm) HDPE** throughout |
| "460 × 400 mm" envelope | Real envelope **519 × 455 × 295 mm** |

Rev A is five unique flat parts (plate, side panel, corner panel, bulkhead, foam block), each a 2D outline extruded 12.7 mm. [`v1/cad/build_v1.py`](../v1/cad/build_v1.py) generates it, and [`v1/calc/v1_design_check.py`](../v1/calc/v1_design_check.py) recomputes every derived number.

![Rev A layout](../v1/ARGUS_V1_Layout.png)

### Sep 23–24: Rev B detailed assembly

[`v1/cad/detailed/`](../v1/cad/detailed/)

A 413-part assembly with the manufacturer T200s, locking-series enclosures, penetrators, foam, ballast, handle and skids, plus a BOM, mass budget and review PDF. Review findings:

- HDPE is fine structurally (about 40× stress margin).
- The tall body is correct: stability comes from BG, not width. BG ≈ 23–24 mm is inside the 15–30 mm target.
- **Open item: pitch at cruise.** The drag centre sits ~13 mm above the thrust line (because of the foam and handle on top), which predicts ~11° nose-up at the first-dive limit. Pitch has no thruster to correct it.

![Rev B](../v1/cad/detailed/ARGUS_V1_RevB_Preview.png)

### Oct: the $300 plan and the PDR

- **Mid-semester review** deck with Rev B renders.
- **$300 build plan**: the team had $300 for the fall, so the plan became: build the full-size HDPE frame, hang dummy parts matched to each real part's in-water weight, and float-test it. [`v1/calc/pdr_checks.py`](../v1/calc/pdr_checks.py) predicts the float-test results and dummy targets.
- **Hydrostatics template** ([`v1/calc/ARGUS_Hydrostatics_Template.xlsx`](../v1/calc/ARGUS_Hydrostatics_Template.xlsx)): a fill-in mass/volume/position budget with built-in pass bands.
- **PDR research**: ten or more sources per subteam, each with a summary and an "application to ARGUS" note.
- `pdr_checks` also found that Rev B has **no axial stop** on the tubes (up to 17° of pitch if the main tube slides) or on the battery (up to 12°), while the ballast can correct only ±6.7°.

### Nov 20: Propulsion PDR, Rev C, starter assembly

- **Propulsion PDR section 6.0–6.9** ([PDF](../Deliverables/ARGUS_V1_PDR_Propulsion_Section6.pdf), 34 pages): motor map confirmed against the ArduSub frame diagram, speed and power analysis, a 26-row risk table, 8 tests and 33 references. Decision: **keep the T200 for the final vehicle at a lower target speed** (1.0 m/s proposed instead of the 1.5 m/s benchmark).
- **Rev B was "too closed"**: side panels only 18 % open, top plate 10 %, bulkheads ~97 % solid once the tubes were in; ~13.6 L of water rode inside the box and air could be trapped under the top plate.
- **Rev C** ([`v1/cad/revC_frame_sketch/`](../v1/cad/revC_frame_sketch/)) opened it up: two big side windows per panel, bulkheads cut down to I-shaped **tube cradles** that also act as axial stops, vented top-plate windows, bottom cut-outs, and PETG split-clamp **stop collars** on each tube. HDPE dropped from 4.75 to **3.13 kg**; side panels 50 % open, top 42 %.
- **Starter assembly** ([`v1/cad/start_assembly/`](../v1/cad/start_assembly/)): a frame-less SolidWorks assembly holding the real thrusters and tubes in position, with teal mount markers and see-through red keep-out zones (prop wash, tube slide-out, rear service, camera cone), so the team can design an open frame natively around it.
- **Decision: slotted corner-thruster mounts**, Y 132.7 → 152.7 mm. The height is set in the pool by watching pitch.

![Rev C](../v1/cad/revC_frame_sketch/render_revC_iso.jpg)

### Nov 22: Rev D

[`v1/cad/revD_frame_sketch/`](../v1/cad/revD_frame_sketch/)

A request for a rounder outline with many safe cut-outs. A true stadium shape can't fit the 45° corner panels, so the plates became a super-ellipse with scallops for the vertical-thruster corridors; louvre slots on top (the foam-vent rule forces slots along X), a diamond lattice underneath, and simpler 240 × 240 side panels with rounded corners. HDPE rose to 3.48 kg because of the web, boss and vent rules.

### Nov 22–30: Rev E cage (current)

[`v1/cad/revE_cage_sketch/`](../v1/cad/revE_cage_sketch/)

Inspired by open-cage commercial ROVs: keep Rev D's side panels, corner panels, cradles and skids, and turn the plates into a **top loop** and a **bottom ladder**. The super-ellipse was dropped so every edge is a line or an arc that is easy to sketch and dimension. A full side ring was rejected because it would cross the corner-thruster ducts. Frame HDPE: **3.39 kg**.

Nov 30 review and build set:

- **Build drawings** (11 pages): parts, hardware, nesting of all 12 parts on one 24 × 48 in sheet, per-plate shape and hole pages, joint details, checks.
- **Fit audit**: every hole lands on a pilot, thrusters clear at both ends of the slot travel, both tubes slide out.
- **Plate FE**: the top loop under a 388 N handle lift and the bottom ladder on its skids both pass.
- **T200 measured from the vendor STEP**: 4 × M3 on Ø19, threads ~5.5 mm deep, no centre bolt → the corner-panel centre slot was narrowed from 6.6 to 3.4 mm, and the hardware list calls for M3 × 18 + washers.
- End caps (Ø120.3 / Ø95.0) are wider than the cradle holes (Ø117 / Ø92), so each tube goes in with one cap off.
- Foam bolts stay at (±120, ±80): an earlier move onto the X ±90 bars was withdrawn because the cradle flange leaves no room for the nut.

**Status:** go-to-cut given in review; team sign-off pending.

![Rev E](../v1/cad/revE_cage_sketch/iso_revE.png)

## What's next

1. Team sign-off on Rev E.
2. Cut all 12 parts from one ½" HDPE sheet (CNC router, waterjet or bandsaw + drill press).
3. Float test with matched dummies: net buoyancy, trim, and an inclining test for BG.
4. Final report; Spring 2027 build with real thrusters and electronics.
