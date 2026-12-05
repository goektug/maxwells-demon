"""A compact encoding of ea_drive.step, so that 4^5 fits in memory.

ea_drive.step counts each cell's neighbours with a separate unary counter, about (neighbours x threshold)
variables per count: about 40,000 per cell in 5D. Here every count is a binary number built from shared partial
sums: the 3^d box sum around a cell is separable, so it is summed axis by axis (x, then y, then z, ...), and every
partial sum is shared by all the cells that need it. Face counts (3^(d-1) cells on one side) are box sums over all
axes but one, read at the neighbouring position. Comparisons with constants are small circuits on the bits.
The rule itself is unchanged: step() gives exactly ea_drive.step's result (checked by check()).
"""
import itertools
import numpy as np
from ea_dimensions import at_least_k

def _xor(cnf, a, b):
    return cnf.ITE(a, cnf.neg(b), b)

def _add(cnf, a, b):
    """binary a + b, little-endian lists of literals or bools"""
    out = []; carry = False
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else False; y = b[i] if i < len(b) else False
        s = _xor(cnf, _xor(cnf, x, y), carry)
        carry = cnf.OR(cnf.AND(x, y), cnf.AND(carry, _xor(cnf, x, y)))
        out.append(s)
    out.append(carry)
    while len(out) > 1 and out[-1] is False: out.pop()
    return out

def _ge(cnf, bits, k):
    """literal: value(bits) >= k"""
    if k <= 0: return True
    if k >= 2 ** len(bits): return False
    top = bits[-1]; half = 2 ** (len(bits) - 1); rest = bits[:-1]
    return cnf.OR(top, _ge(cnf, rest, k)) if k <= half else cnf.AND(top, _ge(cnf, rest, k - half))

def _eq(cnf, bits, k):
    if k < 0 or k >= 2 ** len(bits): return False
    r = True
    for i, b in enumerate(bits): r = cnf.AND(r, b if (k >> i) & 1 else cnf.neg(b))
    return r

def step(cnf, c, nc, d, L, q, planes=((0, 1),), H=None):
    nc = list(nc); n3 = 3 ** d; B = 2 * 3 ** (d - 1); T = 3 ** (d - 2); H = d if H is None else H
    dims = list(L) if isinstance(L, (tuple, list)) else [L] * d
    gts = [g for g in range(n3) if g / n3 > q]; eqs = [g for g in range(n3) if g / n3 == q]
    G1 = min(gts) if gts else n3
    def idx(co):
        i = 0
        for v, n in zip(co, dims): i = i * n + (v % n)
        return i
    cells = list(itertools.product(*[range(n) for n in dims]))
    def shift_sum(A, ax):              # B[co] = A[co - e] + A[co] + A[co + e], periodic
        out = [None] * len(A)
        for co in cells:
            m = list(co); m[ax] -= 1; p = list(co); p[ax] += 1
            out[idx(co)] = _add(cnf, _add(cnf, A[idx(m)], A[idx(co)]), A[idx(p)])
        return out
    base = [[a] for a in c]
    face_axes = sorted({a for pl in planes for a in pl})
    partial = {}                       # box sum over all axes except ax
    for ax in face_axes:
        A = base
        for other in range(d):
            if other != ax: A = shift_sum(A, other)
        partial[ax] = A
    box = shift_sum(partial[face_axes[0]], face_axes[0])
    for co in cells:
        i = idx(co); live = c[i]; dead = cnf.neg(live); bx = box[i]
        g_ge = lambda k: cnf.ITE(live, _ge(cnf, bx, k + 1), _ge(cnf, bx, k))      # g = box - centre
        zeros = cnf.neg(g_ge(B + 1))                                               # g <= B
        nc[i] = cnf.ITE(dead, cnf.neg(zeros), nc[i])
        if live is False:
            continue
        vn = [c[idx([a + (1 if j == ax else 0) * s for j, a in enumerate(co)])] for ax in range(d) for s in (1, -1)]
        h_ok = at_least_k(cnf, vn, [H])[H]
        gr_gt = g_ge(G1)
        gr_eq = cnf.AND(g_ge(eqs[0]), cnf.neg(g_ge(eqs[0] + 1))) if eqs else False
        gr_lt = cnf.AND(cnf.neg(gr_gt), cnf.neg(gr_eq))
        for X, Y in planes:
            def face(ax, s):
                p = list(co); p[ax] += s; return partial[ax][idx(p)]
            cnt = {}
            for name, ax, s in (("m", Y, 1), ("n", Y, -1), ("k", X, 1), ("l", X, -1)):
                f = face(ax, s); cnt[name] = (_eq(cnf, f, T), cnf.neg(_ge(cnf, f, T + 1)))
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

def check(trials=4, seed=1):
    """step() must equal ea_drive.step on random lattices, 2D to 5D."""
    import math, ea_drive as V, ea_inversion as E
    rng = np.random.default_rng(seed); bad = 0
    for d, L, q, pl in ((2, 4, 1 / 8, ((0, 1),)), (2, 6, 1 / 8, ((0, 1),)), (3, 4, 6 / 27, ((0, 1),)), (3, (4, 5, 3), 6 / 27, ((0, 1),)),
                        (4, 4, 4 / 27, ((0, 1), (2, 3))), (4, 3, 4 / 27, ((0, 1), (2, 3))), (5, 3, 4 / 36, ((0, 1), (2, 3)))):
        n = int(np.prod(L if isinstance(L, tuple) else (L,) * d))
        for p in ((1 + math.sqrt(1 - 4 * q)) / 2, 0.5, 0.2):
            for _ in range(trials):
                c0 = [bool(v) for v in rng.random(n) < p]
                a = step(E.CNF(), c0, [False] * n, d, L, q, pl); b = V.step(E.CNF(), c0, [False] * n, d, L, q, pl)
                bad += a != b
    return bad

if __name__ == "__main__":
    print("mismatches against ea_drive.step:", check())
