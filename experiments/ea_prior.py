"""Bucket 5, item 5: learned-prior attack (exploratory, 10 Dec 2026).

Can a model learn, from the target alone, what the hidden start looked like? Each start cell is predicted from the
target's 3 x 3 x 3 neighbourhood around it (27 bits, periodic box, the automaton's own reach). Training data are
random starts at the puzzle's density (numpy random: training data are not secret); test targets come from jitter.

Reported:
  1. per-cell accuracy and log loss of logistic regression and of gradient boosting, against the constant guess
     "alive" (accuracy p = 2/3) and its log loss;
  2. on 10 test targets at 4x4x4, CaDiCaL with the model's guesses as phases against default CaDiCaL (as the BP test).
A model that beats the constant guess clearly would be a lead for an attacker; one that does not means the
neighbourhood of the target carries little information about the start.

Exploratory: one box size, solver evidence only (tenet 9); not pre-registered.
Run: python3 ea_prior.py [out.csv]
"""
import csv, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea_test11 as T11
from ea_forward import forward

D, Q, PL, P = T11.D, T11.Q, T11.PLANES, T11.P
L = (4, 4, 4)
N_TRAIN, N_TEST_CELLS, N_TARGETS = int(os.environ.get("PR_TRAIN", 4000)), 1000, int(os.environ.get("PR_TARGETS", 10))
BUDGET = int(os.environ.get("PR_BUDGET", 2_000_000))
OFFS = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]


def fwd(x):
    return forward(x, np.zeros(x.size, np.uint8), D, L, Q, PL)


def features(t):
    a = t.reshape(L)
    return np.stack([np.roll(a, (-o[0], -o[1], -o[2]), axis=(0, 1, 2)).reshape(-1) for o in OFFS], 1)


def dataset(n_boxes, rng):
    X, y = [], []
    for _ in range(n_boxes):
        c0 = (rng.random(int(np.prod(L))) < P).astype(np.uint8)
        X.append(features(fwd(c0))); y.append(c0)
    return np.concatenate(X), np.concatenate(y)


def sat(t, phases):
    from pysat.solvers import Solver
    n = int(np.prod(L))
    s = Solver(name="cadical153"); cnf = T11.K.CNF(); cnf.clauses = T11.K.Sink(s)
    v = [cnf.var() for _ in range(n)]
    out = T11.K.compact_step(cnf, v, [False] * n, D, L, Q, PL); cnf.cache.clear()
    for lit, want in zip(out, t):
        if not isinstance(lit, bool):
            s.add_clause([lit if want else -lit])
    if phases is not None:
        s.set_phases([vv if ph else -vv for vv, ph in zip(v, phases)])
    t0 = time.perf_counter(); s.conf_budget(BUDGET); res = s.solve_limited()
    conf = s.accum_stats().get("conflicts", 0); sec = time.perf_counter() - t0; s.delete()
    return ("found" if res else "unsat" if res is False else "censored"), conf, round(sec, 1)


def main(path):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import log_loss
    rng = np.random.default_rng()
    X, y = dataset(N_TRAIN, rng)
    Xt, yt = dataset(N_TEST_CELLS, rng)
    base_acc = max(yt.mean(), 1 - yt.mean()); base_ll = log_loss(yt, np.full(yt.size, yt.mean()))
    print(f"constant guess: accuracy {base_acc:.4f}, log loss {base_ll:.4f} ({yt.size} test cells)")
    models = {"logistic": LogisticRegression(max_iter=2000), "boosting": HistGradientBoostingClassifier(max_iter=300)}
    for name, m in models.items():
        m.fit(X, y); pr = m.predict_proba(Xt)[:, 1]
        print(f"{name}: accuracy {((pr > 0.5) == yt).mean():.4f}, log loss {log_loss(yt, pr):.4f}")
    best = models["boosting"]
    rows = []
    for k in range(N_TARGETS):
        c0 = np.array(T11.draw_lattice(int(np.prod(L))), np.uint8); t = fwd(c0)
        guess = best.predict_proba(features(t))[:, 1] > 0.5
        agree = float((guess == c0.astype(bool)).mean())
        for method, ph in (("default", None), ("prior_phases", guess)):
            st, conf, sec = sat(t, ph)
            rows.append(dict(k=k, method=method, status=st, conflicts=conf, seconds=sec, prior_agreement=round(agree, 3)))
            print(rows[-1], flush=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_prior.csv"))
