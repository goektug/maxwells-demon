"""User's protocol: random LxL lattice with density p, 50 points (initial + 49 updates), final density.
A) finite-size scan of the density fixed point near beta_c
B) trajectories of the conjugate pair sin^2(pi/8), cos^2(pi/8)
C) how much information about p (equivalently beta = logit(p)/2) the final density carries
"""
import sys, json, numpy as np
from multiprocessing import Pool
from ea_fast import step1

STEPS = 49
BC = np.log(1 + np.sqrt(2)) / 2


def traj(args):
    L, p, seed = args
    rng = np.random.default_rng(seed)
    c = (rng.random((L, L)) < p).astype(np.int8); nc = np.zeros_like(c)
    d = [c.mean()]
    for _ in range(STEPS):
        step1(c, nc); c, nc = nc, c
        d.append(c.mean())
    return d


def runs(L, ps, seeds, base):
    jobs = [(L, p, base + 100000 * i + s) for i, p in enumerate(ps) for s in range(seeds)]
    with Pool(2) as pool:
        out = pool.map(traj, jobs, chunksize=8)
    return np.array(out).reshape(len(ps), seeds, STEPS + 1)


if __name__ == "__main__":
    res = {}
    # A) fixed point vs L
    grid = np.round(np.arange(0.430, 0.4601, 0.0025), 4)
    for L, seeds in [(100, 300), (200, 150), (400, 60), (800, 20)]:
        T = runs(L, grid, seeds, L)
        x = T[:, :, 0].ravel(); y = T[:, :, -1].ravel() - x
        A = np.vstack([x, np.ones_like(x)]).T
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        r = y - A @ coef; s2 = r @ r / (len(x) - 2); cov = s2 * np.linalg.inv(A.T @ A)
        a, b = coef; ps = -b / a; gr = np.array([b / a**2, -1 / a]); se = float(np.sqrt(gr @ cov @ gr))
        res[f"fixed_{L}"] = (float(ps), se)
        print(f"A  L={L:4d}  fixed point p* = {ps:.5f} ± {se:.5f}   (p* - beta_c) / se = {(ps - BC) / se:+.1f}", flush=True)
    # B) conjugate pair trajectories
    s2, c2 = np.sin(np.pi / 8)**2, np.cos(np.pi / 8)**2
    T = runs(100, [s2, c2, BC], 100, 7)
    m = T.mean(1)
    res["traj"] = m.tolist()
    print("B  t   sin2-start  cos2-start  betac-start   sum     product  mean", flush=True)
    for t in (0, 1, 2, 5, 10, 20, 30, 49):
        print(f"   {t:2d}   {m[0, t]:.4f}      {m[1, t]:.4f}      {m[2, t]:.4f}      {m[0, t] + m[1, t]:.4f}  {m[0, t] * m[1, t]:.4f}  {(m[0, t] + m[1, t]) / 2:.4f}")
    sd = T[:, :, -1].std(1, ddof=1)
    print(f"   final std over 100 seeds: {sd.round(4).tolist()}")
    # C) information about p in the final density (L=100)
    pg = np.round(np.arange(0.01, 0.9901, 0.01), 4)
    T = runs(100, pg, 40, 9)
    f = T[:, :, -1].mean(1); sg = T[:, :, -1].std(1, ddof=1)
    res["curve"] = [pg.tolist(), f.tolist(), sg.tolist()]
    yv = np.linspace(0.2, 0.6, 4001)
    lik = np.exp(-0.5 * ((yv[None] - f[:, None]) / sg[:, None])**2) / sg[:, None]
    lik /= lik.sum(1, keepdims=True)
    py = lik.mean(0)
    with np.errstate(divide="ignore", invalid="ignore"):
        I = np.nansum(lik * np.log2(lik / py[None])) / len(pg)
    print(f"C  final density range {f.min():.3f}..{f.max():.3f}, typical std {np.median(sg):.4f}; "
          f"I(p; final density) = {I:.2f} bits for p uniform on 0.01..0.99", flush=True)
    i = int(np.argmax(f)); print(f"   curve peaks at p = {pg[i]:.2f} (density {f[i]:.4f}); pairs with equal endpoints (within 1 std):")
    for a in range(len(pg)):
        for b in range(a + 1, len(pg)):
            if pg[a] in (0.15, 0.2, 0.3, 0.4) and abs(f[a] - f[b]) < 0.5 * min(sg[a], sg[b]) and pg[b] > pg[i]:
                print(f"     p = {pg[a]:.2f} -> {f[a]:.4f}   and   p = {pg[b]:.2f} -> {f[b]:.4f}")
    json.dump(res, open("exp.json", "w"))
