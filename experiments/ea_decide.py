"""Is the attack cost on 3D Equation Automata exponential in the lattice size? A pre-registered test.

Rule: equation-3D.py exactly (experiments/ea_dimensions.py at d = 3), p = 6/27, 1 step.
Earlier data: 7^3 (343 cells) 9 s, 8^3 (512) 55 s, 10^3 and 12^3 over 5 min.
Predictions for 10^3 (1,000 cells): polynomial fit (cells^4.5) about 18 min; exponential fit (0.015 bits/cell) about 3 h.

Decision rule, fixed on 2026-12-04 before running:
  * at least 3 of 4 runs at 10^3 finish within 40 min            -> NOT exponential
  * at least 3 of 4 runs at 10^3 time out AND 9^3 median >= 5 min -> CONSISTENT WITH EXPONENTIAL
  * anything else                                                -> INCONCLUSIVE
Usage: python3 ea_decide.py 9   (four runs at 9^3, 30 min each)
       python3 ea_decide.py 10  (four runs at 10^3, 40 min each)
       python3 ea_decide.py verdict
"""
import csv, os, statistics, sys
import numpy as np
from ea_dimensions import K, CNF, run_steps, invert

def runs(L, limit):
    rng = np.random.default_rng(900 + L); path = f"ea_decide_{L}.csv"
    with open(path, "w") as out:
        out.write("L,cells,run,status,seconds,verified\n")
        for r in range(4):
            c0 = [bool(v) for v in rng.random(L ** 3) < K(3)]; tgt = run_steps(CNF(), c0, 3, L, 1, K(3))
            st, dt, pre, nv = invert(3, L, tgt, 1, K(3), limit)
            ok = pre is not None and run_steps(CNF(), pre, 3, L, 1, K(3)) == tgt
            out.write(f"{L},{L**3},{r},{st},{dt:.0f},{int(ok)}\n"); out.flush()

def verdict():
    r9 = list(csv.DictReader(open("ea_decide_9.csv"))); r10 = list(csv.DictReader(open("ea_decide_10.csv")))
    fin10 = sum(r["status"] == "found" for r in r10); to10 = sum(r["status"] == "timeout" for r in r10)
    med9 = statistics.median(float(r["seconds"]) for r in r9)
    v = ("NOT exponential" if fin10 >= 3 else
         "CONSISTENT WITH EXPONENTIAL" if to10 >= 3 and med9 >= 300 else "INCONCLUSIVE")
    print(f"9^3: {[(r['status'], r['seconds']) for r in r9]} median {med9:.0f} s")
    print(f"10^3: {[(r['status'], r['seconds']) for r in r10]}")
    print("VERDICT:", v)

if __name__ == "__main__":
    a = sys.argv[1]
    verdict() if a == "verdict" else runs(int(a), {9: 1800, 10: 2400}[int(a)])
