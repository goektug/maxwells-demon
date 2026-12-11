"""Belief-propagation-guided attack on the escalation puzzle (3D escalation setting).

Runs belief propagation for SAT (the BP limit of survey propagation, Braunstein, Mezard and Zecchina 2005) on the
same CNF that CaDiCaL attacks (compact encoding plus the target as unit clauses), then gives CaDiCaL BP's guess
for every variable as its first phase. Compared with default CaDiCaL on the same instances and budget. Damped
updates; reports whether BP converged. Every solution is checked with the forward step.
Usage: python3 experiments/ea_bp_attack.py [out.csv]
"""
import csv, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11
from ea_forward import forward

D, Q, PL, P = T11.D, T11.Q, T11.PLANES, T11.P
BOXES, TARGETS, BUDGET, ITERS, DAMP = [(4, 4, 4), (4, 4, 5)], 5, 2_000_000, 300, 0.5
EPS = 1e-12


def fwd(x, L):
    return forward(x, np.zeros(x.size, np.uint8), D, L, Q, PL)


def build(t, L):
    n = int(np.prod(L)); cnf = T11.K.CNF()
    v = [cnf.var() for _ in range(n)]
    out = T11.K.compact_step(cnf, v, [False] * n, D, L, Q, PL)
    clauses = [list(c) for c in cnf.clauses]
    for lit, want in zip(out, t):
        if isinstance(lit, bool):
            if lit != bool(want): return None, None, None
        else:
            clauses.append([lit if want else -lit])
    return clauses, v, cnf.n


def bp(clauses, nvars):
    ec = np.concatenate([np.full(len(c), a) for a, c in enumerate(clauses)])
    lits = np.concatenate([np.array(c) for c in clauses])
    ev = np.abs(lits) - 1; es = lits > 0
    ncl = len(clauses); rng = np.random.default_rng()
    eta = rng.random(ev.size) * 0.5
    conv = False
    for it in range(ITERS):
        l1 = np.log(np.clip(1 - eta, EPS, 1))
        Lpos = np.bincount(ev[es], l1[es], nvars); Lneg = np.bincount(ev[~es], l1[~es], nvars)
        same = np.where(es, Lpos[ev], Lneg[ev]) - l1           # clauses where the literal has the same sign, minus a
        opp = np.where(es, Lneg[ev], Lpos[ev])
        pf = 1 / (1 + np.exp(np.clip(opp - same, -700, 700)))  # P(literal false in a) = Pi_u / (Pi_u + Pi_s)
        lpf = np.log(np.clip(pf, EPS, 1))
        tot = np.bincount(ec, lpf, ncl)
        new = np.exp(tot[ec] - lpf)                            # product over the other literals of the clause
        new[np.isin(ec, np.where(np.bincount(ec, minlength=ncl) == 1)[0])] = 1.0   # unit clauses
        delta = float(np.abs(new - eta).max())
        eta = DAMP * eta + (1 - DAMP) * new
        if delta < 1e-6:
            conv = True; break
    l1 = np.log(np.clip(1 - eta, EPS, 1))
    Lpos = np.bincount(ev[es], l1[es], nvars); Lneg = np.bincount(ev[~es], l1[~es], nvars)
    return Lneg - Lpos, conv, it + 1                            # > 0: BP leans towards True


def solve(clauses, v, t, L, phases):
    from pysat.solvers import Solver
    s = Solver(name="cadical153", bootstrap_with=clauses)
    if phases is not None: s.set_phases(phases)
    t0 = time.perf_counter(); s.conf_budget(BUDGET); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; ok = ""
    if res:
        pos = set(z for z in s.get_model() if z > 0)
        ok = int(np.array_equal(fwd(np.array([vv in pos for vv in v], np.uint8), L), t))
    s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, sec, ok


def main(out):
    rows = []
    for L in BOXES:
        for k in range(TARGETS):
            c0 = np.array(T11.draw_lattice(int(np.prod(L))), np.uint8); t = fwd(c0, L)
            clauses, v, nvars = build(t, L)
            t0 = time.perf_counter(); bias, conv, iters = bp(clauses, nvars); tbp = time.perf_counter() - t0
            cell_agree = float(np.mean((bias[:len(v)] > 0) == c0.astype(bool)))
            phases = [(i + 1) if bias[i] > 0 else -(i + 1) for i in range(nvars)]
            for name, ph in (("default", None), ("bp_phases", phases)):
                st, conf, sec, ok = solve(clauses, v, t, L, ph)
                r = dict(box="x".join(map(str, L)), k=k, method=name, status=st, conflicts=conf, seconds=round(sec, 1),
                         verified=ok, bp_converged=int(conv), bp_iters=iters, bp_seconds=round(tbp, 1),
                         bp_cell_agreement_with_start=round(cell_agree, 3))
                rows.append(r); print(r, flush=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_bp_attack.csv"))
