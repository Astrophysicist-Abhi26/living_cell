# mols.py — near-atomic molecular surfaces from PDB coordinates (units nm), with vertex tint groups, baked AO and functional frames
import numpy as np, gemmi, re, os, sys, pickle, math, time
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
import fast_simplification as fs
HERE = os.path.dirname(os.path.abspath(__file__))
PD = HERE + '/pdb/'; NUC = HERE + '/pdb/nucleus/'   # downloaded structures, see README
def path_of(i):
    for p in (f'{PD}rcsb_pdb/{i}-assembly1.cif', f'{PD}rcsb_pdb/{i}.cif', f'{NUC}{i}.cif.gz'):
        if os.path.exists(p): return p
    raise FileNotFoundError(i)
KD = dict(ILE=4.5,VAL=4.2,LEU=3.8,PHE=2.8,CYS=2.5,MET=1.9,ALA=1.8,GLY=-.4,THR=-.7,SER=-.8,TRP=-.9,TYR=-1.3,PRO=-1.6,HIS=-3.2,GLU=-3.5,GLN=-3.5,ASP=-3.5,ASN=-3.5,LYS=-3.9,ARG=-4.5)
class Mol: pass
def load(i, keep=None, assembly=None):
    """all heavy atoms: xyz (nm), entity description, chain name, residue number; CA table with hydropathy"""
    doc = gemmi.cif.read(path_of(i)); b = doc.sole_block(); st = gemmi.make_structure_from_block(b); st.setup_entities()
    desc = {gemmi.cif.as_string(a): gemmi.cif.as_string(d) for a, d in zip(b.find_values('_entity.id'), b.find_values('_entity.pdbx_description'))}
    sub2 = {}
    for e in st.entities:
        for s in e.subchains: sub2[s] = desc.get(e.name, e.name)
    model = st[0]
    if assembly is not None and st.assemblies: model = gemmi.make_assembly(st.assemblies[assembly], st[0], gemmi.HowToNameCopiedChain.AddNumber)
    X, D, C, N, E, ca = [], [], [], [], [], []
    for ch in model:
        for r in ch:
            if r.is_water(): continue
            d = desc.get(r.entity_id) or sub2.get(r.subchain, '')
            if keep and not keep(ch.name, d, r.seqid.num, r.name): continue
            for a in r:
                if a.element.name in ('H', 'D'): continue
                X.append((a.pos.x, a.pos.y, a.pos.z)); D.append(d); C.append(ch.name); N.append(r.seqid.num); E.append(a.element.name)
                if a.name in ('CA', 'P') and a.element.name in ('C', 'P'): ca.append((a.pos.x, a.pos.y, a.pos.z, KD.get(r.name, 0), r.seqid.num, len(X) - 1))
    m = Mol(); m.X = np.array(X) / 10; m.D = np.array(D, object); m.C = np.array(C, object); m.N = np.array(N); m.E = np.array(E, object)
    m.ca = np.array(ca, float); m.ca[:, :3] /= 10; m.id = i; m.desc = sorted(set(D)); return m
def rot_to(a, b=(0, 0, 1)):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float); v = np.cross(a, b); c = a @ b
    if c < -0.9999: return np.diag([1., -1., -1.])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def xf(m, R=np.eye(3), t=(0, 0, 0)):
    m.X = (m.X - np.asarray(t)) @ R.T; m.ca[:, :3] = (m.ca[:, :3] - np.asarray(t)) @ R.T; return m
def center(m): return xf(m, t=m.X.mean(0))
def pca(m, order='zmax'):
    center(m); w, V = np.linalg.eigh(np.cov(m.X.T)); ax = V[:, 2] if order == 'zmax' else V[:, 0]; return xf(m, rot_to(ax))
def membrane(m, half=1.45, sub=None):
    """orient so the hydrophobic belt is the slab |z|<half: search directions and offsets"""
    c = m.ca if sub is None else m.ca[sub]; P = c[:, :3]; h = c[:, 3]; P0 = P.mean(0)
    k = np.arange(400) + .5; ph = np.arccos(1 - k / 400); th = np.pi * (1 + 5 ** .5) * k
    dirs = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); best = (-1e9,)
    for it in range(3):
        for d in dirs:
            z = (P - P0) @ d; o = np.argsort(z); zs = z[o]; cs = np.concatenate([[0], np.cumsum(h[o] - 0.2)]); cc = np.arange(zs[0] + half, zs[-1] - half, .1)
            if len(cc) == 0: cc = np.array([0.])
            s = cs[np.searchsorted(zs, cc + half)] - cs[np.searchsorted(zs, cc - half)]; j = np.argmax(s)
            if s[j] > best[0]: best = (s[j], d, cc[j])
        d0 = best[1]; r = np.random.default_rng(it); dirs = d0 + r.normal(0, .12 / (it + 1), (300, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    _, d, c0 = best; return xf(m, rot_to(d), P0 + d * c0)
def flip(m): return xf(m, np.diag([1., -1., -1.]))
def _mc(X, sp, sig, vol):
    lo = X.min(0) - 4 * sig - 2 * sp; shape = np.ceil((X.max(0) + 4 * sig + 2 * sp - lo) / sp).astype(int) + 1
    g = np.zeros(shape, np.float32); q = np.round((X - lo) / sp).astype(int); np.add.at(g, (q[:, 0], q[:, 1], q[:, 2]), 1.0)
    g = ndimage.gaussian_filter(g, sig / sp, mode='constant'); nv = int(min(g.size - 2, len(X) * vol / sp ** 3)); iso = float(-np.partition(-g.ravel(), nv)[nv]); iso = max(iso, g.max() * 0.03)
    v, f, _, _ = measure.marching_cubes(g, iso, spacing=(sp,) * 3); f = f[:, ::-1]
    import scipy.sparse as ss
    from scipy.sparse.csgraph import connected_components
    n = len(v); A = ss.coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(n, n)); nc, lab = connected_components(A, directed=False)
    cnt = np.bincount(lab); keep = cnt[lab] >= max(40, 0.012 * cnt.max()); mp = -np.ones(n, int); mp[keep] = np.arange(keep.sum()); f = f[keep[f].all(1)]
    return g, iso, lo, v[keep], mp[f]
def surface(m, group, ntri=(6000, 900), sig=None, sp=None, vol=None, w=None):
    X = m.X; L = (X.max(0) - X.min(0)).max(); sp = sp or max(0.15, min(0.42, L / 110)); sig = sig or float(np.interp(L, [5, 12, 30], [0.30, 0.36, 0.60])); vol = vol or float(np.interp(L, [5, 12, 30], [0.0225, 0.0245, 0.031]))
    g, iso, lo, v, f = _mc(X, sp, sig, vol); occ = (g > iso).astype(np.float32); B1 = ndimage.gaussian_filter(occ, 0.45 / sp); s2 = max(1.1, L * 0.07); B2 = ndimage.gaussian_filter(occ[::2, ::2, ::2], s2 / sp / 2)
    tree = cKDTree(X); out = []
    for li, nt in enumerate(ntri):
        if li == 0: vv, ff, org = v.astype(np.float32), f.astype(np.int32), lo
        else:
            area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() / 2; s3 = max(sp * 1.7, min(1.5, math.sqrt(area / nt) * 1.05)); _, _, org, v3, f3 = _mc(X, s3, s3 * .95, vol * 1.06); vv, ff = v3.astype(np.float32), f3.astype(np.int32)
        if len(ff) > nt: vv, ff = fs.simplify(vv, ff, target_reduction=1 - nt / len(ff), agg=5 if li == 0 else 8)
        vv = np.asarray(vv, float) + org - lo; ff = np.asarray(ff, int)
        nr = np.zeros_like(vv); t = vv[ff]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        for k in range(3): np.add.at(nr, ff[:, k], fn)
        nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-12
        a1 = ndimage.map_coordinates(B1, ((vv + nr * 0.55) / sp).T, order=1, mode='nearest'); a2 = ndimage.map_coordinates(B2, ((vv + nr * s2) / sp / 2).T, order=1, mode='nearest')
        ao = np.clip(1.08 - 1.5 * np.clip(a1 - .10, 0, 1), 0, 1) * np.clip(1.05 - 1.25 * np.clip(a2 - .12, 0, 1), 0, 1)
        W = vv + lo; _, ii = tree.query(W - nr * 0.1); out.append(dict(v=W.astype(np.float32), f=ff.astype(np.int32), g=group[ii].astype(np.uint8), ao=np.clip(ao, 0.12, 1).astype(np.float32)))
    return out
def ids(a):
    u = sorted(set(a)); d = {x: k for k, x in enumerate(u)}; return np.array([d[x] for x in a]), u
def chain_tint(m, spread=.16):
    g, u = ids(m.C); r = np.random.default_rng(len(u) + 5); k = len(u); base = 1 + spread * (np.array([(j * .618) % 1 for j in range(k)]) - .5) * 2 if k > 1 else np.ones(1)
    return np.minimum(g, 15) if k <= 16 else g % 16, [[float(b)] * 3 for b in (base[:16])]
def by_desc(m, rules, default):
    g = np.full(len(m.D), len(rules)); cache = {}
    for d in m.desc:
        cache[d] = next((k for k, (rx, _) in enumerate(rules) if re.search(rx, d, re.I)), len(rules))
    g = np.array([cache[d] for d in m.D]); return g, [r[1] for r in rules] + [default]
def lin(h): return [(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]
