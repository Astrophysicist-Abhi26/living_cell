# mvactin.py — every microvillus in the slice gets its full core of parallel actin filaments (barbed ends at the tip); proteins standing in the way are taken out (runs inside scene3.py, last)
from scipy.spatial import cKDTree as _T
_old = np.concatenate([a[1] for a in IN if a[0][0] == SID['actin']]); _k0 = len(IN); _new = 0
for mv in D['MV']:
    pth = np.vstack([mv['path'][0] - mv['d'] * 55, mv['path']]); c = spline(np.c_[pth, np.zeros(len(pth))], 4); c = c[:-3]; tg = tangent(c); sd = np.c_[-tg[:, 1], tg[:, 0]]; core = mv['r'] - 13
    for z0 in (-4.5, -16, -27.5):
        for oy in np.arange(-3, 4) * 11.6 + (5.8 if z0 == -16 else 0):
            if math.hypot(oy, z0 + 4) > core: continue
            w = c[:len(c) - int(R.integers(1, 5))].copy(); w[:, :2] += sd[:len(w)] * oy; w[:, 2] = z0 + R.normal(0, .7); bad = np.where(~((bil(PM, w[:, :2]) < -8) & (bil(ER, w[:, :2]) > 14) & (bil(SOLID, w[:, :2]) > 6)))[0]; w = w[(bad[-1] + 1 if len(bad) else 0) + int(R.integers(0, 4)):]
            if len(w) < 14 or np.hypot(*(w[-1, :2] - mv['path'][-1])) > 60: continue
            if _T(_old).query(w[len(w) // 2])[0] < 5.5: continue                                       # this place in the bundle is filled already
            _new += factin(w, force=True)
_pts = np.concatenate([a[1] for a in IN[_k0:]]) if len(IN) > _k0 else np.zeros((0, 3)); _t = _T(_pts); _cut = 0
for j in range(_k0):
    a = IN[j]; k = np.isin(a[4], (C_SOUP, C_BIG, C_RNA)) & (a[0] != SID['actin'])
    if not k.any(): continue
    d = np.full(len(k), 1e9); d[k] = _t.query(a[1][k])[0]; r = np.array([m['r'] for m in LIB])[a[0]] * a[6]; keep = d > r * .72 + 3.3
    if not keep.all(): _cut += int((~keep).sum()); IN[j] = tuple(x[keep] for x in a)
log('microvilli: filaments added', _new, 'subunits', len(_pts), 'proteins taken out', _cut)
