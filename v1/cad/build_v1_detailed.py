"""ARGUS V1 Rev B detailed review model. Python 3.12 / CadQuery 2.6.1.

Uses the Rev A mount coordinates, real manufacturer T200 and enclosure CAD,
proposed access windows, visible assembly hardware, and material properties.
Run with the project's existing CadQuery interpreter. Outputs: cad/detailed/.
This is a review design; proposed frame changes are not a fabrication release.
"""
from pathlib import Path
from itertools import combinations, product
from collections import Counter
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import time
import traceback
from types import SimpleNamespace

import cadquery as cq
import build_v1 as base
from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDataStd import TDataStd_Name
from OCP.TCollection import TCollection_HAsciiString
from OCP.TDF import TDF_ChildIterator
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from cadquery.occ_impl.assembly import toCAF

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "detailed"
VENDOR = ROOT / "vendor" / "detailed"
P = {
    # Explicit Rev B proposals; Rev A mount locations and thickness stay in base.P.
    "plate_window_x": 130.0, "plate_window_z": 34.0,
    "plate_window_centers_z": (-34.0, 34.0), "window_radius": 8.0,
    "side_window_size": (44.0, 62.0),
    "side_window_centers": ((-47.0, 82.0), (47.0, 82.0), (-47.0, 204.0), (47.0, 204.0)),
    "foam_joint_relief_r": 5.5, "foam_joint_relief_depth": 4.5,
    "source_t200_foot": (5.251776622252, 0.0, -49.0),
    "propeller_sewing_tol": 0.01,   # mm, two defective source surfaces repaired.
    "propeller_volume_tol": 1e-8,  # Adaptive integration for trimmed blade surfaces.
    "duct_normalization_bbox_tol": 0.05, # mm; vendor trim normalization is recorded per part.
    "tube_length": 300.0,
    # The 4in rear cap has an inward 4 mm locating lip; external projection is 6 mm.
    "tube_center_x": {"4": -3.35, "3": -1.5},
    "flange_insertion": 19.1, "flange_length": 27.0,
    "tube_y": {"4": 187.0, "3": 67.0},
    "tube_od": {"4": 114.3, "3": 88.9},
    "enclosure_assigned_mass": {"4": 1.99, "3": 2.07},
    "liner_radial_thickness": {"4": 1.35, "3": 1.55},
    "frame_screw_length": 31.75, "frame_screw_root_d": 2.8,
    "frame_screw_nominal_d": 4.2, "frame_screw_head_d": 8.1,
    "frame_screw_head_h": 3.0,
    "m6": {"d": 6.0, "root_d": 4.8, "length": 20.0, "head_d": 10.5,
           "head_h": 3.3, "socket_af": 4.0, "washer_od": 12.0, "washer_id": 6.4, "washer_h": 1.6},
    "m3": {"d": 3.0, "root_d": 2.35, "length": 18.0, "head_d": 5.7,
           "head_h": 1.65, "socket_af": 2.0, "washer_od": 7.0, "washer_id": 3.2, "washer_h": 0.5},
    "handle_rod_r": 5.0, "handle_foot_z": 65.0, "handle_bend_r": 10.0,
    "handle_leg_top_y": 290.4, "handle_grip_y": 300.4,
    "handle_pad_size": (24.0, 5.0, 24.0),
    "skid_size": (230.0, 12.7, 18.0), "skid_z": 105.0,
    "skid_screw_x": 70.0, "skid_clearance_d": 5.5,
    "skid_nut_af": 8.0, "skid_nut_h": 4.0, "skid_nut_recess_d": 10.0, "skid_nut_recess_depth": 7.0,
    "skid_screw": {"d": 5.0, "root_d": 4.0, "length": 25.0, "head_d": 9.0,
                   "head_h": 2.75, "socket_af": 3.0, "washer_od": 10.0, "washer_id": 5.3, "washer_h": 1.0},
    "tray_x": (-118.0, 118.0), "tray_y": (153.0, 156.0), "tray_z": (-34.0, 34.0),
    "battery_x": (-73.0, 73.0), "battery_d": 74.2,
    "mesh_tol": 0.35, "mesh_angle": 0.22,
    "collision_mm3": 1.0, "tol": 1e-5,
}

SOURCES = {
    "T200": "https://bluerobotics.com/store/thrusters/t100-t200-thrusters/t200-thruster-r2-rp/",
    "propeller": "https://bluerobotics.com/wp-content/uploads/2026/05/BLUE-ROBOTICS-PCN-THR-2026-001.pdf",
    "enclosure": "https://bluerobotics.com/learn/technical-reference/",
    "guide": "../../ARGUS_V1_Design_Guide.md",
}

# Physical materials, not just appearance names. Densities are kg/m3.
# Null density means heterogeneous or vendor-controlled; never invent a bulk value.
MATERIALS = {
    "HDPE": {"name": "HDPE sheet, black", "density": 955.0, "color": "#334956", "status": "Rev A specified / Rev B cutouts proposed", "source": SOURCES["guide"]},
    "foam": {"name": "R-3312 rigid buoyancy foam", "density": 192.0, "color": "#eac955", "status": "Rev A specified", "source": SOURCES["guide"]},
    "lead": {"name": "Lead ballast", "density": 11340.0, "color": "#555c66", "status": "Rev A specified", "source": SOURCES["guide"]},
    "acrylic": {"name": "Cast acrylic (PMMA)", "density": 1180.0, "color": "#92dbe8", "alpha": 0.24, "status": "Manufacturer material; nominal density", "source": SOURCES["enclosure"]},
    "aluminum": {"name": "6061-T6 aluminum, anodized", "density": 2700.0, "color": "#293f4c", "status": "Manufacturer material; nominal density", "source": SOURCES["enclosure"]},
    "SS316": {"name": "316 stainless steel", "density": 8000.0, "color": "#bdc9d0", "status": "Specified external hardware; nominal density", "source": SOURCES["guide"]},
    "PCGF": {"name": "Polycarbonate, 10% glass filled", "density": None, "color": "#242d34", "status": "T200 nozzle/nose material from revision history", "source": SOURCES["T200"]},
    "PC": {"name": "Polycarbonate propeller", "density": None, "color": "#338ecc", "status": "Current propeller material per May 2026 change notice", "source": SOURCES["propeller"]},
    "motor": {"name": "Supplier component, mixed materials", "density": None, "color": "#485862", "status": "Supplier assembly; no single bulk material assigned", "source": SOURCES["T200"]},
    "neoprene": {"name": "Neoprene liner, compressed fit", "density": 1230.0, "color": "#30383a", "status": "Proposed nominal density; compressed thickness modeled", "source": SOURCES["guide"]},
    "ABS": {"name": "ABS electronics tray", "density": 1040.0, "color": "#536573", "status": "Proposed custom tray; nominal density", "source": SOURCES["enclosure"]},
    "FR4": {"name": "FR-4 PCB with electronic components", "density": None, "color": "#319783", "status": "Layout representation; mixed assembly, dimensions provisional", "source": SOURCES["guide"]},
    "battery": {"name": "4S6P Li-ion battery pack, mixed materials", "density": None, "color": "#27629b", "status": "Specified pack envelope; 1.15 kg included in enclosure budget", "source": SOURCES["guide"]},
    "polyurethane": {"name": "Polyurethane cable jacket", "density": None, "color": "#222c33", "status": "Routing representation; cable included in supplier mass", "source": SOURCES["T200"]},
    "nylon": {"name": "Nylon 6/6 foam fasteners", "density": 1140.0, "color": "#e4e8df", "status": "Rev A specified foam bolts; nominal density", "source": SOURCES["guide"]},
}

FILES = {
    "tube4": "WTE4_ACRYLIC_TUBES_BR-101052-XXX/BR-101052-300_RevB.STEP",
    "tube3": "WTE3_ACRYLIC_TUBES_BR-102649-XXX/BR-102649-300_RevA.STEP",
    "flange4": "WTE4_FLANGE_RAILS_BR-100665/BR-101040_RevC.step",
    "flange3": "WTE3_FLANGE_RAILS_BR-100647/BR-100416_RevC.step",
    "front4": "WTE4_END_CAP_ACRYLIC_BLANK_BR-102993-998/WTE4-P-END-CAP-BLANK-R1.step",
    "front3": "WTE3_END_CAP_ACRYLIC_BLANK_BR-100949-998/WTE3-P-END-CAP-R1.STEP",
    "rear4": "WTE4_END_CAP_18xM10_BR-102993-003/WTE4-M-END-CAP-18-HOLE-R2.STEP",
    "rear3": "WTE3_END_CAP_4xM10_BR-100949-004/WTE3-M-END-CAP-4-HOLE-R1.STEP",
}


def log(message):
    print(message, flush=True)


def bbox(shape):
    bound = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, bound, False, False)
    return list(bound.Get())


def rounded_box(x, y, z, radius, axis="Y"):
    shape = base.box(x, y, z)
    return cq.Workplane(obj=shape).edges("|" + axis).fillet(radius).val()


def window(shape, center, size, plane):
    # Build a rounded rectangular cutter in its own frame; actual cuts are solids.
    w, h = size
    local = cq.Workplane("XY").box(w, h, base.P["t"] + 2).edges("|Z").fillet(P["window_radius"]).val()
    return shape.cut(local.located(cq.Plane(center, plane[0], plane[1]).location)).clean()


def frame_parts():
    result, router = {}, {}
    for key, y, original in (("P1_BottomPlate", base.P["t"] / 2, base.bottom_plate()),
                              ("P2_TopPlate", sum(base.P["top_y"]) / 2, base.top_plate())):
        shape = original
        for z in P["plate_window_centers_z"]:
            shape = window(shape, (0, y, z), (P["plate_window_x"], P["plate_window_z"]), ((1, 0, 0), (0, -1, 0)))
        if key.startswith("P1"):
            shape = base.cut(shape, [base.through_tool((sx * P["skid_screw_x"], y, sz * P["skid_z"]), (0, 1, 0),
                                  base.P["t"], P["skid_clearance_d"]) for sx, sz in product((-1, 1), repeat=2)])
        result[key] = shape
        router[key] = base.router_face(shape, cq.Plane((0, y - base.P["t"] / 2, 0), (1, 0, 0), (0, -1, 0)))
    for sign, side in ((1, "Starboard"), (-1, "Port")):
        for pilots in (False, True):
            shape = base.side_panel(sign, pilots)
            for x, y in P["side_window_centers"]:
                shape = window(shape, (x, y, sign * base.P["side_center_z"]), P["side_window_size"], ((1, 0, 0), (0, 0, 1)))
            if pilots:
                result["P3_SidePanel_" + side] = shape
            elif sign == 1:
                router["P3_SidePanel"] = base.router_face(shape, cq.Plane((0, 12.7, 130), (1, 0, 0), (0, 0, 1)))
    for corner in base.P["corners"]:
        result["P4_CornerPanel_" + corner] = base.corner_panel(corner)
    origin, normal, width = base.corner_vectors("FS")
    router["P4_CornerPanel"] = base.router_face(base.corner_panel("FS", False), cq.Plane(origin, width, normal))
    for sign, side in ((1, "Fore"), (-1, "Aft")):
        result["P5_Bulkhead_" + side] = base.bulkhead(sign)
    router["P5_Bulkhead"] = base.router_face(base.bulkhead(1, False), cq.Plane((83.65, 12.7, 0), (0, 0, 1), (-1, 0, 0)))
    return result, router


def propeller_repair(original):
    """Reconstruct two bad repeated blade faces; keep original vendor STEP intact."""
    faces = original.Faces()
    bad = [i for i, face in enumerate(faces) if not face.isValid()]
    if not bad:
        return original, {"needed": False}
    if bad != [265, 268] or len(faces) != 290:
        raise ValueError(f"Unexpected T200 propeller revision; invalid faces {bad}")
    sewing = BRepBuilderAPI_Sewing(P["propeller_sewing_tol"])
    for index, face in enumerate(faces):
        if index in bad:
            face = faces[262].rotate((0, 0, 0), (1, 0, 0), -120 if index == 265 else 120)
        sewing.Add(face.wrapped)
    sewing.Perform()
    sewn = cq.Shape.cast(sewing.SewedShape())
    assert sewing.NbFreeEdges() == 0 and len(sewn.Shells()) == 1, "Propeller repair is not closed"
    repaired = cq.Solid.makeSolid(sewn.Shells()[0])
    assert repaired.isValid() and repaired.Shells()[0].Closed(), "Invalid repaired propeller"
    evidence = {"needed": True, "source_invalid_faces": bad, "donor_face": 262,
                "method": "Rigid copies of intact blade surface at +/-120 deg; sew original boundary topology",
                "sewing_tolerance_mm": P["propeller_sewing_tol"], "free_edges": sewing.NbFreeEdges(),
                "closed_shell": repaired.Shells()[0].Closed(), "valid": repaired.isValid(),
                "source_bbox": bbox(original), "repaired_bbox": bbox(repaired),
                "note": "Invalid source volume is not a valid mass reference. Full T200 mass remains supplier 0.427 kg."}
    repaired.exportBrep(str(VENDOR / "T200_Propeller_Repaired.brep"))
    return repaired, evidence


def screw(diameter, root_diameter, length, head_d, head_h, socket_af, grip, center, axis):
    """Under-head origin; +axis enters joint. Threads use a root cylinder."""
    head = cq.Solid.makeCylinder(head_d / 2, head_h, (0, 0, -head_h))
    head = cq.Workplane(obj=head).edges("%CIRCLE").fillet(min(0.35, head_h / 4)).val()
    shank = cq.Solid.makeCylinder(diameter / 2, min(grip, length))
    if length > grip:
        shank = shank.fuse(cq.Solid.makeCylinder(root_diameter / 2, length - grip, (0, 0, grip)))
    shape = head.fuse(shank)
    socket = cq.Workplane("XY").polygon(6, socket_af / math.cos(math.pi / 6)).extrude(head_h * 0.6).val().translate((0, 0, -head_h))
    shape = shape.cut(socket).clean()
    direction = base.unit(axis)
    xdir = (1, 0, 0) if abs(direction.x) < 0.9 else (0, 0, 1)
    return shape.located(cq.Plane(center, xdir, direction).location)


def washer(outer_d, inner_d, height, center, axis):
    return base.cylinder(outer_d, center, axis, height).cut(base.cylinder(inner_d, center, axis, height))


def shaped_handle():
    y0 = base.P["top_y"][1] + P["handle_pad_size"][1]
    z = P["handle_foot_z"]; r = P["handle_bend_r"]
    corner = P["handle_leg_top_y"]; top = P["handle_grip_y"]
    k = math.sqrt(0.5)
    path = cq.Wire.assembleEdges([
        cq.Edge.makeLine((0, y0, -z), (0, corner, -z)),
        cq.Edge.makeThreePointArc((0, corner, -z), (0, corner + r*k, -z + r - r*k), (0, top, -z + r)),
        cq.Edge.makeLine((0, top, -z+r), (0, top, z-r)),
        cq.Edge.makeThreePointArc((0, top, z-r), (0, corner+r*k, z-r+r*k), (0, corner, z)),
        cq.Edge.makeLine((0, corner, z), (0, y0, z)),
    ])
    profile = cq.Wire.makeCircle(P["handle_rod_r"], (0, y0, -z), (0, 1, 0))
    grip = cq.Solid.sweep(profile, [], path)
    pads = []
    px, py, pz = P["handle_pad_size"]
    for sign in (-1, 1):
        pad = rounded_box((-px/2, px/2), (y0-py, y0), (sign*z-pz/2, sign*z+pz/2), 4)
        pads.append(pad)
    shape = grip.fuse(*pads).clean()
    return base.cut(shape, [base.cylinder(4.9, (0, base.P["top_y"][1], sign*z), (0, 1, 0), 8)
                            for sign in (-1, 1)])


class Model:
    def __init__(self):
        self.assembly = cq.Assembly(name="ARGUS_V1_RevB_Detailed")
        self.parts = []
        self.meshes = {}
        self.notes = []
        self.vendor_repair = {}
        self.router = {}

    def add(self, name, shape, material, group, *, source="Custom Rev B", mass=None,
            included_in=None, location=None, mesh_key=None, explode=(0, 0, 0), mate=None):
        # Boolean operations return one-solid Compounds. Normalize them here;
        # STEP material export otherwise treats the wrapper as a subassembly
        # and drops the material on its unnamed child solid.
        solids=shape.Solids()
        assert len(solids)==1, f"Expected one physical solid per component: {name}"
        shape=solids[0]
        assert shape.isValid(), f"Invalid solid: {name}"
        assert all(s.Shells()[0].Closed() for s in shape.Solids()), f"Open shell: {name}"
        mat = MATERIALS[material]
        color = tuple(int(mat["color"][i:i+2], 16) / 255 for i in (1, 3, 5))
        loc = location or cq.Location()
        world = shape.moved(loc)
        if name.endswith("_T200_DuctAndFoot") and abs(loc.wrapped.Transformation().Value(2,1))<.5:
            # Bake the placement into standalone STEP geometry. A valid local
            # supplier duct can become invalid when STEP assembly rotations are
            # applied by an importer; checking only the local solid misses this.
            before=bbox(world);faces_before=len(world.Faces())
            repaired_path=VENDOR/(name+"_Healed.step")
            world.exportStep(str(repaired_path),write_pcurves=True)
            healed=cq.importers.importStep(str(repaired_path)).val().Solids()[0]
            if not healed.isValid():
                healed=healed.fix()
                healed.exportStep(str(repaired_path),write_pcurves=True)
                healed=cq.importers.importStep(str(repaired_path)).val().Solids()[0]
            assert healed.isValid() and all(s.Closed() for s in healed.Shells())
            delta=max(abs(a-b) for a,b in zip(before,bbox(healed)))
            assert delta<P["duct_normalization_bbox_tol"], f"Unexpected duct normalization deviation: {name}"
            self.notes.append(dict(part=name,method="Placed standalone STEP pcurve normalization; ShapeFix only if required",
                                   bbox_difference_mm=delta,faces_before=faces_before,faces_after=len(healed.Faces()),valid=True,closed=True))
            log("Repaired placed duct boundary wires: "+name)
            world=shape=healed.Solids()[0];loc=cq.Location();mesh_key=name
            source+="; placed cylindrical boundary wires healed"
        self.assembly.add(shape, name=name, loc=loc, color=cq.Color(*color, mat.get("alpha", 1)))
        volume_tol=P["propeller_volume_tol"] if name.endswith("_T200_Propeller") else None
        volume=world.Volume(volume_tol)
        if mass is None and included_in is None and mat["density"] is not None:
            mass = volume * mat["density"] / 1e9
        record = dict(name=name, shape=world, local_shape=shape, loc=loc, material=material, group=group,
                      source=source, mass_kg=mass, mass_included_in=included_in, bbox=bbox(world),
                      volume_mm3=volume, volume_integration_tolerance=volume_tol,
                      mesh_key=mesh_key or name, explode=explode, mate=mate)
        self.parts.append(record)
        return record


def build_frame(model):
    frame, model.router = frame_parts()
    for name, shape in frame.items():
        exp = (0, 100, 0) if name.startswith("P2") else ((0, -60, 0) if name.startswith("P1") else (0, 0, math.copysign(75, shape.Center().z)))
        model.add(name, shape, "HDPE", "frame", explode=exp)
    for sign, side in ((1, "Fore"), (-1, "Aft")):
        foam = base.foam_block(sign)
        cuts = [base.cylinder(2*P["foam_joint_relief_r"], (x, base.P["foam_y"][0]-1, z), (0, 1, 0),
                             P["foam_joint_relief_depth"]+1) for x, z in base.plate_joint_centers()]
        model.add("P6_Foam_"+side, base.cut(foam, cuts), "foam", "buoyancy", explode=(0, 160, 0))
    for sign, side in ((1, "Starboard"), (-1, "Port")):
        model.add("P7_Ballast_"+side, base.ballast_bar(sign), "lead", "ballast", explode=(0, -90, 0))
        lx, height, width = P["skid_size"]; z = sign*P["skid_z"]
        skid = rounded_box((-lx/2, lx/2), (-height, 0), (z-width/2, z+width/2), width/2-0.1)
        tools = []
        for sx in (-1, 1):
            x = sx*P["skid_screw_x"]
            tools += [base.cylinder(P["skid_clearance_d"], (x, -height-1, z), (0, 1, 0), height+2),
                      base.cylinder(P["skid_nut_recess_d"], (x, -height-1, z), (0, 1, 0), P["skid_nut_recess_depth"]+1)]
        model.add("P9_Skid_"+side, base.cut(skid, tools), "HDPE", "frame", explode=(0, -110, 0))
        if sign==1:
            model.router["P9_Skid_ThroughProfile"]=base.router_face(base.cut(skid,tools[:1]+tools[2:3]),cq.Plane((0,0,z),(1,0,0),(0,1,0)))
    model.add("P8_FormedHandle", shaped_handle(), "SS316", "hardware", source="Proposed formed handle; strength rating not established", explode=(0, 200, 0))


def build_thrusters(model):
    log("Importing manufacturer T200 and repairing its two defective blade faces...")
    path = ROOT / "vendor" / "T200.STEP"
    solids = cq.importers.importStep(str(path)).val().Solids()
    assert len(solids) == 21
    solids[13], model.vendor_repair = propeller_repair(solids[13])
    solids = [solid.translate(base.vec(P["source_t200_foot"])*-1) for solid in solids]
    part_names = ["StatorBase", "BaseInsert_1", "BaseInsert_2", "PottedStator", "Retainer",
                  "DuctAndFoot", "M3Insert_1", "M3Insert_2", "M3Insert_3", "M3Insert_4", "M6Insert",
                  "NoseCone", "NoseScrew", "Propeller", "PropellerScrew", "CoreScrew_1", "CoreScrew_2",
                  "DuctScrew_1", "DuctScrew_2", "DuctScrew_3", "DuctScrew_4"]
    for spec in base.P["thrusters"]:
        plane = cq.Plane(spec["foot"], base.unit(spec["nose"])*-1, base.unit(spec["n"]))
        placement = plane.location
        for index, (part_name, source) in enumerate(zip(part_names, solids)):
            local = source
            material = "PC" if index == 13 else ("PCGF" if index in (5, 11) else ("motor" if index in (0, 3, 4) else "SS316"))
            name = spec["name"] + "_T200_" + part_name
            model.add(name, local, material, "thrusters", source="Manufacturer T200.STEP" + ("; repaired blade topology" if index == 13 else ""),
                      included_in=spec["name"], location=placement, mesh_key="T200_"+part_name,
                      explode=tuple(95*v for v in spec["n"]), mate=spec["name"])
        # Every component stays at the actual source foot datum, including inserts.
        n = base.unit(spec["n"]); foot = base.vec(spec["foot"])
        lateral = n.cross(base.unit(spec["nose"])*-1)
        axial = base.unit(spec["nose"])*-1
        offsets = [(cq.Vector(0, 0, 0), "m6")]
        offsets += [(vector*sign*base.P["mount_pitch_radius"], "m3") for vector in (axial, lateral) for sign in (-1, 1)]
        for index, (offset, fastener) in enumerate(offsets):
            q = P[fastener]; underhead = foot+offset-n*(base.P["t"]+q["washer_h"])
            model.add(spec["name"]+f"_MountWasher_{index}", washer(q["washer_od"], q["washer_id"], q["washer_h"], underhead, n),
                      "SS316", "hardware", mate=spec["name"], explode=tuple(-60*v for v in spec["n"]))
            model.add(spec["name"]+f"_MountScrew_{index}_{fastener.upper()}x{q['length']:g}",
                      screw(q["d"], q["root_d"], q["length"], q["head_d"], q["head_h"], q["socket_af"],
                            base.P["t"]+q["washer_h"], underhead, n), "SS316", "hardware",
                      source="316 SS nominal fastener; cosmetic root threads", mate=spec["name"], explode=tuple(-85*v for v in spec["n"]))


def build_enclosures(model):
    for size in ("4", "3"):
        y = P["tube_y"][size]; cx = P["tube_center_x"][size]
        group = "electronics_housing" if size == "4" else "battery_housing"
        for kind in ("tube", "flange", "front", "rear"):
            shape = cq.importers.importStep(str(VENDOR / FILES[kind+size])).val()
            if kind == "tube":
                model.add(f"E{size}_AcrylicTube_300", shape.translate((cx+P["tube_length"]/2, y, 0)), "acrylic", group,
                          source=FILES[kind+size], included_in="E"+size)
            elif kind == "flange":
                for sign, end in ((1, "Front"), (-1, "Rear")):
                    origin = (cx+sign*(P["tube_length"]/2-P["flange_insertion"]), y, 0)
                    plane = cq.Plane(origin, (0, 0, 1), (sign, 0, 0))
                    model.add(f"E{size}_{end}_LockingFlange", shape, "aluminum", group, location=plane.location,
                              source=FILES[kind+size], included_in="E"+size, mesh_key="Flange"+size, explode=(sign*110, 0, 0), mate="E"+size)
            else:
                sign = 1 if kind == "front" else -1
                face_x = cx+sign*(P["tube_length"]/2+P["flange_length"]-P["flange_insertion"])
                plane = cq.Plane((face_x, y, 0), (0, 0, 1), (sign, 0, 0))
                model.add(f"E{size}_{kind.title()}_EndCap", shape, "acrylic" if kind == "front" else "aluminum", group,
                          location=plane.location, source=FILES[kind+size], included_in="E"+size, explode=(sign*150, 0, 0), mate="E"+size)
                # Locate actual manufacturer cap screw holes, not a guessed pattern.
                centers=set()
                for face in shape.Faces():
                    if face.geomType() != "CYLINDER":continue
                    cylinder=face._geomAdaptor().Cylinder();direction=cylinder.Axis().Direction();point=cylinder.Axis().Location()
                    if abs(direction.Z())>.99 and 1.4<cylinder.Radius()<1.8 and math.hypot(point.X(),point.Y())>30:
                        centers.add((round(point.X(),5),round(point.Y(),5)))
                q=P["m3"]; cap_top=bbox(shape)[5]
                assert len(centers)==6, f"Unexpected cap screw pattern {size} {kind}: {centers}"
                bolt_length=18 if size=="4" and kind=="front" else (16 if kind=="front" else 12)
                for index,(u,v) in enumerate(sorted(centers)):
                    start=plane.toWorldCoords((u,v,cap_top+q["washer_h"]))
                    axis=plane.zDir*-1
                    model.add(f"E{size}_{kind}_CapScrew_{index+1}_M3x{bolt_length}",
                              screw(q["d"],q["root_d"],bolt_length,q["head_d"],q["head_h"],q["socket_af"],
                                    cap_top+q["washer_h"],start,axis),"SS316","hardware",included_in="E"+size,mate="E"+size,explode=(sign*170,0,0))
                    model.add(f"E{size}_{kind}_CapWasher_{index+1}",washer(q["washer_od"],q["washer_id"],q["washer_h"],start,axis),
                              "SS316","hardware",included_in="E"+size,mate="E"+size,explode=(sign*160,0,0))
        # Installed/compressed liner geometry; the tube contacts its inner surface.
        for sign in (-1, 1):
            x = sign*base.P["bulkhead_center_x"]-base.P["t"]/2
            outside = P["tube_od"][size]+2*P["liner_radial_thickness"][size]
            liner = base.cylinder(outside, (x, y, 0), (1, 0, 0), base.P["t"])
            liner = liner.cut(base.cylinder(P["tube_od"][size], (x-1, y, 0), (1, 0, 0), base.P["t"]+2))
            model.add(f"E{size}_BulkheadLiner_{'Fore' if sign==1 else 'Aft'}", liner, "neoprene", "liners", mate="E"+size)


def build_frame_hardware(model):
    positions = []
    for x, z in base.plate_joint_centers():
        positions += [((x, 0, z), (0, 1, 0)), ((x, base.P["top_y"][1], z), (0, -1, 0))]
    for sx, sz in product((-1, 1), repeat=2):
        for y in base.P["bulkhead_side_joint_y"]:
            positions.append(((sx*90, y, sz*130), (0, 0, -sz)))
    for index, (point, axis) in enumerate(positions):
        model.add(f"Joint_{index+1:02}_No8x1_25", screw(P["frame_screw_nominal_d"], P["frame_screw_root_d"],
                  P["frame_screw_length"], P["frame_screw_head_d"], P["frame_screw_head_h"], 2.5, base.P["t"], point, axis),
                  "SS316", "hardware", source="#8 x 1-1/4 inch 316 SS; cosmetic thread root", mate="frame_joint")
    for sx, sz in product((-1, 1), repeat=2):
        q=P["skid_screw"]; x=sx*P["skid_screw_x"]; z=sz*P["skid_z"]
        head=(x, base.P["t"]+q["washer_h"], z)
        model.add(f"SkidBolt_{sx}_{sz}_M5x25", screw(q["d"], q["root_d"], q["length"], q["head_d"], q["head_h"],
                  q["socket_af"], 19.4, head, (0,-1,0)), "SS316", "hardware", mate="skid")
        model.add(f"SkidWasher_{sx}_{sz}", washer(q["washer_od"],q["washer_id"],q["washer_h"],head,(0,-1,0)),"SS316","hardware",mate="skid")
        nut=cq.Workplane("XY").polygon(6,P["skid_nut_af"]/math.cos(math.pi/6)).extrude(P["skid_nut_h"]).val()
        nut=nut.cut(cq.Solid.makeCylinder(2.1,P["skid_nut_h"]))
        model.add(f"SkidNut_{sx}_{sz}_M5",nut,"SS316","hardware",location=cq.Plane((x,-9.7,z),(1,0,0),(0,1,0)).location,mate="skid")
    for sz in (-1,1):
        q=P["m6"]; z=sz*65; head=(0,252.7-q["washer_h"],z)
        model.add(f"HandleBolt_{sz}_M6x20",screw(q["d"],q["root_d"],q["length"],q["head_d"],q["head_h"],q["socket_af"],14.3,head,(0,1,0)),"SS316","hardware",mate="handle")
        model.add(f"HandleWasher_{sz}",washer(q["washer_od"],q["washer_id"],q["washer_h"],head,(0,1,0)),"SS316","hardware",mate="handle")
    for sx,sz in product((-1,1),repeat=2):
        add_through_bolt(model,f"Foam_{sx}_{sz}",(sx*120,sz*80),295.4,252.7,55,"nylon",30)
    for sz in (-1,1):
        add_through_bolt(model,f"Ballast_{sz}",(0,sz*85),34.7,0,45,"SS316",18)


def add_through_bolt(model,name,xz,upper,lower,length,material,washer_od):
    x,z=xz;q=P["m6"]; head=(x,upper+q["washer_h"],z);axis=(0,-1,0)
    grip=upper-lower+2*q["washer_h"]
    model.add(name+f"_M6x{length}",screw(q["d"],q["root_d"],length,q["head_d"],q["head_h"],q["socket_af"],grip,head,axis),material,"hardware",mate=name)
    model.add(name+"_UpperWasher",washer(washer_od,q["washer_id"],q["washer_h"],head,axis),material,"hardware",mate=name)
    model.add(name+"_LowerWasher",washer(18,q["washer_id"],q["washer_h"],(x,lower,z),axis),material,"hardware",mate=name)
    nut=cq.Workplane("XY").polygon(6,10/math.cos(math.pi/6)).extrude(5).val().cut(cq.Solid.makeCylinder(2.5,5))
    model.add(name+"_M6Nut",nut,material,"hardware",location=cq.Plane((x,lower-q["washer_h"]-5,z),(1,0,0),(0,1,0)).location,mate=name)


def build_internals(model):
    tray=rounded_box(P["tray_x"],P["tray_y"],P["tray_z"],5)
    for x in (-92,-46,0,46,92):
        tray=tray.cut(base.cylinder(7,(x,152,-23),(0,1,0),5)).cut(base.cylinder(7,(x,152,23),(0,1,0),5))
    model.add("I4_RemovableElectronicsTray",tray,"ABS","internals",included_in="E4",source="Proposed mounting tray with ventilation holes",explode=(-180,0,0))
    # Provisional layout geometry is explicitly labeled; no fictitious supplier detail.
    for name,x,z,l,w,y,h in [("ComputeStack",-48,0,85,56,164,20),("CameraBoard",107,0,20,30,179,30)]:
        model.add("I4_"+name,base.box((x-l/2,x+l/2),(y,y+h),(z-w/2,z+w/2)),"FR4","internals",included_in="E4",source="Provisional electronics layout; replace with Electrical CAD",explode=(-180,0,0))
    for index in range(6):
        x=32+(index//3)*33; z=(index%3-1)*19
        model.add(f"I4_ESC_{index+1}",base.box((x-12,x+12),(158,166),(z-7,z+7)),"FR4","internals",included_in="E4",source="Provisional ESC layout envelope",explode=(-180,0,0))
    lens=base.cylinder(16,(117,187,0),(1,0,0),12)
    model.add("I4_CameraLens",lens,"motor","internals",included_in="E4",source="Optical envelope; camera selection retained from Rev A",explode=(-180,0,0))
    pack=base.cylinder(P["battery_d"],(P["battery_x"][0],67,0),(1,0,0),P["battery_x"][1]-P["battery_x"][0])
    model.add("I3_4S6P_BatteryPack",pack,"battery","internals",included_in="E3",explode=(-180,0,0))


def export_material_step(model, path):
    _, document=toCAF(model.assembly,True)
    material_tool=XCAFDoc_DocumentTool.MaterialTool_s(document.Main())
    labels={}
    for key,mat in MATERIALS.items():
        labels[key]=material_tool.AddMaterial(TCollection_HAsciiString(mat["name"]),
                      TCollection_HAsciiString(mat["status"]), (mat["density"] or 0)/1000,
                      TCollection_HAsciiString("g/cm^3"),TCollection_HAsciiString("mass density"))
    by_name={p["name"]:p for p in model.parts}
    iterator=TDF_ChildIterator(document.Main(),True); assigned=set()
    while iterator.More():
        label=iterator.Value(); attribute=TDataStd_Name()
        if label.FindAttribute(TDataStd_Name.GetID_s(),attribute):
            name=attribute.Get().ToExtString()
            if name in by_name:
                material_tool.SetMaterial(label,labels[by_name[name]["material"]]);assigned.add(name)
        iterator.Next()
    assert assigned==set(by_name), f"Missing material labels {set(by_name)-assigned}"
    writer=STEPCAFControl_Writer();writer.SetColorMode(True);writer.SetNameMode(True);writer.SetMaterialMode(True)
    Interface_Static.SetIVal_s("write.surfacecurve.mode",1)
    Interface_Static.SetIVal_s("write.stepcaf.subshapes.name",1)
    assert writer.Transfer(document,STEPControl_AsIs)
    assert writer.Write(str(path))==IFSelect_RetDone
    return len(assigned)


def write_bom(model):
    fields=["name","group","material","density_kg_m3","mass_kg","mass_included_in","source","status"]
    with (OUT/"ARGUS_V1_RevB_Materials_BOM.csv").open("w",newline="",encoding="utf-8-sig") as stream:
        writer=csv.DictWriter(stream,fields);writer.writeheader()
        for p in model.parts:
            mat=MATERIALS[p["material"]]
            writer.writerow(dict(name=p["name"],group=p["group"],material=mat["name"],density_kg_m3=mat["density"],
                  mass_kg=p["mass_kg"],mass_included_in=p["mass_included_in"],source=p["source"],status=mat["status"]))
    (OUT/"materials.json").write_text(json.dumps(MATERIALS,indent=2),encoding="utf-8")
    (OUT/"design_parameters.json").write_text(json.dumps({"RevA":base.P,"RevB":P},indent=2),encoding="utf-8")
    manifest=[{k:p[k] for k in ("name","material","group","mass_kg","mass_included_in","bbox","volume_mm3","volume_integration_tolerance","source")} for p in model.parts]
    (OUT/"component_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    budget=[]
    for p in model.parts:
        if p["mass_kg"] is not None:budget.append((p["name"],p["mass_kg"],"Net CAD volume x nominal material density"))
    for th in base.P["thrusters"]:budget.append((th["name"],.427,"Supplier complete T200 mass; internal leaves excluded"))
    for size in ("4","3"):budget.append(("E"+size,P["enclosure_assigned_mass"][size],"Rev A estimated complete enclosure budget incl internals and ports; +/-20%, not weighed"))
    with (OUT/"ARGUS_V1_RevB_Mass_Budget.csv").open("w",newline="",encoding="utf-8-sig") as stream:
        writer=csv.writer(stream);writer.writerow(("component_or_assembly","mass_kg","basis"));writer.writerows(budget)
        writer.writerow(("TOTAL",sum(row[1] for row in budget),"Includes purchased assemblies once"))


def export_part_step(part,path):
    mat=MATERIALS[part["material"]]
    rgb=[int(mat["color"][i:i+2],16)/255 for i in (1,3,5)]
    assy=cq.Assembly(name=part["name"]+"_Part")
    assy.add(part["shape"].Solids()[0],name=part["name"],color=cq.Color(*rgb,mat.get("alpha",1)))
    export_material_step(SimpleNamespace(assembly=assy,parts=[part]),path)


def write_viewer(model, metrics):
    instances=[]
    for p in model.parts:
        key=p["mesh_key"]
        if key not in model.meshes:
            vertices,triangles=p["local_shape"].tessellate(P["mesh_tol"],P["mesh_angle"])
            model.meshes[key]={"vertices":[round(v,5) for vertex in vertices for v in vertex.toTuple()],
                               "triangles":[i for face in triangles for i in face]}
        tr=p["loc"].wrapped.Transformation()
        matrix=[tr.Value(row,col) for row in range(1,4) for col in range(1,5)]+[0,0,0,1]
        mat=MATERIALS[p["material"]]
        instances.append(dict(name=p["name"],mesh=key,matrix=matrix,group=p["group"],material=mat["name"],
                  color=mat["color"],alpha=mat.get("alpha",1),source=p["source"],explode=p["explode"],status=mat["status"]))
    data=dict(meshes=model.meshes,instances=instances,metrics=metrics,thrusters=base.P["thrusters"],materials=MATERIALS)
    template=(ROOT/"detailed_viewer.html").read_text(encoding="utf-8")
    library=(ROOT/"vendor"/"three.min.js").read_text(encoding="utf-8")
    html=template.replace("__THREE_JS__",library).replace("__MODEL_JSON__",json.dumps(data,separators=(",",":")))
    (OUT/"ARGUS_V1_RevB_Interactive.html").write_text(html,encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True);(OUT/"parts").mkdir(exist_ok=True);(OUT/"drawings").mkdir(exist_ok=True)
    model=Model()
    log("Building proposed open frame and mounting interfaces...");build_frame(model)
    build_thrusters(model)
    log("Placing actual acrylic tubes, locking flanges and end caps...");build_enclosures(model)
    log("Adding frame fasteners and removable internal layout...");build_frame_hardware(model);build_internals(model)
    from detailed_ports import build_ports
    log("Adding rear port interfaces and vendor vent hardware...");build_ports(model, sys.modules[__name__])
    log(f"Constructed {len(model.parts)} components. Exporting assembly with physical material records...")
    count=export_material_step(model,OUT/"ARGUS_V1_RevB_Detailed.step")
    write_bom(model)
    for name,face in model.router.items():cq.exporters.exportDXF(face,str(OUT/"drawings"/(name+".dxf")),doc_units=4)
    (OUT/"drawing_manifest.json").write_text(json.dumps({name:{"area_mm2":f.Area(),"wires":len(f.Wires()),"bbox":bbox(f)} for name,f in model.router.items()},indent=2),encoding="utf-8")
    seen=set()
    for p in model.parts:
        if p["name"].startswith("P"):
            key=p["name"].split("_")[0]
            if key not in seen:
                export_part_step(p,OUT/"parts"/(p["name"]+".step"));seen.add(key)
    # Geometry and mass validation is completed by the validation function below.
    metrics=validate(model)
    metrics["material_labels_written"]=count
    (OUT/"validation.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    (OUT/"vendor_propeller_repair.json").write_text(json.dumps(model.vendor_repair,indent=2),encoding="utf-8")
    (OUT/"placed_geometry_repairs.json").write_text(json.dumps(model.notes,indent=2),encoding="utf-8")
    (OUT/"port_layout.json").write_text(json.dumps(model.port_layout,indent=2),encoding="utf-8")
    log("Building offline interactive review viewer...");write_viewer(model,metrics)
    log(json.dumps({k:v for k,v in metrics.items() if k in ("component_count","mass_kg","cg_mm","envelope_xyz_mm","passed")},indent=2))
    assert metrics["passed"], "See detailed/validation.json for unresolved checks"


def validate(model):
    log("Checking actual-solid clearances and assembly interfaces...")
    bounds=bbox(model.assembly.toCompound())
    collisions=[];tested=0;skipped_vendor=0;seal_contacts=[]
    for a,b in combinations(model.parts,2):
        ba,bb=a["bbox"],b["bbox"]
        if any(min(ba[i+3],bb[i+3])-max(ba[i],bb[i])<=P["tol"] for i in range(3)):continue
        # Internal fit of the supplier motor assembly is outside this integration
        # model. Check each T200 against every external component instead.
        if a["group"]==b["group"]=="thrusters" and a["mate"]==b["mate"]:
            skipped_vendor+=1;continue
        if a["group"]==b["group"]=="ports" and a["mate"]==b["mate"]:
            skipped_vendor+=1;continue
        tested+=1
        volume=a["shape"].intersect(b["shape"]).Volume()
        if frozenset((a["name"],b["name"])) in getattr(model,"expected_contact_pairs",set()):
            seal_contacts.append({"a":a["name"],"b":b["name"],"uncompressed_seal_intersection_mm3":volume});continue
        if volume>P["collision_mm3"]:
            item={"a":a["name"],"b":b["name"],"mm3":volume};collisions.append(item);log("INTERFERENCE "+json.dumps(item))
        if tested%100==0:log(f"Checked {tested} potentially overlapping component pairs...")
    service=[]
    for size in ("4","3"):
        cap=next(p["shape"] for p in model.parts if p["name"]==f"E{size}_Rear_EndCap")
        # Include end-cap tabs: use the exact cap silhouette extruded to rear.
        zspan=max(abs(bbox(cap)[2]),abs(bbox(cap)[5]))
        y=P["tube_y"][size];rad=max(zspan,P["tube_od"][size]/2)
        keepout=base.cylinder(2*rad,(-320,y,0),(1,0,0),bbox(cap)[0]+320)
        bad=[]
        for p in model.parts:
            if p["group"] not in ("frame","thrusters"):continue
            b=p["bbox"];k=bbox(keepout)
            if any(min(b[i+3],k[i+3])-max(b[i],k[i])<=P["tol"] for i in range(3)):continue
            v=keepout.intersect(p["shape"]).Volume()
            if v>P["collision_mm3"]:bad.append({"part":p["name"],"mm3":v})
        service.append({"enclosure":size,"conservative_radius_mm":rad,"collisions":bad})
    distances={}
    sides=[p for p in model.parts if p["name"].startswith("P3_")]
    for th in base.P["thrusters"][:4]:
        shapes=[p["shape"] for p in model.parts if p["group"]=="thrusters" and p["mate"]==th["name"]]
        distances[th["name"]]=min(cq.Compound.makeCompound(shapes).distance(p["shape"]) for p in sides)
    mass=sum(p["mass_kg"] or 0 for p in model.parts)
    moment=cq.Vector(0,0,0)
    for p in model.parts:
        if p["mass_kg"] is not None:moment+=p["shape"].Center()*p["mass_kg"]
    for th in base.P["thrusters"]:
        motor=cq.Compound.makeCompound([p["shape"] for p in model.parts if p["group"]=="thrusters" and p["mate"]==th["name"]])
        mass+=.427;moment+=motor.Center()*.427
    for size in ("4","3"):
        value=P["enclosure_assigned_mass"][size];mass+=value
        moment+=cq.Vector(P["tube_center_x"][size],P["tube_y"][size],0)*value
    cg=(moment*(1/mass)).toTuple()
    hdpe=sum(p["mass_kg"] or 0 for p in model.parts if p["material"]=="HDPE")
    report=dict(component_count=len(model.parts),solid_count=sum(len(p["shape"].Solids()) for p in model.parts),
        sum_solid_volumes_mm3=sum(p["volume_mm3"] for p in model.parts),envelope_xyz_mm=[bounds[i+3]-bounds[i] for i in range(3)],bbox=bounds,
        mass_kg=mass,hdpe_mass_kg=hdpe,cg_mm=cg,interference_pairs_tested=tested,vendor_internal_pairs_excluded=skipped_vendor,
        collisions=collisions,expected_uncompressed_seal_contacts=seal_contacts,service_keepouts=service,horizontal_side_clearance_mm=distances,
        purchased_mass_policy="T200 supplier mass 0.427 kg each. Rev A estimated electronics enclosure 1.99 kg and battery enclosure 2.07 kg (+/-20%); internals, ports and enclosure fasteners included once. CG uses geometric T200 centers and assumed enclosure centers, not measured mass distributions.",
        limitations=["Frame cutouts and handle/skids are proposed; structural verification is pending.",
                     "Thread helices are simplified to root cylinders; nominal thread sizes in BOM.",
                     "Enclosure O-rings, locking cords, retention straps and final cable routing still require integration.",
                     "6.5 mm cable fittings are proposed interface solids because public vendor CAD has open shells. Internal cable seals and final cable-size selection are not resolved.",
                     "CW/CCW propeller allocation and provisional internal electronics require subteam confirmation."],
        passed=not collisions and not any(s["collisions"] for s in service) and 120<cg[1]<140)
    log(f"Mass {mass:.4f} kg; CG {cg}; {len(collisions)} interference pairs.")
    return report


if __name__=="__main__":
    status=0
    try:main()
    except KeyboardInterrupt:traceback.print_exc();status=130
    except Exception:traceback.print_exc();status=1
    sys.stdout.flush();sys.stderr.flush()
    if os.name=="nt":os._exit(status)
    raise SystemExit(status)
