# layout.py — 2-D plan of the cut face as signed-distance fields on a grid (nm). z = 0 is the cut, viewer at +z.
import numpy as np, math
from scipy.spatial import cKDTree
from scipy import ndimage
from skimage import measure
R0 = np.random.default_rng(41)
H = 2.0; X0, X1, Y0, Y1 = -1800., 1860., -1600., 1600.
xs = np.arange(X0, X1, H); ys = np.arange(Y0, Y1, H); GX, GY = np.meshgrid(xs, ys, indexing='ij'); SH = GX.shape; GP = np.stack([GX.ravel(), GY.ravel()], 1)
A = np.array([1420., 1230.]); HT = 3.2                                  # cell semi-axes; bilayer half thickness
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def noise2(scale, seed, amp=1.0):
    r = np.random.default_rng(seed); n = r.normal(size=(int(SH[0] * H / scale) + 6, int(SH[1] * H / scale) + 6)); z = ndimage.zoom(n, (SH[0] / (n.shape[0] - 5), SH[1] / (n.shape[1] - 5)), order=3)[:SH[0], :SH[1]]; return amp * z / z.std()
def chaikin(p, n=3, closed=False):
    p = np.asarray(p, float)
    for _ in range(n):
        q = np.roll(p, -1, 0) if closed else p[1:]; a = p if closed else p[:-1]; L = a * .75 + q * .25; M = a * .25 + q * .75; w = np.empty((2 * len(L), 2)); w[0::2] = L; w[1::2] = M; p = w if closed else np.vstack([p[:1], w, p[-1:]])
    return p
def resample(p, ds):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(s[-1] / ds) + 1); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
def dpoly(p, r=0.0, pts=None):
    """distance field to a polyline with (varying) radius"""
    q = resample(p, 1.5); rr = np.full(len(q), r) if np.isscalar(r) else np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(r)), r); pts = GP if pts is None else pts
    if np.ptp(rr) < 1e-6: d, _ = cKDTree(q).query(pts, workers=2); return d - rr[0]
    d, i = cKDTree(q).query(pts, k=6, workers=2); return (d - rr[i]).min(1)
def box(p, m): p = np.asarray(p); return (GX > p[:, 0].min() - m) & (GX < p[:, 0].max() + m) & (GY > p[:, 1].min() - m) & (GY < p[:, 1].max() + m)
def sdf_of(f, lvl=0.0):
    """turn any smooth field into a true signed distance (via sub-pixel contours)"""
    cs = measure.find_contours(f, lvl); out = []
    for c in cs:
        if len(c) < 14: continue
        p = np.stack([X0 + c[:, 0] * H, Y0 + c[:, 1] * H], 1); cl = np.linalg.norm(p[0] - p[-1]) < 1e-6; p = resample(p, 1.6)
        if cl and len(p) > 12: q = p[:-1]; p = np.stack([ndimage.gaussian_filter1d(q[:, k], 2.2, mode='wrap') for k in range(2)], 1); p = np.vstack([p, p[:1]])
        out.append(p)
    pts = np.concatenate(out); d, _ = cKDTree(pts).query(GP, workers=2); d = d.reshape(SH); return np.where(f < lvl, -d, d), out
# ---------------------------------------------------------------- plasma membrane + neighbour
th = np.arctan2(GY / A[1], GX / A[0])
def wob(t, seed, n0, n1, amp):
    r = np.random.default_rng(seed); z = np.zeros_like(t)
    for n in range(n0, n1): z = z + r.normal() * np.sin(n * t + r.uniform(0, 6.28)) / math.sqrt(n1 - n0)
    return amp * z
def wob(t, seed, n0, n1, amp):
    r = np.random.default_rng(seed); z = np.zeros_like(t)
    for n in range(n0, n1): z = z + r.normal() * np.sin(n * t + r.uniform(0, 6.28)) / math.sqrt(n1 - n0)
    return amp * z
def pm_r(t): return 1.0 + (14 + 24 * np.tanh(wob(t, 3, 2, 6, 1.0)) + wob(t, 19, 7, 15, 5.0) + wob(t, 5, 16, 44, 2.6)) / 1320
rho = np.sqrt((GX / A[0]) ** 2 + (GY / A[1]) ** 2); PM0, C_PM0 = sdf_of((rho - pm_r(th)) * 1300)
# microvilli cut lengthwise by the slice: base angle (deg), length, radius, lean; a brush of them on the right (apical) side, single ones elsewhere
_r = np.random.default_rng(77); MVA = [-45, -38.5, -32.5, -26, -20, -13.5, -7.5, -1, 5, 11.5, 17.5, 24, 30, 36.5] + [104, 127, 149, 171, 196, 214, 233, 262, 288]; MV = []
for i, a in enumerate(MVA):
    t = math.radians(a + _r.uniform(-1, 1)); t = (t + math.pi) % (2 * math.pi) - math.pi; rr = float(pm_r(np.array(t))); p = np.array([A[0] * math.cos(t), A[1] * math.sin(t)]); u = math.atan2(p[1] / A[1], p[0] / A[0]); p = p * rr; n = np.array([p[0] / A[0] ** 2, p[1] / A[1] ** 2]); n /= np.linalg.norm(n); L = _r.uniform(215, 335) if i < 14 else _r.uniform(110, 230); ln = _r.normal(0, .10 if i < 14 else .28); d = np.array([n[0] * math.cos(ln) - n[1] * math.sin(ln), n[0] * math.sin(ln) + n[1] * math.cos(ln)]); w = np.array([-d[1], d[0]]) * _r.normal(0, 14); MV.append(dict(p=p, d=d, L=L, r=_r.uniform(41, 47), path=np.array([p - n * 40, p + d * L * .5 + w, p + d * L])))
_f = PM0.copy()
for m in MV: _f = smin(_f, dpoly(chaikin(m['path'], 3), m['r']).reshape(SH), 26.0)
PM, C_PM = sdf_of(_f); NB = np.full(SH, 1e3); C_NB = []; ZONES = []; J0 = JW = 0.0
# ---------------------------------------------------------------- nucleus
NC = np.array([-430., -150.]); RN, DNE = 430., 38.
dx, dy = GX - NC[0], GY - NC[1]; tn = np.arctan2(dy, dx); rn = np.hypot(dx, dy) - wob(tn, 21, 2, 6, 7)
PORES = np.radians([3, 21, 40, 61, 83, 104, 131, 153, 177, 199, 224, 247, 268, 291, 313, 338]); PORE_R = 46.
ne = np.maximum(RN - rn, rn - (RN + DNE))
for a in PORES:
    ax = np.array([math.cos(a), math.sin(a)]); t = dx * ax[0] + dy * ax[1]; s = np.abs(-dx * ax[1] + dy * ax[0]); ne = smax(ne, np.where(t > 0, PORE_R - s, -1e3), 16.0)
NEsd, C_NE = sdf_of(ne); NUCin = rn - RN                          # <0 inside the nucleus
# ---------------------------------------------------------------- centrosome, Golgi
CEN = np.array([430., -95.]); DAU = (np.array([718., -168.]), math.radians(-14), 300.)   # daughter: centre, axis angle, length
GOL = []
def golgi(c, ang, rc, ks, sp, half, sgn=1):
    n = np.array([math.cos(ang), math.sin(ang)]); cc = np.asarray(c) - n * rc; v = GP - cc; r = np.hypot(v[:, 0], v[:, 1]); ph = np.arctan2(v[:, 1], v[:, 0]) - ang; ph = (ph + np.pi) % (2 * np.pi) - np.pi; L = []
    for k, hw in zip(ks, half):
        rk = rc + k * sp; arc = ph * rk; w = 5.5 * np.sin(arc / 38 + k * 1.7) + 3 * np.sin(arc / 17 + k); u = np.clip((np.abs(arc) / hw - .80) / .20, 0, 1); ht = 10.4 + 8.0 * u * u; d = np.hypot(r - rk - w, np.maximum(np.abs(arc) - hw, 0)) - ht; L.append(d.reshape(SH))
    return dict(cc=cc, ang=ang, rc=rc, ks=list(ks), sp=sp, half=list(half), f=L, n=n)
G1 = golgi((235., 690.), math.radians(68), 470., [-3, -2, -1, 0, 1, 2], 38., [150, 205, 235, 240, 215, 160]); G2 = golgi((830., -570.), math.radians(118), 330., [-1, 0, 1, 2], 37., [110, 140, 135, 95])
def tube(p, r): return dpoly(chaikin(p), r).reshape(SH)
gf = np.full(SH, 1e4)
for g in (G1, G2):
    for f in g['f']: gf = np.minimum(gf, f)
TGN = [(np.array([[225, 797], [193, 845], [215, 897], [181, 945]], float), 13.), (np.array([[380, 755], [427, 785], [467, 773], [505, 805]], float), 12.)]
for p, r in TGN: gf = smin(gf, tube(p, r), 10)
GOLsd, C_GOL = sdf_of(gf)
# ---------------------------------------------------------------- mitochondria
MITO = [dict(p=[(-1085, 520), (-965, 665), (-800, 745), (-640, 825)], r=[88, 102, 96, 104, 84]), dict(p=[(730, 845), (835, 750), (955, 690), (1030, 560)], r=[78, 94, 86, 96, 78]),
        dict(p=[(330, -930), (470, -862), (620, -850), (775, -905)], r=[86, 104, 92, 102, 80]), dict(p=[(-1235, -330), (-1180, -510), (-1060, -655), (-925, -745)], r=[78, 92, 82, 94, 76]),
        dict(p=[(-430, -1010), (-280, -1055), (-130, -1010), (-20, -905)], r=[72, 88, 80, 88, 70]), dict(p=[(-520, 585), (-395, 640), (-265, 622), (-160, 545)], r=[74, 88, 80, 86, 70]),
        dict(p=[(-1040, 235), (-925, 315), (-790, 385)], r=[68, 80, 76, 80, 66]), dict(p=[(1268, 262), (1306, 130), (1298, 0), (1246, -118)], r=[60, 74, 68, 74, 58])]
def mito(m, i):
    r = np.random.default_rng(60 + i); sp = resample(chaikin(m['p'], 4), 2.0); L = len(sp) * 2.0; rad = np.interp(np.linspace(0, 1, len(sp)), np.linspace(0, 1, 5), m['r']); B = box(sp, 160); P = np.stack([GX[B], GY[B]], 1)
    d, k = cKDTree(sp).query(P, k=8); f = (d - rad[k]).min(1); om = np.full(SH, 1e3); om[B] = f; om, com = sdf_of(om); T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); im = om + 19.0; cr = np.full(len(P), 1e3); paths = []
    s = 26.0; side = 1; ks = []
    while s < L - 22: ks.append(s); s += r.uniform(35, 47)
    for j, s in enumerate(ks):
        i0 = int(s / 2); a = rad[i0] - 12; side = -side if r.random() < .86 else side; dep = r.uniform(.95, 1.55) * a; bend = r.normal(0, 16); u = np.linspace(0, 1, 9); q = sp[i0] + N[i0] * (side * (a - u * dep))[:, None] + T[i0] * (bend * np.sin(u * math.pi * r.uniform(.8, 1.4)) + r.normal(0, 7) * u)[:, None]
        if r.random() < .22 and j > 1: q = np.vstack([q, q[-1] + T[i0] * r.choice([-1, 1]) * 13 + N[i0] * side * 5])           # hooked tip
        q = chaikin(q, 2); paths.append(q); cr = np.minimum(cr, dpoly(q, [7.0, 7.6, 8.4, 9.4, 11.5], P))
    for j in range(3):                                                             # lamellae cut free of the boundary
        i0 = int(r.uniform(.12, .9) * len(sp)); c = sp[i0] + N[i0] * r.uniform(-.25, .25) * rad[i0]; q = np.stack([c - T[i0] * 6 - N[i0] * 13, c, c + T[i0] * 5 + N[i0] * 13]); dq = dpoly(q, 9.5, P)
        if (cr[dq < 7] > 6).all(): cr = np.minimum(cr, dq); paths.append(q)
    fi = np.full(SH, 1e3); fi[B] = smax(im[B], -cr, 5.0); ims, cim = sdf_of(fi); return dict(sp=sp, rad=rad, T=T, N=N, om=om, im=ims, com=com, cim=cim, cr=paths)
MI = [mito(m, i) for i, m in enumerate(MITO)]
# ---------------------------------------------------------------- round organelles: name, centre, radius, wobble
def blob(c, r, seed, w, n0=2, n1=7): t = np.arctan2(GY - c[1], GX - c[0]); return np.hypot(GX - c[0], GY - c[1]) - r - wob(t, seed, n0, n1, w)
ORG = {'mvb': ((1025., 165.), 138., 31, 11.), 'lyso1': ((715., 425.), 94., 32, 5.), 'lyso2': ((85., -665.), 84., 33, 5.), 'perox1': ((-1200., 60.), 74., 34, 2.5), 'perox2': ((1185., -430.), 68., 35, 2.5), 'ld': ((-330., 985.), 96., 36, .8), 'endo': ((432., 985.), 62., 37, 4.)}
OG = {k: sdf_of(blob(c, r, s, w)) for k, (c, r, s, w) in ORG.items()}
ILV = {}
for k, n, lo, hi in [('mvb', 17, 15, 34), ('lyso1', 3, 18, 30), ('lyso2', 2, 18, 27), ('endo', 2, 14, 20)]:
    r = np.random.default_rng(hash(k) % 97 + 5); c, R = np.array(ORG[k][0]), ORG[k][1]; L = []; f = OG[k][0]
    for t in range(4000):
        if len(L) >= n: break
        q = c + r.uniform(-R, R, 2); s = r.uniform(lo, hi) if len(L) > 3 else hi * r.uniform(.8, 1.05); i, j = int((q[0] - X0) / H), int((q[1] - Y0) / H)
        if f[i, j] < -(s + 9) and all(np.hypot(*(q - p)) > s + e + 7.5 for p, e in L): L.append((q, s))
    ILV[k] = L
# ---------------------------------------------------------------- vesicles (kind, x, y, z, r)
SOLID = np.minimum.reduce([rn - (RN + DNE), GOLsd] + [m['om'] for m in MI] + [f for f, _ in OG.values()])
DCEN = np.hypot(GX - CEN[0], GY - CEN[1]) - 150; ca, sa = math.cos(DAU[1]), math.sin(DAU[1]); ux = (GX - DAU[0][0]) * ca + (GY - DAU[0][1]) * sa; uy = -(GX - DAU[0][0]) * sa + (GY - DAU[0][1]) * ca; DDAU = np.maximum(np.abs(ux) - DAU[2] / 2 - 22, np.abs(uy) - 140)
SOLID = np.minimum(SOLID, np.minimum(DCEN, DDAU))
VES = []
def at(f, p): i = np.clip(((p[0] - X0) / H).astype(int) if hasattr(p[0], 'astype') else int((p[0] - X0) / H), 0, SH[0] - 1); j = np.clip(((p[1] - Y0) / H).astype(int) if hasattr(p[1], 'astype') else int((p[1] - Y0) / H), 0, SH[1] - 1); return f[i, j]
# ---------------------------------------------------------------- ER: edges of a generalised Voronoi pattern whose sites are organelles and capsule-shaped patches of cytosol
def capsule(px, py, x, y, a, L): c_, s_ = math.cos(a), math.sin(a); u = (px - x) * c_ + (py - y) * s_; v = -(px - x) * s_ + (py - y) * c_; return np.hypot(np.maximum(np.abs(u) - L / 2, 0), v)
NUCOUT = rn - (RN + DNE)
FREE = np.minimum.reduce([np.hypot((GX - 440) * .96, (GY + 95) * 1.0) - 395, np.hypot((GX - 270) * .84, (GY - 735) * 1.05) - 262, np.hypot((GX - 900), (GY - 220) * .9) - 330, np.hypot((GX - 835) * .92, (GY + 565)) - 190, np.hypot((GX - 1190) * .9, (GY - 40) * .62) - 170, np.hypot((GX - 580) * .92, (GY - 1030)) - 165])
FREE = FREE + 14 * noise2(110, 4).clip(-1.5, 1.5)
def er_network():
    r = np.random.default_rng(23); D = [m['om'] - 26 for m in MI] + [OG[k][0] - 22 for k in ('lyso2', 'perox1', 'perox2', 'ld', 'endo')] + [FREE - 30, -PM0 - 50, NUCOUT - 6]
    band = np.exp(-(np.maximum(NUCOUT - 60, 0) / 120) ** 2); obst = np.minimum.reduce(D); S = []
    pts = r.uniform((-1400, -1220), (1400, 1220), (160000, 2)); o = at(obst, pts.T); bd = at(band, pts.T); so = at(SOLID, pts.T)
    for p, a, w, s0 in zip(pts, o, bd, so):
        near = w > .35; L = r.uniform(70, 190) if near else r.uniform(0, 80); an = math.atan2(p[1] - NC[1], p[0] - NC[0]) + math.pi / 2 + r.normal(0, .12) if near else r.uniform(0, math.pi)
        q = [p + np.array([math.cos(an), math.sin(an)]) * t * L / 2 for t in (-1, -.5, 0, .5, 1)]; m = 58 if near else 74
        if a < m or min(at(obst, np.array(x)) for x in q) < m: continue
        sp = 104 if near else 150
        if any(min(math.hypot(*(x - y)) for x in q for y in t[5]) < (sp + (104 if t[4] else 150)) / 2 for t in S): continue
        S.append((p[0], p[1], an, L, near, q))
    for x, y, an, L, near, q in S: D.append(capsule(GX, GY, x, y, an, L) - (14 if near else 22))
    D = np.array(D, np.float32); D.partition(1, axis=0); d1, d2 = D[0], D[1]; hw = 25 + 4.5 * noise2(170, 9).clip(-1.2, 1.6) + 15 * band; f = (d2 - d1) * .5 - hw * .5 * 1.0
    f = (d2 - d1) - 2 * hw * .84; f = ndimage.gaussian_filter(f, 6.0)
    f = smax(f, 24 - NUCOUT, 8); f = smax(f, 14 - SOLID, 9); f = smax(f, PM0 + 34, 12)
    for a in PORES: f = smax(f, 66 - np.hypot(dx - (RN + DNE + 22) * math.cos(a), dy - (RN + DNE + 22) * math.sin(a)), 14)
    for a in (117, 167, 211, 257, 50): t = math.radians(a); u = np.array([math.cos(t), math.sin(t)]); al = dx * u[0] + dy * u[1]; s = np.abs(-dx * u[1] + dy * u[0]); f = np.where((al > RN + 8) & (al < RN + 85), smin(f, s - 15, 20), f)      # ER is continuous with the outer nuclear membrane
    return f
def rounded(f, r1, r2):
    """opening by r1 (blunt ends) then closing by r2 (soft inner corners)"""
    d, _ = sdf_of(f + r1); d = d - r1; e, _ = sdf_of(d - r2); return e + r2
fe = er_network(); fe = rounded(fe, 11.0, 13.0); fe = smax(fe, 24 - NUCOUT, 8)
for a in (117, 167, 211, 257, 50): t = math.radians(a); u = np.array([math.cos(t), math.sin(t)]); al = dx * u[0] + dy * u[1]; s_ = np.abs(-dx * u[1] + dy * u[0]); fe = np.where((al > RN + 8) & (al < RN + 85), smin(fe, s_ - 14, 18), fe)
lab, n = ndimage.label(fe < 0); sz = ndimage.sum(np.ones(SH), lab, range(1, n + 1)); fe = np.where((lab > 0) & (sz[np.maximum(lab, 1) - 1] * H * H < 14000), 6.0, fe)
ERsd, C_ER = sdf_of(smin(fe, NEsd, 8.0))      # one lumen: ER + perinuclear space
# ---------------------------------------------------------------- microtubules: least-cost paths that avoid organelles and duck under the ER
def routes():
    from skimage.graph import route_through_array
    st = 5; sol = np.minimum(SOLID, 1e3)[::st, ::st]; pm = PM0[::st, ::st]; nb = NB[::st, ::st]; er = ERsd[::st, ::st]; gx, gy = GX[::st, ::st], GY[::st, ::st]; dc = np.hypot(gx - CEN[0], gy - CEN[1])
    sol = np.where(dc < 260, np.minimum(np.minimum.reduce([rn - (RN + DNE), GOLsd] + [m['om'] for m in MI] + [f for f, _ in OG.values()])[::st, ::st], DDAU[::st, ::st] + 22), sol); used = np.full(sol.shape, 1e3); out = []
    base = 1 + 80 * np.clip((30 - sol) / 12, 0, 1.5) + 2.4 * np.clip((26 - er) / 20, 0, 1); incell = 80 * np.clip((pm + 34) / 10, 0, 2); innb = 80 * np.clip((nb + 34) / 10, 0, 2)
    ang = [70, 47, 27, -56, -78, -98, -122, -150, 158, 128, 100]; tgt = [(705, 1010), (1195, 455), (1185, -30), (1215, -262), (965, -722), (600, -1075), (235, -1060), (-690, -875), (-1325, 300), (-600, 985), (350, 1085)]
    J = [(CEN + 150 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]), np.array(t, float), incell, True) for a, t in zip(ang, tgt)]
    J += [(np.array(a, float), np.array(b, float), c, False) for a, b, c in [((-1340, -210), (-1290, 330), incell), ((-660, -900), (-1130, -790), incell), ((930, 960), (1240, 640), incell), ((-150, 860), (-560, 880), incell)]]
    for p, q, c, cen in J:
        idx = lambda v: (int(np.clip((v[0] - X0) / H / st, 0, sol.shape[0] - 1)), int(np.clip((v[1] - Y0) / H / st, 0, sol.shape[1] - 1)))
        cost = base + c + 14 * np.clip((44 - used) / 30, 0, 1) * (dc > 210); path, _ = route_through_array(cost, idx(p), idx(q), fully_connected=True, geometric=True); P = np.array([(X0 + i * st * H, Y0 + j * st * H) for i, j in path], float); P[0] = p; P = resample(P, 4.0); n = len(P)
        if cen: u = (p - CEN) / np.linalg.norm(p - CEN); k = min(30, n // 4); w = np.clip(1 - np.arange(n) / k, 0, 1)[:, None] ** .7; P = P * (1 - w) + (p + u * (np.arange(n) * 4.0)[:, None]) * w
        P = resample(P, 8.0); obs = np.minimum(sol, -np.where(c is incell, pm, nb) - 0); fo = ndimage.gaussian_filter(np.minimum(sol, np.where(c is incell, -pm, -nb)), 2); g0, g1 = np.gradient(fo, st * H); g2, g3 = np.gradient(ndimage.gaussian_filter(np.minimum(used, 200), 1.5), st * H); a0 = P[0].copy(); a1 = P[-1].copy(); u = (p - CEN) / np.linalg.norm(p - CEN)
        for it in range(1500):
            i = np.clip(((P[:, 0] - X0) / H / st).astype(int), 0, sol.shape[0] - 1); j = np.clip(((P[:, 1] - Y0) / H / st).astype(int), 0, sol.shape[1] - 1); L = np.zeros_like(P); L[1:-1] = P[:-2] + P[2:] - 2 * P[1:-1]; B = np.zeros_like(P); B[1:-1] = L[:-2] + L[2:] - 2 * L[1:-1]; push = np.clip((34 - fo[i, j]) / 10, 0, 2)[:, None] * np.stack([g0[i, j], g1[i, j]], 1); pu = (np.clip((46 - used[i, j]) / 40, 0, 1) * (np.hypot(*(P - CEN).T) > 230))[:, None] * np.stack([g2[i, j], g3[i, j]], 1)
            P = P + .22 * L - .04 * B + 2.2 * push + 1.2 * pu; P[0] = a0; P[-1] = a1
            if cen: k = 5; w = (1 - np.arange(1, k + 1) / (k + 1))[:, None]; P[1:k + 1] = P[1:k + 1] * (1 - w) + (a0 + u * (np.arange(1, k + 1) * 8.0)[:, None]) * w
        P = np.stack([ndimage.gaussian_filter1d(P[:, k], 2.0, mode='nearest') for k in range(2)], 1)
        P = resample(P, 4.0); e = at(ERsd, P.T); dp = ndimage.gaussian_filter1d(ndimage.maximum_filter1d((e < 24).astype(float), 25), 7, mode='nearest'); z = -17 - 66 * np.clip(dp * 1.15, 0, 1); out.append(np.c_[P, z]); d, _ = cKDTree(P).query(np.stack([gx.ravel(), gy.ravel()], 1), workers=2); used = np.minimum(used, d.reshape(used.shape))
    out = [p[3:-9] if not c else p[:-9] for p, c in zip(out, [j[3] for j in J])]
    return out, [j[3] for j in J]
MT, MTC = routes(); MTD, _ = cKDTree(np.concatenate([p[:, :2] for p in MT])).query(GP, workers=2); MTD = MTD.reshape(SH)
def put(kind, near, spread, r, zr, n, clear=10, inside='cell'):
    k = 0
    for t in range(6000):
        if k >= n: break
        p = np.asarray(near) + R0.normal(0, spread, 2) if near is not None else np.array([R0.uniform(-1300, 1950), R0.uniform(-1150, 1150)]); s = R0.uniform(*r); coat = dict(ccv=16, copi=11, copii=10).get(kind, 3)
        if not (X0 + 60 < p[0] < X1 - 60 and Y0 + 60 < p[1] < Y1 - 60): continue
        incell = at(PM, p) < -(s + coat + 42); innb = at(NB, p) < -(s + coat + 42)
        if (inside == 'cell' and not incell) or (inside == 'nb' and not innb): continue
        if at(SOLID, p) < s + coat + clear or at(ERsd, p) < s + coat + 7 or at(MTD, p) < s + coat + 19 or any(np.hypot(p[0] - v[1], p[1] - v[2]) < s + coat + v[4] + 14 + clear for v in VES): continue
        VES.append((kind, float(p[0]), float(p[1]), float(R0.uniform(*zr)), float(s))); k += 1
put('copi', (90, 850), 90, (21, 25), (-14, -4), 3); put('copi', (420, 600), 70, (21, 25), (-14, -4), 3); put('copi', (830, -450), 70, (21, 25), (-14, -4), 3); put('copii', (30, 545), 60, (25, 29), (-14, -4), 3); put('ccv', (400, 860), 80, (27, 31), (-10, -2), 2); put('ccv', (1190, 330), 90, (28, 33), (-10, -2), 2); put('ccv', (1080, -720), 110, (28, 33), (-10, -2), 2); put('ccv', (-760, 1000), 100, (27, 31), (-10, -2), 1); put('ccv', (700, 80), 80, (27, 31), (-10, -2), 1); put('ccv', (180, 230), 80, (27, 31), (-10, -2), 1)
put('sec', (700, 230), 240, (22, 34), (-16, -2), 10); put('sec', (600, -430), 180, (22, 34), (-16, -2), 8); put('sec', (180, 330), 140, (22, 32), (-16, -2), 5); put('sec', (1100, -150), 150, (22, 34), (-16, -2), 4);
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    img = np.zeros(SH + (3,)); img[:] = (.02, .03, .10); img[PM < 0] = (.17, .11, .05); img[NB < 0] = (.13, .13, .05); img[NUCin < 0] = (.05, .30, .45); img[ERsd < 0] = (.60, .52, .38); img[GOLsd < 0] = (.9, .5, .15)
    for m in MI: img[m['om'] < 0] = (.35, .3, .2); img[m['im'] < 0] = (.12, .40, .9)
    for k, (f, _) in OG.items(): img[f < 0] = dict(mvb=(.1, .65, .55), ld=(.95, .8, .4), endo=(.6, .5, .3)).get(k, (.8, .2, .15) if 'lyso' in k else (.4, .7, .3))
    img[DCEN < -35] = (.85, .82, .7); img[DDAU < -22] = (.85, .82, .7); fig = plt.figure(figsize=(18.3, 16)); ax = plt.axes([0, 0, 1, 1]); ax.imshow(img.transpose(1, 0, 2), origin='lower', extent=[X0, X1, Y0, Y1])
    for C in (C_PM, C_NB, C_ER, C_GOL): [ax.plot(c[:, 0], c[:, 1], c='w', lw=.8) for c in C]
    for p in MT: ax.plot(p[:, 0], p[:, 1], c='#efe8d0', lw=9, alpha=.8); ax.plot(p[p[:, 2] < -40, 0], p[p[:, 2] < -40, 1], '.', c='#806030', ms=5)
    for v in VES: ax.add_patch(plt.Circle((v[1], v[2]), v[4], color=dict(ccv='gold', copi='red', copii='lime').get(v[0], '.8')))
    for k, L in ILV.items(): [ax.add_patch(plt.Circle(q, s, fill=False, color='w', lw=.7)) for q, s in L]
    plt.savefig('plan.png', dpi=80); import pickle; pickle.dump(dict(H=H, X0=X0, Y0=Y0, SH=SH, PM=PM.astype(np.float32), NB=NB.astype(np.float32), ER=ERsd.astype(np.float32), NE=NEsd.astype(np.float32), NUC=NUCin.astype(np.float32), GOL=GOLsd.astype(np.float32), SOLID=SOLID.astype(np.float32), MTD=MTD.astype(np.float32), C=dict(PM0=C_PM0, PM=C_PM, NB=C_NB, ER=C_ER, GOL=C_GOL), MI=[dict(sp=m['sp'], rad=m['rad'], T=m['T'], N=m['N'], om=m['om'].astype(np.float32), im=m['im'].astype(np.float32), com=m['com'], cim=m['cim'], cr=m['cr']) for m in MI], OG={k: (f.astype(np.float32), c) for k, (f, c) in OG.items()}, ORG=ORG, ILV=ILV, VES=VES, MT=MT, MTC=MTC, G=[{k: v for k, v in g.items() if k != 'f'} | dict(f=[f.astype(np.float32) for f in g['f']]) for g in (G1, G2)], TGN=TGN, NC=NC, RN=RN, DNE=DNE, PORES=PORES, PORE_R=PORE_R, CEN=CEN, DAU=DAU, A=A, J0=J0, JW=JW, ZONES=ZONES, PM0=PM0.astype(np.float32), MV=MV), open('plan.pkl', 'wb')); print('ER area %.2f um2, cytosol %.2f' % ((ERsd < 0).sum() * H * H / 1e6, ((PM < 0) & (np.minimum(SOLID, ERsd) > 0)).sum() * H * H / 1e6), 'ves', len(VES), 'ilv', {k: len(v) for k, v in ILV.items()}, 'contour nm', int(sum(len(c) for C in (C_PM, C_NB, C_ER, C_GOL) for c in C) * 1.6))
