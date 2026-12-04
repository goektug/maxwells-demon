"""Security estimates (primal uSVP and dual, core-SVP) and rigorous failure bound for LWE parameters (n, q, eta)."""
import mpmath as mp
from math import pi, e, sqrt, exp, log2
mp.mp.dps = 50
def delta(b): return ((pi * b) ** (1 / b) * b / (2 * pi * e)) ** (1 / (2 * (b - 1)))
def beta_primal(n, q, sigma, mmax):
    best = None
    for m in range(64, mmax + 1, 8):
        d = m + n + 1
        for b in range(60, 1500):
            if sigma * sqrt(b) <= delta(b) ** (2 * b - d - 1) * q ** (m / d):
                best = b if best is None or b < best else best; break
    return best
def dual(n, q, sigma, mmax):
    """Dual attack, core-SVP method with sieve output reused: returns (classical log2, quantum log2, beta, m)."""
    best = None
    for m in range(64, mmax + 1, 8):
        d = m + n
        for b in range(100, 1200):
            tau = delta(b) ** (d - 1) * q ** (n / d) * sigma / q    # length of the dual vector times sigma / q
            eps = 4 * exp(-2 * pi * pi * tau * tau)                 # distinguishing advantage of one vector
            if eps <= 0:
                continue
            R = max(0.0, -2 * log2(eps) - 0.2075 * b)               # repetitions beyond one sieve's output
            c = 0.292 * b + R
            if best is None or c < best[0]:
                best = (c, 0.265 * b + R, b, m)
    return best
def fail_bound(n, q, eta, margin):
    cbd = {k: mp.binomial(2 * eta, eta + k) / mp.mpf(2) ** (2 * eta) for k in range(-eta, eta + 1)}
    prod = {}
    for a, pa in cbd.items():
        for b, pb in cbd.items(): prod[a * b] = prod.get(a * b, 0) + pa * pb
    M = lambda dist, lam: sum(p * mp.e ** (lam * v) for v, p in dist.items())
    best = mp.mpf(1)
    for lam in [mp.mpf(i) / 4000 for i in range(1, 800)]:
        best = min(best, mp.e ** (-lam * margin) * M(prod, lam) ** (2 * n) * M(cbd, lam))
    return 2 * best
if __name__ == "__main__":
    q, eta = 3329, 2; margin = 417
    for n in (512, 576, 640, 704, 768):
        b = beta_primal(n, q, sqrt(eta / 2), n)
        f = fail_bound(n, q, eta, margin)
        dc, dq, db, dm = dual(n, q, sqrt(eta / 2), n)
        print(f"n={n}: primal beta {b}: 2^{0.292*b:.0f} classical, 2^{0.265*b:.0f} quantum; "
              f"dual beta {db} (m={dm}): 2^{dc:.1f} classical, 2^{dq:.1f} quantum; "
              f"failure per symbol <= 2^{float(mp.log(f,2)):.1f}")
