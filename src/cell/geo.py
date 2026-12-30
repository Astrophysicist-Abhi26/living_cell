# geo.py — turns the labels of the real slab into smooth 3-D membranes, and lists what else the scan shows: pores, microtubules, centrioles, ribosomes, vesicles
import numpy as np, pickle, json, time, math, sys
from hslab import *
from scipy import ndimage
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:6.1f}s', *a, flush=True)
UP = '/mnt/user-data/uploads/GPU_Workstation/home/user/living_cell/real/'
def sdf(m, s=1.1):                                       # signed distance in nm, negative inside, lightly smoothed
    d = (ndimage.distance_transform_edt(~m) - ndimage.distance_transform_edt(m)).astype(np.float32); d = np.where(d > 0, d - .5, d + .5); return ndimage.gaussian_filter(d, s) * h
def scene(Pw):                                           # world (um) -> scene (nm)
    d = np.atleast_2d(Pw) - _O; return np.c_[(d @ _u + .67) * 1e3, (d @ _v + .40) * 1e3, d @ _w * 1e3]
import hslab; _O, _u, _v, _w = (hslab._z[k] for k in 'Ouvw')
def drop(m, n):                                          # remove specks
    l, k = ndimage.label(m); c = np.bincount(l.ravel()); c[0] = 0; return (c >= n)[l]
F = {}
# ---- the cell and its outside; the seam of the scan at the lower left is bridged by carrying the surface on in a straight line
ecs = lab('ecs'); cell = ~ecs; jj = np.arange(NY)
top = np.zeros((NX, NZ))                                 # lowest cell voxel of every column
for k in range(NZ):
    a = cell[:, :, k]; a = ndimage.binary_opening(a, iterations=2); top[:, k] = np.where(a.any(1), a.argmax(1), 0)
x = xy(np.arange(NX), 0)[0]; good = x > -1380
for k in range(NZ):
    t = ndimage.median_filter(top[:, k], 15); g = good & (x < 2000); c = np.polyfit(x[g & (x < -700)], t[g & (x < -700)], 1); w = np.clip((x + 1500) / 160, 0, 1); top[:, k] = t * w + np.polyval(c, x) * (1 - w)
top = ndimage.gaussian_filter(top, (2.2, 2.2)); F['cell'] = ((top[:, None, :] - jj[None, :, None]) * h).astype(np.float32); gx, gz = np.gradient(top, axis=0), np.gradient(top, axis=1); F['cell'] /= np.sqrt(1 + gx ** 2 + gz ** 2)[:, None, :]; log('surface height', top.min() * h + Y0, top.max() * h + Y0, 'slope in depth', np.median(gz).round(2))
incell = F['cell'] < -8
# ---- nucleus: envelope between two membranes; steady surfaces from the envelope label
ne = lab('ne') | lab('np'); nuc = lab('nucleus') | lab('chrom') | lab('nucleolus'); yy = np.broadcast_to(jj[None, :, None], ne.shape)
l, k = ndimage.label(ndimage.binary_closing(ne, iterations=3)); c = np.bincount(l.ravel()); c[0] = 0; ne = l == c.argmax(); lo = np.where(ne.any(1), ne.argmax(1), -1).astype(float); hi = np.where(ne.any(1), NY - 1 - ne[:, ::-1].argmax(1), -1).astype(float)
def steady(a, bad):
    a = a.copy(); a[bad] = np.nan; ii = ndimage.distance_transform_edt(np.isnan(a), return_distances=False, return_indices=True); a = a[tuple(ii)]; m = ndimage.median_filter(a, (31, 7)); return ndimage.gaussian_filter(m, (5, 2.5))
bad = (lo < 0) | (hi < 0); lo_, hi_ = steady(lo, bad), steady(hi, bad); log('envelope thickness along y (nm)', np.percentile((hi_ - lo_) * h, [5, 50, 95]).round(0)); mid = (lo_ + hi_) / 2; gx, gz = np.gradient(mid, axis=0), np.gradient(mid, axis=1); nrm = np.sqrt(1 + gx ** 2 + gz ** 2); log('envelope slope in depth', np.median(gz).round(2), 'true thickness', np.median((hi_ - lo_) * h / nrm).round(1))
F['nmid'] = ((mid[:, None, :] - jj[None, :, None]) * h / nrm[:, None, :]).astype(np.float32)                 # distance to the middle of the envelope, negative on the side of the nucleus
np.savez_compressed('surf.npz', top=top, mid=mid, thick=((hi_ - lo_) * h / nrm)); 
# ---- organelles
mi = lab('mito') | lab('mito-mem'); l, k = ndimage.label(mi); c = np.bincount(l.ravel()); mm = np.bincount(l.ravel(), (lab('mito-mem')).ravel()); real = (c > 400) & (mm / np.maximum(c, 1) > .1); real[0] = False; vac = (c > 400) & ~real; vac[0] = False
F['om'] = sdf(real[l]); F['im'] = sdf(real[l] & ~lab('mito-mem') & (F['om'] < -9), 1.0); log('mitochondria', int(real.sum()), 'clear vacuoles from the mitochondrion label', int(vac.sum()))
body = drop((lab('endo') | lab('lyso') | lab('ld') | vac[l]) & (F['om'] > 4) & (F['nmid'] > 40), 700); F['body'] = sdf(body, 1.3); log('bodies')
ves = lab('vesicle'); gol = drop(np.load('cist.npz')['g'] & ~body & (F['om'] > 4), 500); F['gol'] = sdf(gol, .85); log('golgi')
er = drop(lab('er') & ~body & ~gol & (F['om'] > 6), 900); F['er'] = sdf(er, 1.2); log('er')
np.savez('fields.npz', **{k: v.astype(np.float32) for k, v in F.items()}); log('saved', list(F))
# ---- lists
J = {}
q = scene(np.load(UP + 'npc.npy')); q = q[(abs(q[:, 0]) < 2010) & (abs(q[:, 1]) < 1400) & (q[:, 2] > -190) & (q[:, 2] < 90)]; J['pores'] = q.round(1).tolist(); print('pores', q.round(0).tolist())
MT = []
for Q, L, r in pickle.load(open(UP + 'mt.pkl', 'rb')):
    p = scene(Q / 1e3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.arange(0, s[-1], 8.); p = np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1); p = np.stack([ndimage.gaussian_filter1d(p[:, i], 4, mode='nearest') for i in range(3)], 1); k = (abs(p[:, 0]) < 2060) & (abs(p[:, 1]) < 1450) & (p[:, 2] > -190) & (p[:, 2] < 40)
    if k.sum() > 4: a, b = np.where(k)[0][[0, -1]]; MT.append((p[max(0, a - 4):b + 5], float(L)))
MT.sort(key=lambda m: -np.ptp(m[0][:, 0]) - np.ptp(m[0][:, 1])); J['mt'] = [dict(p=m[0].round(1).tolist(), L=m[1]) for m in MT]; print('microtubules', len(MT)); [print('  ', len(m[0]) * 8, 'nm in the slab; from', m[0][0].round(0), 'to', m[0][-1].round(0)) for m in MT[:14]]
def comps(m, nmin, op=0):
    l, k = ndimage.label(ndimage.binary_opening(m, iterations=op) if op else m); c = np.bincount(l.ravel())[1:]; cc = np.array(ndimage.center_of_mass(m, l, np.arange(1, k + 1))); ok = c >= nmin; cc, c = cc[ok], c[ok]; return np.c_[X0 + (cc[:, 0] + .5) * h, Y0 + (cc[:, 1] + .5) * h, (cc[:, 2] - KZ + .5) * h, np.cbrt(3 * c * h ** 3 / (4 * np.pi))]
J['ves'] = comps(ves, 60, 1).round(1).tolist(); J['ribo'] = comps(lab('ribo') & incell, 12).round(1).tolist(); rr = np.array(J['ribo']); vv = np.array(J['ves']); print('vesicles', len(vv), 'radius', np.percentile(vv[:, 3], [5, 50, 95]).round(1), '; ribosomes', len(rr), 'radius', np.percentile(rr[:, 3], [5, 50, 95]).round(1), 'per um3 of cytosol', round(len(rr) / ((incell & (F['nmid'] > 30)).sum() * h ** 3 * 1e-9)))
A = [((24.803, 1.459, 14.935), (-.369, -.507, .779), 109.9, 511), ((25.112, 1.486, 14.542), (-.266, -.964, 0.), 107.8, 469)]; J['cent'] = [dict(c=scene(np.array(c))[0].round(1).tolist(), a=(np.array([_u, _v, _w]) @ np.array(a) / np.linalg.norm(a)).round(4).tolist(), r=r, L=L) for c, a, r, L in A]; J['dapp'] = scene(np.array((24.911, 1.494, 14.787)))[0].round(1).tolist(); print(J['cent'], J['dapp'])
J['frame'] = dict(O=_O.tolist(), u=_u.tolist(), v=_v.tolist(), w=_w.tolist()); json.dump(J, open('geo.json', 'w')); log('done')
