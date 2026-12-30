# scene8c.py — nucleus, plasma membrane, cytoskeleton, the measured crowd, export (runs inside scene8b.py)
# ================================================================ nucleus: chromatin as dense as the scan shows it (dark patches 2.6 times denser), genes, polymerases, speckles
CH = smooth(lab('chrom') | lab('nhchrom'), 1.6); INN = (NIN < -24) & (FLD['env'] < 0); nucin = lambda P: -val(NIN, P); LIVE['gene'] = []; LIVE['genes'] = []; dens = lambda P: np.clip(val(CH, P), 0, 1)
Zn = np.where(INN[:, :, KZ - 3], 1, 0); ij = np.argwhere(Zn)
def npoint(z): k = ij[R.integers(0, len(ij))]; return np.array([X0 + (k[0] + R.random()) * h, Y0 + (k[1] + R.random()) * h, z])
def dive_(p, d, m=17, st=4.6, a1=1.45):                                                                       # the free end of a stretch of DNA bends down into the crowd instead of stopping in the open
    d = np.array([d[0], d[1], 0.]) / np.hypot(d[0], d[1]); q = np.array(p, float); o = []
    for k in range(m): a = min(a1, .19 * (k + 1)); q = q + st * np.array([d[0] * math.cos(a), d[1] * math.cos(a), -math.sin(a)]); o.append(q)
    return np.array(o)
for t in range(9000):                                                                                          # genes the page reads live: a stretch of open DNA in the pale chromatin
    if len(LIVE['gene']) >= 5: break
    p = npoint(-5.); a = R.uniform(0, 6.283); w = coil(p, [math.cos(a), math.sin(a), 0], 13, 11, 5.0, lambda q: -9 < q[2] < -2); w = spline(w, 5)
    if nucin(w).min() < 60 or dens(w).max() > .45 or np.abs(w[:, 0]).max() > 1900 or w[:, 1].max() > 1330 or pore_d(w).min() < 130 or not tryocc(w, 14, 0., insert=False).all(): continue
    if LIVE['gene'] and min(np.linalg.norm(np.array(g)[len(g) // 2] - w[len(w) // 2]) for g in LIVE['gene']) < 300: continue
    tube(np.concatenate([dive_(w[0], w[0] - w[2])[::-1], w, dive_(w[-1], w[-1] - w[-3])]), 1.05, col('#7FE3F2')[0], C_CHROM, 1, kd='dna'); occ(w[::2], 9); LIVE['gene'].append(w.round(1).tolist())
tr_ = 0
for t in range(2600):
    if tr_ >= 26: break
    p = npoint(0.); q = p[None]
    if nucin(q)[0] < 40 or dens(q)[0] > .5 or pore_d(q)[0] < 120 or not tryocc([[*p[:2], -8]], 13, 0., insert=False)[0]: continue
    tr_ += 1; add('pol2', [[*p[:2], -9]], None, pick(np.array([col('#F08A2A')[0], col('#F4B030')[0]]), 1), C_RNA, 'pol2'); occ([[*p[:2], -9]], 8); w = coil([*p[:2], -4], [*R.normal(size=2), 0], R.integers(7, 13), 9.5, 2.0, lambda q: -14 < q[2] < 1 and nucin(q[None])[0] > 24); w = spline(w, 4.6); m = len(w); tube(w, np.where(np.arange(m) % 2, 1.9, 1.3), pick(NRNA, 1)[0], C_RNA, 0, kd='rna'); occ(w[::2], 3); j = np.arange(3, m, R.integers(3, 5)); add('ejc', w[j] + R.normal(0, 3, (len(j), 3)) * [1, 1, .3], None, pick(YG, len(j)), C_RNA, 'rnp', .85); j = R.integers(m // 2, m); add('splice', w[j] + [0, 0, -4], None, pick(YG, 1), C_RNA, 'splice', .62); LIVE['genes'].append(p[:2].round(1).tolist())
SPKS = [];                                                                                                       # speckles: stores of splicing machinery in the pale regions
for t in range(6000):
    if len(SPKS) >= 5: break
    p = npoint(-8.); rx = R.uniform(50, 84)
    if nucin(p[None])[0] < rx + 40 or dens(p[None])[0] > .2 or pore_d(p[None])[0] < 150 or any(np.linalg.norm(p - s[0]) < 420 for s in SPKS) or min(np.linalg.norm(np.array(g)[:, :2] - p[:2], axis=1).min() for g in LIVE['gene']) < rx + 60: continue
    SPKS.append((p, rx, rx * R.uniform(.6, .9), R.uniform(0, 3.14)))
def spk_d(P): return np.min([np.hypot(((P[:, 0] - c[0]) * math.cos(a) + (P[:, 1] - c[1]) * math.sin(a)) / rx, (-(P[:, 0] - c[0]) * math.sin(a) + (P[:, 1] - c[1]) * math.cos(a)) / ry) - 1 for c, rx, ry, a in SPKS], 0) * 50 if SPKS else np.full(len(P), 99.)
for c, rx, ry, a in SPKS:
    n = 7000; r_ = np.sqrt(R.random(n)) * 1.16; t = R.uniform(0, 6.283, n); u, v = rx * r_ * np.cos(t), ry * r_ * np.sin(t); P = np.c_[c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a), R.uniform(-40, 0, n)]; P = P[R.random(n) < np.clip((1.16 - r_) / .3, .06, 1)]; q = P[tryocc(P, 9.5, 0., 7)]; add('splice', q, None, pick(SPK, len(q)), C_NUCSOUP, 'speckle', .72)
    P = P[tryocc(P, 3.7, .1, int(rx * ry * .22))]; k = R.integers(0, 4, len(P)); [add(['sf3b', 'ejc', 'ejc', 'hnrnp'][j], P[k == j], None, pick(SPK, (k == j).sum(), [4, 3, 2]), C_NUCSOUP, 'speckle', [.62, .92, .85, 1.15][j]) for j in range(4)]
LIVE['spk'] = [[round(float(x), 1) for x in (*c, rx)] for c, rx, *_ in SPKS]
S_ = np.array([npoint(0)[:2] for _ in range(5000)]); keep = []; [keep.append(s) for s in S_ if all(np.hypot(*(s - q)) > 150 for q in keep)]; S_ = np.array(keep); fam = R.choice([0, 0, 0, 2, 3, 1], len(S_)); STr = cKDTree(S_)
def family(P): w = P[:, :2] + 26 * np.c_[np.sin(P[:, 1] / 34 + 1), np.sin(P[:, 0] / 38)] + 9 * np.c_[np.sin(P[:, 1] / 11), np.sin(P[:, 0] / 9 + 2)]; f = fam[STr.query(w)[1]]; return np.where((dens(P) > .55) & (R.random(len(P)) < .8), 1, f)
nfree = lambda P, m=0.: (nucin(P) > 13 + m) & (spk_d(P) > 1 + m) & (pore_d(P) > 92)
NP, NQ, NCc = [], [], []; tot = 0; VOLn = INN[:, :, KZ - 14:KZ].sum() * h ** 3 * 1e-9; NMAX = int(85000 * VOLn); log('nucleus in the slice', round(VOLn, 4), 'um3; nucleosomes wanted', NMAX)
for t in range(40000):
    if tot > NMAX: break
    p = npoint(-5 - 50 * R.random() ** 1.15); dn = dens(p[None])[0]
    if R.random() > .34 + .66 * dn or not nfree(p[None])[0]: continue
    d = R.normal(size=3) * [1, 1, .45]; d /= np.linalg.norm(d); ch = []; hi_ = dn > .5
    for k in range(R.integers(8, 34)):
        for tt in range(11):
            e = d * 1.0 + R.normal(size=3) * [.95, .95, .5]; e /= np.linalg.norm(e); q = p + e * R.uniform(9.6, 11.6)
            if -56 < q[2] < -3.4 and nfree(q[None])[0] and (dens(q[None])[0] > .5) == hi_ and tryocc(q[None], 4.55, 0.)[0]: ch.append((q, e)); p, d = q, e; break
        else: break
    if len(ch) > 2:
        P = np.array([c[0] for c in ch]); E = np.array([c[1] for c in ch]); f = family(P); f[:] = np.bincount(f).argmax(); ax = np.cross(E, R.normal(size=(len(P), 3))); q = frame(ax, E); c = np.array([pick(NBLU[i], 1, [4, 3, 3])[0] for i in f]); NP.append(P); NQ.append(q); NCc.append(c); tot += len(P)
        s = np.cross(ax / np.linalg.norm(ax, axis=1)[:, None], E); w = np.empty((2 * len(P), 3)); w[0::2] = P - E * 3.2 + s * 3.6; w[1::2] = P + E * 3.2 - s * 3.6; L = w[1:-1].reshape(-1, 2, 3)
        TB.append((L[:, 0], L[:, 1], np.full(len(L), 1.05), np.full(len(L), 1.05), c[1:], np.full(len(L), C_CHROM | 16, np.uint8), R.integers(0, 250, len(L)).astype(np.uint8), c[1:], np.full(len(L), kind('dna'), np.uint8)))
NP = np.concatenate(NP); k = R.random(len(NP)) < .3; add('nuc', NP[~k], np.concatenate(NQ)[~k], np.concatenate(NCc)[~k], C_CHROM, 'nucleosome'); add('chrsm', NP[k], np.concatenate(NQ)[k], np.concatenate(NCc)[k], C_CHROM, 'nucleosome') if False else add('nuc', NP[k], np.concatenate(NQ)[k], np.concatenate(NCc)[k], C_CHROM, 'nucleosome'); log('nucleosomes', len(NP), 'in dark chromatin', round(float((dens(NP) > .5).mean()), 2))
# ================================================================ plasma membrane, seen from outside and below: receptors, channels, integrins, sugar coat, cortical actin
EXT = col('#F6CBA8', '#9FB0F4', '#D2BECE', '#6F8CF4', '#F2E0B8', '#7FD8EC'); EXS = ['insr', 'integ', 'nka', 'glut', 'gsec', 'tfr', 'egfr']; EXW = [(1.2, 1), (2.4, 1), (3, -1), (4, 0), (2, 1), (1.6, 1), (1.4, 1)]
for q, _ in pm_c: P, N = stations(q, 'pm', 9, 18); studs(P, N, EXS, EXW, EXT, C_EXT, '', .9, 1., oc=.45)
P, N = surface('pm', 60000, (-108., -3.)); studs(P[:26000], N[:26000], EXS, EXW, np.r_[EXT, EXB[:3]], C_EXT, '', .9, 1., oc=.5)
P, N = surface('pm', 6000, (-100., -1.)); [tube(coil(p, n_ + R.normal(0, .4, 3), R.integers(3, 7), 3.6, 2.2, lambda q: True), .72, pick(GLYC, 1)[0], C_EXT, 4, kd='glycan') for p, n_ in zip(P[:2300] + N[:2300] * HT, N[:2300])]
RI_, TW_, NACT = INFO['actin']['rise'], math.radians(INFO['actin']['twist']), 0
def factin(w, kd='actin', c=None, force=False):
    global NACT
    q = resample(w, 1.0); T, N, B = rmf(q); s = np.arange(0, len(q) - 1, RI_); j = s.astype(int); ph = np.arange(len(s)) * TW_ + R.uniform(0, 6.28); x = N[j] * np.cos(ph)[:, None] + B[j] * np.sin(ph)[:, None]
    if not force and not tryocc(q[4::7], 3.4, .1, insert=False).all(): return False
    add('actin', q[j], frame(-T[j], x), pick(ACT, 1)[0] if c is None else c, C_ACTIN, kd); occ(q[::7], 3.6); NACT += len(j); return True
nf = 0
for p in spots((PMf < -12) & (PMf > -100), 9000, (-58, -5)):                                                   # the cortex: actin filaments within 100 nm of the membrane, lying along it, branched by Arp2/3
    if nf > 210: break
    g = grad(PMf, p)[0]; d = np.cross(g, R.normal(size=3)); d = d + g * R.normal(0, .25); d /= np.linalg.norm(d); L = R.uniform(70, 260); w = p + d * np.arange(-L / 2, L / 2, 6.)[:, None]; lim = (np.abs(w[:, 0]) < 2030) & (w[:, 2] < -4) & (w[:, 2] > -70); w = w[lim]
    if len(w) < 9 or np.linalg.norm(np.diff(w, axis=0), axis=1).max() > 7 or val(FREE, w).min() < 8: continue
    if factin(w):
        nf += 1; m = len(w) // 2
        if R.random() < .45: a = math.radians(70); e = d * math.cos(a) + np.cross(d, g) * math.sin(a) * R.choice([-1, 1]); b = w[m] + e * np.arange(4, R.uniform(50, 110), 3)[:, None]; ok_ = (b[:, 2] < -4).all() and (val(FREE, b) > 8).all(); add('arp23', w[m] + e * 3, frame(e), YG[1], C_ACTIN, 'arp23', .9); ok_ and factin(b)
        if R.random() < .4: add('actn', w[m // 2] + g * 6, frame(g), pick(col('#F4B90A', '#E4A408'), 1), C_ACTIN, 'actinin', .8)
log('plasma membrane; actin filaments', nf, 'subunits', NACT)
_px, _py, _s = GEO['pit']; _n = np.array([_s, -1.]); _n /= np.linalg.norm(_n); LIVE['endo'] = [round(_px, 1), round(_py, 1), *_n.round(4).tolist(), 0.]; _q = np.array([[_px, _py, -4.]]); log('coated pit at', LIVE['endo'], 'field there', val('pm', _q).round(2)); occ(np.concatenate([np.c_[np.array([[_px, _py]]) - _n * d_ + np.array([-_n[1], _n[0]]) * e_, [z_]] for d_ in range(22, 125, 17) for e_ in (-30, -12, 12, 30) for z_ in (-10, -34)]), 13)
# ================================================================ intermediate filaments (vimentin and keratin 18 are among the most abundant proteins of the cell)
def clearpath(q, r): return (val(FREE, q) > r + 3).all() and (cdist(q)[0] > 40).all()
def wander(p, d, L, st, pers, r, zr, nog=2e9):
    P = [np.array(p, float)]; d = np.array(d, float); d /= np.linalg.norm(d)
    for _ in range(int(L / st)):
        for t in range(30):
            e = d * pers + R.normal(size=3) * [1, 1, .3]; e /= np.linalg.norm(e); q = P[-1] + e * st
            if zr[0] < q[2] < zr[1] and clearpath(q[None], r) and tryocc(q[None], r, 0., insert=False)[0]: break
        else: break
        P.append(q); d = d * .5 + e * .5; d /= np.linalg.norm(d)
    return np.array(P)
ni = 0
for p in spots(CYTO, 3000, (-46, -9)):
    if ni >= 34: break
    if not clearpath(p[None], 9): continue
    a = R.uniform(0, 6.283); w = wander(p, [math.cos(a), math.sin(a), 0], R.uniform(260, 700), 15, 8.0, 5.5, (-54, -7))
    if len(w) > 11: ni += 1; w = spline(w, 7); tube(w, 4.6, pick(IFC, 1)[0], C_IF, 2, kd='vimentin'); occ(w[::2], 5.4)
log('intermediate filaments', ni)
for t, p in enumerate(spots(CYTO, 2600, (-20, -5))):                                                           # single messages with their protein partners
    if t > 2500 or len([1 for b in TB[-400:] if b[8][0] == kind('mrna')]) > 60: break
    if val(FREE, p[None])[0] < 12 or cdist(p[None])[0][0] < 60: continue
    a = R.uniform(0, 6.283); w = wander(p, [math.cos(a), math.sin(a), 0], R.uniform(50, 150), 7, 2.6, 3.2, (-24, -3))
    if len(w) > 6: w = spline(w, 4); tube(w, np.where(np.arange(len(w)) % 2, 1.7, 1.2), MRN, C_RNA, 0, kd='mrna'); occ(w[::2], 3); j = np.arange(2, len(w), 3); add('pabp', w[j] + R.normal(0, 2.0, (len(j), 3)) * [1, 1, .4], None, pick(np.r_[YG, NRNA[:1], col('#E4377A')], len(j)), C_RNA, '', 1.1)
for key, r_, n_, cc, kd in [('vault', 14, 7, np.r_[GOLD[1:2], ERM[1:2], YG[1:2]], '')]: P = spots(CYTO & (FREE > 20), 700, (-30, -10)); P = P[cdist(P)[0] > 130]; P = P[tryocc(P, r_, .4, n_)]; occ(P + [0, 0, -6], r_); add(key, P, None, pick(cc, len(P)), C_BIG, kd)
exec(open('scene8d.py').read())
