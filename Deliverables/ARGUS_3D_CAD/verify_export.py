"""Independent import and integrity check of the exported mechanical STEP."""
from pathlib import Path
import json
import os
import sys
import time
import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

base = Path(__file__).resolve().parent
folder = base if len(sys.argv) == 1 or sys.argv[1] == "6" else base / "4Thruster_Fallback"
count = 6 if folder == base else 4
report_path = folder / "geometry_validation.json"
report = json.loads(report_path.read_text())
step = folder / f"ARGUS_{count}Thruster_Assembly.step"
start = time.monotonic()
print(f"Importing {step.name}", flush=True)
shape = cq.importers.importStep(str(step)).val()
solids = shape.Solids()
invalid = [i for i,s in enumerate(solids) if not s.isValid()]
b = Bnd_Box()
BRepBndLib.AddOptimal_s(shape.wrapped,b,False,False)
bound = list(b.Get())
dimensions = [bound[i+3]-bound[i] for i in range(3)]
result = dict(step_file=step.name, step_bytes=step.stat().st_size,
    imported_solids=len(solids), expected_solids=report["solid_count"],
    invalid_imported_solids=invalid, envelope_xyz_mm=dimensions,
    max_envelope_difference_mm=max(abs(a-b) for a,b in zip(dimensions,report["envelope_xyz_mm"])),
    elapsed_seconds=round(time.monotonic()-start,2))
result["passed"] = not invalid and len(solids)==report["solid_count"] and result["max_envelope_difference_mm"] < .01
report["step_round_trip"] = result
report_path.write_text(json.dumps(report,indent=2))
print(json.dumps(result,indent=2),flush=True)
assert result["passed"], "STEP round-trip check failed"
sys.stdout.flush()
sys.stderr.flush()
if os.name == "nt":
    os._exit(0)  # Same isolated Windows dependency-teardown workaround as builder.
