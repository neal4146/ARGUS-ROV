# Propulsion

Six Blue Robotics T200 thrusters in ArduSub's **Vectored** frame. Owner: Propulsion subteam (Neal Mehta, lead; Andrew Krugh; Ryan Capri).

Full write-up: [Propulsion PDR section 6.0–6.9 (PDF, 34 pages)](../Deliverables/ARGUS_V1_PDR_Propulsion_Section6.pdf). Earlier groundwork: [Propulsion kickoff package](../Planning/Propulsion_Kickoff_2026-09-11/).

[← back to README](../README.md)

---

## Why the T200

| Reason | Detail |
|---|---|
| Depth rating | Tested to 300 m. V1 goes to 5 m, V2 to ~76 m |
| Software | Native ArduSub / BlueOS support (the BlueROV2 uses the same thruster and layout) |
| Fit | Bolts flat to a 12.7 mm HDPE panel: 4 × M3 on a Ø19 mm circle, mounting face 49.0 mm from the thrust axis |
| Power | Runs directly on the planned 4S (14.8 V) battery |
| Carries forward | Moves unchanged to V2 and V3 |
| Trade study | Highest score (4.40 / 5) and the lowest known total price with ESC |

**Price (Nov 20 2026):** T200 $240 + $28.80 tariff, Basic ESC $44 + $5.28 tariff → **$318.08 per thruster, $1,908 for six.** The T200 was on backorder.

## Six vs four

From the [Sep 11 decision memo](../Planning/Propulsion_Kickoff_2026-09-11/Decision_Memo.md):

| | Six (vectored) | Four (2 aft + 2 vertical) |
|---|---|---|
| Controlled axes | Surge, sway, heave, roll, yaw (5) | Surge, heave, roll, yaw (4) |
| Sideways translation at fixed heading | Yes | No: must turn first |
| Yaw authority | ~3× the four-thruster layout | Lower |
| Thruster + ESC cost | $1,908 | $1,272 |

Six is the preferred layout. The four-thruster fallback was never laid out on the Rev A+ frame: forward-facing thrusters on the rear corners hit the side panels, so it would need its own "Rev A-4" layout.

## Layout and motor map

![Thruster layout, top view](../Planning/Propulsion_Kickoff_2026-09-11/calculations/layout_top_view.png)

Four horizontal thrusters sit on the 45° corner panels and give surge, sway and yaw. All four noses point forward: the front pair toe in, the rear pair toe out, so the four axes form an X seen from above, each 236.4 mm from the vehicle centre (the yaw lever arm). Two vertical thrusters sit on the side panels, **nose down**, so their stronger forward thrust is the one pushing down against buoyancy for the whole dive.

| ArduSub motor | Position | Mount point X, Y, Z (mm) | Nose direction | Prop | `MOT_n_DIRECTION` (expected) |
|---|---|---|---|---|---|
| T1 | Front starboard corner | 160, 132.7, 105 | 0.707, 0, −0.707 | CCW | −1 |
| T2 | Front port corner | 160, 132.7, −105 | 0.707, 0, 0.707 | CCW | −1 |
| T3 | Rear starboard corner | −160, 132.7, 105 | 0.707, 0, 0.707 | CW | +1 |
| T4 | Rear port corner | −160, 132.7, −105 | 0.707, 0, −0.707 | CW | +1 |
| T5 | Starboard vertical | 0, 150, 130 | 0, −1, 0 | CCW | — |
| T6 | Port vertical | 0, 150, −130 | 0, −1, 0 | CW | — |

The map was checked against the ArduSub frame diagram and the BlueROV2 assembly guide. ARGUS's front noses face forward (the BlueROV2's face aft), so `MOT_1/2_DIRECTION = −1` is expected; it will be confirmed on the bench. Rev B's CAD labels (M1–M6) use a different order, so all wiring labels use T1–T6.

**Slotted corner mounts (decided Nov 20):** T1–T4 can sit anywhere from Y 132.7 to Y 152.7 mm. The corner-panel pad must stay solid over 44 × 64 mm. See [pitch at cruise](#pitch-at-cruise).

## Thrust

T200 at 14.8 V (interpolated from Blue Robotics' public performance data): **47.2 N forward / 36.7 N reverse** at full throttle, **16.3 / 12.9 N** at the 1300–1700 µs first-dive limit.

![T200 thrust and current vs PWM](../Planning/Propulsion_Kickoff_2026-09-11/calculations/thrust_current.png)

Control authority, reverse-limited, pure axis ([`v1_design_check.py`](../v1/calc/v1_design_check.py)):

| Axis | Full throttle | 1300–1700 µs limit |
|---|---|---|
| Surge forward | 133.5 N | 46.0 N |
| Surge reverse / sway | 103.7 N | 36.6 N |
| Heave down | 94.4 N | 32.6 N |
| Heave up (+ 4.4 N buoyancy) | 73.3 N | 25.9 N |
| Yaw | 34.7 N·m | 12.2 N·m |
| Roll | 13.1 N·m | 4.6 N·m |

## Speed

| Case | Speed |
|---|---|
| V1 pool, at the PWM limit, ideal (Cd 1.0, frontal area 0.098 m²) | **0.97 m/s** (≈ 3× the 0.3 m/s requirement) |
| V1 pool, realistic losses | 0.46–0.84 m/s |
| Cd = 0.8 / 1.2 sensitivity | 1.08 / 0.89 m/s |
| V1 pool, full throttle | 1.65 m/s |

**Final vehicle:** the benchmark target was 1.5 m/s in salt water, which six T200s can't reach. Propulsion proposes **1.0 m/s**:

| Four T200s, salt water | Speed |
|---|---|
| Ideal | 1.43 m/s |
| With the 1.25 safety factor and 0.75 installed-thrust factor | 1.11 m/s ✅ |
| Every loss stacked (+49 % drag, 13 V battery) | ~0.84 m/s ❌ |

So 1.0 m/s is met with standard margins but not in the worst case; 0.8 m/s was offered as the alternative target. The 0.75 installed-thrust factor is an assumption to be measured.

## Pitch at cruise

At steady speed thrust equals drag, so pitch comes from the vertical gap between the drag centre and the thrust line, not from the CG. On Rev B the drag centre (front-silhouette centroid, Y ≈ 146 mm) is 13.3 mm above the thrust line (Y 132.7) because the foam and handle sit on top:

| Speed | Drag | Nose-up pitch |
|---|---|---|
| 0.30 m/s | 4.4 N | 1.1° |
| 0.50 m/s | 12.2 N | 3.0° |
| 0.75 m/s | 27.5 N | 6.8° |
| PWM limit (0.97 m/s) | 46 N | 11.3° |

Tether drag adds about +1° per newton of pull at the rear cap. Pitch has no thruster to correct it, so the **slotted corner mounts** let the thrust line move up to Y ≈ 146 in the pool, which cancels it. Camera clearance stays at 38° (needs > ~32°).

## Power

| Case | Current |
|---|---|
| 6 thrusters at the 1300–1700 µs limit + 15 W electronics | 26 A (28.7 A on a full 16.8 V pack) — 40 A design cap |
| Pool profile average | 8.6 A → about 100 min on the 18 Ah pack with 20 % reserve |
| 45 min endurance | Met at any average up to 19.2 A |
| All six at full throttle | 134 A peak — battery is 60 A continuous, 132 A for 10 s |

The PWM and current limits are mandatory, not optional.

## Verification plan (PDR 6.8)

Eight tests, about $80 in parts, turn every estimate above into a measured number. Tests 1–5 are bench tests; 6–8 are in the pool.

| # | Test | What it proves |
|---|---|---|
| 1 | Bench motor map and direction | Positions, directions and props match the motor map; an unplugged ESC stops its motor within 0.5 s |
| 2 | PWM limit and current | Outputs held to 1300–1700 µs; six thrusters at the limit draw ≤ 35.7 A on a full pack (28.7 A predicted) |
| 3 | Thrust stand (lever arm + luggage scale in a tote) | Real thrust within ±15 % of Blue Robotics data |
| 4 | Reversal brown-out | The supply survives hard thrust reversals |
| 5 | ESC heat soak | The ESCs survive in the sealed tube |
| 6 | **Float and trim, with Hull** | Net buoyancy, trim and BG — **can run this semester with dummy thrusters** |
| 7 | Pool speed and pitch, with slot tuning | Real speed; sets the corner-thruster height |
| 8 | Endurance, failsafe and thruster-out | Endurance on one pack, failsafe behaviour, control with a thruster out |

The PDR section has the exact procedures, pass criteria and the 26-row risk table.
