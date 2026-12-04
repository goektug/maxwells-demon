"""Open challenge: run Equation Automata backwards.

  python3 experiments/ea_challenge.py make            # writes ea_challenge.json (starting lattices are not kept)
  python3 experiments/ea_challenge.py verify NAME FILE  # FILE: one line of 0/1, the starting lattice, flat order

A solution is ANY starting lattice that reaches the published target after T steps (previous lattice empty, as in
the original code). Starting lattices come from physical timing noise (jitter.py) and are discarded, so nobody,
including the author, holds a shortcut.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ea_dimensions import K, CNF, run_steps

CASES = [("3D-5-p0.5-T2", 3, 5, 0.5, 2), ("3D-6-K3-T2", 3, 6, K(3), 2), ("4D-4-K4-T2", 4, 4, K(4), 2)]
HERE = os.path.dirname(os.path.abspath(__file__))

def make():
    import jitter
    out = {"rule": "experiments/ea_dimensions.py (d = 3 is exactly equation-3D.py); p sets density and threshold",
           "solution": "any starting lattice c0 (flat, x slowest) with run_steps(c0, d, L, T, p) == target", "cases": {}}
    for name, d, L, p, T in CASES:
        u = jitter.bits(16 * L ** d).reshape(-1, 16) @ (1 << np.arange(16))     # physical uniform 16-bit values
        c0 = [bool(v) for v in (u < p * 65536)]
        tgt = run_steps(CNF(), c0, d, L, T, p)
        out["cases"][name] = {"d": d, "L": L, "T": T, "p": p, "target": "".join("1" if v else "0" for v in tgt)}
        del c0
    json.dump(out, open(os.path.join(HERE, "ea_challenge.json"), "w"), indent=1)
    print("wrote ea_challenge.json:", ", ".join(n for n, *_ in CASES))

def verify(name, path):
    c = json.load(open(os.path.join(HERE, "ea_challenge.json")))["cases"][name]
    s = "".join(ch for ch in open(path).read() if ch in "01")
    assert len(s) == c["L"] ** c["d"], f"need {c['L'] ** c['d']} bits"
    got = run_steps(CNF(), [ch == "1" for ch in s], c["d"], c["L"], c["T"], c["p"])
    ok = "".join("1" if v else "0" for v in got) == c["target"]
    print("SOLVED" if ok else "not a solution"); return ok

if __name__ == "__main__":
    make() if sys.argv[1] == "make" else verify(sys.argv[2], sys.argv[3])
