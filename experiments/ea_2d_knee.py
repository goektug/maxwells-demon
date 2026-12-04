"""Original 2D Equation Automata (equation.py, p = cos^2(pi/8)), 2 steps: time to run backwards vs lattice size."""
import sys, numpy as np
from ea_inversion import random_lattice, forward, invert
sizes = [int(v) for v in sys.argv[1].split(",")]; tag = sys.argv[2]; p = 0.5 + 1 / (2 * np.sqrt(2))
with open(f"ea_2d_knee_{tag}.csv", "w") as out:
    out.write("L,cells,run,status,seconds,verified\n"); out.flush()
    for L in sizes:
        for r in range(3):
            rng = np.random.default_rng(4000 + 10 * L + r)
            c0 = random_lattice(2, L, p, rng); tgt = forward(2, c0, 2, p)
            st, dt, pre, nv, ncl = invert(2, tgt, 2, p, 1200)
            ok = pre is not None and forward(2, pre, 2, p) == tgt
            out.write(f"{L},{L*L},{r},{st},{dt:.0f},{int(ok)}\n"); out.flush()
