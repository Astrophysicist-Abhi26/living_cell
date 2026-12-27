# cytfix.py — carries the dark floor of the cytosol right up to the inner face of the plasma membrane (it used to end in 8 nm steps a little way inside)
import numpy as np, os, sys, time
from scipy.ndimage import binary_dilation, binary_propagation
R = os.path.expanduser('~/living_cell'); T0 = time.time(); Z = -101.; b = np.load(f'{R}/data/geo2/body.npz'); V, F = b['v'], b['f']; z = V[F][:, :, 2] - Z; F = F[(z.min(1) < 0) & (z.max(1) > 0)]; P = V[F]; z = P[:, :, 2] - Z; print('triangles through the floor', len(F))
seg = []
for i, j in ((0, 1), (1, 2), (2, 0)): c = (z[:, i] * z[:, j]) < 0; t = z[:, i] / np.where(c, z[:, i] - z[:, j], 1); q = P[:, i] + (P[:, j] - P[:, i]) * t[:, None]; q[~c] = np.nan; seg.append(q[:, :2])
S = np.stack(seg, 1); ok = np.isfinite(S[:, :, 0]); S = np.stack([s[o][:2] for s, o in zip(S, ok) if o.sum() == 2]); print('edges', len(S), 'length', np.linalg.norm(S[:, 1] - S[:, 0], axis=1).sum().round())
for G in ('geo', 'geo2'):
    fn = f'{R}/data/{G}/floor_cyt.npz'; d = np.load(fn); v, f, lab = d['v'], d['f'], d['lab']
    if (np.linalg.norm(v[f[:, 0]] - v[f[:, 1]], axis=1) < 7).any(): print(G, 'has it already'); continue
    x0, y0 = v[:, :2].min(0) - 60; n = np.ceil((v[:, :2].max(0) + 60 - [x0, y0])).astype(int); wall = np.zeros(n, bool); L = np.linalg.norm(S[:, 1] - S[:, 0], axis=1)
    for t in np.linspace(0, 1, 33): q = np.floor(S[:, 0] + (S[:, 1] - S[:, 0]) * t - [x0, y0]).astype(int); k = ((q >= 0) & (q < n)).all(1); wall[tuple(q[k].T)] = True
    old = np.zeros(n, bool); a = np.floor(v[f[:, 0]][:, :2] - [x0, y0] + .5).astype(int); w = v[f[:, 0]][:, None, :2]; c = np.floor(v[f].mean(1)[:, :2] - [x0, y0]).astype(int)
    for dx in range(-4, 4):
        for dy in range(-4, 4): old[(c[:, 0] + dx).clip(0, n[0] - 1), (c[:, 1] + dy).clip(0, n[1] - 1)] = True
    reach = binary_dilation(old, iterations=26); barrier = binary_dilation(wall, np.ones((3, 3), bool)); full = binary_propagation(old & ~barrier, mask=reach & ~barrier); full = binary_dilation(full, np.ones((3, 3), bool), iterations=2); add = full & ~old                      # one cell of barrier and one more: the edge ends inside the membrane
    i, j = np.where(add); nv = len(v); idx = {}; key = np.concatenate([(i + a) * (n[1] + 2) + j + b_ for a, b_ in ((0, 0), (1, 0), (1, 1), (0, 1))]); u, inv = np.unique(key, return_inverse=True); vv = np.c_[u // (n[1] + 2) + x0, u % (n[1] + 2) + y0, np.full(len(u), Z)]; ff = inv.reshape(4, -1).T + nv
    print(G, 'coarse cells', len(f), 'fine cells added', len(ff), 'share at the limit of reach', float((add & ~binary_dilation(old, iterations=24)).sum() / max(add.sum(), 1)).__round__(3))
    np.savez(fn[:-4] + '_t.npz', v=np.r_[v, vv].astype(np.float32), f=np.r_[f, ff].astype(np.int32), lab=np.r_[lab, np.ones(len(vv), lab.dtype)]); '--go' in sys.argv and os.replace(fn[:-4] + '_t.npz', fn)
print('done', round(time.time() - T0, 1))
