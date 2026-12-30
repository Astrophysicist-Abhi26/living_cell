# scene8.py — fills the real slab of HeLa cell with molecules. Membranes, pores, microtubules, centrioles, ribosomes and vesicles sit where the scan shows them.
from core8 import *
import time, sys
T0 = time.time()
def log(*a): print(f'{time.time() - T0:6.1f}s', *a, flush=True)
LIVE = dict(); MIX = json.load(open('mix.json'))
# ================================================================ colours: one hue family per job, tan membranes
TAN = col('#D9C6A0')[0]
ERM = col('#F2E0B8', '#F6CBA8', '#D2BECE', '#E9E6AE', '#F1E8D4', '#E7D3B0'); ERW = [5, 4, 3.5, 2, 3, 3]; ERL = col('#E6381E', '#2E6EEE', '#F08C24', '#2CA894', '#E4B324', '#8C42D6', '#9CC02A')
RBO = col('#DCC2A2', '#DBC6C2', '#CBAE94', '#EBD6B8', '#CDB4BC'); POLY = col('#4CB8FC', '#7FD0FA', '#38A4F2')
MTC_ = col('#D8C8A2')[0]; GOLD = col('#DDA41E', '#EBC244', '#B07F16'); CENC = col('#DDCFAE')[0]; ACT = col('#E4D6AC', '#DCCB9A', '#EADFBE')
MAT = col('#3179F8', '#2154E6', '#4ABBFA', '#42D4F2', '#2D90F0', '#6E44EA', '#CC40CE', '#1D3CD0', '#59A6FF'); MIM = col('#4198FA', '#2D70F4', '#63C6FC')
NBLU = [col('#2C8ADC', '#2478CC', '#3B9CE8'), col('#4C4CCB', '#4238B4', '#5E62DE'), col('#1FA39A', '#168A88', '#2ABBA0'), col('#2A62C8', '#2350B0', '#3676DA')]
SPK = col('#F2B254', '#F8CA70', '#E29E40'); MVBC = col('#42DCC2', '#30C292', '#C2E058', '#309FE4', '#F2B432', '#6FE8D6'); LYSC = col('#E63C1E', '#F2661E', '#F79C2A', '#B42414', '#D84A24')
ORNG = col('#F27C1E', '#F7A02C', '#E4581E'); BLUV = col('#2F62F4', '#7C54DC', '#4E46D6'); CLA = col('#F6D216', '#D6D422', '#EBBE12'); APC = col('#C09040', '#A87A30')
IFC = col('#A8884A', '#C4A25E', '#8E7038'); MRN = col('#F6F0DC')[0]; NRNA = col('#FF6A30', '#FF8A3A', '#F04A28'); EXB = col('#2F5EEA', '#3C8AF4', '#5E4EE2', '#2CBAEA', '#1F3EC4')
YG = col('#F4DC3C', '#C6DC50', '#F2E684', '#F7B733'); WHT = col('#F4EFE4', '#EDE4D4', '#FAF7F0'); SAL = col('#D09A84', '#B27C68', '#E0AE98'); CYN = col('#8FE4F4', '#5FD0EC', '#C4F2F8'); DNAC = col('#2FCDB0', '#46B2F2', '#7C74EE'); GLYC = col('#CFE6F2', '#E9F3F7', '#B7D9EC', '#F2EBDD')
FAM = dict(sugar=col('#D9A413', '#CB9118', '#E2B63E', '#B9861A', '#C79A2C'), trans=col('#B768E4', '#A04CD2', '#C98AE8', '#8F3FC4'), fold=col('#14A590', '#1F9288', '#3FB8A4', '#0E7F78'), skel=col('#C8B98A', '#B5A271', '#D6C9A0'), rna=col('#E08A2C', '#C96420', '#F0A04A', '#B8541C'), degr=col('#D9452A', '#E8663A', '#B93A22'), traffic=col('#F0C23C', '#E3B020', '#F6D468'), signal=col('#DA3C6E', '#C22A5A', '#EC6A92'), redox=col('#97AE22', '#AFC53A', '#7C9420'), rep=col('#2F88F4', '#2468D0', '#5AA6F8'), other=col('#A89A8C', '#8C9CB8'), mat=MAT,
           lumen=col('#E8486A', '#F26D7E', '#F59A8A', '#C93A78', '#FFB79A'), n_rna=col('#7A4A9E', '#8E3F72', '#64488E', '#9A5A3A', '#B0763A'), n_rep=col('#3E4F8E', '#54408E', '#33607E'), n_oth=col('#5E4470', '#46507A', '#7A4460'), n_big=col('#E0A23A', '#C98A2C'))
def famcol(species): return {k: None for k in species}
def crowdcol(tab): return lambda P, sp: np.array([pick(FAM[tab[i][2]], 1)[0] for i in sp], np.uint8) if len(sp) else np.zeros(0, np.uint8)
CUT0 = 2.0
# ================================================================ what lies where
PMf, ENV = FLD['pm'], FLD['env']; F_ = FLD; NEO = ENV - 22.; NIN = ENV + 22.                                   # NEO > 0: cytoplasm side of the outer nuclear membrane; NIN < 0: nucleoplasm
ORG = np.minimum.reduce([F_['om'], F_['body'], F_['gol'], F_['er'], F_['ves']]); CYTO = (PMf < -(HT + 2)) & (NEO > HT + 2) & (ORG > HT + 2); FREE = np.minimum(np.minimum(-PMf, NEO), ORG)      # distance to the nearest membrane from the cytosol
log('cytosol share of the slab', round(CYTO.mean(), 3))
MEMO = {}
def cont(f, prof, kd, c=TAN): q = [contour(p, prof, f, 4.2, c, C_MEM, kd) for p in contours(f)]; MEMO[f] = q; return q
pm_c = cont('pm', 'pm', 'pm'); ne_c = cont('ne', 'ne', 'ne'); er_c = cont('er', 'er', 'er'); gol_c = cont('gol', 'gol', 'golgi'); om_c = cont('om', 'om', 'om'); im_c = cont('im', 'im', 'im'); og_c = cont('body', 'org', 'lyso')
log('outlines', len(CT))
# ================================================================ microtubules: the scan's own paths, tubulin lattice from 3JAR (left-handed three-start helix with a seam)
def tangent(P): T = np.gradient(P, axis=0); return T / (np.linalg.norm(T, axis=1)[:, None] + 1e-9)
def rmf(q, up=(0, 0, 1.)):
    """frames that turn as little as possible along a path; the first normal is the one closest to up"""
    T = tangent(q); N = np.empty_like(T); v = np.asarray(up) - (np.asarray(up) @ T[0]) * T[0]
    if np.linalg.norm(v) < .1: v = np.array([1., 0, 0]) - T[0, 0] * T[0]
    N[0] = v / np.linalg.norm(v)
    for i in range(1, len(T)): v = N[i - 1] - (N[i - 1] @ T[i]) * T[i]; N[i] = v / np.linalg.norm(v)
    return T, N, np.cross(T, N)
r0 = INFO['tub']['ring']; LIVE['mt'] = []; nmt = 0; MTS = []
CEN = [dict(c=np.array(c['c']), a=np.array(c['a']) / np.linalg.norm(c['a']), r=c['r'], L=c['L']) for c in GEO['cent']]
for mi, m in enumerate(GEO['mt']):
    p = np.array(m['p']); main = mi == 0
    if main:                                                                                                    # the long one runs in the plane of the cut: laid 14 nm below it, so that the motors on it can be seen
        zz = np.interp(np.array(GEO['mt0'])[:, 0], *[np.array(q)[np.argsort(p[:, 0])] for q in (p[:, 0], p[:, 2])]); p = np.array(GEO['mt0']); log('main microtubule', len(p) * 8, 'nm; moved in depth by at most', round(float(np.abs(zz + 15.5).max())), 'nm, median', round(float(np.median(np.abs(zz + 15.5)))))
    p = spline(p, 4.); q = resample(p, 1.0); keepz = q[:, 2] < 30; q = q[keepz] if not main else q
    if len(q) < 40: continue
    T, N, B = rmf(q); L = len(q); live = main; end = L - 91 if live else L; ph0 = []; MTS.append(q)
    for i in range(13):
        ph = i / 13 * 2 * np.pi + .24; s = np.arange(2 + (-i * .944) % 8.2, end - 3, 8.2); ax_ = np.arange(L); ip = lambda A: np.stack([np.interp(s, ax_, A[:, k_]) for k_ in range(3)], 1); rad = ip(N) * math.cos(ph - math.pi / 2) + ip(B) * math.sin(ph - math.pi / 2)
        if main: rad = np.cross(ip(T), np.array([0, 0, 1.])) * -1; rad /= np.linalg.norm(rad, axis=1)[:, None]; b_ = np.cross(ip(T), rad); rad = rad * math.cos(ph) + b_ * math.sin(ph)      # same start as in live.js
        P = ip(q) + rad * r0; k = (P[:, 2] < CUT0) & (P[:, 2] > -92) if not main else np.ones(len(P), bool); add('tub', P[k], frame(ip(T)[k], rad[k]), MTC_, C_MT, 'mt'); nmt += k.sum(); ph0.append(round(float(s[-1] + 8.2 - (end - 1)), 3))
    occ(q[::9][q[::9][:, 2] < 14], 13.6)
    if main:
        ph = 3 / 13 * 2 * np.pi + .24; sk = np.arange(2 + (-3 * .944) % 8.2, L - 3, 8.2); ipf = lambda A: np.stack([np.interp(sk, np.arange(L), A[:, k_]) for k_ in range(3)], 1); Tf = tangent(q); Nf = np.stack([-Tf[:, 1], Tf[:, 0], np.zeros(L)], 1); Nf /= np.linalg.norm(Nf, axis=1)[:, None]; Bf = np.cross(Tf, Nf); trk = ipf(q) + (ipf(Nf) * math.cos(ph) + ipf(Bf) * math.sin(ph)) * r0
        LIVE['mt'].append(dict(p=q[::8].round(1).tolist(), cen=True, tip=q[-92:][::4].round(1).tolist(), tip0=ph0, trk=trk.round(2).tolist())); up = trk; sd_ = np.stack([-np.gradient(up[:, 1]), np.gradient(up[:, 0]), np.zeros(len(up))], 1); sd_ /= np.linalg.norm(sd_, axis=1)[:, None] + 1e-9
        occ(up[::2] + [0, 0, 7.5], 9.5); occ(up[::3] + [0, 0, 17], 14); [occ(up[::2] + sd_[::2] * w_ + [0, 0, 3], 9) for w_ in (-20, 20)]; MAIN = q
log('microtubules', len(MTS), 'tubulin dimers', nmt)
# ================================================================ centrioles: nine triplets each (A tubule 13, B and C 10 protofilaments), at the measured place, tilt and length
def triplets(c, a, r, L, phase, lean, z0=-125):
    a = a / np.linalg.norm(a); x = np.cross(a, [0, 1., 0]); x /= np.linalg.norm(x); y = np.cross(a, x); ps, zs, xs_ = [], [], []; s0 = np.arange(-L / 2 + 4, L / 2 - 2, 8.1); nt = 3
    for k in range(9):
        an = phase + k / 9 * 2 * np.pi; er = x * math.cos(an) + y * math.sin(an); et = -x * math.sin(an) + y * math.cos(an); tw = math.radians(42); d = lean * et * math.cos(tw) + er * math.sin(tw)
        for j in range(nt):
            o = c + er * (r - 31) + d * (j * 19.6); base = math.atan2(-(d @ y), -(d @ x))
            for i in range(13):
                if j and (i <= 1 or i >= 12): continue
                f = base + i / 13 * 2 * np.pi; u = x * math.cos(f) + y * math.sin(f); s = s0 + (-i * .944) % 8.1; P = o + u * r0 + s[:, None] * a; ps.append(P); zs.append(np.repeat(a[None], len(P), 0)); xs_.append(np.repeat(u[None], len(P), 0))
    P, Z, X = np.concatenate(ps), np.concatenate(zs), np.concatenate(xs_); k = (P[:, 2] < CUT0) & (P[:, 2] > z0); return P[k], Z[k], X[k], x, y
PH = json.load(open('phase.json')) if __import__('os').path.exists('phase.json') else dict(phase=0., lean=1)
A_ = CEN[0]; P, Z, X, ex, ey = triplets(A_['c'], A_['a'], A_['r'], A_['L'], PH['phase'], PH['lean']); add('tub', P, frame(Z, X), CENC, C_CENTRO, 'centriole'); occ(P[::2], 4.6); LIVE['cen'] = [A_['c'].round(1).tolist(), A_['a'].round(4).tolist(), A_['r'], A_['L']]; log('mother centriole', len(P))
def axpt(c, a, z): return c + a * ((z - c[2]) / a[2])
cc0 = axpt(A_['c'], A_['a'], 0.); DC = PH.get('daughter')
if DC:
    c_, a_ = np.array(DC['c']), np.array(DC['a']); P, Z, X, _, _ = triplets(c_, a_, DC['r'], DC['L'], .2, PH['lean']); k = tryocc(P, 3.6, 0., insert=False); add('tub', P[k], frame(Z[k], X[k]), CENC, C_CENTRO, 'procentriole'); occ(P[k][::2], 4.6); log('new centriole', k.sum()); LIVE['cen2'] = [c_.round(1).tolist(), a_.round(4).tolist(), DC['r'], DC['L']]
if DC:                                                                                                          # the new centriole is built on a cartwheel: SAS-6 hubs with nine spokes
    x_ = np.cross(a_, [0, 1., 0]); x_ /= np.linalg.norm(x_); y_ = np.cross(a_, x_)
    for s_ in np.arange(-66, 67, 16.5):
        o = c_ + a_ * s_; f = np.linspace(0, 2 * np.pi, 19); q = o + 11 * (np.cos(f)[:, None] * x_ + np.sin(f)[:, None] * y_)
        for g in np.split(q, np.where(np.diff((q[:, 2] < 0).astype(int)) != 0)[0] + 1):
            if len(g) > 1 and g[:, 2].max() < 0: tube(g, 1.9, YG[2], C_CENTRO, 0, kd='cartwheel')
        for k in range(9):
            a__ = .2 + k / 9 * 2 * np.pi; u = np.linspace(11, 60, 9)[:, None]; q = o + u * (x_ * math.cos(a__) + y_ * math.sin(a__))
            if q[:, 2].max() < 1 and q[:, 2].min() > -90: tube(q, [1.7, 1.5, 1.5, 1.5, 1.6, 2.0, 2.6, 3.2, 2.4], np.r_[np.full(6, YG[2]), GOLD[1], GOLD[1]], C_CENTRO, 0, kd='cartwheel'); occ(q, 2)
def cdist(P): r = P - A_['c']; ax = r @ A_['a']; rad = np.sqrt(np.maximum((r ** 2).sum(1) - ax ** 2, 0)); return np.hypot(np.maximum(rad - 122, 0), np.maximum(np.abs(ax) - A_['L'] / 2, 0)), rad
n = 90000; a = R.uniform(0, 2 * np.pi, n); q = 118 + 150 * R.random(n) ** 1.6; z = -2 - 66 * R.random(n) ** 1.2; P = np.c_[cc0[0] + q * np.cos(a), cc0[1] + q * np.sin(a), z]; d_, rad = cdist(P); k = (rad > 116) & (R.random(n) < np.exp(-d_ / 62)) & (val(FREE, P) > 6); P = P[k]                                              # pericentriolar matrix around the mother centriole, some of it inside the barrel
a = R.uniform(0, 2 * np.pi, 4000); q = 62 * np.sqrt(R.random(4000)); Pi = np.c_[cc0[0] + q * np.cos(a), cc0[1] + q * np.sin(a), -4 - 50 * R.random(4000)]; P = np.r_[P, Pi]; SPN = ['gtusc', 'p1433', 'bcat', 'cam', 'csn']; sp_ = R.choice(5, len(P), p=[.30, .26, .18, .14, .12]); k = tryocc(P, np.array([4.6, 3.0, 3.2, 2.1, 5.2])[sp_], .1, 3600); P, sp_ = P[k], sp_[k]
[add(SPN[j], P[sp_ == j], None, pick(GOLD, (sp_ == j).sum()), C_CENTRO, 'pcm', .92) for j in range(5)]
for _ in range(210):
    a = R.uniform(0, 6.283); d0 = np.array([math.cos(a), math.sin(a), 0]); p0 = cc0 + d0 * 124 + [0, 0, R.uniform(-40, -3)]; tube(spline(coil(p0, d0 + R.normal(0, .5, 3) * [1, 1, .3], R.integers(5, 10), 7.5, 3.0, lambda q: q[2] < 0), 7), .75, pick(GOLD, 1)[0], C_CENTRO, 2, kd='pcm')
q0 = MAIN[0]; add('gturc', q0 - tangent(MAIN)[0] * 5, frame(tangent(MAIN)[0]), GOLD[0], C_CENTRO, 'gturc', .92); log('centrosome matrix', len(P))
exec(open('scene8b.py').read())
