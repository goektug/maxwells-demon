"""Faithful batch port of Equation Automata's step() (equation.py, goektug/Equation-Automata).

Details kept from the original:
  * all neighbour counts read the current lattice c; writes go to nc, in the original x, y loop order,
    later writes overwriting earlier ones;
  * the z loop repeats the whole live-cell body three times;
  * nc is never cleared: after `c, nc = nc, c`, nc holds the lattice from two steps ago,
    so the dynamics is second order, (c_t, c_{t-1}) -> c_{t+1};
  * the threshold (1-p)*p evaluates to 0.12500000000000003 in floating point, so g == 1 takes the
    `elif` branch and the `else` branch never fires.
Lattice indices are [x, y], periodic, size LX x LY (the original uses L x L).
"""
import numpy as np

P = float(0.5 + (1 / (2 * np.sqrt(2))))
Q = (1 - P) * P


def step(c, nc, LX, LY):
    """c, nc: int8 arrays of shape (B, LX, LY). Returns (new_c, new_nc) like `c, nc = nc, c`."""
    nc = nc.copy()
    for x in range(LX):
        xm, xp = (x - 1) % LX, (x + 1) % LX
        for y in range(LY):
            ym, yp = (y - 1) % LY, (y + 1) % LY
            col = lambda xx: c[:, xx, ym] + c[:, xx, y] + c[:, xx, yp]
            g = col(xm) + col(x) + col(xp) - c[:, x, y]
            dead = c[:, x, y] == 0
            live = ~dead
            nc[:, x, y] = np.where(dead, (g > 6).astype(np.int8), nc[:, x, y])
            m = c[:, xm, yp] + c[:, x, yp] + c[:, xp, yp]
            n = c[:, xm, ym] + c[:, x, ym] + c[:, xp, ym]
            k = col(xp)
            l = col(xm)
            h = (c[:, x, ym] + c[:, x, y] + c[:, x, yp]) + (c[:, xm, y] + c[:, x, y] + c[:, xp, y]) - c[:, x, y]
            gr = g / 8
            for z in (-1, 0, 1):
                yz = (y + z) % LY
                w = live & (m == 1)
                nc[:, x, yp] = np.where(w, 1, nc[:, x, yp])
                w = live & (n == 1)
                nc[:, x, ym] = np.where(w, 1, nc[:, x, ym])
                w = live & (k == 0) & ((m <= 1) | (n <= 1))
                nc[:, xp, yz] = np.where(w, 1, nc[:, xp, yz])
                w = live & (l == 1) & ((m > 1) | (n > 1))
                nc[:, xm, yz] = np.where(w, 0, nc[:, xm, yz])
                w = live & (h >= 1)
                nc[:, x, y] = np.where(w, (g <= 6).astype(np.int8), nc[:, x, y])
                w = live & (gr > Q)
                nc[:, xp, y] = np.where(w, 1, nc[:, xp, y])
                w = live & ~(gr > Q) & (gr < Q)
                nc[:, xm, y] = np.where(w, 1, nc[:, xm, y])
                w = live & ~(gr > Q) & ~(gr < Q)
                nc[:, x, y] = np.where(w, 1, nc[:, x, y])
    return nc, c
