# mesh.py — molecular surfaces from atoms: Gaussian density on the GPU, marching cubes and decimation on the CPU cores
import numpy as np, torch, glob, os, sys, time, math
from multiprocessing import Pool
from scipy.spatial import cKDTree
from skimage import measure
import fast_simplification as fs
R = os.path.expanduser('~/living_cell')
def dens(X, sp, sig):
    lo = X.min(0) - 4 * sig - 2 * sp; n = np.ceil((X.max(0) + 4 * sig + 2 * sp - lo) / sp).astype(int) + 1; x = torch.tensor((X - lo) / sp, dtype=torch.float32, device='cuda'); g = torch.zeros(int(np.prod(n)), device='cuda'); i0 = x.floor().long(); f = x - i0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]); g.index_add_(0, ((i0[:, 0] + a) * n[1] + i0[:, 1] + b) * n[2] + i0[:, 2] + c, w)
    g = g.view(1, 1, *n.tolist()); k = max(1, math.ceil(3.2 * sig / sp)); t = torch.arange(-k, k + 1, device='cuda', dtype=torch.float32) * sp; ker = torch.exp(-t * t / (2 * sig * sig))       # unit height per atom
    s2 = ker.numel()
    g = torch.nn.functional.conv3d(g, ker.view(1, 1, s2, 1, 1), padding=(k, 0, 0)); g = torch.nn.functional.conv3d(g, ker.view(1, 1, 1, s2, 1), padding=(0, k, 0)); g = torch.nn.functional.conv3d(g, ker.view(1, 1, 1, 1, s2), padding=(0, 0, k)); return g[0, 0].half().cpu().numpy(), lo
def work(a):
    key, g, lo, sp, iso, X, grp, e, pal, mono, ab, dens_t, cap = a; v, f, _, _ = measure.marching_cubes(g.astype(np.float32), iso); v = v.astype(np.float32) * sp; t = v[f]; area = float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)
    # drop internal cavities and specks
    nt = int(min(cap, max(4000, area * dens_t))); 
    if len(f) > nt: v, f = fs.simplify(v, f.astype(np.int32), target_reduction=1 - nt / len(f), agg=4)
    v = np.asarray(v, np.float32) + lo.astype(np.float32); f = np.asarray(f, np.int32); _, i = cKDTree(X).query(v, k=4); gi = grp[i[:, 0]]; col = np.asarray(pal)[np.minimum(gi, len(pal) - 1)].astype(np.float32); absol = np.asarray(ab)[np.minimum(gi, len(pal) - 1)] | (not mono)
    tint = np.array([[1.0, 1.0, 1.0], [.93, .97, 1.08], [1.08, .95, .92], [1.12, 1.06, .82]], np.float32)[e[i]].mean(1); col = col * tint; np.savez(f'{R}/mesh/{key}.npz', v=v, f=f, c=col.astype(np.float16), a=absol.astype(np.uint8)); return key, len(X), len(f), round(area), round(float(np.linalg.norm(v, axis=1).max()), 1)
if __name__ == '__main__':
    t0 = time.time(); keys = sys.argv[1:] or [os.path.basename(p)[:-4] for p in sorted(glob.glob(f'{R}/atoms/*.npz'))]; res = []; tot = 0
    with Pool(12) as pool:
        for k in keys:
            d = np.load(f'{R}/atoms/{k}.npz'); X = d['X'].astype(np.float64) * 0.004; L = (X.max(0) - X.min(0)).max(); big = len(X) > 400000; sig = float(np.interp(L, [6, 14, 30, 60, 120], [.165, .175, .20, .27, .40])); sp = float(np.interp(L, [6, 14, 30, 60, 120], [.085, .095, .125, .19, .30])); iso = math.exp(-(sig * 1.18) ** 2 / (2 * sig * sig))
            if len(X) / max(1e-6, np.prod(X.max(0) - X.min(0))) < 6 and len(X) < 5000 and k in ('clath',): sig, sp = .34, .13; iso = .35
            if len(X) < 60: sig, sp = .085, .026; iso = math.exp(-(.165) ** 2 / (2 * sig * sig))                         # small molecules atom by atom
            g, lo = dens(X, sp, sig); torch.cuda.empty_cache(); dt = float(np.interp(L, [6, 14, 30, 60, 120], [170, 130, 62, 26, 14])); res.append(pool.apply_async(work, ((k, g, lo, sp, iso, X, d['g'], d['e'], d['pal'], bool(d['mono']), d['abs_'], dt, 1400000 if big else 520000),)))
            while sum(not r.ready() for r in res) > 16: time.sleep(.05)
        out = [r.get() for r in res]
    tot = sum(o[2] for o in out); print(len(out), 'species', tot, 'triangles', round(time.time() - t0, 1), 's'); print(' '.join(f'{o[0]}:{o[2]//1000}k/r{o[4]}' for o in sorted(out, key=lambda o: -o[2])[:40]))
