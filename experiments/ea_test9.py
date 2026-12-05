"""Pre-registered test 9: cubes only, the most promising setting, against the ceiling.

Fixed on 2026-12-05 at 01:13 Berlin, before any run (author's instruction: "focus on the most promising setting").
Why cubes: a local rule run one step back can be inverted by sweeping a plane through the lattice and remembering
only its cross-section (about 2 L^2 cells on a periodic L x L x L cube), so any attack needs at most about
2^(c L^2) = 2^(c n^(2/3)) steps. For one step in 3D, the sweep attack therefore caps the cost at alpha = 2/3 (a
stretched exponential); more steps or more dimensions lift that cap (wording revised 2026-12-05 01:59 at the
author's request; the rules below are unchanged). Test 8 showed that stretched boxes are
easier than cubes, as the sweep argument predicts. So the question becomes: does the cost on cubes climb toward
the ceiling (ln C growing like L^2), or stay polynomial (ln C growing like ln L)?

  rule       as test 8: 3D, coupling p(1-p) = 6/27, dense root p = 2/3, x-y drive, 1 step (ea_drive.step)
  sizes      cubes 4^3, 5^3, 6^3. 4^3: test 8's 5 runs (all solved within 1 M; median 139,381 conflicts).
             5^3 and 6^3: the same 5 instances as test 8 (fixed seeds), now with a budget of 10,000,000 conflicts
  measure    conflicts (CaDiCaL 1.5.3); a size's median exists if >= 3 of 5 runs finish; otherwise it is >= 10 M
  verdict    fit both models through the medians at 4^3 and 5^3 and predict 6^3:
               ceiling     ln C = a + b L^2      -> S(6)
               polynomial  ln C = a + k ln L     -> P(6)
             median(6^3) > sqrt(S * P) -> LEANS TOWARD THE CEILING (stretched exponential)
             median(6^3) <= sqrt(S * P) -> LEANS POLYNOMIAL
             if 6^3 has no median, its median is >= 10 M: if 10 M already exceeds the line -> LEANS TOWARD THE
             CEILING, otherwise UNDECIDED. If 5^3 has no median -> UNDECIDED (beyond 10 M at 5^3).
             Three sizes can only show a lean, not settle the question; reported as such.
Stopped 2026-12-05 02:26 at the author's request, to move to 4D escalation (test 10). Neither first run had
  finished: 5^3 run 0 and 6^3 run 0 were both still unsolved after 72 minutes (the budget of 10 M conflicts not
  yet reached). In test 8 both instances had already exceeded 1 M conflicts. VERDICT: none (no size complete).
Usage: python3 ea_test9.py 5 | 6 | verdict
"""
import csv, math, statistics, sys, time
import numpy as np
import ea_test8 as T8
import ea_drive as V, ea_inversion as E

T8.BUDGET = BUDGET = 10_000_000

def run(L):
    dims = (L, L, L); path = f"ea_test9_{L}.csv"
    import os   # resume after a machine restart: keep finished runs, redo only the missing ones (same seeds)
    done = {int(r["run"]) for r in csv.DictReader(open(path))} if os.path.exists(path) else set()
    with open(path, "a") as out:
        if not done: out.write("dims,cells,run,status,conflicts,seconds,verified\n"); out.flush()
        for r in range(5):
            if r in done: continue
            n, c0, tgt = T8.instance(dims, r)
            st, cf, dt, pre = T8.attempt(dims, tgt, "cadical153")
            ok = int(pre is not None and V.step(E.CNF(), pre, [False] * n, 3, dims, T8.Q, T8.PL) == tgt)
            out.write(f"{L}x{L}x{L},{n},{r},{st},{cf},{dt:.1f},{ok}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} {L}^3 run={r} {st} conflicts={cf} {dt:.0f}s verified={ok}", flush=True)

def med(L):
    if L == 4:
        v = [float(r["conflicts"]) for r in csv.DictReader(open("ea_test8_A.csv")) if r["dims"] == "4x4x4"]
        return statistics.median(v), 5
    rows = list(csv.DictReader(open(f"ea_test9_{L}.csv")))
    done = sum(r["status"] == "found" for r in rows)
    v = [float(r["conflicts"]) if r["status"] == "found" else BUDGET for r in rows]
    return (statistics.median(v) if done >= 3 and len(rows) == 5 else None), done

def verdict():
    m = {}
    for L in (4, 5, 6):
        try: m[L], done = med(L); print(f"{L}^3: median {m[L]}, solved {done}")
        except FileNotFoundError: m[L] = None; print(f"{L}^3: not run")
    if m[5] is None: print("VERDICT: UNDECIDED (beyond 10 M at 5^3)"); return
    y4, y5 = math.log(m[4]), math.log(m[5])
    b = (y5 - y4) / (25 - 16); S = math.exp(y5 + b * (36 - 25))
    k = (y5 - y4) / math.log(5 / 4); P = math.exp(y5 + k * math.log(6 / 5))
    line = math.sqrt(S * P)
    print(f"predictions for 6^3: ceiling {S:.4g}, polynomial {P:.4g}, line {line:.4g}")
    if m[6] is not None:
        print("VERDICT:", "LEANS TOWARD THE CEILING (stretched exponential)" if m[6] > line else "LEANS POLYNOMIAL")
    else:
        print("VERDICT:", "LEANS TOWARD THE CEILING (stretched exponential)" if BUDGET > line else "UNDECIDED")

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else run(int(sys.argv[1]))
