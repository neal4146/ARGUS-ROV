"""Tessellate the Rev B / Rev C frame sketch groups to compact JSON meshes for the web viewer.
CAD coordinates (mm, X forward, Y up, Z starboard) are written as-is."""
import base64, json, sys
from pathlib import Path
import numpy as np
import build_revC_frame_sketch as rc

base = rc.base
OUT = rc.OUT / "viewer"


def pack(shapes, tol=0.08, ang=0.15):
    parts = []
    for name, s in shapes.items():
        verts, tris = s.tessellate(tol, ang)
        p = np.array([(v.x, v.y, v.z) for v in verts], dtype=np.float32)
        i = np.array(tris, dtype=np.uint32).ravel()
        parts.append({"name": name, "pos": base64.b64encode(p.tobytes()).decode(),
                      "idx": base64.b64encode(i.tobytes()).decode()})
    return {"parts": parts}


def main():
    revc = {"P1": rc.bottom_plate_c(), "P2": rc.top_plate_c(), "P3s": rc.side_panel_c(1), "P3p": rc.side_panel_c(-1),
            "P5f": rc.cradle_c(1), "P5a": rc.cradle_c(-1), "P9s": rc.skid(1), "P9p": rc.skid(-1)}
    for c in base.P["corners"]:
        revc["P4" + c] = base.corner_panel(c)
    revb = rc.revb_frame()
    revb.update({"P9s": rc.skid(1), "P9p": rc.skid(-1)})
    groups = {
        "revc_frame": revc,
        "revb_frame": revb,
        "revc_collars": {f"{n}{s}": rc.collar(n, s) for n in rc.TUBES for s in (1, -1)},
        "tubes": {n: rc.tube(n) for n in rc.TUBES},
        "thrusters": {sp["name"]: base.t200(sp["foot"], sp["n"], sp["nose"]) for sp in base.P["thrusters"]},
        "foam": {f"f{s}": base.foam_block(s) for s in (1, -1)},
        "ballast": {f"b{s}": base.ballast_bar(s) for s in (1, -1)},
    }
    for g, shapes in groups.items():
        path = OUT / f"{g}.json"
        path.write_text(json.dumps(pack(shapes), separators=(",", ":")))
        print(g, round(path.stat().st_size / 1e6, 2), "MB", flush=True)


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    __import__("os")._exit(0)
