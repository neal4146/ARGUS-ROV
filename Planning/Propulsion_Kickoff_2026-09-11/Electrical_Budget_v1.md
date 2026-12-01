# ARGUS propulsion → Electrical budget

ICD-PROP-EE-001 · Revision 1 · 11 September 2026 · P3 owns performance data; Electrical lead owns pack, protection, harness and test instrumentation. **Design basis, not a released fuse or wiring selection.**

Sources: [T200 measured spreadsheet](https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx), [Basic ESC](https://bluerobotics.com/store/thrusters/speed-controllers/besc30-r3/), [example 18 Ah battery](https://bluerobotics.com/store/comm-control-power/powersupplies-batteries/battery-li-4s-18ah-r3/). Recheck actual delivered revisions. Full signed data are in `calculations/thrust_current.csv`; raw source is retained under `evidence/`.

## Loads and operating limits

Four-cell architecture: nominal 14.8 V, full-charge 16.8 V [ASSUMED selected chemistry/architecture]; avoid using nominal voltage as a maximum-current condition. Auxiliary budget 15 W including conversion losses [ASSUMED]. `I_total=ΣI_motor/ESC +15 W/V_bus` [DERIVED].

| Supply | Peak single thruster/ESC | Four motors + auxiliaries | Six motors + auxiliaries | Provenance |
|---|---:|---:|---:|---|
| 12 V | 17.080 A | 69.57 A | 103.73 A | Manufacturer samples; totals DERIVED |
| 14.8 V | 22.143 A | 89.59 A | 133.87 A | DERIVED interpolation 14→16 V |
| 16 V | 24.300 A | 98.14 A | 146.74 A | Manufacturer samples; totals DERIVED |
| 16.8 V | 25.865 A | 104.35 A | 156.08 A | DERIVED interpolation 16→18 V |

Interpolation at fixed PWM: `q(V)=q(Vlow)+(V−Vlow)/(Vhigh−Vlow)×[q(Vhigh)−q(Vlow)]`. These are unrestricted open-water bollard demands; stall/fault current is not characterized by this table.

**Initial commissioning proposal [ASSUMED]:** normal PWM output 1300–1700 μs with neutral at 1500 μs; verified total-current target 40 A. Apply limits at motor outputs, not only joystick gain. At 16.8 V, max sampled current in this interval is 4.636 A/motor; allowing 25% motor-data uncertainty gives `6×4.636×1.25+15/16.8=35.66 A` [DERIVED]. Verify measured simultaneous commands and faults in all enabled modes before relying on it. [ArduSub output/current limiting](https://www.ardupilot.ardupilot.org/sub/docs/pilot-control.html) documents `MOT_PWM_MIN/MAX` and current-feedback limiting; the actual firmware and current sensor determine behaviour. Never disable protection to reproduce an unrestricted table value.

## Thrust/current samples at 14.8 V

All values below **DERIVED** by voltage interpolation of manufacturer samples, force signed on the declared positive vehicle axis. PWM is μs.

| PWM | Force (N) | DC current (A) |
|---:|---:|---:|
| 1100 | −36.656 | 22.143 |
| 1300 | −12.927 | 4.100 |
| 1400 | −4.235 | 0.640 |
| 1500 | 0.000 | 0.000 |
| 1600 | 5.302 | 0.740 |
| 1700 | 16.280 | 4.172 |
| 1900 | 47.193 | 21.746 |

## Capacity, protection and heat

45-minute requirement is provisionally a session including three dives [ASSUMED]. With 20% capacity reserve, `C_req=I_avg×0.75 h/0.8`; 15 A requires 14.06 Ah, 20 A requires 18.75 Ah, 30 A requires 28.13 Ah [DERIVED]. At 14.8 V these are 208.13/277.50/416.25 Wh. An 18 Ah pack allows at most `18×0.8/0.75=19.2 A` average for 45 minutes, or 21.6 minutes at continuous 40 A. Use logged duty, not motor-count times peak current, for runtime.

The example battery's **MANUFACTURER DATA** are 60 A continuous / 132 A for 10 s. It cannot power unrestricted six-thruster peaks within those ratings. The Basic ESC's 30 A continuous rating depends on cooling; one ESC per motor, correct grounding and independently powered command source are required. Its servo connector does not supply a BEC rail.

A 50 A main fuse is a **candidate**, derived from 40 A intended normal current / 0.8 assumed utilization. Select its actual time-current curve, ambient/holder derating, DC interrupt rating and pack fault current; verify every conductor, joint and connector and protect auxiliary branches independently. No AWG or fuse part number is released. Put source protection near the battery; allow no unprotected lead to become the fault element. Electronic current limits do not replace fault protection or an independent stop/isolation path.

At 40 A system current, 14.8 V and 15 W auxiliaries, motor input is 577 W. Assuming 2–4% ESC loss gives `15+0.02…0.04×577=26.5…38.1 W` heat inside the tube [DERIVED from ASSUMED loss], before battery heating. For total pack/harness resistance 20 mΩ [ASSUMED], `ΔV=40×0.020=0.80 V` and `I²R=32 W` [DERIVED]. Measure voltage at the ESC bus, regulator stability, individual cell/pack limits and actual hot spots. Navigator depends on Pi power for flight control.

## Acceptance to return to Propulsion

Electrical supplies an itemized load/parts sheet; exact pack and conductor/connector/fuse choices; servo-to-physical-motor map; PWM protocol/endpoints and measured limits; calibrated voltage/current telemetry; temperature limits for the selected parts; neutral/disarm/Pi-loss/pilot-loss behaviour; and a representative sealed-enclosure duty-cycle test with minimum voltage, maximum temperatures and Ah/Wh consumed. Propulsion supplies the motor curve and accepts resulting force limits; Hull accepts tray, thermal path, penetrators, strain relief and battery service access. None of these physical checks has been performed by this package.
