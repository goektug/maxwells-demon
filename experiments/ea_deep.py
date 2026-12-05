"""Pre-registered tests 6 and 7: depth and dimension as levers for making Equation Automata hard to run backwards.

Fixed on 2026-12-04 at 23:10 Berlin, before any run below. A pilot (one instance, 3D 4^3, 4 steps, p = 0.5,
seed 1, not reused) was not solved within 5 minutes; it is the reason test 6 stays at 4^3.

TEST 6 - DEPTH. Does the cost keep growing with the number of steps, or saturate (as it did at p = K3, where
4 steps were no harder than 3)?
  rule       equation-3D.py exactly (ea_inversion.step3d), p = 0.5 for density and threshold (the hardest density
             in the earlier sweeps, and inside the long-transient range 0.44-0.5)
  lattice    4^3, steps T = 1, 2, 3, 4, 5, 6; 3 fresh instances each (seeds 9100 + 10 T + run); no time limit
  fits       through the medians at T = 1, 2, 3:  polynomial ln y = a + k ln T,  exponential ln y = a + b T
  verdict    at T = 5 and T = 6, "exponential side" if the median exceeds sqrt(P * E), or if at least 2 of the 3
             runs are still unsolved after the seconds line (so the verdict never waits on an endless run)
               both exponential side -> DEPTH GROWS EXPONENTIALLY (at this size)
               both polynomial side  -> DEPTH DOES NOT GROW EXPONENTIALLY
               split                 -> UNDECIDED
             also reported: SATURATES if the median at T = 6 is below the median at T = 3
  measures   conflicts (primary), seconds; at T = 1 and 2 the number of distinct pasts is counted up to 200
             (supplementary, at most 10 minutes per instance)

TEST 7 - DIMENSION. At a fixed number of cells, does each added dimension multiply the cost by a constant or
growing factor (exponential in d), or by a shrinking one?
  rule       experiments/ea_dimensions.py (d = 3 is equation-3D.py exactly), p = K_d = 4 / (9 (d - 1)), 1 step
  lattices   about 256 cells: 2D 16^2, 3D 6^3 (216), 4D 4^4 (256); 3 fresh instances each (seeds 9700+); no limit
             (5D needs L >= 4, about 17 million variables at 4^5, which does not fit in 8 GB; 3^5 is degenerate)
  verdict    r1 = median(3D) / median(2D), r2 = median(4D) / median(3D), on conflicts + 1 (primary) and seconds
               r2 >= r1 -> EACH DIMENSION MULTIPLIES THE COST BY A CONSTANT OR GROWING FACTOR
               r2 <  r1 -> THE FACTOR PER DIMENSION SHRINKS
             With only three dimensions this is weak evidence either way, and it says nothing about size.
  secondary  about 625 cells (2D 25^2, 3D 8^3, 4D 5^4), 3 instances each, reported but not part of the verdict

TEST 7b - ESCALATION AT A FIXED SIDE (the author's question, added 2026-12-04 at 23:18, before any 7b run).
The defender's actual move: keep the side at 4 and add a dimension, so 4^2 -> 4^3 -> 4^4 (16, 64, 256 cells).
  rule       as test 7 (1 step, p = K_d); new runs: 4^2 and 4^3 (seeds 9900+), and 2D 8^2 as a baseline;
             4^4 and 16^2 are reused from test 7 (same rule, step count and density)
  verdict    on median conflicts + 1 (primary) and seconds:
             f1 = m(4^3) / m(4^2), f2 = m(4^4) / m(4^3)   -> f2 >= f1: GROWING FACTOR PER DIMENSION, else SHRINKING
             against the same cells in 2D (4^2 -> 8^2 -> 16^2): DIMENSION BEATS SIZE if m(4^4) / m(4^2) exceeds
             m(16^2) / m(4^2), i.e. if 4^4 costs more than 16^2
  Note added at 23:18: test 7's primary verdict was already readable when 7b was fixed (conflicts: 4D below 3D).

Usage: python3 ea_deep.py 6 | 7 | 7b | verdict
"""
import csv, math, statistics, sys, time
import numpy as np
from pysat.solvers import Solver
import ea_inversion as E
import ea_dimensions as D
from ea_bloom import Sink

def solve(build, count=0, count_limit=600):
    """build(cnf) returns (c0 vars flat, output lits flat, target flat). Returns status, seconds, stats, pre, pasts."""
    s = Solver(name="cadical153"); cnf = E.CNF(); cnf.clauses = Sink(s)
    v0, out, tgt = build(cnf); cnf.cache.clear()
    for lit, want in zip(out, tgt):
        if isinstance(lit, bool):
            if lit != want: return "unsat", 0.0, {}, None, 0
            continue
        s.add_clause([lit if want else -lit])
    t0 = time.perf_counter(); r = s.solve(); dt = time.perf_counter() - t0; st = s.accum_stats()
    if not r: return "unsat", dt, st, None, 0
    pos = set(v for v in s.get_model() if v > 0); pre = [v in pos for v in v0]; pasts = 1
    if count:
        t1 = time.perf_counter()
        while pasts < count and time.perf_counter() - t1 < count_limit:
            m = set(v for v in s.get_model() if v > 0)
            s.add_clause([-v if v in m else v for v in v0])
            if not s.solve(): break
            pasts += 1
    s.delete()
    return "found", dt, st, pre, pasts

def test6():
    p = 0.5; L = 4
    with open("ea_deep6.csv", "w") as out:
        out.write("T,run,status,seconds,conflicts,decisions,differs,pasts,verified\n"); out.flush()
        for T in range(1, 7):
            for r in range(3):
                print(f"{time.strftime('%H:%M:%S')} start T={T} run={r}", flush=True)
                rng = np.random.default_rng(9100 + 10 * T + r); c0 = E.random_lattice(3, L, p, rng)
                tgt = E.forward(3, c0, T, p); holder = {}
                def build(cnf):
                    v = [[[cnf.var() for _ in range(L)] for _ in range(L)] for _ in range(L)]; holder["v"] = v
                    c, nc = v, E.zeros_like(v); br = E.branches(p, 27)
                    for _ in range(T):
                        new = E.step3d(cnf, c, nc, br); c, nc = new, c
                    return E.flat(v), E.flat(c), E.flat(tgt)
                st, dt, s, pre, pasts = solve(build, count=200 if T <= 2 else 0)
                ok = diff = 0
                if pre is not None:
                    pre3 = [[pre[(x * L + y) * L:(x * L + y + 1) * L] for y in range(L)] for x in range(L)]
                    ok = int(E.forward(3, pre3, T, p) == tgt)
                    diff = float(np.mean(np.array(pre) != np.array(E.flat(c0))))
                out.write(f"{T},{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},{diff:.3f},"
                          f"{pasts if T <= 2 else ''},{ok}\n"); out.flush()
                print(f"{time.strftime('%H:%M:%S')} done  T={T} run={r} {st} {dt:.0f}s conflicts={s.get('conflicts')}"
                      f" pasts={pasts if T <= 2 else '-'}", flush=True)

def test7():
    jobs = [(2, 16), (3, 6), (4, 4), (2, 25), (3, 8), (4, 5)]
    with open("ea_deep7.csv", "w") as out:
        out.write("d,L,cells,run,status,seconds,conflicts,decisions,verified\n"); out.flush()
        for d, L in jobs:
            p = D.K(d)
            for r in range(3):
                print(f"{time.strftime('%H:%M:%S')} start d={d} L={L} run={r}", flush=True)
                rng = np.random.default_rng(9700 + 100 * d + 10 * L + r)
                c0 = [bool(v) for v in rng.random(L ** d) < p]; tgt = D.run_steps(E.CNF(), c0, d, L, 1, p)
                def build(cnf):
                    v = [cnf.var() for _ in range(L ** d)]
                    return v, D.run_steps(cnf, v, d, L, 1, p), tgt
                st, dt, s, pre, _ = solve(build)
                ok = int(pre is not None and D.run_steps(E.CNF(), pre, d, L, 1, p) == tgt)
                out.write(f"{d},{L},{L**d},{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},{ok}\n"); out.flush()
                print(f"{time.strftime('%H:%M:%S')} done  d={d} L={L} run={r} {st} {dt:.0f}s conflicts={s.get('conflicts')}", flush=True)

def test7b():
    with open("ea_deep7b.csv", "w") as out:
        out.write("d,L,cells,run,status,seconds,conflicts,decisions,verified\n"); out.flush()
        for d, L in ((2, 4), (3, 4), (2, 8)):
            p = D.K(d)
            for r in range(3):
                rng = np.random.default_rng(9900 + 100 * d + 10 * L + r)
                c0 = [bool(v) for v in rng.random(L ** d) < p]; tgt = D.run_steps(E.CNF(), c0, d, L, 1, p)
                def build(cnf):
                    v = [cnf.var() for _ in range(L ** d)]
                    return v, D.run_steps(cnf, v, d, L, 1, p), tgt
                st, dt, s, pre, _ = solve(build)
                ok = int(pre is not None and D.run_steps(E.CNF(), pre, d, L, 1, p) == tgt)
                out.write(f"{d},{L},{L**d},{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},{ok}\n"); out.flush()
                print(f"done d={d} L={L} run={r} {st} {dt:.1f}s conflicts={s.get('conflicts')} verified={ok}", flush=True)

def verdict7b():
    rows = list(csv.DictReader(open("ea_deep7b.csv"))) + list(csv.DictReader(open("ea_deep7.csv")))
    for col, add in (("conflicts", 1), ("seconds", 0)):
        m = {}
        for d, L in ((2, 4), (3, 4), (4, 4), (2, 8), (2, 16)):
            v = [float(r[col]) + add for r in rows if r["d"] == str(d) and r["L"] == str(L) and r["status"] == "found"]
            m[(d, L)] = statistics.median(v)
        print(f"[{col}] 4^2 {m[(2,4)]:.4g}, 4^3 {m[(3,4)]:.4g}, 4^4 {m[(4,4)]:.4g}; 2D 8^2 {m[(2,8)]:.4g}, 16^2 {m[(2,16)]:.4g}")
        if m[(2, 4)] == 0: print("  4^2 too fast to time; factors only on conflicts"); continue
        f1 = m[(3, 4)] / m[(2, 4)]; f2 = m[(4, 4)] / m[(3, 4)]
        print(f"  f1 = {f1:.3g}, f2 = {f2:.3g} -> " + ("GROWING FACTOR PER DIMENSION" if f2 >= f1 else "SHRINKING FACTOR PER DIMENSION"))
        print(f"  4^4 vs 16^2 (same 256 cells): {m[(4,4)]:.4g} vs {m[(2,16)]:.4g} -> " +
              ("DIMENSION BEATS SIZE" if m[(4, 4)] > m[(2, 16)] else "SIZE ALONE DOES AS WELL"))

def med(rows, key, col, val):
    v = [float(r[col]) for r in rows if r[key] == val and r["status"] == "found"]
    return statistics.median(v) if len(v) == 3 else None

def verdict(running=None):
    """running: {T: [seconds elapsed of unsolved runs]} for test 6, passed by hand while runs are still going."""
    rows = list(csv.DictReader(open("ea_deep6.csv"))) if True else []
    print("TEST 6 (depth, 3D 4^3, p = 0.5)")
    for col in ("conflicts", "seconds"):
        m = {T: med(rows, "T", col, str(T)) for T in range(1, 7)}
        print(f"  [{col}] medians: " + ", ".join(f"T={T}: {v:.4g}" for T, v in m.items() if v is not None))
        if any(m[T] is None for T in (1, 2, 3)): print("  fit not possible yet"); continue
        x = np.array([1, 2, 3.0]); y = np.log([m[1], m[2], m[3]])
        k, a = np.polyfit(np.log(x), y, 1); b, a2 = np.polyfit(x, y, 1); sides = []
        for T in (5, 6):
            line = math.exp((a + k * math.log(T) + a2 + b * T) / 2)
            if m[T] is not None:
                side = "exponential" if m[T] > line else "polynomial"
                print(f"  T={T}: median {m[T]:.4g}, line {line:.4g} -> {side} side"); sides.append(side)
            elif col == "seconds" and running and len([t for t in running.get(T, []) if t > line]) >= 2:
                print(f"  T={T}: 2 runs unsolved past the line {line:.4g} s -> exponential side"); sides.append("exponential")
            else:
                print(f"  T={T}: line {line:.4g}, no median yet")
        if len(sides) == 2:
            print("  VERDICT:", "DEPTH GROWS EXPONENTIALLY (at this size)" if sides == ["exponential"] * 2 else
                  "DEPTH DOES NOT GROW EXPONENTIALLY" if sides == ["polynomial"] * 2 else "UNDECIDED")
        if m[6] is not None and m[3] is not None and m[6] < m[3]: print("  SATURATES")
    pasts = [(r["T"], r["pasts"]) for r in rows if r["pasts"]]
    if pasts: print("  distinct pasts found (cap 200):", pasts)
    try: rows7 = list(csv.DictReader(open("ea_deep7.csv")))
    except FileNotFoundError: return
    print("TEST 7 (dimension, 1 step, p = K_d)")
    for budget, Ls in (("~256 cells", ("16", "6", "4")), ("~625 cells (secondary)", ("25", "8", "5"))):
        for col, add in (("conflicts", 1), ("seconds", 0)):
            ms = []
            for d, L in zip((2, 3, 4), Ls):
                v = [float(r[col]) + add for r in rows7 if r["d"] == str(d) and r["L"] == L and r["status"] == "found"]
                ms.append(statistics.median(v) if len(v) == 3 else None)
            print(f"  {budget} [{col}] medians 2D/3D/4D: {ms}")
            if None not in ms and ms[0] > 0:
                r1, r2 = ms[1] / ms[0], ms[2] / ms[1]
                print(f"    r1 = {r1:.3g}, r2 = {r2:.3g} -> " + ("EACH DIMENSION MULTIPLIES THE COST BY A CONSTANT OR "
                      "GROWING FACTOR" if r2 >= r1 else "THE FACTOR PER DIMENSION SHRINKS"))

if __name__ == "__main__":
    {"6": test6, "7": test7, "7b": test7b, "verdict": verdict, "verdict7b": verdict7b}[sys.argv[1]]()
