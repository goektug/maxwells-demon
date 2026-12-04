"""Pre-registered intermediate-size test for the Frustrated Ising automaton (B = 12, H = 1, p = 6/27, 1 step).

Fixed on 2026-12-04 at 15:27 Berlin, before these runs. Earlier data: 4^3 (64 cells) median 5 s, 5^3 (125) 71 s,
6^3 (216) all over 10 min. The two fits through 64 and 125 cells predict, for the time ratio
r = median(180 cells) / median(150 cells):
    exponential in cells (x14.2 per 61 cells)   r = 3.69
    polynomial (cells^3.96)                      r = 2.06
Runs: 150 cells (5x5x6) and 180 cells (5x6x6), 4 runs each, 15-minute limit; a timeout counts as 900 s
(a lower bound, which biases r down, i.e. against the exponential reading).
Verdict: r >= 2.76 (geometric midpoint)  -> FAVOURS EXPONENTIAL
         r <  2.76                        -> FAVOURS POLYNOMIAL
         3 or more timeouts at 150 cells  -> INCONCLUSIVE
Usage: python3 ea_frust_middle.py 150 | 180 | verdict
"""
import csv, statistics, sys
import numpy as np
import ea_dimensions as D
D.TUNE.update(B=12, H=1); P = D.K(3); SHAPES = {150: (5, 5, 6), 180: (5, 6, 6)}

def runs(n):
    shape = SHAPES[n]
    with open(f"ea_middle_{n}.csv", "w") as out:
        out.write("cells,run,status,seconds,verified\n"); out.flush()
        for r in range(4):
            rng = np.random.default_rng(9000 + n + r)
            c0 = [bool(v) for v in rng.random(n) < P]; tgt = D.run_steps(D.CNF(), c0, 3, shape, 1, P)
            st, dt, pre, nv = D.invert(3, shape, tgt, 1, P, 900)
            ok = pre is not None and D.run_steps(D.CNF(), pre, 3, shape, 1, P) == tgt
            out.write(f"{n},{r},{st},{dt:.0f},{int(ok)}\n"); out.flush()

def verdict():
    t = {n: [(r["status"], min(float(r["seconds"]), 900)) for r in csv.DictReader(open(f"ea_middle_{n}.csv"))] for n in (150, 180)}
    m = {n: statistics.median(s for _, s in t[n]) for n in t}
    r = m[180] / m[150]; to150 = sum(st == "timeout" for st, _ in t[150])
    v = "INCONCLUSIVE" if to150 >= 3 else ("FAVOURS EXPONENTIAL" if r >= 2.76 else "FAVOURS POLYNOMIAL")
    print(t); print(f"medians {m}, ratio r = {r:.2f} (exponential predicts 3.69, polynomial 2.06)"); print("VERDICT:", v)

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else runs(int(sys.argv[1]))
