"""Pre-registered test 11: how the attack cost grows with lattice size, within 3D, in the escalation setting.

Fixed on Thu 10 Dec 2026 at 13:06 Berlin, approved by the author, before any run of this test. Nothing below may
change afterwards. A full pre-registered test, not a pilot: it replaces the 4D/5D pilot runs on the laptop.
First run: the author's Mac, Fri 11 Dec 2026, morning.

Question. Inside one dimension, does the cost of running the automaton backwards grow exponentially or
polynomially in the number of cells? Test 10 asked about escalation across dimensions and cannot be decided on this
hardware; this test asks the size question on instances the solvers can actually finish.

What a verdict means (tenet 9 of HANDOFF.md). It describes how the cost of two SAT solvers grows across the sizes
tested, in this setting. It is not a statement about the complexity of the predecessor problem, and it says nothing
about the encryption (tenet 1).

  setting    the escalation setting of experiments/escalation (ea_core.py): 3D, coupling p(1-p) = K_3 = 2/9 with
             the dense root p = 2/3, one drive plane (x-y), one step, periodic boundaries; compact encoding
             (compact_step), solutions checked with the reference rule (drive_step).
  sizes      the boxes in SIDES, from 4x4x4 (64 cells) to 6x6x6 (216 cells), growing one side by one at a time
             (first z, which is outside the drive plane, then y, then x). Boxes rather than cubes, because the pilot
             (below) solved 4^3 and 5^3 but not 6^3 to 9^3 within 5 M conflicts: cubes alone would give too few
             solvable sizes. Chosen from that pilot, on separate instances that are not part of the test.
  instances  RUNS starting lattices per size, each cell alive with probability p, drawn from the physical jitter
             source (jitter.py, as in ea_challenge.py; no seeded generator). All instances are drawn at the start
             and written to instances.json (starting lattice and target) before any solving, and never redrawn.
  solvers    CaDiCaL 1.5.3 and Glucose 4 (python-sat), each on every instance, budget BUDGET conflicts per run.
             A run that hits the budget is censored: its cost is only known to be at least BUDGET.
  measure    per solver and box: the median conflicts over the RUNS instances. A median is censored when fewer
             than a majority of runs were solved.
  verdict    per solver, on the sizes with uncensored medians (at least 4 such sizes, else UNDECIDED):
               fit E: ln C = a + b n        (exponential in cells)
               fit P: ln C = a + k ln n     (polynomial in cells)
             by least squares on ln(median); R = RSS_P / RSS_E.
               R >= 2 and b > 0  -> EXPONENTIAL
               R <= 1/2          -> POLYNOMIAL
               otherwise         -> UNDECIDED
             Censored sizes can only rule out: if the lower bound at a censored size exceeds fit P's prediction for
             that size, POLYNOMIAL is excluded and a POLYNOMIAL verdict becomes UNDECIDED.
             Overall: EXPONENTIAL only if both solvers say EXPONENTIAL; POLYNOMIAL only if both say POLYNOMIAL;
             MIXED if they disagree; otherwise UNDECIDED.
  public line if EXPONENTIAL: "In the 3D escalation setting, the cost of CaDiCaL and Glucose grew exponentially with
             lattice size from 64 to 216 cells (pre-registered test 11); this is solver evidence, not a proof."
  machine    the author's Mac (Intel, 8 physical cores), WORKERS parallel runs, recorded in the results.
PILOT (size selection only, excluded from the verdict): one instance per cube side 4..9 from the cloud workspace's
  jitter, CaDiCaL only, 5 M conflict cap, run on 10 Dec 2026 before this file was fixed (ea_test11_pilot.csv):
  4^3 found at 124,244 conflicts (8.5 s), 5^3 at 650,050 (75 s), 6^3, 7^3, 8^3 and 9^3 unsolved at 5 M (about 16 min).

Usage: python3 experiments/ea_test11.py draw | run | report     (results in experiments/ea_test11/)
"""
import csv, json, math, multiprocessing as mp, os, statistics, sys, time
import numpy as np

cells = lambda L: int(np.prod(L))
name = lambda L: "x".join(map(str, L))

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "escalation")); sys.path.insert(0, os.path.join(HERE, ".."))
import ea_core as K

D, Q, PLANES = 3, 6 / 27, ((0, 1),)
P = (1 + math.sqrt(1 - 4 * Q)) / 2                         # dense root: 2/3
SIDES = [(4, 4, 4), (4, 4, 5), (4, 5, 5), (5, 5, 5), (5, 5, 6), (5, 6, 6), (6, 6, 6)]
RUNS = 9
BUDGET = 50_000_000
SOLVERS = ["cadical153", "glucose4"]
WORKERS = int(os.environ.get("T11_WORKERS", 3))
OUT = os.environ.get("T11_OUT", os.path.join(HERE, "ea_test11"))
if os.environ.get("T11_SMOKE"):                            # self-test only: tiny sizes and budget
    SIDES, RUNS, BUDGET = [(4, 4, 4), (4, 4, 5)], 2, 20_000
FIELDS = ["solver", "L", "run", "status", "conflicts", "seconds", "verified", "clock"]


def draw_lattice(n):
    import jitter
    u = jitter.bits(16 * n).reshape(-1, 16).astype(np.uint32) @ (np.uint32(1) << np.arange(16, dtype=np.uint32))
    return [bool(v) for v in (u < P * 65536)]


def draw():
    os.makedirs(OUT, exist_ok=True); path = os.path.join(OUT, "instances.json")
    if os.path.exists(path):
        sys.exit("instances.json exists; instances are never redrawn")
    inst = {}
    for L in SIDES:
        n = cells(L)
        for r in range(RUNS):
            c0 = draw_lattice(n)
            tgt = K.drive_step(K.CNF(), c0, [False] * n, D, L, Q, PLANES)
            inst[f"{name(L)}-{r}"] = {"start": "".join("1" if v else "0" for v in c0),
                                "target": "".join("1" if v else "0" for v in tgt)}
    json.dump({"setting": {"d": D, "q": Q, "p": P, "planes": PLANES, "boxes": [list(L) for L in SIDES], "runs": RUNS},
               "drawn": time.strftime("%Y-%m-%d %H:%M:%S"), "instances": inst}, open(path, "w"))
    print(f"drew {len(inst)} instances into {path}")


def solve_one(solver, L, target, budget):
    from pysat.solvers import Solver
    n = cells(L)
    s = Solver(name=solver); cnf = K.CNF(); cnf.clauses = K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = K.compact_step(cnf, v, [False] * n, D, L, Q, PLANES); cnf.cache.clear()
    tgt = [ch == "1" for ch in target]
    for lit, want in zip(out, tgt):
        if isinstance(lit, bool):
            if lit != want:
                s.delete(); return "unsat", 0, 0.0, ""
        else:
            s.add_clause([lit if want else -lit])
    t0 = time.perf_counter(); s.conf_budget(budget); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; ok = ""
    if res:
        pos = set(x for x in s.get_model() if x > 0)
        ok = int(K.drive_step(K.CNF(), [x in pos for x in v], [False] * n, D, L, Q, PLANES) == tgt)
    s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, sec, ok


def work(job):
    solver, L, r, target, path = job
    status, conf, sec, ok = solve_one(solver, L, target, BUDGET)
    row = dict(solver=solver, L=name(L), run=r, status=status, conflicts=conf, seconds=round(sec, 1), verified=ok,
               clock=time.strftime("%Y-%m-%d %H:%M:%S"))
    line = ",".join(str(row[f]) for f in FIELDS) + "\n"
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT); os.write(fd, line.encode()); os.close(fd)
    print(f"{row['clock']}  {solver} {name(L)} run {r}: {status} at {conf:,} conflicts ({sec:.0f} s)", flush=True)


def rows(path):
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def run():
    inst = json.load(open(os.path.join(OUT, "instances.json")))["instances"]
    path = os.path.join(OUT, "results.csv")
    if not os.path.exists(path):
        open(path, "w").write(",".join(FIELDS) + "\n")
    done = {(x["solver"], x["L"], int(x["run"])) for x in rows(path)}
    jobs = [(s, L, r, inst[f"{name(L)}-{r}"]["target"], path) for L in SIDES for r in range(RUNS) for s in SOLVERS
            if (s, name(L), r) not in done]                      # smallest sizes first; resumes after an interruption
    print(f"{len(jobs)} runs to do ({len(done)} done), {WORKERS} workers, budget {BUDGET:,}", flush=True)
    with mp.Pool(WORKERS) as pool:
        for _ in pool.imap_unordered(work, jobs):
            pass
    report()


def fits(ns, cs):
    y = np.log(cs); out = {}
    for name, x in (("E", np.array(ns, float)), ("P", np.log(ns))):
        A = np.vstack([np.ones_like(x), x]).T
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        out[name] = (coef, float(((A @ coef - y) ** 2).sum()))
    return out


def verdict_for(solver, data):
    med, cens = {}, {}
    for L in SIDES:
        v = [x for x in data if x["solver"] == solver and x["L"] == name(L)]
        if len(v) < RUNS:
            return f"incomplete ({name(L)} has {len(v)} of {RUNS} runs)", None
        if any(x["status"] == "found" and x["verified"] != "1" for x in v):
            return f"INVALID: an unverified solution at {name(L)}", None
        med[L] = statistics.median(int(x["conflicts"]) for x in v)
        cens[L] = sum(x["status"] == "found" for x in v) < RUNS // 2 + 1
    good = [L for L in SIDES if not cens[L]]
    lines = [f"  {solver}: " + ", ".join(f"{name(L)} {'>=' if cens[L] else ''}{med[L]:,.0f}" for L in SIDES)]
    if len(good) < 4:
        return "UNDECIDED (fewer than 4 uncensored sizes)", lines
    ns = [cells(L) for L in good]; f = fits(ns, [max(med[L], 1) for L in good])
    (aE, bE), rssE = f["E"]; (aP, kP), rssP = f["P"]
    R = rssP / rssE if rssE > 0 else math.inf
    lines.append(f"    fit E: ln C = {aE:.3f} + {bE:.5f} n   RSS {rssE:.4f}")
    lines.append(f"    fit P: ln C = {aP:.3f} + {kP:.3f} ln n   RSS {rssP:.4f}   R = RSS_P/RSS_E = {R:.3f}")
    v = "EXPONENTIAL" if (R >= 2 and bE > 0) else "POLYNOMIAL" if R <= 0.5 else "UNDECIDED"
    for L in SIDES:
        if cens[L] and med[L] > math.exp(aP + kP * math.log(cells(L))):
            lines.append(f"    censored {name(L)}: lower bound {med[L]:,.0f} exceeds fit P's prediction, P excluded")
            if v == "POLYNOMIAL":
                v = "UNDECIDED"
    return v, lines


def report():
    data = rows(os.path.join(OUT, "results.csv")); per = {}
    print("Median conflicts per size ('>=' = censored):")
    for s in SOLVERS:
        v, lines = verdict_for(s, data); per[s] = v
        for ln in lines or []:
            print(ln)
        print(f"  verdict {s}: {v}")
    vals = list(per.values())
    overall = ("EXPONENTIAL" if all(v == "EXPONENTIAL" for v in vals) else
               "POLYNOMIAL" if all(v == "POLYNOMIAL" for v in vals) else
               "MIXED" if "EXPONENTIAL" in vals and "POLYNOMIAL" in vals else "UNDECIDED")
    print("\nOVERALL:", overall)


if __name__ == "__main__":
    {"draw": draw, "run": run, "report": report}[sys.argv[1]]()
