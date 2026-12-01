# ARGUS propulsion decision memo

Revision 1 · 11 September 2026 · Owner: propulsion lead · Internal decision due W5 (21–27 September, assumed semester calendar).

**Decision:** retain six vectored T200s as the preferred inspection layout, conditional on the complete procurement and integration budget. The credible fallback is two parallel aft horizontal thrusters plus two verticals. Four can meet the stated pool dive/depth/heading mission; six adds sideways translation at fixed heading and greater planar authority. Neither option is authorized for manufacture by this memo.

| Item | Six | Four |
|---|---|---|
| Geometry [ASSUMED] | Horizontals at (±200, ±160, 0) mm with prompt force vectors at 45°; verticals at (0, ±110, 0) mm up | Horizontals at (−200, ±160, 0) mm forward; same verticals |
| Independent axes [DERIVED] | Surge, sway, heave, roll, yaw; rank 5 | Surge, heave, roll, yaw; rank 4 |
| Pure forward surge [DERIVED] | 124.45 N | 88.00 N |
| Pure sway [DERIVED] | 97.07 N | 0 N |
| Pure yaw [DERIVED] | 34.95 N·m | 10.98 N·m |
| Heave up / down [DERIVED] | 88.00 / 68.64 N | 88.00 / 68.64 N |
| Pure roll, zero heave [DERIVED] | 7.55 N·m | 7.55 N·m |
| Base thruster-plus-ESC cost [DERIVED] | 6 × ($230 + $40) = $1,620 | 4 × ($230 + $40) = $1,080 |
| Including displayed US surcharges [DERIVED] | 6 × $302.40 = $1,814.40 | 4 × $302.40 = $1,209.60 |

Force comparison deliberately preserves the prompt's **ASSUMED** forward 44 N and reverse `0.78 × 44 = 34.32 N`, at zero other actuator wrench and before current limits, wake losses and buoyancy preload. A 14.8 V interpolation of manufacturer data instead gives 47.19 N / 36.66 N per motor. The complete calculations and real first-trial output limits are in [the report](ARGUS_Propulsion_Review.md).

Geometry arithmetic: `c=s=cos45°=0.707107`; yaw arm `a=0.200s+0.160c=0.254558 m`. Six surge is `4×44c`, sway `4×34.32s`, yaw `4×34.32a`; four yaw is `2×0.160×34.32`. Roll is `2×0.110×34.32` for either vehicle. Reverse-limited pure-axis balancing is why the original sway/yaw claims are too high. The six/four yaw ratio `2a/0.160=3.182` is geometry-specific, not a universal thruster-count rule.

**Gate for six:** funded, itemized complete BOM plus contingency; verified battery/harness/current limit; clear tube and flow paths; actual SolidWorks source datums and bracket geometry; named controls/test ownership. A $4,800 balance alone does not pass the gate. With an assumed 15% contingency and the displayed surcharges, six leaves `4800/1.15−1814.40=$2359.51` for everything else before resolving tax/freight. Requote the [T200](https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/) and [ESC](https://bluerobotics.com/store/thrusters/speed-controllers/besc30-r3/) and all remaining items.

**Gate for four:** same safety/packing/funding requirements, plus explicit acceptance that inspection translation requires turning first. Reorient aft M3/M4 to +x; do not simply delete two diagonal motors. Preserve future bracket positions only after a real interface check; the alternate orientation may need a different bracket or hole pattern.

**Reject at review:** “six motors means four controlled axes”; “eight motors are a mathematical minimum for six-axis control”; “all-axis full thrust is a valid battery operating point”; “Pi failure only loses video with Navigator”; and “the assembly fits 460 × 400 mm.” The supporting report documents each correction.

**Immediate assignments:** P1 owns the decision and controls configuration, P2 the Hull interface and stand structure, P3 the power-data budget and instrumentation. Electrical selects protection; Hull releases structural drawings. Test roles are standing assignments within these teams, not new subteams. Physical acceptance and the actual funding decision remain open.
