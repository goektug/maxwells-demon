"""Bucket 5, item 1: do many puzzles cost about as many times one? (exploratory, 10 Dec 2026)

Stebila et al. (CT-RSA 2011) and Groza-Warinschi show that a client puzzle is only useful against denial of
service if n puzzles cost about n times one. Our instances share one rule and one box size, so a SAT solver could
reuse what it learned on one instance for the next. This script measures that directly.

For each box, N targets are drawn from jitter (as in test 11). Two ways to solve them, same encoding, same budget:
  fresh       a new CaDiCaL solver per target (the target given as assumptions)
  incremental ONE CaDiCaL solver for all targets in sequence (targets as assumptions, learned clauses kept)
Reported: conflicts per target, totals, and R = total incremental / total fresh (censored runs count at the
budget). R near 1: no reuse. R well below 1: solving many is cheaper than many times one, and gate v1 needs
instances that do not share learned structure (for example, a fresh rule or box per seed).

Exploratory: small N, one solver, solver evidence only (tenet 9); not pre-registered, not a complexity result.
Run: python3 ea_reuse.py [out.csv]
"""
import csv, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11
from ea_forward import forward

D, Q, PL = T11.D, T11.Q, T11.PLANES
BOXES = [(4, 4, 4), (4, 4, 5)]
N_TARGETS = int(os.environ.get("RU_TARGETS", 10))
BUDGET = int(os.environ.get("RU_BUDGET", 2_000_000))


def fwd(x, L):
    return forward(x, np.zeros(x.size, np.uint8), D, L, Q, PL)


def build(L):
    """A solver holding one copy of the forward step; returns (solver, cell vars, output literals)."""
    from pysat.solvers import Solver
    n = int(np.prod(L))
    s = Solver(name="cadical153"); cnf = T11.K.CNF(); cnf.clauses = T11.K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = T11.K.compact_step(cnf, v, [False] * n, D, L, Q, PL); cnf.cache.clear()
    return s, v, out


def assumptions(out, t):
    a = []
    for lit, want in zip(out, t):
        if isinstance(lit, bool):
            if lit != bool(want):
                return None                                # constant output disagrees: no predecessor exists
        else:
            a.append(lit if want else -lit)
    return a


def run(s, v, out, t, L):
    a = assumptions(out, t)
    if a is None:
        return "unsat", 0, 0.0, ""
    before = s.accum_stats().get("conflicts", 0)
    t0 = time.perf_counter(); s.conf_budget(BUDGET); res = s.solve_limited(assumptions=a)
    sec = time.perf_counter() - t0; conf = s.accum_stats().get("conflicts", 0) - before; ok = ""
    if res:
        pos = set(z for z in s.get_model() if z > 0)
        ok = int(np.array_equal(fwd(np.array([x in pos for x in v], np.uint8), L), t))
    return ("found" if res else "unsat" if res is False else "censored"), conf, sec, ok


def main(path):
    rows = []
    for L in BOXES:
        box = "x".join(map(str, L))
        targets = [fwd(np.array(T11.draw_lattice(int(np.prod(L))), np.uint8), L) for _ in range(N_TARGETS)]
        for k, t in enumerate(targets):                    # fresh: one solver per target
            s, v, out = build(L)
            st, conf, sec, ok = run(s, v, out, t, L); s.delete()
            rows.append(dict(box=box, mode="fresh", k=k, status=st, conflicts=conf, seconds=round(sec, 2), verified=ok))
            print(rows[-1], flush=True)
        s, v, out = build(L)                               # incremental: one solver, targets in sequence
        for k, t in enumerate(targets):
            st, conf, sec, ok = run(s, v, out, t, L)
            rows.append(dict(box=box, mode="incremental", k=k, status=st, conflicts=conf, seconds=round(sec, 2), verified=ok))
            print(rows[-1], flush=True)
        s.delete()
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for L in BOXES:
        box = "x".join(map(str, L))
        tot = {m: sum(r["conflicts"] for r in rows if r["box"] == box and r["mode"] == m) for m in ("fresh", "incremental")}
        print(f"{box}: total conflicts fresh {tot['fresh']:,}, incremental {tot['incremental']:,}, "
              f"R = {tot['incremental'] / max(tot['fresh'], 1):.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_reuse.csv"))
