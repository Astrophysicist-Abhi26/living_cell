# body.py — the closed underside of the cell: plasma membrane with microvilli and pits, receptors on it, matrix fibrils around it (runs inside scene3.py)
import os, hashlib
from skimage import measure as _me
import fast_simplification as _fs
ZD, ZT, VX = 930.0, -46.0, 8.0; _bx = np.arange(-1800, 1801, VX); _by = np.arange(-1610, 1611, VX); _bz = np.arange(-1270, ZT + .1, VX)
def _pmr(x, y): t = np.arctan2(y / D['A'][1], x / D['A'][0]); return np.hypot(x / D['A'][0], y / D['A'][1]), t
_bp = np.concatenate([p for p in D['C']['PM0'] if len(p) > 400]); _ba = np.arctan2(_bp[:, 1] / D['A'][1], _bp[:, 0] / D['A'][0]); _br = np.hypot(_bp[:, 0] / D['A'][0], _bp[:, 1] / D['A'][1]); _o = np.argsort(_ba); _ba, _br = _ba[_o], _br[_o]
def body_f(P):
    """approximate distance (nm) to the smooth body, negative inside"""
    r, t = _pmr(P[:, 0], P[:, 1]); rr = r / np.interp(t, _ba, _br, period=2 * np.pi); zz = np.maximum(-P[:, 2] - 110, 0) / (ZD - 110); return (np.sqrt(rr ** 2 + zz ** 2) - 1) * 1240 + 1.5
def body_n(P, e=4.0): g = np.stack([body_f(P + np.eye(3)[k] * e) - body_f(P - np.eye(3)[k] * e) for k in range(3)], 1); return g / np.linalg.norm(g, axis=1)[:, None]
_rb = np.random.default_rng(5); _tag = hashlib.md5((open('body.py').read().split('# ---- cached')[0] + str(_bp[:50])).encode()).hexdigest()[:10]; _fn = f'/tmp/body_{_tag}.npz'
if not os.path.exists(_fn):
    X_, Y_ = np.meshgrid(_bx, _by, indexing='ij'); r, t = _pmr(X_, Y_); rr = r / np.interp(t.ravel(), _ba, _br, period=2 * np.pi).reshape(t.shape); F3 = np.empty((len(_bx), len(_by), len(_bz)), np.float32)
    for k, z in enumerate(_bz): zz = max(-z - 110, 0) / (ZD - 110); F3[:, :, k] = (np.sqrt(rr ** 2 + zz ** 2) - 1) * 1240 + 1.5
    def _n3(sc, amp): g = _rb.normal(size=[int(n * VX / sc) + 5 for n in F3.shape]); z = ndimage.zoom(g.astype(np.float32), [n / (m - 4) for n, m in zip(F3.shape, g.shape)], order=3)[:F3.shape[0], :F3.shape[1], :F3.shape[2]]; return amp * z / z.std()
    fade = np.clip((-_bz - 90) / 130, 0, 1)[None, None, :]; F3 += (_n3(330, 17) + _n3(120, 6.5) + _n3(52, 2.6)) * fade
    # pits first (caveolae, coated pits), then microvilli
    def _cand(n): u = _rb.normal(size=(n, 3)); u[:, 2] = -np.abs(u[:, 2]); u /= np.linalg.norm(u, axis=1)[:, None]; P = u * [1420, 1230, ZD - 110]; P[:, 2] -= 110; P -= body_n(P) * body_f(P)[:, None]; P -= body_n(P) * body_f(P)[:, None]; return P
    pits = []; 
    for p in _cand(4000):
        if len(pits) >= 74: break
        if p[2] < -150 and all(np.linalg.norm(p - q) > 150 for q in pits): pits.append(p)
    mvs = []
    for p in _cand(26000):
        if len(mvs) >= 420: break
        side = np.clip((p[0] + 300) / 1300, 0, 1); gap = 235 - 118 * side + 90 * np.clip((-p[2] - 720) / 200, 0, 1)
        if p[2] > -165 or min((np.linalg.norm(p - q) for q in pits), default=999) < 95: continue
        if all(np.linalg.norm(p - q[0]) > gap for q in mvs): n = body_n(p[None])[0]; d = n + _rb.normal(0, .17, 3) + [.10 * side, 0, 0]; d /= np.linalg.norm(d); L = _rb.uniform(110, 210) + 130 * side * _rb.uniform(.4, 1); mvs.append((p, d, L, _rb.uniform(39, 46), np.cross(d, _rb.normal(size=3)) * _rb.uniform(0, 26)))
    def _loc(c, m): lo = [max(0, int((c[k] - m - g[0]) / VX)) for k, g in enumerate((_bx, _by, _bz))]; hi = [min(len(g), int((c[k] + m - g[0]) / VX) + 2) for k, g in enumerate((_bx, _by, _bz))]; s = tuple(slice(a, b) for a, b in zip(lo, hi)); return s, np.stack(np.meshgrid(_bx[s[0]], _by[s[1]], _bz[s[2]], indexing='ij'), -1)
    def _smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
    for p in pits:
        s, G = _loc(p, 110)
        if min(G.shape[:3]) < 3: continue
        n = body_n(p[None])[0]; R_ = _rb.uniform(30, 40); d = np.linalg.norm(G - (p - n * R_ * .62), axis=-1) - R_; F3[s] = -_smin(-F3[s], d, 16)
    for p, d, L, r_, w in mvs:
        s, G = _loc(p + d * L / 2, L / 2 + 95)
        if min(G.shape[:3]) < 3: continue
        q = [p - d * 30, p + d * L * .5 + w, p + d * L]; dd = np.full(G.shape[:3], 1e3); c = resample(chaikin(np.array(q), 2), 9)
        for a, b in zip(c[:-1], c[1:]): ab = b - a; h = np.clip(((G - a) @ ab) / (ab @ ab), 0, 1); dd = np.minimum(dd, np.linalg.norm(G - a - h[..., None] * ab, axis=-1))
        F3[s] = _smin(F3[s], dd - r_, 26)
    F3[:, :, -1] = np.maximum(F3[:, :, -1], -30); v, f, n, _ = _me.marching_cubes(F3, 0.0, spacing=(VX,) * 3); v = v + [_bx[0], _by[0], _bz[0]]; f = f[:, ::-1] if False else f
    g = np.gradient(ndimage.gaussian_filter(F3, .8), VX); N = np.stack([ndimage.map_coordinates(q, ((v - [_bx[0], _by[0], _bz[0]]) / VX).T, order=1) for q in g], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; keep = (v[f][:, :, 2] < ZT - .5).any(1) & (np.abs(N[f].mean(1)[:, 2]) < 2); f = f[keep]; fn_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fl = (fn_ * N[f].mean(1)).sum(1) < 0; f[fl] = f[fl][:, ::-1]
    top = (v[f][:, :, 2] > ZT - 1.2).all(1); f = f[~top]
    def _dec(nt):
        vv, ff = _fs.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1 - nt / len(f), agg=5); nn = np.stack([ndimage.map_coordinates(q, ((vv - [_bx[0], _by[0], _bz[0]]) / VX).T, order=1, mode='nearest') for q in g], 1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; u, iv = np.unique(ff, return_inverse=True); return vv[u], nn[u], iv.reshape(-1, 3)
    a, b = _dec(420000), _dec(62000); np.savez_compressed(_fn, fv=a[0], fn=a[1], ff=a[2], lv=b[0], ln=b[1], lf=b[2], mvs=np.array([np.r_[p, d, L, r_] for p, d, L, r_, w in mvs]), pits=np.array(pits)); print('body', len(f), 'triangles;', len(mvs), 'microvilli,', len(pits), 'pits')
# ---- cached
_b = np.load(_fn); np.savez_compressed('film_body.npz', v=_b['fv'].astype(np.float32), n=_b['fn'].astype(np.float32), f=_b['ff'].astype(np.int32), mvs=_b['mvs'], pits=_b['pits'])
def _vorder(v, n, f):
    """vertices renumbered in order of first use, triangles sorted along space, so the index stream compresses well"""
    c = v[f].mean(1); k = (np.floor((c[:, 0] + 1900) / 90).astype(int) * 64 + np.floor((c[:, 1] + 1700) / 90).astype(int)) * 32 + np.floor((c[:, 2] + 1300) / 90).astype(int); f = f[np.argsort(k, kind='stable')]; u, first = np.unique(f, return_index=True); o = u[np.argsort(first)]; inv = np.empty(len(v), int); inv[o] = np.arange(len(o)); return dict(v=v[o], n=n[o], f=inv[f])
BODY_L = _vorder(_b['lv'], _b['ln'], _b['lf'])
from scipy.spatial import cKDTree as _KD
_tr = _KD(np.concatenate([_b['fv'], _b['fv'] * [1, 1, 0] + [0, 0, 1e6]])); _ao = np.ones(len(BODY_L['v']))                               # ambient light on the underside: how much room there is above each point
for _h, _w in ((14, .30), (34, .45), (80, .55), (170, .45)): _d, _ = _tr.query(BODY_L['v'] + BODY_L['n'] * _h, workers=2); _ao *= 1 - _w * np.clip(1 - _d / _h, 0, 1)
BODY_AO = np.clip(_ao, .12, 1); print('underside shading', np.percentile(BODY_AO, [5, 50, 95]).round(2))
_v, _f, _n = _b['fv'].astype(float), _b['ff'], _b['fn'].astype(float); _ar = np.linalg.norm(np.cross(_v[_f[:, 1]] - _v[_f[:, 0]], _v[_f[:, 2]] - _v[_f[:, 0]]), axis=1) / 2; _cum = np.cumsum(_ar) / _ar.sum()
def body_samples(n): i = np.searchsorted(_cum, _rb.random(n)); u = _rb.random((n, 2)); fl = u.sum(1) > 1; u[fl] = 1 - u[fl]; w = np.c_[1 - u.sum(1), u]; P = (_v[_f[i]] * w[..., None]).sum(1); N = (_n[_f[i]] * w[..., None]).sum(1); return P, N / np.linalg.norm(N, axis=1)[:, None]
_rb = np.random.default_rng(9); P, N = body_samples(60000); k = P[:, 2] < -64; P, N = P[k], N[k]; cell = {}; ok = np.zeros(len(P), bool)
for i, p in enumerate(P):
    c = tuple((p // 16).astype(int)); 
    if any(np.sum((p - q) ** 2) < 16 ** 2 for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) for q in cell.get((c[0] + a, c[1] + b, c[2] + d), ())): continue
    cell.setdefault(c, []).append(p); ok[i] = True
P, N = P[ok], N[ok]; P = P + N * 3.9; EXTC = col('#F7A35C', '#5E7CF6', '#C06BD8', '#3F6CF4', '#F2D27A', '#38C8D8'); sp = _rb.choice(6, len(P), p=np.array([1.6, 1.8, 2.2, 3.4, 2.2, 1.8]) / 13)
for j, (key, sg) in enumerate([('insr', 1), ('integ', 1), ('nka', -1), ('glut', 1), ('gsec', 1), ('tfr', 1)]): q = sp == j; add(key, P[q], frame(N[q] * sg, spin=_rb.uniform(0, 6.283, q.sum())), _rb.choice(EXTC, q.sum()), C_EXT, '', 1.0)
print('receptors on the body', len(P)); nf_ = 0
Pg, Ng = body_samples(5200); k = Pg[:, 2] < -50; GLYB = col('#CFE6F2', '#E9F3F7', '#B7D9EC', '#F2EBDD')
for p_, n_ in zip(Pg[k], Ng[k]): tube(coil(p_ + n_ * 4.3, n_ + _rb.normal(0, .35, 3), int(_rb.integers(3, 6)), 3.6, 1.6, lambda q: True), .72, _rb.choice(GLYB), C_EXT, 4, kd='glycan')
for t in range(6000):                                                                                                                 # matrix fibrils around and beneath the body
    if nf_ >= 0: break
    p = np.array([_rb.uniform(-1700, 1500), _rb.uniform(-1450, 1450), _rb.uniform(-1180, -130)]); f0 = body_f(p[None])[0]
    if f0 < 110 or f0 > 520: continue
    n = body_n(p[None])[0]; d = np.cross(n, _rb.normal(size=3) * [.5, .5, 1.6]); d /= np.linalg.norm(d); r_ = _rb.uniform(13, 21); ok_ = lambda q: body_f(q[None])[0] > r_ + 60 and q[2] < -r_ - 60 and abs(q[0]) < 2030 and abs(q[1]) < 2030 and q[2] > -1700; half = [coil(p, d * s_, 60, 26, 9, ok_) for s_ in (-1, 1)]; w = np.r_[half[0][::-1], half[1][1:]]; j = np.array([ok_(q) for q in w]); 
    if not j.all(): a = np.where(~j)[0]; c = len(half[0]) - 1; lo = a[a < c].max() + 1 if (a < c).any() else 0; hi = a[a > c].min() if (a > c).any() else len(w); w = w[lo:hi]
    if len(w) < 30: continue
    tube(spline(w, 15), r_, _rb.choice(COLL), C_EXT, 6, kd='collagen'); nf_ += 1
log('body')
