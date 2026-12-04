"""Frustrate Equation Automata: tune the Moore threshold B and the von Neumann gate H (3D) and measure
(1) the conflict rate: share of cells that receive both a 0 and a 1 within one step, so that the write
    order decides them (the automaton's version of unsatisfiable bonds), and
(2) how long a SAT solver needs to run one step backwards at 9^3.
Defaults (B = 18, H = 3) are equation-3D.py exactly.
Usage: python3 ea_frustration.py conflict | invert B H [runs] [limit]
"""
import sys, numpy as np
from numba import njit
import ea_dimensions as D

@njit(cache=True)
def step3(c, nc, q, B, H):
    L = c.shape[0]; out = nc.copy(); got0 = np.zeros(c.shape, np.int8); got1 = np.zeros(c.shape, np.int8)
    for x in range(L):
        for y in range(L):
            for w in range(L):
                g = 0
                for a in range(-1, 2):
                    for b in range(-1, 2):
                        for d in range(-1, 2):
                            g += c[(x+a) % L, (y+b) % L, (w+d) % L]
                g -= c[x, y, w]
                if c[x, y, w] == 0:
                    v = 0 if g <= B else 1; out[x, y, w] = v
                    if v: got1[x, y, w] = 1
                    else: got0[x, y, w] = 1
                else:
                    m = 0; n = 0; k = 0; l = 0
                    for a in range(-1, 2):
                        for d in range(-1, 2):
                            m += c[(x+a) % L, (y+1) % L, (w+d) % L]; n += c[(x+a) % L, (y-1) % L, (w+d) % L]
                            k += c[(x+1) % L, (y+a) % L, (w+d) % L]; l += c[(x-1) % L, (y+a) % L, (w+d) % L]
                    h = c[(x+1) % L, y, w] + c[(x-1) % L, y, w] + c[x, (y+1) % L, w] + c[x, (y-1) % L, w] + c[x, y, (w+1) % L] + c[x, y, (w-1) % L]
                    for z in range(-1, 2):
                        if m == 3:
                            out[x, (y+1) % L, w] = 1; got1[x, (y+1) % L, w] = 1
                        if n == 3:
                            out[x, (y-1) % L, w] = 1; got1[x, (y-1) % L, w] = 1
                        if k == 3 and (m <= 3 or n <= 3):
                            out[(x+1) % L, (y+z) % L, w] = 1; got1[(x+1) % L, (y+z) % L, w] = 1
                        if l == 3 and (m > 3 or n > 3):
                            out[(x-1) % L, (y+z) % L, w] = 0; got0[(x-1) % L, (y+z) % L, w] = 1
                        if h >= H:
                            v = 1 if g <= B else 0; out[x, y, w] = v
                            if v: got1[x, y, w] = 1
                            else: got0[x, y, w] = 1
                        if g / 27 > q:
                            out[(x+1) % L, y, w] = 1; got1[(x+1) % L, y, w] = 1
                        elif g / 27 < q:
                            out[(x-1) % L, y, w] = 1; got1[(x-1) % L, y, w] = 1
                        else:
                            out[x, y, w] = 1; got1[x, y, w] = 1
    return out, (got0 & got1).sum() / c.size

def conflict(B, H, L=12, steps=20, runs=4, p=D.K(3), seed=0):
    rng = np.random.default_rng(seed); rates = []
    for _ in range(runs):
        c = (rng.random((L, L, L)) < p).astype(np.int64); nc = np.zeros_like(c)
        for t in range(steps):
            new, r = step3(c, nc, (1 - p) * p, B, H); c, nc = new, c
            if t > 0: rates.append(r)          # first step from the empty history excluded
    return float(np.mean(rates)), float(c.mean())

if __name__ == "__main__":
    if sys.argv[1] == "conflict":
        # check against the validated encoder on a non-default tuning first
        rng = np.random.default_rng(3); p = D.K(3)
        for B, H in ((18, 3), (14, 1), (22, 5)):
            D.TUNE.clear(); D.TUNE.update(B=B, H=H)
            c0 = (rng.random((5, 5, 5)) < p).astype(np.int64)
            a = D.run_steps(D.CNF(), [bool(v) for v in c0.reshape(-1)], 3, 5, 3, p)
            c, nc = c0.copy(), np.zeros_like(c0)
            for _ in range(3):
                new, _r = step3(c, nc, (1 - p) * p, B, H); c, nc = new, c
            assert [bool(v) for v in c.reshape(-1)] == a, (B, H)
        print("compiled step matches the encoder for 3 tunings")
        print("B  H  conflict_rate  density")
        for B in (12, 14, 16, 18, 20, 22, 24):
            for H in (1, 2, 3, 4, 5, 6):
                r, dens = conflict(B, H)
                print(f"{B:2d} {H:2d}  {r:.4f}  {dens:.3f}", flush=True)
    else:
        B, H = int(sys.argv[2]), int(sys.argv[3]); runs = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        limit = float(sys.argv[5]) if len(sys.argv) > 5 else 600
        D.TUNE.update(B=B, H=H); p = D.K(3); rng = np.random.default_rng(1000 + 10 * B + H)
        for r in range(runs):
            c0 = [bool(v) for v in rng.random(9 ** 3) < p]; tgt = D.run_steps(D.CNF(), c0, 3, 9, 1, p)
            st, dt, pre, nv = D.invert(3, 9, tgt, 1, p, limit)
            ok = pre is not None and D.run_steps(D.CNF(), pre, 3, 9, 1, p) == tgt
            print(f"B={B} H={H} run {r}: {st} in {dt:.0f} s, verified {ok}, target density {np.mean(tgt):.3f}", flush=True)
