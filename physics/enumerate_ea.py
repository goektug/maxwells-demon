"""Exact information budget of Equation Automata on small periodic lattices.

Every one of the 2^N initial lattices is run through the validated port of step().
For each input distribution (uniform p = 0.5, and the script's p = 0.8536) we compute
  H(S0), H(S_T) for the lattice after T steps, and H(S_inf) for the attractor reached,
plus H(S0 | output) = H(S0) - H(output), exact by the chain rule since the map is deterministic.
"""
import sys, time
import numpy as np
from ea_port import step, P

T_SETTLE, WINDOW = 80, 30
SNAPSHOTS = (1, 2, 3, 5, 10, 20, 50)


def entropy(codes, w):
    _, inv = np.unique(codes, return_inverse=True)
    pw = np.bincount(inv.ravel(), weights=w)
    pw = pw[pw > 0]
    return -(pw * np.log2(pw)).sum(), len(pw)


def analyse(LX, LY):
    N = LX * LY
    idx = np.arange(2**N, dtype=np.int64)
    c = ((idx[:, None] >> np.arange(N)) & 1).astype(np.int8).reshape(-1, LX, LY)
    nc = np.zeros_like(c)
    ones = c.reshape(len(c), -1).sum(1)
    weights = {}
    for p in (0.5, P):
        w = p**ones * (1 - p)**(N - ones)
        weights[p] = w / w.sum()
    bitw = (np.int64(1) << np.arange(N, dtype=np.int64))
    code_c = lambda a: a.reshape(len(a), -1).astype(np.int64) @ bitw
    snaps = {}
    t0 = time.time()
    for t in range(1, T_SETTLE + 2 * WINDOW + 1):
        c, nc = step(c, nc, LX, LY)
        if t in SNAPSHOTS:
            snaps[t] = code_c(c)
        if t == T_SETTLE:
            att1 = None
        if T_SETTLE < t <= T_SETTLE + WINDOW:
            k = code_c(c) | (code_c(nc) << N)
            att1 = k if att1 is None else np.minimum(att1, k)
        if t == T_SETTLE + WINDOW:
            att2 = None
        if t > T_SETTLE + WINDOW:
            k = code_c(c) | (code_c(nc) << N)
            att2 = k if att2 is None else np.minimum(att2, k)
    consistent = np.array_equal(att1, att2)
    print(f"\n{LX}x{LY} lattice, N={N}, {2**N:,} inputs  ({time.time() - t0:.0f}s; "
          f"attractor labels stable across two windows: {consistent})")
    for p, w in weights.items():
        H0 = -(w * np.log2(w)).sum()
        print(f"  p = {p:.4f}   H(S0) = {H0:6.2f} bits")
        for t, codes in snaps.items():
            H, n = entropy(codes, w)
            print(f"     after {t:3d} steps: {n:9,} distinct   H = {H:6.2f}   lost H(S0|S_T) = {H0 - H:6.2f} bits")
        H, n = entropy(att1, w)
        print(f"     attractor     : {n:9,} distinct   H = {H:6.2f}   lost H(S0|S_inf) = {H0 - H:6.2f} bits")
    _, cnt = np.unique(att1, return_counts=True)
    print(f"  largest basin: {cnt.max():,} of {2**N:,} inputs reach the same attractor")


for spec in sys.argv[1:]:
    LX, LY = map(int, spec.split("x"))
    analyse(LX, LY)
