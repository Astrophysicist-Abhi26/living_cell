# web8.py — the live page's scene from the real cell: fixed molecules, the top layer of the crowd, strands, membranes as light surfaces, rims of the cut, floors
import sys, os, json, gzip, numpy as np, math; sys.path.insert(0, '/home/claude/cell/v8'); os.chdir('/home/claude/cell/v8'); import hslab as HS; from skimage import measure; from scipy.ndimage import map_coordinates, minimum_filter
from out8 import zz, planes; W = '/home/claude/cell/v8/web/'; SC = 16.0; TILE = 230.0; X0, Y0 = HS.X0, HS.Y0; HT = 3.2; rg = np.random.default_rng(3)
LIB = json.load(open(W + 'lib.json')); ID = {m['k']: i for i, m in enumerate(LIB)}; RAD = np.array([m['r'] for m in LIB]); K8 = [m['k'] for m in json.load(open('lib8.json'))]; live = json.load(open('live8.json'))
def tiles(P): return np.floor((P[:, 0] - X0) / TILE).astype(int) * 64 + np.floor((P[:, 1] - Y0) / TILE).astype(int)
def groups(k): return zip(*[q.tolist() for q in np.unique(k, return_index=True, return_counts=True)[1:]])
B = {}; out = {}
# ---- fixed molecules
S = np.load('film_scene.npz'); sid = np.array([ID.get(K8[s], -1) for s in range(len(K8))])[S['sid'].astype(int)]; ok = (np.abs(S['P']).max(1) < 2040) & (sid >= 0); print('fixed', ok.sum(), 'of', len(ok)); sid, P, Q, C, CA, KD, Sc = sid[ok], S['P'][ok], S['Q'][ok], S['C'][ok], S['CA'][ok], S['KD'][ok], S['S'][ok]; k = tiles(P); o = np.lexsort((-P[:, 2], sid, k)); sid, P, Q, C, CA, KD, Sc, k = [a[o] for a in (sid, P, Q, C, CA, KD, Sc, k)]
B['mP'] = np.round(P * SC).astype(np.int16); B['mS'] = np.round(Sc * 200).clip(1, 255).astype(np.uint8); Q = np.where(Q[:, 3:] < 0, -Q, Q); B['mQ'] = np.round(Q * 127).astype(np.int8); B['mI'] = np.stack([sid, C, CA, KD], 1).astype(np.uint8); rad = RAD[sid] * Sc
def sph(b, r, pad): c = (b.min(0) + b.max(0)) / 2; return [*[round(float(x), 1) for x in c], round(float((np.linalg.norm(b - c, axis=1) + r).max() + pad), 1)]
out['mt'] = [[a, n, *sph(P[a:a + n], rad[a:a + n], 3)] for a, n in groups(k)]
# ---- crowd: half-nanometre places, sorted along a space-filling curve inside every tile; it is turned at random by the page
Z = np.load(W + 'web_crowd.npz'); cs = np.array([ID.get(str(x), -1) for x in Z['keys']])[Z['sid'].astype(int)]; CP = Z['P'].astype(np.float32) / 4; ok = cs >= 0; cs, CP, CC, CO = cs[ok], CP[ok], Z['C'][ok], Z['CO'][ok]; cat = np.select([np.isin(CO, (1, 17)), CO == 2], [0, 1], 2)
def mort(p): q = np.clip(np.round((p - p.min(0)) * 2), 0, 1023).astype(np.int64); return sum((((q[:, a] >> b) & 1) << (3 * b + a)) for b in range(10) for a in range(3))
k = tiles(CP); o = np.argsort(k, kind='stable'); o = np.concatenate([o[a:a + n][np.argsort(mort(CP[o[a:a + n]]))] for a, n in groups(k[o])]); cs, CP, CC, cat, k = cs[o], CP[o], CC[o], cat[o], k[o]; o_cr = o; B['xP'] = np.round(CP * 2).astype(np.int16); B['xI'] = np.stack([cs, CC, cat], 1).astype(np.uint8); out['xt'] = [[a, n, *sph(CP[a:a + n], RAD[cs[a:a + n]], 4)] for a, n in groups(k)]; print('crowd', len(CP))
# ---- strands
T = np.load('film_tubes.npz'); tub = [T[q] for q in ('A', 'B', 'ra', 'rb', 'c', 'cs', 'arc', 'c2', 'kd')]; ok = (np.abs(tub[0]).max(1) < 2040) & (np.abs(tub[1]).max(1) < 2040); tub = [a[ok] for a in tub]; k = tiles(tub[0]); o = np.lexsort((tub[8], k)); A, B_, ra, rb, c1, css, arc, c2, tk = [a[o] for a in tub]; k = k[o]
out['tt'] = [[a, n, *sph(np.r_[A[a:a + n], B_[a:a + n]], 0, 6)] for a, n in groups(k)]; B['tA'] = np.round(A * SC).astype(np.int16); B['tD'] = np.round((B_ - A) * SC).astype(np.int16); B['tR'] = np.round(np.c_[ra, rb] * 25).clip(1, 255).astype(np.uint8); B['tI'] = np.stack([c1, css, arc, c2], 1).astype(np.uint8); B['tK'] = tk.astype(np.uint8)
# ---- membranes: the middle of every bilayer as one surface, down to where the crowd hides it; the page gives it its two faces
M = np.load('mem16.npz'); x0, y0, z0, h = [float(M[q]) for q in ('x0', 'y0', 'z0', 'h')]; R = np.load(W + 'relief.npz'); zt = minimum_filter(R['zt'], 9); NAMES = ['pm', 'ne', 'er', 'gol', 'om', 'im', 'body']; g = float(os.environ.get('GRID', 7.)); V, N, F, mg, CT, cg = [], [], [], [], [], []; nv = 0
def rd(a, P): return map_coordinates(a, [(P[:, 0] - x0) / h - .5, (P[:, 1] - y0) / h - .5, (P[:, 2] - z0) / h], order=1, mode='nearest')
def grad(a, P, e=2.5): return np.stack([rd(a, P + np.eye(3)[q] * e) - rd(a, P - np.eye(3)[q] * e) for q in range(3)], 1) / (2 * e)
for ni, n in enumerate(NAMES):
    a = M[n].astype(np.float32) / 50.; deep = -104. if n in ('body', 'pm') else -66.; nz = int(round(-deep / g)); zs = -np.arange(nz, -1, -1) * g; nx, ny = int((a.shape[0] - 1) * h / g), int((a.shape[1] - 1) * h / g); gx, gy = x0 + .5 * h + np.arange(nx) * g, y0 + .5 * h + np.arange(ny) * g; G = np.stack([map_coordinates(a, np.meshgrid((gx - x0) / h - .5, (gy - y0) / h - .5, [(z - z0) / h], indexing='ij'), order=1, mode='nearest')[:, :, 0] for z in zs], 2)
    if G.min() < 0 < G.max():
        v, f, _, _ = measure.marching_cubes(G, 0.); v = np.c_[gx[0] + v[:, 0] * g, gy[0] + v[:, 1] * g, zs[0] + v[:, 2] * g].astype(np.float32); edge = v[:, 2] > -.01
        for _ in range(2):
            q = grad(a, v); d = rd(a, v); q3 = q.copy(); q3[edge, 2] = 0; v -= q3 * (d / np.maximum((q3 ** 2).sum(1), .2))[:, None].clip(-2.5, 2.5)
        q = grad(a, v); q /= np.linalg.norm(q, axis=1)[:, None].clip(1e-3); i = np.clip(((v[:, 0] - x0) / h - .5).round().astype(int), 0, zt.shape[0] - 1); j = np.clip(((v[:, 1] - y0) / h - .5).round().astype(int), 0, zt.shape[1] - 1); hid = v[:, 2] < zt[i, j] - 20 if n not in ('body', 'pm') else np.zeros(len(v), bool); f = f[~hid[f].all(1)]; u = np.unique(f); mp = np.full(len(v), -1); mp[u] = np.arange(len(u)); v, q, edge, f = v[u], q[u], edge[u], mp[f]
        o = np.argsort(tiles(v) * 100000 + mort(v * .25) % 100000, kind='stable') if False else np.argsort(mort((v - v.min(0)) * .12)); mp = np.empty(len(v), int); mp[o] = np.arange(len(o)); v, q, edge = v[o], q[o], edge[o]; f = mp[f]; f = f[np.argsort(f.min(1))]; mg.append([n, nv, len(v), sum(len(x) for x in F), len(f)]); V.append(v); N.append(np.c_[q, edge]); F.append(f); nv += len(v)
    kz = int(round((0 - z0) / h)); m2 = (a[:, :, kz - 1] + a[:, :, kz]) / 2; a2 = np.repeat(m2[:, :, None], 1, 2)
    for c in measure.find_contours(m2, 0.):
        if len(c) < 9: continue
        p = np.c_[x0 + (c[:, 0] + .5) * h, y0 + (c[:, 1] + .5) * h]; cl = np.linalg.norm(p[0] - p[-1]) < 1e-6; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; m_ = max(4, int(round(s[-1] / 4.6)) + 1); t = np.linspace(0, s[-1], m_); p = np.stack([np.interp(t, s, p[:, q]) for q in (0, 1)], 1); P3 = np.c_[p, np.zeros(m_)]
        for _ in range(3): q = grad(a, P3); q[:, 2] = 0; P3 -= q * (rd(a, P3) / np.maximum((q ** 2).sum(1), .12))[:, None].clip(-2, 2)
        q = grad(a, P3); g2 = np.hypot(q[:, 0], q[:, 1]); g3 = np.linalg.norm(q, axis=1); wd = g3 / np.maximum(g2, .33 * g3); 
        if cl: P3[-1] = P3[0]; wd[-1] = wd[0]
        nx_ = q[:, :2] / np.maximum(g2, 1e-3)[:, None]; tn = np.gradient(P3[:, :2], axis=0); flip = float((tn[:, 1] * nx_[:, 0] - tn[:, 0] * nx_[:, 1]).mean()) < 0
        if flip: P3, wd = P3[::-1], wd[::-1]
        CT.append(np.c_[P3[:, :2] * SC, wd * 40]); cg.append([len(P3), ni, int(cl)])
V, N, F, CT = np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(CT); print('membranes', len(V), 'corners', len(F), 'triangles', [(m[0], m[4]) for m in mg], 'rims', len(cg), len(CT)); B['sV'] = np.round(V * 8).astype(np.int16); B['sN'] = np.round(N * 127).astype(np.int8); B['sF'] = F.astype(np.uint32); B['rP'] = np.round(CT[:, :2]).astype(np.int16); B['rW'] = np.round(CT[:, 2:]).clip(40, 125).astype(np.uint8); out['sm'], out['rm'] = mg, cg
# ---- the outer surface of the lower half of the cell
if os.path.exists(W + 'skin.npz'):
    d = np.load(W + 'skin.npz'); v, f, n, kk = d['v'], d['f'], d['n'], d['k']; u = np.unique(f); mp = np.full(len(v), -1); mp[u] = np.arange(len(u)); v, n, kk, f = v[u], n[u], kk[u], mp[f]; v = v.copy(); q = (np.abs(v[:, 0]) < 2150) & (v[:, 1] < -900) & (v[:, 1] > -2600); t_ = np.clip((v[:, 2] + 700) / 500, 0, 1) * q * np.clip((2150 - np.abs(v[:, 0])) / 150, 0, 1); v[:, 1] -= 60 * t_; v[:, 2] -= 45 * t_; o = np.argsort(mort((v - v.min(0)) * .010)); mp = np.empty(len(v), int); mp[o] = np.arange(len(o)); v, n, kk = v[o], n[o], kk[o]; f = mp[f]; r = f.argmin(1); f = np.stack([f[np.arange(len(f)), (r + q) % 3] for q in range(3)], 1); f = f[np.argsort(f[:, 0], kind='stable')]; B['oV'] = np.round(v).astype(np.int16); B['oN'] = np.c_[np.round(n * 127), np.round(kk * 80).clip(-127, 127)].astype(np.int8); B['oF'] = f.astype(np.uint32); print('outer surface', len(v), len(f), v.min(0), v.max(0))
# ---- the deeper crowd, which only shows between the drawn proteins: a rough surface just below them, coloured by the mean of the proteins of each space
from scipy.ndimage import gaussian_filter, zoom; g_ = 12.; gx, gy = np.arange(-2010, 2010.1, g_), np.arange(-1398, 1398.1, g_); zt_ = gaussian_filter(R['zt'], 1.2); XX, YY = np.meshgrid(gx, gy, indexing='ij'); fz = map_coordinates(zt_, [(XX - float(R['x0'])) / float(R['h']) - .5, (YY - float(R['y0'])) / float(R['h']) - .5], order=1, mode='nearest') - 15.
cnt, _, _ = np.histogram2d(CP[:, 0], CP[:, 1], bins=[np.r_[gx - g_ / 2, gx[-1] + g_ / 2], np.r_[gy - g_ / 2, gy[-1] + g_ / 2]]); den = gaussian_filter(cnt, 1.6) / g_ ** 2; med = np.median(den[den > 0]); thin = np.clip((den / med - .22) / .25, 0, 1); fz = np.where(thin > 0, fz * thin - 100 * (1 - thin), -127).clip(-127, 0); B['gZ'] = np.round(fz).astype(np.int8); out['fill'] = dict(x0=float(gx[0]), y0=float(gy[0]), h=g_, nx=len(gx), ny=len(gy)); print('filler', fz.shape, 'median crowd per nm2', med, 'open', (thin == 0).mean().round(3))
def lin(c): c = np.asarray(c); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
PAL = np.array([lin([int(str(p)[i:i + 2], 16) / 255 for i in (1, 3, 5)]) for p in S['pal']]); COo = np.zeros(len(cs), int); COo = CO[o_cr]; out['mean'] = {int(c): [round(float(x), 4) for x in PAL[CC[COo == c]].mean(0)] for c in np.unique(COo)}; rs_ = np.random.default_rng(8); out['samp'] = {int(c): [[round(float(x), 3) for x in PAL[i]] for i in rs_.choice(CC[COo == c], 8)] for c in np.unique(COo)}
# ---- floors and names of the spaces
Z = np.load('crowd_in.npz'); kz_ = int(round((-14 - float(Z['z0'])) / float(Z['h']))); L = Z['lab'][:, :, kz_][::2, ::2].astype(np.uint8); B['fL'] = L; out['floor'] = dict(x0=float(Z['x0']), y0=float(Z['y0']), h=float(Z['h']) * 2, nx=L.shape[0], ny=L.shape[1])
# ---- pack
blob, man, o_ = [], {}, 0
for name, a in B.items():
    d = a if a.ndim == 2 else a[:, None]
    if name in ('fL', 'gZ'): raw = np.diff(a.astype(np.int16), axis=1, prepend=0).astype(np.uint8).ravel()
    else:
        if name in ('sF', 'oF'): d = np.diff(d.astype(np.int64).ravel(), prepend=0)[:, None]; d = ((d << 1) ^ (d >> 63)).astype(np.uint32)
        if name in ('mP', 'xP', 'tA', 'sV', 'rP', 'oV'): d = zz(d)
        if name == 'tD': d = zz(d, False)
        if name in ('sN', 'rW', 'oN'): d = np.diff(d.astype(np.int16), axis=0, prepend=0).astype(np.uint8)
        raw = np.concatenate([planes(d[:, j]).ravel() for j in range(d.shape[1])])
    man[name] = [str(a.dtype), list(a.shape), o_]; blob.append(raw.tobytes()); o_ += len(raw); print('  ', name, a.shape, 'gz kB', round(len(gzip.compress(raw.tobytes(), 9)) / 1e3))
Mm = np.load('film_mem.npz'); meta = dict(man=man, pal=[str(p) for p in S['pal']], kinds=[str(q) for q in S['kinds']], bowls=[[round(float(x), 3) for x in b] for b in Mm['bowls']], live=live, **out); json.dump(meta, open(W + 'scene.json', 'w'), separators=(',', ':')); raw = b''.join(blob); open(W + 'scene.bin', 'wb').write(raw); print('scene', len(raw) / 1e6, 'MB raw', len(gzip.compress(raw, 9)) / 1e6, 'MB gz')
