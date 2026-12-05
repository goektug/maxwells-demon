"""Pre-registered test 10: escalating dimensions during an attack, 4^2 -> 4^3 -> 4^4 -> 4^5.

Fixed on 2026-12-05 at 02:39 Berlin, before any run of this test.
The author's core idea: when an attack is detected, escalate the automaton from 2D to 3D to 4D to 5D, using the
dimensional approximation K_d = 4/(9(d-1)) to set the coupling in every dimension, so the attacker is overwhelmed.

  setup      the most promising setting so far (test 7d): coupling p(1-p) = K_d (2D: 1/8), the dense root
             (2D 0.854, 3D 2/3, 4D 0.819, 5D 0.873), one drive plane per pair of axes (x-y; x-y and z-w in 4D and
             5D), 1 step, side 4: 4^2, 4^3, 4^4, 4^5. Instances: test 7d's seeds (9980 + 100 d + 10 L + run).
  encoding   ea_compact.step (shared binary partial sums), identical in result to ea_drive.step (0 mismatches on
             random lattices in 2D-5D). The unary counters of ea_drive run out of 8 GB in 5D; this one needs
             0.7 GB at 4^5. On test 7d's instances it costs a similar number of conflicts (4^3: 8.7-144 k against
             11.6-112 k), so it does not make the attacker's job artificially hard.
  runs       3 per dimension, CaDiCaL 1.5.3, budget 10,000,000 conflicts; a censored run counts as >= the budget
  measure    attacker: median conflicts C_d. Defender: one forward step reads cells x 3^d neighbours
             (4^2: 144, 4^3: 1,728, 4^4: 20,736, 4^5: 248,832). Relative cost R_d = C_d / reads_d.
             Escalation factor per step: f_23 = R_3 / R_2, f_34 = R_4 / R_3, f_45 = R_5 / R_4.
  verdict    f_34 >= f_23 and f_45 >= f_34 -> ESCALATION OVERWHELMS (each added dimension multiplies the
                                              attacker's relative cost by a constant or growing factor)
             f_34 <  f_23 and f_45 <  f_34 -> THE ADVANTAGE PER DIMENSION SHRINKS
             anything else                -> MIXED
             A factor whose numerator is censored is a lower bound: it counts as ">=" if the bound already exceeds
             the previous factor; otherwise that step is undecided and so is the verdict.
             Machine: 2 cores, 8 GB. Three runs per dimension give a lean, not a proof.
Supplementary (added 2026-12-05 02:47, after the start; not part of the verdict): the defender's forward step
  can share partial sums too (ea_forward.py, identical result), reading about 3d cells per cell instead of 3^d.
  verdict() also prints the factors with that cheaper defender (4^d x 3d reads).
Usage: python3 ea_test10.py A | B | verdict
"""
import csv, glob, math, os, statistics, sys, time
import numpy as np
from pysat.solvers import Solver
import ea_compact as C, ea_drive as V, ea_inversion as E
from ea_bloom import Sink

CFG = {2: (1 / 8, ((0, 1),)), 3: (6 / 27, ((0, 1),)), 4: (4 / 27, ((0, 1), (2, 3))), 5: (4 / 36, ((0, 1), (2, 3)))}
BUDGET = 10_000_000; L = 4
JOBS = {"A": [(d, r) for d in (2, 3, 4) for r in range(3)], "B": [(5, r) for r in range(3)]}

def run(tag):
    path = f"ea_test10_{tag}.csv"
    done = {(int(r["d"]), int(r["run"])) for r in csv.DictReader(open(path))} if os.path.exists(path) else set()
    with open(path, "a") as out:
        if not done: out.write("d,L,run,status,conflicts,seconds,verified\n"); out.flush()
        for d, r in JOBS[tag]:
            if (d, r) in done: continue
            q, pl = CFG[d]; p = (1 + math.sqrt(1 - 4 * q)) / 2; n = L ** d
            rng = np.random.default_rng(9980 + 100 * d + 10 * L + r)
            c0 = [bool(v) for v in rng.random(n) < p]; tgt = V.step(E.CNF(), c0, [False] * n, d, L, q, pl)
            s = Solver(name="cadical153"); cnf = E.CNF(); cnf.clauses = Sink(s)
            v = [cnf.var() for _ in range(n)]; outl = C.step(cnf, v, [False] * n, d, L, q, pl); cnf.cache.clear()
            for lit, want in zip(outl, tgt):
                if not isinstance(lit, bool): s.add_clause([lit if want else -lit])
            s.conf_budget(BUDGET); t0 = time.perf_counter(); res = s.solve_limited(); dt = time.perf_counter() - t0
            cf = s.accum_stats().get("conflicts"); ok = 0
            if res:
                pos = set(x for x in s.get_model() if x > 0); pre = [x in pos for x in v]
                ok = int(V.step(E.CNF(), pre, [False] * n, d, L, q, pl) == tgt)
            st = "found" if res else "censored" if res is None else "unsat"; s.delete()
            out.write(f"{d},{L},{r},{st},{cf},{dt:.1f},{ok}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} 4^{d} run={r} {st} conflicts={cf} {dt:.0f}s verified={ok}", flush=True)

def verdict():
    rows = [r for f in glob.glob("ea_test10_[AB].csv") for r in csv.DictReader(open(f))]
    R, lower = {}, {}
    for d in (2, 3, 4, 5):
        v = [r for r in rows if int(r["d"]) == d]
        if len(v) < 3: print(f"4^{d}: {len(v)} of 3 runs done"); continue
        cs = [float(r["conflicts"]) if r["status"] == "found" else BUDGET for r in v]
        med = statistics.median(cs); lower[d] = sum(r["status"] == "found" for r in v) < 2
        R[d] = med / (L ** d * 3 ** d)
        print(f"4^{d}: conflicts {[int(c) for c in cs]}, median {med:.0f}{' (>=, censored)' if lower[d] else ''}, R = {R[d]:.4g}")
    f = {}
    for a, b in ((2, 3), (3, 4), (4, 5)):
        if a in R and b in R: f[(a, b)] = R[b] / R[a]; print(f"f_{a}{b} = {f[(a, b)]:.4g}{' (lower bound)' if lower[b] else ''}")
    if len(f) < 3: print("not all dimensions finished"); return
    steps = []
    for prev, cur in (((2, 3), (3, 4)), ((3, 4), (4, 5))):
        if f[cur] >= f[prev]: steps.append(">=")
        elif lower[cur[1]]: steps.append("?")
        else: steps.append("<")
    v = ("ESCALATION OVERWHELMS" if steps == [">=", ">="] else "THE ADVANTAGE PER DIMENSION SHRINKS" if steps == ["<", "<"]
         else "UNDECIDED" if "?" in steps else "MIXED")
    print("VERDICT:", v)
    Rf = {d: R[d] * 3 ** d / (3 * d) for d in R}
    print("supplementary, defender with shared sums (3d reads per cell): " +
          ", ".join(f"f_{a}{b} = {Rf[b] / Rf[a]:.4g}" for a, b in ((2, 3), (3, 4), (4, 5))))

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else run(sys.argv[1])
