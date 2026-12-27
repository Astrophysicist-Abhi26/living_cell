# scene_out.py — quantise, sort into tiles and write scene.bin / scene.json (runs inside scene3.py)
import gzip
TILE = 230.0
def tiles(P):
    k = np.floor((P[:, 0] - X0) / TILE).astype(int) * 64 + np.floor((P[:, 1] - Y0) / TILE).astype(int); return k
sid, P, Q, C, CA, KD_, S = [np.concatenate([a[i] for a in IN]) for i in range(7)]
np.savez_compressed('film_scene.npz', sid=sid, P=P.astype(np.float32), Q=Q.astype(np.float32), C=C, CA=CA, KD=KD_, S=S.astype(np.float32), keys=np.array([m['k'] for m in LIB]), rad=np.array([m['r'] for m in LIB], np.float32), pal=np.array(PAL), kinds=np.array(KINDS))
np.savez_compressed('film_tubes.npz', n=np.array([len(a[0]) for a in TB]), A=np.concatenate([a[0] for a in TB]).astype(np.float32), B=np.concatenate([a[1] for a in TB]).astype(np.float32), ra=np.concatenate([a[2] for a in TB]).astype(np.float32), rb=np.concatenate([a[3] for a in TB]).astype(np.float32), c=np.concatenate([a[4] for a in TB]), cs=np.concatenate([a[5] for a in TB]), kd=np.concatenate([a[8] for a in TB]))
np.savez_compressed('film_mem.npz', n=np.array([len(c['p']) for c in CT]), p=np.concatenate([c['p'] for c in CT]).astype(np.float32), prof=np.array([c['prof'] for c in CT]), closed=np.array([c['closed'] for c in CT]), col=np.array([c['c'] for c in CT]), bowls=np.array(BW, float), profk=np.array(list(PROF)), profv=np.array(list(PROF.values()), float))
ok = np.abs(P).max(1) < 2030; sid, P, Q, C, CA, KD_, S = [a[ok] for a in (sid, P, Q, C, CA, KD_, S)]; k = tiles(P); o = np.lexsort((-P[:, 2], sid, k)); sid, P, Q, C, CA, KD_, S, k = [a[o] for a in (sid, P, Q, C, CA, KD_, S, k)]; assert np.abs(P).max() * SC < 32767, np.abs(P).max()
u, st, ct = np.unique(k, return_index=True, return_counts=True); rad = np.array([m['r'] for m in LIB])[sid] * S; mt = []
for a, n in zip(st, ct): b = P[a:a + n]; c = (b.min(0) + b.max(0)) / 2; mt.append([int(a), int(n), *c.round(1).tolist(), round(float((np.linalg.norm(b - c, axis=1) + rad[a:a + n]).max() + 3), 1)])
B = {}; B['mP'] = np.round(P * SC).astype(np.int16); B['mS'] = np.round(S * 200).clip(1, 255).astype(np.uint8); Q = np.where(Q[:, 3:] < 0, -Q, Q); B['mQ'] = np.round(Q * 127).astype(np.int8); B['mI'] = np.stack([sid, C, CA, KD_], 1).astype(np.uint8)
A_, B_, ra, rb, c1, cs, arc, c2, tk = [np.concatenate([a[i] for a in TB]) for i in range(9)]; ok = (np.abs(A_).max(1) < 2030) & (np.abs(B_).max(1) < 2030); A_, B_, ra, rb, c1, cs, arc, c2, tk = [a[ok] for a in (A_, B_, ra, rb, c1, cs, arc, c2, tk)]; k = tiles(A_); o = np.lexsort((tk, k)); A_, B_, ra, rb, c1, cs, arc, c2, tk, k = [a[o] for a in (A_, B_, ra, rb, c1, cs, arc, c2, tk, k)]; u, st, ct = np.unique(k, return_index=True, return_counts=True); tt = []
for a, n in zip(st, ct): b = np.r_[A_[a:a + n], B_[a:a + n]]; c = (b.min(0) + b.max(0)) / 2; tt.append([int(a), int(n), *c.round(1).tolist(), round(float(np.linalg.norm(b - c, axis=1).max() + 6), 1)])
B['tA'] = np.round(A_ * SC).astype(np.int16); B['tD'] = np.round((B_ - A_) * SC).astype(np.int16); B['tR'] = np.round(np.c_[ra, rb] * 25).clip(1, 255).astype(np.uint8); B['tI'] = np.stack([c1, cs, arc, c2], 1).astype(np.uint8); B['tK'] = tk.astype(np.uint8)
_k = np.load('skin_live.npz'); B['bV'] = np.round(_k['lv'] * SC).astype(np.int16); B['bN'] = np.round(np.c_[_k['ln'], _k['lao']] * 127).astype(np.int8); B['bF'] = _k['lf'].astype(np.uint32); B['kV'] = np.round(_k['v'] * SC).astype(np.int16); B['kN'] = np.round(np.c_[_k['n'], _k['ao']] * 127).astype(np.int8); B['kF'] = _k['f'].astype(np.uint32); B['jV'] = np.round(_k['iv'] * SC).astype(np.int16); B['jN'] = np.round(np.c_[_k['in_'], np.ones(len(_k['in_']))] * 127).astype(np.int8); B['jF'] = _k['if_'].astype(np.uint32)                       # the outer surface next to the cut (skin.py)
pts = np.concatenate([c['p'] for c in CT]); B['cP'] = np.round(pts * SC).astype(np.int16); ch = [[len(c['p']), c['prof'], int(c['closed']), c['c'], c['cat'], c['kd']] for c in CT]
# floors: which compartment lies under each point, and the distance to its nearest membrane
F = np.zeros(SH, np.uint8); F[PM0 < 4] = 1; F[(NUC < 0)] = 3; g = np.zeros(SH, bool); g[near] = nuo_d(np.c_[GX[near], GY[near]]) < 0; F[g] = 4; F[(ER < 9) & (NEout > -2)] = 5; F[(NEout > -2) & (NEout < 13) & (ER > 1)] = 1; F[(NUC > -2) & (NEout < 2) & (ER < 3)] = 6
for m in MI: F[m['om'] < 2] = 7; F[m['im'] < 0] = 8
for i, gg in enumerate(D['G']):
    lv = np.round(np.linspace(0, 5, len(gg['f']))).astype(int); stack = np.stack(gg['f']); k = stack.argmin(0); m = (GOL < 1.5) & (stack.min(0) < 25); F[m] = 9 + lv[k[m]]
F[(GOL < 1.5) & (F < 9)] = 14
for i, (k_, lab) in enumerate([('mvb', 15), ('lyso1', 16), ('lyso2', 16), ('perox1', 17), ('perox2', 17), ('endo', 18), ('ld', 19)]): F[OG[k_][0] < (6 if lab != 19 else 0.2)] = lab
dist = np.minimum.reduce([np.abs(PM), np.abs(NB), np.abs(ER), np.abs(GOL), np.abs(OMF)] + [np.abs(m['im']) for m in MI] + [np.abs(f) for f, _ in OG.values()]); B['fL'] = F[::2, ::2]; B['fD'] = np.clip(dist[::2, ::2] * 4, 0, 255).astype(np.uint8)
def planes(a): a = np.ascontiguousarray(a); return a.reshape(-1).view(np.uint8).reshape(-1, a.dtype.itemsize).T.copy()
blob = []; man = {}; o_ = 0
for name, a in B.items():
    if name in ('fL', 'fD'): raw = a.astype(np.uint8).ravel() if name == 'fL' else np.diff(a.astype(np.int16), axis=1, prepend=0).astype(np.uint8).ravel()
    else:
        d = a if a.ndim == 2 else a[:, None]
        if name in ('bF', 'kF', 'jF'): d = np.diff(d.astype(np.int64).ravel(), prepend=0)[:, None]; d = ((d << 1) ^ (d >> 63)).astype(np.uint32)
        if name in ('mP', 'cP', 'tA', 'bV', 'kV', 'jV'): d = np.diff(d.astype(np.int32), axis=0, prepend=0).astype(np.int16); d = ((d << 1) ^ (d >> 15)).astype(np.uint16)      # delta + zig-zag
        if name == 'tD': d = ((d << 1) ^ (d >> 15)).astype(np.uint16)
        raw = np.concatenate([planes(d[:, k]).ravel() for k in range(d.shape[1])])
    man[name] = [str(a.dtype), list(a.shape), o_]; blob.append(raw.tobytes()); o_ += len(raw)
raw = b''.join(blob); meta = dict(man=man, pal=PAL, kinds=KINDS, mt=mt, tt=tt, ch=ch, bowls=[[round(float(x), 3) if isinstance(x, (float, np.floating)) else int(x) for x in b] for b in BW], floor=dict(x0=X0, y0=Y0, h=H * 2, nx=B['fL'].shape[0], ny=B['fL'].shape[1]), prof=PROF, live=LIVE, nc=NC.tolist(), rn=RN, dne=DNE, cen=CEN.tolist(), dau=[D['DAU'][0].tolist(), D['DAU'][1], D['DAU'][2]])
np.savez_compressed('film_floor.npz', lab=F, x0=X0, y0=Y0, h=H, dist=np.clip(dist, 0, 200).astype(np.float32)); json.dump(meta, open('scene.json', 'w'), separators=(',', ':')); open('scene.bin', 'wb').write(raw); cnt = np.bincount(sid, minlength=len(LIB)); log('molecules', len(P), 'tubes', len(A_), 'tiles', len(mt), len(tt), 'colours', len(PAL), 'kinds', len(KINDS), 'raw MB', len(raw) / 1e6, 'gz MB', len(gzip.compress(raw, 9)) / 1e6, 'json kB', len(json.dumps(meta)) // 1000); print({LIB[i]['k']: int(cnt[i]) for i in np.argsort(-cnt)[:40]})
