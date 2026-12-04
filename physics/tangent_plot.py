"""Redraw the 'tangent graph' (slide 21): the value equation.py prints each iteration, for the four p values,
p setting both the initial density and the threshold (1-p)p as in the original. L=100, 50 iterations.
Right panel: how the printed value approaches its final value, against a tangent arm (power law t^-1/2)."""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ea_fast import step1q

L, STEPS, SEEDS = 100, 49, 100
PS = [(0.85355339, "0.85355339", "#257de0"), (0.8536, "0.8536", "#f47230"),
      (0.146446609, "0.146446609", "#00b894"), (0.1464, "0.1464", "#f2a600"),
      (0.5 - 1 / (2 * np.sqrt(2)), "1/2-1/(2√2) as float", "#ee7fac")]

def moore_total(c):
    return sum(np.roll(np.roll(c, dx, 0), dy, 1).sum() for dx in (-1, 0, 1) for dy in (-1, 0, 1)) - c.sum()

def series(p, seed):
    rng = np.random.default_rng(seed); Q = (1 - p) * p
    c = (rng.random((L, L)) < p).astype(np.int8); nc = np.zeros_like(c); n = L * L
    s0, s1, dl, out = [], [], [], []
    for o in range(1, STEPS + 2):                       # iteration o reads c before its update, as equation.py
        c1 = float(c.sum()); s1.append(c1); s0.append(n - c1); dl.append(float(moore_total(c)))
        if o > 1:
            ratio = s0[-1] / s1[-1]; ratio1 = (dl[-1] / n) / ratio
            ratio2 = s0[-1] / s1[-1] - s0[-2] / s1[-2]; ratio3 = (dl[-2] - dl[-1]) / n
            out.append(ratio3 / ratio1**2 + 1 / ratio1 - ratio2)
        step1q(c, nc, Q); c, nc = nc, c
    return np.array(out)

data = {lab: np.array([series(p, s) for s in range(SEEDS)]) for p, lab, _ in PS}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6), dpi=150)
for p, lab, col in PS:
    d = data[lab]; med = np.median(d, 0); it = np.arange(2, STEPS + 2)
    a1.plot(d[0], it, color=col, lw=0.8, alpha=0.35)
    a1.plot(med, it, color=col, lw=2, label=f"p = {lab}  → {med[-1]:.2f}")
    vinf = med[-10:].mean(); dev = np.abs(med - vinf); t = it - 1
    a2.loglog(t[:30], dev[:30], color=col, lw=2, marker="o", ms=3, label=f"p = {lab}")
tt = np.arange(1, 31)
a2.loglog(tt, 0.5 * tt**-0.5, color="#888888", ls="--", lw=1.5, label="tangent arm: ∝ t^(-1/2)")
a1.set_xlim(3, 0); a1.set_xlabel("value printed by equation.py"); a1.set_ylabel("iteration")
a1.set_title("Printed value per iteration (thin: one run, thick: median of 100)", fontsize=10)
a2.set_xlabel("iterations"); a2.set_ylabel("|value − final value|  (median run)")
a2.set_title("Approach to the final value vs a tangent-arm power law", fontsize=10)
for a in (a1, a2):
    a.grid(color="#e6e6e6", lw=0.6); a.spines[["top", "right"]].set_visible(False)
    a.legend(fontsize=8, frameon=False, loc="center" if a is a1 else "lower left",
             bbox_to_anchor=(0.62, 0.55) if a is a1 else None)
fig.suptitle("Equation Automata, 100×100, 50 iterations: the 'tangent graph' redrawn", fontsize=12)
fig.tight_layout(); fig.savefig("tangent_plot.png")
for p, lab, _ in PS:
    med = np.median(data[lab], 0); vinf = med[-10:].mean(); dev = np.abs(med - vinf)[:25]; t = np.arange(1, 26)
    k = dev > 0
    sl_pow = np.polyfit(np.log(t[k]), np.log(dev[k]), 1)[0]; sl_exp = np.polyfit(t[k], np.log(dev[k]), 1)[0]
    r_pow = np.corrcoef(np.log(t[k]), np.log(dev[k]))[0, 1]**2; r_exp = np.corrcoef(t[k], np.log(dev[k]))[0, 1]**2
    print(f"p={lab:12s} final {vinf:.3f}  power-law slope {sl_pow:+.2f} (R² {r_pow:.2f})   exponential rate {sl_exp:+.3f}/iter (R² {r_exp:.2f})")
