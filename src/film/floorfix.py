# floorfix.py — lays the lipids of the compartment floors evenly and lets them rise into the real foot of every wall
# (walls bulge outwards on their way down, so the foot lies beyond the outline of the cut; the first version raised a ridge under the outline itself)
import numpy as np, os, sys, time, math
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, label, binary_dilation
R = os.path.expanduser('~/living_cell'); T0 = time.time(); F = np.load(f'{R}/data/film_floor.npz'); LAB, DI = F['lab'], F['dist'].astype(np.float32); X0, Y0, H = float(F['x0']), float(F['y0']), float(F['h']); HT = 3.2; ZF = -58.; Rr = 18.; rg = np.random.default_rng(5); lum = (LAB >= 5) & (LAB <= 18)
bul = lambda dep, b: b * math.sin(2.2 * 58 / dep); PR = {5: bul(62, 9), 6: bul(66, 3), 7: 1., 8: 0., **{k: bul(72, 2) for k in range(9, 15)}, **{k: bul(80, 8) for k in range(15, 19)}}                                                   # how far the inner face has moved outwards at the depth of the floor
S = np.full(LAB.shape, -9., np.float32); four = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
for L in range(5, 19):
    m = LAB == L
    if not m.any(): continue
    lb, n = label(m & (DI > 2.4), four); rim = binary_dilation(~lum, four) & m; sz = np.bincount(lb.ravel(), minlength=n + 1); bad = np.bincount(lb[rim], minlength=n + 1) > .05 * sz; bad[0] = False; sgn = np.where(lb > 0, np.where(bad[lb], -1., 1.), 0.); ix = distance_transform_edt(sgn == 0, return_distances=False, return_indices=True); sg = sgn[ix[0], ix[1]]; d = sg * DI - (HT - PR[L]); S[m] = d[m]; print('label', L, 'cells', int(m.sum()), 'inside', int((m & (sg > 0)).sum()), 'beyond', int((m & (sg < 0)).sum()))
D = gaussian_filter(S, .7); GX, GY = np.gradient(D, H); at = lambda A, P: map_coordinates(A, [(P[:, 0] - X0) / H, (P[:, 1] - Y0) / H], order=1, mode='nearest')
q = np.linspace(0, Rr, 2000); zq = .55 * (Rr - np.sqrt(np.maximum(Rr ** 2 - (Rr - q) ** 2, 0))); s = np.r_[0, np.cumsum(np.hypot(np.diff(q), np.diff(zq)))]; ST = s[-1]; zf = lambda d: np.interp(d, q, zq, right=0.)
def lay(P): l = LAB[np.clip(np.round((P[:, 0] - X0) / H).astype(int), 0, LAB.shape[0] - 1), np.clip(np.round((P[:, 1] - Y0) / H).astype(int), 0, LAB.shape[1] - 1)]; return P[(l >= 5) & (l <= 18)]
ex = np.argwhere(lum); lo = ex.min(0) * H + [X0, Y0]; hi = ex.max(0) * H + [X0, Y0]; out = []
for x in np.arange(lo[0], hi[0], 200.):
    gx = np.arange(x, x + 200, .805); gy = np.arange(lo[1], hi[1], .805); A, B = np.meshgrid(gx, gy, indexing='ij'); A = A + .4025 * (np.arange(len(gy)) % 2)[None]; P = lay(np.c_[A.ravel(), B.ravel()] + rg.normal(0, .13, (A.size, 2))); d = at(D, P); k = d > .3; P, d = P[k], d[k]; out.append(np.c_[P, ZF + zf(d) + .35 + rg.normal(0, .11, len(P))].astype(np.float32))
    sp = .57; gx = np.arange(x, x + 200, sp); gy = np.arange(lo[1], hi[1], sp); A, B = np.meshgrid(gx, gy, indexing='ij'); P = lay(np.c_[A.ravel(), B.ravel()] + rg.normal(0, .16, (A.size, 2))); d = at(D, P); sl = .55 * (Rr - d) / np.sqrt(np.maximum(Rr ** 2 - (Rr - d) ** 2, .5)); k = (d > .2) & (d < Rr) & (rg.random(len(P)) < (np.sqrt(1 + sl * sl) - 1) * 1.54 * sp * sp); P, d = P[k], d[k]; out.append(np.c_[P, ZF + zf(d) + .35 + rg.normal(0, .11, len(P))].astype(np.float32))          # more of them where the foot is steep
p = np.concatenate(out); print('lipids', len(p), 'z', p[:, 2].min(), p[:, 2].max(), round(time.time() - T0, 1), 's')
for G in ('geo', 'geo2'):
    fn = f'{R}/data/{G}/heads_floor'; np.savez(fn + '_t.npz', p=p); f0 = np.load(f'{R}/data/{G}/floor_lum.npz'); v = f0['v'].copy(); d = np.maximum(map_coordinates(D, [(v[:, 0] - X0) / H, (v[:, 1] - Y0) / H], order=1, mode='nearest'), 0); v[:, 2] = ZF + np.where(d > 0, zf(d + 1.6), 0) - .3; np.savez(f'{R}/data/{G}/floor_lum_t.npz', v=v.astype(np.float32), f=f0['f'], lab=f0['lab'])          # the backing stays under the beads
    if '--go' in sys.argv: os.replace(fn + '_t.npz', fn + '.npz'); os.replace(f'{R}/data/{G}/floor_lum_t.npz', f'{R}/data/{G}/floor_lum.npz'); print('in place:', G)
print('done', round(time.time() - T0, 1))
