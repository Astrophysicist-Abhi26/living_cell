# prep.py — turns the cell plan into render geometry: every lipid head, lipid tails at the cut edge, DNA/RNA/filaments as beads, floors, vesicles (all in nm)
import numpy as np, math, os, sys, time
from scipy.spatial import cKDTree
R = os.path.expanduser('~/living_cell'); G = os.environ.get('GEO') or f'{R}/data/geo'; SEAM = os.path.exists(f'{R}/data/film_skin.npz') and 'geo2' in G; os.makedirs(G, exist_ok=True); rg = np.random.default_rng(1); HT = 3.2; T0 = time.time()
def save(n, **k): np.savez(f'{G}/{n}.npz', **k); print(f'{time.time()-T0:6.1f}s {n}', {a: getattr(b, "shape", b) for a, b in k.items()}, flush=True)
M = np.load(f'{R}/data/film_mem.npz'); PV = dict(zip(M['profk'], M['profv'])); FL = np.load(f'{R}/data/film_floor.npz'); LAB, DI = FL['lab'], FL['dist']; X0, Y0, H = float(FL['x0']), float(FL['y0']), float(FL['h'])
def lab_at(P): i = np.clip(np.round((P[:, 0] - X0) / H).astype(int), 0, LAB.shape[0] - 1); j = np.clip(np.round((P[:, 1] - Y0) / H).astype(int), 0, LAB.shape[1] - 1); return LAB[i, j], DI[i, j]
def resample(p, ds): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(round(s[-1] / ds)) + 1); t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1), t
def prof(name, side, d):
    """offset across the membrane and its slope at depth d"""
    Do, bo, Di, bi = PV[name]; D, b = (Do, bo) if side > 0 else (Di, bi)
    if bo < -90:
        r = D; d = np.minimum(d, r * .99995); o = -(r - np.sqrt(r * r - d * d)); return side * HT + o, None
    a = 2.2 * np.minimum(d / D, 1); return side * HT + b * np.sin(a), b * 2.2 / D * np.cos(a)
def walls():
    o = 0; HD = []; V = []; F = []; RV = []; RF = []; RS = []; C = []; nv = nr = 0
    for n, pr, cl in zip(M['n'], M['prof'], M['closed']):
        p = M['p'][o:o + n].astype(float); o += n; Do, bo, Di, bi = PV[pr]
        # smooth normals along the outline
        q, u = resample(p, .81); t = np.gradient(q, axis=0); 
        if cl and len(q) > 20: k = 6; w = np.r_[t[-k - 1:-1], t, t[1:k + 1]]; ker = np.hanning(2 * k + 3)[1:-1]; ker /= ker.sum(); t = np.stack([np.convolve(w[:, j], ker, 'same') for j in range(2)], 1)[k:-k]
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; nn = np.c_[t[:, 1], -t[:, 0]]; m = len(q)
        for side, D in ((1, Do), (-1, Di)):
            if D <= 0: continue
            dmax = D * .97 if pr == 'mv' else min(D, 74.); 
            if pr == 'mv': ph = np.arange(.4, D * math.pi / 2, .80); ds = D * np.sin(ph / D)
            else: ds = np.arange(.42, dmax, .80)
            if SEAM and pr in ('pm', 'mv'): ds = ds[:3]                                       # below the first rows the seamless outer surface takes over
            K = len(ds); sft = (np.arange(K) % 2) * .5; U = (np.arange(m)[None] + sft[:, None] + rg.normal(0, .13, (K, m))); U = np.clip(U, 0, m - 1.001); i0 = U.astype(int); f = (U - i0)[..., None]; P = q[i0] * (1 - f) + q[i0 + 1] * f; N = nn[i0] * (1 - f) + nn[i0 + 1] * f; dd = ds[:, None] + rg.normal(0, .12, (K, m)); s, _ = prof(pr, side, np.abs(dd)); s = s - side * (.46 + rg.normal(0, .11, (K, m))); Q = P + N * s[..., None]; HD.append(np.stack([Q[..., 0], Q[..., 1], -np.abs(dd)], -1).reshape(-1, 3).astype(np.float32))
            if SEAM and pr in ('pm', 'mv'): continue
            # solid wall behind the heads
            qq, _ = resample(p, 2.4); tt = np.gradient(qq, axis=0)
            if cl: tt[0] = tt[-1] = (qq[1] - qq[-2]) / 2
            tt /= np.linalg.norm(tt, axis=1)[:, None] + 1e-9; n2 = np.c_[tt[:, 1], -tt[:, 0]]; dz = np.linspace(0, 1, 9) * D * (.985 if pr == 'mv' else 1); 
            if pr == 'mv': dz = D * np.sin(np.linspace(0, 1.57, 9))
            s, _ = prof(pr, side, dz); s = s - side * .95; mm = len(qq); W = np.stack([qq[None, :, 0] + n2[None, :, 0] * s[:, None], qq[None, :, 1] + n2[None, :, 1] * s[:, None], np.broadcast_to(-dz[:, None] - .8 * (dz[:, None] < .01), (9, mm))], -1).reshape(-1, 3); a = (np.arange(8)[:, None] * mm + np.arange(mm - 1)[None]).ravel(); f4 = np.c_[a, a + 1, a + 1 + mm, a + mm]; F.append((f4 if side < 0 else f4[:, ::-1]) + nv); V.append(W); nv += len(W)
        qq, _ = resample(p, 1.6); tt = np.gradient(qq, axis=0)
        if cl: tt[0] = tt[-1] = (qq[1] - qq[-2]) / 2
        tt /= np.linalg.norm(tt, axis=1)[:, None] + 1e-9; n2 = np.c_[tt[:, 1], -tt[:, 0]]; ss = np.array([-HT + .5, -.9, -.25, .25, .9, HT - .5]) if pr != 'ld' else np.array([-.2, .4, .9, 1.4, 2., HT - .5]); mm = len(qq); W = np.stack([qq[None] [0][None, :, 0] + n2[None, :, 0] * ss[:, None], qq[None, :, 1] + n2[None, :, 1] * ss[:, None], np.zeros((6, mm))], -1).reshape(-1, 3); a = (np.arange(5)[:, None] * mm + np.arange(mm - 1)[None]).ravel(); RF.append(np.c_[a, a + mm, a + mm + 1, a + 1] + nr); RV.append(W); RS.append(np.repeat(ss, mm)); nr += len(W); C.append(np.full(len(W), 0))
    o = 0; pm = []                                                                                        # plug under each microvillus: the plasma membrane goes on beneath it
    for n, pr in zip(M['n'], M['prof']):
        if pr == 'pm': pm.append(M['p'][o:o + n].astype(float))
        o += n
    for a_, b_ in zip(pm, pm[1:] + pm[:1]):
        p0, p1 = a_[-1], b_[0]; L_ = np.linalg.norm(p1 - p0)
        if not 20 < L_ < 150: continue
        t_ = (p1 - p0) / L_; n_ = np.array([t_[1], -t_[0]]); uu, dd_ = np.meshgrid(np.arange(0, L_, .81), np.arange(26, 108, .80), indexing='ij'); uu = uu + .4 * (np.arange(uu.shape[1]) % 2)[None] + rg.normal(0, .12, uu.shape)
        for sg_ in (() if SEAM else (1, -1)): q_ = p0 + t_ * uu[..., None] + n_ * sg_ * (HT - .46); HD.append(np.c_[q_.reshape(-1, 2), -dd_.ravel()].astype(np.float32)); w_ = np.array([[*(p0 + n_ * sg_ * (HT - .95)), -25], [*(p1 + n_ * sg_ * (HT - .95)), -25], [*(p1 + n_ * sg_ * (HT - .95)), -108], [*(p0 + n_ * sg_ * (HT - .95)), -108]]); V.append(w_); F.append(np.array([[0, 1, 2, 3]]) + nv); nv += 4
    save('heads', p=np.concatenate(HD)); save('walls', v=np.concatenate(V).astype(np.float32), f=np.concatenate(F).astype(np.int32)); save('rim', v=np.concatenate(RV).astype(np.float32), f=np.concatenate(RF).astype(np.int32), s=np.concatenate(RS).astype(np.float32))
def floors():
    from scipy.ndimage import binary_dilation
    ZF = -58.; lum = (LAB >= 5) & (LAB <= 18); inside = ~binary_dilation(LAB == 0, iterations=4)              # the floor stops inside the membrane
    d = np.maximum(DI - HT, 0); Rr = 18.; z = ZF + np.where(d < Rr, Rr - np.sqrt(np.maximum(Rr ** 2 - (Rr - d) ** 2, 0)), 0) * .55
    for nm, mask, zz in (('floor_lum', lum, z), ('floor_cyt', ((LAB == 1) | lum | (LAB == 19)) & inside, np.full(LAB.shape, -101.)), ('floor_nuc', (LAB == 3) | (LAB == 4), np.full(LAB.shape, -100.))):
        st = 1 if nm == 'floor_lum' else 4; m = mask[::st, ::st]; zz = zz[::st, ::st]; idx = -np.ones(m.shape, int); c = m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]; use = np.zeros(m.shape, bool)
        for a in (0, 1):
            for b in (0, 1): use[a:m.shape[0] - 1 + a, b:m.shape[1] - 1 + b] |= c
        idx[use] = np.arange(use.sum()); i, j = np.where(use); v = np.c_[X0 + i * H * st, Y0 + j * H * st, zz[use]]; i, j = np.where(c); f = np.c_[idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]]; save(nm, v=v.astype(np.float32), f=f.astype(np.int32), lab=LAB[::st, ::st][use])
    ex = np.argwhere(lum); lo = ex.min(0) * H + [X0, Y0]; hi = ex.max(0) * H + [X0, Y0]; out = []
    for x in np.arange(lo[0], hi[0], 200.):
        gx = np.arange(x, x + 200, .81); gy = np.arange(lo[1], hi[1], .80); A, B = np.meshgrid(gx, gy, indexing='ij'); A = A + .405 * (np.arange(len(gy)) % 2)[None]; P = np.c_[A.ravel(), B.ravel()] + rg.normal(0, .13, (A.size, 2)); l, dd = lab_at(P); k = (l >= 5) & (l <= 18); P = P[k]; dd = np.maximum(dd[k] - HT, 0); out.append(np.c_[P, ZF + np.where(dd < Rr, Rr - np.sqrt(np.maximum(Rr ** 2 - (Rr - dd) ** 2, 0)), 0) * .55 + .35 + rg.normal(0, .11, len(P))].astype(np.float32))
    save('heads_floor', p=np.concatenate(out))
def lid():
    """the outer face of the plasma membrane next to the cut, used (mirrored) for the upper half of the closed cell"""
    o = 0; HD, V, F, nv = [], [], [], 0
    for n, pr, cl in zip(M['n'], M['prof'], M['closed']):
        p = M['p'][o:o + n].astype(float); o += n
        if pr not in ('pm', 'mv'): continue
        q, u = resample(p, .81); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; nn = np.c_[t[:, 1], -t[:, 0]]; m = len(q); D = PV[pr][0]; ds = D * np.sin(np.arange(.4, D * math.pi / 2, .80) / D) if pr == 'mv' else np.arange(.42, 50, .80); K = len(ds); U = np.clip(np.arange(m)[None] + (np.arange(K) % 2)[:, None] * .5 + rg.normal(0, .13, (K, m)), 0, m - 1.001); i0 = U.astype(int); f = (U - i0)[..., None]; P = q[i0] * (1 - f) + q[i0 + 1] * f; N = nn[i0] * (1 - f) + nn[i0 + 1] * f; s, _ = prof(pr, 1, np.repeat(ds[:, None], m, 1)); Q = P + N * (s - .46)[..., None]; HD.append(np.stack([Q[..., 0], Q[..., 1], -np.repeat(ds[:, None], m, 1)], -1).reshape(-1, 3).astype(np.float32))
        qq, _ = resample(p, 2.4); tt = np.gradient(qq, axis=0); tt /= np.linalg.norm(tt, axis=1)[:, None] + 1e-9; n2 = np.c_[tt[:, 1], -tt[:, 0]]; dz = D * np.sin(np.linspace(0, 1.57, 9)) if pr == 'mv' else np.linspace(0, 52, 9); s, _ = prof(pr, 1, dz); s = s - .95; mm = len(qq); W = np.stack([qq[None, :, 0] + n2[None, :, 0] * s[:, None], qq[None, :, 1] + n2[None, :, 1] * s[:, None], np.broadcast_to(-dz[:, None], (9, mm))], -1).reshape(-1, 3); a = (np.arange(8)[:, None] * mm + np.arange(mm - 1)[None]).ravel(); F.append(np.c_[a, a + mm, a + 1 + mm, a + 1] + nv); V.append(W); nv += len(W)
    save('lid_heads', p=np.concatenate(HD)); save('lid', v=np.concatenate(V).astype(np.float32), f=np.concatenate(F).astype(np.int32))
def fib(n): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** .5) * i; return np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
def ball(r, h, wob, sd, c, lat=1.0):
    """lipid heads of a vesicle (outer and inner leaflet), solid shells and rim"""
    def W(P): t = np.arctan2(P[:, 1], P[:, 0]); w = 1 + wob * (np.sin(2 * t + sd) + .6 * np.sin(3 * t + sd * 2.3)); return P * np.c_[w, w, np.ones(len(w))] + c
    ri = r - 2 * HT; whole = h >= r; n = int(4 * math.pi * r * r * 1.54); u = fib(n) + rg.normal(0, .13 / r, (n, 3)); P = u * (r - .46 + rg.normal(0, .11, n))[:, None]; k = P[:, 2] < h + .1; H_ = [P[k]]
    if not whole: n = int(4 * math.pi * ri * ri * 1.54); u = fib(n) + rg.normal(0, .13 / ri, (n, 3)); P = u * (ri + .46 + rg.normal(0, .11, n))[:, None]; H_.append(P[P[:, 2] < h + .1])
    nt = 64; th = np.linspace(0, 2 * math.pi, nt + 1); V = []; F = []; nv = 0
    for rad, fl in ((r - .95, 1), (ri + .95, -1)):
        if fl < 0 and whole: continue
        p0 = 0 if whole else math.acos(np.clip((h - .8) / rad, -1, 1)); ph = np.linspace(math.pi, p0, 33); A, B = np.meshgrid(ph, th, indexing='ij'); v = np.c_[(rad * np.sin(A) * np.cos(B)).ravel(), (rad * np.sin(A) * np.sin(B)).ravel(), (rad * np.cos(A)).ravel()]; a = (np.arange(32)[:, None] * (nt + 1) + np.arange(nt)[None]).ravel(); f = np.c_[a, a + 1, a + nt + 2, a + nt + 1]; F.append((f if fl > 0 else f[:, ::-1]) + nv); V.append(v); nv += len(v)
    rim = None
    if not whole:
        a0, a1 = math.sqrt(max(r * r - h * h, 0)) - .5, math.sqrt(max(ri * ri - h * h, 0)) + .5; s = np.linspace(-1, 1, 6); rr = (a0 + a1) / 2 + s * (a0 - a1) / 2; A, B = np.meshgrid(rr, th, indexing='ij'); v = np.c_[(A * np.cos(B)).ravel(), (A * np.sin(B)).ravel(), np.full(A.size, h)]; a = (np.arange(5)[:, None] * (nt + 1) + np.arange(nt)[None]).ravel(); rim = (W(v), np.c_[a, a + nt + 1, a + nt + 2, a + 1], np.repeat(s * 2.7, nt + 1))
    return W(np.concatenate(H_)), W(np.concatenate(V)), np.concatenate(F), rim
def bowls():
    HD, V, F, RV, RF, RS = [], [], [], [], [], []; nv = nr = 0
    for i, b in enumerate(M['bowls']):
        h, v, f, rim = ball(b[3], b[4], b[12], (i * .618) % 1 * 6.28, b[:3]); HD.append(h); V.append(v); F.append(f + nv); nv += len(v)
        if rim: RV.append(rim[0]); RF.append(rim[1] + nr); RS.append(rim[2]); nr += len(rim[0])
    save('bowl_heads', p=np.concatenate(HD).astype(np.float32)); save('bowl', v=np.concatenate(V).astype(np.float32), f=np.concatenate(F).astype(np.int32)); save('bowl_rim', v=np.concatenate(RV).astype(np.float32), f=np.concatenate(RF).astype(np.int32), s=np.concatenate(RS).astype(np.float32))
    for r in (22, 25, 28): h, v, f, _ = ball(r, 99, 0, 0, np.zeros(3)); save(f'ves{r}', p=h.astype(np.float32), v=v.astype(np.float32), f=f.astype(np.int32))
def lin(h): h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def frames(p):
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; a = np.where(np.abs(t[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); n = np.empty_like(t); v = np.cross(t[0], a[0]); n[0] = v / np.linalg.norm(v)
    for i in range(1, len(t)): v = n[i - 1] - (n[i - 1] @ t[i]) * t[i]; n[i] = v / (np.linalg.norm(v) + 1e-9)
    return t, n, np.cross(t, n)
def tubes():
    T = np.load(f'{R}/data/film_tubes.npz'); pal = np.array([lin(h) for h in np.load(f'{R}/data/film_scene.npz')['pal']]); o = 0; P, Rr, C, K = [], [], [], []; CV, CF, CS, CC = [], [], [], []; nv = 0; LK = []; WA = []; cat_ = 0; st = 0
    def amp(): WA.append(np.full(sum(len(x) for x in P[len(WA):]), 0)) if False else [WA.append(np.full(len(x), .05 if cat_ in (4, 15) else 1.1 if st in (3, 4) else .5, np.float32)) for x in P[len(WA):]]
    for n in T['n']:
        amp(); s = slice(o, o + n); o += n; cat_ = int(T['cs'][o - n]) & 15; A, B = T['A'][s].astype(float), T['B'][s].astype(float); st = int(T['cs'][s][0]) >> 4; ra = T['ra'][s]; kd = T['kd'][s][0]
        chain = n == 1 or np.allclose(B[:-1], A[1:], atol=.02)
        if not chain: LK.append((A, B, T['c'][s])); continue
        p = np.vstack([A, B[-1:]]); rad = np.r_[ra, T['rb'][s][-1:]]; cc = np.r_[T['c'][s], T['c'][s][-1:]]; L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        if L < 1: continue
        if st == 6:                                                                                      # collagen: 67-nm banding
            q, u = resample(np.c_[p, rad], 2.2); r = q[:, 3]; q = q[:, :3]; t, a, b = frames(q); nt = 56; th = np.linspace(0, 2 * math.pi, nt + 1); ph = (u % 67.) / 67.; band = 1 + .030 * np.clip(np.sin((ph - .27) * 2 * math.pi) * 3, -1, 1); tw = u * .012; rr = (r * band)[:, None] * (1 + .012 * np.sin(th[None] * 14 + tw[:, None] * 9) + .012 * np.sin(th[None] * 23 - tw[:, None] * 5)); v = q[:, None] + a[:, None] * (rr * np.cos(th[None] + tw[:, None]))[..., None] + b[:, None] * (rr * np.sin(th[None] + tw[:, None]))[..., None]; m = len(q); k = (np.arange(m - 1)[:, None] * (nt + 1) + np.arange(nt)[None]).ravel(); CF.append(np.c_[k, k + 1, k + nt + 2, k + nt + 1] + nv); CV.append(v.reshape(-1, 3)); CS.append(np.repeat(ph, nt + 1)); CC.append(np.repeat(pal[cc[:1]], m * (nt + 1), 0)); nv += m * (nt + 1); continue
        if st == 1: P_, R_ = dna(p); P.append(P_); Rr.append(R_); C.append(shade(np.repeat(pal[cc[:1]], len(P_), 0))); continue
        q, u = resample(np.c_[p, rad, np.arange(len(p))], .36); r = q[:, 3]; ci = cc[np.clip(np.round(q[:, 4]).astype(int), 0, len(cc) - 1)]; q = q[:, :3]; t, a, b = frames(q); m = len(q); rm = r.mean()
        if st in (3, 4) or rm < .95:                                                                     # disordered chain: backbone bead plus side chain per residue
            th = np.arange(m) * 1.75 + rg.normal(0, .5, m); off = a * np.cos(th)[:, None] + b * np.sin(th)[:, None]; w = np.minimum(r, .8)[:, None]; P.append(q + off * .16); Rr.append(np.full(m, .27)); C.append(shade(pal[ci])); sc = rg.random(m) < .85; P.append((q + off * (.16 + w * rg.uniform(.35, .85, (m, 1))))[sc]); Rr.append(rg.uniform(.21, .33, sc.sum())); C.append(shade(pal[ci][sc]))
        elif rm > 3:                                                                                     # intermediate filament: eight tetramers of coiled coils wound together
            for k in range(8):
                f = k / 8 * 2 * math.pi + u / 150 * 2 * math.pi; c0 = q + (a * np.cos(f)[:, None] + b * np.sin(f)[:, None]) * (r - 1.55)[:, None]
                for j in range(4): g = j / 4 * 2 * math.pi - u / 14 * 2 * math.pi + k; e = c0 + (a * np.cos(g)[:, None] + b * np.sin(g)[:, None]) * .82; n_ = len(e); P.append(e + rg.normal(0, .13, e.shape)); Rr.append(rg.uniform(.34, .56, n_)); C.append(shade(pal[ci]))
        elif st == 2:                                                                                    # coiled coil: two alpha helices, wound left-handed, with side chains
            for k in range(2): f = k * math.pi - u / 14.5 * 2 * math.pi; c0 = q + (a * np.cos(f)[:, None] + b * np.sin(f)[:, None]) * np.minimum(r * .52, .62)[:, None]; g = np.arange(m) * (.36 / .15) * math.radians(100) + rg.normal(0, .3, m); d = a * np.cos(g)[:, None] + b * np.sin(g)[:, None]; P.append(c0); Rr.append(np.full(m, .40)); C.append(shade(pal[ci])); P.append(c0 + d * rg.uniform(.35, .62, (m, 1))); Rr.append(rg.uniform(.22, .32, m)); C.append(shade(pal[ci]))
        else:                                                                                            # RNA and other beaded strands: a skin of small beads around the core
            dens = 2 * math.pi * r * .36 / .30; cnt = np.maximum(2, np.round(dens)).astype(int); i = np.repeat(np.arange(m), cnt); th = rg.uniform(0, 2 * math.pi, len(i)); x = rg.uniform(-.2, .2, len(i)); bump = 1 + .16 * np.sin(u[i] * 1.9 + 2.2 * np.sin(th + u[i] * .4)); P.append(q[i] + t[i] * x[:, None] + (a[i] * np.cos(th)[:, None] + b[i] * np.sin(th)[:, None]) * (r[i] * bump * rg.uniform(.72, .98, len(i)))[:, None]); Rr.append(rg.uniform(.28, .46, len(i))); C.append(shade(pal[ci[i]])); P.append(q); Rr.append(r * .72); C.append(shade(pal[ci]))
    amp(); st, cat_ = 1, 3
    for A, B, c in LK:                                                                                   # linker DNA between nucleosomes: straight pieces, whole base pairs
        d = B - A; L = np.linalg.norm(d, axis=1); k = (L > .8) & (L < 14); A, d, L, c = A[k], d[k], L[k], c[k]; nb = np.maximum(2, (L / .34).astype(int)); i = np.repeat(np.arange(len(A)), nb); j = np.arange(len(i)) - np.repeat(np.cumsum(nb) - nb, nb); t = d / L[:, None]; q = A[i] + t[i] * ((j + .5) / nb[i] * L[i])[:, None]; h = np.where(np.abs(t[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); a = np.cross(t, h); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a); P_, R_ = bp(q, a[i], b[i], j * math.radians(34.3) + i * 1.7); P.append(P_); Rr.append(R_); C.append(shade(np.tile(pal[c[i]], (7, 1))))
    amp(); assert len(WA) == len(P); save('beads', w=np.concatenate(WA), p=np.concatenate(P).astype(np.float32), r=np.concatenate(Rr).astype(np.float32), c=np.concatenate(C).astype(np.float16)); save('coll', v=np.concatenate(CV or [np.zeros((0, 3))]).astype(np.float32), f=np.concatenate(CF or [np.zeros((0, 4))]).astype(np.int32), s=np.concatenate(CS or [np.zeros(0)]).astype(np.float32), c=np.concatenate(CC or [np.zeros((0, 3))]).astype(np.float32))
def shade(c): return np.clip(c * rg.uniform(.80, 1.14, (len(c), 1)), 0, 1)
def bp(q, a, b, ph):
    """seven beads per base pair: phosphates and sugars on two strands, bases across the axis"""
    P, Rr = [], []; e = lambda x, r: q + (a * np.cos(ph + x)[:, None] + b * np.sin(ph + x)[:, None]) * r
    for x, r, s in ((0, .92, .235), (2.45, .92, .235), (.18, .66, .24), (2.27, .66, .24), (.45, .34, .27), (1.95, .34, .27), (1.2, .05, .27)): P.append(e(x, r)); Rr.append(np.full(len(q), s))
    return np.concatenate(P), np.concatenate(Rr)
def dna(p): q, u = resample(p, .34); t, a, b = frames(q); return bp(q, a, b, np.arange(len(q)) * math.radians(34.3))
def body():
    B = np.load(f'{R}/data/film_body.npz'); v, f, n = B['v'].astype(float), B['f'], B['n'].astype(float); ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; cum = np.cumsum(ar); N = int(cum[-1] * 1.25); out = []
    for k in range(0, N, 2000000): m = min(2000000, N - k); i = np.searchsorted(cum, rg.random(m) * cum[-1]); u = rg.random((m, 2)); fl = u.sum(1) > 1; u[fl] = 1 - u[fl]; w = np.c_[1 - u.sum(1), u]; nn = (n[f[i]] * w[..., None]).sum(1); out.append(((v[f[i]] * w[..., None]).sum(1) + nn * (.30 + rg.normal(0, .12, m))[:, None]).astype(np.float32))
    save('body_heads', p=np.concatenate(out)); save('body', v=B['v'], f=B['f'])
def skin():
    """the plasma membrane in one piece (film_skin.npz): outer face of the whole cell, inner face as deep as the slice is open; lipid heads evenly spread wherever a camera comes close"""
    B = np.load(f'{R}/data/film_skin.npz'); nf, no = len(B['f']), len(B['v']); v = np.r_[B['v'], B['vi']].astype(float); n = np.r_[B['n'], -B['ni']].astype(float); f = np.r_[B['f'], B['fi'][:, ::-1] + no]
    ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; c = v[f].mean(1); inner = np.arange(len(f)) >= nf; near = ~inner & ((c[:, 2] > -160) | ((c[:, 0] > 1000) & (np.abs(c[:, 1]) < 750) & (c[:, 2] > -560)))
    def sample(k, dens):
        cum = np.cumsum(ar[k]); N = int(cum[-1] * dens); i = np.where(k)[0][np.searchsorted(cum, rg.random(N) * cum[-1])]; u = rg.random((N, 2)); fl = u.sum(1) > 1; u[fl] = 1 - u[fl]; w = np.c_[1 - u.sum(1), u]; nn = (n[f[i]] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; return (v[f[i]] * w[..., None]).sum(1).astype(np.float32), nn.astype(np.float32)
    def spread(P, N_, its=9, r0=.93):
        for it in range(its):
            d, i = cKDTree(P).query(P, k=7, distance_upper_bound=r0, workers=20); D_ = np.zeros_like(P)
            for j in range(1, 7): ok = d[:, j] < r0; q = P[ok] - P[i[ok, j]]; D_[ok] += q / (d[ok, j, None].astype(np.float32) + 1e-4) * (r0 - d[ok, j, None].astype(np.float32))
            D_ -= (D_ * N_).sum(1)[:, None] * N_; P += np.clip(D_ * .42, -.35, .35)
        return P
    lift = lambda P, N_, sd: P + N_ * (.49 + rg.normal(0, sd, len(P)).astype(np.float32))[:, None]
    P, N_ = sample(near, 1.54); print('near heads', len(P), flush=True); P = lift(spread(P, N_), N_, .10); P = P[P[:, 2] < -2.45]; up = rg.random(len(P)) < np.clip(1 + (P[:, 2] + 8) / 60, 0, 1); Q, N_ = sample(~near & ~inner, 1.3); out = [P[~up], lift(Q, N_, .12)]
    I, N_ = sample(inner, 1.54); print('inner heads', len(I), flush=True); I = lift(spread(I, N_), N_, .10); I = I[(I[:, 2] < -2.45) & (I[:, 2] > -109)]
    save('body_heads', p=np.concatenate(out)); save('body_top', p=np.concatenate([P[up], I])); save('body', v=v.astype(np.float32), f=f.astype(np.int32))
def droplet():                                                                                           # neutral fat inside the lipid droplet
    i, j = np.where(LAB == 19); c = np.array([X0 + i.mean() * H, Y0 + j.mean() * H]); r = math.sqrt(len(i) * H * H / math.pi) - 1.5; n = int(math.pi * r * r * 5.2); t = rg.uniform(0, 2 * math.pi, n); rr = r * np.sqrt(rg.random(n)); save('droplet', p=np.c_[c[0] + rr * np.cos(t), c[1] + rr * np.sin(t), -rg.random(n) * 1.5].astype(np.float32), r=rg.uniform(.30, .52, n).astype(np.float32), c0=np.r_[c, r])
if __name__ == '__main__':
    for fn in (sys.argv[1:] or ['walls', 'lid', 'floors', 'bowls', 'tubes', 'body', 'droplet']): globals()[fn]()
