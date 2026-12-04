"""Pre-registered test: is the attack cost on FRUSTRATED 3D Equation Automata exponential in the lattice size?

Fixed on 2026-12-04 at 14:34 Berlin, before any of these runs:
  tuning     B = 12 (Moore threshold), H = 1 (von Neumann gate): the most frustrated tuning found
             (23-28% of cells decided by write order, vs 14% for equation-3D.py's B = 18, H = 3)
  rule       equation-3D.py otherwise, p = 6/27, 1 step; solver CaDiCaL; every answer verified forwards
  phase A    7^3, 8^3, 9^3: 3 runs each, 10-minute limit (timeouts counted at 600 s, a lower bound)
  phase B    10^3: 4 runs, 40-minute limit
  deadline   16:30 Berlin; runs cut short by the deadline make the verdict INCONCLUSIVE
  verdict    >= 3 of 4 runs at 10^3 solved within 40 min                        -> NOT exponential
             >= 3 of 4 time out at 40 min AND phase A fits exponential better     -> CONSISTENT WITH EXPONENTIAL
             anything else                                                       -> INCONCLUSIVE
Usage: python3 ea_frustrated_decide.py A1 | A2 | B1 | B2 | verdict
"""
import csv, glob, math, sys, statistics
import numpy as np
import ea_dimensions as D
D.TUNE.update(B=12, H=1); P = D.K(3)

def runs(tag, sizes_runs, limit):
    with open(f"ea_frust_{tag}.csv", "w") as out:
        out.write("L,cells,run,status,seconds,verified\n")
        for L, r in sizes_runs:
            rng = np.random.default_rng(7000 + 100 * L + r)
            c0 = [bool(v) for v in rng.random(L ** 3) < P]; tgt = D.run_steps(D.CNF(), c0, 3, L, 1, P)
            st, dt, pre, nv = D.invert(3, L, tgt, 1, P, limit)
            ok = pre is not None and D.run_steps(D.CNF(), pre, 3, L, 1, P) == tgt
            out.write(f"{L},{L**3},{r},{st},{dt:.0f},{int(ok)}\n"); out.flush()

# Added at 14:45 after phase A timed out at 7^3 and 8^3 (disclosed): phase A' at 4^3-6^3 for the growth curve,
# remaining phase A runs dropped, phase B split 2 + 2, deadline moved from 16:30 to 17:00. Verdict rule unchanged,
# with the fit made on all small sizes that have medians below the limit.
JOBS = {"A0": ([(L, r) for L in (4, 5, 6) for r in range(3)], 600), "A1": ([(7, 0), (7, 1), (7, 2), (9, 0), (9, 2)], 600), "A2": ([(8, 0), (8, 1), (8, 2), (9, 1)], 600),
        "B1": ([(10, 0), (10, 1)], 2400), "B2": ([(10, 2), (10, 3)], 2400)}

def verdict():
    rows = [r for f in sorted(glob.glob("ea_frust_*.csv")) for r in csv.DictReader(open(f))]
    med = {}
    for L in (4, 5, 6, 7, 8, 9):
        t = [float(r["seconds"]) for r in rows if int(r["L"]) == L]
        if t and statistics.median(t) < 599: med[L ** 3] = statistics.median(t)   # timeouts are only lower bounds
    xs = sorted(med); y = [math.log(med[x]) for x in xs]
    fit_e = np.polyfit(xs, y, 1); fit_p = np.polyfit(np.log(xs), y, 1)
    res = lambda f, X: sum((np.polyval(f, a) - b) ** 2 for a, b in zip(X, y))
    re, rp = res(fit_e, xs), res(fit_p, np.log(xs))
    pe, pp = math.exp(np.polyval(fit_e, 1000)), math.exp(np.polyval(fit_p, math.log(1000)))
    b = [r for r in rows if int(r["L"]) == 10]
    solved = sum(r["status"] == "found" and float(r["seconds"]) <= 2400 for r in b)
    full_to = sum(r["status"] == "timeout" and float(r["seconds"]) >= 2399 for r in b)
    v = ("NOT exponential" if solved >= 3 else
         "CONSISTENT WITH EXPONENTIAL" if full_to >= 3 and re < rp else "INCONCLUSIVE")
    print("phase A medians (s):", {k: round(v_) for k, v_ in med.items()})
    print(f"exponential fit residual {re:.3f}, polynomial {rp:.3f}; predictions for 10^3: exp {pe/60:.0f} min, poly {pp/60:.0f} min")
    print("phase B:", [(r["status"], r["seconds"]) for r in b]); print("VERDICT:", v)

if __name__ == "__main__":
    a = sys.argv[1]
    verdict() if a == "verdict" else runs(a, *JOBS[a])
