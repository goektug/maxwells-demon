"""Growth of the attack time with lattice size and dimension (writes ea_scaling_<worker>.csv)."""
import sys, time, numpy as np
from ea_dimensions import K, CNF, run_steps, invert
worker = sys.argv[1]; rng = np.random.default_rng({"A": 71, "B": 72, "C": 73, "D": 74, "E": 75, "F": 76, "G": 77, "H": 78}[worker])
jobs = {"A": [(3, L, 1, K(3), 2, 300) for L in (4, 5, 6, 7)] + [(3, 5, 2, K(3), 2, 300)],
        "B": [(4, 4, 1, K(4), 2, 600), (3, 5, 1, 0.5, 2, 300)],
        "C": [(3, 4, 3, K(3), 2, 600)], "D": [(3, 4, 4, K(3), 2, 600)],
        "E": [(3, 8, 1, K(3), 1, 300), (3, 12, 1, K(3), 1, 300)], "F": [(3, 10, 1, K(3), 1, 300), (3, 7, 2, K(3), 1, 300)],
        "G": [(4, 5, 1, K(4), 1, 600)],
        "H": [(2, 100, 1, K(2), 1, 600), (2, 100, 2, K(2), 1, 600)]}[worker]   # depth: steps T at 4^3
with open(f"ea_scaling_{worker}.csv", "w") as out:
    out.write("d,L,cells,T,p,rep,status,seconds,vars,verified\n")
    for d, L, T, p, reps, lim in jobs:
        for r in range(reps):
            c0 = [bool(v) for v in rng.random(L ** d) < p]; tgt = run_steps(CNF(), c0, d, L, T, p)
            st, dt, pre, nv = invert(d, L, tgt, T, p, lim)
            ok = pre is not None and run_steps(CNF(), pre, d, L, T, p) == tgt
            out.write(f"{d},{L},{L**d},{T},{p:.6f},{r},{st},{dt:.1f},{nv},{int(ok)}\n"); out.flush()
