# ARGUS propulsion → Hull interface

ICD-PROP-HULL-001 · Revision 1 · 11 September 2026 · Owner P2; reviewers Propulsion lead + Hull lead. **PROVISIONAL: layout review, not machining release.** Target: W5 agreement; W7 drawing release.

Coordinates: origin at geometric centre; display x forward, y starboard, z up, lengths mm. This display is left-handed; SolidWorks X=x, Y=−y, Z=z. Forces below are on vehicle, not water jets. All positions/clearances are **ASSUMED**; unit vectors and offsets are **DERIVED**.

| ID | Centre (x,y,z), mm | Positive unit force (ux,uy,uz) |
|---|---|---|
| M1 | (200,−160,0) | (0.707107,0.707107,0) |
| M2 | (200,160,0) | (0.707107,−0.707107,0) |
| M3 | (−200,−160,0) | (0.707107,−0.707107,0) |
| M4 | (−200,160,0) | (0.707107,0.707107,0) |
| M5 | (0,−110,0) | (0,0,1) |
| M6 | (0,110,0) | (0,0,1) |

Four option: retain aft stations M3/M4, change both force vectors to (1,0,0), omit M1/M2, retain M5/M6. Different bracket orientation is required.

**Mount datum:** these are duct-axis reference points, not bolt-pattern centres. Measure each native part's axis/reference point and mounting-face offset. Current supplier data: four M3×0.5 inserts, 19 mm spacing, 6 mm hole depth [MANUFACTURER DATA]. Candidate square offsets (±9.5,±9.5) mm apply only after actual R1 drawing confirmation; newer M6 option is not assumed. Source: [T200 drawing/specifications](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/). Select screw engagement from the real stack; no released drill coordinates yet.

**Flow/body clearance:** reserve Ø120 mm corridor, 100 mm beyond each duct end, and ≥10 mm static body/bracket/cable gap [ASSUMED test targets, not vendor minima]. Reverse thrust swaps inlet/outlet. With assumed tube OD 110 mm, current vertical side gap is `110−55−50=5 mm`: unresolved. At outer plate Z=±130 mm, thickness 6.35 mm, and duct half-length 56.5 mm, clearance to solid plate is `130−6.35−56.5=67.15 mm`: requires true openings/notches or rails. Ø120 mm vertical openings reach the 340 mm plate edge; Hull must supply a structural load path.

**Loads/envelope/cables:** use ±60 N operating thrust and ±120 N fixture proof target [ASSUMED]; at 50 mm offset, moments are 3/6 N·m [DERIVED]. Include separate handling/tether loads. Six catalogue cylinder envelopes imply ~551×471 mm overall [DERIVED], not 460×400 mm. Route motor cables to the proposed rear (x-negative) penetrator area [ASSUMED]; clock mounting/cable exits in actual CAD, strain-relieve on frame and keep outside both flow directions. Bend radius awaits exact cable specification; no silent value assumed.

**Release evidence:** actual part/drawing revisions, measured centres/axes/mount/cable datums, no body interference, agreed flow openings, bracket stiffness/load review, tube service clearance and both four/six fit checks. Existing Frame.SLDPRT is inserted unchanged. Record agreed tolerances on fabrication drawings; macro's 0.01 mm read-back tolerance is numerical only. P1 and Hull lead accept the same dated geometry before machining.
