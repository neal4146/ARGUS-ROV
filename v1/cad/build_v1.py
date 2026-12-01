"""Build the exact ARGUS V1 Rev A stand-in assembly, STEP parts and router DXFs.

Requires Python 3.12 and CadQuery 2.6.1; no additional dependencies.
Run from any directory; outputs always go beside this script in out/.
Coordinates: X forward, Y up, Z starboard; dimensions in mm, masses in kg.
No vendor STEP is modified or substituted for the specified stand-ins.
CadQuery export reference: https://cadquery.readthedocs.io/en/stable/importexport.html
"""

from pathlib import Path
from itertools import combinations, product
import math
import os
import sys
import traceback

import cadquery as cq


# All design dimensions, material data, expected values and numerical tolerances.
P = {
    "t": 12.7,                         # Every HDPE part, 1/2 inch.
    "panel_y": (12.7, 252.7),          # Bottom/top edges of upright panels.
    "bottom_y": (0.0, 12.7),
    "top_y": (252.7, 265.4),
    "plate_outline_xz": (             # Ordered chamfered plate perimeter.
        (135.0, 130.0), (185.0, 80.0), (185.0, -80.0), (135.0, -130.0),
        (-135.0, -130.0), (-185.0, -80.0), (-185.0, 80.0), (-135.0, 130.0),
    ),
    "joint_d": 4.8,
    "m6_clearance_d": 6.6,
    "m3_clearance_d": 3.4,
    "mount_pitch_radius": 9.5,         # Four holes on a 19 mm circle.
    "pilot_d": 3.2,
    "pilot_depth": 30.0,              # Exact depth from the edge, flat bottom.
    "side_joint_x": (-100.0, 0.0, 100.0),
    "side_center_z": 123.65,
    "corner_plate_holes": ((166.12, 89.90), (144.90, 111.12)),
    "bulkhead_center_x": 90.0,
    "bulkhead_joint_z": 90.0,
    "slot_end_x": (-55.0, 55.0),      # Arc centers; overall length 116.6.
    "slot_z": 85.0,
    "side_x": (-125.0, 125.0),
    "side_z_abs": (117.3, 130.0),
    "vertical_mount_y": 150.0,
    "bulkhead_side_joint_y": (50.0, 130.0, 210.0),
    "corner_width": 50.0,
    "corner_mount_y": 132.7,
    "corner_pilot_offset": 15.0,
    # The table gives rounded *unit* vectors. Normalize them to exact 45 deg;
    # retain all lengths and explicit plate-hole coordinates verbatim.
    "corners": {
        "FS": {"xz": (160.0, 105.0), "n": (0.70711, 0.70711), "d": (0.70711, -0.70711)},
        "FP": {"xz": (160.0, -105.0), "n": (0.70711, -0.70711), "d": (0.70711, 0.70711)},
        "RS": {"xz": (-160.0, 105.0), "n": (-0.70711, 0.70711), "d": (0.70711, 0.70711)},
        "RP": {"xz": (-160.0, -105.0), "n": (-0.70711, -0.70711), "d": (0.70711, -0.70711)},
    },
    "bulkhead_z": (-117.3, 117.3),
    "bulkhead_tube_holes": ((187.0, 0.0, 117.0), (67.0, 0.0, 92.0)), # Y,Z,D.
    "cable_hole_y": 187.0,
    "cable_hole_z": 90.0,
    "cable_hole_d": 25.0,
    "foam_x_abs": (30.0, 148.0),
    "foam_y": (265.4, 295.4),
    "foam_z": (-115.0, 115.0),
    "foam_bolt_x": 120.0,
    "foam_bolt_z": 80.0,
    "ballast_x": (-25.0, 25.0),
    "ballast_y": (12.7, 34.7),
    "ballast_z_abs": (72.5, 97.5),
    "handle_x": (-10.0, 10.0),
    "handle_y": (265.4, 305.4),
    "handle_z": (-75.0, 75.0),
    "handle_bolt_z": 65.0,
    "tether_bolt_x": -172.0,
    "tether_bolt_z": 40.0,
    "enclosures": {
        "Enclosure4_Electronics": {"d": 114.3, "x": (-169.25, 169.25), "y": 187.0, "z": 0.0, "mass": 1.99},
        "Enclosure3_Battery": {"d": 88.9, "x": (-165.4, 165.4), "y": 67.0, "z": 0.0, "mass": 2.07},
    },
    "t200_axis_offset": 49.0,
    "t200_duct_r": 48.3,
    "t200_duct_s": (-47.25, 40.77),
    "t200_nose_r": 20.0,               # Specified cylindrical nose stand-in.
    "t200_nose_s": (-72.65, -47.25),
    "t200_foot_s": (-15.0, 15.0),
    "t200_foot_lateral": (-15.0, 15.0),
    "t200_foot_n": (0.0, 8.0),
    "thrusters": (
        {"name": "M1_FP", "foot": (160.0, 132.7, -105.0), "n": (0.70711, 0.0, -0.70711), "nose": (0.70711, 0.0, 0.70711), "axis_check": (194.6, 132.7, -139.6)},
        {"name": "M2_FS", "foot": (160.0, 132.7, 105.0), "n": (0.70711, 0.0, 0.70711), "nose": (0.70711, 0.0, -0.70711), "axis_check": (194.6, 132.7, 139.6)},
        {"name": "M3_RP", "foot": (-160.0, 132.7, -105.0), "n": (-0.70711, 0.0, -0.70711), "nose": (0.70711, 0.0, -0.70711), "axis_check": (-194.6, 132.7, -139.6)},
        {"name": "M4_RS", "foot": (-160.0, 132.7, 105.0), "n": (-0.70711, 0.0, 0.70711), "nose": (0.70711, 0.0, 0.70711), "axis_check": (-194.6, 132.7, 139.6)},
        {"name": "M5_VP", "foot": (0.0, 150.0, -130.0), "n": (0.0, 0.0, -1.0), "nose": (0.0, -1.0, 0.0), "axis_check": (0.0, 150.0, -179.0)},
        {"name": "M6_VS", "foot": (0.0, 150.0, 130.0), "n": (0.0, 0.0, 1.0), "nose": (0.0, -1.0, 0.0), "axis_check": (0.0, 150.0, 179.0)},
    ),
    "density_g_cm3": {"HDPE": 0.955, "foam": 0.192, "lead": 11.34},
    "t200_mass": 0.427,
    "handle_mass": 0.12,
    "service_rear_x": -320.0,
    "interference_limit_mm3": 1.0,      # Strictly below this value.
    "service_volume_tol_mm3": 1e-6,     # Numerical zero for keep-out solids.
    "expected_x_length": (519.0, 5.0), # Nominal, tolerance.
    "expected_z_width": (455.0, 3.0),
    "expected_y_bounds": (0.0, 305.4),
    "expected_y_tol": 1.0,
    "axis_point_tol": 0.1,
    "vector_tol": 0.001,
    "cg_y_limits": (120.0, 140.0),
    "expected_hdpe_kg": (5.1, 5.2),    # Advisory, as worded in the prompt.
    "expected_total_kg": 12.9,
    "expected_side_clearance": 7.8,    # Advisory; all distances are reported.
    "cut_overrun": 1.0,               # Tool extension, not extra pilot depth.
    "geometry_tol": 1e-6,
    "dxf_area_tol_mm2": 1e-4,
    "step_volume_tol_mm3": 1e-3,
    "dxf_units_mm": 4,                # DXF $INSUNITS code.
    "colors": {
        "HDPE": (0.20, 0.23, 0.26), "foam": (0.98, 0.83, 0.12),
        "lead": (0.05, 0.05, 0.05), "thruster": (1.0, 0.42, 0.05),
        "Enclosure4_Electronics": (0.52, 0.78, 0.88),
        "Enclosure3_Battery": (0.62, 0.67, 0.69), "handle": (0.45, 0.47, 0.49),
    },
}


def vec(v):
    return v if isinstance(v, cq.Vector) else cq.Vector(*v)


def unit(v):
    return vec(v).normalized()


def signed_interval(bounds, sign):
    return tuple(sorted(sign * value for value in bounds))


def box(x, y, z):
    """Axis-aligned box given its exact world-coordinate bounds."""
    return cq.Solid.makeBox(x[1] - x[0], y[1] - y[0], z[1] - z[0], (x[0], y[0], z[0]))


def prism(points, direction):
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(points, close=True), [], direction)


def cylinder(diameter, start, direction, length):
    return cq.Solid.makeCylinder(diameter / 2, length, vec(start), unit(direction))


def through_tool(center, axis, thickness, diameter):
    """Center is on the thickness midplane; cut beyond both faces."""
    axis = unit(axis)
    overrun = P["cut_overrun"]
    return cylinder(diameter, vec(center) - axis * (thickness / 2 + overrun),
                    axis, thickness + 2 * overrun)


def pilot_tool(edge, inward):
    """The cutter starts outside; its blind end is exactly 30 mm inside."""
    inward = unit(inward)
    return cylinder(P["pilot_d"], vec(edge) - inward * P["cut_overrun"], inward,
                    P["pilot_depth"] + P["cut_overrun"])


def cut(shape, tools):
    return shape.cut(*tools).clean() if tools else shape


def plate_joint_centers():
    centers = [(x, sign * P["side_center_z"]) for x in P["side_joint_x"] for sign in (-1, 1)]
    centers += [(sx * x, sz * z) for x, z in P["corner_plate_holes"]
                for sx, sz in product((-1, 1), repeat=2)]
    centers += [(sx * P["bulkhead_center_x"], sz * P["bulkhead_joint_z"])
                for sx, sz in product((-1, 1), repeat=2)]
    return centers


def plate(y_bounds):
    shape = prism([(x, y_bounds[0], z) for x, z in P["plate_outline_xz"]], (0, P["t"], 0))
    mid_y = sum(y_bounds) / 2
    return cut(shape, [through_tool((x, mid_y, z), (0, 1, 0), P["t"], P["joint_d"])
                       for x, z in plate_joint_centers()])


def bottom_plate():
    shape = plate(P["bottom_y"])
    x0, x1 = P["slot_end_x"]
    y0, y1 = P["bottom_y"]
    radius = P["m6_clearance_d"] / 2
    tools = []
    for sign in (-1, 1):
        z = sign * P["slot_z"]
        tools.append(box((x0, x1), (y0 - P["cut_overrun"], y1 + P["cut_overrun"]),
                         (z - radius, z + radius)))
        tools += [through_tool((x, (y0 + y1) / 2, z), (0, 1, 0), P["t"], P["m6_clearance_d"])
                  for x in (x0, x1)]
    return cut(shape, tools)


def top_plate():
    centers = [(sx * P["foam_bolt_x"], sz * P["foam_bolt_z"])
               for sx, sz in product((-1, 1), repeat=2)]
    centers += [(0, sign * P["handle_bolt_z"]) for sign in (-1, 1)]
    centers += [(P["tether_bolt_x"], sign * P["tether_bolt_z"]) for sign in (-1, 1)]
    return cut(plate(P["top_y"]), [through_tool((x, sum(P["top_y"]) / 2, z), (0, 1, 0),
               P["t"], P["m6_clearance_d"]) for x, z in centers])


def mount_tools(center, normal, width_dir):
    center, normal, width_dir = vec(center), unit(normal), unit(width_dir)
    offsets = [width_dir * P["mount_pitch_radius"], cq.Vector(0, P["mount_pitch_radius"], 0)]
    return [through_tool(center, normal, P["t"], P["m6_clearance_d"])] + [
        through_tool(center + offset * sign, normal, P["t"], P["m3_clearance_d"])
        for offset in offsets for sign in (-1, 1)]


def side_panel(side, include_pilots=True):
    """side = +1 starboard or -1 port."""
    z = side * P["side_center_z"]
    shape = box(P["side_x"], P["panel_y"], signed_interval(P["side_z_abs"], side))
    tools = mount_tools((0, P["vertical_mount_y"], z), (0, 0, 1), (1, 0, 0))
    tools += [through_tool((sign * P["bulkhead_center_x"], y, z), (0, 0, 1), P["t"], P["joint_d"])
              for sign in (-1, 1) for y in P["bulkhead_side_joint_y"]]
    if include_pilots:
        for x in P["side_joint_x"]:
            tools += [pilot_tool((x, P["panel_y"][0], z), (0, 1, 0)),
                      pilot_tool((x, P["panel_y"][1], z), (0, -1, 0))]
    return cut(shape, tools)


def corner_vectors(corner):
    spec = P["corners"][corner]
    n = unit((spec["n"][0], 0, spec["n"][1]))
    d = unit((spec["d"][0], 0, spec["d"][1]))
    return cq.Vector(spec["xz"][0], P["panel_y"][0], spec["xz"][1]), n, d


def corner_panel(corner, include_pilots=True):
    outer, normal, width = corner_vectors(corner)
    half_width = width * (P["corner_width"] / 2)
    inward = normal * -P["t"]
    shape = prism([outer - half_width, outer + half_width,
                   outer + half_width + inward, outer - half_width + inward],
                  (0, P["panel_y"][1] - P["panel_y"][0], 0))
    center = cq.Vector(outer.x, P["corner_mount_y"], outer.z) - normal * (P["t"] / 2)
    tools = mount_tools(center, normal, width)
    if include_pilots:
        for sign in (-1, 1):
            point = outer - normal * (P["t"] / 2) + width * (sign * P["corner_pilot_offset"])
            tools += [pilot_tool((point.x, P["panel_y"][0], point.z), (0, 1, 0)),
                      pilot_tool((point.x, P["panel_y"][1], point.z), (0, -1, 0))]
    return cut(shape, tools)


def bulkhead(side, include_pilots=True):
    """side = +1 fore or -1 aft."""
    x = side * P["bulkhead_center_x"]
    shape = box((x - P["t"] / 2, x + P["t"] / 2), P["panel_y"], P["bulkhead_z"])
    tools = [through_tool((x, y, z), (1, 0, 0), P["t"], diameter)
             for y, z, diameter in P["bulkhead_tube_holes"]]
    tools += [through_tool((x, P["cable_hole_y"], sign * P["cable_hole_z"]), (1, 0, 0),
                          P["t"], P["cable_hole_d"]) for sign in (-1, 1)]
    if include_pilots:
        for sign in (-1, 1):
            z = sign * P["bulkhead_joint_z"]
            tools += [pilot_tool((x, P["panel_y"][0], z), (0, 1, 0)),
                      pilot_tool((x, P["panel_y"][1], z), (0, -1, 0))]
        for y in P["bulkhead_side_joint_y"]:
            tools += [pilot_tool((x, y, P["bulkhead_z"][0]), (0, 0, 1)),
                      pilot_tool((x, y, P["bulkhead_z"][1]), (0, 0, -1))]
    return cut(shape, tools)


def foam_block(side):
    shape = box(signed_interval(P["foam_x_abs"], side), P["foam_y"], P["foam_z"])
    return cut(shape, [through_tool((side * P["foam_bolt_x"], sum(P["foam_y"]) / 2,
               sign * P["foam_bolt_z"]), (0, 1, 0), P["foam_y"][1] - P["foam_y"][0],
               P["m6_clearance_d"]) for sign in (-1, 1)])


def ballast_bar(side):
    shape = box(P["ballast_x"], P["ballast_y"], signed_interval(P["ballast_z_abs"], side))
    return cut(shape, [through_tool((0, sum(P["ballast_y"]) / 2, side * P["slot_z"]),
                (0, 1, 0), P["ballast_y"][1] - P["ballast_y"][0], P["m6_clearance_d"])])


def handle():
    return box(P["handle_x"], P["handle_y"], P["handle_z"])


def enclosure(name):
    spec = P["enclosures"][name]
    return cylinder(spec["d"], (spec["x"][0], spec["y"], spec["z"]), (1, 0, 0),
                    spec["x"][1] - spec["x"][0])


def t200(foot, n, nose):
    """Union the three specified local solids, then rigidly place in world space."""
    axis_height = P["t200_axis_offset"]
    duct_s, nose_s = P["t200_duct_s"], P["t200_nose_s"]
    duct = cylinder(2 * P["t200_duct_r"], (duct_s[0], 0, axis_height), (1, 0, 0), duct_s[1] - duct_s[0])
    nose_cylinder = cylinder(2 * P["t200_nose_r"], (nose_s[0], 0, axis_height), (1, 0, 0), nose_s[1] - nose_s[0])
    foot_box = box(P["t200_foot_s"], P["t200_foot_lateral"], P["t200_foot_n"])
    local = duct.fuse(nose_cylinder, foot_box).clean()
    plane = cq.Plane(origin=foot, xDir=unit(nose) * -1, normal=unit(n))
    return local.located(plane.location)


def build_assembly():
    assembly = cq.Assembly(name="ARGUS_V1_Assembly")
    parts = []

    def add(name, shape, material, fixed_mass=None):
        assembly.add(shape, name=name, color=cq.Color(*P["colors"][material]))
        parts.append({"name": name, "shape": shape, "material": material, "fixed_mass": fixed_mass})

    add("P1_BottomPlate", bottom_plate(), "HDPE")
    add("P2_TopPlate", top_plate(), "HDPE")
    for sign, label in ((1, "Starboard"), (-1, "Port")):
        add("P3_SidePanel_" + label, side_panel(sign), "HDPE")
    for corner in P["corners"]:
        add("P4_CornerPanel_" + corner, corner_panel(corner), "HDPE")
    for sign, label in ((1, "Fore"), (-1, "Aft")):
        add("P5_Bulkhead_" + label, bulkhead(sign), "HDPE")
        add("P6_Foam_" + label, foam_block(sign), "foam")
    for sign, label in ((1, "Starboard"), (-1, "Port")):
        add("P7_Ballast_" + label, ballast_bar(sign), "lead")
    add("P8_Handle", handle(), "handle", P["handle_mass"])
    for name, spec in P["enclosures"].items():
        add(name, enclosure(name), name, spec["mass"])
    for spec in P["thrusters"]:
        add(spec["name"], t200(spec["foot"], spec["n"], spec["nose"]), "thruster", P["t200_mass"])
    return assembly, parts


def router_face(shape, plane):
    """Take one broad face from a model with only through-holes, then flatten."""
    candidates = [face for face in shape.Faces() if face.geomType() == "PLANE"
                  and abs((face.Center() - plane.origin).dot(plane.zDir)) < P["geometry_tol"]
                  and abs(abs(face.normalAt().dot(plane.zDir)) - 1) < P["geometry_tol"]]
    if len(candidates) != 1:
        raise ValueError(f"Expected one router face, found {len(candidates)}")
    return plane.toLocalCoords(candidates[0])


def export_files(out, assembly, parts):
    by_name = {part["name"]: part["shape"] for part in parts}
    files = []
    path = out / "ARGUS_V1_Assembly.step"
    assembly.export(str(path), exportType="STEP", mode="default")
    files.append(path)
    unique = {
        "P1_BottomPlate": "P1_BottomPlate", "P2_TopPlate": "P2_TopPlate",
        "P3_SidePanel": "P3_SidePanel_Starboard", "P4_CornerPanel": "P4_CornerPanel_FS",
        "P5_Bulkhead": "P5_Bulkhead_Fore", "P6_Foam": "P6_Foam_Fore",
        "P7_Ballast": "P7_Ballast_Starboard",
    }
    for basename, name in unique.items():
        path = out / (basename + ".step")
        cq.exporters.export(by_name[name], str(path))
        files.append(path)

    outer, normal, width = corner_vectors("FS")
    flat_sources = {
        # DXF coordinates: plates (X,Z); side (X,Y-12.7); corner (width,Y-12.7);
        # bulkhead (Z,Y-12.7). All entities lie in the local XY plane, in mm.
        "P1_BottomPlate": (by_name["P1_BottomPlate"], cq.Plane((0, P["bottom_y"][0], 0), (1, 0, 0), (0, -1, 0))),
        "P2_TopPlate": (by_name["P2_TopPlate"], cq.Plane((0, P["top_y"][0], 0), (1, 0, 0), (0, -1, 0))),
        "P3_SidePanel": (side_panel(1, False), cq.Plane((0, P["panel_y"][0], P["side_z_abs"][1]), (1, 0, 0), (0, 0, 1))),
        "P4_CornerPanel": (corner_panel("FS", False), cq.Plane(outer, width, normal)),
        "P5_Bulkhead": (bulkhead(1, False), cq.Plane((P["bulkhead_center_x"] - P["t"] / 2, P["panel_y"][0], 0), (0, 0, 1), (-1, 0, 0))),
    }
    flat_faces = {}
    for basename, (shape, plane) in flat_sources.items():
        face = router_face(shape, plane)
        path = out / (basename + ".dxf")
        cq.exporters.exportDXF(face, str(path), doc_units=P["dxf_units_mm"])
        files.append(path)
        flat_faces[basename] = face
    return files, flat_faces


def fmt_vector(v):
    return "(" + ", ".join(f"{value:.5f}" for value in vec(v).toTuple()) + ")"


def drilling_notes():
    lines = [
        "EDGE DRILLING NOTES -- mm; omitted from the router DXFs, present in STEP.",
        f"All edge pilots: diameter {P['pilot_d']}, depth {P['pilot_depth']} from edge; flat-bottom model.",
        f"P3 qty 2: from Y={P['panel_y'][0]} toward +Y and Y={P['panel_y'][1]} toward -Y,",
        f"  at X={P['side_joint_x']}, Z=+/-{P['side_center_z']} (6 pilots per panel).",
        f"P4 qty 4: same top/bottom Y edges; thickness midpoint, width +/-{P['corner_pilot_offset']}.",
    ]
    for corner in P["corners"]:
        outer, normal, width = corner_vectors(corner)
        points = [outer - normal * (P["t"] / 2) + width * (sign * P["corner_pilot_offset"])
                  for sign in (-1, 1)]
        lines.append(f"  {corner}: (X,Z)=" + ", ".join(f"({p.x:.6f},{p.z:.6f})" for p in points)
                     + " (4 pilots per panel).")
    lines += [
        f"P5 qty 2: X=+/-{P['bulkhead_center_x']}, top/bottom at Z=+/-{P['bulkhead_joint_z']}.",
        f"  Side edges Z={P['bulkhead_z']}, inward along Z, at Y={P['bulkhead_side_joint_y']}.",
        "  10 pilots per bulkhead. Total edge pilots in assembly: 48.",
        "DXF frames: P1/P2=(X,Z), P3=(X,Y-bottom), P4=(width,Y-bottom), P5=(Z,Y-bottom).",
        "DXF units are mm. Unique-part STEP representatives retain assembly world coordinates.",
        "P3/P7 representative: starboard; P4: FS; P5/P6: fore. Other instances are rigid placements.",
    ]
    return "\n".join(lines)


def geometry_of_thruster(shape, spec):
    """Recover axis and nose from actual cylindrical faces, not placement metadata."""
    cylinders = [face for face in shape.Faces() if face.geomType() == "CYLINDER"]
    duct_face = max(cylinders, key=lambda face: face.Area())
    nose_face = min(cylinders, key=lambda face: face.Area())
    surface = duct_face._geomAdaptor().Cylinder()
    loc = surface.Axis().Location()
    direction = surface.Axis().Direction()
    line_point = cq.Vector(loc.X(), loc.Y(), loc.Z())
    axis = cq.Vector(direction.X(), direction.Y(), direction.Z())
    # The point along the cylinder axis nearest the foot has s=0.
    foot = vec(spec["foot"])
    axis_point = line_point + axis * ((foot - line_point).dot(axis))
    # The foot trims the duct's cylindrical face and shifts its area centroid
    # sideways. Only the axial projection identifies the physical nose end.
    # Recover the direction from the cylinder axis, not the skewed centroid line.
    towards_nose = (nose_face.Center() - duct_face.Center()).dot(axis)
    physical_nose = axis if towards_nose > 0 else axis * -1
    return axis_point, physical_nose


def run_checks(assembly, parts, flat_faces, out, emit):
    failures = []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed)))
        emit(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
        if not passed:
            failures.append(name)

    emit("\nSOLID VALIDITY")
    for part in parts:
        shape = part["shape"]
        check(part["name"], shape.isValid() and len(shape.Solids()) == 1 and shape.Volume() > 0,
              f"{len(shape.Solids())} solid, volume {shape.Volume():.3f} mm^3")

    emit("\n1. PAIRWISE INTERFERENCE (every pair, touching is allowed)")
    largest = (0.0, "none")
    pair_count = 0
    for left, right in combinations(parts, 2):
        volume = left["shape"].intersect(right["shape"]).Volume()
        pair_count += 1
        name = left["name"] + " / " + right["name"]
        if volume > largest[0]:
            largest = (volume, name)
        if volume >= P["interference_limit_mm3"]:
            emit(f"  INTERFERENCE {name}: {volume:.6f} mm^3")
    check("No interference", largest[0] < P["interference_limit_mm3"],
          f"{pair_count} pairs; maximum {largest[0]:.9f} mm^3 ({largest[1]})")

    emit("\n2. REAR SERVICE KEEP-OUTS")
    protected = [part for part in parts if part["material"] in ("HDPE", "thruster")]
    for name, spec in P["enclosures"].items():
        keepout = cylinder(spec["d"], (P["service_rear_x"], spec["y"], spec["z"]), (1, 0, 0),
                           spec["x"][0] - P["service_rear_x"])
        overlaps = [(part["shape"].intersect(keepout).Volume(), part["name"]) for part in protected]
        maximum, worst = max(overlaps)
        for volume, part_name in overlaps:
            if volume > P["service_volume_tol_mm3"]:
                emit(f"  KEEP-OUT INTERFERENCE {part_name}: {volume:.6f} mm^3")
        check(name + " service", maximum <= P["service_volume_tol_mm3"],
              f"{len(protected)} parts; maximum {maximum:.9f} mm^3 ({worst})")

    emit("\n3. ASSEMBLY ENVELOPE")
    bounds = assembly.toCompound().BoundingBox()
    emit(f"  X [{bounds.xmin:.6f}, {bounds.xmax:.6f}], Y [{bounds.ymin:.6f}, {bounds.ymax:.6f}], "
         f"Z [{bounds.zmin:.6f}, {bounds.zmax:.6f}] mm")
    for label, actual, expected in (("X length", bounds.xlen, P["expected_x_length"]),
                                     ("Z width", bounds.zlen, P["expected_z_width"])):
        check(label, abs(actual - expected[0]) <= expected[1],
              f"{actual:.6f} mm; target {expected[0]} +/- {expected[1]}")
    check("Y limits", all(abs(actual - expected) <= P["expected_y_tol"]
          for actual, expected in zip((bounds.ymin, bounds.ymax), P["expected_y_bounds"])),
          f"{bounds.ymin:.6f} .. {bounds.ymax:.6f} mm")

    emit("\n4. THRUSTER GEOMETRY (measured from the placed cylinder faces)")
    by_name = {part["name"]: part["shape"] for part in parts}
    for spec in P["thrusters"]:
        axis_point, nose = geometry_of_thruster(by_name[spec["name"]], spec)
        point_error = (axis_point - vec(spec["axis_check"])).Length
        nose_error = (nose - vec(spec["nose"])).Length
        check(spec["name"] + " geometry", point_error <= P["axis_point_tol"] and nose_error <= P["vector_tol"],
              f"axis {fmt_vector(axis_point)}, nose {fmt_vector(nose)}; errors {point_error:.6f} mm / {nose_error:.8f}")

    emit("\n5. MASS AND CENTER OF GRAVITY")
    emit("  Stand-ins use assigned masses at solid centroids; material parts use net solid volume.")
    emit("  Fasteners, cables, straps, neoprene and internal equipment geometry are not modeled.")
    emit(f"  {'Part':32} {'Mass kg':>10} {'CG X mm':>12} {'CG Y mm':>12} {'CG Z mm':>12}")
    total, hdpe = 0.0, 0.0
    moment = cq.Vector(0, 0, 0)
    for part in parts:
        mass = part["fixed_mass"]
        if mass is None:
            mass = part["shape"].Volume() * P["density_g_cm3"][part["material"]] / 1e6
        center = part["shape"].Center()
        total += mass
        moment += center * mass
        if part["material"] == "HDPE":
            hdpe += mass
        emit(f"  {part['name']:32} {mass:10.6f} {center.x:12.5f} {center.y:12.5f} {center.z:12.5f}")
    cg = moment * (1 / total)
    emit(f"  HDPE {hdpe:.6f} kg (approximately {P['expected_hdpe_kg']} kg expected)")
    emit(f"  TOTAL {total:.6f} kg (approximately {P['expected_total_kg']} kg expected)")
    check("CG Y", P["cg_y_limits"][0] < cg.y < P["cg_y_limits"][1], f"combined CG {fmt_vector(cg)} mm")

    emit("\n6. HORIZONTAL THRUSTER DISTANCE TO BOTH SIDE PANELS")
    sides = [part for part in parts if part["name"].startswith("P3_")]
    distances = []
    for spec in P["thrusters"]:
        if abs(spec["nose"][1]) > P["vector_tol"]:
            continue
        measurements = [(by_name[spec["name"]].distance(part["shape"]), part["name"]) for part in sides]
        minimum, nearest = min(measurements)
        distances.append(minimum)
        check(spec["name"] + " side clearance", minimum > 0,
              f"minimum {minimum:.6f} mm ({nearest}); " + "; ".join(f"{name} {value:.6f}" for value, name in measurements))

    emit("\nDXF ROUND-TRIP CHECKS (closed outline, through-holes only, local XY)")
    expected_wires = {"P1_BottomPlate": 21, "P2_TopPlate": 27, "P3_SidePanel": 12,
                      "P4_CornerPanel": 6, "P5_Bulkhead": 5}
    for name, original in flat_faces.items():
        imported = cq.importers.importDXF(str(out / (name + ".dxf"))).val()
        bb = imported.BoundingBox()
        area_error = abs(imported.Area() - original.Area())
        count = len(imported.Wires())
        check(name + " DXF", imported.isValid() and len(imported.Faces()) == 1
              and all(wire.IsClosed() for wire in imported.Wires()) and count == expected_wires[name]
              and area_error <= P["dxf_area_tol_mm2"] and abs(bb.zmin) <= P["geometry_tol"]
              and abs(bb.zmax) <= P["geometry_tol"],
              f"{count} closed contours; area error {area_error:.9f} mm^2; Z [{bb.zmin:.9f}, {bb.zmax:.9f}]")

    emit("\nSTEP ROUND-TRIP CHECKS (solid validity, placement, names and colors)")
    restored = cq.Assembly.load(str(out / "ARGUS_V1_Assembly.step"))
    restored_parts = {name.rsplit("/", 1)[-1]: (shape.located(location), color)
                      for shape, name, location, color in restored if shape is not None}
    assembly_ok = set(restored_parts) == set(by_name)
    for part in parts:
        item = restored_parts.get(part["name"])
        if item is None:
            continue
        shape, color = item
        volume_error = abs(shape.Volume() - part["shape"].Volume())
        center_error = (shape.Center() - part["shape"].Center()).Length
        color_ok = color is not None and all(abs(actual - expected) <= P["geometry_tol"]
                   for actual, expected in zip(color.toTuple()[:3], P["colors"][part["material"]]))
        assembly_ok = assembly_ok and shape.isValid() and len(shape.Solids()) == 1 and color_ok
        assembly_ok = assembly_ok and volume_error <= P["step_volume_tol_mm3"] and center_error <= P["geometry_tol"]
    check("Assembly STEP", assembly_ok, f"{len(restored_parts)} named/color parts; world centroids and volumes preserved")
    for path in sorted(out.glob("P*.step")):
        original = next(part["shape"] for part in parts
                        if part["name"] == path.stem or part["name"].startswith(path.stem + "_"))
        shape = cq.importers.importStep(str(path)).val()
        volume_error = abs(shape.Volume() - original.Volume())
        check(path.stem + " STEP", shape.isValid() and len(shape.Solids()) == 1
              and volume_error <= P["step_volume_tol_mm3"]
              and (shape.Center() - original.Center()).Length <= P["geometry_tol"],
              f"one valid solid; volume error {volume_error:.9f} mm^3")
    return failures, results, total, hdpe, cg, bounds, distances


def main():
    out = Path(__file__).resolve().parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    report = []

    def emit(text):
        print(text, flush=True)
        report.append(text)

    emit(f"ARGUS V1 CAD -- Python {sys.version.split()[0]}, CadQuery {cq.__version__}")
    emit("Dimensions from GPT_Prompt_V1_CAD.md / ARGUS_V1_Design_Guide.md Rev A.")
    emit("Building 23 parts, including all specified through-holes and edge pilots...")
    assembly, parts = build_assembly()
    emit("Exporting named/color assembly, seven unique STEP parts and five router DXFs...")
    files, flat_faces = export_files(out, assembly, parts)
    notes_path = out / "ARGUS_V1_Drilling_Notes.txt"
    notes_path.write_text(drilling_notes() + "\n", encoding="utf-8")
    files.append(notes_path)
    emit("\n" + drilling_notes())
    failures, results, total, hdpe, cg, bounds, distances = run_checks(assembly, parts, flat_faces, out, emit)

    emit("\nCONCERNS / INTERPRETATION NOTES")
    emit("  The printed 0.70711 directions are normalized because the specification calls them unit vectors.")
    # Explicit plate coordinates remain untouched; quantify their rounding mismatch.
    outer, normal, width = corner_vectors("FS")
    edge_points = [outer - normal * (P["t"] / 2) + width * (sign * P["corner_pilot_offset"])
                   for sign in (-1, 1)]
    error = max(min(math.hypot(point.x - x, point.z - z) for x, z in P["corner_plate_holes"])
                for point in edge_points)
    emit(f"  Corner plate-hole coordinates are rounded in the prompt; pilot center mismatch is {error:.6f} mm.")
    emit("  Fixed-mass purchased parts use stand-in solid centroids; this is an approximate assembly CG.")
    emit(f"  Exact modeled mass is {total:.6f} kg versus the approximate {P['expected_total_kg']} kg estimate; dimensions were preserved.")
    emit("  Enclosures are solid envelopes; their geometric volumes are not material or buoyancy estimates.")
    emit("  Service checks cover the specified frame/thrusters; unmodeled cables and hardware require a later check.")
    if not P["expected_hdpe_kg"][0] <= hdpe <= P["expected_hdpe_kg"][1]:
        emit(f"  Net HDPE mass {hdpe:.6f} kg is outside the advisory approximate range; dimensions were preserved.")
    if min(distances) < P["expected_side_clearance"]:
        emit(f"  Exact minimum clearance {min(distances):.6f} mm is below the approximate {P['expected_side_clearance']} mm expectation.")
    if os.name == "nt":
        emit("  Windows: the CLI closes files, reports any error, flushes streams and exits directly.")
        emit("  This avoids the installed CasADi/NLopt shutdown crash, reproduced with imports alone.")

    report_path = out / "ARGUS_V1_Check_Report.txt"
    files.append(report_path)
    emit("\nSUMMARY")
    emit(f"  Files written in {out}:")
    for path in files:
        emit("    " + path.name)
    emit(f"  Checks: {len(results) - len(failures)}/{len(results)} passed; " + ("PASS" if not failures else "FAIL: " + ", ".join(failures)))
    emit(f"  Total mass {total:.6f} kg; HDPE {hdpe:.6f} kg; CG {fmt_vector(cg)} mm.")
    emit(f"  Bounding box: X length {bounds.xlen:.6f}, Z width {bounds.zlen:.6f}, Y {bounds.ymin:.6f} .. {bounds.ymax:.6f} mm.")
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    # Report and exports are retained even when a specification check fails.
    assert not failures, "ARGUS V1 checks failed: " + ", ".join(failures)
    if failures:  # Keep the non-zero exit contract even if Python is run with -O.
        raise RuntimeError("ARGUS V1 checks failed: " + ", ".join(failures))


def run_cli():
    """Preserve Python errors without triggering the native Windows exit crash."""
    exit_code = 0
    try:
        main()
    except KeyboardInterrupt:
        traceback.print_exc()
        exit_code = 130
    except Exception:
        traceback.print_exc()
        exit_code = 1
    # Same workaround as the existing ARGUS build_cad.py. On this Windows
    # installation, importing CasADi and NLopt together crashes during native
    # teardown (0xC0000374 / 0xC0000005), independently of any CAD work.
    # Unwinding main() closes its file contexts. Print the original exception
    # before exiting; failed checks remain failures instead of native crashes.
    if os.name == "nt":
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(exit_code)
    raise SystemExit(exit_code)


if __name__ == "__main__":
    run_cli()
