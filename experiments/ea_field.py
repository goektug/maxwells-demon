"""Bucket 5, item 4: field comparison (exploratory, 10 Dec 2026).

The automaton has no external field. A field shifts each cell's threshold: a uniform field moves q for every cell
(that arm is the q sweep in ea_dial.py, part B), a random field moves it cell by cell. Here the random-field arm:
q_i = 6/27 + h_i with h_i = +1/27 or -1/27 at random (quenched, public, drawn from jitter per instance, mean zero),
against no field (q_i = 6/27), at 4x4x4 with start density 2/3. Per instance: CaDiCaL conflicts and simulated
annealing on the same target.

This module copies the forward step and the SAT encoding with per-cell thresholds, so test 11's code (ea_forward.py,
escalation/ea_core.py) stays untouched. check() confirms that with a constant field both copies agree with the
originals.

Exploratory: one box size, small N, solver evidence only (tenet 9); "a field makes it harder" is a hypothesis to
test, never a claim (rejected as a claim on 10 Dec).
Run: python3 ea_field.py [out.csv]
"""
import csv, itertools, math, os, sys, time
import numpy as np
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11
import jitter
from ea_forward import forward, _box
K = T11.K

D, PL, Q0, P = T11.D, T11.PLANES, T11.Q, T11.P
L = (4, 4, 4)
N = int(os.environ.get("FI_N", 10))
BUDGET = int(os.environ.get("FI_BUDGET", 2_000_000))
FLIPS = int(os.environ.get("FI_FLIPS", 50_000))


def thresholds(qcell, n3):
    G1 = np.empty(len(qcell), np.int32); EQ = np.empty(len(qcell), np.int32)
    for i, q in enumerate(qcell):
        gts = [g for g in range(n3) if g / n3 > q + 1e-12]; eqs = [g for g in range(n3) if abs(g / n3 - q) < 1e-12]
        G1[i] = min(gts) if gts else n3; EQ[i] = eqs[0] if eqs else -1
    return G1, EQ


@njit(cache=True)
def _writes_f(c, out, g, vn, faces, tg, B, G1, EQ, T, H):
    n = c.shape[0]; P_ = faces.shape[0]
    for i in range(n):
        if c[i] == 0:
            out[i] = 1 if g[i] > B else 0
            continue
        zeros = 1 if g[i] <= B else 0
        h_ok = vn[i] >= H
        gt = g[i] >= G1[i]; eq = (EQ[i] >= 0) and (g[i] == EQ[i]); lt = (not gt) and (not eq)
        for p in range(P_):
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


def forward_f(c, prev, d, dims, qcell, planes=PL):
    n3 = 3 ** d; B = 2 * 3 ** (d - 1); T = 3 ** (d - 2); H = d
    G1, EQ = thresholds(qcell, n3)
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
    _writes_f(a.reshape(-1), out, g.astype(np.int32), vn, faces, tg, B, G1, EQ, T, H)
    return out


def compact_step_f(cnf, c, nc, d, dims, qcell, planes=PL):
    """escalation/ea_core.compact_step with a threshold per cell (same structure, line for line)."""
    nc = list(nc); n3 = 3 ** d; B = 2 * 3 ** (d - 1); T = 3 ** (d - 2); H = d
    G1s, EQs = thresholds(qcell, n3)
    def idx(co):
        i = 0
        for v, n in zip(co, dims): i = i * n + (v % n)
        return i
    cells = list(itertools.product(*[range(n) for n in dims]))
    def shift_sum(A, ax):
        out = [None] * len(A)
        for co in cells:
            m = list(co); m[ax] -= 1; p = list(co); p[ax] += 1
            out[idx(co)] = K._add(cnf, K._add(cnf, A[idx(m)], A[idx(co)]), A[idx(p)])
        return out
    base = [[a] for a in c]
    face_axes = sorted({a for pl in planes for a in pl})
    partial = {}
    for ax in face_axes:
        A = base
        for other in range(d):
            if other != ax: A = shift_sum(A, other)
        partial[ax] = A
    box = shift_sum(partial[face_axes[0]], face_axes[0])
    for co in cells:
        i = idx(co); live = c[i]; dead = cnf.neg(live); bx = box[i]
        g_ge = lambda k: cnf.ITE(live, K._ge(cnf, bx, k + 1), K._ge(cnf, bx, k))
        zeros = cnf.neg(g_ge(B + 1))
        nc[i] = cnf.ITE(dead, cnf.neg(zeros), nc[i])
        if live is False:
            continue
        vn = [c[idx([a + (1 if j == ax else 0) * s for j, a in enumerate(co)])] for ax in range(d) for s in (1, -1)]
        h_ok = K.at_least_k(cnf, vn, [H])[H]
        G1, EQ = int(G1s[i]), int(EQs[i])
        gr_gt = g_ge(G1)
        gr_eq = cnf.AND(g_ge(EQ), cnf.neg(g_ge(EQ + 1))) if EQ >= 0 else False
        gr_lt = cnf.AND(cnf.neg(gr_gt), cnf.neg(gr_eq))
        for X, Y in planes:
            def face(ax, s):
                p = list(co); p[ax] += s; return partial[ax][idx(p)]
            cnt = {}
            for name, ax, s in (("m", Y, 1), ("n", Y, -1), ("k", X, 1), ("l", X, -1)):
                f = face(ax, s); cnt[name] = (K._eq(cnf, f, T), cnf.neg(K._ge(cnf, f, T + 1)))
            m_eq, m_le = cnt["m"]; n_eq, n_le = cnt["n"]; k_eq = cnt["k"][0]; l_eq = cnt["l"][0]
            condk = cnf.AND(k_eq, cnf.OR(m_le, n_le)); condl = cnf.AND(l_eq, cnf.OR(cnf.neg(m_le), cnf.neg(n_le)))
            def sh(dx, dy):
                cc = list(co); cc[X] += dx; cc[Y] += dy; return idx(cc)
            for z in (-1, 0, 1):
                for tgt, cond, val in ((sh(0, 1), m_eq, True), (sh(0, -1), n_eq, True), (sh(1, z), condk, True),
                                       (sh(-1, z), condl, False), (i, h_ok, zeros), (sh(1, 0), gr_gt, True),
                                       (sh(-1, 0), gr_lt, True), (i, gr_eq, True)):
                    nc[tgt] = cnf.ITE(cnf.AND(live, cond), val, nc[tgt])
    return nc


def draw(n, p):
    u = jitter.bits(16 * n).reshape(-1, 16).astype(np.uint32) @ (np.uint32(1) << np.arange(16, dtype=np.uint32))
    return (u < p * 65536).astype(np.uint8)


def fwd(x, qcell):
    return forward_f(x, np.zeros(x.size, np.uint8), D, L, qcell)


def sat(t, qcell):
    from pysat.solvers import Solver
    n = int(np.prod(L))
    s = Solver(name="cadical153"); cnf = K.CNF(); cnf.clauses = K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = compact_step_f(cnf, v, [False] * n, D, L, qcell); cnf.cache.clear()
    for lit, want in zip(out, t):
        if isinstance(lit, bool):
            if lit != bool(want):
                s.delete(); return "unsat", 0, 0.0, ""
        else:
            s.add_clause([lit if want else -lit])
    t0 = time.perf_counter(); s.conf_budget(BUDGET); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; ok = ""
    if res:
        pos = set(z for z in s.get_model() if z > 0)
        ok = int(np.array_equal(fwd(np.array([x in pos for x in v], np.uint8), qcell), t))
    s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, round(sec, 2), ok


def anneal(t, qcell, rng):
    n = t.size
    x = (rng.random(n) < P).astype(np.uint8)
    cost = int((fwd(x, qcell) != t).sum()); best = cost
    for f in range(FLIPS):
        if cost == 0:
            return 1, 0
        temp = 2.0 * (1 - f / FLIPS) + 0.05
        i = rng.integers(n); x[i] ^= 1
        c2 = int((fwd(x, qcell) != t).sum())
        if c2 <= cost or rng.random() < math.exp((cost - c2) / temp):
            cost = c2; best = min(best, cost)
        else:
            x[i] ^= 1
    return int(cost == 0), best


def check(trials=20):
    """With a constant field the copies must agree with the originals, forward and SAT."""
    rng = np.random.default_rng(); n = int(np.prod(L)); const = [Q0] * n
    for _ in range(trials):
        x = (rng.random(n) < P).astype(np.uint8)
        assert np.array_equal(forward(x, np.zeros(n, np.uint8), D, L, Q0, PL), fwd(x, const)), "forward copy differs"
    x = (rng.random(n) < P).astype(np.uint8); t = fwd(x, const)
    st, conf, sec, ok = sat(t, const)
    assert st == "found" and ok == 1, f"SAT copy did not reproduce a predecessor: {st}"
    qr = [Q0 + (1 / 27 if b else -1 / 27) for b in draw(n, 0.5)]
    t = fwd(x, qr); st, conf, sec, ok = sat(t, qr)
    assert st == "censored" or (st == "found" and ok == 1), "random-field SAT model fails the forward check"
    print("check passed: copies agree with the originals; random-field models verify", flush=True)


def main(path):
    check()
    rng = np.random.default_rng(); n = int(np.prod(L)); rows = []
    for arm in ("none", "random"):
        for k in range(N):
            qcell = [Q0] * n if arm == "none" else [Q0 + (1 / 27 if b else -1 / 27) for b in draw(n, 0.5)]
            t = fwd(draw(n, P), qcell)
            st, conf, sec, ok = sat(t, qcell); sa_ok, sa_best = anneal(t, qcell, rng)
            rows.append(dict(arm=arm, k=k, status=st, conflicts=conf, seconds=sec, verified=ok, sa_solved=sa_ok, sa_best=sa_best))
            print(rows[-1], flush=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_field.csv"))
