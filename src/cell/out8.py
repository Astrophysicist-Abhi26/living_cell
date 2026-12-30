# out8.py — the fixed scene in the page's packed format (used by the live model and by the recorder of the film)
import numpy as np, json, sys, os; import hslab as HS
SC = 16.0; TILE = 230.0; X0, Y0 = HS.X0, HS.Y0
def zz(d, delta=True): d = np.asarray(d); d = np.diff(d.astype(np.int32), axis=0, prepend=0).astype(np.int16) if delta else d.astype(np.int16); return ((d << 1) ^ (d >> 15)).astype(np.uint16)
def planes(a): a = np.ascontiguousarray(a); return a.reshape(-1).view(np.uint8).reshape(-1, a.dtype.itemsize).T.copy()
def tiles(P): return np.floor((P[:, 0] - X0) / TILE).astype(int) * 64 + np.floor((P[:, 1] - Y0) / TILE).astype(int)
def write(out, mol, tub, ch, cp, bowls, live, pal, kinds, extra=None, floor=None):
    """mol: sid, P, Q, C, CA, KD, S;  tub: A, B, ra, rb, c, cs, arc, c2, kd"""
    sid, P, Q, C, CA, KD, S = mol; ok = np.abs(P).max(1) < 2040; sid, P, Q, C, CA, KD, S = [a[ok] for a in mol]; assert sid.max() < 256; k = tiles(P); o = np.lexsort((-P[:, 2], sid, k)); sid, P, Q, C, CA, KD, S, k = [a[o] for a in (sid, P, Q, C, CA, KD, S, k)]
    B = {}; B['mP'] = np.round(P * SC).astype(np.int16); B['mS'] = np.round(S * 200).clip(1, 255).astype(np.uint8); Q = np.where(Q[:, 3:] < 0, -Q, Q); B['mQ'] = np.round(Q * 127).astype(np.int8); B['mI'] = np.stack([sid, C, CA, KD], 1).astype(np.uint8); mt, tt = [], []; rad = RAD[sid] * S
    for a, n in zip(*[q.tolist() for q in np.unique(k, return_index=True, return_counts=True)[1:]]): b = P[a:a + n]; c = (b.min(0) + b.max(0)) / 2; mt.append([a, n, *[round(float(x), 1) for x in c], round(float((np.linalg.norm(b - c, axis=1) + rad[a:a + n]).max() + 3), 1)])
    A, B_, ra, rb, c1, cs, arc, c2, tk = tub; ok = (np.abs(A).max(1) < 2040) & (np.abs(B_).max(1) < 2040); A, B_, ra, rb, c1, cs, arc, c2, tk = [a[ok] for a in tub]; k = tiles(A); o = np.lexsort((tk, k)); A, B_, ra, rb, c1, cs, arc, c2, tk, k = [a[o] for a in (A, B_, ra, rb, c1, cs, arc, c2, tk, k)]
    for a, n in zip(*[q.tolist() for q in np.unique(k, return_index=True, return_counts=True)[1:]]): b = np.r_[A[a:a + n], B_[a:a + n]]; c = (b.min(0) + b.max(0)) / 2; tt.append([a, n, *[round(float(x), 1) for x in c], round(float(np.linalg.norm(b - c, axis=1).max() + 6), 1)])
    B['tA'] = np.round(A * SC).astype(np.int16); B['tD'] = np.round((B_ - A) * SC).astype(np.int16); B['tR'] = np.round(np.c_[ra, rb] * 25).clip(1, 255).astype(np.uint8); B['tI'] = np.stack([c1, cs, arc, c2], 1).astype(np.uint8); B['tK'] = tk.astype(np.uint8); B['cP'] = np.round(cp * SC).astype(np.int16)
    for n in ('b', 'k', 'j'):
        q = (extra or {}).get(n); v, nn, f = q if q is not None else (np.zeros((0, 3)), np.zeros((0, 4)), np.zeros((0, 3), int)); B[n + 'V'] = np.round(v * SC).astype(np.int16); B[n + 'N'] = np.round(nn * 127).astype(np.int8); B[n + 'F'] = f.astype(np.uint32)
    F, D = floor if floor is not None else (np.zeros((4, 4), np.uint8), np.zeros((4, 4), np.uint8)); B['fL'], B['fD'] = F, D; blob, man, o_ = [], {}, 0
    for name, a in B.items():
        if name in ('fL', 'fD'): raw = a.ravel() if name == 'fL' else np.diff(a.astype(np.int16), axis=1, prepend=0).astype(np.uint8).ravel()
        else:
            d = a if a.ndim == 2 else a[:, None]
            if name in ('bF', 'kF', 'jF'): d = np.diff(d.astype(np.int64).ravel(), prepend=0)[:, None]; d = ((d << 1) ^ (d >> 63)).astype(np.uint32)
            if name in ('mP', 'cP', 'tA', 'bV', 'kV', 'jV'): d = zz(d)
            if name == 'tD': d = zz(d, False)
            raw = np.concatenate([planes(d[:, j]).ravel() for j in range(d.shape[1])]) if len(d) else np.zeros(0, np.uint8)
        man[name] = [str(a.dtype), list(a.shape), o_]; blob.append(raw.tobytes()); o_ += len(raw)
    raw = b''.join(blob); meta = dict(man=man, pal=pal, kinds=kinds, mt=mt, tt=tt, ch=ch, bowls=[[round(float(x), 3) for x in b] for b in bowls], live=live, floor=dict(x0=X0, y0=Y0, h=8.0, nx=F.shape[0], ny=F.shape[1])); json.dump(meta, open(out + '/scene.json', 'w'), separators=(',', ':')); open(out + '/scene.bin', 'wb').write(raw); return len(P), len(A), len(raw)
LIB = json.load(open('lib8.json')); RAD = np.array([m['r'] for m in LIB])
if __name__ == '__main__':
    S = np.load('film_scene.npz'); T = np.load('film_tubes.npz'); M = np.load('film_mem.npz'); live = json.load(open('live8.json')); os.makedirs('rec/film/clips', exist_ok=True); mol = [S[k] for k in ('sid', 'P', 'Q', 'C', 'CA', 'KD', 'S')]; tub = [T[k] for k in ('A', 'B', 'ra', 'rb', 'c', 'cs', 'arc', 'c2', 'kd')]; ch = [[int(n), 'x', int(c), int(q), 12, int(k)] for n, c, q, k in zip(M['n'], M['closed'], M['col'], M['kd'])]
    print(write('rec', mol, tub, ch, M['p'], M['bowls'], live, [str(p) for p in S['pal']], [str(k) for k in S['kinds']])); json.dump([dict(m) for m in LIB], open('rec/lib.json', 'w'))
