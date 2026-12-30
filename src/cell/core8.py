# sc_core.py — helpers for placing molecules: instances, tubes, contours, packing without overlaps
import numpy as np, pickle, json, math
from numba import njit
from scipy.spatial import cKDTree
from scipy import ndimage
def chaikin(p, n=3, closed=False):
    p = np.asarray(p, float)
    for _ in range(n):
        q = np.roll(p, -1, 0) if closed else p[1:]; a = p if closed else p[:-1]; L = a * .75 + q * .25; M = a * .25 + q * .75; w = np.empty((2 * len(L), p.shape[1])); w[0::2] = L; w[1::2] = M; p = w if closed else np.vstack([p[:1], w, p[-1:]])
    return p
def resample(p, ds):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(round(s[-1] / ds)) + 1); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
import hslab as HS
from hslab import X0, Y0, X1, Y1, NX, NY, NZ, KZ, ZC, h
H = h; SH = (NX, NY); HT = 3.2; SC = 16.0
GEO = json.load(open('geo2.json')); MEMB = np.load('mem.npz'); FLD = {k: np.clip(MEMB[k], -3000, 3000).astype(np.float32) for k in MEMB.files}; FLD['env'] = np.load('fields.npz')['nmid']; MEMB.close()                       # env: distance to the middle of the nuclear envelope, negative in the nucleus
LIB = json.load(open('lib8.json')); SID = {m['k']: i for i, m in enumerate(LIB)}; RAD = {m['k']: m['r'] for m in LIB}; R = np.random.default_rng(2026)
INFO = {k: pickle.load(open(f'../v5/lib/{k}.pkl', 'rb'))['info'] for k in ('actin', 'tub', 'clath')}
def val(f, P):
    f = FLD[f] if isinstance(f, str) else f; P = np.atleast_2d(P); return ndimage.map_coordinates(f, [(P[:, 0] - X0) / h - .5, (P[:, 1] - Y0) / h - .5, (P[:, 2] - ZC[0]) / h], order=1, mode='nearest')
def grad(f, P, e=5.0):
    P = np.atleast_2d(np.asarray(P, float)); g = np.stack([val(f, P + np.eye(3)[k] * e) - val(f, P - np.eye(3)[k] * e) for k in range(3)], 1); return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)
def onto(f, P, off=0., it=4):
    """move points along the gradient until the field has the value off"""
    P = np.atleast_2d(np.asarray(P, float)).copy()
    for _ in range(it): P -= grad(f, P) * np.clip(val(f, P) - off, -12, 12)[:, None]
    return P
# ---------------------------------------------------------------- palette
PAL = ['#FFFFFF']; PN = {}
def col(*hx):
    o = []
    for h in hx:
        if h not in PN: PN[h] = len(PAL); PAL.append(h)
        o.append(PN[h])
    assert len(PAL) <= 256, 'palette full'; return np.array(o, np.uint8)
KINDS = ['']
def kind(k):
    if k not in KINDS: KINDS.append(k)
    return KINDS.index(k)
C_SOUP, C_NUCSOUP, C_LUMEN, C_CHROM, C_MT, C_ACTIN, C_IF, C_RIBO, C_MITO, C_COAT, C_NPC, C_EXT, C_MEM, C_BIG, C_RNA, C_CENTRO = range(16)
# ---------------------------------------------------------------- quaternions
def m2q(M):
    M = np.asarray(M, float); t = np.trace(M, axis1=1, axis2=2); q = np.empty((len(M), 4)); d = np.stack([M[:, 0, 0], M[:, 1, 1], M[:, 2, 2], t], 1); c = d.argmax(1)
    for i in range(4):
        s = np.where(c == i)[0]
        if not len(s): continue
        m = M[s]
        if i == 3: q[s] = np.stack([m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1], 1 + t[s]], 1)
        else: j, k = (i + 1) % 3, (i + 2) % 3; v = np.empty((len(s), 4)); v[:, i] = 1 + m[:, i, i] - m[:, j, j] - m[:, k, k]; v[:, j] = m[:, j, i] + m[:, i, j]; v[:, k] = m[:, k, i] + m[:, i, k]; v[:, 3] = m[:, k, j] - m[:, j, k]; q[s] = v
    return q / np.linalg.norm(q, axis=1)[:, None]
def frame(z, x=None, spin=None):
    """quaternion with local z → z and local x → as close to x as possible (or a spin angle about z)"""
    z = np.atleast_2d(np.asarray(z, float)); z = z / np.linalg.norm(z, axis=1)[:, None]
    if x is None: x = np.where(np.abs(z[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]) * np.ones((len(z), 1))
    x = np.atleast_2d(np.asarray(x, float)) * np.ones((len(z), 1)); x = x - (x * z).sum(1)[:, None] * z; x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(z, x)
    if spin is not None: c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]; x, y = x * c + y * s, -x * s + y * c
    return m2q(np.stack([x, y, z], 2))
def rq(n): u = R.random((n, 3)); a, b = np.sqrt(1 - u[:, 0]), np.sqrt(u[:, 0]); t = 2 * np.pi; return np.stack([a * np.sin(t * u[:, 1]), a * np.cos(t * u[:, 1]), b * np.sin(t * u[:, 2]), b * np.cos(t * u[:, 2])], 1)
# ---------------------------------------------------------------- occupancy + random sequential packing
CS = 10.0; NG = (int(SH[0] * H / CS) + 2, int(SH[1] * H / CS) + 2, 16); HEAD = -np.ones(NG, np.int32); OP = np.zeros((4000000, 4), np.float32); NXT = -np.ones(4000000, np.int32); CNT = np.zeros(1, np.int64); RMAX = 14.0
@njit(cache=True)
def _rsa(P, Rr, gap, head, nxt, OP, cnt, nmax, rmax, cs, x0, y0, test, insert):
    ok = np.zeros(len(P), np.bool_); placed = 0; nx, ny, nz = head.shape
    for i in range(len(P)):
        if placed >= nmax: break
        x, y, z = P[i, 0], P[i, 1], P[i, 2]; r = Rr[i]; cx = min(max(int((x - x0) / cs), 0), nx - 1); cy = min(max(int((y - y0) / cs), 0), ny - 1); cz = min(max(int((z + 125.0) / cs), 0), nz - 1); good = True
        if test:
            m = int(math.ceil((r + rmax + gap) / cs))
            for a in range(max(cx - m, 0), min(cx + m, nx - 1) + 1):
                for b in range(max(cy - m, 0), min(cy + m, ny - 1) + 1):
                    for c in range(max(cz - m, 0), min(cz + m, nz - 1) + 1):
                        j = head[a, b, c]
                        while j >= 0:
                            d2 = (OP[j, 0] - x) ** 2 + (OP[j, 1] - y) ** 2 + (OP[j, 2] - z) ** 2; s = r + OP[j, 3] + gap
                            if d2 < s * s: good = False; break
                            j = nxt[j]
                        if not good: break
                    if not good: break
                if not good: break
        if good:
            ok[i] = True; placed += 1
            if insert: k = cnt[0]; OP[k, 0] = x; OP[k, 1] = y; OP[k, 2] = z; OP[k, 3] = r; nxt[k] = head[cx, cy, cz]; head[cx, cy, cz] = k; cnt[0] += 1
    return ok
def occ(P, r): P = np.atleast_2d(np.asarray(P, float)); r = np.broadcast_to(np.minimum(np.asarray(r, float), RMAX), (len(P),)).copy(); _rsa(P, r, 0., HEAD, NXT, OP, CNT, 1 << 40, RMAX, CS, X0, Y0, False, True)
def tryocc(P, r, gap=.5, nmax=1 << 40, insert=True): P = np.atleast_2d(np.asarray(P, float)); r = np.broadcast_to(np.minimum(np.asarray(r, float), RMAX), (len(P),)).copy(); return _rsa(P, r, gap, HEAD, NXT, OP, CNT, nmax, RMAX, CS, X0, Y0, True, insert)
# ---------------------------------------------------------------- output lists
IN = []; TB = []; CT = []; BW = []
def add(key, P, Q=None, c=0, cat=0, kd='', s=1.0, oc=None):
    P = np.atleast_2d(np.asarray(P, float)); n = len(P)
    if not n: return
    Q = rq(n) if Q is None else np.broadcast_to(np.atleast_2d(Q), (n, 4)); IN.append((np.full(n, SID[key], np.uint16), P, Q, np.broadcast_to(c, (n,)).astype(np.uint8), np.full(n, cat, np.uint8), np.full(n, kind(kd), np.uint8), np.broadcast_to(np.asarray(s, float), (n,))))
    if oc: occ(P, RAD[key] * oc * np.asarray(s))
def pick(cols, n, w=None): cols = np.asarray(cols); w = None if w is None else np.asarray(w, float) / np.sum(w); return cols[R.choice(len(cols), n, p=w)]
def tube(P, r, c, cat, style=0, c2=None, kd=''):
    """a chain of capsules along P; r scalar or per point; c scalar or per segment"""
    P = np.asarray(P, float); n = len(P) - 1
    if n < 1: return
    r = np.broadcast_to(np.asarray(r, float), (n + 1,)); c = np.broadcast_to(np.asarray(c), (n,)); c2 = c if c2 is None else np.broadcast_to(np.asarray(c2), (n,)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    un = 3.4 / 256 if style == 1 else (7.25 / 256 if r.max() < 3 else 2.) if style == 2 else .25                      # length along the strand, stored so that every twist runs on without a jump: one DNA turn, half a coiled-coil turn, else 64 nm
    TB.append((P[:-1], P[1:], r[:-1], r[1:], c.astype(np.uint8), np.full(n, cat | (style << 4), np.uint8), np.floor(np.mod(s[:-1], un * 256) / un).clip(0, 255).astype(np.uint8), c2.astype(np.uint8), np.full(n, kind(kd), np.uint8)))
def spline(P, ds): return resample(chaikin(P, 3), ds)
def coil(p0, d0, n, step, pers, box=None, drift=None):
    """worm-like random coil"""
    P = [np.asarray(p0, float)]; d = np.asarray(d0, float); d = d / np.linalg.norm(d)
    for _ in range(n):
        for t in range(12):
            e = d * pers + R.normal(size=3); e = e + (0 if drift is None else drift); e /= np.linalg.norm(e); q = P[-1] + e * step
            if box is None or box(q): break
        P.append(q); d = e
    return np.array(P)
# ---------------------------------------------------------------- filling a compartment
def spots(mask, n, z=(-48., 1.0), zpow=1.2):
    """random points inside a boolean volume; z range in nm, more of them near the cut"""
    k0, k1 = np.searchsorted(ZC, [z[0] - h / 2, z[1] + h / 2]); sub = mask[:, :, k0:k1]; w = np.exp((ZC[k0:k1] - z[1]) / 60. * (zpow - 1) * 2) * sub.sum((0, 1)); out = []; have = 0
    if w.sum() <= 0: return np.zeros((0, 3))
    kz = R.choice(k1 - k0, n, p=w / w.sum())
    for k in np.unique(kz): m = int((kz == k).sum()); f = np.flatnonzero(sub[:, :, k]); f = f[R.integers(0, len(f), m)]; out.append(np.c_[X0 + (f // NY + R.random(m)) * h, Y0 + (f % NY + R.random(m)) * h, ZC[k0 + k] + (R.random(m) - .5) * h])
    P = np.concatenate(out)[R.permutation(n)]; P[:, 2] = np.minimum(P[:, 2], z[1]); return P
def fill(mask, clear, species, n, cols, cat, kd='', z=(-48., 1.0), gap=.4, pack=.80, w=None, cw=None, zpow=1.2, tries=6, smin=1.0, smax=1.0, colf=None):
    P = spots(mask, n * tries, z, zpow); m = len(P)
    if not m: return 0
    sp = R.choice(len(species), m, p=None if w is None else np.asarray(w, float) / np.sum(w)); sp = sp[np.argsort(-np.array([RAD[species[i]] for i in sp]) + R.normal(0, 1.2, m))]; s = R.uniform(smin, smax, m); r = np.array([RAD[k_] for k_ in species])[sp] * pack * s; ok = clear(P, r); P, sp, r, s = P[ok], sp[ok], r[ok], s[ok]; ok = tryocc(P, r, gap, n); P, sp, s = P[ok], sp[ok], s[ok]
    c = colf(P, sp) if colf else (np.array([cols[species[i]] for i in sp], np.uint8) if isinstance(cols, dict) else pick(cols, len(P), cw))
    for j, k_ in enumerate(species):
        q = sp == j
        if q.any(): add(k_, P[q], None, c[q], cat, kd, s[q])
    return len(P)
# ---------------------------------------------------------------- membranes
from skimage import measure
def contours(f, lvl=0., nmin=14):
    """outlines of a membrane on the cut, ordered so that (t_y, -t_x) points to the positive side"""
    g = (FLD[f] if isinstance(f, str) else f); a = (g[:, :, KZ - 1] + g[:, :, KZ]) / 2; out = []
    for c in measure.find_contours(a, lvl):
        if len(c) < nmin: continue
        p = np.c_[X0 + (c[:, 0] + .5) * h, Y0 + (c[:, 1] + .5) * h]; cl = np.linalg.norm(p[0] - p[-1]) < 1e-6; p = resample(p, 2.0)
        if cl and len(p) > 14: q = p[:-1]; p = np.stack([ndimage.gaussian_filter1d(q[:, k], 1.6, mode='wrap') for k in range(2)], 1); p = np.vstack([p, p[:1]])
        out.append(p)
    return out
def orient(p, f): t = np.gradient(p, axis=0); n = np.c_[t[:, 1], -t[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; z = np.zeros(len(p)); return p if (val(f, np.c_[p + 4 * n, z]) - val(f, np.c_[p - 4 * n, z])).mean() > 0 else p[::-1]
def contour(p, prof, f, ds=4.6, c=0, cat=C_MEM, kd=''):
    cl = np.linalg.norm(p[0] - p[-1]) < 1e-3; p = orient(p, f); L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); q = resample(p, L / max(8, round(L / ds)))
    if cl: q[-1] = q[0]
    CT.append(dict(p=q, prof=prof, closed=cl, c=int(c), cat=cat, kd=kind(kd), f=f)); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return q, np.c_[t[:, 1], -t[:, 0]]
def stations(q, f, lo, hi, z=0.):
    """places along an outline at random spacing: points on the membrane (at depth z), its 3-D normals"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = [R.uniform(0, hi)]
    while u[-1] < s[-1]: u.append(u[-1] + R.uniform(lo, hi))
    u = np.array(u[:-1]); P = np.c_[np.stack([np.interp(u, s, q[:, k]) for k in range(2)], 1), np.zeros(len(u))]
    if not len(P): return P, P
    P[:, 2] = z if np.isscalar(z) else R.uniform(*z, len(P)); P = onto(f, P); P[:, 2] = np.minimum(P[:, 2], 1.5); return P, grad(f, P)
def surface(f, n, z=(-60., -3.)):
    """n random points on a membrane between two depths, with normals"""
    g = FLD[f]; k0, k1 = np.searchsorted(ZC, z); near = np.argwhere(np.abs(g[:, :, k0:k1 + 1]) < 4.)
    if not len(near): return np.zeros((0, 3)), np.zeros((0, 3))
    k = near[R.integers(0, len(near), n)]; P = np.c_[X0 + (k[:, 0] + R.random(n)) * h, Y0 + (k[:, 1] + R.random(n)) * h, ZC[k0 + k[:, 2]] + (R.random(n) - .5) * h]; P = onto(f, P, it=3); ok = (np.abs(val(f, P)) < .8) & (P[:, 2] < z[1] + 2) & (P[:, 2] > z[0] - 4); P = P[ok]; return P, grad(f, P)
def v3(p, z=0.): p = np.atleast_2d(p); return np.c_[p, np.broadcast_to(z, (len(p),))]
def bowl(p, r, h, c=0, cat=C_MEM, kd='', q=(0, 0, 0, 1), wob=0.0, wall=0): BW.append((*p, r, h, *q, int(c), cat, kind(kd), wob, wall))      # sphere of radius r cut at height h above its centre (h ≥ r: whole)
