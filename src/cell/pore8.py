# pore8.py — five copies of the human nuclear pore (7R5J), each tilted as the envelope is in the scan and cut by the plane of the section; whole protein chains are kept or left out
import sys, json, numpy as np, gemmi, re, os; sys.path.insert(0, '../v5'); 
from mols import path_of, rot_to
doc = gemmi.cif.read(path_of('7R5J')); b = doc.sole_block(); st = gemmi.make_structure_from_block(b); st.setup_entities(); desc = {gemmi.cif.as_string(a): gemmi.cif.as_string(d) for a, d in zip(b.find_values('_entity.id'), b.find_values('_entity.pdbx_description'))}; X, C, D, E, CA = [], [], [], [], []
for ci, ch in enumerate(st[0]):
    for r in ch:
        if r.is_water(): continue
        d = desc.get(r.entity_id, '')
        for a in r:
            if a.element.name in ('H', 'D'): continue
            X.append((a.pos.x, a.pos.y, a.pos.z)); C.append(ci); D.append(d); E.append(a.element.name); CA.append(a.name in ('CA', 'P'))
X = np.array(X) / 10; C = np.array(C); u, D = np.unique(np.array(D), return_inverse=True); E = np.array(E); CA = np.array(CA); print('one eighth', len(X), 'atoms', C.max() + 1, 'chains', flush=True)
ops = [o.transform for g in st.assemblies[0].generators for o in g.operators]; T = [(np.array(o.mat.tolist()), np.array(o.vec.tolist()) / 10) for o in ops]; print(len(T), 'copies'); up = np.array([s.upper() for s in u]); has = lambda *k: np.array([any(q in s for q in k) for s in up])[D]
XA = np.concatenate([X @ M.T + v for M, v in T]).astype(np.float32); nc = C.max() + 1; CH = np.concatenate([C + nc * i for i in range(len(T))]); rep = lambda a: np.tile(a, len(T)); ca = XA[rep(CA)]; c = ca.mean(0); w, V = np.linalg.eigh(np.cov((ca - c).T)); ax = V[:, 0]; cy = rep(has('RANBP2', 'NUP214')); 
if (XA[cy].mean(0) - c) @ ax < 0: ax = -ax
ir = has('NUP205', 'NUP188', 'NUP155'); XA = (XA - c) @ rot_to(ax).T; XA[:, 2] -= XA[rep(ir), 2].mean(); print('radius', np.percentile(np.hypot(XA[:, 0], XA[:, 1]), [1, 50, 99]).round(1), 'height', np.percentile(XA[:, 2], [1, 99]).round(1))
yc = has('NUP160', 'NUP133', 'NUP107', 'NUP96', 'NUP85', 'NUP43', 'NUP37', 'SEC13', 'SEH1'); g = np.zeros(len(X), int); g[yc] = 1; g[yc & (C % 3 == 0)] = 2; g[yc & (C % 5 == 0)] = 3; g[ir] = 4; g[ir & (C % 2 == 0)] = 5; g[has('NUP93', 'NUP35')] = 3; g[has('P62', 'P54', 'P58')] = 6; g[has('RANBP2', 'NUP214', 'NUP88', 'NUP98')] = 7; g[has('GLYCOPROTEIN 210', 'NDC1')] = 8; g = rep(g)
def lin(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
pal = [lin(q) for q in ['#CFC4B2', '#EFE8DA', '#E3D8C6', '#E2937C', '#B9A795', '#A8968A', '#D98C76', '#F2C9A6', '#C7B79C']]; e = rep(np.select([E == 'N', E == 'O', np.isin(E, ['S', 'P'])], [1, 2, 3], 0).astype(np.uint8)); J = json.load(open('geo2.json')); rng = np.random.default_rng(4)
for i, p in enumerate(J['pores']):
    n = np.array(p['n']); n /= np.linalg.norm(n); x = np.cross([0, 0, 1.], n); x /= np.linalg.norm(x); y = np.cross(n, x); s = rng.uniform(0, .785); M = np.stack([x * np.cos(s) + y * np.sin(s), -x * np.sin(s) + y * np.cos(s), n], 1).astype(np.float32); Y = XA @ M.T; cnt = np.bincount(CH); cz = np.bincount(CH, Y[:, 2]) / np.maximum(cnt, 1) + p['p'][2]; k = (cz < 2.5)[CH] & (Y[:, 2] + p['p'][2] < 9); q = np.round(Y[k] / .004); assert np.abs(q).max() < 32760
    np.savez_compressed(f'atoms/npc{i}.npz', X=q.astype(np.int16), g=g[k].astype(np.uint8), e=e[k], pal=np.array(pal), mono=0, abs_=np.zeros(len(pal), bool)); print('pore', i, k.sum(), 'of', len(k), 'atoms', flush=True)
