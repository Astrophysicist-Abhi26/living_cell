# mesh_big.py — fine molecular surface for very large assemblies (nuclear pore, vault), meshed slab by slab
import sys, os; sys.path.insert(0, os.path.expanduser('~/living_cell'))
from mesh import *
def slab(a):
    key, i, fn, lo, sp, iso, off, dens_t = a; g = np.load(fn); v, f, _, _ = measure.marching_cubes(g.astype(np.float32), iso); os.remove(fn); v = v.astype(np.float32) * sp; t = v[f]; area = float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2); nt = int(area * dens_t)
    if len(f) > nt: v, f = fs.simplify(v, f.astype(np.int32), target_reduction=1 - nt / len(f), agg=3)
    return np.asarray(v, np.float32) + lo.astype(np.float32) + np.array([off * sp, 0, 0], np.float32), np.asarray(f, np.int32), area
if __name__ == '__main__':
    key, sig, sp, dt = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); t0 = time.time(); d = np.load(f'{R}/atoms/{key}.npz'); X = d['X'].astype(np.float64) * .004; o = np.argsort(X[:, 0]); lo = X.min(0) - 4 * sig - 2 * sp; hi = X.max(0) + 4 * sig + 2 * sp; nx = int(np.ceil((hi[0] - lo[0]) / sp)) + 1; iso = math.exp(-(sig * 1.18) ** 2 / (2 * sig * sig)); NB = max(1, nx // 110); ed = np.linspace(0, nx - 1, NB + 1).astype(int); pad = math.ceil(3.4 * sig / sp) + 2; jobs = []
    for i in range(NB):
        a, b = ed[i], ed[i + 1]; x0, x1 = lo[0] + (a - pad) * sp, lo[0] + (b + pad) * sp; k = (X[:, 0] > x0) & (X[:, 0] < x1); Y = X[k]; n = np.array([b - a + 1 + 2 * pad, *(np.ceil((hi[1:] - lo[1:]) / sp).astype(int) + 1)]); org = np.array([x0, lo[1], lo[2]]); x = torch.tensor((Y - org) / sp, dtype=torch.float32, device='cuda').clamp(min=0); g = torch.zeros(int(np.prod(n)), device='cuda'); i0 = x.floor().long(); i0 = torch.minimum(i0, torch.tensor(n - 2, device='cuda')); f = x - i0
        for p in (0, 1):
            for q in (0, 1):
                for r in (0, 1): w = (f[:, 0] if p else 1 - f[:, 0]) * (f[:, 1] if q else 1 - f[:, 1]) * (f[:, 2] if r else 1 - f[:, 2]); g.index_add_(0, ((i0[:, 0] + p) * int(n[1]) + i0[:, 1] + q) * int(n[2]) + i0[:, 2] + r, w)
        g = g.view(1, 1, *[int(v) for v in n]); kk = math.ceil(3.2 * sig / sp); t = torch.arange(-kk, kk + 1, device='cuda', dtype=torch.float32) * sp; ker = torch.exp(-t * t / (2 * sig * sig)); m = ker.numel()
        for sh, pd in (((1, 1, m, 1, 1), (kk, 0, 0)), ((1, 1, 1, m, 1), (0, kk, 0)), ((1, 1, 1, 1, m), (0, 0, kk))): g = torch.nn.functional.conv3d(g, ker.view(*sh), padding=pd)
        fn = f'/tmp/lc_slab_{key}_{i}.npy'; np.save(fn, g[0, 0, pad:pad + b - a + 1].half().cpu().numpy()); jobs.append((key, i, fn, lo, sp, iso, a, dt)); del g, x, i0, f; torch.cuda.empty_cache()
    print('density', NB, 'slabs', round(time.time() - t0, 1)); 
    with Pool(8) as pool: out = pool.map(slab, jobs, chunksize=1)
    V, F, n = [], [], 0
    for v, f, a in out: F.append(f + n); V.append(v); n += len(v)
    V, F = np.concatenate(V), np.concatenate(F); grp, e, pal, ab, mono = d['g'], d['e'], np.asarray(d['pal']), np.asarray(d['abs_']), bool(d['mono']); _, i = cKDTree(X).query(V, k=3, workers=20); gi = np.minimum(grp[i[:, 0]], len(pal) - 1); col = pal[gi].astype(np.float32); absol = ab[gi] | (not mono); tint = np.array([[1.0, 1.0, 1.0], [.93, .97, 1.08], [1.08, .95, .92], [1.12, 1.06, .82]], np.float32)[e[i]].mean(1); np.savez(f'{R}/mesh/{key}.npz', v=V, f=F, c=(col * tint).astype(np.float16), a=absol.astype(np.uint8)); print(key, len(X), 'atoms', len(F), 'triangles', round(sum(o[2] for o in out)), 'nm2', round(time.time() - t0, 1), 's')
