"""Attack the original 2D Equation Automata (equation.py) at its real size, 100 x 100, p = cos^2(pi/8)."""
import time, numpy as np
from ea_inversion import random_lattice, forward, invert, flat
rng = np.random.default_rng(79); p = 0.5 + 1 / (2 * np.sqrt(2))
with open("ea_2d_full.csv", "w") as out:
    out.write("d,L,cells,T,p,status,seconds,vars,verified,same_as_original\n")
    for T in (1, 2):
        c0 = random_lattice(2, 100, p, rng); tgt = forward(2, c0, T, p)
        st, dt, pre, nv, ncl = invert(2, tgt, T, p, 600)
        ok = pre is not None and forward(2, pre, T, p) == tgt
        out.write(f"2,100,10000,{T},{p:.6f},{st},{dt:.1f},{nv},{int(ok)},{int(pre == c0) if pre else 0}\n"); out.flush()
