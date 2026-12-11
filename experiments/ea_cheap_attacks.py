"""Cheap attacks on the escalation puzzle (3D escalation setting), run before any public challenge.

For each target T (one forward step of a starting lattice drawn from the jitter source), try:
  1. fixed point:        forward(T) == T                      -> T is its own predecessor
  2. cycle:              T reappears within CYCLE_STEPS forward steps -> the state before it is a predecessor
  3. simple candidates:  all dead, all alive, T, its complement, T shifted by one cell along each axis
  4. local search:       simulated annealing on Hamming(forward(X), T), single-cell flips, FLIPS per instance
  5. alive-first solver: CaDiCaL 1.5.3 with every cell's first guess set to 'alive' (the dense prior), against the
                         default CaDiCaL on the same instances, same conflict budget
Every solution any method returns is checked with the forward step. Belief propagation is not included yet.
Usage: python3 experiments/ea_cheap_attacks.py [out.csv]
"""
import csv, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11                                   # setting, jitter draw, CaDiCaL encoding
from ea_forward import forward

D, Q, PL, P = T11.D, T11.Q, T11.PLANES, T11.P
BOXES_CHEAP = [(4, 4, 4), (4, 4, 5), (4, 5, 5), (5, 5, 5), (5, 5, 6), (5, 6, 6), (6, 6, 6), (7, 7, 7), (8, 8, 8)]
TARGETS = int(os.environ.get("CA_TARGETS", 20))           # targets per box for checks 1-3
CYCLE_STEPS = 2000
LS_BOXES, LS_TARGETS, FLIPS = [(4, 4, 4), (4, 4, 5), (5, 5, 5)], 5, 100_000
AF_BOXES, AF_TARGETS, AF_BUDGET = [(4, 4, 4), (4, 4, 5)], 5, 2_000_000


def fwd(x, L):
    return forward(x, np.zeros(x.size, np.uint8), D, L, Q, PL)


def target(L):
    c0 = np.array(T11.draw_lattice(int(np.prod(L))), np.uint8)
    return fwd(c0, L)


def simple_candidates(t, L):
    a = t.reshape(L)
    yield "all dead", np.zeros_like(t)
    yield "all alive", np.ones_like(t)
    yield "target itself", t.copy()
    yield "complement", 1 - t
    for ax in range(D):
        for s in (1, -1):
            yield f"shift axis {ax} by {s}", np.roll(a, s, axis=ax).reshape(-1)


def cycle_check(t, L):
    """Returns (fixed_point, predecessor_from_cycle_or_None, transient, period) within CYCLE_STEPS steps."""
    seen = {t.tobytes(): 0}; x = t; prev = None
    for k in range(1, CYCLE_STEPS + 1):
        prev, x = x, fwd(x, L)
        key = x.tobytes()
        if key in seen:
            first = seen[key]; period = k - first
            on_cycle = first == 0                          # T itself is on the cycle
            return (k == 1 and first == 0), (prev if on_cycle else None), first, period
        seen[key] = k
    return False, None, None, None


def local_search(t, L, rng):
    n = t.size
    x = (rng.random(n) < P).astype(np.uint8)
    cost = int((fwd(x, L) != t).sum()); best = cost
    for f in range(FLIPS):
        if cost == 0:
            return True, 0, f
        temp = 2.0 * (1 - f / FLIPS) + 0.05
        i = rng.integers(n); x[i] ^= 1
        c2 = int((fwd(x, L) != t).sum())
        if c2 <= cost or rng.random() < math.exp((cost - c2) / temp):
            cost = c2; best = min(best, cost)
        else:
            x[i] ^= 1
    return cost == 0, best, FLIPS


def solve(t, L, alive_first):
    from pysat.solvers import Solver
    n = int(np.prod(L))
    s = Solver(name="cadical153"); cnf = T11.K.CNF(); cnf.clauses = T11.K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = T11.K.compact_step(cnf, v, [False] * n, D, L, Q, PL); cnf.cache.clear()
    for lit, want in zip(out, t):
        if not isinstance(lit, bool):
            s.add_clause([lit if want else -lit])
    if alive_first:
        s.set_phases(v)                                    # first guess for every cell: alive
    t0 = time.perf_counter(); s.conf_budget(AF_BUDGET); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; ok = ""
    if res:
        pos = set(z for z in s.get_model() if z > 0)
        ok = int(np.array_equal(fwd(np.array([vv in pos for vv in v], np.uint8), L), t))
    s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, sec, ok


def main(out):
    rng = np.random.default_rng()                          # local-search moves only; targets come from jitter
    rows = []
    w = lambda **r: (rows.append(r), print({k: r[k] for k in r}, flush=True))
    for L in BOXES_CHEAP:
        for k in range(TARGETS):
            t = target(L)
            hits = [name for name, c in simple_candidates(t, L) if np.array_equal(fwd(c, L), t)]
            fixed, pred, transient, period = cycle_check(t, L)
            pred_ok = pred is not None and np.array_equal(fwd(pred, L), t)
            w(check="cheap", box="x".join(map(str, L)), k=k, simple_hits=";".join(hits), fixed_point=int(fixed),
              target_on_cycle=int(pred_ok), transient=transient, period=period)
    for L in LS_BOXES:
        for k in range(LS_TARGETS):
            t = target(L); t0 = time.perf_counter()
            ok, best, flips = local_search(t, L, rng)
            w(check="local_search", box="x".join(map(str, L)), k=k, solved=int(ok), best_mismatch=best,
              flips=flips, seconds=round(time.perf_counter() - t0, 1))
    for L in AF_BOXES:
        for k in range(AF_TARGETS):
            t = target(L)
            for af in (False, True):
                st, conf, sec, ok = solve(t, L, af)
                w(check="alive_first" if af else "default", box="x".join(map(str, L)), k=k, status=st,
                  conflicts=conf, seconds=round(sec, 1), verified=ok)
    keys = sorted({k for r in rows for k in r})
    with open(out, "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=keys); cw.writeheader(); cw.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_cheap_attacks.csv"))
