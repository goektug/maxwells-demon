"""4D with the 3D configuration kept and one more drive plane (test 7c).

The author's 3D rule (equation-3D.py) drives only in the x-y plane; z enters through the counts. Extending that
unchanged to 4D (tests 7, 7b) lowered the write-order conflict rate as d grew (2D 0.48, 3D 0.27, 4D 0.14),
partly because the density fell with K_d (4D: 0.148). Per the author's instructions: keep the 3D configuration
(p = 6/27) in 4D and raise the conflicts per dimension. Adding a second drive plane (z-w), a copy of the x-y
drive, does that: 0.31 at 4^4, against 0.27 in 3D (scratch measurements, 4 lattices each).
step() below is ea_dimensions.step with the drive block repeated for each plane, in order; with planes = ((0, 1),)
and p = K_d it is ea_dimensions.step exactly.
"""
import itertools
import numpy as np
from ea_dimensions import at_least_k

def step(cnf, c, nc, d, L, q, planes=((0, 1),), H=None):
    nc = list(nc); n3 = 3 ** d; B = 2 * 3 ** (d - 1); T = 3 ** (d - 2); H = d if H is None else H
    offs = [o for o in itertools.product((-1, 0, 1), repeat=d) if any(o)]
    gts = [g for g in range(n3) if g / n3 > q]; eqs = [g for g in range(n3) if g / n3 == q]
    G1 = min(gts) if gts else n3
    dims = list(L) if isinstance(L, (tuple, list)) else [L] * d     # boxes allowed, e.g. (4, 5, 5)
    def idx(co):
        i = 0
        for v, n in zip(co, dims): i = i * n + (v % n)
        return i
    for co in itertools.product(*[range(n) for n in dims]):
        i = idx(co); live = c[i]; dead = cnf.neg(live)
        nb = [c[idx([a + b for a, b in zip(co, o)])] for o in offs]
        neg = [cnf.neg(a) for a in nb]
        zeros = at_least_k(cnf, neg, [len(nb) - B])[len(nb) - B]
        nc[i] = cnf.ITE(dead, cnf.neg(zeros), nc[i])
        if live is False:
            continue
        vn = [c[idx([a + (1 if j == ax else 0) * s for j, a in enumerate(co)])] for ax in range(d) for s in (1, -1)]
        h_ok = at_least_k(cnf, vn, [H])[H]
        gr = at_least_k(cnf, nb, sorted({G1, G1 + 1} | ({eqs[0], eqs[0] + 1} if eqs else set())))
        gr_gt = gr[G1]
        gr_eq = cnf.AND(gr[eqs[0]], cnf.neg(gr[eqs[0] + 1])) if eqs else False
        gr_lt = cnf.AND(cnf.neg(gr_gt), cnf.neg(gr_eq))
        for X, Y in planes:
            face = lambda ax, s: [c[idx([a + b for a, b in zip(co, o)])] for o in itertools.product((-1, 0, 1), repeat=d) if o[ax] == s]
            cnt = {}
            for name, ax, s in (("m", Y, 1), ("n", Y, -1), ("k", X, 1), ("l", X, -1)):
                r = at_least_k(cnf, face(ax, s), [T, T + 1]); cnt[name] = (cnf.AND(r[T], cnf.neg(r[T + 1])), cnf.neg(r[T + 1]))
            m_eq, m_le = cnt["m"]; n_eq, n_le = cnt["n"]; k_eq = cnt["k"][0]; l_eq = cnt["l"][0]
            condk = cnf.AND(k_eq, cnf.OR(m_le, n_le)); condl = cnf.AND(l_eq, cnf.OR(cnf.neg(m_le), cnf.neg(n_le)))
            def sh(dx, dy):
                cc = list(co); cc[X] += dx; cc[Y] += dy; return idx(cc)
            for z in (-1, 0, 1):
                for tgt, cond, val in ((sh(0, 1), m_eq, True), (sh(0, -1), n_eq, True), (sh(1, z), condk, True),
                                       (sh(-1, z), condl, False), (i, h_ok, zeros), (sh(1, 0), gr_gt, True),
                                       (sh(-1, 0), gr_lt, True), (i, gr_eq, True)):
                    nc[tgt] = cnf.ITE(cnf.AND(live, cond), val, nc[tgt])
    return nc
