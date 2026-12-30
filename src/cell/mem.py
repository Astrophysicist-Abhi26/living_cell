# mem.py — final membranes (distance fields of the middle of each bilayer, nm, negative inside), kept apart from each other
import numpy as np, json, time, sys
from hslab import *
from scipy import ndimage
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:6.1f}s', *a, flush=True)
F = np.load('fields.npz'); J = json.load(open('geo.json')); S = np.load('surf.npz')
def smax(a, b, k): q = np.clip(.5 - .5 * (b - a) / k, 0, 1); return b * (1 - q) + a * q + k * q * (1 - q)
gx = (X0 + (np.arange(NX) + .5) * h).astype(np.float32)[:, None, None]; gy = (Y0 + (np.arange(NY) + .5) * h).astype(np.float32)[None, :, None]; gz = ZC.astype(np.float32)[None, None, :]
mid = S['mid']; my = Y0 + (mid + .5) * h
def env_normal(x, z):                                                                             # normal of the envelope towards the cytoplasm
    i, k = np.clip((np.array([x, z]) - [X0, ZC[0] - h / 2]) / h, 0, [NX - 1, NZ - 1]).astype(int); a, b = max(0, i - 25), min(NX - 1, i + 25); c, d = max(0, k - 12), min(NZ - 1, k + 12); sx = (my[b, k] - my[a, k]) / ((b - a) * h); sz = (my[i, d] - my[i, c]) / ((d - c) * h); n = np.array([sx, -1., sz]); return n / np.linalg.norm(n)
LUM, RP, TH = 22., 46., 22.                                                                      # half distance between the two membranes; radius of the pore wall
f_ne = np.abs(F['nmid']) - LUM; P = []
for p in J['pores']:
    p = np.array(p); n = env_normal(p[0], p[2]); i = int((p[0] - X0) / h); k = int(np.clip((p[2] - ZC[0]) / h + .5, 0, NZ - 1)); 
    for _ in range(6): d = np.interp(p[2], ZC, F['nmid'][min(max(int((p[0] - X0) / h), 0), NX - 1), min(max(int((p[1] - Y0) / h), 0), NY - 1), :]); p = p - n * d            # on the middle of the envelope
    P.append(dict(p=p.round(1).tolist(), n=n.round(4).tolist())); r = np.stack(np.broadcast_arrays(gx - p[0], gy - p[1], gz - p[2])); ax = r[0] * n[0] + r[1] * n[1] + r[2] * n[2]; rad = np.sqrt(np.maximum(r[0] ** 2 + r[1] ** 2 + r[2] ** 2 - ax ** 2, 0)); f_ne = np.where(np.abs(ax) < 120, smax(f_ne, RP - rad, 14.), f_ne).astype(np.float32)
J['pores'] = P; log('pores', P)
PITX = float(J.get('pitx', -1196.))                                                              # a coated pit will form here: within 90 nm the surface is laid flat and square to the cut
top = S['top'].copy(); xc = gx[:, 0, 0]; w_ = np.clip((np.abs(xc - PITX) - 78) / 150, 0, 1); w_ = w_ * w_ * (3 - 2 * w_); i_ = np.abs(xc - PITX) < 90; c_ = np.polyfit(xc[i_], (top[i_, KZ - 1] + top[i_, KZ]) / 2, 1); top = top * w_[:, None] + np.polyval(c_, xc)[:, None] * (1 - w_[:, None]); a_, b_ = np.gradient(top, axis=0), np.gradient(top, axis=1); cellf = ((top[:, None, :] - np.arange(NY)[None, :, None]) * h).astype(np.float32) / np.sqrt(1 + a_ ** 2 + b_ ** 2)[:, None, :]; J['pit'] = [PITX, float(Y0 + (np.polyval(c_, PITX) + .5) * h + 3.0), float(c_[0] * h)]
G = {'pm': cellf.astype(np.float32) + 3, 'ne': f_ne}
G['om'] = smax(F['om'] + 3, 34 - F['nmid'], 6.); G['im'] = smax(smax(F['im'] - 3, G['om'] + 17, 4.), 34 - F['nmid'] + 17, 4.)
keep = lambda f, others, gap, k=5.: __import__('functools').reduce(lambda a, b: smax(a, gap - b, k), others, f)
NEO = F['nmid'] - LUM                                                                              # > 0 on the cytoplasmic side of the outer nuclear membrane
G['body'] = keep(F['body'] + 3, [NEO, G['om'], -G['pm']], 12.); log('bodies')
V = np.array(J['ves']); V = V[(np.abs(V[:, 0]) < 2040) & (np.abs(V[:, 1]) < 1430)]; bil = lambda f, q: ndimage.map_coordinates(f, [(q[:, 0] - X0) / h - .5, (q[:, 1] - Y0) / h - .5, (q[:, 2] - ZC[0]) / h], order=1, mode='nearest')
r = np.clip(V[:, 3] - 3, 16, 32); room = np.minimum.reduce([bil(G['body'], V), bil(NEO, V), bil(G['om'], V), -bil(G['pm'], V)]) - 9; r = np.minimum(r, room); ok = r > 14; V, r = V[ok], r[ok]; o = np.argsort(-r); kk = []
for i in o:
    d = [np.linalg.norm(V[i, :3] - V[j, :3]) - r[j] for j in kk]; m = min(d, default=99) - 8
    if m > 15: r[i] = min(r[i], m); kk.append(i)
V = np.c_[V[kk, :3], r[kk]]; J['ves'] = V.round(1).tolist(); log('vesicles kept', len(V), 'radius of the bilayer', np.percentile(V[:, 3], [5, 50, 95]).round(1))
M0 = np.array(J['mt'][0]['p']); M0 = M0[np.argsort(-M0[:, 0])] if M0[0, 0] < M0[-1, 0] else M0; M0 = np.c_[np.stack([ndimage.gaussian_filter1d(M0[:, k], 9, mode='nearest') for k in range(2)], 1), np.full(len(M0), -15.5)]      # the long microtubule, laid into the plane of the cut
def dense(p, ds=2.): l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, l[-1], int(l[-1] / ds) + 1); return np.stack([np.interp(t, l, p[:, k]) for k in range(3)], 1)
Md = dense(M0); keepv = np.ones(len(V), bool)
for i in range(len(V)):                                                                          # vesicles that touched it in its true, deeper place step aside
    need = V[i, 3] + 3.2 + 12.7 + 3; c = V[i, :3].copy(); dd = np.linalg.norm(Md - c, axis=1)
    if dd.min() >= need: continue
    best = None
    for an in np.arange(0, 2 * np.pi, np.pi / 12):
        u = np.array([np.cos(an), np.sin(an), 0.])
        for t in np.arange(1., 60, 1.):
            q = c + u * t
            if np.linalg.norm(Md - q, axis=1).min() < need: continue
            j = keepv.copy(); j[i] = False
            if (np.linalg.norm(V[j, :3] - q, axis=1) > V[j, 3] + V[i, 3] + 8).all() and min(bil(G['body'], q[None])[0], bil(NEO, q[None])[0], bil(G['om'], q[None])[0], -bil(G['pm'], q[None])[0]) > V[i, 3] + 9 and (best is None or t < best[0]): best = (t, q)
            break
    print('vesicle', c.round(), 'moves', None if best is None else round(best[0], 1)); 
    if best is None: keepv[i] = False
    else: V[i, :3] = best[1]
V = V[keepv]; J['ves'] = V.round(1).tolist()
fv = np.full((NX, NY, NZ), 200., np.float32)
for x, y, z, r in V:
    i0, i1, j0, j1 = [int(np.clip(a, 0, b)) for a, b in (((x - r - 60 - X0) / h, NX), ((x + r + 60 - X0) / h, NX), ((y - r - 60 - Y0) / h, NY), ((y + r + 60 - Y0) / h, NY))]
    if i1 > i0 and j1 > j0: fv[i0:i1, j0:j1] = np.minimum(fv[i0:i1, j0:j1], np.sqrt((gx[i0:i1] - x) ** 2 + (gy[:, j0:j1] - y) ** 2 + (gz - z) ** 2) - r)
G['gol'] = keep(F['gol'] + 3, [NEO, G['om'], -G['pm'], G['body'], fv], 11., 4.); G['er'] = keep(F['er'] + 3, [NEO, G['om'], -G['pm'], G['body'], fv, G['gol']], 11., 5.); G['ves'] = fv; log('golgi, er')
for it in range(60):                                                                             # the microtubule keeps clear of every membrane
    g = np.zeros((len(M0), 2)); dm = np.full(len(M0), 99.)
    for f in (G['gol'], G['er'], G['body'], fv):
        d = bil(f, M0); dm = np.minimum(dm, d); w = np.clip(18.5 - d, 0, 3); gr = np.stack([bil(f, M0 + e) - bil(f, M0 - e) for e in (np.array([3., 0, 0]), np.array([0, 3., 0]))], 1); gr /= np.linalg.norm(gr, axis=1)[:, None] + 1e-6; g += gr * w[:, None]
    M0[:, :2] += ndimage.gaussian_filter1d(g, 5, axis=0, mode='nearest') * .8
log('microtubule clearance', dm.min().round(1)); J['mt0'] = M0.round(2).tolist()
def specks(f, n):
    l, k = ndimage.label(f < 0); c = np.bincount(l.ravel()); c[0] = 9e9; s = c < n; f[s[l]] = 6.; return f
G['gol'] = specks(G['gol'], 260); G['er'] = specks(G['er'], 420); G['ne'] = f_ne
np.savez('mem.npz', **{k: v.astype(np.float32) for k, v in G.items()}); json.dump(J, open('geo2.json', 'w')); log('saved')
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from skimage import measure
    fig = plt.figure(figsize=(20.1, 14)); ax = plt.axes([0, 0, 1, 1]); ax.imshow(em().T, origin='lower', cmap='gray', extent=[X0, X1, Y0, Y1], alpha=.8)
    for n, c in dict(pm='w', ne='#ffd27a', om='#ff80ff', im='#c06bff', body='#ff4030', gol='#ff9a20', er='#ffe9a0', ves='#f0f060').items():
        for q in measure.find_contours(G[n][:, :, KZ - 1:KZ + 1].mean(2), 0.): x, y = xy(q[:, 0], q[:, 1]); ax.plot(x, y, c=c, lw=2.6)
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.axis('off'); plt.savefig('look2.png', dpi=100)
except Exception as e: print('no picture:', e)
