# ARGUS — 3D CAD review assembly

Built 11 September 2026 from the propulsion planning prompt. **This is an actual solid STEP assembly, not only a macro or a mesh. It is a concept review model, not a fabrication/pressure-vessel release.**

## Open these files

| File | Purpose |
|---|---|
| [ARGUS_6Thruster_Assembly.step](ARGUS_6Thruster_Assembly.step) | Named, colored STEP AP214 assembly for SolidWorks and other mechanical CAD applications |
| [ARGUS_6Thruster_Interactive.html](ARGUS_6Thruster_Interactive.html) | Double-click for an offline, rotatable 3D preview in Chrome or Edge; layers, motor IDs, force arrows, camera presets and explode slider |
| [ARGUS_6Thruster_Preview.png](ARGUS_6Thruster_Preview.png) | Isometric overview |
| [ARGUS_6Thruster_Interior.png](ARGUS_6Thruster_Interior.png) | Frame and foam hidden to inspect packaging |
| [ARGUS_6Thruster_Top.png](ARGUS_6Thruster_Top.png) | Top-direction view |
| [4Thruster_Fallback/ARGUS_4Thruster_Assembly.step](4Thruster_Fallback/ARGUS_4Thruster_Assembly.step) | Defined four-motor fallback; two aft axial horizontals and two verticals |
| [parameters.json](parameters.json) / [parameter_table.csv](parameter_table.csv) | Editable dimensions and their provenance; all model lengths in mm |
| [thruster_coordinates.csv](thruster_coordinates.csv) | Exact project coordinates, force vectors and corresponding CAD positions |
| [components.csv](components.csv) | Named geometry inventory; volumes are geometric, not material masses or purchase quantities |
| [geometry_validation.json](geometry_validation.json) | Component validity, envelope, interference tests and independent STEP re-import result |
| [viewer_validation.json](viewer_validation.json) | Browser/interaction checks |

## Format and reuse — important

SolidWorks was not available in this environment, so no native `.SLDASM` or `.SLDPRT` is claimed. Your existing native parts were preserved and were **not** decoded or inserted into this STEP model. The previously supplied [SolidWorks VBA macro](../../Planning/Propulsion_Kickoff_2026-09-11/ARGUS_Propulsion_Layout.bas) remains the separate route for inserting your native parts in SolidWorks; its source datums still require calibration. This new STEP package responds to the subsequent request for an actual, immediately viewable 3D CAD file.

The T200s use the **actual current manufacturer STEP geometry**, not cylinders invented to look like thrusters. This downloaded revision is not guaranteed to match your `T200-ASM-CCW-THRUSTER-R1.SLDPRT` or purchased hardware. The frame, tube, endcaps, mounts, foam, ballast and electronics are newly constructed, explicitly assumed concept envelopes; they are not reproductions of the original native files.

**Propeller exception:** the manufacturer's downloaded rotor solid contains two unorientable faces. It is preserved unchanged as a blue visual reference in the HTML preview, but excluded from the mechanical STEP. The other 20 manufacturer solids per T200 are included. Therefore the blue propellers in the preview will not appear as solid rotor bodies in the STEP. No repaired rotor or validated CW/CCW propeller set is claimed. The unchanged manufacturer source is retained in `vendor/T200/T200.STEP`.

STEP preserves solid boundaries, names, colors and component placement, but does **not** contain SolidWorks sketches, mates, equations or native parametric feature history. The parametric source is `build_cad.py` plus `parameters.json`.

## Open in SolidWorks

1. Choose **File → Open**, select the STEP file type and open `ARGUS_6Thruster_Assembly.step`.
2. Use the import options to retain assembly structure; do not select **Import assembly as multiple body part** if you want separate components. Options vary by SolidWorks release.
3. Confirm millimetres, inspect the component tree and run Import Diagnostics if your release offers it. The model has been round-trip tested with Open CASCADE, not run in SolidWorks here.
4. Save the imported assembly into a new folder using **Save As** in SolidWorks. That is where native SolidWorks files are created. Do not overwrite your original project parts.

See the [official SolidWorks STEP import instructions](https://help.solidworks.com/2025/English/SolidWorks/sldworks/t_reading_step_iges_acis_sw.htm). The six-motor STEP's target geometric envelope is approximately **498.983 × 430.400 × 260.000 mm [DERIVED]**, measured with analytical bounding boxes rather than inflated preview-mesh bounds. The JSON report is authoritative for each exported variant.

## Coordinate convention

The planning table uses x forward, y starboard, z up, a **left-handed** set. The CAD uses right-handed **X forward, Y port, Z up**. Position and force are both mapped by `(x,y,z) → (x,−y,z)`; parts are rotated with determinant +1, never mirrored.

The requested force vectors take priority over the prompt's ambiguous “outboard” wording. M1/M2 face forward/inboard in plan; M3/M4 face forward/outboard. All four retain the prescribed 45° vectors. The two verticals point up, with their mounting feet clocked outward away from the tube.

In the downloaded T200 STEP, the shaft is local X, the nose points −X and the foot points −Z. The defined layout point is the shaft centreline at the midpoint of the axial envelope: source `(-10.691029, 0, 0) mm [DERIVED FROM MANUFACTURER CAD]`. It is **not** an asserted centre of mass or hydrodynamic thrust application point. The foot reference is approximately `(5.2517766,0,−49) mm [DERIVED FROM MANUFACTURER CAD]`.

The model maps the noseward axis −X to the requested positive force. Blue Robotics identifies the removable nose-cone end as the front. Verify actual propeller type, motor wiring and positive command direction with a restrained submerged motor test; the arrows are design force directions, not a certified PWM/wiring map. Never transfer these source datums to the separate R1 SolidWorks file without checking that file.

## Geometry decisions and assumptions

| Feature | Dimensions / reasoning | Provenance |
|---|---|---|
| Horizontal layout | `(±200, ±160, 0) mm`, 45° with the exact requested vector signs | ASSUMED: proposed planning baseline |
| Vertical layout | `(0, ±110, 0) mm`, force up | ASSUMED: proposed planning baseline |
| Frame core | 460 × 340 × 260 mm; 6.35 mm horizontal plates | ASSUMED: proposed baseline, not an overall thruster envelope |
| Vertical flow openings | Ø120 mm through both plates; centres under M5/M6 | ASSUMED clearance allowance; avoids a solid plate in the vertical flow path |
| Outboard plate ears | Local width across ears 420 mm, connected to 340 mm core | ASSUMED; supports vertical motor rails outside the flow openings |
| Side panels | Four C-shaped plates; central opening and horizontal motor windows | ASSUMED; clears vertical bodies and horizontal ducts |
| Tube | OD110, ID101.6, length300 mm; axis X at origin | ASSUMED; native part not measured |
| Endcaps | Ø110 × 12 mm flat envelopes | ASSUMED; no seal grooves, retention, penetrators or pressure rating |
| Housing saddles | At X ±100 mm, outer radius62 mm, axial width12 mm, radial gap0.2 mm | ASSUMED; conceptual retention, not a qualified clamp design |
| Thruster mounts | 6.35 mm contact pads; 20 mm square horizontal pedestals; outboard rails for verticals | ASSUMED; undrilled, no bolt pattern or strength certification |
| Foam | Two 160 × 80 × 35 mm blocks against underside of upper plate | ASSUMED; upper/central placement avoids vertical flow corridors; buoyancy not certified |
| Ballast | 150 × 40 × 12 mm low central envelope | ASSUMED; no material or final mass assigned |
| Internal electronics | Battery, 6 ESC envelopes, controller, tray, camera | ASSUMED packaging only; mounting, cabling and assembly access incomplete |

The exact T200 shape yields a smaller envelope than the earlier cylinder-envelope estimate. The old approximately 551 × 471 mm figure was a conservative simplified envelope, **not** a measurement of this STEP. The original 460 × 400 mm overall estimate is still not satisfied; 460 × 340 mm describes the frame core only.

The vertical flow check intersects a Ø120 mm cylinder with frame, foam and ballast throughout the frame height. It is not CFD, a minimum hydrodynamic-clearance certification or a check of a cable installation that has not been designed. Source-internal T200 contacts are excluded from pairwise collision testing. Small geometry changes can fail the validation deliberately rather than silently export a colliding design.

## Rebuild or change dimensions

In this folder on the current machine:

```powershell
.\.venv\Scripts\python.exe build_cad.py
.\.venv\Scripts\python.exe verify_export.py
```

On another machine, use Python 3.12 and a fresh virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install cadquery==2.6.1
.\.venv\Scripts\python.exe build_cad.py
.\.venv\Scripts\python.exe verify_export.py
```

Edit named values in `parameters.json` and rebuild. For four motors, change `"thruster_count": 6` to `"thruster_count": 4`, or use:

```powershell
.\.venv\Scripts\python.exe build_cad.py --count 4
.\.venv\Scripts\python.exe verify_export.py 4
```

The four-motor fallback omits M1/M2 and reorients M3/M4 to pure forward force; it is not simply the six-motor design with two motors hidden. Outputs go to `4Thruster_Fallback` and do not replace the six-motor STEP.

`check_preview.py` is optional browser QA. It requires `pip install playwright` in the environment and installed Chrome; the HTML viewer itself needs neither Python nor Playwright. STEP export omits source parametric surface curves because the alternative caused invalid rotated-duct faces on re-import. The supplied scripts also work around an observed Windows CadQuery/native-library teardown failure by exiting only after all assertions and closed-file writes complete successfully. Errors before completion still fail normally.

## Before fabrication

Replace concept mounts with the measured hardware interface; detail all fasteners, joints, tube seals/retention, cable penetrators and routing. Verify actual part revisions, propeller handedness, purchased tube dimensions, installed clearances, load paths, stress, thermal budget, battery safety, buoyancy and CG/CB. Neither this model nor its collision check establishes pressure safety or dive readiness.

## Sources

- [Blue Robotics T200 product and CAD download](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/), retrieved 11 September 2026; [downloaded manufacturer archive](https://cad.bluerobotics.com/T200_THRUSTER_BR-100545_BR-100228.zip).
- [Blue Robotics thruster user guide](https://bluerobotics.com/learn/thruster-usage-guide/) and [manufacturer response identifying the front end](https://discuss.bluerobotics.com/t/thruster-direction/2238).
- [CadQuery import/export documentation](https://cadquery.readthedocs.io/en/latest/importexport.html); this implementation was actually executed with CadQuery 2.6.1 / Open CASCADE 7.8.
- Offline viewer: Three.js r160, with the original MIT license in `vendor/THREE_LICENSE.txt`. Third-party geometry remains its manufacturer's work; no new ownership or license is asserted.
