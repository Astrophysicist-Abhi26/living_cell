"""Step 3: cargo that diffuses, catches a microtubule and is carried outwards by kinesins, in a cell of true size.
Units: um, seconds."""
import numpy as np, numba as nb
V, EPS, PI, STEP = 1.0, 1.0, 5.0, 0.008      # speed, unbinding, binding rate per motor, step length

@nb.njit(cache=True)
def runs(N, n, seed):
    """Run length and time of a cargo with N kinesins on an endless track, starting with one bound."""
    np.random.seed(seed); x = np.zeros(n); t = np.zeros(n)
    for i in range(n):
        k = 1
        while k > 0:                         # the bound motors step together at the speed of one
            ks, ku, kb = V / STEP, k * EPS, (N - k) * PI; tot = ks + ku + kb; t[i] += -np.log(np.random.random()) / tot; u = np.random.random() * tot
            if u < ks: x[i] += STEP
            elif u < ks + ku: k -= 1
            else: k += 1
    return x, t

@nb.njit(cache=True)
def travel(D, a, N, dirs, r0, Rn, R, n, seed, tmax, hmax):
    """Arrival times at R from r0. N motors (0: diffusion only), microtubules along dirs (unit vectors)."""
    np.random.seed(seed); out = np.zeros(n); frac = np.zeros(n); M = len(dirs); reach = a + 0.0125 + 0.05; p = np.zeros(3); q = np.zeros(3)   # cargo radius, microtubule radius, length of a kinesin
    for i in range(n):
        z = 2 * np.random.random() - 1; f = 2 * np.pi * np.random.random(); s = np.sqrt(1 - z * z); p[0] = r0 * s * np.cos(f); p[1] = r0 * s * np.sin(f); p[2] = r0 * z; t = 0.0; walk = 0.0
        while t < tmax:
            r = np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
            if r >= R: break
            near = False; h = hmax
            gap = R - r; g2 = r - Rn
            h = min(h, max(0.02, 0.25 * min(gap, g2 + 0.02)))
            if N > 0:
                best = -2.0; bj = 0
                for j in range(M):
                    c = dirs[j, 0] * p[0] + dirs[j, 1] * p[1] + dirs[j, 2] * p[2]
                    if c > best: best = c; bj = j
                d = np.sqrt(max(0.0, r * r - best * best)); near = d < reach; h = min(h, max(0.012, 0.3 * abs(d - reach)))
                if near: h = min(h, 0.5 * reach)
            dt = h * h / (6 * D)
            if near:
                dt = min(dt, 0.02)
                if np.random.random() < 1 - np.exp(-N * PI * dt):          # caught: carried along the filament until all motors let go
                    k = 1
                    while k > 0 and r < R:
                        ks, ku, kb = V / STEP, k * EPS, (N - k) * PI; tot = ks + ku + kb; w = -np.log(np.random.random()) / tot; t += w; walk += w; u = np.random.random() * tot
                        if u < ks:
                            for c in range(3): p[c] += dirs[bj, c] * STEP
                            r = np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
                        elif u < ks + ku: k -= 1
                        else: k += 1
                    continue
            sd = np.sqrt(2 * D * dt); rq = 0.0
            for c in range(3): q[c] = p[c] + sd * np.random.normal(); rq += q[c] ** 2
            rq = np.sqrt(rq)
            if rq < Rn:                                                     # bounce off the nucleus
                for c in range(3): q[c] *= (2 * Rn - rq) / rq
            for c in range(3): p[c] = q[c]
            t += dt
        out[i] = t; frac[i] = walk / t
    return out, frac

def exact(D, r0, Rn, R):
    return (R ** 2 - r0 ** 2) / (6 * D) - Rn ** 3 / (3 * D) * (1 / r0 - 1 / R)

def fib(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; f = i * np.pi * (3 - 5 ** .5); s = np.sqrt(1 - z * z); return np.c_[s * np.cos(f), s * np.sin(f), z]
