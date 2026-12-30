# packlib.py — compact encoding of the molecular meshes (first-use vertex order, high-water index coding, byte planes)
import numpy as np, pickle, glob, os, json
def morton(c):
    q = np.clip(((c - c.min(0)) / (np.ptp(c, 0).max() + 1e-9) * 1023), 0, 1023).astype(np.int64); r = np.zeros(len(q), np.int64)
    for b in range(10):
        for a in range(3): r |= ((q[:, a] >> b) & 1) << (3 * b + a)
    return r
def planes(a):          # split little-endian integers into byte planes
    a = np.ascontiguousarray(a); return np.frombuffer(a.tobytes(), np.uint8).reshape(-1, a.dtype.itemsize).T.copy().ravel()
def encode_mesh(v, f, cols, scale):
    f = f[np.argsort(morton(v[f].mean(1)))]; fl = f.ravel(); u, first = np.unique(fl, return_index=True); order = u[np.argsort(first)]; mp = np.empty(len(v), int); mp[order] = np.arange(len(order)); idx = mp[fl]
    hw = np.maximum.accumulate(np.r_[-1, idx])[:-1]; code = (hw + 1 - idx).astype(np.uint16); P = np.round(v[order] / scale).astype(np.int32); D = np.diff(P, axis=0, prepend=0).astype(np.int16); Z = ((D << 1) ^ (D >> 15)).astype(np.uint16)
    return len(order), len(f), [planes(code)] + [planes(Z[:, k]) for k in range(3)] + [c[order] for c in cols]
import fast_simplification as fs
def lod1(m):
    v, f = fs.simplify(m['v'].astype(np.float32), m['f'].astype(np.int32), target_reduction=.70, agg=5); from scipy.spatial import cKDTree; _, i = cKDTree(m['v']).query(v); return dict(v=np.asarray(v, float), f=np.asarray(f, int), g=m['g'][i], ao=m['ao'][i])
def pack(keys=None, d='lib'):
    out = []; blobs = []
    for k in (keys or sorted(os.path.basename(p)[:-4] for p in glob.glob(d + '/*.pkl'))):
        L = pickle.load(open(f'{d}/{k}.pkl', 'rb')); m = L['lods'][0]; R = L['info']['radius']; scale = R / 2600
        g = m['g']; ao = (np.clip(np.round(m['ao'] * 31), 0, 31) * 4).astype(np.uint8); nv, nf, bl = encode_mesh(m['v'], m['f'], [g, ao], scale)
        if nf <= 2600:
            out.append(dict(k=k, nv=nv, nf=nf, nv1=0, nf1=nf, s=scale, r=round(R, 3), pal=[[round(x, 3) for x in p] for p in L['pal']], mono=L['info'].get('mono', 0), src=L['info'].get('src', ''))); blobs += [b.astype(np.uint8).tobytes() for b in bl]; continue
        L1 = lod1(m); ao1 = (np.clip(np.round(L1['ao'] * 31), 0, 31) * 4).astype(np.uint8); nv1, nf1, bl1 = encode_mesh(L1['v'], L1['f'], [L1['g'], ao1], scale)
        out.append(dict(k=k, nv=nv, nf=nf, nv1=nv1, nf1=nf1, s=scale, r=round(R, 3), pal=[[round(x, 3) for x in p] for p in L['pal']], mono=L['info'].get('mono', 0), src=L['info'].get('src', ''))); blobs += [b.astype(np.uint8).tobytes() for b in bl + bl1]
    return out, b''.join(blobs)
if __name__ == '__main__':
    import gzip
    m, b = pack(); json.dump(m, open('lib.json', 'w')); open('lib.bin', 'wb').write(b); print(len(m), 'species', sum(x['nf'] for x in m), 'tris', len(b) / 1e6, 'MB raw', len(gzip.compress(b, 9)) / 1e6, 'MB gz')
