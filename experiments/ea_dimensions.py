"""Equation Automata in d dimensions, and how hard it is to run backwards.

The d-dimensional rule generalises equation-3D.py the most direct way (an extension by this experiment, not
the author's rule): Moore count g over 3^d - 1 neighbours; a dead cell is born if g > 2*3^(d-1) (6 in 2D,
18 in 3D); face counts m (y+1), n (y-1), k (x+1), l (x-1) over 3^(d-1) cells compared with 3^(d-2);
von Neumann condition h >= d; threshold g / 3^d against (1 - p) * p with p = K_d = 4 / (9 (d - 1)),
which also sets the starting density, as in the 3D code. At d = 3 it reproduces equation-3D.py exactly.
"""
import itertools, sys, time
import numpy as np
from ea_inversion import CNF, invert as _unused   # circuit builder and the solver wrapper's helpers
import ea_inversion as E

def K(d):
    return 4 / (9 * (d - 1))

def at_least_k(cnf, lits, ks):
    """{k: literal 'at least k of lits'} for the thresholds needed, via a counter truncated at max(ks)."""
    const = sum(1 for a in lits if a is True); lits = [a for a in lits if not isinstance(a, bool)]
    top = max(ks) - const; out = {}
    row = [True] + [False] * max(top, 0)
    for a in lits:
        if top <= 0: break
        row = [True] + [cnf.OR(row[j], cnf.AND(row[j - 1], a)) for j in range(1, top + 1)]
    for k in ks:
        j = k - const
        out[k] = True if j <= 0 else (row[j] if j <= top and j <= len(lits) else False)
    return out

TUNE = {}   # optional overrides: B (Moore birth/death threshold), H (von Neumann gate)

def _dims(d, L):
    return list(L) if isinstance(L, (tuple, list)) else [L] * d

def step(cnf, c, nc, d, L, q):
    nc = list(nc); n3 = 3 ** d; B = TUNE.get("B", 2 * 3 ** (d - 1)); T = 3 ** (d - 2); H = TUNE.get("H", d)
    offs = [o for o in itertools.product((-1, 0, 1), repeat=d) if any(o)]
    gts = [g for g in range(n3) if g / n3 > q]; eqs = [g for g in range(n3) if g / n3 == q]
    G1 = min(gts) if gts else n3
    dims = _dims(d, L)
    def idx(co):
        i = 0
        for v, n in zip(co, dims): i = i * n + (v % n)
        return i
    for co in itertools.product(*[range(n) for n in dims]):
        i = idx(co); live = c[i]; dead = cnf.neg(live)
        nb = [c[idx([a + b for a, b in zip(co, o)])] for o in offs]
        neg = [cnf.neg(a) for a in nb]
        zeros = at_least_k(cnf, neg, [len(nb) - B])[len(nb) - B]          # g <= B
        nc[i] = cnf.ITE(dead, cnf.neg(zeros), nc[i])
        if live is False:
            continue
        face = lambda ax, s: [c[idx([a + b for a, b in zip(co, o)])] for o in itertools.product((-1, 0, 1), repeat=d) if o[ax] == s]
        cnt = {}
        for name, ax, s in (("m", 1, 1), ("n", 1, -1), ("k", 0, 1), ("l", 0, -1)):
            r = at_least_k(cnf, face(ax, s), [T, T + 1]); cnt[name] = (cnf.AND(r[T], cnf.neg(r[T + 1])), cnf.neg(r[T + 1]))
        m_eq, m_le = cnt["m"]; n_eq, n_le = cnt["n"]; k_eq = cnt["k"][0]; l_eq = cnt["l"][0]
        vn = [c[idx([a + (1 if j == ax else 0) * s for j, a in enumerate(co)])] for ax in range(d) for s in (1, -1)]
        h_ok = at_least_k(cnf, vn, [H])[H]
        gr = at_least_k(cnf, nb, sorted({G1, G1 + 1} | ({eqs[0], eqs[0] + 1} if eqs else set())))
        gr_gt = gr[G1]
        gr_eq = cnf.AND(gr[eqs[0]], cnf.neg(gr[eqs[0] + 1])) if eqs else False
        gr_lt = cnf.AND(cnf.neg(gr_gt), cnf.neg(gr_eq))
        condk = cnf.AND(k_eq, cnf.OR(m_le, n_le)); condl = cnf.AND(l_eq, cnf.OR(cnf.neg(m_le), cnf.neg(n_le)))
        sh = lambda dx, dy: idx([co[0] + dx, co[1] + dy] + list(co[2:]))
        for z in (-1, 0, 1):
            for tgt, cond, val in ((sh(0, 1), m_eq, True), (sh(0, -1), n_eq, True), (sh(1, z), condk, True),
                                   (sh(-1, z), condl, False), (i, h_ok, zeros), (sh(1, 0), gr_gt, True),
                                   (sh(-1, 0), gr_lt, True), (i, gr_eq, True)):
                nc[tgt] = cnf.ITE(cnf.AND(live, cond), val, nc[tgt])
    return nc

def run_steps(cnf, c0, d, L, T, p):
    q = (1 - p) * p; c = c0; nc = [False] * len(c0)
    for _ in range(T):
        new = step(cnf, c, nc, d, L, q); c, nc = new, c
    return c

def invert(d, L, target, T, p, timeout):
    cnf = CNF(); c0 = [cnf.var() for _ in range(int(np.prod(_dims(d, L))))]
    out = run_steps(cnf, c0, d, L, T, p)
    cl = list(cnf.clauses)
    for lit, want in zip(out, target):
        if isinstance(lit, bool):
            if lit != want: return "unsat", 0, None, cnf.n
            continue
        cl.append([lit if want else -lit])
    import multiprocessing as mp
    from pysat.solvers import Solver
    ctx = mp.get_context("fork"); qu = ctx.Queue()
    def work():
        s = Solver(name="cadical153", bootstrap_with=cl); r = s.solve(); qu.put((r, s.get_model() if r else None))
    pr = ctx.Process(target=work); t0 = time.perf_counter(); pr.start()
    try: res, model = qu.get(timeout=timeout)
    except Exception: res = model = None
    dt = time.perf_counter() - t0; pr.terminate(); pr.join()
    if res is None: return "timeout", dt, None, cnf.n
    pos = set(v for v in model if v > 0) if res else set()
    return ("found" if res else "unsat"), dt, [v in pos for v in c0] if res else None, cnf.n

if __name__ == "__main__":
    which = sys.argv[1]
    if which == "check":                      # d = 3 must equal the validated 3D encoding of equation-3D.py
        rng = np.random.default_rng(5); bad = 0
        for p in (K(3), 0.5, 0.1464466):
            for T in (1, 2, 3):
                c0 = rng.random((5, 5, 5)) < p
                a = run_steps(CNF(), [bool(v) for v in c0.reshape(-1)], 3, 5, T, p)
                b = E.flat(E.forward(3, E.to_bool(c0), T, p))
                bad += a != b
        print("d=3 mismatches against equation-3D.py:", bad); sys.exit(bad)
    rng = np.random.default_rng(int(which) + 50)
    jobs = {"1": [(2, 8, 2), (3, 4, 2), (4, 3, 1), (4, 3, 2)], "2": [(2, 16, 2), (3, 6, 2), (4, 4, 1), (4, 4, 2)]}[which]
    for d, L, T in jobs:
        p = K(d); c0 = list(rng.random(L ** d) < p); c0 = [bool(v) for v in c0]
        t0 = time.perf_counter(); tgt = run_steps(CNF(), c0, d, L, T, p); tf = time.perf_counter() - t0
        st, dt, pre, nv = invert(d, L, tgt, T, p, 120)
        ok = pre is not None and run_steps(CNF(), pre, d, L, T, p) == tgt
        print(f"d={d} L={L} cells={L**d} T={T} p=K_d={p:.4f}: {st} in {dt:.1f} s (forward {tf*1000:.0f} ms, vars {nv}), verified {ok}", flush=True)
