"""Original 2D Equation Automata (equation.py, p = cos^2(pi/8)): conflict rate and conflict-cluster size vs lattice size.
A conflicted cell receives both a 0 and a 1 in one step; clusters are 8-connected groups of conflicted cells."""
import numpy as np
from numba import njit
from scipy import ndimage
P = 0.5 + 1 / (2 * np.sqrt(2)); Q = (1 - P) * P

@njit(cache=True)
def step(c, nc):
    L = c.shape[0]; out = nc.copy(); g0 = np.zeros_like(c); g1 = np.zeros_like(c)
    for x in range(L):
        xm = (x - 1) % L; xp = (x + 1) % L
        for y in range(L):
            ym = (y - 1) % L; yp = (y + 1) % L
            g = c[xm, ym] + c[xm, y] + c[xm, yp] + c[x, ym] + c[x, yp] + c[xp, ym] + c[xp, y] + c[xp, yp]
            if c[x, y] == 0:
                v = 0 if g <= 6 else 1; out[x, y] = v
                if v: g1[x, y] = 1
                else: g0[x, y] = 1
            else:
                m = c[xm, yp] + c[x, yp] + c[xp, yp]; n = c[xm, ym] + c[x, ym] + c[xp, ym]
                k = c[xp, ym] + c[xp, y] + c[xp, yp]; l = c[xm, ym] + c[xm, y] + c[xm, yp]
                for z in range(-1, 2):
                    yz = (y + z) % L
                    if m == 1: out[x, yp] = 1; g1[x, yp] = 1
                    if n == 1: out[x, ym] = 1; g1[x, ym] = 1
                    if k == 0 and (m <= 1 or n <= 1): out[xp, yz] = 1; g1[xp, yz] = 1
                    if l == 1 and (m > 1 or n > 1): out[xm, yz] = 0; g0[xm, yz] = 1
                    v = 1 if g <= 6 else 0; out[x, y] = v
                    if v: g1[x, y] = 1
                    else: g0[x, y] = 1
                    if g / 8 > Q: out[xp, y] = 1; g1[xp, y] = 1
                    elif g / 8 < Q: out[xm, y] = 1; g1[xm, y] = 1
                    else: out[x, y] = 1; g1[x, y] = 1
    return out, g0 & g1

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("L      conflict_rate  largest_cluster/L^2  mean_cluster  density")
    for L in (16, 24, 32, 48, 64, 80, 100, 128, 160, 200):
        rates, big, mean, dens = [], [], [], []
        for run in range(4):
            c = (rng.random((L, L)) < P).astype(np.int64); nc = np.zeros_like(c)
            for t in range(30):
                new, conf = step(c, nc); c, nc = new, c
                if t >= 10:
                    lab, n = ndimage.label(conf, structure=np.ones((3, 3)))
                    sizes = np.bincount(lab.ravel())[1:] if n else np.array([0])
                    rates.append(conf.mean()); big.append(sizes.max() / L / L); mean.append(sizes.mean()); dens.append(c.mean())
        print(f"{L:<6d} {np.mean(rates):.4f}         {np.mean(big):.4f}               {np.mean(mean):6.2f}        {np.mean(dens):.3f}", flush=True)
