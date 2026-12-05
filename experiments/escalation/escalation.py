"""Test 10, Colab extension: escalate 4^2 -> 4^3 -> 4^4 -> 4^5 with much larger budgets.

Same setting, instances and rule as pre-registered test 10 (experiments/ea_test10.py, fixed 2026-12-05 02:39 Berlin);
this extension, fixed 2026-12-05 03:20 Berlin before any Colab run, only raises the budget and adds checkpoints:
  * every run climbs through budgets of 10, 20, 40, 80, 160 and 320 million conflicts without restarting the solver
    (it keeps what it has learned); after each budget it appends a line to the results file, so a lost session
    still leaves a lower bound;
  * optional 6D (set ESC_6D=1): 4^6 with K_6 = 4/45, reported as supplementary f_56, not part of the verdict;
  * 3 instances per dimension (ESC_RUNS=1 gives a pilot with run 0 only, labelled as such), one per CPU in parallel; 4^2 and 4^3 are rerun here (seconds) for consistency;
  * verdict: test 10's rule, on medians of conflicts (an unsolved run counts as >= its last checkpoint):
      R_d = median conflicts / (4^d x 3^d), f_23 = R_3/R_2, f_34 = R_4/R_3, f_45 = R_5/R_4
      f_34 >= f_23 and f_45 >= f_34 -> ESCALATION OVERWHELMS;  both <  -> THE ADVANTAGE PER DIMENSION SHRINKS;
      otherwise MIXED; a censored factor that does not yet exceed the previous one -> UNDECIDED.
Usage: python escalation.py run [results_dir]   |   python escalation.py report [results_dir]
"""
import csv, math, multiprocessing as mp, os, statistics, sys, time
import numpy as np
from pysat.solvers import Solver
import ea_core as K

CFG = {2: (1 / 8, ((0, 1),)), 3: (6 / 27, ((0, 1),)), 4: (4 / 27, ((0, 1), (2, 3))), 5: (4 / 36, ((0, 1), (2, 3))),
       6: (4 / 45, ((0, 1), (2, 3), (4, 5)))}     # 6D: optional, supplementary (K_6 = 4/45, one plane per pair of axes)
DIMS = (2, 3, 4, 5, 6) if os.environ.get("ESC_6D") else (2, 3, 4, 5)
L = 4; RUNS = int(os.environ.get("ESC_RUNS", 0)) or 3     # ESC_RUNS=1: pilot, run 0 only
STEPS = [10_000_000, 20_000_000, 40_000_000, 80_000_000, 160_000_000, 320_000_000]
if os.environ.get("ESC_MAX"):                                   # e.g. ESC_MAX=1280000000 adds 640 M and 1,280 M
    while STEPS[-1] * 2 <= int(os.environ["ESC_MAX"]): STEPS.append(STEPS[-1] * 2)
if os.environ.get("ESC_SMOKE"): STEPS = [2_000, 4_000]           # quick self-test only
FIELDS = ["d", "run", "checkpoint", "status", "conflicts", "seconds", "verified", "clock"]

def instance(d, r):
    q, pl = CFG[d]; p = (1 + math.sqrt(1 - 4 * q)) / 2; n = L ** d
    rng = np.random.default_rng(9980 + 100 * d + 10 * L + r)          # = test 10's instances
    c0 = [bool(v) for v in rng.random(n) < p]
    return q, pl, n, K.drive_step(K.CNF(), c0, [False] * n, d, L, q, pl)

def log(path, row):
    line = ",".join(str(row[f]) for f in FIELDS) + "\n"
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT); os.write(fd, line.encode()); os.close(fd)

def work(job):
    d, r, path = job
    q, pl, n, tgt = instance(d, r)
    s = Solver(name="cadical153"); cnf = K.CNF(); cnf.clauses = K.Sink(s)
    v = [cnf.var() for _ in range(n)]; out = K.compact_step(cnf, v, [False] * n, d, L, q, pl); cnf.cache.clear()
    for lit, want in zip(out, tgt):
        if not isinstance(lit, bool): s.add_clause([lit if want else -lit])
    t0 = time.perf_counter(); done = 0
    for cp in STEPS:
        s.conf_budget(max(cp - done, 1)); res = s.solve_limited()
        done = s.accum_stats().get("conflicts", 0); ok = ""
        if res:
            pos = set(x for x in s.get_model() if x > 0)
            ok = int(K.drive_step(K.CNF(), [x in pos for x in v], [False] * n, d, L, q, pl) == tgt)
        status = "found" if res else "unsat" if res is False else "unsolved"
        log(path, dict(d=d, run=r, checkpoint=cp, status=status, conflicts=done, seconds=round(time.perf_counter() - t0, 1),
                       verified=ok, clock=time.strftime("%Y-%m-%d %H:%M:%S")))
        print(f"{time.strftime('%H:%M:%S')}  4^{d} run {r}: {status} at {done:,} conflicts ({time.perf_counter() - t0:.0f} s)", flush=True)
        if res is not None: break
    s.delete()
    return d, r

def read(path):
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []

def finished(rows):
    fin = set()
    for row in rows:
        if row["status"] in ("found", "unsat") or int(row["checkpoint"]) >= STEPS[-1]: fin.add((int(row["d"]), int(row["run"])))
    return fin

def run(outdir):
    os.makedirs(outdir, exist_ok=True); path = os.path.join(outdir, "escalation.csv")
    if not os.path.exists(path): open(path, "w").write(",".join(FIELDS) + "\n")
    fin = finished(read(path))
    only = {int(x) for x in os.environ.get("ESC_ONLY", "").split(",") if x.strip()}   # e.g. ESC_ONLY=1,2: skip run 0
    jobs = [(d, r, path) for d in DIMS for r in range(RUNS) if (d, r) not in fin and (not only or r in only)]
    print(f"{len(jobs)} runs to do ({len(fin)} already finished); CPUs: {os.cpu_count()}", flush=True)
    workers = int(os.environ.get("ESC_WORKERS", 0)) or max(1, min(os.cpu_count() or 1, 4))
    print(f"parallel runs: {workers}", flush=True)
    with mp.Pool(workers) as pool:
        for _ in pool.imap_unordered(work, jobs): pass
    report(outdir)

def report(outdir):
    rows = read(os.path.join(outdir, "escalation.csv")); best = {}
    for row in rows:                                      # per run: solved value, or the highest checkpoint reached
        key = (int(row["d"]), int(row["run"])); c = int(row["conflicts"]); found = row["status"] == "found"
        if key not in best or found or c > best[key][0]: best[key] = (c, found)
    R, lower = {}, {}
    print("\nPer dimension (conflicts; '>=' = still unsolved at that checkpoint):")
    for d in sorted({k[0] for k in best} | {2, 3, 4, 5}):
        v = [best[(d, r)] for r in range(RUNS) if (d, r) in best]
        if len(v) < RUNS: print(f"  4^{d}: {len(v)} of {RUNS} runs started"); continue
        med = statistics.median(c for c, _ in v); lower[d] = sum(f for _, f in v) < len(v) // 2 + 1   # median censored?
        R[d] = med / (L ** d * 3 ** d)
        print(f"  4^{d}: " + ", ".join(f"{'' if f else '>='}{c:,}" for c, f in v) + f"   median {'>=' if lower[d] else ''}{med:,.0f}")
    print("\nShare of runs solved within each budget:")
    for cp in STEPS:
        cells = []
        for d in sorted({k[0] for k in best}):
            v = [best[(d, r)] for r in range(RUNS) if (d, r) in best]
            if v: cells.append(f"4^{d} {sum(1 for c, f in v if f and c <= cp)}/{len(v)}")
        print(f"  {cp:>13,}: " + "   ".join(cells))
    f = {}
    for a, b in ((2, 3), (3, 4), (4, 5)):
        if a in R and b in R:
            f[(a, b)] = R[b] / R[a]; print(f"f_{a}{b} = {f[(a, b)]:.4g}{' (lower bound)' if lower[b] else ''}")
    if 5 in R and 6 in R: print(f"supplementary: f_56 = {R[6] / R[5]:.4g}{' (lower bound)' if lower[6] else ''}")
    if len(f) < 3: print("\nVerdict: not all dimensions have three runs yet."); return
    steps = []
    for prev, cur in (((2, 3), (3, 4)), ((3, 4), (4, 5))):
        steps.append(">=" if f[cur] >= f[prev] else ("?" if lower[cur[1]] else "<"))
    v = ("ESCALATION OVERWHELMS" if steps == [">=", ">="] else "THE ADVANTAGE PER DIMENSION SHRINKS" if steps == ["<", "<"]
         else "UNDECIDED" if "?" in steps else "MIXED")
    print("\nVERDICT:", v)
    if RUNS < 3: print(f"(PILOT with {RUNS} run per dimension: a lean only, not test 10's pre-registered verdict, which uses 3)")

if __name__ == "__main__":
    outdir = sys.argv[2] if len(sys.argv) > 2 else "results"
    run(outdir) if sys.argv[1] == "run" else report(outdir)
