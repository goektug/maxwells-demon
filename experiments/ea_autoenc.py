"""Bucket 5, item 6: does an autoencoder find the transition at K_d? (gap 12; exploratory, 10 Dec 2026)

In the style of Prometheus (unsupervised discovery of phase transitions): run the automaton forward from random
starts at many thresholds q, pool the final configurations, and let a model with a one-number bottleneck compress
them. Where the bottleneck value changes fastest with q is the model's guess for the transition; compare it with
K_d = 4 / (9 (d - 1)).

Per dimension d in {3, 4, 5}: box side 6, 4, 4 (216, 256, 1,024 cells); q runs over every step g / 3^d between
K_d / 2 and 3 K_d / 2; start density 1/2; T steps forward; S samples per q. Two compressors: PCA (one component)
and a small MLP autoencoder (bottleneck 1). Reported per d: K_d, the q of the steepest change of the mean |latent|
for each compressor, the q of the steepest change in plain density (the obvious order parameter), and the table.

Exploratory: one box size per d, coarse q steps (1/27, 1/81, 1/243), no finite-size scaling; a guess, not a
measurement of a critical point. Not part of any security claim (tenet 1).
Run: python3 ea_autoenc.py [out.csv]
"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ea_forward import forward

SETUPS = [(3, 6), (4, 4), (5, 4)]
T, S = int(os.environ.get("AE_T", 40)), int(os.environ.get("AE_S", 60))
PL = ((0, 1),)


def run(d, side, q, rng):
    L = (side,) * d
    x = (rng.random(side ** d) < 0.5).astype(np.uint8); prev = np.zeros_like(x)
    for _ in range(T):
        x, prev = forward(x, prev, d, L, q, PL), x
    return x


def steepest(qs, ys):
    ys = np.asarray(ys, float); dq = np.diff(qs); dy = np.abs(np.diff(ys)) / dq
    i = int(np.argmax(dy)); return (qs[i] + qs[i + 1]) / 2


def main(path):
    from sklearn.decomposition import PCA
    from sklearn.neural_network import MLPRegressor
    rng = np.random.default_rng()
    rows, summary = [], []
    for d, side in SETUPS:
        Kd = 4 / (9 * (d - 1)); n3 = 3 ** d
        qs = [g / n3 for g in range(1, n3) if Kd / 2 <= g / n3 <= 1.5 * Kd]
        X, lab = [], []
        for q in qs:
            for _ in range(S):
                X.append(run(d, side, q, rng)); lab.append(q)
        X = np.array(X, float); lab = np.array(lab)
        pca = PCA(1).fit(X); zp = pca.transform(X)[:, 0]
        ae = MLPRegressor(hidden_layer_sizes=(64, 1, 64), activation="tanh", max_iter=300, early_stopping=True).fit(X, X)
        h = X
        for W, b in zip(ae.coefs_[:2], ae.intercepts_[:2]):
            h = np.tanh(h @ W + b)
        za = h[:, 0]
        dens = X.mean(1)
        mp = [float(np.abs(zp[lab == q]).mean()) for q in qs]
        ma = [float(np.abs(za[lab == q]).mean()) for q in qs]
        md = [float(dens[lab == q].mean()) for q in qs]
        for q, a, b, c in zip(qs, mp, ma, md):
            rows.append(dict(d=d, side=side, q=round(q, 5), Kd=round(Kd, 5), pca_abs=round(a, 4), ae_abs=round(b, 4), density=round(c, 4)))
        s = dict(d=d, Kd=Kd, pca=steepest(qs, mp), ae=steepest(qs, ma), density=steepest(qs, md), n_q=len(qs))
        summary.append(s)
        print(f"d={d}: K_d={Kd:.4f}; steepest change at q = {s['pca']:.4f} (PCA), {s['ae']:.4f} (autoencoder), "
              f"{s['density']:.4f} (density); {len(qs)} q steps of 1/{n3}", flush=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "ea_autoenc.csv"))
