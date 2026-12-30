# skin.py — the outside of the plasma membrane as one seamless surface: cut edge, half microvilli in the slice, and the lower body (nm)
import numpy as np, math, pickle, os, sys, time
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
import fast_simplification as fs
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.1f}s', *a, flush=True)
D = pickle.load(open('plan.pkl', 'rb')); H, X0, Y0, SH = D['H'], D['X0'], D['Y0'], D['SH']; HT = 3.2
def chaikin(p, n=3):
    p = np.asarray(p, float)
    for _ in range(n): q = np.empty((2 * len(p) - 2, p.shape[1])); q[0::2] = .75 * p[:-1] + .25 * p[1:]; q[1::2] = .25 * p[:-1] + .75 * p[1:]; p = np.vstack([p[:1], q, p[-1:]])
    return p
def resample(p, ds): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(round(s[-1] / ds)) + 1); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def dpoly(p, X, Y):
    d = np.full(X.shape, 1e9)
    for a, b in zip(p[:-1], p[1:]): ab = b - a; h = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1); d = np.minimum(d, np.hypot(X - a[0] - h * ab[0], Y - a[1] - h * ab[1]))
    return d
# little islands of outside between microvilli that touch: the membrane passes just below the cut there instead of leaving an edge without a rim
from matplotlib.path import Path
xs, ys = X0 + np.arange(SH[0]) * H, Y0 + np.arange(SH[1]) * H; PATCH = []
for c in D['C']['PM']:
    c = np.asarray(c, float)
    if len(c) > 600: continue
    lo, hi = c.min(0) - 90, c.max(0) + 90; i0, i1 = np.searchsorted(xs, [lo[0], hi[0]]); j0, j1 = np.searchsorted(ys, [lo[1], hi[1]]); gx, gy = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing='ij'); q = np.c_[gx.ravel(), gy.ravel()]; ins = Path(c).contains_points(q); d = cKDTree(resample(np.vstack([c, c[:1]]), 1.)).query(q)[0]; d = np.where(ins, 0, d).reshape(gx.shape); amp = float(D['PM'][i0:i1, j0:j1][ins.reshape(gx.shape)].max()) + 17; w2 = np.zeros(SH, np.float32); w2[i0:i1, j0:j1] = amp * np.exp(-(d / 17) ** 2); PATCH.append(w2); D['PM'] = D['PM'] - w2; log('closed a gap at', c.mean(0).round(0), 'depth', round(amp, 1))
# ---- the lower body's field, rebuilt with the same seeds as body.py
src = open('body.py').read().split("    F3[:, :, -1] = np.maximum(")[0].replace('if not os.path.exists(_fn):', 'if True:').replace('from skimage import measure as _me\nimport fast_simplification as _fs\n', '')
exec(src); F3 = F3.astype(np.float64); log('lower body field', F3.shape)
X_, Y_ = np.meshgrid(_bx, _by, indexing='ij'); r_, t_ = _pmr(X_, Y_); rr = r_ / np.interp(t_.ravel(), _ba, _br, period=2 * np.pi).reshape(t_.shape); polar = (rr - 1) * 1240
bil = lambda f: ndimage.map_coordinates(f, [(X_.ravel() - X0) / H, (Y_.ravel() - Y0) / H], order=1, mode='nearest').reshape(X_.shape); pm0 = bil(D['PM0']); pm = bil(D['PM']); patch = [bil(w) for w in PATCH]; cen = []
for m in D['MV']: cen.append((dpoly(chaikin(m['path'], 3), X_, Y_), m['r']))
def field(z, F_old=None):
    """distance to the middle of the plasma membrane at depth z (negative inside)"""
    w = np.clip((-z - 60) / 50, 0, 1); w = w * w * (3 - 2 * w); B = pm0 * (1 - w) + polar * w; f = B
    for d, r in cen: f = smin(f, np.sqrt(d * d + z * z) - r, 26.0)
    for w2 in patch: f = f - w2 * math.exp(-(z / 24) ** 2)
    w = np.clip(-z / 20, 0, 1); f = pm * (1 - w * w * (3 - 2 * w)) + f * w * w * (3 - 2 * w)                       # at the cut itself: exactly the outline that carries the rim
    return f if F_old is None else np.where(F_old - 1.5 - polar < -2, np.minimum(f, F_old - 1.5), f)                       # microvilli of the lower body, where they reach this high
zs = []; Fs = []
for k, z in enumerate(_bz):
    zs.append(float(z)); Fs.append(field(z, F3[:, :, k]) if z >= -111 else F3[:, :, k] - 1.5)
for z in -46 + 46 * np.arange(1, 7) / 6: zs.append(float(z) if abs(z) > 1e-6 else 0.0); Fs.append(field(z))
zs = np.array(zs); F = np.stack(Fs, -1).astype(np.float32); log('field', F.shape, zs[-8:].round(2))
def surf(F, zs, off):
    v, f, _, _ = measure.marching_cubes(F, off); k = v[:, 2]; g = [ndimage.map_coordinates(q, v.T, order=1, mode='nearest') for q in np.gradient(ndimage.gaussian_filter(F, .6), axis=(0, 1))]; dz = np.gradient(ndimage.gaussian_filter(F, .6), axis=2) / np.gradient(zs)[None, None]; n = np.stack([g[0] / VX, g[1] / VX, ndimage.map_coordinates(dz, v.T, order=1, mode='nearest')], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    v = np.c_[_bx[0] + v[:, 0] * VX, _by[0] + v[:, 1] * VX, np.interp(k, np.arange(len(zs)), zs)]; q = np.abs(v[:, 2]) < 16; P = v[q]; b2 = lambda P: ndimage.map_coordinates(D['PM'], [(P[:, 0] - X0) / H, (P[:, 1] - Y0) / H], order=1, mode='nearest')
    for _ in range(3): e = 2.0; gx = (b2(P + [e, 0, 0]) - b2(P - [e, 0, 0])) / (2 * e); gy = (b2(P + [0, e, 0]) - b2(P - [0, e, 0])) / (2 * e); g2 = np.maximum(gx * gx + gy * gy, .25); st = (b2(P) - off) * (1 - np.abs(P[:, 2]) / 16) / g2; P[:, 0] -= np.clip(st, -2, 2) * gx; P[:, 1] -= np.clip(st, -2, 2) * gy
    v[q] = P; fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fl = (fn * n[f].mean(1)).sum(1) < 0; f[fl] = f[fl][:, ::-1]; return v, f, n
# ---- film: every triangle kept
v, f, n = surf(F, zs, HT - .95); k0 = int(np.searchsorted(zs, -111)); vi, fi, ni = surf(F[:, :, k0:], zs[k0:], -(HT - .95)); np.savez_compressed('film_skin.npz', v=v.astype(np.float32), n=n.astype(np.float32), f=f.astype(np.int32), vi=vi.astype(np.float32), ni=ni.astype(np.float32), fi=fi.astype(np.int32)); log('film skin', len(v), len(f), 'top edge', int((np.abs(v[:, 2]) < 1e-3).sum()))
# ---- live page: a collar from the cut edge down to where the lower body takes over, mirrored so that thinning it out leaves the edge in place
zc = np.r_[np.arange(-64, -45.9, 6.0), -46 + 46 * np.arange(1, 7) / 6]; zc[-1] = 0; G = []
for z in zc:
    k = np.clip(np.searchsorted(_bz, z), 1, len(_bz) - 1); a = (z - _bz[k - 1]) / VX; old = F3[:, :, k - 1] * (1 - a) + F3[:, :, k] * a if z <= -46 else None; q = np.clip((-z - 54) / 10, 0, 1); G.append(field(z, old) + 6.0 * q * q)
G = np.stack(G, -1); GG = np.concatenate([G, G[:, :, -2::-1]], -1).astype(np.float32); zz = np.r_[zc, -zc[-2::-1]]; vc, fc, nc = surf(GG, zz, HT); log('collar', len(fc))
def clip(v, f):
    """keep the half below z = 0, cutting the triangles that cross it"""
    s = v[f][:, :, 2]; full = (s <= 1e-6).all(1); cross = (s < -1e-6).any(1) & (s > 1e-6).any(1); V = [v]; out = [f[full & (s < -1e-6).any(1)]]; ex = []; new = {}; nv = len(v)
    def cut(a, b):
        nonlocal nv
        k = (min(a, b), max(a, b))
        if k not in new: t = v[k[0], 2] / (v[k[0], 2] - v[k[1], 2]); p = v[k[0]] * (1 - t) + v[k[1]] * t; p[2] = 0; ex.append(p); new[k] = nv; nv += 1
        return new[k]
    T = []
    for t in f[cross]:
        P = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if v[a, 2] <= 1e-6: P.append(a)
            if (v[a, 2] < -1e-6 and v[b, 2] > 1e-6) or (v[a, 2] > 1e-6 and v[b, 2] < -1e-6): P.append(cut(a, b))
        for i in range(1, len(P) - 1): T.append((P[0], P[i], P[i + 1]))
    f = np.concatenate([out[0], np.array(T, int).reshape(-1, 3)]); v = np.concatenate([v, np.array(ex, float).reshape(-1, 3)]); u, iv = np.unique(f, return_inverse=True); return v[u], iv.reshape(-1, 3)
def thin(vc, fc, nc, nt, sg, tr):
    """fewer triangles with the cut edge kept in place, normals and openness from the full surface, stored in an order that compresses well"""
    vv, ff = fs.simplify(vc.astype(np.float32), fc.astype(np.int32), target_reduction=max(.05, 1 - nt / len(fc)), agg=4); vv, ff = clip(vv.astype(np.float64), ff); a = np.linalg.norm(np.cross(vv[ff[:, 1]] - vv[ff[:, 0]], vv[ff[:, 2]] - vv[ff[:, 0]]), axis=1); ff = ff[a > 1e-4]; u, iv = np.unique(ff, return_inverse=True); vv, ff = vv[u], iv.reshape(-1, 3)
    d, i = cKDTree(vc).query(vv, k=4); w = 1 / (d + .05); nn = sg * (nc[i] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]; ao = np.ones(len(vv))
    if tr is not None:
        for h, w_ in ((14, .30), (34, .45), (80, .55), (170, .45)): q, _ = tr.query(vv + nn * h, workers=4); ao *= 1 - w_ * np.clip(1 - q / h, 0, 1)
    c = vv[ff].mean(1); k = (np.floor((c[:, 0] + 1900) / 90).astype(int) * 64 + np.floor((c[:, 1] + 1700) / 90).astype(int)); ff = ff[np.argsort(k, kind='stable')]; u, first = np.unique(ff, return_index=True); o = u[np.argsort(first)]; inv = np.empty(len(vv), int); inv[o] = np.arange(len(o)); log('thinned', len(vv), len(ff)); return vv[o], nn[o], inv[ff], np.clip(ao, .12, 1)[o]
tr = cKDTree(np.concatenate([v[::2], v[::2] * [1, 1, 0] + [0, 0, 1e6]]))
V1, N1, F1, A1 = thin(vc, fc, nc, int(os.environ.get('NT', 105000)), 1, tr)
# ---- live page: the inner face, as deep as the slice is open
zi = np.r_[np.arange(-108, -45.9, 62 / 9), -46 + 46 * np.arange(1, 7) / 6]; zi[9] = -46; zi[-1] = 0; G = np.stack([field(z) for z in zi], -1); GG = np.concatenate([G, G[:, :, -2::-1]], -1).astype(np.float32); vi_, fi_, ni_ = surf(GG, np.r_[zi, -zi[-2::-1]], -HT); log('inner face', len(fi_)); V2, N2, F2, _ = thin(vi_, fi_, ni_, int(os.environ.get('NI', 110000)), -1, None)
# ---- live page: the lower body, thinned out, reaching up behind the collar
vl, fl, nl = surf(F, zs, HT - .3); q = (vl[fl][:, :, 2] < -46.5).any(1); fl = fl[q]; NL = int(os.environ.get('NL', 72000)); vv, ff = fs.simplify(vl.astype(np.float32), fl.astype(np.int32), target_reduction=1 - NL / len(fl), agg=5); u, iv = np.unique(ff, return_inverse=True); vv, ff = vv[u].astype(np.float64), iv.reshape(-1, 3); d, i = cKDTree(vl).query(vv, k=4); w = 1 / (d + .05); nn = (nl[i] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]; ao = np.ones(len(vv))
for h, w_ in ((14, .30), (34, .45), (80, .55), (170, .45)): q, _ = tr.query(vv + nn * h, workers=4); ao *= 1 - w_ * np.clip(1 - q / h, 0, 1)
c = vv[ff].mean(1); k = (np.floor((c[:, 0] + 1900) / 90).astype(int) * 64 + np.floor((c[:, 1] + 1700) / 90).astype(int)) * 32 + np.floor((c[:, 2] + 1300) / 90).astype(int); ff = ff[np.argsort(k, kind='stable')]; u, first = np.unique(ff, return_index=True); o = u[np.argsort(first)]; inv = np.empty(len(vv), int); inv[o] = np.arange(len(o)); log('lower body thinned', len(vv), len(ff))
np.savez_compressed('skin_live.npz', v=V1.astype(np.float32), n=N1.astype(np.float32), f=F1.astype(np.int32), ao=A1.astype(np.float32), iv=V2.astype(np.float32), in_=N2.astype(np.float32), if_=F2.astype(np.int32), lv=vv[o].astype(np.float32), ln=nn[o].astype(np.float32), lf=inv[ff].astype(np.int32), lao=np.clip(ao, .12, 1)[o].astype(np.float32)); log('done', np.percentile(ao, [5, 50, 95]).round(2))
