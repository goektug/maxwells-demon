"""Is Equation Automata hard to run backwards? An attacker's experiment.

Given the lattice after T steps, find ANY starting lattice that leads to it. If that is hard (time growing
exponentially with the lattice size) the rule is a candidate one-way function; if a SAT solver does it quickly,
it is not. Hardness that appears only near the first-order points p = sin^2(pi/8), cos^2(pi/8) would echo the
link between first-order transitions and typical-case hardness (Monasson, Zecchina et al., Nature 1999).

The rule is encoded exactly as the original code runs it: the raster loop order, the three-fold z loop, and
later writes overwriting earlier ones. The threshold (1 - p) * p is evaluated in floating point as in the
original, so each p gives a table of which branch fires for each neighbour count g. In 3D a live cell does not
always rewrite itself, so the dynamics there is second order (the lattice from two steps ago shows through);
the encoding carries both lattices.

The SAT solver (CaDiCaL, through python-sat) plays the attacker; it is not part of the scheme.
"""
import sys, time
import numpy as np
from pysat.solvers import Solver

# ---------------------------------------------------------------- a tiny circuit builder (Tseitin, constant folding)
class CNF:
    def __init__(self):
        self.n = 0; self.clauses = []; self.cache = {}
    def var(self):
        self.n += 1; return self.n
    @staticmethod
    def neg(a):
        return (not a) if isinstance(a, bool) else -a
    def AND(self, a, b):
        if a is False or b is False: return False
        if a is True: return b
        if b is True: return a
        if a == b: return a
        if a == -b: return False
        key = ("and",) + tuple(sorted((a, b)))
        if key in self.cache: return self.cache[key]
        y = self.var(); self.clauses += [[-y, a], [-y, b], [y, -a, -b]]
        self.cache[key] = y; return y
    def OR(self, a, b):
        return self.neg(self.AND(self.neg(a), self.neg(b)))
    def ITE(self, c, t, e):
        if c is True: return t
        if c is False: return e
        if t == e and type(t) == type(e): return t
        if isinstance(t, bool) and isinstance(e, bool):
            return c if t else -c
        key = ("ite", c, t, e)
        if key in self.cache: return self.cache[key]
        y = self.var()
        tl = t if not isinstance(t, bool) else None; el = e if not isinstance(e, bool) else None
        # y = c ? t : e
        if t is True:   self.clauses += [[-c, y]]
        elif t is False: self.clauses += [[-c, -y]]
        else:           self.clauses += [[-c, -y, t], [-c, y, -t]]
        if e is True:   self.clauses += [[c, y]]
        elif e is False: self.clauses += [[c, -y]]
        else:           self.clauses += [[c, -y, e], [c, y, -e]]
        self.cache[key] = y; return y
    def counter(self, lits):
        """at_least[k] for k = 0..len: literal/bool that at least k of lits are true (sequential counter)."""
        consts = sum(1 for a in lits if a is True)
        lits = [a for a in lits if not isinstance(a, bool)]
        key = ("cnt", consts) + tuple(sorted(lits))
        if key in self.cache: return self.cache[key]
        row = [True] + [False] * len(lits)            # at least k of the first i
        for a in lits:
            new = [True]
            for k in range(1, len(lits) + 1):
                new.append(self.OR(row[k], self.AND(row[k - 1], a)))
            row = new
        full = [True] * (consts + 1) + row[1:] + [False] * 0
        full = full + [False] * max(0, consts + len(lits) + 1 - len(full))
        self.cache[key] = full; return full

def at_least(cnf, cnt, k):
    return True if k <= 0 else (cnt[k] if k < len(cnt) else False)
def exactly(cnf, cnt, k):
    return cnf.AND(at_least(cnf, cnt, k), cnf.neg(at_least(cnf, cnt, k + 1)))
def at_most(cnf, cnt, k):
    return cnf.neg(at_least(cnf, cnt, k + 1))

def branches(p, denom):
    """For each neighbour count g: '>' , '<' or '=' as the original's float comparison g/denom vs (1-p)*p."""
    q = (1 - p) * p
    return ['>' if g / denom > q else ('<' if g / denom < q else '=') for g in range(denom + 1)]

# ---------------------------------------------------------------- one step, symbolic (works on bools too)
def step2d(cnf, c, nc, br):
    L = len(c); nc = [row[:] for row in nc]
    for x in range(L):
        xm, xp = (x - 1) % L, (x + 1) % L
        for y in range(L):
            ym, yp = (y - 1) % L, (y + 1) % L
            live = c[x][y]; dead = cnf.neg(live)
            gc = cnf.counter([c[xm][ym], c[xm][y], c[xm][yp], c[x][ym], c[x][yp], c[xp][ym], c[xp][y], c[xp][yp]])
            ge7 = at_least(cnf, gc, 7)
            nc[x][y] = cnf.ITE(dead, ge7, nc[x][y])
            if live is False:
                continue
            mc = cnf.counter([c[xm][yp], c[x][yp], c[xp][yp]]); ncn = cnf.counter([c[xm][ym], c[x][ym], c[xp][ym]])
            kc = cnf.counter([c[xp][ym], c[xp][y], c[xp][yp]]); lc = cnf.counter([c[xm][ym], c[xm][y], c[xm][yp]])
            m1, n1 = exactly(cnf, mc, 1), exactly(cnf, ncn, 1)
            k0, l1 = exactly(cnf, kc, 0), exactly(cnf, lc, 1)
            mle, nle = at_most(cnf, mc, 1), at_most(cnf, ncn, 1)
            mgt, ngt = cnf.neg(mle), cnf.neg(nle)
            condk = cnf.AND(k0, cnf.OR(mle, nle)); condl = cnf.AND(l1, cnf.OR(mgt, ngt))
            gt = [at_least(cnf, gc, g) for g in range(10)]
            def g_is(g): return cnf.AND(gt[g], cnf.neg(gt[g + 1]))
            gr_gt = False; gr_lt = False; gr_eq = False
            for g in range(9):
                if br[g] == '>': gr_gt = cnf.OR(gr_gt, g_is(g))
                elif br[g] == '<': gr_lt = cnf.OR(gr_lt, g_is(g))
                else: gr_eq = cnf.OR(gr_eq, g_is(g))
            le6 = cnf.neg(ge7)
            for z in (-1, 0, 1):
                yz = (y + z) % L
                nc[x][yp] = cnf.ITE(cnf.AND(live, m1), True, nc[x][yp])
                nc[x][ym] = cnf.ITE(cnf.AND(live, n1), True, nc[x][ym])
                nc[xp][yz] = cnf.ITE(cnf.AND(live, condk), True, nc[xp][yz])
                nc[xm][yz] = cnf.ITE(cnf.AND(live, condl), False, nc[xm][yz])
                nc[x][y] = cnf.ITE(live, le6, nc[x][y])                     # h >= 1 always holds for a live cell
                nc[xp][y] = cnf.ITE(cnf.AND(live, gr_gt), True, nc[xp][y])
                nc[xm][y] = cnf.ITE(cnf.AND(live, gr_lt), True, nc[xm][y])
                nc[x][y] = cnf.ITE(cnf.AND(live, gr_eq), True, nc[x][y])
    return nc

def step3d(cnf, c, nc, br):
    L = len(c); nc = [[row[:] for row in plane] for plane in nc]
    R = (-1, 0, 1)
    for x in range(L):
        for y in range(L):
            for q in range(L):
                C = lambda dx, dy, dq: c[(x + dx) % L][(y + dy) % L][(q + dq) % L]
                live = C(0, 0, 0); dead = cnf.neg(live)
                gc = cnf.counter([C(dx, dy, dq) for dx in R for dy in R for dq in R if (dx, dy, dq) != (0, 0, 0)])
                le18 = at_most(cnf, gc, 18)
                nc[x][y][q] = cnf.ITE(dead, cnf.neg(le18), nc[x][y][q])
                if live is False:
                    continue
                mc = cnf.counter([C(dx, 1, dq) for dx in R for dq in R]); ncn = cnf.counter([C(dx, -1, dq) for dx in R for dq in R])
                kc = cnf.counter([C(1, dy, dq) for dy in R for dq in R]); lc = cnf.counter([C(-1, dy, dq) for dy in R for dq in R])
                hc = cnf.counter([C(1, 0, 0), C(-1, 0, 0), C(0, 1, 0), C(0, -1, 0), C(0, 0, 1), C(0, 0, -1)])
                m3, n3, k3, l3 = (exactly(cnf, t, 3) for t in (mc, ncn, kc, lc))
                mle, nle = at_most(cnf, mc, 3), at_most(cnf, ncn, 3)
                condk = cnf.AND(k3, cnf.OR(mle, nle)); condl = cnf.AND(l3, cnf.OR(cnf.neg(mle), cnf.neg(nle)))
                h3 = at_least(cnf, hc, 3)
                gt = [at_least(cnf, gc, g) for g in range(28)]
                def g_is(g): return cnf.AND(gt[g], cnf.neg(gt[g + 1]))
                gr_gt = gr_lt = gr_eq = False
                for g in range(27):
                    if br[g] == '>': gr_gt = cnf.OR(gr_gt, g_is(g))
                    elif br[g] == '<': gr_lt = cnf.OR(gr_lt, g_is(g))
                    else: gr_eq = cnf.OR(gr_eq, g_is(g))
                yp, ym, xp, xm = (y + 1) % L, (y - 1) % L, (x + 1) % L, (x - 1) % L
                for z in R:
                    yz = (y + z) % L
                    nc[x][yp][q] = cnf.ITE(cnf.AND(live, m3), True, nc[x][yp][q])
                    nc[x][ym][q] = cnf.ITE(cnf.AND(live, n3), True, nc[x][ym][q])
                    nc[xp][yz][q] = cnf.ITE(cnf.AND(live, condk), True, nc[xp][yz][q])
                    nc[xm][yz][q] = cnf.ITE(cnf.AND(live, condl), False, nc[xm][yz][q])
                    nc[x][y][q] = cnf.ITE(cnf.AND(live, h3), le18, nc[x][y][q])
                    nc[xp][y][q] = cnf.ITE(cnf.AND(live, gr_gt), True, nc[xp][y][q])
                    nc[xm][y][q] = cnf.ITE(cnf.AND(live, gr_lt), True, nc[xm][y][q])
                    nc[x][y][q] = cnf.ITE(cnf.AND(live, gr_eq), True, nc[x][y][q])
    return nc

# ---------------------------------------------------------------- forward runs (plain bools through the same code)
def forward(dim, c0, T, p):
    cnf = CNF(); br = branches(p, 8 if dim == 2 else 27)
    c = c0; nc = zeros_like(c0)
    for _ in range(T):
        new = (step2d if dim == 2 else step3d)(cnf, c, nc, br)
        c, nc = new, c
    return c

def zeros_like(c):
    return [zeros_like(r) for r in c] if isinstance(c[0], list) else [False] * len(c)

def to_bool(a):
    return [to_bool(r) for r in a] if isinstance(a, (list, np.ndarray)) and np.ndim(a) > 1 else [bool(v) for v in a]

def random_lattice(dim, L, p, rng):
    return to_bool(rng.random((L,) * dim) < p)

def flat(a):
    return [v for r in a for v in flat(r)] if isinstance(a[0], list) else list(a)

# ---------------------------------------------------------------- the attack
def invert(dim, target, T, p, timeout):
    """Find any c0 (with the previous lattice zero, as the original starts) with T steps leading to target."""
    cnf = CNF(); br = branches(p, 8 if dim == 2 else 27); L = len(target)
    def fresh(d):
        return [fresh(d - 1) for _ in range(L)] if d > 1 else [cnf.var() for _ in range(L)]
    c0 = fresh(dim); c = c0; nc = zeros_like(c0)
    for _ in range(T):
        new = (step2d if dim == 2 else step3d)(cnf, c, nc, br)
        c, nc = new, c
    clauses = list(cnf.clauses); trivially_false = False
    for lit, want in zip(flat(c), flat(target)):
        if isinstance(lit, bool):
            trivially_false |= (lit != want); continue
        clauses.append([lit if want else -lit])
    if trivially_false:
        return "unsat", 0.0, None, cnf.n, len(clauses)
    # CaDiCaL ignores interrupt(), so the solver runs in a child process that is killed at the time limit
    import multiprocessing as mp
    ctx = mp.get_context("fork"); q = ctx.Queue()
    def work():
        s = Solver(name="cadical153", bootstrap_with=clauses); r = s.solve()
        q.put((r, s.get_model() if r else None)); s.delete()
    proc = ctx.Process(target=work); t0 = time.perf_counter(); proc.start()
    try:
        res, model = q.get(timeout=timeout)
    except Exception:
        res = model = None
    dt = time.perf_counter() - t0
    proc.terminate(); proc.join()
    if res is None:
        return "timeout", dt, None, cnf.n, len(clauses)
    if not res:
        return "unsat", dt, None, cnf.n, len(clauses)
    pos = set(v for v in model if v > 0)
    def read(a):
        return [read(r) for r in a] if isinstance(a[0], list) else [v in pos for v in a]
    return "found", dt, read(c0), cnf.n, len(clauses)

# ---------------------------------------------------------------- the sweep
SPECIAL = {0.1464466: "sin^2(pi/8)", 0.4406868: "beta_c", 0.6478: "0.6478", 0.8535534: "cos^2(pi/8)", 6 / 27: "6/27"}

def run(dim, ps, sizes, steps, reps, timeout, rng, out):
    for p in ps:
        for L in sizes:
            for T in steps:
                for r in range(reps):
                    c0 = random_lattice(dim, L, p, rng); tgt = forward(dim, c0, T, p)
                    t0 = time.perf_counter()
                    st, dt, pre, nv, ncl = invert(dim, tgt, T, p, timeout)
                    ok = pre is not None and forward(dim, pre, T, p) == tgt
                    same = pre == c0 if pre is not None else False
                    line = (f"{dim},{p:.7f},{L},{T},{r},{st},{dt:.4f},{time.perf_counter() - t0:.2f},{nv},{ncl},"
                            f"{np.mean(flat(tgt)):.3f},{int(ok)},{int(same)}")
                    print(line, flush=True); out.write(line + "\n"); out.flush()

if __name__ == "__main__":
    # usage: python3 ea_inversion.py [size|depth|3d] [timeout seconds]; appends to ea_inversion_<part>.csv
    part = sys.argv[1] if len(sys.argv) > 1 else "size"
    timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    rng = np.random.default_rng({"size": 1, "depth": 2, "3d": 3}[part])
    ps2 = [0.05, 0.1, 0.1464466, 0.2, 0.3, 0.4406868, 0.5, 0.6, 0.6478, 0.7, 0.8, 0.8535534, 0.9, 0.95]
    ps3 = [6 / 27, 0.1464466, 0.4406868, 0.5, 0.8535534]
    with open(f"ea_inversion_{part}.csv", "w") as out:
        out.write("dim,p,L,T,rep,status,solve_s,total_s,vars,clauses,target_density,verified,same_as_original\n")
        if part == "size":
            run(2, ps2, [8, 16, 24, 32], [2], 3, timeout, rng, out)          # lattice size at T = 2
        elif part == "depth":
            run(2, ps2, [12], [1, 3, 4, 5, 6], 2, timeout, rng, out)         # number of steps at L = 12
        else:                                                                 # 3D: size at T = 2, depth at L = 4
            ps3 = [6 / 27, 0.1464466, 0.5, 0.8535534]
            run(3, ps3, [4, 5, 6], [2], 2, timeout, rng, out)
            run(3, ps3, [4], [1, 3], 2, timeout, rng, out)
