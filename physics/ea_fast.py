"""Compiled (numba) port of Equation Automata's step(), same write order as equation.py.
Every cell is written each step, so the next lattice depends only on the current one."""
import numpy as np
from numba import njit, prange

P = float(0.5 + (1 / (2 * np.sqrt(2))))
Q = (1 - P) * P


@njit(cache=True)
def step1(c, nc):
    L = c.shape[0]
    for x in range(L):
        xm = (x - 1) % L; xp = (x + 1) % L
        for y in range(L):
            ym = (y - 1) % L; yp = (y + 1) % L
            g = (c[xm, ym] + c[xm, y] + c[xm, yp] + c[x, ym] + c[x, yp]
                 + c[xp, ym] + c[xp, y] + c[xp, yp])
            if c[x, y] == 0:
                nc[x, y] = 0 if g <= 6 else 1
            else:
                m = c[xm, yp] + c[x, yp] + c[xp, yp]
                n = c[xm, ym] + c[x, ym] + c[xp, ym]
                k = c[xp, ym] + c[xp, y] + c[xp, yp]
                l = c[xm, ym] + c[xm, y] + c[xm, yp]
                h = (c[x, ym] + c[x, y] + c[x, yp]) + (c[xm, y] + c[x, y] + c[xp, y]) - c[x, y]
                gr = g / 8
                for z in range(-1, 2):
                    yz = (y + z) % L
                    if m == 1:
                        nc[x, yp] = 1
                    if n == 1:
                        nc[x, ym] = 1
                    if k == 0 and (m <= 1 or n <= 1):
                        nc[xp, yz] = 1
                    if l == 1 and (m > 1 or n > 1):
                        nc[xm, yz] = 0
                    if h >= 1:
                        nc[x, y] = 1 if g <= 6 else 0
                    if gr > Q:
                        nc[xp, y] = 1
                    elif gr < Q:
                        nc[xm, y] = 1
                    else:
                        nc[x, y] = 1


@njit(parallel=True, cache=True)
def run_batch(c0, steps, record):
    """c0: (B, L, L) int8. Returns densities (B, steps+1) and final lattices."""
    B, L, _ = c0.shape
    dens = np.zeros((B, steps + 1))
    out = np.empty_like(c0)
    for b in prange(B):
        c = c0[b].copy(); nc = np.zeros_like(c)
        dens[b, 0] = c.sum() / (L * L)
        for t in range(steps):
            step1(c, nc)
            c, nc = nc, c
            dens[b, t + 1] = c.sum() / (L * L)
        out[b] = c
    return dens, out


@njit(cache=True)
def step1q(c, nc, Q):
    """Same as step1 but with the threshold (1-p)*p passed in, as in the original where p sets both."""
    L = c.shape[0]
    for x in range(L):
        xm = (x - 1) % L; xp = (x + 1) % L
        for y in range(L):
            ym = (y - 1) % L; yp = (y + 1) % L
            g = (c[xm, ym] + c[xm, y] + c[xm, yp] + c[x, ym] + c[x, yp]
                 + c[xp, ym] + c[xp, y] + c[xp, yp])
            if c[x, y] == 0:
                nc[x, y] = 0 if g <= 6 else 1
            else:
                m = c[xm, yp] + c[x, yp] + c[xp, yp]
                n = c[xm, ym] + c[x, ym] + c[xp, ym]
                k = c[xp, ym] + c[xp, y] + c[xp, yp]
                l = c[xm, ym] + c[xm, y] + c[xm, yp]
                h = (c[x, ym] + c[x, y] + c[x, yp]) + (c[xm, y] + c[x, y] + c[xp, y]) - c[x, y]
                gr = g / 8
                for z in range(-1, 2):
                    yz = (y + z) % L
                    if m == 1:
                        nc[x, yp] = 1
                    if n == 1:
                        nc[x, ym] = 1
                    if k == 0 and (m <= 1 or n <= 1):
                        nc[xp, yz] = 1
                    if l == 1 and (m > 1 or n > 1):
                        nc[xm, yz] = 0
                    if h >= 1:
                        nc[x, y] = 1 if g <= 6 else 0
                    if gr > Q:
                        nc[xp, y] = 1
                    elif gr < Q:
                        nc[xm, y] = 1
                    else:
                        nc[x, y] = 1


