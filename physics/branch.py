"""Is the jump between p = 0.8536 and p = 1/2 + 1/(2*sqrt 2) a phase transition, or the g == 1 branch flipping?
In equation.py, p sets the initial density AND the threshold (1-p)*p. Here the two are separated.
Same random numbers per seed across variants, so initial lattices differ by about 0-1 cells.
L = 100, 50 points (initial + 49 updates), as in the user's figures."""
import numpy as np
from ea_fast import step1q

L, STEPS, SEEDS = 100, 49, 200
Q_ABOVE = 0.12500000000000003   # float value of (1-p)p at p = 1/2 +- 1/(2 sqrt 2): g == 1 -> left branch
Q_BELOW = 0.12496704            # (1-p)p at p = 0.8536 or 0.1464: g == 1 -> right branch
Q_EXACT = 0.125                 # exact arithmetic: g == 1 -> else branch (cell set to 1)


def printed(d0, d1, j0, j1):
    """the quantity equation.py prints, from consecutive (density, total Moore count) pairs"""
    n = L * L
    count1, count0 = d1 * n, n - d1 * n
    ratio = count0 / count1; ratio0 = j1 / n; ratio1 = ratio0 / ratio
    ratio2 = count0 / count1 - (n - d0 * n) / (d0 * n); ratio3 = (j0 - j1) / n
    return ratio3 / ratio1**2 + 1 / ratio1 - ratio2


def moore_total(c):
    return sum(np.roll(np.roll(c, dx, 0), dy, 1).sum() for dx in (-1, 0, 1) for dy in (-1, 0, 1)) - c.sum()


def run(p_init, Q):
    fin, pr = [], []
    for s in range(SEEDS):
        u = np.random.default_rng(s).random((L, L))
        c = (u < p_init).astype(np.int8); nc = np.zeros_like(c)
        hist = []
        for t in range(STEPS):
            step1q(c, nc, Q); c, nc = nc, c
            if t >= STEPS - 2:
                hist.append((c.mean(), moore_total(c)))
        fin.append(c.mean()); pr.append(printed(hist[0][0], hist[1][0], hist[0][1], hist[1][1]))
    return np.mean(fin), np.std(fin, ddof=1), np.median(pr)


rows = [
    ("upper", 0.5 + 1 / (2 * np.sqrt(2)), Q_ABOVE, "exact-expression p, its own threshold (your 1/2+1/(2v2) curve)"),
    ("upper", 0.8536, Q_BELOW, "p = 0.8536, its own threshold (your 0.8536 curve)"),
    ("upper", 0.8536, Q_ABOVE, "p = 0.8536 lattice, threshold of the exact expression"),
    ("upper", 0.5 + 1 / (2 * np.sqrt(2)), Q_BELOW, "exact-expression lattice, threshold of 0.8536"),
    ("upper", 0.5 + 1 / (2 * np.sqrt(2)), Q_EXACT, "exact-expression lattice, exact arithmetic (Q = 1/8)"),
    ("lower", 0.5 - 1 / (2 * np.sqrt(2)), Q_ABOVE, "exact-expression p, its own threshold (your 1/2-1/(2v2) curve)"),
    ("lower", 0.1464, Q_BELOW, "p = 0.1464, its own threshold (your 0.1464 curve)"),
    ("lower", 0.1464, Q_ABOVE, "p = 0.1464 lattice, threshold of the exact expression"),
    ("lower", 0.5 - 1 / (2 * np.sqrt(2)), Q_BELOW, "exact-expression lattice, threshold of 0.1464"),
    ("lower", 0.5 - 1 / (2 * np.sqrt(2)), Q_EXACT, "exact-expression lattice, exact arithmetic (Q = 1/8)"),
]
for side, p, Q, label in rows:
    m, s, pr = run(p, Q)
    print(f"{label:62s} final density {m:.4f} ± {s:.4f}   printed value (median) {pr:.3f}", flush=True)
