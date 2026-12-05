"""Pre-registered test 7c: 4^4 with the 3D configuration kept and a second drive plane (author's instructions,
2026-12-04 23:30: "keep the config that gave 52x for the 4D", "increase conflicts per d").
Fixed on 2026-12-04 at 23:32 Berlin, before any run.
  primary    4^4, 1 step, p = 6/27 (the 3D coupling, instead of K_4 = 4/27), drive in the x-y AND z-w planes
             (ea_drive.step; write-order conflict rate 0.31 against 0.27 in 3D); 3 instances, seeds 9950+, no limit
  secondary  4^4, 1 step, p = 6/27, x-y drive only: separates the density change from the extra drive plane
  compared   with test 7b: 4^2 (24 conflicts) and 4^3 (1,240), f1 = 51.7
  verdict    f2 = median conflicts(4^4 primary) / 1,240:  f2 >= 51.7 -> GROWING FACTOR PER DIMENSION,
             1 <= f2 < 51.7 -> SHRINKING BUT STILL GROWING, f2 < 1 -> 4D EASIER THAN 3D
Stopped 2026-12-04: secondary at 23:33 (to free a core for test 7d), primary at 23:49 (for test 8).
  Primary run 0 (4^4, p = 6/27, two drive planes) was unsolved after 17.5 min; no run finished. VERDICT: UNDECIDED.
Usage: python3 ea_test7c.py primary | secondary | verdict
"""
import csv, statistics, sys, time
import numpy as np
import ea_drive as V, ea_inversion as E
from ea_deep import solve

P = 6 / 27; Q = (1 - P) * P; L = 4; d = 4
PLANES = {"primary": ((0, 1), (2, 3)), "secondary": ((0, 1),)}

def run(which):
    pl = PLANES[which]
    with open(f"ea_test7c_{which}.csv", "w") as out:
        out.write("run,status,seconds,conflicts,decisions,verified\n"); out.flush()
        for r in range(3):
            rng = np.random.default_rng(9950 + 10 * len(pl) + r)
            c0 = [bool(v) for v in rng.random(L ** d) < P]
            tgt = V.step(E.CNF(), c0, [False] * len(c0), d, L, Q, pl)
            def build(cnf):
                v = [cnf.var() for _ in range(L ** d)]
                return v, V.step(cnf, v, [False] * len(v), d, L, Q, pl), tgt
            st, dt, s, pre, _ = solve(build)
            ok = int(pre is not None and V.step(E.CNF(), pre, [False] * len(pre), d, L, Q, pl) == tgt)
            out.write(f"{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},{ok}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} {which} run={r} {st} {dt:.0f}s conflicts={s.get('conflicts')} verified={ok}", flush=True)

def verdict():
    for which in ("primary", "secondary"):
        rows = [r for r in csv.DictReader(open(f"ea_test7c_{which}.csv")) if r["status"] == "found"]
        if len(rows) < 3: print(which, "not finished"); continue
        mc = statistics.median(float(r["conflicts"]) + 1 for r in rows); ms = statistics.median(float(r["seconds"]) for r in rows)
        f2 = mc / 1240
        print(f"{which}: median conflicts {mc:.0f}, median {ms:.1f} s, f2 = {f2:.3g} (f1 = 51.7)")
        if which == "primary":
            print("  VERDICT:", "GROWING FACTOR PER DIMENSION" if f2 >= 51.7 else
                  "SHRINKING BUT STILL GROWING" if f2 >= 1 else "4D EASIER THAN 3D")

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else run(sys.argv[1])
