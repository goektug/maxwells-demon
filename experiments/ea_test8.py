"""Pre-registered test 8: is the cost exponential in the lattice size? Measured on a logarithmic scale.

Fixed on 2026-12-04 at 23:50 Berlin, before any run.
The idea (author's suggestion of a logarithmic measure): write the cost as ln C = a + c * n^alpha, n = cells.
  alpha = 1      exponential (ln C straight against n)
  0 < alpha < 1  between polynomial and exponential (stretched exponential, e.g. e^sqrt(n))
  alpha -> 0     polynomial (ln C grows like ln n)
Equivalently the local log-log slope s = d ln C / d ln n grows in proportion to n^alpha: flat for a polynomial,
proportional to n for an exponential.

  rule       3D, the strongest configuration so far: coupling p(1-p) = K_3 = 6/27, dense root p = 2/3, drive in
             the x-y plane, 1 step (ea_drive.step; with this q it is ea_dimensions.step, 0 mismatches on boxes)
             (test 7d: 4^3 median 36,835 conflicts against 1,240 for the earlier rule)
  sizes      7 boxes: 4x4x4 (64), 4x4x5 (80), 4x5x5 (100), 5x5x5 (125), 5x5x6 (150), 5x6x6 (180), 6x6x6 (216)
  runs       5 instances per size, seeds 10000+; CaDiCaL 1.5.3 with a budget of 1,000,000 conflicts per run;
             a run that hits the budget is censored (cost >= 1,000,000); a size's median exists if >= 3 runs finish
  measure    conflicts (hardware independent)
  fit        alpha by least squares on ln(median conflicts) over all sizes with a median (at least 5 needed):
             for each alpha on a grid 0.01..2.00 (step 0.01), fit a and c linearly; keep the alpha with least error
  interval   bootstrap, 2,000 resamples of the 5 runs within each size (censored runs keep the budget value)
  verdict    90% interval of alpha:  lower end >= 0.75            -> CONSISTENT WITH EXPONENTIAL
                                     upper end <= 0.25            -> POLYNOMIAL
                                     inside [0.25, 0.75] entirely -> BETWEEN POLYNOMIAL AND EXPONENTIAL
                                     otherwise                    -> UNDECIDED
             also printed: the local log-log slopes between neighbouring sizes
  secondary  Glucose 4 on the four smallest sizes, same instances and budget, to check the shape is not CaDiCaL's
Execution note, 2026-12-05 00:30: the machine restarted at about 00:20 and stopped both processes. Every
  finished run had been written (64-125 cells complete, 150 cells 3 of 5). The remaining runs restart as A2 and B2
  on the same instances (seeds are fixed); nothing else changes.
Stopped 2026-12-05 01:13 at the author's request ("stop the test, focus on the most promising setting"): the
  CaDiCaL runs were all finished (VERDICT: UNDECIDED, only 4 sizes with a median); the Glucose check was stopped
  after its first run(s). Follow-up: test 9 (ea_test9.py), cubes only.
Usage: python3 ea_test8.py A | B | G | A2 | B2 | verdict
"""
import csv, glob, math, statistics, sys, time
import numpy as np
from pysat.solvers import Solver
import ea_drive as V, ea_inversion as E
from ea_bloom import Sink

Q = 6 / 27; P = (1 + math.sqrt(1 - 4 * Q)) / 2; PL = ((0, 1),); BUDGET = 1_000_000
SIZES = [(4, 4, 4), (4, 4, 5), (4, 5, 5), (5, 5, 5), (5, 5, 6), (5, 6, 6), (6, 6, 6)]
JOBS = {"A": [(s, r) for s in SIZES[0::2] for r in range(5)], "B": [(s, r) for s in SIZES[1::2] for r in range(5)],
        "G": [(s, r) for s in SIZES[:4] for r in range(5)],
        # resume after the machine restarted (see the note above): the same instances, appended to new files
        "A2": [((5, 5, 6), 3), ((5, 5, 6), 4)] + [((6, 6, 6), r) for r in range(5)],
        "B2": [((5, 6, 6), r) for r in range(5)]}

def instance(dims, r):
    n = int(np.prod(dims)); rng = np.random.default_rng(10000 + 100 * n + r)
    c0 = [bool(v) for v in rng.random(n) < P]
    return n, c0, V.step(E.CNF(), c0, [False] * n, 3, dims, Q, PL)

def attempt(dims, tgt, solver):
    n = len(tgt); s = Solver(name=solver); cnf = E.CNF(); cnf.clauses = Sink(s)
    v = [cnf.var() for _ in range(n)]; out = V.step(cnf, v, [False] * n, 3, dims, Q, PL); cnf.cache.clear()
    for lit, want in zip(out, tgt):
        if isinstance(lit, bool):
            if lit != want: return "unsat", 0, 0.0, None
            continue
        s.add_clause([lit if want else -lit])
    s.conf_budget(BUDGET); t0 = time.perf_counter(); r = s.solve_limited(); dt = time.perf_counter() - t0
    st = s.accum_stats(); pre = None
    if r: pos = set(x for x in s.get_model() if x > 0); pre = [x in pos for x in v]
    s.delete()
    return ("found" if r else "censored" if r is None else "unsat"), st.get("conflicts"), dt, pre

def run(tag):
    solver = "glucose4" if tag == "G" else "cadical153"
    with open(f"ea_test8_{tag}.csv", "w") as out:
        out.write("solver,dims,cells,run,status,conflicts,seconds,verified\n"); out.flush()
        for dims, r in JOBS[tag]:
            n, c0, tgt = instance(dims, r)
            st, cf, dt, pre = attempt(dims, tgt, solver)
            ok = int(pre is not None and V.step(E.CNF(), pre, [False] * n, 3, dims, Q, PL) == tgt)
            out.write(f"{solver},{'x'.join(map(str, dims))},{n},{r},{st},{cf},{dt:.1f},{ok}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} {solver} {dims} run={r} {st} conflicts={cf} {dt:.0f}s verified={ok}", flush=True)

def fit_alpha(ns, ys):
    best = None; x = np.array(ns, float); y = np.log(np.array(ys, float))
    for alpha in np.arange(0.01, 2.0001, 0.01):
        A = np.vstack([np.ones_like(x), x ** alpha]).T; coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        err = float(np.sum((A @ coef - y) ** 2))
        if best is None or err < best[0]: best = (err, alpha, coef)
    return best[1], best[2]

def medians(rows, rng=None):
    out = {}
    for n in sorted({int(r["cells"]) for r in rows}):
        v = [(float(r["conflicts"]), r["status"]) for r in rows if int(r["cells"]) == n]
        if rng is not None: v = [v[i] for i in rng.integers(0, len(v), len(v))]
        if len(v) < 5: continue
        if sum(s == "found" for _, s in v) >= 3: out[n] = statistics.median(c if s == "found" else BUDGET for c, s in v)
    return out

def verdict():
    for solver, files in (("cadical153", "ea_test8_[AB]*.csv"), ("glucose4", "ea_test8_G.csv")):
        rows = [r for f in glob.glob(files) for r in csv.DictReader(open(f))]
        if not rows: continue
        m = medians(rows); ns = sorted(m)
        print(f"\n[{solver}] median conflicts: " + ", ".join(f"{n}: {m[n]:.0f}" for n in ns))
        cens = {n: sum(r["status"] == "censored" for r in rows if int(r["cells"]) == n) for n in sorted({int(r["cells"]) for r in rows})}
        print("  censored runs per size:", cens)
        for a, b in zip(ns, ns[1:]):
            print(f"  local log-log slope {a} -> {b}: {math.log(m[b] / m[a]) / math.log(b / a):.2f}")
        if len(ns) < 5: print("  fewer than 5 sizes with a median: no alpha fit"); continue
        alpha, coef = fit_alpha(ns, [m[n] for n in ns]); print(f"  alpha = {alpha:.2f} (a = {coef[0]:.2f}, c = {coef[1]:.4g})")
        if solver != "cadical153": continue
        rng = np.random.default_rng(1); boots = []
        for _ in range(2000):
            mb = medians(rows, rng)
            if len(mb) >= 5: boots.append(fit_alpha(sorted(mb), [mb[n] for n in sorted(mb)])[0])
        lo, hi = np.percentile(boots, [5, 95]); print(f"  90% interval of alpha: [{lo:.2f}, {hi:.2f}] from {len(boots)} resamples")
        v = ("CONSISTENT WITH EXPONENTIAL" if lo >= 0.75 else "POLYNOMIAL" if hi <= 0.25 else
             "BETWEEN POLYNOMIAL AND EXPONENTIAL" if lo >= 0.25 and hi <= 0.75 else "UNDECIDED")
        print("  VERDICT:", v)

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else run(sys.argv[1])
