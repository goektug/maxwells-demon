"""Bucket 5, items 2 and 3 (exploratory, 10 Dec 2026).

Part A, easy instances. Stebila et al. (CT-RSA 2011): strong difficulty fails if even a small share of instances
(their example 1%) is trivially solvable, since an attacker picks those. At the test-11 setting (q = 6/27 = K_3,
start density p = 2/3), draw N targets per box and record CaDiCaL conflicts. Reported: the spread (min, quartiles,
max) and the share of targets below 10% and below 1% of the median.

Part B, density dial and criticality. The threshold q = 6/27 equals K_3 = 4/(9(d-1)) for d = 3. q can only move in
steps of 1/27, so the sweep takes q in {5/27, 6/27, 7/27} and start density p in {0.5, 2/3, 0.8}. Per cell: CaDiCaL
conflicts (budget) and simulated annealing (flips) on the same targets. Question: is q = K_3 harder for both, and
does annealing (the stand-in for Ising hardware) gain or lose ground there?

Exploratory: small samples, one box size per part, solver evidence only (tenet 9); not pre-registered.
Run: python3 ea_dial.py [out.csv]
"""
import csv, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11
import jitter
from ea_forward import forward

D, PL = T11.D, T11.PLANES
A_BOXES, A_N = [(4, 4, 4), (4, 4, 5)], int(os.environ.get("DI_A_N", 30))
B_BOX, B_N = (4, 4, 4), int(os.environ.get("DI_B_N", 8))
QS, PS = [5 / 27, 6 / 27, 7 / 27], [0.5, 2 / 3, 0.8]
BUDGET = int(os.environ.get("DI_BUDGET", 1_000_000))
FLIPS = int(os.environ.get("DI_FLIPS", 50_000))


def draw(n, p):
    u = jitter.bits(16 * n).reshape(-1, 16).astype(np.uint32) @ (np.uint32(1) << np.arange(16, dtype=np.uint32))
    return (u < p * 65536).astype(np.uint8)


def fwd(x, L, q):
    return forward(x, np.zeros(x.size, np.uint8), D, L, q, PL)


def sat(t, L, q, budget):
    from pysat.solvers import Solver
    n = int(np.prod(L))
    s = Solver(name="cadical153"); cnf = T11.K.CNF(); cnf.clauses = T11.K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = T11.K.compact_step(cnf, v, [False] * n, D, L, q, PL); cnf.cache.clear()
    for lit, want in zip(out, t):
        if isinstance(lit, bool):
            if lit != bool(want):
                s.delete(); return "unsat", 0, 0.0, ""
        else:
            s.add_clause([lit if want else -lit])
    t0 = time.perf_counter(); s.conf_budget(budget); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; ok = ""
    if res:
        pos = set(z for z in s.get_model() if z > 0)
        ok = int(np.array_equal(fwd(np.array([x in pos for x in v], np.uint8), L, q), t))
    s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, sec, ok


def anneal(t, L, q, p, rng):
    n = t.size
    x = (rng.random(n) < p).astype(np.uint8)
    cost = int((fwd(x, L, q) != t).sum()); best = cost
    for f in range(FLIPS):
        if cost == 0:
            return 1, 0, f
        temp = 2.0 * (1 - f / FLIPS) + 0.05
        i = rng.integers(n); x[i] ^= 1
        c2 = int((fwd(x, L, q) != t).sum())
        if c2 <= cost or rng.random() < math.exp((cost - c2) / temp):
            cost = c2; best = min(best, cost)
        else:
            x[i] ^= 1
    return int(cost == 0), best, FLIPS


def main(path):
    rng = np.random.default_rng()                          # annealing moves only; targets come from jitter
    rows = []
    out = lambda **r: (rows.append(r), print(r, flush=True))
    for L in A_BOXES:                                      # part A
        n = int(np.prod(L))
        for k in range(A_N):
            t = fwd(draw(n, T11.P), L, T11.Q)
            st, conf, sec, ok = sat(t, L, T11.Q, 2 * BUDGET)
            out(part="A", box="x".join(map(str, L)), q=round(T11.Q, 4), p=round(T11.P, 4), k=k, status=st,
                conflicts=conf, seconds=round(sec, 2), verified=ok, sa_solved="", sa_best="")
    n = int(np.prod(B_BOX))                                # part B
    for q in QS:
        for p in PS:
            for k in range(B_N):
                t = fwd(draw(n, p), B_BOX, q)
                st, conf, sec, ok = sat(t, B_BOX, q, BUDGET)
                sa_ok, sa_best, _ = anneal(t, B_BOX, q, p, rng)
                out(part="B", box="x".join(map(str, B_BOX)), q=round(q, 4), p=round(p, 4), k=k, status=st,
                    conflicts=conf, seconds=round(sec, 2), verified=ok, sa_solved=sa_ok, sa_best=sa_best)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_dial.csv"))
