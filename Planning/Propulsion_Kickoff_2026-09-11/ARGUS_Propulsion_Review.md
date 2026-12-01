# ARGUS propulsion: decision, interfaces, SolidWorks layout and engineering defence

Version 1.0 · 11 September 2026 · Prepared for the propulsion lead and Hull/Electrical reviewers.

This is a completed analysis and implementation package for the supplied kickoff prompt and its SolidWorks addendum. Geometry, loading and procurement remain proposals until the explicitly identified measurements close. The macro is supplied as VBA source; no native SolidWorks binary, physical test result, approved expenditure or firmware commissioning is claimed.

Confidence notation: **[M] MANUFACTURER DATA** means published supplier data (or official API/firmware documentation, identified as such); **[D] DERIVED** means a reproducible calculation; **[A] ASSUMED** means an engineering proposal or unmeasured input. **[R] REQUIREMENT** preserves a user commitment rather than disguising it as measured data. Every numeric table states its provenance; definitions, identifiers and exact unit conversions are mathematical conventions. Recheck supplier revisions and delivered hardware before ordering or releasing drawings.

## 1. Executive summary

| Decision | Recommendation and reason | Status |
|---|---|---|
| Mission | Pool demonstrator at 3–5 m; one pilot, three dives in one session without repair; retain passive ascent | [R]; physical validation outstanding |
| Six or four | Develop the six-thruster option; buy it only after a complete funded bill of materials. Four parallel/vertical thrusters can meet the stated dive mission | [A]; conditional decision, no purchase made |
| Controlled axes | Six proposed thrusters provide **five** independent wrench axes: surge, sway, heave, roll, yaw; pitch is passive | [D] rank 5; agrees with [ArduSub's Vectored frame](https://ardupilot.ardupilot.org/sub/docs/sub-frames.html) |
| Four-thruster fallback | Two aft horizontals at (−200, ±160, 0) mm pointing forward, plus M5/M6. Rank 4: surge, heave, roll, yaw | [A] placement; [D] rank. Reorient the aft brackets |
| Claimed thrust | At the prompt's 44 N / 34.32 N assumptions, pure sway is **97.07 N**, pure yaw **34.95 N·m**, pure roll **7.55 N·m**, not 125 N / 45 N·m / 9.7 N·m | [D]; zero other actuator wrench, unlimited supply |
| Angle | Keep 45° as the initial balanced planar geometry; 30° favours surge at the expense of sway and some yaw arm | [A]; verify actual interference and flow |
| Size | The 113 mm × 100 mm T200 cylinder approximation spans approximately **551 × 471 mm** for the proposed layout | [D] approximation; 460 × 400 mm vehicle envelope is inconsistent |
| Hull release | Keep the requested coordinates for review, but do not release holes yet: vertical flow paths, tube clearance, source-part datums and mounting surfaces are unverified | [A]; versioned handoff supplied |
| Control architecture | Navigator + Raspberry Pi + BlueOS/ArduSub is reasonable; **the Pi is flight-critical** in this architecture | [M]; [BlueROV2 architecture](https://bluerobotics.com/store/rov/bluerov2/) |
| Power | Use four-cell battery architecture with a verified limit for all motor outputs; propose a 40 A system design budget and start with 1300–1700 μs output endpoints | [A]; instrumented verification required |
| Battery | An 18 Ah example allows 45 minutes at ≤19.2 A average with 20% capacity reserve; it does not support unrestricted six-motor peaks | [D] runtime; [M] [battery ratings](https://bluerobotics.com/store/comm-control-power/powersupplies-batteries/battery-li-4s-18ah-r3/) |
| Frame thickness | Keep 6.35 mm only as a calculation baseline. Older planning says 12 mm; choose after mounting-load and deflection checks | [A]; existing Frame.SLDPRT is not resized by the macro |
| Schedule | Internal configuration decision in week 5; ready for a mid-semester faculty PDR by week 8; first conservative wet integration before week 12 | [A]; preserves the earliest gate in the local documents |

The strongest reason for six is independent lateral control while keeping heading, together with increased planar force and yaw authority. The approximate threefold yaw ratio is specific to the chosen geometry; it is not a universal property of six motors. Four is a credible first vehicle if funding, integration time or staffing is tight.

### Context actually used

The April 2026 **ARGUS Final Report.docx** establishes the NOMAD rescope, reduction from eight members to three and early CAD/research stage. **ARGUS_V1_Development_Plan**, **ARGUS_V1_The_Vehicle**, **ARGUS_Defending_The_Design** and **ARGUS_Two_Week_Onboarding** provide requirements, historical numbers, candidate layouts and schedule. The older role structure is superseded here by your current three Discord subteams. The SAAB meeting notes support keeping the demonstrator connected to a future inspection task, but do not override the pool-only V1 scope.

The purchase-request workbook contains LED purchases, not a funded propulsion bill of materials. The cost workbook is sparse. Neither establishes that $4,800 is available. The archive inventory contains a midterm presentation; the resources include feasibility studies and a PDR example. Office/PDF text extraction and file inventory are retained in `evidence/`; these are context aids, not new measurements of hardware. All supplied part files remain untouched.

Conflicts to carry into the review: older plate thickness 12 mm versus prompt 6.35 mm; older horizontal half-spacing 180 mm versus prompt 160 mm; week-5 internal PDR versus “mid-semester” faculty gate; $4,500/$4,800 purchase thresholds; active-roll denial; and treating Navigator like a separate Pixhawk plus companion Pi. This report uses the latest prompt geometry and makes the other choices explicit.

## 2. Part A — work plan and interfaces

### The first four deliverables

P1 = you, propulsion lead and systems integrator. P2/P3 = the two new propulsion members; these are assignment slots, not invented names. Estimates below are **[A] beginner person-hours**, including one review/revision cycle, assuming 6–8 hours per person per week. Electrical review hours are additional to propulsion hours. Preserve a weekly integration slot rather than allocating all available time to fabrication.

| Deliverable | What it contains and what changes from your draft | Acceptance criterion | Ownership, effort and deadline |
|---|---|---|---|
| 1. Four-versus-six memo | Defined geometry for both, right-handed allocation matrices, rank, forward/reverse bounds, pure versus coupled maxima, limited-power case, cost delta and decision conditions. “Paper only” is correct; it does not need purchased motors | Another member reproduces one force and one moment, and runs `verify_engineering.py`; configuration, funding shortfall and exceptions fit a two-page decision memo | P1 accountable, P3 reproduces calculations; 10–16 h total. Preliminary end W3; decision W5 |
| 2. Hull interface | Versioned datum, positions, unit force vectors, mounting-face transform, actual drawing revision, cable clocking, both-direction flow zones, load cases, service access and required plate apertures. Thruster centre coordinates alone are insufficient to drill holes | Hull imports actual parts, verifies datum/axis, records interference results and accepts bracket loads and clearances. No unsupported “minimum manufacturer clearance” claim | P2 owns CAD/ICD, P1 reviews; 16–24 h. Layout W4, signed geometry W5, machining release W7 after measured checks |
| 3. Electrical interface | Downloaded signed thrust/current curves, voltage sweep including 16.8 V, simultaneous current, average-duty runtime, output limiting, thermal loss scenarios, conductor/fuse constraints and a sensor/PWM map | Electrical can identify every load and limiting component; verify current measurement and limits with stabilized commands; complete an actual battery/harness/fuse selection sheet | P3 owns curve extraction and duty scenarios, Electrical lead owns protection and pack selection; 12–18 h propulsion + 4–8 h Electrical. Budget W4, procurement basis W5, measured revision W8 |
| 4. Wet thrust stand | One calibrated bidirectional load path, rigid mount, current/voltage logging, neutral-centred command source, emergency isolation, raw CSV and repeated test points. A servo tester alone is not an instrument or a safety function | Dry calibration within ±2% of full scale [A]; repeat points within ±5% [A]; compare equivalent voltage/PWM to published data and explain deviations, including stand/wall effects | P2 mechanical + P3 instrumentation, P1 reviews procedure; 20–30 h total. Design W4, dry calibration W5, wet curve W6–7 depending on parts |

This package supplies deliverables 1–3 as **reviewable revision 1 drafts**, the native-CAD generator and a buildable stand specification. Physical acceptance is not complete. The stand must not delay selection of already documented T200s: order one early if procurement permits, or reserve an existing motor; stage simulated/calibration loads until it arrives.

Your scope “owns how it moves” is useful, but its boundary needs one correction: Propulsion owns required actuator forces and the command-to-motion acceptance test; it cannot independently specify the battery fuse, cut Hull's mounting holes, or declare a safe pool vehicle. Hull owns structural brackets, cable strain relief, mass/volume inventory and seal design. Electrical owns protection, harness, motor power, instrumentation accuracy and power isolation. Propulsion checks their effects on stability, voltage and controllability. Release the interface jointly at W5/W7 because packing and electrical limits can force a propulsion revision.

### Smallest standing assignments that close the gaps

Assign P1 as controls/configuration owner and initial pilot; P3 is the named backup and maintains parameter exports, motor/channel mapping and logs. Make P2 test coordinator for procedures and records, with a Hull member or existing team lead as independent readiness checker; the builder does not alone accept their own harness/seal. The Electrical lead owns energy isolation and battery handling. During dives, assign separate pilot, tether handler and observer/stop authority. “One pilot” does not mean one-person pool operation.

Hull's November work should explicitly include trim, leak/service cycles, tether handling, bracket inspection and instrumentation mounts; move one Hull member onto test operations in W10 and logging/recovery in W11. This fills the controls workload peak without creating another subteam. The project lead retains funding and pool access ownership; no messages or assignments have been sent on your behalf.

### Week-by-week schedule

Dates are **[A] planning weeks beginning Monday 24 August 2026**, not a claimed university calendar. W3 is 7–13 September. W14 is kept light because late-November attendance may be poor; verify actual course and pool dates. If the official PDR differs, retain the W5 internal funding/configuration decision to protect procurement lead time.

| Week / dates | Propulsion output and gate | Hull dependency | Electrical / shared dependency |
|---|---|---|---|
| W1 · Aug 24–30 | Retrospective: establish pool mission and current team roles; recover any missing record now | Existing CAD and enclosure inventory | Confirm actual owned hardware, not historical proposals |
| W2 · Aug 31–Sep 6 | Retrospective: actuator concepts and acceptance targets; do not pretend missed work happened | Draft envelope and machining access | Funding owner and power architecture |
| W3 · Sep 7–13 | Run delivered calculations; draft decision memo; name controls/pilot/test backups | Check actual source-part datums and tube dimensions | Obtain current quotes and sensor/tether inventory |
| W4 · Sep 14–20 | Deliver Hull ICD and Electrical budget; stand design; start stock ArduSub SITL and motor-map worksheet | Tray packing and mount concepts, preliminary CG/CB | Battery discharge limits, available test supply/load cell, software stack |
| W5 · Sep 21–27 | Internal configuration gate: four/six, angle, current limit, real procurement list; calibrate stand with weights | Both layout variants fit and flow apertures feasible | Funds/quotes/lead times confirmed; identify voltage/current sensor |
| W6 · Sep 28–Oct 4 | One-motor wet tests if available; verify forward/reverse definition; SITL mode/failsafe exercise | Stand fabrication, sample bracket load test | ESC/PWM and measured voltage/current ready |
| W7 · Oct 5–11 | Revise budget from measurements; freeze motor numbering, positions and load envelope | Machining release includes apertures and cable service access | Harness schematic/fuse selection, sensor pinout, exact firmware recorded |
| W8 · Oct 12–18 | Faculty-PDR-ready packet; first assembled electrical/control bring-up, performance-data discrepancy closure | Fit-checked frame/enclosure; no unsupported depth rating | Current-limited first power-on, camera/tether/depth/leak telemetry |
| W9 · Oct 19–25 | All motor directions checked in water at low output; check pitch passivity and roll feedback sign | Seal/penetrator assembly and independent inspection | Reliable joystick, power isolation, calibrated current sensing |
| W10 · Oct 26–Nov 1 | Shallow restrained integrated trial; confirm passive rise, tether effect, roll/yaw feedback and output limits | Measured mass/displacement/trim, recovery attachment | Battery/signal-loss trials and closed-enclosure thermal run |
| W11 · Nov 2–8 | Tune rate/attitude loops first, then depth loop; small 0.25 m / 10° steps [A] | Ballast adjustments, mount stiffness and seal reinspection | Stable voltage; timestamped telemetry and controller outputs |
| W12 · Nov 9–15 | Pool rehearsal progressing toward 3 m, then approved 5 m; hold-depth/heading test; first complete dive | Tested enclosure configuration and reserved pool/recovery equipment | Functional faults exercised shallow before deeper trials |
| W13 · Nov 16–22 | Repeat mission; measured 45-minute duty profile; remove remaining repair causes | Service/trim repeatability and tether handling | Pack capacity/temperature logs, revised runtime limit |
| W14 · Nov 23–29 | Buffer and log analysis; no critical first wet test scheduled | Spares/inspection work | Correct documented faults; preserve tested firmware configuration |
| W15 · Nov 30–Dec 6 | Acceptance session: three dives without repair; independent records and configuration snapshot | Dry enclosure after every recovery; mechanical inspection | Record consumed Ah/Wh, lowest voltage and highest temperatures |
| W16 · Dec 7–13 | Contingency retest if necessary; archive CAD, parameters, wiring, logs and known limits | As-built dimensions and service instructions | Reproducible start-up/shutdown and next-semester handover |

If a gate fails, keep the next test at the last demonstrated condition. Repeated small integrated wet trials are the evidence that buys depth, output and mission time; an untested SITL result does not.

### Firmware, SITL and tuning sequence

Use `FRAME_CONFIG = 1` for six-thruster Vectored, or `FRAME_CONFIG = 5` for the parallel-horizontal four-thruster SimpleROV-4. These values are documented in the [ArduSub 4.5.0 parameter reference](https://ardupilot.org/sub/docs/parameters-Sub-stable-V4.5.0.html). Some diagrams label the table “FRAME_TYPE”; use the parameter name exported by the actual installed Sub build. Record BlueOS, ArduSub, Navigator revision and operator application versions together. The macro's labels M1–M6 are **vehicle labels**, not an instruction to plug them into equally numbered outputs.

For the source mixer inspected, a consistent small-command mapping is below. Here `t` is signed force along this report's positive axis and `q` is normalized mixer output before physical direction calibration. The sign is a physical calibration target, not a blindly loadable `MOTx_DIRECTION` setting; phase order and propeller handedness must be recorded.

| Physical label | Six-layout logical motor | Required sign of t/q | Four-layout logical motor |
|---|---:|---:|---:|
| M1 | 2 | −1 | absent |
| M2 | 1 | −1 | absent |
| M3 / H_Port after reorientation | 4 / — | +1 | 2, +1 |
| M4 / H_Starboard after reorientation | 3 / — | +1 | 1, +1 |
| M5, port vertical | 6 | −1 | 4, −1 |
| M6, starboard vertical | 5 | −1 | 3, −1 |

This mapping is **[D]** from [AP_Motors6DOF.cpp](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Motors/AP_Motors6DOF.cpp); the downloaded snapshot and hash are in `evidence/` and `calculations/results.json`. The checked permutation cancels unwanted axes for small symmetric linear thrust commands. Saturation, unequal forward/reverse thrust and hydrodynamic coupling mean the stock mixer is not an optimal force allocator. Mathematically consistent remapping still needs an underwater motor test and a restrained feedback-sign check.

Start SITL with the official build environment already configured and a deliberate firmware checkout, then from that checkout run:

```bash
./Tools/autotest/sim_vehicle.py -v ArduSub -f vectored --console
```

Use `--help` to check frame availability on that checkout and choose `-f simplerov4` for a matching four-motor simulator where supported. Merely changing `FRAME_CONFIG` does not necessarily change the simulated hydrodynamic plant. This package does not claim SITL has been run. The [official SITL guide](https://ardupilot.org/dev/docs/using-sitl-for-ardupilot-testing.html) explains frame/model selection. Verify arming, motor order, commanded sign, mode transitions, log capture, pilot-input loss and GCS heartbeat loss before adding a custom vehicle model. The provided numerical allocation checker is the immediate geometry exercise; ROS/Gazebo installation is not a first-dive dependency.

“Heading Hold” is a required behaviour, not necessarily a separate selectable ArduSub mode. Use MANUAL as the baseline, STABILIZE for supported attitude axes, and ALT_HOLD for depth; verify neutral-yaw heading behaviour in the selected release. Neither depth hold nor heading hold implies horizontal station keeping. The [pilot-control documentation](https://ardupilot.org/sub/docs/pilot-control.html) distinguishes these behaviours.

Before PID adjustment, confirm neutral output, IMU orientation, pressure zero at the surface, buoyancy, motor directions and stabilizing feedback signs. Start with documented defaults and reduced actuator endpoints, use small steps, inspect actual PWM saturation and logs, and change one loop at a time. Tune yaw and active roll rate/attitude responses before depth velocity/position behaviour. There is no pitch actuator in this geometry, so PID tuning cannot fix pitch trim. Added mass, tether effects, deadband and current limits invalidate gains selected only in a simple simulation. Use the [official Sub tuning guidance](https://ardupilot.org/sub/docs/manual-tuning.html) for parameter families, then record each on-water change and its response; no unearned numeric gains are supplied.

## 3. Part B — native SolidWorks assembly generator

### 3.1 Parameter table

The complete module is [ARGUS_Propulsion_Layout.bas](ARGUS_Propulsion_Layout.bas). The SolidWorks addendum supersedes the CadQuery/STEP request; no CadQuery dependency or substitute mesh is used. The module inserts six copies of your real T200 part, your pressure tube and, by default, your existing frame. It creates a new assembly, fixes all inserted components, draws force arrows, reads transforms back and saves a uniquely named `.SLDASM` when run in SolidWorks.

The existing parts have not been opened in a CAD kernel here. Their local axes, origin offsets, configurations and actual geometry are unknown. **The supplied source-axis and source-reference constants are stated assumptions, not inferred facts about your files.** A numerically correct transform can put the wrong end of the actual thruster forward if these constants are wrong. This is the only defensible treatment of an unspecified native part datum without an available SolidWorks session.

The vehicle display coordinate convention is preserved in the constants/output. SolidWorks uses a right-handed physical frame: X forward, Y port, Z up. Therefore the macro maps `(x,y,z)` to `(x,−y,z)` before placement. This is a coordinate conversion, not a reflected/mirrored part; every part rotation has determinant +1 and scale 1. Numeric heading is derived from the **force vectors** in the prompt, because “outboard” disagrees with the listed forward directions for the front pair.

| Named constant(s) | Value / units | Driver / provenance |
|---|---|---|
| `THRUSTER_X` | 200 mm | [A] requested forward/aft horizontal station |
| `THRUSTER_Y` | 160 mm | [A] requested half-width |
| `VERT_Y` | 110 mm | [A] requested vertical half-spacing; tube-clearance issue |
| `VECTOR_ANGLE_DEG` | 45° | [A] balanced planar layout; converted once to radians |
| `HORIZONTAL_Z` | 0 mm | [A] nominal horizontal force plane |
| `VERTICAL_X`, `VERTICAL_Z` | 0 mm, 0 mm | [A] verticals share centre longitudinal/transverse plane |
| `FOUR_HORIZONTAL_X` | `−THRUSTER_X` = −200 mm | [D] aft stations; avoids colliding with verticals at x = 0 mm |
| `FOUR_HORIZONTAL_Y` | `THRUSTER_Y` = 160 mm | [D] four-layout yaw arm follows the common half-width |
| `TUBE_X`, `TUBE_Y`, `TUBE_Z` | 0 mm each | [A] tube reference point at vehicle origin |
| `FRAME_X`, `FRAME_Y`, `FRAME_Z` | 0 mm each | [A] legacy frame reference point at origin |
| `ARROW_LENGTH` | 90 mm | [A] visual annotation; not a physical thruster |
| `ARROW_HEAD_LENGTH`, `ARROW_HEAD_HALF_WIDTH` | 15 mm, 7 mm | [A] readable annotation |
| `CHECK_POSITION_TOL_MM` | 0.01 mm | [A] transform read-back tolerance; not manufacturing tolerance |
| `CHECK_VECTOR_TOL` | 0.000001, dimensionless | [A] transform read-back tolerance |
| `SOURCE_THRUST_X/Y/Z` | (0, 0, 1), dimensionless | [A] native part forward-force axis; must calibrate |
| `SOURCE_THRUSTER_UP_X/Y/Z` | (0, 1, 0), dimensionless | [A] native secondary clocking vector |
| `SOURCE_THRUSTER_REF_X/Y/Z` | (0, 0, 0) mm | [A] selected point on native duct axis; measure actual offset |
| `SOURCE_TUBE_AXIS_X/Y/Z` | (0, 0, 1), dimensionless | [A] native tube length axis |
| `SOURCE_TUBE_UP_X/Y/Z` | (0, 1, 0), dimensionless | [A] native tube clocking reference |
| `SOURCE_TUBE_REF_X/Y/Z` | (0, 0, 0) mm | [A] native tube axial-centre point |
| `SOURCE_FRAME_AXIS_X/Y/Z` | (1, 0, 0), dimensionless | [A] native frame forward direction |
| `SOURCE_FRAME_UP_X/Y/Z` | (0, 0, 1), dimensionless | [A] native frame up direction |
| `SOURCE_FRAME_REF_X/Y/Z` | (0, 0, 0) mm | [A] native frame geometric-centre point |
| `PROJECT_ROOT` | `C:\Users\Acer\Desktop\ARGUS_ROV\` | Supplied path; change the folder in this one place |
| `THRUSTER_FILE`, `TUBE_FILE`, `FRAME_FILE` | Exact provided `.SLDPRT` filenames | Inserted references; never remodelled or saved over |
| `ENDCAP_FILE`, `FOAM_FILE`, `BALLAST_FILE` | Exact provided `.SLDPRT` filenames | Inventory only; placement datums unspecified, not inserted |
| `OUTPUT_FOLDER` | `Planning\Propulsion_Kickoff_2026-09-11\` | Existing deliverable folder relative to root |
| `ASSEMBLY_TEMPLATE` | Empty string | Use user's configured default `.asmdot`; optional explicit full path |
| `SAVE_ASSEMBLY`, `INCLUDE_FRAME`, `DRAW_THRUST_ARROWS` | True | New unique assembly, legacy context and annotations |
| `FOUR_THRUSTER_VARIANT` | False | Change to True for a correct four-motor assembly |

Other dimensions used for the engineering/manual envelope are **not edits to your existing native parts**: frame length 460 mm, width 340 mm, height 260 mm, plate thickness 6.35 mm [A]; tube length 300 mm and outer diameter 110 mm [A]; published current T200 length 113 mm and diameter 100 mm [M]. A nominal “4-inch” enclosure does not establish actual OD, ID or free tray space. The macro does not scale catalogue parts or silently turn last semester's frame into a verified fabricated frame. Its geometry is driven by placement constants; internal features remain driven by their original part documents.

### 3.2 Complete macro and how to run it

The standalone `.bas` file is the complete VBA implementation, with no placeholders or external code dependency. It targets desktop SolidWorks 2023 or later using long-established APIs: `NewDocument` with an explicit/default template; `OpenDoc6` to preload read-only parts; `AddComponent5` with explicit current-configuration handling (available since 2010); `MathUtility.CreateTransform`; `Component2.Transform2`; `UnfixComponent`/`FixComponent`; `ForceRebuild3`; and `ModelDocExtension.SaveAs`. See [AddComponent5](https://help.solidworks.com/2023/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IAssemblyDoc~AddComponent5.html), [MathTransform array layout](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IMathTransform~ArrayData.html), [Transform2](https://help.solidworks.com/2019/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IComponent2~Transform2.html) and [FixComponent](https://help.solidworks.com/2019/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAssemblyDoc~FixComponent.html).

1. In desktop SolidWorks, choose **Tools → Macro → New**. Save the VBA macro as `ARGUS_Propulsion_Layout.swp` in this deliverable folder. A `.bas` source module is not itself an `.swp` macro binary.
2. In the VBA editor, remove the generated empty module so there is only one `main` entry point. Choose **File → Import File**, select `ARGUS_Propulsion_Layout.bas`. If pasting instead of importing, omit the `Attribute VB_Name` line, which is import metadata.
3. Under **Tools → References** in the VBA editor, check the installed **SOLIDWORKS type library** and **SOLIDWORKS constant type library**; remove any stale reference marked MISSING. These are standard SolidWorks VBA references, not downloadable project dependencies.
4. Use **View → Immediate Window** or **Ctrl+G**. Run `InspectSourceParts` if you need local bounding boxes and a candidate cylindrical axis. Inspect the real T200's duct, reference point, cable exit and propeller/force convention, then correct the `SOURCE_*` constants. A cylinder axis has two possible signs and does not identify manufacturer-forward thrust.
5. Confirm **Tools → Options → System Options → Default Templates → Assemblies** points to a valid template, or set `ASSEMBLY_TEMPLATE`. Use **Debug → Compile** in the VBA editor. Put the cursor in `main` and press **F5**, or save/close the editor and use **Tools → Macro → Run** on the `.swp`.
6. Expect a new eight-component assembly with six thrusters, one tube and one legacy frame, all fixed. The Immediate window prints actual transformed reference points and unit force vectors. The assembly contains one force-arrow sketch and saves as `ARGUS_Layout_6thr_<timestamp>.SLDASM`. With the four switch enabled there are six components total. Original documents stay referenced at their source paths; use **Pack and Go** when transferring the finished assembly to another machine.

Default six-thruster display output must be [D]:

```text
M1  r_mm=( 200,-160,0)  unit_force=(0.707107, 0.707107,0)
M2  r_mm=( 200, 160,0)  unit_force=(0.707107,-0.707107,0)
M3  r_mm=(-200,-160,0)  unit_force=(0.707107,-0.707107,0)
M4  r_mm=(-200, 160,0)  unit_force=(0.707107, 0.707107,0)
M5  r_mm=(   0,-110,0)  unit_force=(0,0,1)
M6  r_mm=(   0, 110,0)  unit_force=(0,0,1)
```

For four motors the exact recommended edit is `Private Const FOUR_THRUSTER_VARIANT As Boolean = True`. If manually editing the six-motor branch instead, comment out the two `PlaceThruster "M1"` and `PlaceThruster "M2"` lines **and change the direction arguments of M3 and M4 to `1, 0, 0`**. Keep M5/M6. Commenting out lines alone does not make the mission-capable fallback: retaining diagonals couples yaw and sway, while deleting the verticals removes depth control. The one-line switch performs the necessary geometry change correctly.

### 3.3 First three failure checks

| Order | Symptom | Check |
|---|---|---|
| 1 | Compile failure, `User-defined type not defined`, `NewDocument` returns Nothing or no assembly appears | Desktop VBA references, installed release and default assembly template. A newer saved part may not open in an older release; that is file compatibility, not a transform error |
| 2 | “Missing part”, `OpenDoc6` errors or `AddComponent5` returns Nothing | Exact root/filenames, local file availability, readable native version/configuration. Parts must be preloaded before insertion; run from a new assembly context |
| 3 | Assembly builds but bodies point sideways/backwards, tube is off-centre or read-back tolerance fails | Actual native source axis, axial reference point and mounting clocking. Check metre conversion and the explicit display-y-to-CAD-Y mapping. If components fail to move, the macro must float the initially auto-fixed component before transforming and then fix it again |

If only arrow generation fails, set `DRAW_THRUST_ARROWS=False` and rerun; the native components and numerical read-back are still the primary checks. Runtime checks validate assumed local datums through the actual transform. They cannot prove which end produces stronger thrust or that an imported frame has the proposed dimensions.

### 3.4 Manual SolidWorks fallback

1. Create an assembly using millimetre document display units. Define the assembly coordinate interpretation X forward, Y port, Z up. Make a 3D layout sketch at the origin, with the six points above after changing the sign of y. Dimension coordinates with global variables `THRUSTER_X=200 mm`, `THRUSTER_Y=160 mm`, `VERT_Y=110 mm`, `VECTOR_ANGLE_DEG=45 deg`. The display-to-CAD conversion is documented beside the sketch.
2. Create six construction centreline segments, each 90 mm [A], from those points along the listed force vectors after converting y. For horizontals the XY angles are −45°, +45°, +45°, −45° in order M1–M4 [D]; vertical segments point +Z. Arrowheads distinguish force direction from an undirected axis.
3. Open the real T200 part. Identify a true duct/shaft axis and create a named reference point on it, preferably the axial centre of the duct envelope. Measure that point relative to the part origin. Identify a second plane through the axis that clocks the mounting foot/cable. Use a design copy if creating these references would alter the original. Do not sketch replacement T200 geometry.
4. Insert six copies. Float the default first component if necessary. For each, use concentric/coincident axis alignment to its construction line (leaves axial sliding and rotation), a coincident reference-point-to-layout-point mate (removes axial sliding), and a clocking-plane parallel/angle mate (removes axial rotation). Set alignment/anti-alignment to put the **positive force** end along the arrow. Equivalent plane/distance mates are acceptable if imported references are unavailable. Avoid adding redundant mates after this scheme fully constrains the component.
5. Insert the original pressure tube. Mate its axis along assembly X; mate its axial midpoint to the origin; clock one plane to remove free axial rotation. Check that the midpoint is actually the tube's centre rather than an end-face origin. Insert the legacy frame, mate its intended centre/orientation to the assembly, then fix or fully mate it. Do not both fix and overmate every component. The macro uses fixed transforms; this manual procedure uses mates for subsequent editing.
6. For an envelope check, make assembly sketches, not duplicate replacement hardware: top/bottom outlines 460 × 340 mm at Z = ±126.825 mm (plate centre planes), with 6.35 mm thickness, giving outer faces Z = ±130 mm and inner faces Z = ±123.65 mm [D]. Side-panel reference planes at Y = ±166.825 mm show an assumed 6.35 mm wall inside a 340 mm overall frame width. These are comparison dimensions, not the measured legacy frame.
7. In those plate sketches mark open flow windows around (X,Y) = (0,±110) mm. Start with a **120 mm diameter reference opening** [A], centred on each vertical duct; the edge reaches Y = ±170 mm, so it becomes an edge opening/notch on a 340 mm plate. Hull must add a load path around it or move the plate boundary. A little clearance circle drawn on an otherwise solid plate is not an unobstructed flow path.
8. Evaluate the actual components with **Evaluate → Interference Detection**, then **Measure** tube/thruster/bracket/cable gaps. Inspect flows in both directions and service withdrawal space. Use section views for internal tray packing. Reserve the six-thruster and four-thruster configurations; in the latter suppress front M1/M2 and rotate aft M3/M4 to force +X. Retain extra mounting locations only after bracket geometry is real.
9. Rebuild, check component degrees of freedom and positive-force direction, then save the assembly and drawings with a revision/date. Do not cut a plate from this provisional envelope alone.

## 4. Part C — engineering derivations and defence

### 4.1 Coordinates, allocation and controllability

Your x-forward/y-starboard/z-up labels form a **left-handed** triad. Blindly applying a conventional `cross(r,F)` to those three labels gives incorrect physical moment signs. Use right-handed body **FRD** for dynamics: x forward, y starboard, z down. Define `r_FRD=(x,y,−z)` and `u_FRD=(ux,uy,−uz)` before taking the cross product. Positive roll is starboard-down; positive yaw turns forward toward starboard. Report positions in your requested labels, but report moments about the explicitly defined FRD axes. SolidWorks FLU and FRD are related by the proper 180° rotation `diag(1,−1,−1)`.

For each motor i, force is `F_i=t_i u_i`, torque about the geometric origin is `τ_i=r_i×F_i`, and the wrench column is `b_i=[u_i; r_i×u_i]`. Position is converted from mm to m. Thrust `t_i` is in N, unit vectors are dimensionless, first three matrix rows are dimensionless, last three rows have units m, so `B t` produces N and N·m. Propeller reaction torque is omitted [A]; using mixed CW/CCW propellers reduces but does not automatically cancel it under arbitrary commands.

At θ = 45° [A], `c=s=0.70710678` [D], horizontal yaw coefficient `a=x s+y c=0.200×0.70710678+0.160×0.70710678=0.25455844 m` [D], and `b=0.110 m` [A]. Rows below are `(Fx,Fy,Fz_down,Mx,My,Mz)`:

```text
B6 = [ c    c    c    c    0    0
       s   -s   -s    s    0    0
       0    0    0    0   -1   -1
       0    0    0    0    b   -b
       0    0    0    0    0    0
       a   -a    a   -a    0    0 ]

B4 = [ 1    1    0    0
       0    0    0    0
       0    0   -1   -1
       0    0    b   -b
       0    0    0    0
       y   -y    0    0 ],    y=0.160 m
```

The four-layout columns are H_Port, H_Starboard, M5, M6. Moving its horizontal pair to x = −0.200 m creates no pitch moment because their thrust has no transverse or vertical component and their nominal z is zero. It also clears the vertical pair longitudinally; placing them at x = 0 mm, y = ±160 mm beside verticals at y = ±110 mm would overlap their approximate bodies.

`rank(B6)=5`, `rank(B4)=4` [D]. The six-layout horizontal submatrix has rank 3 and the vertical submatrix rank 2. Roll is active because `Mx=b(t5−t6)` while upward heave is `H=t5+t6`; those are independent demands until a thruster saturates. Calling this “six-DOF fully actuated” is wrong, but so is saying roll has no actuator. An intentional controller that commands identical vertical thrust gives four commanded axes; that is a software restriction, not a property of the hardware. Also, **eight motors are not a mathematical minimum for six independent wrench axes**: six suitably oriented motors can have rank 6. This particular planar arrangement cannot.

If you keep only M1/M2 plus the verticals, `Fy=s(t1−t2)` and `Mz=a(t1−t2)`, so `Mz=(a/s)Fy=0.360 m×Fy`. Pure yaw with zero sway is impossible. If you keep only four horizontals, heave is impossible. That is why the four-layout option includes reorientation.

Moments for controller/inertia design must ultimately be about CG, not the geometric centre. Convert with `τ_CG=τ_O−r_CG×F`. For example, a 20 mm [A] vertical CG offset combined with 100 N [A] surge gives a 2.0 N·m [D] pitch disturbance. A zero row in the geometric-origin matrix does not mean the moving vehicle can never pitch; it means it has no independent pitch wrench control.

### 4.2 Force limits: the correction to your numbers

First reproduce the prompt on its own terms: forward limit `F=44 N` [A], reverse magnitude `R=0.78×44=34.32 N` [D from A]. These are static bollard assumptions, not measured installed-vehicle forces. Each motor obeys `−R≤t_i≤F`. “Pure” below constrains every other **actuator** wrench component to zero; hydrostatic preload is treated separately.

| Axis | Prompt claim | Correct pure-axis result, with arithmetic [D] |
|---|---|---|
| Surge forward / aft | 125 N | `4Fc = 4×44×0.707107 = 124.45 N`; reverse `4Rc = 97.07 N` |
| Sway either way | 125 N | Two positive/two negative motors, zero surge/yaw requires reverse-limited balance: `4Rs = 4×34.32×0.707107 = 97.07 N` |
| Heave up / down | 88 N / ~69 N | `2F = 88.00 N`; `2R = 68.64 N` before buoyancy/drag |
| Yaw either way | ~45 N·m | `4Ra = 4×34.32×0.254558 = 34.95 N·m` |
| Roll either way at zero heave | ~9.7 N·m | `2bR = 2×0.110×34.32 = 7.55 N·m` |
| Pitch | 0 N·m | Zero independent actuator row for this geometry |

The quoted yaw calculation `4×44×0.255=44.88 N·m` assumes all four motors can supply 44 N in whichever sign yaw needs. They cannot under the stated reverse assumption. If other-axis coupling is allowed, max sway projection is `2(F+R)s=110.76 N` and max yaw projection is `2(F+R)a=39.87 N·m`, each accompanied here by `2(F−R)c=13.69 N` surge. The roll projection `b(F+R)=8.62 N·m` comes with `F−R=9.68 N` upward heave. These are not stationary pure-axis limits. The included linear programmes explicitly constrain the other axes and reproduce the closed-form values.

For the four-layout option [D], surge is `2F=88.00 N` / `2R=68.64 N`, sway 0 N, heave 88.00/68.64 N, roll 7.55 N·m, pitch 0 N·m, and pure yaw `2yR=2×0.160×34.32=10.98 N·m`. The yaw ratio is `4Ra/(2yR)=2a/y=3.182`, independent of the common thrust bound but dependent on geometry. Older onboarding examples used y = 0.180 m and symmetric 5 kgf thrust, so their 52.7/17.7 N·m numbers cannot be mixed with the current coordinates or asymmetric bounds.

Current published 16 V endpoints are 5.25 kgf forward and 4.1 kgf reverse [M], converted using exactly 9.80665 N/kgf to `F=51.4849 N`, `R=40.2073 N` [D]. The [Blue Robotics technical reference](https://bluerobotics.com/learn/technical-reference/) states the supply voltage and ratings. Repeating the same pure-axis formulas gives:

| Case | Six surge forward / aft | Six sway | Six yaw | Heave up / down | Pure roll | Four pure yaw |
|---|---:|---:|---:|---:|---:|---:|
| 16 V published endpoints [D from M] | 145.62 / 113.72 N | 113.72 N | 40.94 N·m | 102.97 / 80.41 N | 8.85 N·m | 12.87 N·m |
| 14.8 V raw-data interpolation [D] | 133.48 / 103.68 N | 103.68 N | 37.32 N·m | 94.39 / 73.31 N | 8.06 N·m | 11.73 N·m |

The second row uses the downloaded 2019 test spreadsheet: `q(14.8)=q(14)+0.4[q(16)−q(14)]` at equal PWM. Forward force is `44.36356+0.4(51.43623−44.36356)=47.1926 N`; reverse magnitude is `34.48852+0.4(39.90793−34.48852)=36.6563 N`. Interpolation is an estimate between measured curves, not a new manufacturer guarantee. The spreadsheet's full-throttle samples differ slightly from the rounded product-page specification. All output force/current values remain voltage-dependent.

You cannot simultaneously demand each row's maximum: the same motors supply surge, sway and yaw; verticals share heave and roll. A suitable force allocator uses constrained optimization or scales a desired wrench until every signed motor bound and total current constraint is met. A raw pseudoinverse followed by independent clipping generally changes direction and introduces coupling. The stock ArduSub mixer is suitable for V1 after testing, but its joystick percentages are not calibrated Newton commands.

### 4.3 Angle, envelope and mounting physics

For x = 0.200 m and y = 0.160 m [A], `a(θ)=x sinθ+y cosθ`. At 45° it is 0.25456 m; at 30° it is `0.200×0.5+0.160×0.866025=0.23856 m` [D]. With the prompt force bounds, 30° gives forward surge `4×44×0.866025=152.42 N`, pure sway `4×34.32×0.5=68.64 N`, pure yaw `4×34.32×0.238564=32.75 N·m`. Relative to 45°, that is 22.5% more forward projection, 29.3% less pure sway and 6.3% less pure yaw [D]. Reverse asymmetry means 45° equalizes geometric surge/sway coefficients, not maximum forward and sideways force.

The strongest argument against 45° is a mission dominated by forward transit with little need to translate sideways. It spends electrical effort creating lateral components that cancel in surge, and may put wakes into the frame. Retain 45° because a pilot inspecting an object benefits from lateral positioning while holding heading and because its symmetric geometry matches the stock mixer assumptions; revisit after a mock inspection task or flow test shows no useful sway demand. Stock firmware alone is not a physics argument. Maximum yaw arm alone would occur at `tanθ=x/y`, or about 51.34° [D], demonstrating that 45° is a compromise rather than a universal optimum.

The current T200 external approximation uses length L = 113 mm and duct diameter D = 100 mm [M]. Its axis-aligned span at 45° is `L cos45° + D sin45° = 150.61 mm` [D]. Therefore `L_vehicle≈2×200+150.61=550.61 mm`, `W_vehicle≈2×160+150.61=470.61 mm`. Brackets/cables can enlarge this, and the native R1 model is a different revision. Confirm against the real bounding shape; a point-coordinate drawing cannot establish vehicle size.

For an assumed tube OD = 110 mm, vertical-body clearance is `110−110/2−100/2=5 mm` [D] before any bracket, tolerance or cable. A provisional 10 mm [A] body-clearance target would require `VERT_Y≥55+50+10=115 mm`. Increasing `VERT_Y` alone is not a complete solution: it changes plate openings, roll arm and side-panel interference. Preserve 110 mm in the requested macro so its output can be compared to the prompt; Hull should evaluate 115–130 mm [A] or a revised tube/frame arrangement before freezing.

Flow clearance has **no verified universal minimum** in the reviewed manufacturer material. Reserve an initial cylindrical flow corridor of diameter 120 mm, extending 100 mm beyond **each** duct end [A: 1.2D diameter and 1D end clearance], and test proximity effects by increasing separation. This is a packaging/testing rule, not a certified hydrodynamic spacing. Reverse operation swaps inlet and discharge. An unobstructed axis is insufficient if the duct disk or expanding wake is obstructed.

With outer frame height 260 mm and plate thickness 6.35 mm [A], inner faces are at ±123.65 mm. Vertical duct ends are at ±56.5 mm [A centred-cylinder approximation], leaving only `123.65−56.5=67.15 mm` [D] to either plate. A solid plate there directly obstructs flow. Make real openings or perimeter rails, evaluate frame stiffness after cutting, and measure installed thrust. Mounting feet and cables must stay outside the high-speed intake region.

Current mounting specifications list four M3×0.5 inserts on 19 mm spacing and 6 mm maximum hole depth [M]; a later M6 mounting option was added after the original R1 model. Do not transfer that later feature to the supplied R1 part. Use the actual revision's [T200 drawing/specifications](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/) and measured mounting-face datum to place the pattern; candidate square offsets are (±9.5,±9.5) mm [D] only after confirming pattern geometry. The body centre is not the bolt-plane origin. Select screw length from `grip stack + approved thread engagement`, allowing for washers and tolerances; do not bottom a screw in a plastic-backed insert.

As a provisional bracket load case use 60 N in either direction [A, rounded above the approximately 54.46 N interpolated forward value at 16.8 V], with 120 N static proof load [A: factor 2] applied through the actual force line. A 50 mm [A] offset gives `60×0.050=3.0 N·m` operating bracket moment and 6.0 N·m proof moment [D]. Handling and tether loads are separate cases. Do not apply a structural proof load through the real propeller or exceed supplier insert load guidance without a fixture-specific review.

For equal material/span/width, bending stiffness scales as `EI∝t³`; increasing plate thickness from 6.35 to 12 mm gives `(12/6.35)³=6.75` times stiffness and `12/6.35=1.89` times plate mass [D]. Doublers improve local bending only where they are attached well enough to transfer shear; they do not automatically make a flexible entire plate stiff. A cantilever example [A] with `E=0.8 GPa`, width 40 mm, thickness 6.35 mm, free length 40 mm and load 60 N gives `I=bt³/12=8.54×10⁻¹⁰ m⁴`, `δ=FL³/(3EI)=1.87 mm`, `σ=6FL/(bt²)=8.93 MPa` [D]. This is not an allowable stress or a model of the real bracket; it shows why geometry, creep and screw bearing need checking before endorsing the thin sheet.

### 4.4 Power, runtime, ESCs and protection

The downloaded [manufacturer spreadsheet](https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx) was tested using one 2019 T200 and Basic ESC R3, with voltage sensed at the ESC; these are **bollard** measurements with a particular cable/ESC configuration. Its notes are extracted in `calculations/manufacturer_test_notes.txt`. PWM is a signal width in μs, not a percentage of thrust.

| PWM (μs) | 14.8 V force (N) | 14.8 V current (A) | Provenance |
|---:|---:|---:|---|
| 1100 | −36.656 | 22.143 | [D] voltage interpolation |
| 1200 | −24.447 | 11.132 | [D] |
| 1300 | −12.927 | 4.100 | [D] |
| 1400 | −4.235 | 0.640 | [D] |
| 1500 | 0.000 | 0.000 | [D] curve value; excludes avionics/other idle draw |
| 1600 | +5.302 | 0.740 | [D] |
| 1700 | +16.280 | 4.172 | [D] |
| 1800 | +31.031 | 11.132 | [D] |
| 1900 | +47.193 | 21.746 | [D] |

All six motors can draw current together, even if no single translational axis is commanded. Use `I_total=ΣI_i(PWM_i,V_ESC)+P_aux/V_bus`. Let avionics, camera, tether electronics and regulator losses total 15 W [A], replacing the older unverified 11 W. At 14.8 V, the maximum sampled individual draw gives `6×22.143+15/14.8=133.87 A` [D]. At 16.8 V, interpolation between 16 V and 18 V gives `I_max=25.865 A` and `6×25.865+15/16.8=156.08 A` [D]. Four motors give 89.59 A and 104.35 A, respectively [D]. The prompt's 96/144/192 A values are simply `N×24 A` at roughly 16 V, excluding auxiliary loads and variations; they are neither average draw nor an installed-system safe limit.

The [Basic ESC](https://bluerobotics.com/store/thrusters/speed-controllers/besc30-r3/) is bidirectional with a published 30 A continuous limit dependent on cooling and a 7–26 V input range [M]. That is compatible with a T200 on four cells subject to cooling and configuration. It does not make unrestricted 20 V operation at the T200's approximately 32 A draw an acceptable continuous operating point. The ESC's heat spreader needs a conductive path to a sink; burying it in insulating adhesive defeats that path. Neutral is 1500 μs, with a stated ±25 μs deadband [M]. Power the command source separately as required; the Basic ESC servo lead is not a 5 V battery eliminator output.

For first integration, propose **all-motor endpoints** `MOT_PWM_MIN=1300 μs`, `MOT_PWM_MAX=1700 μs` [A] on normal PWM and a 40 A measured-current target [A]. The [Sub pilot-control reference](https://www.ardupilot.ardupilot.org/sub/docs/pilot-control.html) explicitly describes output-range limiting and `MOT_BAT_CURR_MAX` feedback. At 16.8 V, the maximum current across the sampled 1300–1700 μs interval is 4.636 A [D]; adding a 25% motor-data allowance gives `6×4.636×1.25+15/16.8=35.66 A` [D]. This is a sensible initial envelope beneath a 40 A target, not proof of safe current under a stalled/obstructed propeller.

At those endpoints and 14.8 V, `F=16.280 N`, `R=12.927 N` [D]. Six-layout pure surge forward is 46.05 N, sway 36.56 N, yaw 13.16 N·m, heave up/down 32.56/25.85 N and roll 2.84 N·m [D from the same formulas]. Four-layout yaw is 4.14 N·m. These are the relevant first-trial force limits, rather than the unrestricted headline numbers. Stabilization can demand full allowed output even with a low joystick gain; **joystick gain is not a protection limit**. Verify endpoints with an oscilloscope or logged actual output and simultaneous roll/depth/yaw demands in every enabled mode, including motor-test and fault behaviours. Keep the ESC's own accepted PWM range unchanged; the flight controller intentionally uses a subset.

For an example 18 Ah, 14.8 V pack [M], published limits are 60 A continuous and 132 A for 10 s, with 266.4 Wh nominal energy. Unrestricted six-motor demand exceeds even that burst rating at high voltage. Runtime follows `C_req=I_avg×t/f_usable`, with `t=0.75 h` and `f_usable=0.8` [A]. At 15 A average, `C_req=15×0.75/0.8=14.06 Ah`, or `14.06×14.8=208.13 Wh` [D]. At 20 A it becomes 18.75 Ah / 277.50 Wh; at 30 A it is 28.13 Ah / 416.25 Wh. An 18 Ah pack's 45-minute average-current ceiling is `18×0.8/0.75=19.2 A`; at 40 A continuously it lasts `18×0.8/40×60=21.6 min` [D]. Session duration, continuous dive duration and repair-free repeatability are separate requirements.

Fuse sizing belongs to Electrical and depends on the actual DC-rated fuse curve, ambient/holder derating, prospective short-circuit current and every conductor/connector. A **50 A nominal main fuse is a candidate**, derived from `40 A normal-design current / 0.8 continuous-utilization assumption = 50 A` [A/D], only if the actual curve allows intended transients and protects the selected harness and pack. The 0.8 factor is a design assumption, not a universal fuse rule. A fuse does not regulate current to its nameplate value or protect semiconductor temperature. Select a DC interrupt rating above the pack's fault-current capability; protect low-current auxiliary branches separately and assess each ESC branch against its smaller wiring. Place source protection close to the battery so the unfused length is minimized. There is insufficient information to release a fuse part number or harness AWG.

Voltage loss is `ΔV=IR`, heating `P_loss=I²R`. With an illustrative total pack-plus-harness resistance of 0.020 Ω [A], 40 A causes 0.80 V drop and 32 W heating; 144 A causes 2.88 V and 414.72 W [D]. This explains why a nominal four-cell voltage is not the motor voltage under load. Measure voltage at the ESC/power bus during thrust tests and at the regulator under step loads. Pair outgoing/return power conductors and keep magnetic sensors away from high-current loops.

### 4.5 Buoyancy, passive stability and enclosure packing

Preserve the older vehicle document's denominator: positive fraction `ε=(B−W)/B`, where `B=ρgV` and `W=mg`. For m = 13 kg [A], g = 9.80665 m/s² (conversion convention), freshwater ρ = 1000 kg/m³ [A], and ε = 0.02–0.05 [R], `W=127.486 N`, `B=W/(1−ε)=130.088–134.196 N`, net upward force `U=εW/(1−ε)=2.602–6.710 N`, and required displaced volume `V=m/[ρ(1−ε)]=0.013265–0.013684 m³` [D]. If someone instead divides positive buoyancy by weight, the same nominal percentages give 2.550–6.374 N; do not mix the definitions in acceptance sheets.

Each vertical needs only `U/2=1.301–3.355 N` downward to balance buoyancy in ideal still-water hover [D]. The raw curve interpolation predicts roughly 1.2–1.9 A total including the assumed 15 W auxiliaries [D], subject to especially large uncertainty near deadband. The older “six-thruster hover = 130 W” is not derived from a positive-buoyancy requirement: only the vertical pair must run ideally, and tether/attitude corrections may dominate the actual average. Use 15–20 A mission-average scenarios for budgeting until measured; do not promise runtime from ideal hydrostatics.

Roll authority is shared with this down-thrust preload. With upward-positive thrust variables, `t5+t6=−U`; `Mx=b(t5−t6)`. The maximum magnitude becomes `2b min(F+U/2,R−U/2)` [D] while both motors remain within bounds. At the prompt limits and ε = 0.05, `2×0.110×(34.32−6.710/2)≈6.81 N·m`, below the zero-heave 7.55 N·m. At the proposed initial PWM endpoints it is about 2.11 N·m [D]. This is the actuator margin available while actually holding depth.

For a fully submerged vehicle, use CG/CB separation rather than a surface-vessel waterplane metacentric calculation. With vertical CB offset h = 15–30 mm [R] and no horizontal offset, restoring moment about CG is approximately `−B h sinφ`. At φ = 10° [A], the stated B and h ranges give about 0.34–0.70 N·m [D]. It stabilizes roll/pitch, not yaw. A net horizontal CB offset of only 5 mm with h = 20 mm [A] produces an equilibrium trim angle `atan(5/20)=14.0°` [D]; vertical separation alone cannot guarantee a level camera. Build mass and displaced-volume moments: `r_CG=Σm_i r_i/Σm_i`, `r_CB=ΣV_i r_i/ΣV_i`. Foam inside an already sealed tube adds almost no external displaced volume; foam must contribute external submerged displacement.

The proposed 300 mm tube is a packaging hypothesis. With an assumed ID = 101.6 mm, gross internal volume is `π(0.1016²)/4×0.300=0.002432 m³ = 2.432 L` [D], before end-cap intrusion, tray and wiring. The example 18 Ah pack is approximately Ø74.2 × 146 mm [M]. Axially allocating battery 146 mm + Pi/tray region 85 mm [A] + rear connections 40 mm [A] + front camera/service allowance 40 mm [A] requires 311 mm [D], already beyond 300 mm before seal intrusion. Side-by-side packaging might fit some electronics, but only a real sectioned tray model settles it.

The strongest case against one pressure vessel is common-cause flooding and battery heat/fire exposure to every flight-critical component, plus opening the electronics seal for each battery service. The strongest case for one is fewer seals/penetrators, lower initial cost and easier novice integration. Retain it only if tray packing, independent energy isolation, seal serviceability and thermal tests pass; otherwise split the battery into its own rated enclosure. A second vessel adds cost and connections, but reduces routine disturbance of the avionics seals and can place battery mass lower. Do not assume 300 mm will fit simply because every part fits through the opening.

The strongest case against internal ESCs is concentrated heat, hard service access and increased catastrophic-loss consequence on flooding. The case for them is that the Basic ESC is a dry component and the arrangement has a documented reference implementation. External waterproof ESCs or a separate sealed ESC pod are valid alternatives if cooling/space fails; coating an ordinary ESC is not an established pressure/waterproof design.

To quantify heat without inventing efficiency data: assume aggregate ESC loss fraction λ = 0.02–0.04 [A] of motor-input electrical power. At 40 A system current and 14.8 V with 15 W auxiliaries, motor input is `14.8×40−15=577 W`; tube electronics heat is `λ×577+15=26.5–38.1 W` [D], excluding pack ohmic heat. At 144 A motor input and 16 V it becomes `λ×(144×16)+15=61.1–107.2 W`. The older 20–35 W estimate is plausible only at a specified moderate operating point, not unlimited thrust. Internal circulation from a fan can reduce local hot spots, but heat must ultimately conduct to the wetted boundary. A 20 K [A] permitted rise at 35 W requires `Rθ≤20/35=0.57 K/W` [D] for the complete relevant path. Measure hot spots and water temperature with the enclosure sealed. Do not treat a PCB thermal-shutdown temperature as an acceptable battery temperature.

Pool gauge pressure is `p=ρgh`: 29.42 kPa at 3 m and 49.03 kPa at 5 m [D]. Across a 101.6 mm diameter projected end-cap area [A], the latter produces `pπD²/4≈397.5 N` [D]. That load exists even in a pool; a vacuum leak test does not alone establish structural strength, penetrator integrity at depth or the tested assembled configuration. The current supplied CAD cannot establish a pressure rating.

### 4.6 Cost decision and strongest counterarguments

The currently displayed base prices are T200 $230 and Basic ESC $40, with displayed US surcharges $27.60 and $4.80 respectively [M, checked 11 September 2026; configuration, tariffs, tax and shipping must be requoted]. Thus a motor-plus-ESC pair is `230+40=$270` base or `230+27.60+40+4.80=$302.40` including those displayed surcharges [D]. Four/six/eight pairs are $1,080/$1,620/$2,160 base, or $1,209.60/$1,814.40/$2,419.20 with those surcharges [D]. The prompt's $1,060/$1,590/$2,120 implicitly uses $265 per pair; it is not the current quoted complete propulsion subsystem. Sources: [T200](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/) and [Basic ESC](https://bluerobotics.com/store/thrusters/speed-controllers/besc30-r3/).

At a $4,800 available total [A], an assumed 15% contingency leaves `4800/1.15=$4173.91` for planned costs [D]. After six pairs with the displayed surcharges, only `4173.91−1814.40=$2359.51` remains for enclosure, battery/charger, Navigator/Pi, regulator, tether electronics, depth sensor, penetrators, camera, frame, harness/protection, stand, freight and tax [D]. For four pairs the remainder is $2964.31. Whether either fits is an actual itemized-BOM question. Six costs at least another $604.80 for two pairs, before brackets, penetrators, spare propellers and wire. Do not turn “$4,800” into a magic purchase threshold.

The case against six is strong for an inexperienced three-person propulsion group: extra cost, two more actuator/wiring/penetrator integrations, higher possible current and larger packaging. If the defined pool mission can be met by turning before translating, four delivers it with less integration work. The case for six is lateral positioning at a fixed inspection heading and larger planar authority; retain six only when the full integration cost and schedule are covered. In the initial reduced-output configuration, four's ~4.14 N·m pure yaw may still be adequate against modest tether loads; test the mission rather than selling the yaw ratio alone. There is no reason to choose eight for the stated first-dive objective unless independent pitch control becomes a requirement.

### 4.7 Failure modes, quantified where evidence allows

| Failure mechanism | Why it matters here | Design/test response |
|---|---|---|
| Vertical wake into a plate, tube or horizontal wake | Current point layout hides a 5 mm body gap and potentially obstructed flow; installed thrust can be substantially below bollard | Open flow corridors, increase separation in a comparative stand test, record current and force together |
| Tether drag and offset | With ρ=1000 kg/m³, Cd=1.2, diameter 4 mm, immersed crossflow length 10 m, speed 0.5 m/s [A], `F=0.5ρCd d L v²=6 N`; at 0.1 m offset, 0.6 N·m. At 1 m/s those become 24 N and 2.4 N·m [D] | Attach strain relief near the desired load centre; deploy only needed length; avoid snagging and measured torque surprises |
| Vehicle drag / false top-speed promise | With Cd=1.2 and frontal area 0.4×0.26=0.104 m² [A], drag at 0.5 m/s is 15.6 N and at 1 m/s 62.4 N [D] | Initial ~46 N surge allowance cannot justify a 1 m/s promise with this drag assumption; measure tow/drive response, include tether and in-motion thrust loss |
| Saturation makes axes couple | Max surge and yaw share four motors; depth and roll share two; deadband creates near-hover nonlinearity | Test mixed commands, log clipping/current limit, retain headroom and retune at the actual allowed endpoints |
| Battery sag or Pi brownout | Power-step example gives 0.8 V loss at 40 A for 20 mΩ total resistance; Navigator computation shares Pi power | Load-test regulator and current path; monitor voltage and resets; verify last-command/timeout behaviour when computation stops |
| Magnetic heading corruption | A 40 A isolated straight conductor at 50 mm produces `μ0I/(2πr)=160 μT` [D]; real paired routing cancels some field | Keep return paths adjacent, locate compass away from current loops; compare heading while motor current changes |
| “Failsafe” relies on a live computer | Killing the Pi may leave PWM hardware in an implementation-dependent state; a communication timeout only helps if it executes | Verify disarm/output neutral and physical isolation separately; test pilot-link loss and Pi loss while restrained and shallow |
| Positive buoyancy does not defeat entanglement | 2.6–6.7 N reserve cannot guarantee escape from a hooked tether, trapped frame or bottom suction | Recovery line/attachment and tether handling plan; claim ascent only when mechanically free |
| Six identical CCW CAD models | CAD handedness does not ensure correct propeller mix or electrical direction; reaction torque was omitted from B | Record actual CW/CCW propellers and forward-force sign; balance pairs where practical and verify roll/yaw bias |
| Frame creep and mount slip | HDPE stiffness and preload change with time/temperature; doublers may not share load | Measure angle/deflection under load, inspect fasteners after wet tests, provide broad bearing/support |
| Opening the tube between dives | Seal contamination, cable snagging and battery movement can defeat repeatability | Measured service procedure, strain relief, seal inspection and a fixed trim reference; three dives are a session test, not three repaired demonstrations |

The [manufacturer thruster guide](https://bluerobotics.com/learn/thruster-usage-guide/) reinforces submerged operation, correct mounting and material-compatible maintenance. Run loaded thrust tests in water; keep people clear of the propeller and electrically isolate before handling. These controls follow directly from the requested wet stand and pool tests, not from an unrelated checklist.

### 4.8 Bench stand and acceptance test cards

Build a supported pivot arm or guided carriage so the thruster force is reacted through a single calibrated measurement path. For a lever stand choose perpendicular moment arms `l_T=0.200 m`, `l_L=0.100 m` [A]; then `T=F_load l_L/l_T=0.5 F_load` [D]. A 60 N [A] design thrust requires 120 N at the load cell, so use a nominal ≥200 N bidirectional cell [A] with known mounting requirements and overload stops; do not equate a cheap “20 kg” label with validated off-axis load capacity. Avoid an additional support bypassing the load cell. Electrical provides ADC/amplifier, voltage measurement at ESC input and DC current sensing; P2 provides a rigid clamp and guards.

Calibrate the complete force path in both directions with known loads producing approximately 0, 10, 20, 40 and 60 N equivalent thrust [A]; use measured lever arms and `F=mg`. A 0.5 mm error in each of the 100/200 mm arms contributes `sqrt((0.5/100)²+(0.5/200)²)=0.56%` ratio uncertainty [D] before load-cell and alignment errors. Record tare, hysteresis, calibration residual and off-axis sensitivity. Return through neutral for every reversal; do not step from maximum reverse to maximum forward.

Begin submerged tests near neutral, 1500 μs, then 1400/1600 μs, then 1300/1700 μs [A sequence]. Only extend toward 1100/1900 μs when the stand, water volume and power path can support full load. Use at least 3 repeats per point and approximately 5 s settling plus 10 s averaging [A], logging PWM, thrust N, current A, ESC-input voltage V, water/ESC temperature °C and configuration. Keep the motor's duty within verified cooling capability. Start at least 300 mm [A, three duct diameters] from large walls/free surface where feasible; compare against larger separation to quantify recirculation. This is an initial test arrangement, not a manufacturer guarantee. Do not extrapolate a small-bucket full-thrust result to open-water performance.

Full-vehicle progression and acceptance [A tolerances implementing the user mission]:

1. **Before wet power:** independent harness/seal inspection, documented fused supply, tested isolation, working depth/leak/video telemetry, calibrated sensor direction and physically restrained vehicle. Establish the safe test site and recovery procedure. No untested high output is enabled.
2. **Shallow zero-power trial:** measure positive submerged buoyancy and record ballast; verify free rise from a shallow released position, camera attitude and tether effect. Measure CG/CB estimates against trim observations, rather than inferring stability from appearance.
3. **Low-output motor map:** test each motor separately underwater and mark actual force direction; exercise positive surge, sway if available, heave, yaw and roll correction while restrained. A wrong sign is corrected before automatic control is enabled.
4. **Fault/thermal gate:** prove pilot-input timeout, GCS heartbeat timeout, leak indication, low-voltage action and deliberate power removal as distinct events. Measure timeout rather than assuming two seconds. For the configured communication-disarm function propose ≤2 s [A] after loss recognition; document the firmware timer and observed total response. Do not simulate a leak by flooding the live electronics. Run the sealed system at intended duty until temperatures settle or for the full intended session if they do not; stop below the lowest component limit with a documented margin.
5. **Hold trial:** at a measured safe test depth, demonstrate 60 s with depth within ±0.10 m and heading within ±5° [A], after settling and with neutral relevant sticks; log roll/pitch and output saturation. Proposed gentle-step limits are ≤0.20 m overshoot for a 0.25 m depth step and ≤10° overshoot for a 10° yaw step [A], with no sustained oscillation. Adjust these targets explicitly if the actual sensor/mission needs differ.
6. **Mission acceptance:** one pilot completes descent to the approved 3–5 m target, both holds, a controlled transit and ascent; repeat three dives in the same 45-minute session [A allocation, unless a continuous 45-minute dive is required], without repair, leaks or unexplained resets. Preflight/recovery inspections are allowed; a repair, battery fault or loss of control restarts the acceptance sequence after correction. Record whether the same battery served all dives, total elapsed/submerged time, Ah/Wh, minimum voltage and maximum temperatures.

## 5. What I need from you before this is final

These are release inputs, not requests blocking delivery of this package. All calculations/macros above already proceed with named assumptions.

1. Actual SolidWorks release/service pack, native source part origins/force axes/configurations, and measured T200 mounting-face/cable datums. The supplied macro cannot certify these without a native run.
2. Confirmed available funds, owned versus proposed hardware, current complete quotes and procurement lead times. A CAD file is not evidence that its hardware has been purchased.
3. Exact enclosure OD/ID, usable length, end-cap revision, tray layout, battery model, connector/wire selections and available thermal path. These settle packing, protection and serviceability.
4. Actual mass/volume/location budget; confirm buoyancy percentage is relative to displaced weight as the older requirements state, and state acceptable trim/hold tolerances if the proposed test targets differ from faculty expectations.
5. Pool operating depth/access date, recovery/test supervision arrangements, official PDR date and available work hours for the three propulsion members.
6. Exact BlueOS/ArduSub/operator-app versions, depth sensor and telemetry/tether hardware, intended firmware motor mapping and enabled failsafe actions.
7. Whether 45 minutes means one continuous dive or three dives plus surface intervals; required speed/current/tether deployment length and any V1 payload mass. These decide energy capacity and whether four motors are sufficient.

## Verification and package contents

`verify_engineering.py` ran successfully on the local Python 3.14 environment with NumPy, SciPy, OpenPyXL and Matplotlib. It independently checks ranks, bounded pure-axis wrench solutions against closed-form formulas, a stock-mixer mapping, and 18 rigid transforms including nonzero source datum offsets. It checks macro parameter consistency and all 16 transform-array assignments; it does **not** compile VBA or run SolidWorks. Actual body interference, native force-axis calibration, runtime API compatibility and physical tests remain unverified. No tests have been fabricated.

Useful files: [decision memo](Decision_Memo.md), [Hull interface](Hull_Interface_v1.md), [Electrical budget](Electrical_Budget_v1.md), [macro](ARGUS_Propulsion_Layout.bas), [reproducible calculation script](verify_engineering.py), [computed results](calculations/results.json), [signed current/thrust table](calculations/thrust_current.csv), [top-view layout](calculations/layout_top_view.png), [performance plot](calculations/thrust_current.png), and [source register](Sources.md).

To reproduce numerical outputs from the project root:

```powershell
python -m pip install numpy scipy openpyxl matplotlib
python Planning\Propulsion_Kickoff_2026-09-11\verify_engineering.py
```

The installed environment already contained these packages; the install command is for another machine. Re-running updates generated files in `calculations/` only. The `.bas` is imported through SolidWorks VBA, not run with Python.
