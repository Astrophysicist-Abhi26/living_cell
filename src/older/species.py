# species.py — every molecular species used in the cell: structure, frame (z axis = functional axis), colours
import sys, traceback
from mols import *
from multiprocessing import Pool
OUT = HERE + '/lib'; os.makedirs(OUT, exist_ok=True)
S = {}
def sp(key, **k):
    def deco(fn): S[key] = (fn, k); return fn
    return deco
def mono(id_, ntri=(6000, 900), asm=None, orient='pca', keep=None, spread=.16, **k):
    def fn():
        m = load(id_, keep=keep, assembly=asm); (pca if orient == 'pca' else center)(m) if orient != 'mem' else membrane(m)
        g, p = chain_tint(m, spread); return m, g, p, dict(mono=1, src=id_)
    return fn, dict(ntri=ntri, **k)
# ---- cytosolic complexes (one colour each, subunits as shades)
for key, id_, nt in [('gapdh','1U8F',4500),('aldo','4ALD',4800),('pkm','3SRD',5600),('ldh','1I10',4500),('eno','3B97',3600),('hsp90','5FWK',6500),('prx','1QMV',5600),('gs','2QC8',7500),
    ('tkt','3MOS',4400),('fas','2VZ9',11000),('fer','2FHA',8000),('pfk','4XYJ',7000),('eif2b','6CAJ',8500),('p1433','1QJB',3200),('p97','5FTJ',9000),('pp2a','2IAE',5200),('csn','4D10',9500),
    ('gpb','1FA9',5600),('hxk','1HKC',4400),('cam','1CLL',1500),('trna','1EHZ',2000),('arp23','1K8K',6000),('cat','1DGF',5600),('gdh','1L1F',6500),('cs','5UZR',4400),('aco','1B0J',3200),('mdh','2DFD',4200),
    ('bip','5E84',3000),('pdi','4EKZ',2600),('aat','1QLP',2200),('alb','1AO6',3000),('galt','2AE7',2200),('man2','1HTY',3800),('ctsd','1LYA',2200),('gba','1OGS',2600),('hexa','2GJX',3600),
    ('bcat','2Z6H',3400),('vinc','1TR2',4600),('acat','4IGG',4600),('tfam','3TMM',1800),('hsp60','4PJ1',12000),('tric','7LUM',11000)]:
    S[key] = mono(id_, (nt, max(420, nt // 7)))
S['actn'] = mono('4D1E', (5200, 800)); S['e2core'] = mono('6CT0', (14000, 1800)); S['ap2'] = mono('2VGL', (5200, 750))
@sp('vault', ntri=(20000, 2600), sig=.50, sp=.34, vol=.029)
def _():
    m = pca(load('4V60')); g, p = chain_tint(m, .10); return m, g, p, dict(mono=1, src='4V60')
@sp('cctpfd', ntri=(12000, 1600))
def _():
    m = pca(load('6NR8')); g, c = by_desc(m, [('prefoldin', None)], None); return m, g, [[1.22] * 3, [.92] * 3], dict(mono=1, src='6NR8')
@sp('prot', ntri=(16000, 2000))
def _():
    m = pca(load('5GJR')); g, c = by_desc(m, [('proteasome subunit (alpha|beta) type|subunit alpha type|subunit beta type', None), ('regulatory subunit (4|6A|6B|7|8|10)|ATPase', None)], None)
    return m, g, [[.86] * 3, [1.0] * 3, [1.2] * 3], dict(mono=1, src='5GJR')
def ribo(which):
    def fn():
        m = load('6QZP'); L = np.array([bool(re.search(r'60S|28S|5\.8S|5S rib|uL|eL|L\d', d)) and not re.search(r'40S|18S', d) for d in m.D]); rna = np.array([bool(re.search('rRNA|ribosomal RNA', d)) for d in m.D])
        cl, cs = m.X[L].mean(0), m.X[~L].mean(0); xf(m, rot_to(cl - cs), m.X.mean(0))
        g = np.where(L, 0, 2) + rna.astype(int); pal = [[1.0] * 3, [.86] * 3, [1.18] * 3, [1.05] * 3]
        if which != 'both':
            k = L if which == 'L' else ~L; m.X = m.X[k]; g = g[k]; m.C = m.C[k]; m.D = m.D[k]; m.N = m.N[k]; c = m.X.mean(0); m.X = m.X - c; m.ca = m.ca[:1]
            pal = [[1.06] * 3, [.92] * 3, [1.06] * 3, [.92] * 3]
        return m, g, pal, dict(mono=1, src='6QZP', lsu=(rot_to(cl - cs) @ (cl - 0 * cs)).tolist())
    return fn
S['ribo'] = (ribo('both'), dict(ntri=(20000, 2400))); S['lsu'] = (ribo('L'), dict(ntri=(9000, 1100))); S['ssu'] = (ribo('S'), dict(ntri=(6500, 900)))
@sp('mitorib', ntri=(18000, 2200))
def _():
    m = load('3J9M'); g, c = by_desc(m, [(r'39S|16S|L\d+m|ribosomal protein.*L|bL|uL|mL', None)], None); k = g == 0; xf(m, rot_to(m.X[k].mean(0) - m.X[~k].mean(0)), m.X.mean(0)); return m, g, [lin('#E46FBE'), lin('#B9379A')], dict(src='3J9M')
# ---- mitochondrial membrane machines
@sp('atps', ntri=(16000, 2200))
def _():
    m = load('8H9S')
    R_ = [(r'subunit alpha', '#4470EE'), (r'subunit beta', '#E45AD2'), (r'subunit gamma', '#35C9E8'), (r'subunit delta|subunit epsilon', '#7FE0E8'), (r'complex subunit C|subunit c\d?|lipid-binding', '#8E3DE2'),
          (r'subunit O', '#F08AB4'), (r'subunit d', '#4FD9C4'), (r'coupling factor|subunit f6|ATP5PF', '#F2A0BE'), (r'subunit b|subunit B1|ATP5PB', '#46CDB8'), (r'subunit a$|subunit a\b', '#5A48E4'), (r'subunit|protein 8|proteolipid', '#7C5BE8')]
    g, p = by_desc(m, R_, '#9A7BF0'); a = m.X[g == 4].mean(0); b = m.X[(g == 0) | (g == 1)].mean(0); xf(m, rot_to(b - a), a); lig = np.array([bool(re.search('phosph|GLYCEROL|CARDIO', d)) and not re.search('subunit', d) for d in m.D])
    m.X = m.X[~lig]; m.C = m.C[~lig]; g = g[~lig]; m.D = m.D[~lig]; m.N = m.N[~lig]; m.E = m.E[~lig]
    # split alpha / beta copies into two shades each, as neighbouring subunits
    ch, u = ids(m.C); g2 = g.copy(); pal = [lin(c) for c in p] ; ex = {0: '#2F52D8', 1: '#B848DA'}
    for base, col in ex.items():
        cs = sorted(set(ch[g == base])); 
        for k, c_ in enumerate(cs):
            if k % 3 == 1: pal.append(lin(col)); g2[ch == c_] = len(pal) - 1
    return m, g2, pal, dict(src='8H9S')
@sp('resp', ntri=(26000, 3200))
def _():
    m = load('5XTH'); g, p = by_desc(m, [(r'NADH|Acyl carrier', '#2F7BF2'), (r'cytochrome c oxidase', '#5FC3FA'), (r'cytochrome b|b-c1|Cytochrome c1|cytochrome c1', '#2A4FE0')], '#7FB2F5')
    membrane(m); c1 = m.X[g == 0]; 
    if c1[:, 2].max() < -c1[:, 2].min(): flip(m)      # complex I arm up = matrix side
    ch, u = ids(m.C); r = np.random.default_rng(4); g2 = np.where(g < 3, g * 4 + (ch % 4), 12); pal = [[min(1, x * f) for x in lin(c)] for c in p[:3] for f in (1, .84, 1.12, .93)] + [lin(p[3])]
    return m, g2, pal, dict(src='5XTH')
@sp('tom', ntri=(5000, 800))
def _():
    m = membrane(load('7CP9')); g, p = chain_tint(m); return m, g, p, dict(mono=1, src='7CP9')
for key, id_, nt in [('vdac', '2JK4', 1800), ('ant', '1OKC', 1500), ('serca', '1SU4', 3400), ('gsec', '5A63', 4200), ('ost', '6S7T', 6500), ('glut', '4PYP', 2200), ('nka', '3B8E', 4600)]:
    def mk(id_=id_):
        def fn():
            m = load(id_, assembly=None); 
            if id_ == '3B8E': m = load(id_, assembly=0)
            membrane(m); up = (m.X[:, 2] > 1.6).sum() - (m.X[:, 2] < -1.6).sum()
            if up < 0: flip(m)                          # +z = side carrying the bigger soluble domain
            g, p = chain_tint(m); return m, g, p, dict(mono=1, src=id_)
        return fn
    S[key] = (mk(), dict(ntri=(nt, max(420, nt // 7))))
@sp('vatp', ntri=(16000, 2200))
def _():
    m = load('6WM2', keep=lambda c, d, n, r: not re.search('SidK', d)); g, p = by_desc(m, [('catalytic subunit A', '#F0652B'), ('subunit B', '#F7A02C'), ('16 kDa proteolipid|21 kDa', '#C93A2A'), ('116 kDa', '#E8872E'), ('subunit (E|G|C|H)', '#FFD05A')], '#E05A3A')
    a = m.X[g == 2].mean(0); b = m.X[(g == 0) | (g == 1)].mean(0); xf(m, rot_to(b - a), a); return m, g, [lin(c) for c in p], dict(src='6WM2')
# ---- nucleus
@sp('nuc', ntri=(6000, 900))
def _():
    m = load('7DBP'); dna = np.array([bool(re.search('DNA', d)) for d in m.D]); pca(m, 'zmin'); return m, np.where(dna, 0, 1), [[1.12] * 3, [.80] * 3], dict(mono=1, src='7DBP')
@sp('pol2', ntri=(14000, 1800))
def _():
    m = center(load('6GMH')); g, p = chain_tint(m, .2); return m, g, p, dict(mono=1, src='6GMH')
@sp('splice', ntri=(18000, 2200))
def _():
    m = center(load('6QX9')); g, p = chain_tint(m, .2); return m, g, p, dict(mono=1, src='6QX9')
S['cohesin'] = mono('6WG3', (9000, 1200)); S['impab'] = mono('1QGK', (4200, 650)); S['ran'] = mono('1IBR', (4200, 650)); S['crm1'] = mono('3GJX', (5200, 800)); S['pcna'] = mono('1AXC', (3400, 520))
# ---- cytoskeleton: subunits kept in their filament frame (z = filament axis)
@sp('actin', ntri=(2600, 420))
def _():
    m = load('8D17'); g, u = ids(m.C); cs = [m.X[g == k].mean(0) for k in range(len(u))]; prot = [k for k in range(len(u))]
    A_ = [m.X[(g == k)] for k in prot]; o = np.argsort([c @ np.linalg.svd(np.array(cs) - np.mean(cs, 0))[2][0] for c in cs]); i0, i1 = o[len(o) // 2], o[len(o) // 2 + 1]
    P, Q = m.X[(g == i0)], m.X[(g == i1)]; n = min(len(P), len(Q)); P, Q = P[:n], Q[:n]; p0, q0 = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P - p0).T @ (Q - q0)); R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    w, V = np.linalg.eig(R); ax = np.real(V[:, np.argmin(abs(w - 1))]); t = q0 - R @ p0; rise = t @ ax
    if rise < 0: ax = -ax; rise = -rise
    tw = math.degrees(math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1))); perp = t - (t @ ax) * ax; c0 = np.linalg.lstsq(np.eye(3) - R, perp, rcond=None)[0]     # point on the axis
    sgn = np.sign(np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) @ ax); k = g == i0; m.X = m.X[k]; m.C = m.C[k]; m.D = m.D[k]; m.ca = m.ca[:2]
    c0 = c0 + ax * ((m.X.mean(0) - c0) @ ax); xf(m, rot_to(ax), c0); return m, np.zeros(len(m.X), int), [[1.0] * 3], dict(mono=1, src='8D17', rise=float(rise), twist=float(sgn * tw))
@sp('tub', ntri=(3200, 480))
def _():
    m = load('3JAR', keep=lambda c, d, n, r: bool(re.search('Tubulin', d))); g, u = ids(m.C); al = [k for k in range(len(u)) if 'alpha' in m.D[g == k][0]]; be = [k for k in range(len(u)) if 'beta' in m.D[g == k][0]]
    cen = {k: m.X[g == k].mean(0) for k in range(len(u))}; ax = None; pairs = [(a, min(be, key=lambda b: np.linalg.norm(cen[a] - cen[b]))) for a in al]; ax = np.mean([cen[b] - cen[a] for a, b in pairs], 0); ax /= np.linalg.norm(ax)
    a0, b0 = pairs[0]; R = rot_to(ax); xf(m, R); cen = {k: m.X[g == k].mean(0)[:2] for k in range(len(u))}; C = np.array([cen[k] for k in al + be])
    M = np.c_[2 * C, np.ones(len(C))]; s = np.linalg.lstsq(M, (C ** 2).sum(1), rcond=None)[0]; c0 = s[:2]; rad = float(math.sqrt(s[2] + c0 @ c0)); k = (g == a0) | (g == b0); X = m.X[k]; gg = np.where(g[k] == a0, 0, 1); d = X.mean(0)[:2] - c0; th = math.atan2(d[1], d[0])
    m.X = X; m.C = m.C[k]; m.D = m.D[k]; m.ca = m.ca[:2]; Rz = np.array([[math.cos(-th), -math.sin(-th), 0], [math.sin(-th), math.cos(-th), 0], [0, 0, 1]]); m.X = (m.X - np.array([*c0, X[:, 2].mean()])) @ Rz.T; r0 = float(m.X[:, 0].mean()); m.X[:, 0] -= r0; m.X[:, 1] -= m.X[:, 1].mean()
    return m, gg, [[1.05] * 3, [.93] * 3], dict(mono=1, src='3JAR', ring=rad, r0=r0)
@sp('kin', ntri=(4200, 650))
def _():
    m = pca(load('3KIN')); g, p = chain_tint(m); return m, g, p, dict(mono=1, src='3KIN')
@sp('kinh', ntri=(3600, 560))
def _():
    """one kinesin-1 motor domain as it sits on the tubulin dimer (4HNA), in the frame of the 'tub' species: z along the microtubule, +x outward"""
    t = S['tub'][0]()[0]; k = load('4HNA'); g, u = ids(k.C); ds = {c: k.D[k.C == c][0] for c in u}; al = [c for c in u if re.search('alpha', ds[c], re.I)][0]; be = [c for c in u if re.search('beta', ds[c], re.I)][0]; kn = [c for c in u if re.search('kinesin', ds[c], re.I)][0]
    ta = [c for c in sorted(set(t.C)) if 'alpha' in t.D[t.C == c][0]][0]; tb = [c for c in sorted(set(t.C)) if 'beta' in t.D[t.C == c][0]][0]
    def cas(m, c): i = m._ca; q = {}; [q.setdefault(int(m.N[j]), m.X[j]) for j in i if m.C[j] == c]; return q
    k._ca = k.ca[:, 5].astype(int); P, Q = [], []
    T0 = load('3JAR', keep=lambda c, d, n, r: bool(re.search('Tubulin', d))); T0._ca = T0.ca[:, 5].astype(int); A0 = np.r_[T0.X[T0.C == ta], T0.X[T0.C == tb]]; A1 = np.r_[t.X[t.C == ta], t.X[t.C == tb]]; c0, c1 = A0.mean(0), A1.mean(0); U, _, Vt = np.linalg.svd((A0 - c0).T @ (A1 - c1)); RR = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T; T0.X = (T0.X - c0) @ RR.T + c1
    for a, b in ((al, ta), (be, tb)):
        p, q = cas(k, a), cas(T0, b)
        for r in p:
            if r in q: P.append(p[r]); Q.append(q[r])
    P, Q = np.array(P), np.array(Q); p0, q0 = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P - p0).T @ (Q - q0)); R_ = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T; rms = float(np.sqrt((((P - p0) @ R_.T + q0 - Q) ** 2).sum(1).mean()))
    X = (k.X - p0) @ R_.T + q0; w = k.C == kn; prot = w & np.array([True] * len(w)); nl = X[prot & (k.N == max(k.N[prot & (k.N < 345)]))].mean(0); n0 = X[prot & (k.N == 323)].mean(0); c = X[prot].mean(0); k.X = X[prot] - c; k.C = k.C[prot]; k.D = k.D[prot]; k.N = k.N[prot]; k.E = k.E[prot]; k.ca = k.ca[:2]
    return k, np.zeros(len(k.X), int), [[1.0] * 3], dict(mono=1, src='4HNA', off=c.round(3).tolist(), nl=(nl - c).round(3).tolist(), nl0=(n0 - c).round(3).tolist(), rms=round(rms, 3), last=int(max(k.N[k.N < 345])))
@sp('atpm', ntri=(1500, 420), sig=.075, sp=.03, vol=.017)
def _():
    """one ATP molecule, all 31 heavy atoms, as bound in human ATP synthase (8H9S); coloured by element"""
    m = load('8H9S'); st_ = __import__('gemmi').make_structure_from_block(__import__('gemmi').cif.read(__import__('mols').path_of('8H9S')).sole_block()); r_ = next(r for ch in st_[0] for r in ch if r.name == 'ATP'); at_ = [a for a in r_ if a.element.name not in ('H', 'D')]; m.X = np.array([[a.pos.x, a.pos.y, a.pos.z] for a in at_]) / 10; m.E = np.array([a.element.name for a in at_], object); m.C = np.array(['L'] * len(at_), object); m.D = np.array(['ATP'] * len(at_), object); m.N = np.ones(len(at_), int); k = np.ones(len(at_), bool); m.X, m.C, m.D, m.N, m.E = m.X[k], m.C[k], m.D[k], m.N[k], m.E[k]; assert len(m.X) == 31, len(m.X); c = m.X.mean(0); w, V = np.linalg.eigh(np.cov((m.X - c).T)); m.X = (m.X - c) @ rot_to(V[:, 2]).T; m.ca = m.ca[:0]
    return m, np.select([m.E == 'N', m.E == 'O', m.E == 'P'], [1, 2, 3], 0), [lin('#FFD24A'), lin('#3F7BFF'), lin('#FF5A3C'), lin('#FF9A1F')], dict(src='8H9S')
@sp('dyn', ntri=(7500, 1000))
def _():
    m = pca(load('3VKH')); g = np.clip(((m.N - m.N.min()) / (m.N.max() - m.N.min() + 1) * 7).astype(int), 0, 6); return m, g, [[.85 + .06 * k] * 3 for k in range(7)], dict(mono=1, src='3VKH')
# ---- coats, junctions, surface receptors
@sp('copi', ntri=(16000, 1900))
def _():
    m = load('5A1U'); g, p = by_desc(m, [('RIBOSYL', '#F6B73C'), ('ALPHA', '#E5391F'), ("BETA'", '#F2652A'), ('BETA', '#D92E1C'), ('GAMMA', '#F58A2E'), ('DELTA|ZETA', '#C8281E')], '#E8552A'); c = m.X.mean(0); w, V = np.linalg.eigh(np.cov((m.X - c).T)); ax = V[:, 0]
    if (m.X[g == 0].mean(0) - c) @ ax > 0: ax = -ax
    xf(m, rot_to(ax), c); return m, g, [lin(x) for x in p], dict(src='5A1U')
@sp('copii', ntri=(6000, 900))
def _():
    m = pca(load('4BZK')); g, p = by_desc(m, [('SEC13', '#C4DE4A')], '#8FBF3A'); return m, g, [lin(x) for x in p], dict(src='4BZK')
@sp('cad', ntri=(5200, 800))
def _():
    m = load('3Q2V', keep=lambda c, d, n, r: c in ('A',)); ca = np.array([bool(re.search('CALCIUM', d)) for d in m.D]); nt = m.X[(m.N < 60) & ~ca].mean(0); ct = m.X[(m.N > 480) & ~ca].mean(0); xf(m, rot_to(nt - ct), ct)
    X = m.X[ca]; r = np.random.default_rng(0); add = np.concatenate([x + r.normal(size=(26, 3)) / 6 * .8 for x in X]) if len(X) else np.zeros((0, 3)); g = np.where(ca, 4, np.clip((m.N - 1) // 108, 0, 4) % 4); m.X = np.r_[m.X, add]; g = np.r_[g, np.full(len(add), 4)]; m.C = np.r_[m.C, np.array(['A'] * len(add), object)]
    return m, g, [[1.0] * 3, [.86] * 3, [1.08] * 3, [.93] * 3, [1.0, .86, .16, 1]], dict(mono=1, src='3Q2V')
@sp('cx43', ntri=(7000, 950))
def _():
    m = pca(load('7F92')); g, p = chain_tint(m, .2); return m, g, p, dict(mono=1, src='7F92')
@sp('integ', ntri=(5200, 800))
def _():
    m = load('3IJE'); g, u = ids(m.C); hi = np.mean([m.X[g == k][np.argsort(m.N[g == k])[-60:]].mean(0) for k in range(len(u)) if (g == k).sum() > 900], 0); xf(m, rot_to(m.X.mean(0) - hi), hi); g, p = chain_tint(m, .25); return m, g, p, dict(mono=1, src='3IJE')
@sp('insr', ntri=(6500, 900))
def _():
    m = load('6PXV'); g, u = ids(m.C); big = [k for k in range(len(u)) if (g == k).sum() > 1500]; hi = np.mean([m.X[g == k][np.argsort(m.N[g == k])[-80:]].mean(0) for k in big], 0); xf(m, rot_to(m.X.mean(0) - hi), hi); g, p = chain_tint(m, .25); return m, g, p, dict(mono=1, src='6PXV')
@sp('claud', ntri=(1300, 380))
def _():
    m = membrane(load('4P79')); g, p = chain_tint(m); return m, g, p, dict(mono=1, src='4P79')
@sp('dynam', ntri=(3600, 560))
def _():
    m = pca(load('1K8K')); g, p = chain_tint(m); return m, g, p, dict(mono=1, src='1K8K')
del S['dynam']
@sp('npc', ntri=(66000, 7000), sp=.42, sig=.62, vol=.033)
def _():
    m = load('7R5J', assembly=0, keep=None); D = np.array([d.upper() for d in m.D]); c = m.ca[:, :3].mean(0); w, V = np.linalg.eigh(np.cov((m.ca[:, :3] - c).T)); ax = V[:, 0]; has = lambda *k: np.array([any(q in d for q in k) for d in D])
    cy = has('RANBP2', 'NUP214'); 
    if (m.X[cy].mean(0) - c) @ ax < 0: ax = -ax
    ir = has('NUP205', 'NUP188', 'NUP155'); xf(m, rot_to(ax), c); z0 = m.X[ir][:, 2].mean(); m.X[:, 2] -= z0
    yc = has('NUP160', 'NUP133', 'NUP107', 'NUP96', 'NUP85', 'NUP43', 'NUP37', 'SEC13', 'SEH1')
    g = np.full(len(D), 0); g[yc] = 1; r = np.random.default_rng(2); ch, u = ids(m.C); g[yc & (ch % 3 == 0)] = 2; g[yc & (ch % 5 == 0)] = 3; g[ir] = 4; g[ir & (ch % 2 == 0)] = 5; g[has('NUP93', 'NUP35')] = 3; g[has('P62', 'P54', 'P58')] = 6; g[has('RANBP2', 'NUP214', 'NUP88', 'NUP98')] = 7; g[has('GLYCOPROTEIN 210', 'NDC1')] = 8
    # keep the half facing away from the cut (local +y is the viewer side): a true cross-section
    k = m.X[:, 1] < 6.0; m.X = m.X[k]; m.C = m.C[k]; m.D = m.D[k]; m.N = m.N[k]; g = g[k]
    pal = ['#CFC4B2', '#EFE8DA', '#E3D8C6', '#E2937C', '#B9A795', '#A8968A', '#D98C76', '#F2C9A6', '#C7B79C']; return m, g, [lin(c) for c in pal], dict(src='7R5J')
# ---- added for v4: ER membrane machines, γ-tubulin ring, nucleophosmin, real clathrin lattice edge, turning part of ATP synthase
def memsp(id_, nt, asm=None):
    def fn():
        m = membrane(load(id_, assembly=asm)); up = (m.X[:, 2] > 1.6).sum() - (m.X[:, 2] < -1.6).sum()
        if up < 0: flip(m)
        g, p = chain_tint(m); return m, g, p, dict(mono=1, src=id_)
    return fn, dict(ntri=(nt, max(420, nt // 7)))
S['emc'] = memsp('6WW7', 5200); S['ip3r'] = memsp('6DQJ', 9000); S['soat'] = memsp('6P2P', 3600); S['npm1'] = mono('2P1B', (2600, 420))
@sp('gturc', ntri=(12000, 1600))
def _():
    m = load('6V6S'); gt = np.array([bool(re.search('Tubulin gamma', d, re.I)) for d in m.D]); c = m.X[gt].mean(0); w, V = np.linalg.eigh(np.cov((m.X[gt] - c).T)); ax = V[:, 0]
    if (m.X[~gt].mean(0) - c) @ ax > 0: ax = -ax
    xf(m, rot_to(ax), c); act = np.array([bool(re.search('actin', d, re.I)) for d in m.D]); return m, np.where(gt, 0, np.where(act, 2, 1)), [[1.12] * 3, [.88] * 3, [1.0] * 3], dict(mono=1, src='6V6S')
@sp('clath', ntri=(5200, 800), sig=.42, sp=.2, vol=.135)
def _():
    m = load('1XI4'); hc = np.array(['heavy' in d for d in m.D]); hub = m.X[hc & (m.N > 1570) & (m.N < 1596)]; ch = m.C[hc & (m.N > 1570) & (m.N < 1596)]; H = np.array([hub[ch == c].mean(0) for c in sorted(set(ch))])
    from scipy.cluster.hierarchy import fcluster, linkage
    lab = fcluster(linkage(H, 'average'), 7.0, 'distance'); Hc = np.array([H[lab == k].mean(0) for k in sorted(set(lab))]); D = np.linalg.norm(Hc[:, None] - Hc[None], axis=2); np.fill_diagonal(D, 99); best = None
    for i in range(len(Hc)):
        for j in range(i):
            if D[i, j] < 23:
                c = (Hc[i] + Hc[j]) / 2; e = (Hc[j] - Hc[i]) / D[i, j]; q = m.X - c; t = q @ e; r = np.linalg.norm(q - t[:, None] * e, axis=1); k = (r < 5.2) & (abs(t) < D[i, j] / 2 - .1) & ~(hc & (m.N < 520)); n = k.sum()
                if best is None or n > best[0]: best = (n, k, c, e, D[i, j])
    n, k, c, e, L = best; x = c - (c @ e) * e; x /= np.linalg.norm(x); y = np.cross(e, x); R = np.stack([x, y, e]); print('clathrin: hubs', len(Hc), 'edge', round(L, 2), 'nm, atoms', n)
    m.X = m.X[k]; m.C = m.C[k]; m.D = m.D[k]; m.N = m.N[k]; m.ca = m.ca[:1]; hck = hc[k]; xf(m, R, c); return m, np.where(hck, 0, 1), [[1.0] * 3, [.80] * 3], dict(mono=1, src='1XI4', edge=float(L))
def atp_part(rotor):
    def fn():
        m, g, pal, info = S['atps_all'][0](); rx = re.compile('gamma|delta|epsilon|complex subunit C|subunit c|lipid-binding', re.I); rot = np.array([bool(rx.search(d)) and not re.search('subunit O', d) for d in m.D]); c = m.X[rot & (np.abs(m.X[:, 2]) < 3)].mean(0); k = rot if rotor else ~rot
        m.X = m.X[k] - np.array([c[0], c[1], 0]); m.C = m.C[k]; m.D = m.D[k]; m.N = m.N[k]; m.ca = m.ca[:1]; print('rotor' if rotor else 'stator', sorted(set(m.D))[:14], 'axis offset', c.round(2)); return m, np.asarray(g)[k], pal, info
    return fn
S['atps_all'] = S['atps']; S['atps'] = (atp_part(False), dict(ntri=(13000, 1800))); S['rotor'] = (atp_part(True), dict(ntri=(4600, 700)))
# ---- compartment-correct proteins added for v4 (all human unless the PDB entry says otherwise)
for key, id_, nt in [('sod2', '1LUV', 2200), ('aldh2', '1O05', 4200), ('fum', '5UPP', 3800), ('tfp', '6DV2', 6500), ('thio', '2IBW', 3600), ('clpp', '1TG6', 3800), ('cytc', '3ZCF', 1100), ('ak2', '2C9Y', 1400), ('miro', '5KTY', 2000),
    ('acaa', '2IIK', 2800), ('grp94', '2O1U', 4400), ('calr', '3O0W', 1500), ('erp57', '3F8U', 4600), ('cyp', '1W0E', 2200), ('trapp', '7E2C', 7000), ('sf3b', '5IFE', 5600), ('ejc', '2J0S', 3000), ('pol1', '7OB9', 9000),
    ('fbl', '2IPX', 1400), ('nono', '5IFM', 3600), ('hnrnp', '1HA1', 1400), ('pabp', '1CVJ', 1800), ('mtor', '6BCX', 11000), ('igg', '1HZH', 4600), ('tf', '3QYT', 2800)]: S[key] = mono(id_, (nt, 420))
S['linc'] = mono('4DXT', (3200, 420))
@sp('dnm', ntri=(6800, 900))
def _():
    """two dynamins joined through their stalks, as they stand in the collar around a neck: 6DLU, helix axis at (30.4, 30.4) nm, 23.68 degrees and 0.635 nm per dimer; local z points away from the neck, local x along it"""
    m = load('6DLU'); ax, k = np.array([30.4, 30.4, 0.]), 12; a = k * np.radians(23.68); c, s = np.cos(a), np.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); p = m.C == 'P'; m.X[p] = (m.X[p] - ax) @ R.T + ax + [0, 0, k * .635]
    st = ((m.N >= 321) & (m.N <= 499)) | ((m.N >= 643) & (m.N <= 708)); o = m.X[st].mean(0); u = o - ax; u[2] = 0; print('dynamin: stalks', np.linalg.norm(u).round(2), 'nm from the axis'); u /= np.linalg.norm(u); m.ca = m.ca[:1]; xf(m, np.array([[0, 0, 1.], [u[1], -u[0], 0], u]), o); g, p = chain_tint(m, .2); return m, g, p, dict(mono=1, src='6DLU')
S['pabp'] = mono('1CVJ', (1800, 420), keep=lambda c, d, n, r: c in ('A', 'M', 'A-1', 'M-1')); S['ejc'] = mono('2J0S', (3000, 420))
for key, id_, nt in [('sdh', '8GS8', 4600), ('tim22', '7CGP', 5200), ('mcu', '6WDN', 5600), ('abcd1', '7SHN', 5200), ('spc', '7P2P', 3200), ('dgat', '6VP0', 3600), ('npc1', '6W5S', 5000), ('trpml', '5WJ5', 5600), ('clc7', '7JM7', 5400), ('seipin', '6DS5', 6000)]: S[key] = memsp(id_, nt)
@sp('tfr', ntri=(5200, 420))
def _():
    m = load('1CX8', keep=lambda c, d, n, r: c in ('A', 'B')); g, u = ids(m.C); c = m.X.mean(0); lo = np.mean([m.X[g == k][np.argsort(m.N[g == k])[:60]].mean(0) for k in range(len(u))], 0); xf(m, rot_to(c - lo), lo); g, p = chain_tint(m, .2); return m, g, p, dict(mono=1, src='1CX8')
@sp('gtusc', ntri=(5200, 420))
def _():
    m = load('6V6S'); names = sorted(set(zip(m.C, m.D))); gt = [c for c, d in names if re.search('Tubulin gamma', d, re.I)]; g2 = [c for c, d in names if re.search('complex component 2', d, re.I)]; g3 = [c for c, d in names if re.search('complex component 3', d, re.I)]; cen = {c: m.X[m.C == c].mean(0) for c, d in names}; a = g2[1]; b = min(g3, key=lambda c: np.linalg.norm(cen[c] - cen[a])); t = sorted(gt, key=lambda c: np.linalg.norm(cen[c] - (cen[a] + cen[b]) / 2))[:2]; k = np.isin(m.C, [a, b] + t); m.X = m.X[k]; m.C = m.C[k]; m.D = m.D[k]; m.N = m.N[k]; m.ca = m.ca[:2]; m = pca(m); return m, np.where(np.isin(m.C, t), 0, 1), [[1.12] * 3, [.9] * 3], dict(mono=1, src='6V6S')
@sp('dot')
def _(): return None, None, [[1.0] * 3], dict(mono=1, src='')
def run(key):
    t = time.time()
    try:
        if key == 'dot':
            i = np.arange(162) + .5; ph = np.arccos(1 - 2 * i / 162); th = np.pi * (1 + 5 ** .5) * i; v = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; from scipy.spatial import ConvexHull; h = ConvexHull(v); f = h.simplices.copy(); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fl = (n * v[f].mean(1)).sum(1) < 0; f[fl] = f[fl][:, ::-1]; M = dict(v=v.astype(np.float32), f=f.astype(np.int32), g=np.zeros(162, np.uint8), ao=np.ones(162, np.float32)); pickle.dump(dict(lods=[M, M], pal=[[1.] * 3], info=dict(mono=1, src='', radius=1.0, ext=[2, 2, 2], atoms=1)), open(f'{OUT}/dot.pkl', 'wb')); return 'dot'
        fn, k = S[key]; m, g, pal, info = fn(); L = surface(m, np.asarray(g), **k); info['radius'] = float(np.linalg.norm(L[0]['v'], axis=1).max()); info['ext'] = (L[0]['v'].max(0) - L[0]['v'].min(0)).round(1).tolist(); info['atoms'] = len(m.X)
        pickle.dump(dict(lods=L, pal=[list(map(float, c if not isinstance(c, str) else lin(c))) for c in pal], info=info), open(f'{OUT}/{key}.pkl', 'wb')); return f"{key}: {len(m.X)} atoms, tris {[len(l['f']) for l in L]}, ext {info['ext']}, {time.time()-t:.0f}s"
    except Exception as e: return f'{key}: FAIL {e} ' + traceback.format_exc()[-300:].replace('\n', ' ')
if __name__ == '__main__':
    todo = sys.argv[1:] or [k for k in S if k != 'atps_all' and not os.path.exists(f'{OUT}/{k}.pkl')]
    with Pool(2) as p:
        for r in p.imap_unordered(run, todo): print(r, flush=True)
