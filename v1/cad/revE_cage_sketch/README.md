# ARGUS V1 Rev E cage frame sketch (2026-11-22)

Design proposal: Rev D with the two plates opened into a **top loop** and a **bottom ladder** (Phantom L6 style), every
part given its 12.7 mm in 3D. Sheets + 1:1 DXFs for a native SolidWorks rebuild. Not a fabrication release.
Rev B / C / D files are untouched.

## Files
- `ARGUS_V1_RevE_Cage_Sketch_Sheets.pdf`: all 7 sheets; `sheet_00_overview.png` .. `sheet_06_checks.png`: the same, one PNG each.
- `iso_revE.png` (frame + tubes + thrusters), `iso_revE_frame.png`, `iso_revD.png`, `top_revE.png`: renders of the 3D model.
- `ARGUS_V1_RevE_Cage_Sketch.step` (frame + reference tubes, thrusters, foam) and `ARGUS_V1_RevE_Frame_Only.step`:
  faceted reference solids in world coordinates (X forward, Y up, Z starboard). Use them to check fit; model the parts
  natively from the sheets and DXFs.
- `index.html` + `viewer/*.json`: 3D viewer with a Rev D / Rev E toggle. Serve the folder
  (`.claude/launch.json` entry `reve-cage`, port 8767) and open it in a browser.
- `dxf/P1_BottomLadder_RevE.dxf`, `dxf/P2_TopLoop_RevE.dxf`, `dxf/P3_SidePanel_RevE.dxf`, `dxf/P4_CornerPanel_RevE.dxf`,
  `dxf/P5_Cradle_RevE.dxf` (+ `P5_Cradle_RevC_unchanged.dxf`): 1:1, mm, layers OUTLINE / CUTOUTS / HOLES.
- `metrics.json` (2D: every cutout and hole, checks, mass table), `metrics_3d.json` (3D: mass, clashes, nut envelopes).

Scripts in `v1/cad/` (run with `Deliverables/ARGUS_3D_CAD/.venv`, in this order): `build_revE_cage_sketch.py` (2D parts,
checks, DXFs), `build_revE_3d.py` (12.7 mm solids, STEP, viewer meshes, clash check; ends with `os._exit` because the
interpreter segfaults on exit), `render_revE_iso.py` (headless Chrome screenshots of the viewer; needs network for the
three.js CDN), `make_revE_sheets.py` (this sheet set and README).

## Mass (HDPE 955 kg/m3, 12.7 mm)
| Part | Qty | Rev E each kg | Rev D each kg | Rev C each kg | E - D total kg |
|---|---|---|---|---|---|
| P1_BottomLadder | 1 | 0.752 | 0.839 | 0.696 | -0.087 |
| P2_TopLoop | 1 | 0.778 | 0.785 | 0.637 | -0.007 |
| P3_SidePanel | 2 | 0.403 | 0.403 | 0.365 | +0.000 |
| P4_CornerPanel | 4 | 0.140 | 0.140 | 0.144 | +0.000 |
| P5_Cradle | 2 | 0.196 | 0.196 | 0.195 | +0.000 |
| P9_Skid | 2 | 0.049 | 0.049 | 0.049 | +0.000 |
| **Frame total** | | **3.39** | **3.48** | **3.13** | **-0.09** |

3D check: the CadQuery solids weigh 3.388 kg (2D 3.39). Rev B was 4.75 kg.

## Explanation
**Why a cage.** Rev D's plates were mostly solid lattice: slow to model, slow to cut, and the heaviest Rev yet
(3.48 kg). A Phantom-L6-style cage (open loops joined by a few straight bars) is simpler in SolidWorks and on the
router, and lighter. A full-height side ring was rejected: at mid-height it would run through the corner thruster
ducts (Y 84..181). So Rev D's side panels, corner panels, cradles and skids stay, and only the two plates change.

**What changed.** The top plate becomes a top loop and the bottom plate a bottom ladder. Both are a 380 x 270
rectangle with R60 corners and two R60 scallops for the vertical thrusters: no equation curve, every edge is a line or
an arc. Each has four rectangular windows with R15 corners, a centre rib or bar, and 30 mm bars at X +/-90 that sit on
the cradles. Every joint, tube seat, thruster mount and bolt hole is at its Rev D position. Frame HDPE drops from
3.48 to 3.39 kg (Rev C 3.13).

**Foam bolts.** The last handoff moved them to (+/-90, +/-60) on the bars. That can't be built: the cradle top
flange sits right under the bar, so there is no room for the nut (3D check: 1,685 mm3 overlap). They stay at
(+/-120, +/-80), and the two outer top windows stop at Z +/-64 so the bolts keep 12.7 mm of web. The
foam blocks don't change.

**Check in SolidWorks Simulation.** (1) Top-loop stiffness under the handle lift: the 40 mm rib runs between
two 190 mm windows, where Rev D had a full plate. (2) The rim next to the scallops, which carries that load to
the side-panel screws and takes the vertical-thruster reaction. (3) Corner-panel screw pull-out at 120 N proof.

## Flag to the team
1. Side-panel pilots at X +/-50 and +/-95 (Rev C: 0 and +/-100) and side panels 240 long (was 250). Carried over from Rev D.
2. Foam blocks: **no change**. Bolts stay at (+/-120, +/-80); the (+/-90, +/-60) move from the last handoff is withdrawn.

## Checks run
- 2D (shapely): webs >= 12 mm on P1-P4 (P5 keeps its Rev B 7.2 / 8.3 mm tube-hole walls), hole edge >= 2 x dia
  (min 11.3 mm vs 9.6 for D4.8), window corners R15 / boss blends R6, every top window
  vents past a foam edge, DXF round trip within 0.02 % area.
- 3D (CadQuery): 12 valid solids; no frame-frame or frame vs tube / thruster / foam overlap > 1 mm3 (with a self-test
  that a 5 mm overlap is caught); D12 x 15 nut envelopes under every top-loop bolt and above the skid screws clear the
  frame, tubes, thrusters and ballast; 3D mass = 2D mass.

## Sheets
00 overview (iso renders, plan views, mass) / 01 P1 bottom ladder / 02 P2 top loop / 03 P3 side panel (Rev D) /
04 P4 corner panel (Rev D) / 05 P5 cradle / 06 interfaces, checks, risks.
