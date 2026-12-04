import numpy as np, sys
from exp import runs, BC
grid = np.round(np.arange(0.430, 0.4601, 0.0025), 4)
L, seeds = int(sys.argv[1]), int(sys.argv[2])
T = runs(L, grid, seeds, L + 7)
x = T[:, :, 0].ravel(); y = T[:, :, -1].ravel() - x
A = np.vstack([x, np.ones_like(x)]).T
coef, *_ = np.linalg.lstsq(A, y, rcond=None)
r = y - A @ coef; s2 = r @ r / (len(x) - 2); cov = s2 * np.linalg.inv(A.T @ A)
a, b = coef; ps = -b / a; gr = np.array([b / a**2, -1 / a]); se = float(np.sqrt(gr @ cov @ gr))
print(f"L={L} fixed point p* = {ps:.5f} ± {se:.5f}  (beta_c {BC:.5f})")
