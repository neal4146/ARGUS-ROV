"""ARGUS V1 Rev E: independent plate-bending strength check of P2_TopLoop and P1_BottomLadder (12.7 mm HDPE).

Mindlin-Reissner plate FE, written from scratch (numpy only, no scipy):
  * 4-node bilinear quads on a uniform square grid, DOF per node = (w, psi_x, psi_y)
    psi = section slopes (psi -> dw/dx, dw/dy in the thin limit); gamma = grad(w) - psi; kappa = sym grad(psi)
  * selective reduced integration: bending 2x2 Gauss, transverse shear 1x1 (k = 5/6)
  * the part is rasterised at h = 5 mm: an element exists if its centre is inside outline - windows - slots.
    Bolt/screw holes (D4.8 .. D6.6) are smaller than an element and are ignored (treated as solid);
    loads and supports are applied as patches of the nodes around each hole.
  * nodes are numbered column by column (X index), so K is block tridiagonal; solved by an exact
    block Cholesky (direct, no iteration), residual reported.
  * bending stress at element centres: sigma = 6 M / t^2, surface von Mises.

Run with the Deliverables/ARGUS_3D_CAD/.venv python, cwd = v1/cad.
Outputs: revE_cage_sketch/strength_fe.json, strength_fe_LC1.png, strength_fe_LC2.png
"""
from pathlib import Path
import json
import math
import os
import time

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".review_cache"))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.tri import Triangulation
import shapely
from shapely.ops import unary_union

import build_revE_cage_sketch as re_

OUT = ROOT / "revE_cage_sketch"
DATE = "2026-11-30"

H = 5.0                       # element size, mm
T = 12.7                      # plate thickness, mm
HDPE = {"E": 800.0, "nu": 0.46, "yield": 22.0, "allow_long_term": 7.0}
KAPPA = 5.0 / 6.0
W_DESIGN = 388.0              # N, 3 x vehicle weight (v1/calc/pdr_checks_results.txt)
PULLOUT_ALLOW = 400.0         # N, conservative #8 screw, 19 mm engagement in HDPE edge
R_SCREW = 4.0                 # D8 screw-head patch
R_WASHER = 8.0                # D16 washer patch
R_EXCL = 10.0                 # stress exclusion radius around load / support patch centres
JOINT_USES = ("joint_side", "joint_corner", "joint_cradle")


# ======================================================================= element
def element_matrices(h, E, nu, t, kappa=KAPPA):
    """Q4 Mindlin element on an h x h square. Node order (-1,-1), (1,-1), (1,1), (-1,1); DOF (w, psi_x, psi_y)."""
    D = E * t ** 3 / (12 * (1 - nu ** 2))
    Db = D * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    G = E / (2 * (1 + nu))
    Ds = kappa * G * t * np.eye(2)
    xn = np.array([-1.0, 1.0, 1.0, -1.0])
    yn = np.array([-1.0, -1.0, 1.0, 1.0])

    def shp(xi, eta):
        N = 0.25 * (1 + xi * xn) * (1 + eta * yn)
        dx = 0.25 * xn * (1 + eta * yn) * 2 / h
        dy = 0.25 * yn * (1 + xi * xn) * 2 / h
        return N, dx, dy

    def Bb(xi, eta):
        _, dx, dy = shp(xi, eta)
        B = np.zeros((3, 12))
        B[0, 1::3] = dx                 # kxx = dpsi_x/dx
        B[1, 2::3] = dy                 # kyy = dpsi_y/dy
        B[2, 1::3] = dy                 # kxy = dpsi_x/dy + dpsi_y/dx
        B[2, 2::3] = dx
        return B

    def Bs(xi, eta):
        N, dx, dy = shp(xi, eta)
        B = np.zeros((2, 12))
        B[0, 0::3] = dx
        B[0, 1::3] = -N
        B[1, 0::3] = dy
        B[1, 2::3] = -N
        return B

    detJ = h * h / 4
    g = 1 / math.sqrt(3)
    Kb = sum(Bb(a, b).T @ Db @ Bb(a, b) * detJ for a in (-g, g) for b in (-g, g))
    Ks = Bs(0, 0).T @ Ds @ Bs(0, 0) * detJ * 4.0
    K = Kb + Ks
    return {"K": 0.5 * (K + K.T), "Db": Db, "Bb0": Bb(0, 0), "D": D, "G": G}


# ======================================================================= model on a grid
class GridPlate:
    """Plate made of the active cells of a uniform grid. Nodes numbered X-column by X-column."""

    def __init__(self, active, x0, y0, h, E, nu, t):
        self.active = np.asarray(active, bool)          # (nex, ney)
        self.x0, self.y0, self.h, self.t = x0, y0, h, t
        self.E, self.nu = E, nu
        self.el = element_matrices(h, E, nu, t)
        nex, ney = self.active.shape
        ei, ej = np.nonzero(self.active)
        self.ei, self.ej = ei, ej
        nact = np.zeros((nex + 1, ney + 1), bool)
        for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
            nact[ei + di, ej + dj] = True
        ni, nj = np.nonzero(nact)                       # row-major: sorted by i then j
        self.ni, self.nj = ni, nj
        self.nid = -np.ones(nact.shape, int)
        self.nid[ni, nj] = np.arange(len(ni))
        self.nn = len(ni)
        self.ndof = 3 * self.nn
        self.xn = x0 + ni * h
        self.yn = y0 + nj * h
        self.conn = np.stack([self.nid[ei, ej], self.nid[ei + 1, ej], self.nid[ei + 1, ej + 1],
                              self.nid[ei, ej + 1]], axis=1)
        self.xc = x0 + (ei + 0.5) * h
        self.yc = y0 + (ej + 0.5) * h
        # blocks = node columns
        cols = np.unique(ni)
        assert np.all(np.diff(cols) == 1), "grid columns must be contiguous"
        self.col0 = cols[0]
        self.nb = len(cols)
        self.blk_of_node = ni - self.col0
        self.blk_start = np.searchsorted(self.blk_of_node, np.arange(self.nb + 1)) * 3
        self._assemble()

    def edofs(self):
        c = self.conn
        return np.stack([3 * c[:, a] + k for a in range(4) for k in range(3)], axis=1)   # (ne, 12)

    def _assemble(self):
        ed = self.edofs()
        Ke = self.el["K"]
        r = np.repeat(ed, 12, axis=1).ravel()
        c = np.tile(ed, (1, 12)).ravel()
        v = np.tile(Ke.ravel(), len(ed))
        bs = self.blk_start
        br = np.searchsorted(bs, r, side="right") - 1
        bc = np.searchsorted(bs, c, side="right") - 1
        sizes = np.diff(bs)
        self.A = [np.zeros((s, s)) for s in sizes]
        self.B = [np.zeros((sizes[b + 1], sizes[b])) for b in range(self.nb - 1)]   # K(block b+1, block b)
        same = br == bc
        low = br == bc + 1
        for b in range(self.nb):
            m = same & (br == b)
            np.add.at(self.A[b], (r[m] - bs[b], c[m] - bs[b]), v[m])
            if b < self.nb - 1:
                m = low & (bc == b)
                np.add.at(self.B[b], (r[m] - bs[b + 1], c[m] - bs[b]), v[m])

    def matvec(self, u):
        out = np.zeros(self.ndof)
        bs = self.blk_start
        for b in range(self.nb):
            sl = slice(bs[b], bs[b + 1])
            out[sl] += self.A[b] @ u[sl]
            if b < self.nb - 1:
                sn = slice(bs[b + 1], bs[b + 2])
                out[sn] += self.B[b] @ u[sl]
                out[sl] += self.B[b].T @ u[sn]
        return out

    def solve(self, F, fixed):
        """Direct block-Cholesky solve of K u = F with u[fixed] = 0. Returns u, reactions R = K u - F."""
        free = np.ones(self.ndof, bool)
        free[fixed] = False
        bs = self.blk_start
        fl = [np.nonzero(free[bs[b]:bs[b + 1]])[0] for b in range(self.nb)]
        L, C, y = [], [None], []
        for b in range(self.nb):
            Ab = self.A[b][np.ix_(fl[b], fl[b])].copy()
            fb = F[bs[b]:bs[b + 1]][fl[b]].copy()
            if b > 0:
                Bb = self.B[b - 1][np.ix_(fl[b], fl[b - 1])]
                Cb = np.linalg.solve(L[b - 1], Bb.T).T          # Bb L^-T
                C.append(Cb)
                Ab -= Cb @ Cb.T
                fb -= Cb @ y[b - 1]
            try:
                Lb = np.linalg.cholesky(0.5 * (Ab + Ab.T))
            except np.linalg.LinAlgError as exc:
                raise RuntimeError(f"stiffness not positive definite at block {b}: mechanism / bad supports") from exc
            L.append(Lb)
            y.append(np.linalg.solve(Lb, fb))
        x = [None] * self.nb
        for b in range(self.nb - 1, -1, -1):
            rhs = y[b] if b == self.nb - 1 else y[b] - C[b + 1].T @ x[b + 1]
            x[b] = np.linalg.solve(L[b].T, rhs)
        u = np.zeros(self.ndof)
        for b in range(self.nb):
            u[bs[b]:bs[b + 1]][fl[b]] = x[b]
        Ku = self.matvec(u)
        R = Ku - F
        res = np.linalg.norm(R[free]) / max(np.linalg.norm(F[free]), 1e-30)
        return u, R, float(res)

    # ---- helpers
    def nodes_within(self, x, y, r):
        d = np.hypot(self.xn - x, self.yn - y)
        idx = np.nonzero(d <= r + 1e-9)[0]
        return idx if len(idx) else np.array([int(np.argmin(d))])

    def element_results(self, u):
        ed = self.edofs()
        ue = u[ed]                                            # (ne, 12)
        kap = ue @ self.el["Bb0"].T                           # (ne, 3) centre curvatures
        M = kap @ self.el["Db"].T                             # (ne, 3) Mx, My, Mxy  (N mm / mm)
        s = 6 * M / self.t ** 2
        vm = np.sqrt(s[:, 0] ** 2 - s[:, 0] * s[:, 1] + s[:, 1] ** 2 + 3 * s[:, 2] ** 2)
        w = ue[:, 0::3]
        hg = 0.25 * (w[:, 0] - w[:, 1] + w[:, 2] - w[:, 3])  # w hourglass amplitude per element
        return {"M": M, "sigma": s, "vm": vm, "hourglass": hg}


def rect_load(model, x0, x1, y0, y1, P):
    """Consistent nodal forces of a total force P spread uniformly over [x0,x1] x [y0,y1]."""
    F = np.zeros(model.ndof)
    q = P / ((x1 - x0) * (y1 - y0))
    h = model.h

    def lin_int(a, b):  # integrals of (1-s) and s over s in [a,b] (local 0..1), times h
        return ((b - a) - (b * b - a * a) / 2) * h, ((b * b - a * a) / 2) * h

    for e in range(len(model.ei)):
        ex0, ey0 = model.xc[e] - h / 2, model.yc[e] - h / 2
        ax, bx = max(x0, ex0), min(x1, ex0 + h)
        ay, by = max(y0, ey0), min(y1, ey0 + h)
        if bx <= ax or by <= ay:
            continue
        Ix = lin_int((ax - ex0) / h, (bx - ex0) / h)
        Iy = lin_int((ay - ey0) / h, (by - ey0) / h)
        f = q * np.array([Ix[0] * Iy[0], Ix[1] * Iy[0], Ix[1] * Iy[1], Ix[0] * Iy[1]])
        np.add.at(F, 3 * model.conn[e], f)
    return F


# ======================================================================= validation
def validate():
    a, E, nu = 300.0, 800.0, 0.3
    n = int(round(a / H))
    m = GridPlate(np.ones((n, n), bool), 0.0, 0.0, H, E, nu, T)
    D = m.el["D"]
    tol = 1e-6
    on_x = (np.abs(m.xn) < tol) | (np.abs(m.xn - a) < tol)
    on_y = (np.abs(m.yn) < tol) | (np.abs(m.yn - a) < tol)
    bnd = np.nonzero(on_x | on_y)[0]
    fixed_soft = 3 * bnd
    fixed_hard = np.concatenate([3 * bnd, 3 * np.nonzero(on_x)[0] + 2, 3 * np.nonzero(on_y)[0] + 1])
    c = int(m.nid[n // 2, n // 2])
    q = 0.01
    P = 100.0
    F_q = np.zeros(m.ndof)
    np.add.at(F_q, 3 * m.conn.ravel(), q * H * H / 4)
    F_p = rect_load(m, a / 2 - H / 2, a / 2 + H / 2, a / 2 - H / 2, a / 2 + H / 2, P)
    ref_q = 0.00406 * q * a ** 4 / D
    ref_p = 0.01160 * P * a ** 2 / D
    # Mindlin (hard SS) UDL centre deflection = Kirchhoff + Marcus moment / (k G t)  (Wang/Reddy/Lee relation)
    marcus = 2 * 0.0479 * q * a ** 2 / (1 + nu)
    ref_q_mindlin = ref_q + marcus / (KAPPA * m.el["G"] * T)
    out = {"plate": "simply supported square 300 x 300 x 12.7, E 800, nu 0.3, mesh 60 x 60 (h 5 mm)",
           "D_Nmm": round(D, 1), "dof": m.ndof}
    for bc, fx in (("hard_SS", fixed_hard), ("soft_SS", fixed_soft)):
        uq, Rq, resq = m.solve(F_q, fx)
        up, Rp, resp = m.solve(F_p, fx)
        wq, wp = uq[3 * c], up[3 * c]
        out[bc] = {
            "a_uniform_pressure": {"q_MPa": q, "w_fe_mm": round(wq, 5), "w_timoshenko_mm": round(ref_q, 5),
                                   "error_pct": round(100 * (wq / ref_q - 1), 2),
                                   "w_mindlin_exact_mm": round(ref_q_mindlin, 5),
                                   "error_vs_mindlin_pct": round(100 * (wq / ref_q_mindlin - 1), 2),
                                   "reaction_sum_N": round(float(Rq[fx].sum()), 3), "residual": resq},
            "b_centre_load": {"P_N": P, "spread": "uniform over one 5 x 5 mm element area at the centre",
                              "w_fe_mm": round(wp, 5), "w_timoshenko_mm": round(ref_p, 5),
                              "error_pct": round(100 * (wp / ref_p - 1), 2),
                              "reaction_sum_N": round(float(Rp[fx].sum()), 3), "residual": resp},
        }
    out["note"] = ("Timoshenko values are Kirchhoff (thin-plate); a Mindlin plate is ~1 % more flexible here "
                   "(shear), so a small positive error is expected. hard_SS (w = 0 and edge-tangent slope = 0) "
                   "is the Mindlin equivalent of the Kirchhoff SS edge; soft_SS (w = 0 only) shown for reference.")
    return out


# ======================================================================= parts
def raster(part, h=H):
    """Active cells: centre inside outline - windows - slots (holes ignored = solid)."""
    big = [c.poly for c in part.cuts if c.kind != "hole"]
    poly = part.outline.difference(unary_union(big)) if big else part.outline
    x0, y0, x1, y1 = part.outline.bounds
    nex, ney = int(round((x1 - x0) / h)), int(round((y1 - y0) / h))
    xc = x0 + (np.arange(nex) + 0.5) * h
    yc = y0 + (np.arange(ney) + 0.5) * h
    X, Y = np.meshgrid(xc, yc, indexing="ij")
    act = shapely.contains_xy(poly, X, Y)
    return act, x0, y0, poly


def connectivity(active):
    """Number of edge-connected components and number of corner-only cell contacts."""
    nex, ney = active.shape
    lab = -np.ones(active.shape, int)
    k = 0
    for i0, j0 in zip(*np.nonzero(active)):
        if lab[i0, j0] >= 0:
            continue
        stack = [(i0, j0)]
        lab[i0, j0] = k
        while stack:
            i, j = stack.pop()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = i + di, j + dj
                if 0 <= a < nex and 0 <= b < ney and active[a, b] and lab[a, b] < 0:
                    lab[a, b] = k
                    stack.append((a, b))
        k += 1
    a = active
    c1 = a[:-1, :-1] & a[1:, 1:] & ~a[1:, :-1] & ~a[:-1, 1:]
    c2 = a[:-1, 1:] & a[1:, :-1] & ~a[:-1, :-1] & ~a[1:, 1:]
    return k, int(c1.sum() + c2.sum())


def joint_holes(part):
    return [c for c in part.cuts if c.kind == "hole" and c.info.get("use") in JOINT_USES]


def describe(x, y, part):
    """Short location text: nearest hole (if within 15 mm) or plain coordinates."""
    best = None
    for c in part.cuts:
        if c.kind == "hole":
            d = math.hypot(c.info["x"] - x, c.info["z"] - y)
            if best is None or d < best[0]:
                best = (d, c)
    txt = f"X {x:+.1f}, Z {y:+.1f}"
    if best and best[0] <= 15:
        txt += f" ({best[0]:.1f} mm from {best[1].name} {best[1].info['use']} at ({best[1].info['x']:g}, {best[1].info['z']:g}))"
    return txt


def run_case(case, part, h=H, plot=True, r_sup=R_SCREW, contact=False):
    E, nu = HDPE["E"], HDPE["nu"]
    act, x0, y0, rpoly = raster(part, h)
    m = GridPlate(act, x0, y0, h, E, nu, T)
    F = np.zeros(m.ndof)
    joints = joint_holes(part)
    assert len(joints) == 20, len(joints)
    patches_load, patches_sup, centres = [], [], []
    if case == "LC1":
        handles = [c for c in part.cuts if c.kind == "hole" and c.info.get("use") == "handle_bolt"]
        assert len(handles) == 2
        for c in handles:
            idx = m.nodes_within(c.info["x"], c.info["z"], R_WASHER)
            F[3 * idx] += (W_DESIGN / 2) / len(idx)
            patches_load.append((c, idx))
            centres.append((c.info["x"], c.info["z"]))
        fixed_nodes = []
        for c in joints:
            idx = m.nodes_within(c.info["x"], c.info["z"], r_sup)
            patches_sup.append((c, idx))
            fixed_nodes.append(idx)
            centres.append((c.info["x"], c.info["z"]))
        fixed_nodes = np.unique(np.concatenate(fixed_nodes))
    else:
        for c in joints:
            idx = m.nodes_within(c.info["x"], c.info["z"], R_SCREW)
            F[3 * idx] += (-W_DESIGN / 20) / len(idx)
            patches_load.append((c, idx))
            centres.append((c.info["x"], c.info["z"]))
        tol = 1e-6
        sel = (np.abs(m.xn) <= 115 + tol) & (np.abs(m.yn) >= 96 - tol) & (np.abs(m.yn) <= 114 + tol)
        fixed_nodes = np.nonzero(sel)[0]
        for s in (1, -1):
            idx = fixed_nodes[np.sign(m.yn[fixed_nodes]) == s]
            patches_sup.append(({"name": f"skid_{'S' if s > 0 else 'P'}", "z": s * 105.0}, idx))
        centres += [(0.0, 105.0), (0.0, -105.0)]
    contact_info = None
    if case == "LC2" and contact:
        fixed_nodes, contact_info = contact_iterate(m, F, part, fixed_nodes)
        patches_sup = [(c, np.intersect1d(idx, fixed_nodes)) for c, idx in patches_sup]
    fixed = 3 * fixed_nodes
    t0 = time.time()
    u, R, res = m.solve(F, fixed)
    t_solve = time.time() - t0
    er = m.element_results(u)
    w = u[0::3]
    # ---- deflection
    iw = int(np.argmax(np.abs(w)))
    # ---- stress
    vm = er["vm"]
    dmin = np.full(len(vm), np.inf)
    for (cx, cy) in centres:
        dmin = np.minimum(dmin, np.hypot(m.xc - cx, m.yc - cy))
    excl = dmin <= R_EXCL
    i_all = int(np.argmax(vm))
    vm_ex = np.where(excl, -1, vm)
    i_ex = int(np.argmax(vm_ex))
    res_case = {
        "case": case, "part": part.name, "mesh_h_mm": h, "elements": int(len(m.ei)), "nodes": int(m.nn), "dof": int(m.ndof),
        "raster_area_mm2": round(float(act.sum()) * h * h, 0), "true_area_mm2": round(part.material.area, 0),
        "solver": "direct block Cholesky", "relative_residual": res, "solve_s": round(t_solve, 2),
        "load_total_N": round(float(F[0::3].sum()), 3), "reaction_total_N": round(float(R[fixed].sum()), 3),
        "max_deflection_mm": round(float(w[iw]), 3),
        "max_deflection_at": describe(m.xn[iw], m.yn[iw], part),
        "max_vm_MPa": round(float(vm[i_all]), 2), "max_vm_at": describe(m.xc[i_all], m.yc[i_all], part),
        "max_vm_excl_patches_MPa": round(float(vm[i_ex]), 2),
        "max_vm_excl_patches_at": describe(m.xc[i_ex], m.yc[i_ex], part),
        "excl_rule": f"element centres within {R_EXCL:g} mm of any load or support patch centre",
        "hourglass_max_mm": round(float(np.max(np.abs(er["hourglass"]))), 5),
        "support_patch_radius_mm": r_sup,
    }
    if contact_info:
        res_case["contact"] = contact_info
    for key, s in (("all", vm[i_all]), ("excl", vm[i_ex])):
        res_case[f"margin_{key}"] = {"vs_yield_22": {"factor": round(HDPE["yield"] / s, 2),
                                                     "MS": round(HDPE["yield"] / s - 1, 2)},
                                     "vs_creep_7": {"factor": round(HDPE["allow_long_term"] / s, 2),
                                                    "MS": round(HDPE["allow_long_term"] / s - 1, 2)}}
    Rw = R[0::3]
    if case == "LC1":
        rows = []
        for c, idx in patches_sup:
            rp = float(Rw[idx].sum())
            rows.append({"hole": c.name, "use": c.info["use"], "x": c.info["x"], "z": c.info["z"],
                         "nodes": int(len(idx)), "reaction_N": round(rp, 2),
                         "pullout_N": round(max(-rp, 0.0), 2)})
        worst = max(rows, key=lambda r: r["pullout_N"])
        res_case["w_at_handle_bolts_mm"] = [round(float(w[idx].mean()), 3) for c, idx in patches_load]
        res_case["support_patches"] = rows
        res_case["max_screw_pullout_N"] = worst["pullout_N"]
        res_case["max_screw_pullout_at"] = f"{worst['hole']} {worst['use']} ({worst['x']:g}, {worst['z']:g})"
        res_case["screws_in_compression"] = [r["hole"] for r in rows if r["reaction_N"] > 0]
        res_case["pullout_factor_vs_400N"] = round(PULLOUT_ALLOW / worst["pullout_N"], 2)
        res_case["reaction_sign"] = "negative reaction = screw pulled out of the panel edge (plate held down)"
        res_case["load_patches"] = [{"hole": c.name, "nodes": int(len(idx))} for c, idx in patches_load]
    else:
        rs = Rw[fixed_nodes]
        ten = rs < 0
        res_case["support_patches"] = [{"skid": c["name"], "nodes": int(len(idx)),
                                        "reaction_N": round(float(Rw[idx].sum()), 2)} for c, idx in patches_sup]
        res_case["tensile_support_nodes"] = int(ten.sum())
        res_case["tensile_reaction_sum_N"] = round(float(rs[ten].sum()), 2)
        if ten.any():
            k = fixed_nodes[np.argmin(rs)]
            res_case["max_tensile_node_N"] = round(float(Rw[k]), 3)
            res_case["max_tensile_node_at"] = f"X {m.xn[k]:+.1f}, Z {m.yn[k]:+.1f}"
        res_case["reaction_sign"] = "positive = skid pushes the plate up (compression); negative = tensile (lift-off)"
        res_case["load_patches"] = [{"hole": c.name, "nodes": int(len(idx))} for c, idx in patches_load]
        # stress outside the skid strips (+/- 10 mm) as extra info: support-edge peaks
        in_strip = (np.abs(m.xc) <= 115 + R_EXCL) & (np.abs(m.yc) >= 96 - R_EXCL) & (np.abs(m.yc) <= 114 + R_EXCL)
        vm2 = np.where(excl | in_strip, -1, vm)
        i2 = int(np.argmax(vm2))
        res_case["max_vm_excl_patches_and_skid_strips_MPa"] = round(float(vm[i2]), 2)
        res_case["max_vm_excl_patches_and_skid_strips_at"] = describe(m.xc[i2], m.yc[i2], part)
    if plot:
        plot_case(case, part, m, u, er, iw, i_all, i_ex, patches_load, patches_sup, res_case)
    return res_case


def contact_iterate(m, F, part, strip_nodes, max_it=60):
    """Compression-only skid contact (active set): drop tensile strip nodes, re-admit nodes that penetrate
    (w < 0). Nodes under the four skid bolts (D8 head patch) stay bilateral (they can hold the plate down)."""
    bolts = [c for c in part.cuts if c.kind == "hole" and c.info.get("use") == "skid"]
    bolt_nodes = np.unique(np.concatenate([m.nodes_within(c.info["x"], c.info["z"], R_SCREW) for c in bolts]))
    bolt_nodes = np.intersect1d(bolt_nodes, strip_nodes)
    active = np.ones(len(strip_nodes), bool)
    it, ok = 0, False
    for it in range(1, max_it + 1):
        sup = strip_nodes[active]
        u, R, _ = m.solve(F, 3 * sup)
        Rw, w = R[0::3], u[0::3]
        is_bolt = np.isin(strip_nodes, bolt_nodes)
        tens = active & ~is_bolt & (Rw[strip_nodes] < -1e-9)
        pen = ~active & (w[strip_nodes] < -1e-9)
        if not tens.any() and not pen.any():
            ok = True
            break
        active[tens] = False
        active[pen] = True
    sup = strip_nodes[active]
    bolt_t = {f"{c.name} ({c.info['x']:g}, {c.info['z']:g})":
              round(float(-R[0::3][np.intersect1d(m.nodes_within(c.info["x"], c.info["z"], R_SCREW), sup)].sum()), 2)
              for c in bolts}
    return sup, {"converged": ok, "iterations": it, "contact_nodes": int(active.sum()),
                 "strip_nodes": int(len(strip_nodes)), "bolt_nodes": int(len(bolt_nodes)),
                 "skid_bolt_tension_N": bolt_t,
                 "rule": "compression-only skid contact, skid bolt nodes (D8 head) bilateral"}


# ======================================================================= plotting
def _outline(ax, part):
    def ring(r, **kw):
        x, y = r.xy
        ax.plot(x, y, **kw)
    ring(part.outline.exterior, color="k", lw=0.8)
    for c in part.cuts:
        ring(c.poly.exterior, color="k", lw=0.6 if c.kind != "hole" else 0.4)


def plot_case(case, part, m, u, er, iw, i_all, i_ex, patches_load, patches_sup, res):
    w = u[0::3]
    fig, axs = plt.subplots(1, 2, figsize=(15, 5.6))
    # deflection: nodal w on a triangulation of the active cells
    c = m.conn
    tris = np.vstack([c[:, [0, 1, 2]], c[:, [0, 2, 3]]])
    tri = Triangulation(m.xn, m.yn, tris)
    ax = axs[0]
    cf = ax.tricontourf(tri, w, levels=24, cmap="viridis")
    cb = fig.colorbar(cf, ax=ax, shrink=0.85)
    cb.set_label("deflection w (mm), + = +Y (up)")
    _outline(ax, part)
    ax.plot(m.xn[iw], m.yn[iw], marker="*", ms=14, mfc="r", mec="k")
    ax.set_title(f"{res['case']} {part.name}: deflection, max |w| = {abs(w[iw]):.2f} mm (red star)")
    # von Mises per element
    nex, ney = m.active.shape
    G = np.full((nex, ney), np.nan)
    G[m.ei, m.ej] = er["vm"]
    xe = m.x0 + np.arange(nex + 1) * m.h
    ye = m.y0 + np.arange(ney + 1) * m.h
    ax = axs[1]
    pm = ax.pcolormesh(xe, ye, np.ma.masked_invalid(G).T, cmap="inferno_r", shading="flat")
    cb = fig.colorbar(pm, ax=ax, shrink=0.85)
    cb.set_label("surface von Mises (MPa)")
    _outline(ax, part)
    ax.plot(m.xc[i_all], m.yc[i_all], marker="*", ms=14, mfc="c", mec="k")
    ttl = f"{res['case']} {part.name}: surface von Mises\nmax {er['vm'][i_all]:.2f} MPa (cyan star)"
    if i_ex != i_all:
        ax.plot(m.xc[i_ex], m.yc[i_ex], marker="D", ms=8, mfc="lime", mec="k")
        ttl += f", excl. patch zones {er['vm'][i_ex]:.2f} MPa (green)"
    else:
        ttl += " (outside the patch-exclusion zones)"
    ax.set_title(ttl)
    for a in axs:
        for cc, idx in patches_load:
            a.plot(m.xn[idx], m.yn[idx], "o", ms=2.5, color="m")
        for cc, idx in patches_sup:
            a.plot(m.xn[idx], m.yn[idx], "s", ms=2.0, color="dodgerblue")
        a.set_aspect("equal")
        a.set_xlabel("X forward (mm)")
        a.set_ylabel("Z starboard (mm)")
        a.set_xlim(-200, 200)
        a.set_ylim(-145, 145)
    lab = ("magenta = load patch nodes, blue = w = 0 support nodes; "
           f"mesh {m.h:g} mm Mindlin Q4 SRI, E {m.E:g} MPa, nu {m.nu:g}, t {m.t:g} mm, total load {W_DESIGN:g} N")
    fig.text(0.5, 0.01, lab, ha="center", fontsize=8.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / f"strength_fe_{res['case']}.png", dpi=130)
    plt.close(fig)


# ======================================================================= main
def main():
    t0 = time.time()
    val = validate()
    ok = all(abs(val["hard_SS"][k]["error_pct"]) <= 5 for k in ("a_uniform_pressure", "b_centre_load"))
    print("validation hard SS:",
          {k: val["hard_SS"][k]["error_pct"] for k in ("a_uniform_pressure", "b_centre_load")},
          "soft SS:", {k: val["soft_SS"][k]["error_pct"] for k in ("a_uniform_pressure", "b_centre_load")})
    if not ok:
        raise SystemExit("validation failed (> 5 %): fix the element first")
    parts = re_.build_all()
    top, bot = parts["P2_TopLoop"], parts["P1_BottomLadder"]
    meshinfo = {}
    for p in (top, bot):
        act, *_ = raster(p)
        ncomp, ncorner = connectivity(act)
        meshinfo[p.name] = {"cells": int(act.sum()), "edge_connected_components": ncomp,
                            "corner_only_contacts": ncorner}
    lc1 = run_case("LC1", top)
    lc2 = run_case("LC2", bot)
    # mesh sensitivity (2.5 mm), headline numbers only
    sens = {}
    runs = (("LC1_h2.5", "LC1", top, H / 2, R_SCREW, False),
            ("LC1_h5_D12_support_patches", "LC1", top, H, 6.0, False),
            ("LC2_h2.5", "LC2", bot, H / 2, R_SCREW, False),
            ("LC2_h5_compression_only_skids", "LC2", bot, H, R_SCREW, True))
    for tag, case, p, hh, rs, ct in runs:
        r = run_case(case, p, h=hh, plot=False, r_sup=rs, contact=ct)
        keep = ("dof", "raster_area_mm2", "max_deflection_mm", "max_vm_MPa", "max_vm_at",
                "max_vm_excl_patches_MPa", "max_vm_excl_patches_at", "max_screw_pullout_N",
                "tensile_reaction_sum_N", "relative_residual", "w_at_handle_bolts_mm", "support_patches",
                "contact", "max_vm_excl_patches_and_skid_strips_MPa")
        sens[tag] = {k: r[k] for k in keep if k in r}
        if case == "LC1":
            sens[tag]["support_patches"] = {q["hole"]: q["reaction_N"] for q in r["support_patches"]}
    out = {
        "date": DATE, "script": "v1/cad/check_revE_plate_fe.py", "units": "mm, N, MPa",
        "material": {**HDPE, "t_mm": T, "shear_correction": KAPPA,
                     "note": "E lower-bound short-term; 7 MPa long-term (creep) allowable"},
        "design_load_N": W_DESIGN,
        "element": "Mindlin-Reissner Q4 bilinear, DOF (w, psi_x, psi_y), SRI: bending 2x2, shear 1x1",
        "mesh": {"h_mm": H, "rule": "cell exists if its centre is inside outline - windows - slots",
                 "parts": meshinfo},
        "solver": "direct block-tridiagonal Cholesky (numpy), exact; relative residual reported per case",
        "validation": val, "validation_pass_5pct": ok,
        "LC1": {"description": "top loop lifted by the handle: +388 N split over the two handle bolts "
                               "(D16 washer patches); w = 0 at the 20 joint screws (D8 patches), rotations free; "
                               "box below assumed rigid", **lc1},
        "LC2": {"description": "bottom ladder on its skids: -388 N spread equally over the 20 joint holes "
                               "(D8 patches); w = 0 at all nodes in X -115..115, |Z| 96..114; rotations free; "
                               "linear (tensile support reactions allowed and reported)", **lc2},
        "sensitivity": sens,
        "assumptions": [
            "Bolt and screw holes (D4.8, D5.5, D6.6) are smaller than an element and are not modelled (solid); "
            "windows and the ballast slots are modelled by the cell-centre rule.",
            "Ballast slots (6.6 wide) come out 10 mm wide at h = 5 mm (two cell rows): slightly conservative.",
            "Window edges at Z 64 (top) / 69 (bottom) rasterise to 65 / 70 (webs 1 mm thinner); R15 window corners, "
            "R60 corners and scallops are stair-stepped, so re-entrant raster corners raise local peaks.",
            "Element-centre bending stress only (6M/t^2); no in-plane membrane, no hole stress concentration, "
            "no bearing/contact at screws; transverse shear stress is zero at the surface.",
            "Point-like supports/loads (1-9 nodes) give mesh-dependent local peaks; hence the exclusion zones.",
            "Handle and handle bracket stiffness not included (the rib between the handle bolts is free to bend).",
            "Linear elastic, small deflection; E = 800 MPa lower bound gives upper-bound deflections.",
        ],
        "notes": [
            "LC1 deflection depends on how much rotational restraint the D8 screw patches give (1-2 nodes at "
            "h 5, 8-9 at h 2.5, 4-5 with a D12 patch): see 'sensitivity'. The h 5 / D8 value is the softest, so "
            "conservative. Stress and screw pull-out change little.",
            "LC1 max deflection is at the free centre rib (X -20..20) between the handle bolts; a stiff handle "
            "bracket bolted at both points would reduce it. Deflection at the handle bolts is reported separately.",
            "LC1 outer side screws (X +/-95) and the corner screws come out in compression (the plate pries on "
            "the panel edges); the pull-out goes to the inner side screws (X +/-50) and the cradle screws.",
            "LC2 linear bonded skid strips carry a moment couple, so many strip nodes are tensile; the "
            "'LC2_h5_compression_only_skids' run (active set, skid bolts bilateral) shows the effect on w and stress.",
            "LC2 peak stress sits at the ends of the skid strips (X +/-115), the root of the corner/end overhang; "
            "a beam hand check of that overhang gives the same order (~1.3 MPa), so it is not just an artefact.",
            "w-hourglass (SRI zero-energy mode) amplitude reported per case; it stays a few % of max |w| or less.",
        ],
        "runtime_s": round(time.time() - t0, 1),
    }
    (OUT / "strength_fe.json").write_text(json.dumps(out, indent=1))
    for case, r in (("LC1", lc1), ("LC2", lc2)):
        print(case, {k: r[k] for k in r if k not in ("support_patches", "load_patches")})
    print("sensitivity", json.dumps(sens, indent=1))
    print("mesh", meshinfo)


if __name__ == "__main__":
    main()
