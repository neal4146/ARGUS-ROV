# ARGUS V1 starter assembly (no frame)

Open `solidworks/ARGUS_V1_Start.SLDASM` in SolidWorks 2025. Everything is fixed in place, so design the frame around it.

## What is inside

| Folder in the tree | What it holds | Colour |
|---|---|---|
| Components | T1 to T6 thrusters (PDR motor-map names), the 4 in electronics tube, the 3 in battery tube, two foam blocks and two ballast bars | dark, light blue, yellow, grey |
| Markers | Where the frame must attach: MOUNT_T1 to T6 (the real M6 + 4 x M3 bolt pattern, plus a thin rod on each thrust axis), CLAMPZONE_E4/E3 (clamp the tubes anywhere in this band), MOUNT_FoamBolts, ORIGIN | teal |
| KeepOut | Space the frame must stay out of: WASH_T1 to T6 (prop wash), SLIDEOUT_E4/E3 (tube removal path), REARSERVICE_E4/E3 (cable glands and fingers), CAMERA_View | see-through red |

The origin is the same as Rev B, so the PDR and the hydrostatics template still match. X points forward (the longest origin rod), Y points up and Z points to starboard (the shortest rod).

**Corner thrusters T1 to T4 use slotted mounts** (team decision, Nov 20). The bolt slots let each thruster sit anywhere from Y 132.7 up to Y 152.7, so you set its height in the pool by watching the pitch. The thrusters are shown at the bottom of the slot. Their MOUNT markers show the slots, and their WASH zones are stretched 20 mm upward to cover the whole range. The frame part a corner thruster bolts to must be solid over the whole teal pad (44 wide × 64 tall), with no windows cut into it.

Every position is listed in `ARGUS_V1_Start_Coordinates.csv`. `ARGUS_V1_Start.step` is the same model as a neutral file, for anyone not on SolidWorks 2025.

## How to use it

1. Open the assembly and **Save As** a new name in your own folder (Save As copies the referenced files too). Keep this folder clean as the reference.
2. Insert > Component > **New Part**. Pick a plane or a face (for example a MOUNT disc) and start sketching. The new part is created in place.
3. Bring the marker edges into your sketch with **Convert Entities**. Join the mount points with straps about 25 mm wide, then round the corners.
4. Cut holes with **Hole Wizard**, not plain circles.
5. As you go, run Evaluate > **Interference Detection** between your frame parts and the KeepOut parts. The result should be zero.
6. Before you send anything out to cut, delete or hide the Markers and KeepOut folders in your copy.

Built by `v1/cad/build_start_assembly.py`. The vendor T200 and enclosure models come from Blue Robotics.
