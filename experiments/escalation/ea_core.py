"""Equation Automata core for the Colab escalation test: copied verbatim from the repository

(ea_inversion.CNF, ea_dimensions.at_least_k, ea_drive.step as drive_step, ea_compact.step as compact_step,

ea_bloom.Sink). drive_step is the reference rule; compact_step is the memory-light encoding of the same rule."""

import itertools

import numpy as np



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


def at_least_k(cnf, lits, ks):
    """{k: literal 'at least k of lits'} for the thresholds needed, via a counter truncated at max(ks)."""
    const = sum(1 for a in lits if a is True); lits = [a for a in lits if not isinstance(a, bool)]
    top = max(ks) - const; out = {}
    row = [True] + [False] * max(top, 0)
    for a in lits:
        if top <= 0: break
        row = [True] + [cnf.OR(row[j], cnf.AND(row[j - 1], a)) for j in range(1, top + 1)]
    for k in ks:
        j = k - const
        out[k] = True if j <= 0 else (row[j] if j <= top and j <= len(lits) else False)
    return out


class Sink:
    """Streams clauses straight into the solver instead of keeping Python lists (the first attempt at
    128^2 and 160^2 was killed for running out of memory). Same clauses in the same order, so the solver
    sees an identical formula and its conflict counts are reproducible."""
    def __init__(self, s): self.s = s
    def __iadd__(self, cls):
        for c in cls: self.s.add_clause(c)
        return self


def drive_step(cnf, c, nc, d, L, q, planes=((0, 1),), H=None):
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


def compact_step(cnf, c, nc, d, L, q, planes=((0, 1),), H=None):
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

