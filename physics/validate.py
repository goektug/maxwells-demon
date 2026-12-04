import sys, numpy as np
from ea_port import step
src = open(sys.argv[1]).read()
src = src.split("import pycxsimulator")[0].replace("matplotlib.use('TkAgg')", "matplotlib.use('Agg')")
rng = np.random.default_rng(0)
bad = 0
for L in [4, 5, 6, 10, 17]:
    for trial in range(5):
        ns = {}
        exec(src.replace("L = 100", f"L = {L}"), ns)
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            ns['init']()
            c0 = (rng.random((L, L)) < 0.5).astype(float)
            ns['c'] = c0.copy()
            c = c0.astype(np.int8)[None]; nc = np.zeros_like(c)
            for t in range(30):
                ns['step']()
                c, nc = step(c, nc, L, L)
                if not np.array_equal(ns['c'].astype(np.int8), c[0]):
                    bad += 1; print("mismatch", L, trial, t); break
print("mismatches:", bad)
