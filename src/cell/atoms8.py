# atoms8.py — oriented heavy atoms of the abundant HeLa proteins added in version 8 (PDB assemblies, else AlphaFold models without their uncertain parts)
import sys, os, json, numpy as np, gemmi, re; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from multiprocessing import Pool
G = json.load(open('got.json')); OUT = 'atoms'
AA = set('ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU LYS MET PHE PRO SER THR TRP TYR VAL MSE SEP TPO CSO'.split())
def one(a):
    g, r = a; k = 'h_' + re.sub(r'\W', '', g.lower())
    try:
        st = gemmi.read_structure(r['path']); st.setup_entities(); X, C, E, B, res = [], [], [], [], []; n = 0
        for ch in st[0]:
            for q in ch:
                n += 1
                if q.name not in AA: continue
                for at in q:
                    if at.element.name in ('H', 'D') or (at.altloc not in ('\0', 'A')): continue
                    X.append((at.pos.x, at.pos.y, at.pos.z)); C.append(ch.name); E.append(at.element.name); B.append(at.b_iso); res.append(n)
        X = np.array(X) / 10; C = np.array(C); E = np.array(E); B = np.array(B); res = np.array(res); full = len(X); note = ''
        if r['src'] == 'AF':                                                    # drop residues the model is unsure of, then anything no longer attached
            ok = B >= 60; X, C, E, res = X[ok], C[ok], E[ok], res[ok]
            if len(X) < 500: return k, None, 'only %d sure atoms' % len(X)
            u, ri = np.unique(res, return_inverse=True); p = cKDTree(X).query_pairs(.55, output_type='ndarray'); q = ri[p]; m = coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (len(u), len(u))); nc, l = connected_components(m, False); s = np.bincount(l); keep = (l == s.argmax())[ri]; X, C, E = X[keep], C[keep], E[keep]
            if len(X) < 500: return k, None, 'only %d joined atoms' % len(X)
        X = X - X.mean(0); w, V = np.linalg.eigh(np.cov(X.T)); V = V * np.sign(np.linalg.det(V)); X = X @ V; q = np.round(X / .004)
        if np.abs(q).max() > 32760: return k, None, 'too large'
        u, gi = np.unique(C, return_inverse=True); rng = np.random.default_rng(3); pal = np.repeat(rng.permutation(np.linspace(.86, 1.14, max(len(u), 2)))[:, None], 3, 1); e = np.select([E == 'N', E == 'O', np.isin(E, ['S', 'P', 'SE'])], [1, 2, 3], 0).astype(np.uint8)
        np.savez_compressed(f'{OUT}/{k}.npz', X=q.astype(np.int16), g=np.minimum(gi, 255).astype(np.uint8), e=e, pal=pal, mono=1, abs_=np.zeros(len(pal), bool)); mass = len(X) * 14.2 / 1e3
        return k, dict(gene=g, acc=r['acc'], src=r['src'], plddt=r.get('plddt'), kda=round(mass, 1), chains=len(u), kept=round(len(X) / full, 2), r=round(float(np.linalg.norm(X, axis=1).max()) + .17, 3), rg=round(float(np.sqrt((X ** 2).sum(1).mean())), 3), n=len(X), ppm=r['ppm'], mw=r['mw']), ''
    except Exception as ex: return k, None, repr(ex)[:150]
if __name__ == '__main__':
    with Pool(2) as p: R = p.map(one, list(G.items()), 4)
    ok = {k: v for k, v, _ in R if v}; [print(k, m) for k, v, m in R if not v]; json.dump(ok, open('new8.json', 'w'), indent=0); print(len(ok), 'species; AlphaFold', sum(v['src'] == 'AF' for v in ok.values()), 'kept share', np.percentile([v['kept'] for v in ok.values() if v['src'] == 'AF'], [5, 25, 50]).round(2)); big = sorted(ok.items(), key=lambda a: -a[1]['r'])[:14]; print([(k, v['r'], v['kda'], v['chains'], v['src']) for k, v in big])
