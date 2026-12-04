"""Patch attack on 3D Equation Automata (1 step): solve slab by slab instead of all at once.

After one step, a cell depends only on starting cells at most 2 away. So: impose the target on the cells of
one x-slab, solve, fix the starting cells that can no longer affect any unconstrained target cell, slide to
the next slab, and backtrack (unfix the last slabs) when a slab has no solution. Each solver call stays small.
Rule: equation-3D.py exactly (ea_dimensions.py, d = 3), p = 6/27.
Usage: python3 ea_patch.py L [seconds]
"""
import sys, time, numpy as np
from pysat.solvers import Solver
from ea_dimensions import K, CNF, run_steps

def patch_attack(L, target, p, width=2, limit=1800):
    cnf = CNF(); c0 = [cnf.var() for _ in range(L ** 3)]
    out = run_steps(cnf, c0, 3, L, 1, p)
    s = Solver(name="cadical153", bootstrap_with=cnf.clauses)
    unit = lambda i: out[i] if target[i] else -out[i]
    cells_at = lambda x: range(x * L * L, (x + 1) * L * L)
    fixed = {}                      # slab x -> list of fixed input literals
    imposed = []; x = 0; t0 = time.perf_counter(); calls = 0; backtracks = 0
    while x < L:
        hi = min(x + width, L)
        trial = imposed + [unit(i) for xx in range(x, hi) for i in cells_at(xx) if not isinstance(out[i], bool)]
        assume = trial + [l for v in fixed.values() for l in v]
        calls += 1
        if s.solve(assumptions=assume):
            m = s.get_model(); imposed = trial
            for xx in range(max(0, x - 2), hi - 2):   # inputs that can no longer touch an unconstrained target
                if xx not in fixed and xx >= 2:       # keep x = 0, 1 free: they wrap around to the last slabs
                    fixed[xx] = [v if m[v - 1] > 0 else -v for v in (c0[i] for i in cells_at(xx))]
            x = hi
        else:
            backtracks += 1
            if not fixed:
                return "unsat", time.perf_counter() - t0, None, calls, backtracks
            for k in sorted(fixed)[-2:]:              # unfix the two most recent slabs and retry
                del fixed[k]
        if time.perf_counter() - t0 > limit:
            return "timeout", time.perf_counter() - t0, None, calls, backtracks
    m = s.get_model(); s.delete()
    return "found", time.perf_counter() - t0, [m[v - 1] > 0 for v in c0], calls, backtracks

if __name__ == "__main__":
    L = int(sys.argv[1]); limit = float(sys.argv[2]) if len(sys.argv) > 2 else 1800
    rng = np.random.default_rng(500 + L); p = K(3)
    c0 = [bool(v) for v in rng.random(L ** 3) < p]; tgt = run_steps(CNF(), c0, 3, L, 1, p)
    st, dt, pre, calls, bt = patch_attack(L, tgt, p, limit=limit)
    ok = pre is not None and run_steps(CNF(), pre, 3, L, 1, p) == tgt
    print(f"3D L={L} cells={L**3}: patch attack {st} in {dt:.1f} s, {calls} solver calls, {bt} backtracks, verified {ok}", flush=True)
