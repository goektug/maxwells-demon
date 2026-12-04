"""Fit the printed-value curves with a tan^2x + tanx arm vs plain exponential relaxation.
Tangent arm (rotated, as on slide 21): iteration t = A*(tan^2 x + tan x) + B, value v = c1 + c2*x, x on one arm,
so v(t) = c1 + c2*arctan((-1 + sqrt(1 + 4(t-B)/A)) / 2)   (4 parameters)
Exponential relaxation: v(t) = c1 + c2*exp(-lam*t)        (3 parameters)"""
import numpy as np, warnings
from scipy.optimize import curve_fit
import tangent_plot as tp   # rebuilds the 100-seed data (and the figure)
warnings.filterwarnings("ignore")

def tan_arm(t, c1, c2, A, B):
    y = np.maximum(1 + 4 * (t - B) / A, 0)
    return c1 + c2 * np.arctan((-1 + np.sqrt(y)) / 2)

def expo(t, c1, c2, lam):
    return c1 + c2 * np.exp(-lam * t)

t = np.arange(2, tp.STEPS + 2, dtype=float)
for p, lab, _ in tp.PS:
    d = tp.data[lab]; v = np.median(d, 0)
    zz = np.abs(np.diff(v[-20:])).mean()
    best = None
    for A0 in (0.1, 1, 10, 100):
        for B0 in (0, 1.5):
            try:
                pt, _ = curve_fit(tan_arm, t, v, p0=[v[0], (v[-1] - v[0]) / 1.5, A0, B0], maxfev=40000)
                r = np.sqrt(np.mean((tan_arm(t, *pt) - v)**2))
                if best is None or r < best[0]: best = (r, pt)
            except Exception:
                pass
    pe, _ = curve_fit(expo, t, v, p0=[v[-1], v[0] - v[-1], 0.3], maxfev=40000)
    re = np.sqrt(np.mean((expo(t, *pe) - v)**2))
    print(f"p={lab:22s} zig-zag {zz:.4f} ({zz / abs(v[-1]):.1%} of value)   RMSE tan-arm {best[0]:.4f} (4 params)   "
          f"RMSE exponential {re:.4f} (3 params)")
    np.save(f"med_{lab.replace('/', '_')}.npy", v)
