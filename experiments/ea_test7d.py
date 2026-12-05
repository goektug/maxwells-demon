"""Pre-registered test 7d: 4^2 -> 4^3 -> 4^4 with the coupling p(1-p) = K_d and the dense root (author's choices,
2026-12-04 23:30-23:35: "make K_d calculation work per increased d", coupling p(1-p) = K_d, upper root).
Fixed on 2026-12-04 at 23:36 Berlin, before any run.
  rule       ea_drive.step (the d-dimensional template, validated at d = 3 against equation-3D.py with p = K_3 as
             density; here the threshold is g/3^d against q and the density is the upper root of p(1-p) = q)
             2D: q = 1/8 (the author's 2D coupling, g = 1), p = cos^2(pi/8) = 0.854, drive x-y
             3D: q = K_3 = 6/27, p = 2/3, drive x-y
             4D: q = K_4 = 4/27, p = 0.819, drive x-y and z-w (one plane per pair of axes)
             write-order conflict rates (scratch measurement): 2D 0.70, 3D 0.32, 4D 0.77
  sizes      4^2, 4^3, 4^4, and 2D 16^2 (same 256 cells as 4^4); 1 step; 3 instances each, seeds 9980+; no limit
  verdict    on median conflicts + 1 (primary) and seconds:
             f1 = m(4^3) / m(4^2), f2 = m(4^4) / m(4^3): f2 >= f1 -> GROWING FACTOR PER DIMENSION, else SHRINKING
             m(4^4) > m(16^2) -> DIMENSION BEATS SIZE, else SIZE ALONE DOES AS WELL
  note       runs share 2 cores with test 7c, so seconds are inflated; conflicts are not affected
Stopped 2026-12-04 23:49 at the author's request, to free the cores for test 8. 4^2, 16^2 and 4^3 finished
  (f1 = 1,842). None of the three 4^4 runs finished: run 0 unsolved after 12.4 min, run 1 after 13.3 min (run 2
  never started). Reaching the bar (about 68 M conflicts) would take roughly a week. VERDICT: UNDECIDED.
Usage: python3 ea_test7d.py A | B | verdict
"""
import csv, glob, math, statistics, sys, time
import numpy as np
import ea_drive as V, ea_inversion as E
from ea_deep import solve

CFG = {2: (1 / 8, ((0, 1),)), 3: (6 / 27, ((0, 1),)), 4: (4 / 27, ((0, 1), (2, 3)))}
JOBS = {"A": [(2, 4, 0), (2, 4, 1), (2, 4, 2), (2, 16, 0), (2, 16, 1), (2, 16, 2), (3, 4, 0), (3, 4, 1), (3, 4, 2), (4, 4, 0)],
        "B": [(4, 4, 1), (4, 4, 2)]}

def run(tag):
    with open(f"ea_test7d_{tag}.csv", "w") as out:
        out.write("d,L,run,status,seconds,conflicts,decisions,density,verified\n"); out.flush()
        for d, L, r in JOBS[tag]:
            q, pl = CFG[d]; p = (1 + math.sqrt(1 - 4 * q)) / 2
            rng = np.random.default_rng(9980 + 100 * d + 10 * L + r)
            c0 = [bool(v) for v in rng.random(L ** d) < p]
            tgt = V.step(E.CNF(), c0, [False] * len(c0), d, L, q, pl)
            def build(cnf):
                v = [cnf.var() for _ in range(L ** d)]
                return v, V.step(cnf, v, [False] * len(v), d, L, q, pl), tgt
            st, dt, s, pre, _ = solve(build)
            ok = int(pre is not None and V.step(E.CNF(), pre, [False] * len(pre), d, L, q, pl) == tgt)
            out.write(f"{d},{L},{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},{np.mean(tgt):.3f},{ok}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} d={d} L={L} run={r} {st} {dt:.1f}s conflicts={s.get('conflicts')} "
                  f"target density {np.mean(tgt):.3f} verified={ok}", flush=True)

def verdict():
    rows = [r for f in sorted(glob.glob("ea_test7d_[AB].csv")) for r in csv.DictReader(open(f))]
    for col, add in (("conflicts", 1), ("seconds", 0)):
        m = {}
        for d, L in ((2, 4), (3, 4), (4, 4), (2, 16)):
            v = [float(r[col]) + add for r in rows if r["d"] == str(d) and r["L"] == str(L) and r["status"] == "found"]
            m[(d, L)] = statistics.median(v) if len(v) == 3 else None
        print(f"[{col}] 4^2 {m[(2,4)]}, 4^3 {m[(3,4)]}, 4^4 {m[(4,4)]}, 16^2 {m[(2,16)]}")
        if None in m.values() or not m[(2, 4)]: print("  not decidable on this measure"); continue
        f1 = m[(3, 4)] / m[(2, 4)]; f2 = m[(4, 4)] / m[(3, 4)]
        print(f"  f1 = {f1:.3g}, f2 = {f2:.3g} -> " + ("GROWING FACTOR PER DIMENSION" if f2 >= f1 else "SHRINKING FACTOR PER DIMENSION"))
        print(f"  4^4 vs 16^2: " + ("DIMENSION BEATS SIZE" if m[(4, 4)] > m[(2, 16)] else "SIZE ALONE DOES AS WELL"))

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else run(sys.argv[1])
