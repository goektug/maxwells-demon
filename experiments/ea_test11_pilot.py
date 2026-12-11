"""Size pilot for test 11 (selection of sides only; excluded from the verdict).
One instance per side 4..9 from the jitter source, CaDiCaL 1.5.3, cap 5,000,000 conflicts, 2 workers.
Run on 10 Dec 2026 in Claude's cloud workspace, before test 11 was fixed."""
import csv, os, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ea_test11 as T

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ea_test11_pilot.csv")
SIDES, CAP = [4, 5, 6, 7, 8, 9], 5_000_000


def job(L):
    n = L ** 3
    c0 = T.draw_lattice(n)
    tgt = T.K.drive_step(T.K.CNF(), c0, [False] * n, 3, L, T.Q, T.PLANES)
    st, conf, sec, ok = T.solve_one("cadical153", L, "".join("1" if v else "0" for v in tgt), CAP)
    return dict(L=L, cells=n, status=st, conflicts=conf, seconds=round(sec, 1), verified=ok,
                clock=time.strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["L", "cells", "status", "conflicts", "seconds", "verified", "clock"])
        w.writeheader()
        with ProcessPoolExecutor(2) as ex:
            for r in ex.map(job, SIDES):
                w.writerow(r); f.flush()
                print(f"{r['clock']}  {r['L']}^3 ({r['cells']} cells): {r['status']} at {r['conflicts']:,} conflicts, "
                      f"{r['seconds']} s, verified {r['verified']}", flush=True)
