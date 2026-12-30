# cist.py — Golgi: where the scan's labels fuse neighbouring cisternae, the gaps are continued as parallel sheets (Swift-Hohenberg pattern seeded and pinned by the labelled gaps)
import numpy as np, time, sys
from hslab import *
from scipy import ndimage, fft
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:6.1f}s', *a, flush=True)
gol = lab('golgi') & ~(np.load('fields.npz')['body'] < 0); env = ndimage.binary_closing(np.pad(gol, 8), iterations=4)[8:-8, 8:-8, 8:-8]; env = ndimage.binary_opening(env, iterations=1); l, k = ndimage.label(env); c = np.bincount(l.ravel()); c[0] = 0; big = np.where(c > 26000)[0]; ob = ndimage.find_objects(l); out = gol.copy(); LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 48.
for b in big:
    s = tuple(slice(max(0, a.start - 12), min(n, a.stop + 12)) for a, n in zip(ob[b - 1], env.shape)); m = l[s] == b; g = gol[s] & m; thick = ndimage.distance_transform_edt(g).max() * 8
    if thick < 40: continue
    w = ndimage.gaussian_filter(m.astype(np.float32), 4) + 1e-3; g1 = ndimage.gaussian_filter(g.astype(np.float32), 1.1); mean = ndimage.gaussian_filter((g * 1.).astype(np.float32), 4) / w; f = np.where(m, g1 - mean, 0).astype(np.float32); f /= f[m].std() + 1e-6; pad = [(0, fft.next_fast_len(n + 12, True) - n) for n in f.shape]; f = np.pad(f, pad); M = np.pad(m, pad)
    q = np.meshgrid(*[2 * np.pi * fft.fftfreq(n, h) for n in f.shape[:2]], 2 * np.pi * fft.rfftfreq(f.shape[2], h), indexing='ij'); k2 = sum(a ** 2 for a in q); k0 = 2 * np.pi / LAM; dt = .5; r = .35; D = 1 / (1 + dt * ((1 - k2 / k0 ** 2) ** 2 - r)); u = f * .35; mm = ndimage.gaussian_filter(M.astype(np.float32), 1.)
    for it in range(110): pin = .30 * np.exp(-it / 60.); u = fft.irfftn(fft.rfftn(u + dt * (-u ** 3 + pin * f * .6 - 1.6 * (1 - mm) * (u + .5)), workers=2) * D, f.shape, workers=2).astype(np.float32)
    u = u[tuple(slice(0, n) for n in m.shape)]; th = np.quantile(u[m], .36); res = m & (u > th); agree = (res == g)[m].mean(); out[s] = np.where(m, res, out[s]); log('stack', b, m.shape, 'thickest fused piece', round(thick), 'nm; agrees with the label in', round(float(agree) * 100), '% of voxels')
np.savez_compressed('cist.npz', g=out)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(20, 7)); E = em()
for a, m in zip(ax, (gol, out)): a.imshow(E.T, origin='lower', cmap='gray'); a.contour(m[:, :, KZ].T.astype(float), [.5], colors='orange', linewidths=.8); a.set_xlim(150, 1005); a.set_ylim(80, 520)
plt.tight_layout(); plt.savefig('cist.png', dpi=80)
