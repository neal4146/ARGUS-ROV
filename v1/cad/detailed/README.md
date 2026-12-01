# ARGUS V1 — Rev B open-frame review package

Open `ARGUS_V1_RevB_Interactive.html` in a desktop browser to rotate the assembly, inspect component materials, hide layers, explode the assembly, or section it. It works offline. Import `ARGUS_V1_RevB_Detailed.step` into your CAD system for the solid assembly. `ARGUS_V1_RevB_Review.pdf` contains review views, material specifications and dimensioned frame profiles.

This revision implements an **open physical frame with proposed cutouts**, six detailed T200s, manufacturer enclosure parts, visible joints and proposed rear connections. Rev A exports remain in `../out/`. Rev B is a design review proposal, not a released manufacturing drawing set.

## Thrusters and their mounting

The six orange Rev A objects were simplified T200 envelopes. They were not brackets that the real thrusters would be screwed into. This assembly replaces them with the supplier's T200 geometry, including the duct, foot, nose, propeller, motor representation, inserts and fasteners.

Each T200's foot sits directly on its 12.7 mm HDPE panel. The proposed attachment uses four M3 × 18 screws on the existing 19 mm diameter pattern and one central M6 × 20 screw, with 316 stainless washers. M3 clearance holes are 3.4 mm; the M6 clearance hole is 6.6 mm. Screws pass through the panel into the thruster's inserts. With the modeled washers, nominal insertion is 4.8 mm for M3 and 5.7 mm for M6. Confirm engagement and tightening instructions against the purchased thruster revision before ordering fasteners. Threads are represented by root cylinders, not full helices.

All six locations, horizontal thrust directions, and nose-down vertical mounting are retained from Rev A. The source CAD represents one propeller hand; the electrical/CW–CCW allocation still needs to be finalized. Colored blue propellers are for visual clarity, not a procurement color specification.

The downloaded T200 source contains two invalid blade surfaces. The builder replaces those with rotated copies of the intact repeated blade surface, then sews a closed solid at 0.01 mm tolerance. The repaired outer bounds match the original. `vendor_propeller_repair.json` records the repair. The original manufacturer file is preserved.

Horizontal mounting rotations can also expose marginal cylindrical boundary wires in the supplier ducts. Their mounting rotations are baked into standalone solid geometry; `placed_geometry_repairs.json` records the normalization and bound comparisons. The largest change to a computed duct bound is 0.028 mm; the overall vehicle envelope is preserved. The delivered STEP retains parametric surface curves, and imported placed solids are independently checked rather than relying only on the unrotated source's validity.

## Frame proposal and custom parts

All dimensions are millimetres. World axes are X forward, Y up, Z starboard. The original bottom plate underside is Y=0; the new skids extend to Y=-12.7.

| Part | Quantity | Material | Rev B details |
|---|---:|---|---|
| P1 bottom plate | 1 | Black HDPE, 12.7 sheet | 370 × 260 chamfered outline; two 130 × 34 access windows, R8 corners, centered at X=0, Z=±34; four new 5.5 skid holes at X=±70, Z=±105 |
| P2 top plate | 1 | Black HDPE, 12.7 sheet | Same access windows; foam, handle and joint patterns retained |
| P3 side panels | 2 | Black HDPE, 12.7 sheet | 250 × 240; four 44 × 62 windows, R8 corners, centered at X=±47 and world Y=82/204; solid center land retained for the vertical T200 |
| P4 corner panels | 4 | Black HDPE, 12.7 sheet | Existing 50 × 240 mounting plates and 45° layout retained |
| P5 enclosure bulkheads | 2 | Black HDPE, 12.7 sheet | Existing tube and cable openings; compressed neoprene support liners |
| P6 buoyancy blocks | 2 | R-3312 foam, 192 kg/m³ | Original envelopes and bolt holes; underside clearance pockets R5.5 × 4.5 deep for joint screw heads |
| P7 adjustable ballast | 2 | Lead, 11,340 kg/m³ | Existing slotted mounting, M6 316 fasteners |
| P8 handle | 1 | 316 stainless steel | Proposed 10 mm round-bar U handle; 10 mm centerline bends, two welded 24 × 24 × 5 pads, underside M6 attachment |
| P9 ground skids | 2 | Black HDPE, 12.7 sheet | 230 × 18, R8.9 corners; 5.5 through holes on 140 pitch; underside 10 diameter counterbores 7 deep for recessed M5 nuts |

The openings are real cuts through the parts. They retain mounting lands, perimeter rails and joint ribs; no load rating is established. Frame rigidity, screw pullout, lifting loads and impact performance need engineering verification before machining. The formed handle is a proposal with no established lifting rating.

`drawings/*.dxf` are millimetre router profiles. P1–P5 include through features, but edge pilots are separate drilling operations. P9's DXF contains its outline and through holes; its underside counterbores are a separate operation. The part STEPs include modeled edge pilots and recesses. Existing frame joint edge pilots are 3.2 diameter × 30 deep, with 4.8 clearance in the mating plate. The proposed #8 screw geometry is generic; specify a suitable HDPE tapping screw and pilot based on its manufacturer. PDF sheets are review drawings and should not be measured from the page.

## Enclosures, ports and internal layout

The tubes, locking flanges and end caps use downloaded Blue Robotics solids. The 4-inch tube is 114.3 OD × 300; the 3-inch tube is 88.9 OD × 300. Tubes and clear front caps are cast acrylic; flanges and rear caps are anodized 6061-T6 aluminum. The 4-inch rear cap has an inward 4 mm locating lip and 6 mm external projection, so the actual assembled housing body is 334.5 mm long. The 3-inch body is 330.8 mm long. Supplier geometry supersedes the earlier conservative envelope length.

The bulkhead liners model their **installed compressed thickness**: 1.35 mm radial for the 4-inch tube and 1.55 mm for the 3-inch tube. Neoprene stock, compression and retention must be finalized. The model includes cap screws and washers, and checks rear access against the frame and thrusters. Removing the caps still requires cable disconnection and a finalized wiring/service procedure.

`port_layout.json` records a proposed assignment of all 18 main-cap and four battery-cap ports. It includes six thruster interfaces, tether, inter-enclosure power, vents and spare plugs. Blank plugs, the 4.5 mm WetLink and vents derive from manufacturer CAD. External M10 threads are simplified to their root diameter to avoid falsely reporting intended thread engagement as a collision. The public 6.5 mm fitting CAD has open shells; those fittings use clearly labeled **proposed envelope/interface solids**, not exact supplier manufacturing geometry. Cable diameter and gland selection are provisional. Internal compression seals are not resolved for those interfaces. WetLink bodies/plugs are 7075-T6 hard-anodized aluminum; vent metal grades are left supplier controlled rather than guessed. The modeled uncompressed tether seal has one explicitly recorded expected seal-to-cap overlap.

The ABS electronics tray, compute stack, ESCs, camera and battery are **layout geometry**. Their final boards, mounting standoffs, connectors, power module and wiring require Electrical CAD. The model includes their material categories without claiming that a mixed PCB or battery has one uniform bulk material. Enclosure O-rings, most port bulkhead seals, locking cords, axial retention straps, strain relief, sensor integration and final cable routes remain to be detailed.

## Materials and mass

`ARGUS_V1_RevB_Materials_BOM.csv` provides a component-by-component material and source listing. `materials.json` supplies density, appearance, source and confidence/status. The STEP contains XCAF material records, names and colors; CAD importers vary in how they expose them. Use the CSV/JSON if your importer only shows geometry and color. Unknown supplier or mixed-material densities are intentionally unset, not estimated from appearance.

HDPE is 955 kg/m³; foam 192; lead 11,340; nominal 316 stainless 8,000; PMMA 1,180; 6061-T6 2,700; 7075-T6 2,810; ABS 1,040; nylon 1,140; proposed neoprene 1,230. T200 nozzle/nose material follows the supplier's 10% glass-filled polycarbonate revision; the propeller uses the May 2026 unfilled polycarbonate change notice. Material compliance should follow the actual purchased revision.

`ARGUS_V1_RevB_Mass_Budget.csv` is the additive mass roll-up. T200s use 0.427 kg each. The complete electronics and battery enclosures retain the Rev A **estimated** budgets of 1.99 and 2.07 kg, including their internals, fittings and fasteners. Those enclosure budgets carry approximately ±20% uncertainty. Custom part masses use net CAD volume and nominal density. Parts whose mass is included in a purchased assembly must not be added again. Do not infer physical mass from the intentionally zero/unknown STEP densities of mixed assemblies.

The CG is an estimate: it uses assumed enclosure mass centers and geometric centers for complete T200s. The final assembled vehicle must be weighed and trimmed. Rev A buoyancy calculations are not automatically revalidated by the geometry check; cutouts, hardware and skids alter both displacement and mass.

## Checks and rebuild

- `validation.json`: solid construction, exact intersections above 1 mm³, rear-access keepouts, overall envelope, mass estimate and CG. Supplier-internal T200 and port-fit pairs are excluded; expected uncompressed seal contact is explicitly listed. Geometry checks do not establish structural strength or pressure integrity.
- `export_validation.json`: independently imported STEP solid count, closed/valid solids, bounds, volume, physical material definitions/densities, and DXF units/areas.
- `viewer_validation.json`: offline rendering, presets, visibility, search, explode/reset, section/reset and PNG export.
- `component_manifest.json`, `drawing_manifest.json`, `design_parameters.json`: component provenance and reference values for independent checking.

Propeller volumes use adaptive integration at relative tolerance 1e-8 in both the source and export checks. The kernel's default quadrature is sensitive to the trimmed blade parameterization; `propeller_volume_integration.json` records the convergence comparison. This changes the calculation method, not the geometry or the fixed supplier T200 mass budget. The total export volume difference must still remain below 1 mm³.

From the `v1` directory, using the existing environment:

```powershell
..\Deliverables\ARGUS_3D_CAD\.venv\Scripts\python.exe cad\build_v1_detailed.py
..\Deliverables\ARGUS_3D_CAD\.venv\Scripts\python.exe cad\verify_v1_detailed.py
..\Deliverables\ARGUS_3D_CAD\.venv\Scripts\python.exe cad\check_detailed_viewer.py
..\Deliverables\ARGUS_3D_CAD\.venv\Scripts\python.exe cad\make_detailed_review.py
```

Dependencies are the existing CadQuery 2.6.1 / Python 3.12 environment, ezdxf, Matplotlib and Playwright/Chrome. The new builder imports baseline geometry from `../build_v1.py` and port geometry from `../detailed_ports.py`; vendor files live under `../vendor/`. The ZIP preserves this directory layout and includes the required source files and vendor CAD. For an extracted package, substitute your equivalent environment's Python path in the commands above. Source download manifests include URLs and SHA-256 hashes.

The repeated Windows Python failure was a native shutdown crash involving the `casadi`/`nlopt` combination loaded by CadQuery, not a Python syntax error. The CLI entry points now flush output and return the correct exit status directly on Windows after success or a printed traceback. This avoids the failing dependency teardown without changing the shared environment. It is a targeted workaround, not an upstream dependency repair.

## Manufacturer references

- [T200 product and revision information](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/)
- [Technical reference and CAD downloads](https://bluerobotics.com/learn/technical-reference/)
- [May 2026 propeller material change](https://bluerobotics.com/wp-content/uploads/2026/05/BLUE-ROBOTICS-PCN-THR-2026-001.pdf)
- [WetLink material and dimensional data](https://bluerobotics.com/wp-content/uploads/2025/11/WLP-DATASHEET-v1.4-AUG2025.pdf)
