"""Pre-registered test: original 2D Equation Automata (equation.py) at p = sigmoid(1/sqrt(2)) ~ 0.670, the
fully anisotropic regime with about 45% of cells decided by write order. Time to run 2 steps backwards.

Fixed on 2026-12-04 at 16:22 Berlin, before any of these runs:
  sizes      32^2, 64^2, 100^2; 3 runs each; 10-minute limit (unsolved runs count as 600 s, a lower bound)
  fits       through the medians at 32^2 (1,024 cells) and 64^2 (4,096 cells):
             polynomial  t = a * cells^k        -> prediction P for 100^2
             exponential t = a * b^cells        -> prediction E for 100^2
  verdict    median(100^2) <= sqrt(P * E)                               -> POLYNOMIAL
             median(100^2) >  sqrt(P * E), or >= 2 of 3 unsolved
               at 100^2 while E > 600 s                                 -> CONSISTENT WITH EXPONENTIAL
Usage: python3 ea_sigmoid_decide.py A | B | verdict
"""
import csv, glob, math, statistics, sys
import numpy as np
from ea_inversion import random_lattice, forward, invert
P = 1 / (1 + math.exp(-1 / math.sqrt(2)))
JOBS = {"A": [(32, 0), (32, 1), (32, 2), (100, 0), (100, 2)], "B": [(64, 0), (64, 1), (64, 2), (100, 1)]}

def runs(tag):
    with open(f"ea_sigmoid_{tag}.csv", "w") as out:
        out.write("L,cells,run,status,seconds,verified\n"); out.flush()
        for L, r in JOBS[tag]:
            rng = np.random.default_rng(6000 + 10 * L + r)
            c0 = random_lattice(2, L, P, rng); tgt = forward(2, c0, 2, P)
            st, dt, pre, nv, ncl = invert(2, tgt, 2, P, 600)
            ok = pre is not None and forward(2, pre, 2, P) == tgt
            out.write(f"{L},{L*L},{r},{st},{min(dt, 600):.0f},{int(ok)}\n"); out.flush()

def verdict():
    rows = [r for f in sorted(glob.glob("ea_sigmoid_[AB].csv")) for r in csv.DictReader(open(f))]
    t = {L: [float(r["seconds"]) for r in rows if int(r["L"]) == L] for L in (32, 64, 100)}
    m = {L: statistics.median(v) for L, v in t.items() if v}
    c1, c2, c3 = 1024, 4096, 10000
    k = math.log(m[64] / m[32]) / math.log(c2 / c1); Pp = m[64] * (c3 / c2) ** k
    b = (m[64] / m[32]) ** (1 / (c2 - c1)); Ee = m[64] * b ** (c3 - c2)
    uns = sum(r["status"] != "found" for r in rows if int(r["L"]) == 100)
    gm = math.sqrt(Pp * Ee)
    v = "CONSISTENT WITH EXPONENTIAL" if (m[100] > gm or (uns >= 2 and Ee > 600)) else "POLYNOMIAL"
    print("times:", {L: v_ for L, v_ in t.items()}); print("medians:", m)
    print(f"predictions for 100^2: polynomial {Pp:.0f} s (k = {k:.2f}), exponential {Ee:.3g} s; dividing line {gm:.3g} s; unsolved at 100^2: {uns}")
    print("VERDICT:", v)

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else runs(sys.argv[1])
