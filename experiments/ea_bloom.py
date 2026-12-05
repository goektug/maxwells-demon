"""Pre-registered test 5: does inversion of the 2D automaton "bloom" late into exponential cost past ~100x100?

Question: the 2D rule at p = sigmoid(1/sqrt(2)) ~ 0.670 looked polynomial up to 64^2 (test 4) but the growth
exponent rose and 100^2 jumped. Does the cost keep accelerating beyond 100^2 (a late bloom), or settle back?
Hypothesis behind the threshold (the author's observation plus ea_2d_conflict.txt): the mean conflict-cluster
size stops growing near L = 80-100; once the lattice is much larger than those clusters the solver may lose
its foothold.

Fixed on 2026-12-04 at 20:21 Berlin, before any of these runs:
  rule       original 2D Equation Automata, p = sigmoid(1/sqrt(2)), 2 steps backwards, previous lattice zero
  attack     SAT (CaDiCaL 1.5.3 via python-sat), same encoding as tests 1-4; NO time limit (author's request)
  sizes      L = 48, 64, 80 (below the threshold), 100 (at), 128, 160 (above); 3 fresh instances each, seeds 7000+
  measures   primary: CaDiCaL conflicts (hardware-independent); also seconds, decisions, propagations,
             and the fraction of cells where the found preimage differs from the planted lattice (structure)
  fits       through the medians at 48^2, 64^2, 80^2 (least squares):
               polynomial   ln y = a + k ln(cells)   -> prediction P(L)
               exponential  ln y = a + b cells       -> prediction E(L)
  verdict    for L = 128 and 160: "exponential side" if median > sqrt(P * E), else "polynomial side"
               both exponential side  -> LATE BLOOM SUPPORTED
               both polynomial side   -> NO LATE BLOOM (polynomial continues)
               split                  -> UNDECIDED
             reported for conflicts (primary) and for seconds (secondary); local slopes printed for every pair
Execution note, added 2026-12-04 20:55 (no change to the rule, sizes, instances or verdict):
  The first attempt ran halves A and B in parallel on 2 cores. Both were killed by the out-of-memory killer
  while building the formula: A at 128^2 run 0 (about 20:29, 3.5 GB) and B at 160^2 run 0 (about 20:40,
  6.3 GB). All 13 runs that finished are kept unchanged. The encoder now streams clauses straight into the
  solver; re-running 48^2 run 2 gave the identical conflict count (132,219), so results are comparable.
  The 5 remaining runs (128^2 runs 0 and 2, 160^2 runs 0-2) restart as C, D (in parallel) and E (alone).
Usage: python3 ea_bloom.py A | B | C | D | E | verdict
"""
import csv, glob, math, statistics, sys, time
import numpy as np
from pysat.solvers import Solver
from ea_inversion import CNF, branches, step2d, zeros_like, flat, forward, random_lattice

P = 1 / (1 + math.exp(-1 / math.sqrt(2)))
SIZES = [48, 64, 80, 100, 128, 160]
JOBS = {"A": [(48, 0), (48, 2), (64, 1), (80, 0), (80, 2), (100, 1), (128, 0), (128, 2), (160, 1)],
        "B": [(48, 1), (64, 0), (64, 2), (80, 1), (100, 0), (100, 2), (128, 1), (160, 0), (160, 2)],
        # restart after the out-of-memory kills (see the note above): same instances, leaner memory
        "C": [(128, 0)], "D": [(128, 2)], "E": [(160, 0), (160, 1), (160, 2)]}

class Sink:
    """Streams clauses straight into the solver instead of keeping Python lists (the first attempt at
    128^2 and 160^2 was killed for running out of memory). Same clauses in the same order, so the solver
    sees an identical formula and its conflict counts are reproducible."""
    def __init__(self, s): self.s = s
    def __iadd__(self, cls):
        for c in cls: self.s.add_clause(c)
        return self

def invert_nolimit(target, T=2):
    s = Solver(name="cadical153")
    cnf = CNF(); cnf.clauses = Sink(s); br = branches(P, 8); L = len(target)
    c0 = [[cnf.var() for _ in range(L)] for _ in range(L)]; c = c0; nc = zeros_like(c0)
    for _ in range(T):
        new = step2d(cnf, c, nc, br); c, nc = new, c
    cnf.cache.clear()
    for lit, want in zip(flat(c), flat(target)):
        if isinstance(lit, bool):
            if lit != want: return "unsat", 0.0, None, {}
            continue
        s.add_clause([lit if want else -lit])
    t0 = time.perf_counter()
    r = s.solve(); dt = time.perf_counter() - t0; stats = s.accum_stats()
    model = s.get_model() if r else None; s.delete()
    if not r: return "unsat", dt, None, stats
    pos = set(v for v in model if v > 0)
    return "found", dt, [[v in pos for v in row] for row in c0], stats

def runs(tag):
    with open(f"ea_bloom_{tag}.csv", "w") as out:
        out.write("L,cells,run,status,seconds,conflicts,decisions,propagations,differs,verified\n"); out.flush()
        for L, r in JOBS[tag]:
            print(f"{time.strftime('%H:%M:%S')} start L={L} run={r}", flush=True)
            rng = np.random.default_rng(7000 + 10 * L + r)
            c0 = random_lattice(2, L, P, rng); tgt = forward(2, c0, 2, P)
            st, dt, pre, s = invert_nolimit(tgt)
            ok = pre is not None and forward(2, pre, 2, P) == tgt
            diff = (np.mean(np.array(pre) != np.array(c0).astype(bool)) if pre is not None else float("nan"))
            out.write(f"{L},{L*L},{r},{st},{dt:.1f},{s.get('conflicts')},{s.get('decisions')},"
                      f"{s.get('propagations')},{diff:.4f},{int(ok)}\n"); out.flush()
            print(f"{time.strftime('%H:%M:%S')} done  L={L} run={r} {st} {dt:.0f}s conflicts={s.get('conflicts')}", flush=True)

def judge(m, name):
    low = [L for L in (48, 64, 80) if L in m]
    x = np.array([L * L for L in low], float); y = np.log([m[L] for L in low])
    k, a = np.polyfit(np.log(x), y, 1); b, a2 = np.polyfit(x, y, 1)
    print(f"\n[{name}] medians: " + ", ".join(f"{L}^2: {m[L]:.4g}" for L in sorted(m)))
    print(f"  polynomial fit k = {k:.2f}; exponential fit b = {b:.3g} per cell")
    Ls = sorted(m)
    for L1, L2 in zip(Ls, Ls[1:]):
        print(f"  local slope {L1}^2 -> {L2}^2: {math.log(m[L2] / m[L1]) / math.log(L2 * L2 / (L1 * L1)):.2f}")
    sides = []
    for L in (128, 160):
        if L not in m: print(f"  {L}^2: no median yet"); continue
        Pp = math.exp(a + k * math.log(L * L)); lnE = a2 + b * L * L; line = math.exp((math.log(Pp) + lnE) / 2)
        side = "exponential" if m[L] > line else "polynomial"; sides.append(side)
        print(f"  {L}^2: median {m[L]:.4g}; polynomial predicts {Pp:.4g}, exponential predicts e^{lnE:.1f}; "
              f"line {line:.4g} -> {side} side")
    if len(sides) == 2:
        v = ("LATE BLOOM SUPPORTED" if sides == ["exponential"] * 2 else
             "NO LATE BLOOM (polynomial continues)" if sides == ["polynomial"] * 2 else "UNDECIDED")
        print(f"  VERDICT ({name}): {v}")

def verdict():
    rows = [r for f in sorted(glob.glob("ea_bloom_[A-E].csv")) for r in csv.DictReader(open(f))]
    for col in ("conflicts", "seconds"):
        m = {}
        for L in SIZES:
            v = [float(r[col]) for r in rows if int(r["L"]) == L and r["status"] == "found"]
            if len(v) >= 2: m[L] = statistics.median(v) if len(v) == 3 else None
            if m.get(L) is None: m.pop(L, None)
        judge(m, col)
    for L in SIZES:
        d = [float(r["differs"]) for r in rows if int(r["L"]) == L and r["status"] == "found"]
        if d: print(f"differs from planted lattice at {L}^2: {np.mean(d):.3f}")

if __name__ == "__main__":
    verdict() if sys.argv[1] == "verdict" else runs(sys.argv[1])
