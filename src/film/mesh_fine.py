# mesh_fine.py — close-up surfaces: every atom at its own radius, softened just enough to read as a skin (used where a molecule fills many pixels)
import sys, os; sys.path.insert(0, os.path.expanduser('~/living_cell')); sys.path.insert(0, os.path.expanduser('~/living_cell/py'))
from mesh import *
OUT = os.environ.get('FINE', f'{R}/mesh_f'); REF = np.array([1.0, .985, .99], np.float32)       # a skin shows more nitrogen and oxygen than the coarse surface does; the mean colour stays as it was
def workf(a):
    key, g, lo, sp, iso, X, grp, e, pal, mono, ab, dens_t, cap = a; v, f, _, _ = measure.marching_cubes(g.astype(np.float32), iso); v = v.astype(np.float32) * sp
    # inner cavities and specks go: keep the pieces that hold most of the surface
    import scipy.sparse as ss; from scipy.sparse.csgraph import connected_components as cc
    E = np.r_[f[:, [0, 1]], f[:, [1, 2]]]; n, l = cc(ss.coo_matrix((np.ones(len(E), np.int8), (E[:, 0], E[:, 1])), shape=(len(v), len(v))), directed=False); lf = l[f[:, 0]]; t = v[f]
    vol = np.bincount(lf, np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6, n); cnt = np.bincount(lf, minlength=n); sg = np.sign(vol[np.argmax(np.abs(vol))]); keep = (vol * sg > 0) & (cnt > 60); k = keep[lf]; f = f[k]; use = np.zeros(len(v), bool); use[f.ravel()] = True; ix = np.cumsum(use) - 1; v, f = v[use], ix[f].astype(np.int32)
    t = v[f]; area = float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2); nt = int(min(cap, max(8000, area * dens_t)))
    if len(f) > nt: v, f = fs.simplify(v, f, target_reduction=1 - nt / len(f), agg=3)
    v = np.asarray(v, np.float32) + lo.astype(np.float32); f = np.asarray(f, np.int32); _, i = cKDTree(X).query(v, k=2); gi = grp[i[:, 0]]; col = np.asarray(pal)[np.minimum(gi, len(pal) - 1)].astype(np.float32); absol = np.asarray(ab)[np.minimum(gi, len(pal) - 1)] | (not mono)
    tint = np.array([[1.0, 1.0, 1.0], [.93, .97, 1.08], [1.08, .95, .92], [1.12, 1.06, .82]], np.float32)[e[i]].mean(1); w = np.zeros(len(v), np.float32); t = v[f]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); [np.add.at(w, f[:, q], ar) for q in range(3)]; tint = 1 + (tint / ((tint * w[:, None]).sum(0) / w.sum()) - 1) * .75; col = col * tint * REF; np.savez(f'{OUT}/{key}.npz', v=v, f=f, c=col.astype(np.float16), a=absol.astype(np.uint8)); return key, len(X), len(f), round(area)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t0 = time.time(); SG = float(os.environ.get('SG', .105)); keys = sys.argv[1:]; res = []
    with Pool(10) as pool:
        for k in keys:
            d = np.load(f'{R}/atoms/{k}.npz'); X = d['X'].astype(np.float64) * 0.004; L = (X.max(0) - X.min(0)).max(); sig = SG * float(np.interp(L, [20, 40, 70], [1., 1.2, 1.6])); sp = sig * .56; iso = math.exp(-(.19 * sig / SG if L > 40 else .19) ** 2 / (2 * sig * sig))
            if len(X) < 60 or k == 'clath' and len(X) < 5000: print(k, 'kept as it is'); continue
            try: g, lo = dens(X, sp, sig)
            except torch.cuda.OutOfMemoryError: print(k, 'too large'); torch.cuda.empty_cache(); continue
            torch.cuda.empty_cache(); res.append(pool.apply_async(workf, ((k, g, lo, sp, iso, X, d['g'], d['e'], d['pal'], bool(d['mono']), d['abs_'], float(np.interp(L, [8, 20, 40, 70], [420, 300, 190, 90])), 1500000),)))
            while sum(not r.ready() for r in res) > 9: time.sleep(.05)
        out = [r.get() for r in res]
    print(len(out), 'species', sum(o[2] for o in out), 'triangles', round(time.time() - t0, 1), 's'); print(' '.join(f'{o[0]}:{o[1]}at/{o[3]}nm2/{o[2] // 1000}k' for o in sorted(out, key=lambda o: -o[2])))
