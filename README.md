# ARGUS — Advanced Reconnaissance & General Underwater System

**A modular, low-cost remotely operated vehicle (ROV) for inspecting subsea infrastructure.**
Student project at Virginia Tech, run through ENGE 2964/4964 Interdisciplinary Projects (IDPro).

![ARGUS V1 Rev E cage frame with tubes and thrusters](v1/cad/revE_cage_sketch/iso_revE.png)

<sub>ARGUS V1, Rev E "cage" frame (Nov 2026): ½" HDPE frame, 4" electronics tube over a 3" battery tube, six Blue Robotics T200 thrusters (shown as stand-ins). Every part is 12.7 mm thick and cut from one 24 × 48 in sheet.</sub>

| | |
|---|---|
| **Status** | Fall 2026 · V1 pool vehicle in detailed design · frame Rev E ready to cut (team sign-off pending) |
| **Vehicle** | 6 × T200, vectored 45° layout, 5 controlled axes, tethered, onboard battery |
| **Size / mass** | ~519 × 455 × 295 mm · ~13.2 kg dry · +0.45 kg net buoyant |
| **Depth** | V1: 5 m pool (parts rated ≥ 100 m) → V2: ~76 m open water → V3: deep-sea goal |
| **Tools** | SolidWorks 2025, Python (CadQuery, Shapely, NumPy, Matplotlib), ArduSub / BlueOS |

---

## Contents

- [The mission](#the-mission)
- [Roadmap: V1 → V2 → V3](#roadmap-v1--v2--v3)
- [V1 at a glance](#v1-at-a-glance)
- [Design evolution](#design-evolution)
- [Propulsion](#propulsion)
- [Stability, buoyancy and strength](#stability-buoyancy-and-strength)
- [Power and electronics](#power-and-electronics)
- [Budget](#budget)
- [Timeline](#timeline)
- [Repository map](#repository-map)
- [Reproducing the CAD and numbers](#reproducing-the-cad-and-numbers)
- [Team](#team)

Deeper write-ups live in [`docs/`](docs/): [design history](docs/DESIGN_HISTORY.md) · [propulsion](docs/PROPULSION.md) · [frame](docs/FRAME.md) · [analysis](docs/ANALYSIS.md) · [image gallery](docs/GALLERY.md) · [reproduce](docs/REPRODUCE.md).

---

## The mission

Oil rigs, undersea cables and pipelines need regular inspection and light repair. Today that work falls to commercial divers, large work-class ROVs and support vessels, which are expensive, slow to mobilise and risky in hostile water. ARGUS aims to be a **cost-effective, modular ROUV** that can:

- collect visual and sensor data with vision-guided systems,
- carry **swappable tool modules** for light repair,
- give operators a direct view of the structure, quickly and cheaply.

The project started in Spring 2026 as **NOMAD** (Nodule Ocean Mining and Design), a polymetallic-nodule collector. Cost, staffing, experience and feasibility pushed the team to rescope it into ARGUS: a smaller, more useful inspection vehicle. See [design history](docs/DESIGN_HISTORY.md).

## Roadmap: V1 → V2 → V3

| Stage | Where | Body | Purpose |
|---|---|---|---|
| **V1** (Fall 2026 → Spring 2027) | Pool, 3–5 m | Clear acrylic tubes, ½" HDPE frame, 25 m tether | Prove the layout, controls, trim and serviceability |
| **V2** | Open water, ~76 m (250 ft) | Aluminium housings, long tether | Real-environment inspection |
| **V3** | Deep sea (~300 m target) | Industry-partner hardware | The full ARGUS mission |

**Principle:** V1 buys the parts that carry forward (T200s, ESCs, Navigator + Raspberry Pi, Bar30 depth sensor, camera, battery) and goes cheap on the "body" (acrylic tubes, tether, foam, frame) that V2 replaces.

## V1 at a glance

**Definition of done:** stays dry for a 45-minute session · responds without noticeable lag · moves forward/back/turn/up/down on command · holds depth hands-off for 60 s · streams usable video · floats up on power or comms loss · opened, serviced and resealed in under 20 min · does all of that 3 dives in a row without repair.

| Parameter | Value |
|---|---|
| Envelope (with thrusters) | 519 × 455 × 295 mm (305 mm to the handle) |
| Dry mass | 13.20 kg (limit ≤ 16 kg) |
| Net buoyancy | +0.45 kg = +3.3 % (band +2 % to +5 %) → floats up on power loss |
| Metacentric height BG (CB above CG) | 23.7 mm (target 15–30 mm) → passive roll and pitch stability |
| Frame | ½" (12.7 mm) HDPE, 316 stainless fasteners, one 24 × 48 in sheet |
| Electronics enclosure | Blue Robotics 4" locking series, acrylic tube 300 mm (Ø114.3 OD), clear front cap for the camera |
| Battery enclosure | Blue Robotics 3" locking series (Ø88.9 OD), 14.8 V 18 Ah Li-ion pack |
| Thrusters | 6 × Blue Robotics T200 + Basic ESC |
| Flight stack | Navigator + Raspberry Pi 4, BlueOS + ArduSub, Bar30, Low-Light HD USB camera |
| Tether | 25 m, 100 Mbit Ethernet, comms only |
| Coordinates | Origin at the bottom face of the bottom plate · +X forward · +Y up · +Z starboard |

Full set numbers: [`v1/ARGUS_V1_Design_Guide.md`](v1/ARGUS_V1_Design_Guide.md).

![V1 Rev A layout: top, side and front views to scale](v1/ARGUS_V1_Layout.png)

## Design evolution

| Rev | Date (2026) | What it is | Frame HDPE |
|---|---|---|---|
| Spring CAD | Apr | Low-fidelity SolidWorks concept (retired) | — |
| Concept | Sep 11 | Parametric 6-thruster review model + 4-thruster fallback ([`Deliverables/ARGUS_3D_CAD`](Deliverables/ARGUS_3D_CAD/)) | — |
| **Rev A** | Sep 21 | Design guide and set numbers: separate 3" battery tube, thrusters bolted flat to 45° corner panels, verticals outboard and nose-down | — |
| **Rev B** | Sep 23 | Detailed 413-part assembly with real T200s, enclosures, BOM and mass budget ([`v1/cad/detailed`](v1/cad/detailed/)) | 4.75 kg |
| **Rev C** | Nov 20 | Opened up the "too closed" box: big side windows, bulkheads → tube cradles, vented top plate, tube stop collars | 3.13 kg |
| Starter | Nov 20 | Frame-less SolidWorks starter assembly with mount markers and keep-out zones; **slotted corner mounts** decided | — |
| **Rev D** | Nov 22 | Rounded outline, louvre top plate, diamond-lattice bottom, simpler rounded side panels | 3.48 kg |
| **Rev E** | Nov 22–30 | **Cage frame**: top loop + bottom ladder, lines/arcs only; build drawings, fit audit and plate FE done | **3.39 kg** |

| Sep concept | Rev B detailed | Rev C sketch | Rev E cage |
|---|---|---|---|
| ![Sep concept](Deliverables/ARGUS_3D_CAD/ARGUS_6Thruster_Preview.png) | ![Rev B](v1/cad/detailed/ARGUS_V1_RevB_Model.png) | ![Rev C](v1/cad/revC_frame_sketch/render_revC_iso.jpg) | ![Rev E](v1/cad/revE_cage_sketch/iso_revE_frame.png) |

Why each change was made: [docs/DESIGN_HISTORY.md](docs/DESIGN_HISTORY.md) and [docs/FRAME.md](docs/FRAME.md).

## Propulsion

**Six T200s in a vectored layout** (the same pattern as the BlueROV2): four horizontal thrusters bolt flat to 45° corner panels, so the panel angle *is* the vector angle and no brackets are needed. Two vertical thrusters bolt to the outside of the side panels, nose-down, so the stronger forward thrust pushes against buoyancy for the whole dive. Pitch is passive (held by BG), so the vehicle controls **5 axes**: surge, sway, heave, yaw and roll.

| Motor | Position | Prop |
|---|---|---|
| T1 | Front starboard (45°) | CCW |
| T2 | Front port (45°) | CCW |
| T3 | Rear starboard (45°) | CW |
| T4 | Rear port (45°) | CW |
| T5 | Starboard vertical | CCW |
| T6 | Port vertical | CW |

Corner thrusters sit on **slotted mounts** (Y 132.7 → 152.7 mm), so their height can be set in the pool to cancel nose-up pitch at cruise.

| Control authority (14.8 V) | Full throttle | First-dive limit (1300–1700 µs) |
|---|---|---|
| Surge forward | 133.5 N | 46.0 N |
| Sway | 103.7 N | 36.6 N |
| Heave down / up | 94.4 / 73.3 N | 32.6 / 25.9 N |
| Yaw | 34.7 N·m | 12.2 N·m |
| Roll | 13.1 N·m | 4.6 N·m |

Predicted pool speed at the first-dive limit is about **0.97 m/s** (requirement ≥ 0.3 m/s). For the final vehicle the Propulsion PDR proposes a **1.0 m/s** target instead of the 1.5 m/s benchmark: in salt water four T200s give 1.43 m/s ideal, 1.11 m/s with safety and installation factors, and ~0.84 m/s with V1's full loss stack. Details and the 6-vs-4 thruster trade: [docs/PROPULSION.md](docs/PROPULSION.md) and the [Propulsion PDR section (PDF)](Deliverables/ARGUS_V1_PDR_Propulsion_Section6.pdf).

## Stability, buoyancy and strength

| Check | Result |
|---|---|
| CG / CB height | 129.2 / 152.9 mm → BG 23.7 mm, restoring 3.07 N·m/rad |
| Trim range (sliding lead) | ±6.7° of pitch |
| Pitch at cruise (Rev B) | Drag centre 13 mm above thrust line → ~11° nose-up at the first-dive limit → fixed by the slotted mounts |
| Loose items | Tubes and battery need axial stops (an unrestrained main tube can pitch the vehicle up to 17°) → Rev E adds tube stops |
| Handle lift, top loop (plate FE, 388 N = 3 × weight) | 4.3 mm deflection, 4.2 MPa → 5.3× on yield, 1.7× on the 7 MPa creep allowable |
| Bottom ladder on its skids (plate FE) | 0.6 mm, 1.4 MPa → 15× on yield |
| Rev E fit audit | Every hole on a pilot, thrusters clear across the full slot travel, tubes slide out both ways |

Method and numbers: [docs/ANALYSIS.md](docs/ANALYSIS.md).

![Rev E top loop under handle lift: plate finite-element result](v1/cad/revE_cage_sketch/strength_fe_LC1.png)

## Power and electronics

Onboard battery, comms-only tether. Electronics is owned by the Electrical subteam; propulsion loads are listed here so the frame and penetrators are right.

- 14.8 V 18 Ah Li-ion (266 Wh), 60 A continuous; 40 A software current cap.
- Six thrusters at the first-dive limit + 15 W auxiliary ≈ 26 A; a pool profile averages ~8.6 A (≈100 min).
- Unrestricted six-thruster peak is ~134 A, which is why the PWM and current limits are mandatory.
- Main rear end cap: 10 of 18 penetrators used (6 thrusters, tether, battery power, Bar30, vent).

## Budget

| Item | Cost |
|---|---|
| T200 + Basic ESC, each (Nov 20 2026 prices incl. tariff) | $318.08 |
| Six thrusters + ESCs | $1,908 |
| Full V1 vehicle (all parts) | ≈ $4.5k |
| **Fall 2026 build budget** | **$300**: full-size HDPE frame + in-water-weight-matched dummy parts for float testing |

## Timeline

- **Spring 2026**: NOMAD → ARGUS rescope; market research; feasibility study and cost analysis; low-fidelity CAD.
- **Sep 2026**: propulsion kickoff (6 vs 4 thruster decision memo), T200 locked, V1 Rev A design guide, Rev B detailed CAD.
- **Oct 2026**: mid-semester review; $300 build plan; hydrostatics template; PDR research (10+ sources per subteam).
- **Nov 2026**: Propulsion PDR section 6.0–6.9 written and QC'd; frame Revs C, D and E; slotted thruster mounts; Rev E build drawings, fit audit and plate FE.
- **Next**: team sign-off on Rev E → cut the frame from one HDPE sheet → float test with matched dummies → final report; Spring 2027 prototype build.

## Repository map

```
ARGUS_ROV/
├── README.md                     ← you are here
├── docs/                         ← design history, propulsion, frame, analysis, gallery, how to reproduce
├── v1/                           ← everything for the V1 pool vehicle
│   ├── ARGUS_V1_Design_Guide.md  ← set numbers, parts, holes, buy list (Rev A baseline)
│   ├── ARGUS_V1_Layout.png
│   ├── calc/                     ← design checks, PDR checks, hydrostatics template (xlsx)
│   ├── cad/
│   │   ├── build_*.py / make_*.py / check_*.py   ← CadQuery + Shapely generators and checks
│   │   ├── out/                  ← Rev A parts (STEP + DXF) and check report
│   │   ├── detailed/             ← Rev B: renders, review PDF, BOM, mass budget, part STEPs, DXFs
│   │   ├── revC_frame_sketch/    ← Rev C: sheets, DXFs, STEPs, 3D viewer
│   │   ├── revD_frame_sketch/    ← Rev D: sheets, DXFs
│   │   ├── revE_cage_sketch/     ← Rev E: build drawings PDF, sheets, DXFs, frame STEP, FE + fit checks, viewer
│   │   └── start_assembly/       ← frame-less starter assembly (README + coordinates)
│   └── tools/
├── Deliverables/
│   ├── ARGUS_V1_PDR_Propulsion_Section6.pdf      ← Propulsion PDR section (34 pages)
│   └── ARGUS_3D_CAD/             ← Sep 11 concept model: renders, generator, parameters
└── Planning/
    └── Propulsion_Kickoff_2026-09-11/            ← 6-vs-4 decision memo, hull interface, electrical budget, verification
```

**Not in this repo** (size, licence or privacy): Blue Robotics vendor CAD (download the T200 and enclosure STEPs from [bluerobotics.com](https://bluerobotics.com)), native SolidWorks assemblies, 100 MB+ STEP exports, team-internal meeting notes and reports.

## Reproducing the CAD and numbers

Every number in the tables above comes from a script you can rerun. Quick start:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python v1\calc\v1_design_check.py      # mass, CG/CB, clearances, thrust
.venv\Scripts\python v1\calc\pdr_checks.py           # stability, trim, pitch, float-test predictions
.venv\Scripts\python v1\cad\build_revE_cage_sketch.py  # Rev E 2D parts, checks, DXFs
```

Full pipeline per revision, vendor-file setup and the 3D viewers: [docs/REPRODUCE.md](docs/REPRODUCE.md).

## Team

**Fall 2026:** Luke Moore (project manager) · Evan Berwick (Hull lead) · **Neal Mehta (Propulsion lead / systems)** · Andrew Krugh and Ryan Capri (Propulsion) · Chris Pellissier (Electronics lead) and Ricardo Garcia Gonzalez (Electronics) · Ignacio Picon · Nicholas Humblias · Tanush Mukherjee.

**Advisor:** Nathan Li (Virginia Tech Engineering Education). Run through ENGE 2964/4964 Interdisciplinary Projects (IDPro) at Virginia Tech.

**Recruiting:** electrical, computer and ocean engineering, plus marketing.

---

<sub>Design proposals in this repo are not fabrication releases until the team signs them off. Many scripts and documents were drafted with AI assistance (Claude, ChatGPT) and checked by the author; treat any number not yet confirmed on hardware as a prediction. Blue Robotics, T200, BlueROV2 and Navigator are trademarks of Blue Robotics Inc. No licence is granted yet; all rights reserved by the ARGUS team.</sub>
