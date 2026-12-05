"""The defender's side: run the d-dimensional automaton forwards fast, with shared partial sums.

The same idea as the attacker's compact encoder (ea_compact.py), applied to the defender. A cell's 3^d neighbourhood
sum is separable, so it is computed axis by axis (3 reads per axis, shared by all cells): about 3d reads per cell
instead of 3^d (5D: 15 instead of 243). The face counts are the same sums over all axes but one. The writes then
run in raster order exactly as in ea_drive.step, so the result is identical (checked by check()).
Usage: python3 ea_forward.py   (runs the check and times 4^2 .. 4^5 against the cell-by-cell version)
"""
import itertools, math, time
import numpy as np
from numba import njit

def _box(a, axes):
    s = a.astype(np.int32)
    for ax in axes:
        s = np.roll(s, 1, axis=ax) + s + np.roll(s, -1, axis=ax)
    return s

@njit(cache=True)
def _writes(c, out, g, vn, faces, tg, B, G1, EQ, T, H):
    # faces[p, k, i]: counts m, n, k, l for plane p at cell i; tg[p, j, i]: target index of write j
    n = c.shape[0]; P = faces.shape[0]
    for i in range(n):
        if c[i] == 0:
            out[i] = 1 if g[i] > B else 0
            continue
        zeros = 1 if g[i] <= B else 0
        h_ok = vn[i] >= H
        gt = g[i] >= G1; eq = (EQ >= 0) and (g[i] == EQ); lt = (not gt) and (not eq)
        for p in range(P):
            m = faces[p, 0, i]; nn = faces[p, 1, i]; k = faces[p, 2, i]; l = faces[p, 3, i]
            m_eq = m == T; n_eq = nn == T; m_le = m <= T; n_le = nn <= T
            condk = (k == T) and (m_le or n_le); condl = (l == T) and ((not m_le) or (not n_le))
            for z in range(3):
                if m_eq: out[tg[p, 0, i]] = 1
                if n_eq: out[tg[p, 1, i]] = 1
                if condk: out[tg[p, 2 + z, i]] = 1
                if condl: out[tg[p, 5 + z, i]] = 0
                if h_ok: out[i] = zeros
                if gt: out[tg[p, 8, i]] = 1
                if lt: out[tg[p, 9, i]] = 1
                if eq: out[i] = 1

def forward(c, prev, d, L, q, planes=((0, 1),), H=None):
    """One step. c, prev: flat bool/int arrays in raster order. Returns the new flat lattice (uint8)."""
    dims = tuple(L) if isinstance(L, (tuple, list)) else (L,) * d
    n3 = 3 ** d; B = 2 * 3 ** (d - 1); T = 3 ** (d - 2); H = d if H is None else H
    gts = [g for g in range(n3) if g / n3 > q]; eqs = [g for g in range(n3) if g / n3 == q]
    G1 = min(gts) if gts else n3; EQ = eqs[0] if eqs else -1
    a = np.asarray(c, np.uint8).reshape(dims)
    g = (_box(a, range(d)) - a).reshape(-1)
    vn = sum(np.roll(a, s, axis=ax) for ax in range(d) for s in (1, -1)).reshape(-1).astype(np.int32)
    idx = np.arange(a.size).reshape(dims)
    sh = lambda shifts: np.roll(idx, [-s for _, s in shifts], axis=[ax for ax, _ in shifts]).reshape(-1)
    faces = np.zeros((len(planes), 4, a.size), np.int32); tg = np.zeros((len(planes), 10, a.size), np.int64)
    part = {}
    for X, Y in planes:
        for ax in (X, Y):
            if ax not in part: part[ax] = _box(a, [o for o in range(d) if o != ax])
    for p, (X, Y) in enumerate(planes):
        for j, (ax, s) in enumerate(((Y, 1), (Y, -1), (X, 1), (X, -1))):
            faces[p, j] = np.roll(part[ax], -s, axis=ax).reshape(-1)
        tg[p, 0] = sh([(Y, 1)]); tg[p, 1] = sh([(Y, -1)])
        for z in range(3):
            tg[p, 2 + z] = sh([(X, 1), (Y, z - 1)]); tg[p, 5 + z] = sh([(X, -1), (Y, z - 1)])
        tg[p, 8] = sh([(X, 1)]); tg[p, 9] = sh([(X, -1)])
    out = np.asarray(prev, np.uint8).copy()
    _writes(a.reshape(-1), out, g.astype(np.int32), vn, faces, tg, B, G1, EQ, T, H)
    return out

def check(seed=2):
    import ea_drive as V, ea_inversion as E
    rng = np.random.default_rng(seed); bad = 0
    for d, L, q, pl in ((2, 6, 1 / 8, ((0, 1),)), (3, 4, 6 / 27, ((0, 1),)), (3, (4, 5, 3), 6 / 27, ((0, 1),)),
                        (4, 4, 4 / 27, ((0, 1), (2, 3))), (5, 3, 4 / 36, ((0, 1), (2, 3)))):
        n = int(np.prod(L if isinstance(L, tuple) else (L,) * d))
        for p in ((1 + math.sqrt(1 - 4 * q)) / 2, 0.5, 0.2):
            for _ in range(3):
                c0 = [bool(v) for v in rng.random(n) < p]; prev = [bool(v) for v in rng.random(n) < 0.3]
                a = [bool(x) for x in forward(c0, prev, d, L, q, pl)]; b = V.step(E.CNF(), c0, prev, d, L, q, pl)
                bad += a != b
    return bad

if __name__ == "__main__":
    print("mismatches against ea_drive.step:", check())
    import ea_drive as V, ea_inversion as E
    CFG = {2: (1 / 8, ((0, 1),)), 3: (6 / 27, ((0, 1),)), 4: (4 / 27, ((0, 1), (2, 3))), 5: (4 / 36, ((0, 1), (2, 3)))}
    rng = np.random.default_rng(0)
    for d in (2, 3, 4, 5):
        q, pl = CFG[d]; n = 4 ** d; c0 = rng.random(n) < (1 + math.sqrt(1 - 4 * q)) / 2; z = np.zeros(n, bool)
        forward(c0, z, d, 4, q, pl)                              # compile once
        t = time.perf_counter(); [forward(c0, z, d, 4, q, pl) for _ in range(20)]; tf = (time.perf_counter() - t) / 20
        t = time.perf_counter(); V.step(E.CNF(), [bool(x) for x in c0], [False] * n, d, 4, q, pl); ts = time.perf_counter() - t
        print(f"4^{d}: shared sums {tf*1000:.2f} ms ({3*d} reads/cell) vs cell by cell {ts*1000:.0f} ms ({3**d - 1} reads/cell)")
