# ves72.py — transport vesicles with evenly spread lipid heads (no holes)
import numpy as np, math, os, sys
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); G = os.path.expanduser('~/living_cell/data/geo'); rg = np.random.default_rng(4)
def fib(n): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** .5) * i; return np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
for r in (22, 25, 28):
    d = np.load(f'{G}/ves{r}.npz'); n = int(4 * math.pi * r * r * 1.60); P = fib(n) * r + rg.normal(0, .16, (n, 3)); r0 = .92
    for it in range(14):
        P *= (r / np.linalg.norm(P, axis=1))[:, None]; q, i = cKDTree(P).query(P, k=7, distance_upper_bound=r0, workers=8); D = np.zeros_like(P)
        for j in range(1, 7): ok = q[:, j] < r0; v = P[ok] - P[i[ok, j]]; D[ok] += v / (q[ok, j, None] + 1e-4) * (r0 - q[ok, j, None])
        P += np.clip(D * .40, -.3, .3)
    P *= ((r - .46 + rg.normal(0, .07, n)) / np.linalg.norm(P, axis=1))[:, None]; q, _ = cKDTree(P).query(P, k=2); print(r, n, 'nearest neighbour', q[:, 1].min().round(2), q[:, 1].mean().round(2)); np.savez(f'{HERE}/ves{r}.npz', p=P.astype(np.float32), v=d['v'], f=d['f'])
