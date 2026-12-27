# scene3.py — nucleus, plasma membrane, junction, cytoskeleton, polysomes, soups, export (runs inside scene2.py)
# ================================================================ nucleus: chromatin territories, nucleolus, speckles, nuclear bodies
NUO = np.array([-560., -245.]); an = lambda P: np.arctan2(P[:, 1] - NUO[1], P[:, 0] - NUO[0])
def nuo_r(t): return 168 + 20 * np.sin(2 * t + .7) + 13 * np.sin(3 * t + 2.1) + 8 * np.sin(5 * t + .4) + 4 * np.sin(11 * t + 1.9)
def nuo_d(P): return np.hypot(P[:, 0] - NUO[0], P[:, 1] - NUO[1]) - nuo_r(an(P))
SPKS = [((-270., 95.), 62, 40, .3), ((-640., 70.), 50, 34, 1.1), ((-250., -330.), 54, 42, 2.0), ((-420., -455.), 44, 32, .1), ((-775., -60.), 38, 30, 1.5)]; BODY = [((-490., 120.), 27), ((-178., -190.), 25), ((-700., -430.), 22)]
def spk_d(P): return np.min([np.hypot(((P[:, 0] - c[0]) * math.cos(a) + (P[:, 1] - c[1]) * math.sin(a)) / rx, (-(P[:, 0] - c[0]) * math.sin(a) + (P[:, 1] - c[1]) * math.cos(a)) / ry) - 1 for c, rx, ry, a in SPKS], 0) * 40
def body_d(P): return np.min([np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - r for c, r in BODY], 0)
def pore_d(P): return np.min([np.where(((P[:, 0] - NC[0]) * math.cos(a) + (P[:, 1] - NC[1]) * math.sin(a)) > 300, np.abs(-(P[:, 0] - NC[0]) * math.sin(a) + (P[:, 1] - NC[1]) * math.cos(a)) - 20 - np.clip(((P[:, 0] - NC[0]) * math.cos(a) + (P[:, 1] - NC[1]) * math.sin(a) - 310) / 100, 0, 1) * 22, 99) for a in D['PORES']], 0)
nucin = lambda P: -bil(NUC, P[:, :2])
FCS = [((-600., -190.), 33), ((-500., -215.), 25), ((-610., -315.), 30), ((-505., -320.), 27), ((-675., -240.), 21)]; BN = 0
for c, r in FCS:
    c = np.array(c)
    for k in range(int(r * 1.5)): p0 = np.array([*(c + R.normal(0, r * .5, 2)), R.uniform(-26, -5)]); w = coil(p0, R.normal(size=3) * [1, 1, .3], 9, 6.5, 1.3, lambda q: np.hypot(*(q[:2] - c)) < r and -34 < q[2] < 1); w = spline(w, 3.4); tube(w, np.where(np.arange(len(w)) % 2, 1.7, 1.1), pick(FCP, 1, [4, 1, 3, 1.4])[0], C_RNA, 0, kd='fc')
    a = R.uniform(0, 6.283, 900); rr = r * np.sqrt(R.random(900)); P = np.c_[c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), R.uniform(-30, 0, 900)]; Pp = P[tryocc(P, 6.6, 0., 4)]; add('pol1', Pp, None, pick(FCP[1:], len(Pp)), C_RNA, 'pol1', .95); P = P[tryocc(P, 2.9, .1, int(r * r * .09))]; k = tryocc(P[::9], 6.5, 0., 4, False) if False else np.zeros(len(P), bool); add('fbl', P, None, pick(FCP, len(P), [2, 4, 2, 3]), C_NUCSOUP, 'fc', 1.12)
    for k in range(int(r * 3.4)):                                                                                                       # dense fibrillar component: arcs of nascent rRNA around each centre
        rr = r + 4 + 36 * R.random() ** 1.2; a0 = R.uniform(0, 6.283); L = R.uniform(40, 130) / rr; u = np.linspace(0, 1, max(5, int(L * rr / 3.7))); th = a0 + L * u; rw = rr + 2.6 * np.sin(u * 7 + a0 * 5) + R.normal(0, 1.2) + u * R.normal(0, 5); z = R.uniform(-30, 0) + 2.5 * np.sin(u * 5 + a0); q = np.c_[c[0] + rw * np.cos(th) * 1.05, c[1] + rw * np.sin(th), np.minimum(z, 1)]
        if (nuo_d(q) < -8).all() and all(np.hypot(q[:, 0] - d[0], q[:, 1] - d[1]).min() > e + 2 for d, e in FCS): tube(q, np.where(np.arange(len(q)) % 2, 1.85, 1.0), pick(DFC, 1, [5, 3.4, 2.4])[0], C_RNA, 0, kd='dfc'); occ(q[::2], 2.2)
dfcd = lambda P: np.min([np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - r for c, r in FCS], 0); Gm = np.c_[GX.ravel(), GY.ravel()]; near = (np.abs(GX - NUO[0]) < 240) & (np.abs(GY - NUO[1]) < 240); GCm = np.zeros(SH, bool); GCm[near] = nuo_d(np.c_[GX[near], GY[near]]) < -4
gcol = lambda P, sp: np.where((np.sin(P[:, 0] / 41 + 1.3 * np.sin(P[:, 1] / 37)) + np.sin(P[:, 1] / 33 + 1.1) * .8 + R.normal(0, .8, len(P))) > .1, pick(NOLR, len(P)), pick(NOLO, len(P)))
log('granular', fill(GCm, lambda P, r: (nuo_d(P) < -r * .6) & (dfcd(P) > 26 + r * .5), ['lsu', 'ssu'], None, .0050, (-42, -9), C_RIBO, 'preribo', .1, .60, [3, 3], None, 1.1, 14, .84, .96, gcol), fill(GCm, lambda P, r: (nuo_d(P) < -r * .3) & (dfcd(P) > 2), ['npm1', 'fbl', 'hnrnp'], None, .034, (-46, -.5), C_NUCSOUP, '', .05, .76, [8, 1.4, .8], None, 1.5, 14, .95, 1.2, gcol))
for c, rx, ry, a in SPKS:                                                                                                             # nuclear speckles: spliceosomes and SR proteins
    n = 5200; r_ = np.sqrt(R.random(n)) * 1.16; t = R.uniform(0, 6.283, n); u, v = rx * r_ * np.cos(t), ry * r_ * np.sin(t); P = np.c_[c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a), R.uniform(-34, 1, n)]; keep = R.random(n) < np.clip((1.16 - r_) / .3, .06, 1); P = P[keep]; q = P[tryocc(P, 9.5, 0., 3)]; add('splice', q, None, pick(SPK, len(q)), C_NUCSOUP, 'speckle', .72)
    P = P[tryocc(P, 3.7, .1, int(rx * ry * .15))]; k = R.integers(0, 4, len(P)); [add(['sf3b', 'ejc', 'ejc', 'hnrnp'][j], P[k == j], None, pick(SPK, (k == j).sum(), [4, 3, 2]), C_NUCSOUP, 'speckle', [.62, .92, .85, 1.15][j]) for j in range(4)]
for c, r in BODY: n = 900; t = R.uniform(0, 6.283, n); r_ = r - R.random(n) * 11; P = np.c_[c[0] + r_ * np.cos(t), c[1] + r_ * np.sin(t), R.uniform(-22, 1, n)]; P = P[tryocc(P, 3.0, 0., int(r * 5))]; add('nono', P, None, pick(YG[[0, 3]], len(P)), C_NUCSOUP, 'nbody', .9); n = 1500; t = R.uniform(0, 6.283, n); r_ = (r - 12) * np.sqrt(R.random(n)); P = np.c_[c[0] + r_ * np.cos(t), c[1] + r_ * np.sin(t), R.uniform(-30, -1, n)]; P = P[tryocc(P, 3.0, 0., int(r * 5))]; k = R.random(len(P)) < .7; add('nono', P[k], None, pick(YG[[0, 3]], k.sum()), C_NUCSOUP, 'nbody', .9); add('hnrnp', P[~k], None, pick(SPK, (~k).sum()), C_NUCSOUP, 'nbody', 1.1)
log('nucleolus, speckles')
# transcripts: polymerase, spliceosome and beaded RNA chains
LIVE['gene'] = []                                                                                                                         # five genes the page transcribes live: a stretch of naked DNA with room around it
for t in range(4000):
    if len(LIVE['gene']) >= 5: break
    p = NC + R.uniform(-340, 340, 2); a = R.uniform(0, 6.283); w = coil([*p, -5], [math.cos(a), math.sin(a), 0], 13, 11, 5.0, lambda q: -9 < q[2] < -2); w = spline(w, 5)
    if nucin(w).min() < 70 or nuo_d(w).min() < 34 or spk_d(w).min() < 24 or body_d(w).min() < 24 or pore_d(w).min() < 26 or not tryocc(w, 14, 0., insert=False).all(): continue
    tube(w, 1.05, col('#7FE3F2')[0], C_CHROM, 1, kd='dna'); occ(w[::2], 9); LIVE['gene'].append(w.round(1).tolist())
LIVE['genes'] = []; tr = 0
for t in range(900):
    if tr >= 17: break
    p = NC + R.uniform(-390, 390, 2); q = np.array([[*p, 0]])
    if nucin(q)[0] < 46 or nuo_d(q)[0] < 26 or spk_d(q)[0] < 14 or body_d(q)[0] < 14 or pore_d(q)[0] < 14 or not tryocc([[*p, -8]], 13, 0., insert=False)[0]: continue
    tr += 1; add('pol2', [[*p, -9]], None, pick(np.array([col('#F08A2A')[0], col('#F4B030')[0]]), 1), C_RNA, 'pol2'); occ([[*p, -9]], 8); w = coil([*p, -4], [*R.normal(size=2), 0], R.integers(7, 13), 9.5, 2.0, lambda q: -14 < q[2] < 4 and nucin(q[None])[0] > 24 and nuo_d(q[None])[0] > 6); w = spline(w, 4.6); m = len(w); tube(w, np.where(np.arange(m) % 2, 1.9, 1.3), pick(NRNA, 1)[0], C_RNA, 0, kd='rna'); occ(w[::2], 3); j = np.arange(3, m, R.integers(3, 5)); add('ejc', w[j] + R.normal(0, 3, (len(j), 3)) * [1, 1, .3], None, pick(YG, len(j)), C_RNA, 'rnp', .85); j = R.integers(m // 2, m); add('splice', w[j] + [0, 0, -4], None, pick(YG, 1), C_RNA, 'splice', .62); LIVE['genes'].append([*p.round(1).tolist()])
P = np.c_[NC + R.uniform(-400, 400, (900, 2)), R.uniform(-10, -4, 900)]; P = P[(nucin(P) > 40) & (nuo_d(P) > 16) & (spk_d(P) > 12) & (body_d(P) > 12) & (pore_d(P) > 8)]; P = P[tryocc(P, 7.0, .2, 16)]; add('cohesin', P, None, pick(YG[[0, 3]], len(P)), C_NUCSOUP, '', .95)
# chromatin: each territory gets one colour family; fibres are chains of nucleosomes joined by linker DNA
S = []
for t in range(30000):
    q = NC + R.uniform(-430, 430, 2)
    if np.hypot(*(q - NC)) < 424 and all(np.hypot(*(q - s)) > 74 for s in S): S.append(q)
S = np.array(S); fam = np.array([1 if R.random() < (.55 if (430 - np.hypot(*(s - NC)) < 70 or abs(nuo_d(np.array([[*s, 0]]))[0]) < 60) else .12) else R.choice([0, 0, 0, 2, 3]) for s in S]); STr = cKDTree(S)
def family(P): w = P[:, :2] + 13 * np.c_[np.sin(P[:, 1] / 17 + 1), np.sin(P[:, 0] / 19)] + 6 * np.c_[np.sin(P[:, 1] / 7), np.sin(P[:, 0] / 6 + 2)]; return fam[STr.query(w)[1]]
free = lambda P, m=0.: (nucin(P) > 13 + m) & (nuo_d(P) > 3 + m) & (spk_d(P) > 1 + m) & (body_d(P) > m) & ((pore_d(P) > -4) | (P[:, 2] < -33))
NP, NQ, NCc = [], [], []; tot = 0
for t in range(5200):
    a = R.uniform(0, 6.283); r_ = 428 * math.sqrt(R.random()); p = np.array([NC[0] + r_ * math.cos(a), NC[1] + r_ * math.sin(a), -5 - 44 * R.random() ** 1.25])
    if not free(p[None])[0]: continue
    d = R.normal(size=3) * [1, 1, .35]; d /= np.linalg.norm(d); ch = []
    for k in range(R.integers(8, 34)):
        for tt in range(11):
            e = d * 1.0 + R.normal(size=3) * [.95, .95, .5]; e /= np.linalg.norm(e); q = p + e * R.uniform(9.6, 11.6)
            if -52 < q[2] < -3.4 and free(q[None])[0] and tryocc(q[None], 4.55, 0.)[0]: ch.append((q, e)); p, d = q, e; break
        else: break
    if len(ch) > 2:
        P = np.array([c[0] for c in ch]); E = np.array([c[1] for c in ch]); f = family(P); ax = np.cross(E, R.normal(size=(len(P), 3))); q = frame(ax, E); c = np.array([pick(NBLU[i], 1, [4, 3, 3])[0] for i in f]); NP.append(P); NQ.append(q); NCc.append(c); tot += len(P)
        s = np.cross(ax / np.linalg.norm(ax, axis=1)[:, None], E); w = np.empty((2 * len(P), 3)); w[0::2] = P - E * 3.2 + s * 3.6; w[1::2] = P + E * 3.2 - s * 3.6; L = w[1:-1].reshape(-1, 2, 3)
        TB.append((L[:, 0], L[:, 1], np.full(len(L), 1.05), np.full(len(L), 1.05), c[1:], np.full(len(L), C_CHROM | 16, np.uint8), R.integers(0, 250, len(L)).astype(np.uint8), c[1:], np.full(len(L), kind('dna'), np.uint8)))
    if tot > 9000: break
add('nuc', np.concatenate(NP), np.concatenate(NQ), np.concatenate(NCc), C_CHROM, 'nucleosome')
def superhelix(w, a, pitch, r, c, st=1):
    """a DNA rope wound around a wandering axis, like the curled fibres of an open chromatin domain"""
    q = resample(chaikin(w, 3), .95); T = tangent(q); N = np.cross(T, [0.13, .21, 1.]); N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N); ph = np.arange(len(q)) * .95 / pitch * 2 * np.pi; u = np.minimum(1, np.minimum(np.arange(len(q)), np.arange(len(q))[::-1]) / 6.); q = q + (N * np.cos(ph)[:, None] + B * np.sin(ph)[:, None]) * (a * u)[:, None]; tube(q, r, c, C_CHROM, st, kd='dna')
nl = 0
for t in range(2600):                                                                                                                 # curled fibres lying on top of the territories
    if nl >= 215: break
    a = R.uniform(0, 6.283); r_ = 420 * math.sqrt(R.random()); p = np.array([NC[0] + r_ * math.cos(a), NC[1] + r_ * math.sin(a), R.uniform(-9, -3)])
    if not free(p[None], 6)[0] or pore_d(p[None])[0] < 0: continue
    f = family(p[None])[0]; cc = {0: DNAC[1], 1: DNAC[2], 2: DNAC[0], 3: DNAC[1]}[f] if R.random() < .7 else DNAC[0]; w = coil(p, [math.cos(t), math.sin(t), 0], R.integers(4, 11), 8.0, .9, lambda q: -11 < q[2] < -1 and free(q[None], 2)[0]); nl += 1; superhelix(w, R.uniform(2.6, 4.6), R.uniform(6.5, 9.5), 1.05, cc)
NUm = INNUC; ncol = np.r_[col('#8A5CF0', '#C06AE8', '#F07AB4', '#4E7CF4', '#38B8D8', '#F06A5A'), YG[1:3]]
log('chromatin', tot, 'soup', fill(NUm, lambda P, r: free(P, r * .7), ['ran', 'pcna', 'impab', 'pp2a', 'hnrnp', 'nono', 'crm1', 'ejc'], ncol, .0052, (-40, 1), C_NUCSOUP, '', .1, .66, [3, 4, 2, 1.5, 5, 2.4, 1, 2], [4, 3, 2.4, 3, 2.4, 1, 1, .8], 1.6, 12, .7, .95))
# ================================================================ plasma membrane and the junction with the neighbour cell
def zone(P):
    d = np.degrees(np.arctan2(P[:, 1] / D['A'][1], P[:, 0] / D['A'][0])); z = np.full(len(P), '', object); u = np.zeros(len(P))
    for i, (k, c, hw, v) in enumerate(D['ZONES']): q = np.abs(d - c) < hw - .2; z[q] = k; u[q] = (d[q] - c) / hw
    return z, u, d
GLYC = col('#CFE6F2', '#E9F3F7', '#B7D9EC', '#F2EBDD')
AJ = []
for (q, n), F, mine in ((PMQ, PM, True),):
    P, nn, u = stations(q, 9, 19); z, _, dg = zone(P); k = np.isin(z, ['', 'ecm']); inj = np.zeros(len(P), bool); out = k & ~inj; ju = k & inj
    ext = col('#F6CBA8', '#9FB0F4', '#D2BECE', '#6F8CF4', '#F2E0B8', '#7FD8EC')
    rim_studs(P[out], nn[out], ['insr', 'integ', 'nka', 'glut', 'gsec', 'tfr'], [(1.6, 1), (1.6, 1), (3, -1), (4, 0), (2, 1), (1.6, 1)], ext, None, C_EXT, '', -.8, 1, .9, 1.0, oc=.45); rim_studs(P[ju], nn[ju], ['nka', 'glut', 'gsec'], [(2, -1), (3, 0), (2, 1)], np.r_[ERM[:3], EXB[:2]], None, C_EXT, '', -.8, 1, .85, 1.0, oc=.5)
    for z0 in (-18, -40, -62): P, nn, u = stations(q, 20, 44); z, _, dg = zone(P); k = np.isin(z, ['', 'ecm']); add('integ', v3(P[k][::3], z0), frame(v3(nn[k][::3]), spin=R.uniform(0, 6.28, len(P[k][::3]))), pick(EXB, len(P[k][::3])), C_EXT, '', 1); add('gsec', v3(P[k][1::3], z0 + 6), frame(v3(nn[k][1::3])), pick(ext, len(P[k][1::3])), C_EXT, '', 1); add('insr', v3(P[k][2::3], z0 + 3), frame(v3(nn[k][2::3])), pick(EXB, len(P[k][2::3])), C_EXT, '', .95)
    if mine:                                                                                                                          # glycocalyx sugars outside, where there is no neighbour
        P, nn, u = stations(q, 5, 11); _, _, dg = zone(P); k = np.ones(len(P), bool)
        for p, n_ in zip(P[k], nn[k]):
            for b in range(1): w = coil([*p, R.uniform(-44, 0)], [*(n_ + R.normal(0, .5, 2)), R.normal(0, .3)], R.integers(3, 7), 3.6, 2.2, lambda q: q[2] < 3); tube(w, .72, pick(GLYC, 1)[0], C_EXT, 4, kd='glycan')
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; zq, uq, dg = zone(q)
    for kd in ('aj', 'des'):
        for i, (k_, cd, hw, v) in enumerate(D['ZONES']):
            if k_ != kd: continue
            sel = np.where(np.abs(dg - cd) < hw)[0]
            if not len(sel): continue
            for z0 in np.arange(-4, -76, -11.0):
                for s0 in np.arange(s[sel[0]], s[sel[-1]], 9.6 if kd == 'aj' else 8.2):
                    if R.random() < (.24 if kd == 'aj' else .10): continue
                    j = np.searchsorted(s, s0 + (0 if mine else 4.4) + R.normal(0, .8)); j = min(j, len(q) - 1); nn = n[j]; tt = np.array([-nn[1], nn[0]]); lean = R.normal(.18 if mine else -.18, .08); d3 = np.array([*(nn + tt * lean), R.normal(0, .08)]); cc = (CADR if mine else CADC) if kd == 'aj' else np.r_[BLUV, ORNG[1:2]]; p0 = np.array([*(q[j] + nn * (HT - .2)), z0 + R.normal(0, 1.2)]); add('cad', p0, frame(d3, spin=np.array([R.uniform(0, 6.28)])), pick(cc, 1), C_EXT, 'cadherin' if kd == 'aj' else 'desmoglein')
                    if z0 > -50:                                                                                                       # β-catenin, α-catenin, vinculin behind each cadherin
                        pi = p0 - np.array([*nn, 0]) * (HT * 2 + 3.6); add('bcat', pi, None, pick(CATB, 1), C_BIG, 'catenin'); 
                        if R.random() < .62: pp = pi - np.array([*nn, 0]) * 9 + R.normal(0, 2, 3) * [1, 1, .4]; pp[2] = min(pp[2], -2); add(['acat', 'vinc'][R.integers(0, 2)], pp, None, pick(CATB, 1), C_BIG, 'catenin'); occ(pp, 5)
                        occ(pi, 5)
            if kd == 'aj': AJ.append((q, n, s, sel, F))
            else:                                                                                                                      # desmosomal plaque with keratin loops
                for z0 in (-6, -17, -28): ss = np.arange(s[sel[0]], s[sel[-1]], 7.0); j = np.searchsorted(s, ss).clip(0, len(q) - 1); P3 = v3(q[j] - n[j] * R.uniform(15, 21, len(j))[:, None], z0 + R.normal(0, 2, len(j))); P3[:, 2] = np.minimum(P3[:, 2], -2); add('bcat', P3, None, pick(col('#5E50E0', '#3C8AF4', '#7C54DC'), len(P3)), C_BIG, 'plaque', .9); occ(P3, 4.5)
                for kk in range(4):
                    u0 = s[sel[0]] + (s[sel[-1]] - s[sel[0]]) * (kk + .5) / 4; j = min(np.searchsorted(s, u0), len(q) - 1); nn = n[j]; tt = np.array([-nn[1], nn[0]]); th = np.linspace(-.25, np.pi + .25, 22); rr = R.uniform(13, 17); q3 = np.c_[q[j] - nn[None] * (31 + 26 * (1 - np.sin(th.clip(0, np.pi))))[:, None] + tt[None] * (rr * np.cos(th))[:, None], -9 + 5 * np.cos(th)]; ok_ = tryocc(q3, 4.0, 0., insert=False)
                    if ok_.mean() < .7 or bil(SOLID, q3[:, :2]).min() < 9 or bil(ER, q3[:, :2]).min() < 17: continue
                    for tt_ in range(14):
                        ext_ = coil(q3[-1], q3[-1] - q3[-3], 9, 12, 5, lambda q: -34 < q[2] < 1)
                        if tryocc(ext_[1:], 5.5, 0., insert=False).all() and bil(SOLID, ext_[:, :2]).min() > 9 and bil(ER, ext_[:, :2]).min() > 16 and bil(MTD, ext_[:, :2]).min() > 18: q3 = np.r_[q3, ext_[1:]]; break
                    tube(spline(q3, 6), 4.3, col('#F2EBD8')[0], C_IF, 2, kd='keratin'); occ(spline(q3, 9), 5)
log('cadherins')
LIVE['zones'] = []
_, _, dg0 = zone(PMQ[0])
for k_, cd, hw, v in D['ZONES']: j = int(np.argmin(np.abs(dg0 - cd))); LIVE['zones'].append([k_, *PMQ[0][j].round(1).tolist(), *PMQ[1][j].round(3).tolist(), v])
qP, nP = PMQ
for k_, cd, hw, v in D['ZONES']:                                                                                                       # gap-junction and claudin arrays bridge both membranes
    if k_ not in ('gj', 'tj'): continue
    _, _, dg = zone(qP); sel = np.where(np.abs(dg - cd) < hw - .6)[0]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(qP, axis=0), axis=1))]
    if not len(sel): continue
    if k_ == 'gj':
        for r_, z0 in enumerate(np.arange(-3.5, -80, -8.0)): ss = np.arange(s[sel[0]] + (r_ % 2) * 4.6, s[sel[-1]], 9.2); j = np.searchsorted(s, ss).clip(0, len(qP) - 1); add('cx43', v3(qP[j] + nP[j] * v / 2, z0), frame(v3(nP[j]), spin=R.uniform(0, 6.28, len(j))), pick(GJ, len(j)), C_EXT, 'connexin'); occ(v3(qP[j] - nP[j] * 5, z0), 4)
    else:
        for z0 in np.arange(-1.5, -80, -3.6):
            for sg in (-1, 1): ss = np.arange(s[sel[0]] + R.uniform(0, 2), s[sel[-1]], 4.2); j = np.searchsorted(s, ss).clip(0, len(qP) - 1); add('claud', v3(qP[j] + nP[j] * (v / 2 + sg * v / 2), z0), frame(v3(nP[j] * -sg), spin=R.uniform(0, 6.28, len(j))), pick(CLD, len(j)), C_EXT, 'claudin')
COLL = col('#8796B4', '#7384A6', '#9AA7C0'); LIVE['coll'] = []
def pm3(P): return bil(PM, P[:, :2])
nc = 0
for t in range(4000):                                                                                                                 # banded collagen fibrils of the matrix, lying along the basal (left) side
    if nc >= 0: break
    a = math.radians(R.uniform(112, 262)); p = np.array([D['A'][0] * math.cos(a), D['A'][1] * math.sin(a)]); n_ = np.array([math.cos(a), math.sin(a)]); p = p + n_ * R.uniform(60, 330); d = np.array([-n_[1], n_[0]]) + n_ * R.normal(0, .35); r_ = R.uniform(13, 19); half = [coil([*p, R.uniform(-60, -r_ - 1)], [*(d * sg), 0], 46, 20, 16, lambda q: pm3(q[None])[0] > r_ + 26 and -90 < q[2] < -r_) for sg in (-1, 1)]; w = np.r_[half[0][::-1], half[1][1:]]; w = w[(np.abs(w[:, 0]) < 2000) & (np.abs(w[:, 1]) < 1980)]
    if len(w) < 40 or pm3(w).min() < r_ + 22: continue
    w = spline(w, 12)
    if not tryocc(w[::2], 13, 1., insert=False).all(): continue
    tube(w, r_, pick(COLL, 1)[0], C_EXT, 6, kd='collagen'); occ(w, 13.5); occ(w + [0, 0, -14], 13.5); nc += 1
for t in range(0):                                                                                                                    # finer fibres: laminin, fibronectin
    p = np.array([R.uniform(-1750, 1780), R.uniform(-1540, 1540)]); d = pm3(p[None])[0]
    if d < 16 or d > 150: continue
    a = R.uniform(0, math.pi); w = coil([*p, R.uniform(-80, -10)], [math.cos(a), math.sin(a), 0], R.integers(8, 20), 9, 5, lambda q: pm3(q[None])[0] > 9 and q[2] < 0); tube(spline(w, 9), 1.15, pick(ECMC, 1)[0], C_EXT, 2, kd='ecmfibre')
OUTC = col('#6C86B8', '#8FA6CF', '#5A74A8', '#A9B8D4', '#7F8FB0'); OUT = (PM > 6) & (PM < 230); False and fill(OUT, lambda P, r: (pm3(P) > 12 + r) & (R.random(len(P)) < np.exp(-pm3(P) / 62)), ['alb', 'tf', 'igg'], OUTC, .0022, (-90, -4), C_EXT, '', .5, .7, [5, 3, 2.4], None, 1.4)
_, _, dgp = zone(qP); best = None
for j in range(0, len(qP), 3):
    if abs(dgp[j] - 2) < 56 or abs(dgp[j] - 2) > 72 or dgp[j] < 0: continue
    w = qP[j] - nP[j] * np.arange(20, 170, 10)[:, None]; sc_ = min(bil(SOLID, w).min() - 48, bil(ER, w).min() - 52, bil(MTD, w).min() - 60)
    if best is None or sc_ > best[0]: best = (sc_, j)
j = best[1]; LIVE['endo'] = [*qP[j].round(1).tolist(), *nP[j].round(3).tolist(), round(float(best[0]), 1)]; occ(np.concatenate([v3(qP[j] - nP[j] * d_ + np.array([-nP[j][1], nP[j][0]]) * e_, z_) for d_ in range(22, 125, 17) for e_ in (-30, -12, 12, 30) for z_ in (-10, -34)]), 13); print('endocytosis site', LIVE['endo'])
log('junction')
# ================================================================ actin
RI, TW, NACT = INFO['actin']['rise'], math.radians(INFO['actin']['twist']), 0
def factin(w, kd='actin', cat=C_ACTIN, c=None, force=False):                                                                         # the path runs from the pointed to the barbed end; +z of the 8D17 subunit is its pointed end
    global NACT
    q = resample(w, 1.0); T = tangent(q); N = np.stack([-T[:, 1], T[:, 0], np.zeros(len(T))], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; B = np.cross(T, N); s = np.arange(0, len(q) - 1, RI); j = s.astype(int); ph = np.arange(len(s)) * TW + R.uniform(0, 6.28); x = N[j] * np.cos(ph)[:, None] + B[j] * np.sin(ph)[:, None]
    if not force and not tryocc(q[4::7], 3.3, .1, insert=False).all(): return False
    add('actin', q[j], frame(-T[j], x), pick(ACT, 1)[0] if c is None else c, cat, kd); occ(q[::7], 3.6); NACT += len(j); return True
def along(q, n, s, s0, L, off, z, wob=4):
    ss = np.linspace(s0, s0 + L, max(4, int(abs(L) / 14))); j = np.searchsorted(s, ss).clip(0, len(q) - 1); base = ndimage.gaussian_filter1d(q[j], 2.0, axis=0, mode='nearest') - ndimage.gaussian_filter1d(n[j], 2.0, axis=0, mode='nearest') * (off + wob * np.sin(np.linspace(0, 3, len(j)) + R.uniform(0, 6)))[:, None]; return spline(np.c_[base, np.full(len(j), z) + R.normal(0, 1) * np.linspace(0, 1, len(j))], 3)
for q, n, s, sel, F in AJ:                                                                                                             # contractile actin bundles behind the adherens junctions, cross-linked by α-actinin
    for off in (31, 41, 51, 62, 73):
        for z0 in (-6, -17):
            L = (s[sel[-1]] - s[sel[0]]) * R.uniform(.9, 1.5); w = along(q, n, s, s[sel[0]] - R.uniform(0, .3) * L, L, off + R.normal(0, 2), z0 + R.normal(0, 1.5), 3)
            if bil(SOLID, w[:, :2]).min() > 8 and bil(ER, w[:, :2]).min() > 20: factin(w)
    for t in range(9): s0 = R.uniform(s[sel[0]], s[sel[-1]]); j = min(np.searchsorted(s, s0), len(q) - 1); tt = np.array([-n[j][1], n[j][0]]); P3 = np.array([*(q[j] - n[j] * R.uniform(34, 66)), R.uniform(-8, 1)]); add('actn', P3, frame(np.array([*(n[j] * .85 + tt * R.normal(0, .4)), 0])), pick(ANG, 1), C_ACTIN, 'actinin', .8)
LIVE['mv'] = [[*np.round(m['p'], 1).tolist(), *np.round(m['d'], 3).tolist(), round(float(m['L']), 1), round(float(m['r']), 1)] for m in D['MV']]
for mv in D['MV']:                                                                                                                   # microvilli: a core of parallel actin filaments, plus ends at the tip, tied together and to the membrane
    pth = np.vstack([mv['path'][0] - mv['d'] * 55, mv['path']]); c = spline(np.c_[pth, np.zeros(len(pth))], 4); c = c[:-3]; tg = tangent(c); sd = np.c_[-tg[:, 1], tg[:, 0]]; core = mv['r'] - 13
    for z0 in (-4.5, -16, -27.5):
        for oy in np.arange(-3, 4) * 11.6 + (5.8 if z0 == -16 else 0):
            if math.hypot(oy, z0 + 4) > core: continue
            a_ = R.integers(0, 14); b_ = len(c) - R.integers(1, 5); w = c[a_:b_].copy(); w[:, :2] += sd[a_:b_] * oy; w[:, 2] = z0 + R.normal(0, .7)
            if len(w) > 8 and (bil(PM, w[:, :2]) < -8).all() and bil(ER, w[:, :2]).min() > 14 and bil(SOLID, w[:, :2]).min() > 6: factin(w, force=True)
    for u in np.arange(6, len(c) - 4, 6): oy = R.choice([-17.4, -5.8, 5.8, 17.4]); P3 = np.array([*(c[u, :2] + sd[u] * oy), R.uniform(-9, -3)]); add('actn', P3, frame(np.array([*sd[u], R.normal(0, .3)])), pick(ANG, 1), C_ACTIN, 'actinin', .42)
    for u in np.arange(14, len(c) - 3, 5):
        for sg in (-1, 1): P3 = np.array([*(c[u, :2] + sd[u] * sg * (mv['r'] - 9)), R.uniform(-14, 0)]); (bil(PM, P3[None, :2])[0] < -5) and add('p1433', P3, None, pick(EXB, 1), C_ACTIN, 'ezrin', .62)
nf = 0
_p = max(D['C']['PM0'], key=len); _q = resample(orient(_p, PM0), 4.6); _t = np.gradient(_q, axis=0); _t /= np.linalg.norm(_t, axis=1)[:, None]
for (q, n), F in (((_q, np.c_[_t[:, 1], -_t[:, 0]]), PM),):                                                                                              # cortical actin
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    for t in range(230 if F is PM else 70):
        s0 = R.uniform(0, s[-1] - 240); L = R.uniform(70, 230); off = 13 + 46 * R.random() ** 1.4; w = along(q, n, s, s0, L, off, -4 - 40 * R.random(), 10); sk = R.normal(0, .22); w[:, :2] -= n[min(np.searchsorted(s, s0), len(n) - 1)] * (np.linspace(0, 1, len(w))[:, None] * L * sk)
        if (bil(F, w[:, :2]) < -9).all() and (bil(PM0, w[:, :2]) < -9).all() and bil(SOLID, w[:, :2]).min() > 7 and bil(ER, w[:, :2]).min() > 19 and bil(MTD, w[:, :2]).min() > 16:
            if factin(w):
                nf += 1; m = len(w) // 2
                if R.random() < .5: d = w[m + 1] - w[m]; d /= np.linalg.norm(d); a = math.radians(70) * R.choice([-1, 1]); e = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]]); b = w[m] + e * np.arange(4, R.uniform(50, 110), 3)[:, None]; add('arp23', w[m] + e * 3, frame(e), YG[1], C_ACTIN, 'arp23', .9); (bil(F, b[:, :2]) < -9).all() and bil(SOLID, b[:, :2]).min() > 7 and bil(ER, b[:, :2]).min() > 19 and factin(b)
log('actin', nf, 'cortical filaments,', NACT, 'subunits')
# ================================================================ intermediate filaments
CYm = (PM < -14) & (NEout > 12) & (ER > 12) & (SOLID > 8); CYn = np.zeros(SH, bool); clr_c = lambda P, r: (np.minimum(np.abs(np.minimum(PMs(P), 0)), 1e3) > r + 5)
def PMs(P): return np.minimum(bil(PM, P[:, :2]), bil(NB, P[:, :2]))
def cyto_ok(P, r): z = P[:, 2]; return (PMs(P) < -(r + 5)) & (bil(NEout, P[:, :2]) > r + 5) & (bil(ER, P[:, :2]) > r + HT + bulge('er', z) + 1) & (bil(SOLID, P[:, :2]) > r + 4)
def wander(p, d, L, st, pers, r, zr, rmin=16):
    P = [np.array(p, float)]; d = np.array(d, float); d /= np.linalg.norm(d)
    for _ in range(int(L / st)):
        for t in range(30):
            e = d * pers + R.normal(size=3) * [1, 1, .3]; e /= np.linalg.norm(e); q = P[-1] + e * st
            if zr[0] < q[2] < zr[1] and cyto_ok(q[None], r + rmin - 12)[0] and tryocc(q[None], r, 0., insert=False)[0]: break
        else: break
        P.append(q); d = d * .5 + e * .5; d /= np.linalg.norm(d)
    return np.array(P)
def frees(n, r, mask=CYm, z=(-30, -8)):
    ij = np.argwhere(mask & (PM0 < -r - 26) if r >= 7 else mask);                                                                      # large machines stay in the cell body, not in the microvilli
    k = ij[R.integers(0, len(ij), n)]; P = np.c_[X0 + k[:, 0] * H, Y0 + k[:, 1] * H, R.uniform(*z, n)]; return P[cyto_ok(P, r)]
ni = 0
for p in frees(900, 16, CYm | CYn, (-44, -10)):
    if ni >= 26: break
    a = R.uniform(0, 6.283); w = wander(p, [math.cos(a), math.sin(a), 0], R.uniform(260, 620), 15, 8.0, 5.5, (-52, -7))
    if len(w) > 11: ni += 1; w = spline(w, 7); near_mvb = np.hypot(*(w[len(w) // 2, :2] - [1025, 165])) < 330; tube(w, 4.6, pick(KER if near_mvb else IFC, 1)[0], C_IF, 2, kd='keratin' if near_mvb else 'vimentin'); occ(w[::2], 5.4)
log('intermediate filaments', ni)
# ================================================================ polysomes and free machines
LIVE['poly'] = []; npoly = 0
for p in frees(9000, 17, CYm | CYn, (-26, -15)):
    if npoly >= 44: break
    a = R.uniform(0, 6.283); w = wander(p, [math.cos(a), math.sin(a), 0], R.uniform(110, 260), 9, 3.2, 12.5, (-30, -14), 14)
    if len(w) < 9: continue
    npoly += 1; w = spline(w, 3); s = np.arange(4, len(w) - 4, 9); T = tangent(w); c = pick(POLY, 1)[0]; ax = R.normal(size=3) * [.6, .6, 1]; tube(np.r_[coil(w[0], -T[0], 5, 5, 3)[::-1], w[1:-1], coil(w[-1], T[-1], 7, 5, 3)], 1.15, MRN, C_RNA, 0, kd='mrna'); rec = []
    for i, j in enumerate(s):
        e = np.cross(T[j], ax); e = e / np.linalg.norm(e); th = i * 2.0; b = np.cross(T[j], e); up = e * math.cos(th) + b * math.sin(th); q = frame(up, T[j])[0]; add('ribo', w[j] + up * 3.5, q, c, C_RIBO, 'polysome', .97); occ(w[j] + up * 3, 12.4); rec.append([*(w[j] + up * 3.5).round(1).tolist(), *up.round(3).tolist(), round((i + 1) / len(s), 2)])
        if False: m = int(3 + 9 * (i + 1) / len(s)); tube(coil(w[j] + up * 17.5, up, m, 3.2, 1.1, lambda q: q[2] < 4), .6, pick(YG[[0, 2]], 1)[0], C_RNA, 4, kd='nascent')
        if R.random() < .5: add('trna', w[j] + e * 4 + T[j] * 13 + R.normal(0, 2, 3), None, pick(np.r_[YG, NRNA], 1), C_RNA, 'trna')
    LIVE['poly'].append(rec)
log('polysomes', npoly)
for key, r_, n_, cc, kd in [('vault', 14, 5, np.r_[GOLD[1:2], ERM[1:2], YG[1:2]], ''), ('prot', 9, 30, np.r_[col('#F0502E'), ORNG], ''), ('cctpfd', 9, 9, CYT[[4, 5, 11]], ''), ('fas', 9, 26, CYT, ''), ('lsu', 11, 12, POLY[1:], 'freesub'), ('ssu', 10, 14, POLY[1:], 'freesub'), ('p97', 7.5, 26, CYT, ''), ('fer', 6.6, 18, CYT[[0, 6, 7, 8]], ''), ('eif2b', 7, 26, YG, ''), ('csn', 8, 20, CYT, '')]:
    P = frees(n_ * 60, r_, CYm | CYn, (-34, -r_ * .5))
    if key == 'vault': P = P[(bil(NEout, P[:, :2]) > 230) & (np.hypot(P[:, 0] - 400, P[:, 1] + 100) > 380)]
    P = P[tryocc(P, r_, .4, n_)]
    if key in ('vault', 'prot'): occ(P + [0, 0, -6], r_)
    add(key, P, None, pick(cc, len(P)), C_BIG if key != 'lsu' and key != 'ssu' else C_RIBO, kd)
for t, p in enumerate(frees(3000, 8, CYm | CYn, (-16, -5))[:46]):                                                                                         # single mRNAs with their protein partners
    a = R.uniform(0, 6.283); w = wander(p, [math.cos(a), math.sin(a), 0], R.uniform(50, 150), 7, 2.6, 3.2, (-22, -3), 12)
    if len(w) > 6: w = spline(w, 4); tube(w, np.where(np.arange(len(w)) % 2, 1.7, 1.2), MRN, C_RNA, 0, kd='mrna'); occ(w[::2], 3); j = np.arange(2, len(w), 3); add('pabp', w[j] + R.normal(0, 2.0, (len(j), 3)) * [1, 1, .4], None, pick(np.r_[YG, NRNA[:1], CYT[12:13]], len(j)), C_RNA, '', 1.1)
# ================================================================ protein soups
mix = 'gapdh aldo pkm ldh eno hsp90 prx gs tkt fas pfk eif2b p1433 p97 pp2a csn gpb hxk cam trna tric arp23 crm1 impab ran'.split(); wt = [9, 8, 6, 8, 9, 6, 5, 3, 8, 1.6, 2.6, 2, 8, 1.6, 6, 2, 4, 6, 5, 5, 2, 3, 2, 3, 4]
log('cytosol', fill(CYm, cyto_ok, mix, CYT, .0100, (-90, 2.0), C_SOUP, '', .8, .74, wt, CYTW, 1.5, 8))
ERl = (ER < -5) & (NEout > 9); clr_e = lambda P, r: (bil(ER, P[:, :2]) < -(HT + r)) & (bil(NEout, P[:, :2]) > 6); log('ER lumen', fill(ERl, clr_e, ['bip', 'pdi', 'alb', 'aat', 'grp94', 'calr', 'erp57'], ERL, .0098, (-50, 1.0), C_LUMEN, '', 1.6, .74, [5, 5, 3, 3, 1.6, 4, 1.6], ERLW, 1.05, 8, .85, 1.0))
PNm = (ER < -4) & (NEout < 0) & (NUC > 0); fill(PNm, lambda P, r: bil(ER, P[:, :2]) < -(HT + r * .8), ['bip', 'pdi', 'calr'], np.r_[MAT[[1, 7, 0]], CYT[4:5], NBLU[1][:1]], .040, (-44, 1), C_LUMEN, '', .1, .66, None, None, 1.4, 12)
exec(open('body.py').read())
exec(open('mvactin.py').read())
exec(open('scene_out.py').read())
