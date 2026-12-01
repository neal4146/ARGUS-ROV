# Sources and verification boundaries

Reviewed 11 September 2026. Public pages are live references, not frozen evidence of the delivered hardware revision. Local downloads are recorded by SHA-256 in `calculations/results.json`.

| Source | Used for |
|---|---|
| [T200 product, specifications and drawings](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/) | Current voltage/thrust ratings, external envelope, mounting details, revision changes and displayed pricing |
| [Blue Robotics technical reference](https://bluerobotics.com/learn/technical-reference/) | Cross-check of voltage-dependent T200 endpoint ratings |
| [T200 raw test spreadsheet, September 2019](https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx) | Signed force/current/PWM/voltage data and test-method notes. Downloaded to evidence; 14.8/16.8 V numbers are interpolations |
| [Thruster user guide](https://bluerobotics.com/learn/thruster-usage-guide/) | Mounting, propellers, submerged operation and material compatibility |
| [Basic ESC](https://bluerobotics.com/store/thrusters/speed-controllers/besc30-r3/) | Cooling-dependent current rating, neutral/PWM interface and displayed price |
| [18 Ah four-cell battery](https://bluerobotics.com/store/comm-control-power/powersupplies-batteries/battery-li-4s-18ah-r3/) | Example pack voltage, capacity, continuous/burst current and physical size; not a selected/owned pack |
| [Navigator](https://bluerobotics.com/store/comm-control-power/control/navigator/) and [BlueROV2 architecture](https://bluerobotics.com/store/rov/bluerov2/) | Navigator/Pi/BlueOS control architecture; Pi is flight-critical in this configuration |
| [ArduSub frame configurations](https://ardupilot.ardupilot.org/sub/docs/sub-frames.html) | Vectored active axes including roll; SimpleROV-4 and orientation considerations |
| [ArduSub 4.5.0 parameter reference](https://ardupilot.org/sub/docs/parameters-Sub-stable-V4.5.0.html) | FRAME_CONFIG values. This is a documentation baseline, not a claim this exact release is installed or latest |
| [ArduSub pilot control](https://ardupilot.org/sub/docs/pilot-control.html) and [alternate current documentation host](https://www.ardupilot.ardupilot.org/sub/docs/pilot-control.html) | Mode behaviours, input versus output limiting, PWM endpoints and current feedback |
| [AP_Motors6DOF.cpp](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Motors/AP_Motors6DOF.cpp) | Source mixer coefficients and current-limiting structure; downloaded master snapshot retained. Verify the installed release separately |
| [SITL use](https://ardupilot.org/dev/docs/using-sitl-for-ardupilot-testing.html) | Simulator startup and matching physics-frame selection |
| [Sub tuning](https://ardupilot.org/sub/docs/manual-tuning.html) | Rate/attitude/depth controller families and staged tuning |
| [AddComponent5](https://help.solidworks.com/2023/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IAssemblyDoc~AddComponent5.html) | Source preloading and explicit component insertion/configuration |
| [MathTransform ArrayData](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IMathTransform~ArrayData.html) | Flat 16-double transform layout |
| [Transform2](https://help.solidworks.com/2019/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IComponent2~Transform2.html) | Component pose relative to assembly |
| [FixComponent](https://help.solidworks.com/2019/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAssemblyDoc~FixComponent.html) and [UnfixComponent](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.iassemblydoc~unfixcomponent.html) | Float first auto-fixed component, then fix each after placement |
| [NewAssembly obsolete API](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISldWorks~NewAssembly.html) | Reason to use NewDocument rather than obsolete helper |

Local primary context: `Planning/GPT_Prompt_Propulsion_Kickoff.md` and `Planning/GPT_Prompt_Addendum_SolidWorks_Macro.md`, plus the April final report, vehicle description, V1 development plan, design defence, onboarding plan, SAAB notes and procurement workbooks. The addendum controls the CAD deliverable; latest direct user instructions control the current subteam scope and requested autonomous work. Historical kickoff advice to delay CAD did not block this explicitly requested CAD task.

Limitations: no native SolidWorks run was possible in the detected environment, no binary geometry inspection established source datums, no hardware was energized or purchased, no material/fuse/current/thermal certification was performed, and no message was sent to another person. Numerical tests validate a stated mathematical model. Native part revision, actual hardware, packing, water flow, fault behaviour and measured mission performance must close the release gates.
