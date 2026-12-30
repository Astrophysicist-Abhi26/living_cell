# scene8b.py — pores, organelles, vesicles, nucleus (runs inside scene8.py)
def studs(P, N, species, w, cols, cat, kd='', smin=.85, smax=1., oc=.55, cw=None, side=None, test=None):
    """membrane proteins at P with outward normals N; w = (weight, side): +1 = local z outside, -1 = inside, 0 = either"""
    m = len(P)
    if not m: return 0
    sp = R.choice(len(species), m, p=np.asarray([a[0] for a in w], float) / sum(a[0] for a in w)); sg = np.array([a[1] for a in w])[sp]; sg = np.where(sg == 0, R.choice([-1, 1], m), sg); s = R.uniform(smin, smax, m); c = pick(cols, m, cw); r = np.array([RAD[k] for k in species])[sp] * oc * s; ok = tryocc(P, r, 0.) if test is None else test(P, r); k0 = 0
    for j, k_ in enumerate(species):
        q = ok & (sp == j)
        if q.any(): add(k_, P[q], frame(N[q] * sg[q][:, None], spin=R.uniform(0, 6.283, q.sum())), c[q], cat, kd, s[q]); k0 += q.sum()
    return k0
def dress(f, outlines, species, w, cols, cat, dens=1 / 150., z=(-62., -3.), **k):
    """proteins all over a membrane: at the cut edge and on the wall behind it"""
    n = 0
    for q, _ in outlines: P, N = stations(q, f, 8, 17); n += studs(P, N, species, w, cols, cat, **k)
    L = sum(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() for q, _ in outlines); P, N = surface(f, int(L * (z[1] - z[0]) * dens * 3), z); return n + studs(P, N, species, w, cols, cat, **k)
# ================================================================ nuclear pores: PDB 7R5J at the five places where the scan has one near the cut, cut by the same plane
LIVE['pores'] = []
for pi, p in enumerate(GEO['pores']):
    c, n = np.array(p['p']), np.array(p['n']); t = np.cross(n, [1., 0, 0]); t /= np.linalg.norm(t); b = np.cross(n, t); add(f'npc{pi}', c, (0, 0, 0, 1), 0, C_NPC, 'npc'); W = lambda ax, r, ph: c + n * np.asarray(ax, float)[..., None] + (t * np.cos(ph)[..., None] + b * np.sin(ph)[..., None]) * np.asarray(r, float)[..., None]
    ph = np.arange(0, 6.28, .32); [occ((lambda Q: Q[Q[:, 2] < 4])(W(np.full(len(ph), ax), np.full(len(ph), rr), ph)), 12) for ax in (-26, -9, 9, 26) for rr in (47,)]
    ax = lambda q: (q - c) @ n; rad = lambda q: np.linalg.norm((q - c) - ax(q) * n)
    for k in range(120):                                                                                      # FG repeats: disordered chains anchored on the inner ring, filling the channel
        ph_, a0 = R.uniform(0, 6.283), R.normal(0, 9); p0 = W(np.array(a0), np.array(R.uniform(22, 29)), np.array(ph_))
        if p0[2] > 0: continue
        inw = c + n * R.normal(0, 22) - p0; w = coil(p0, inw, R.integers(9, 15), 4.6, 1.15, lambda q: rad(q) < 25 + max(0, abs(ax(q)) - 18) * .5 and abs(ax(q)) < 46 and q[2] < 1.5); tube(spline(w, 2.9), .62, pick(np.r_[WHT, WHT, SAL], 1)[0], C_NPC, 3, kd='fg')
    dep, rr = R.uniform(86, 104), 16.5; tl = R.normal(0, 7, 2); axis = -n * dep + t * tl[0]
    for k in range(8):                                                                                        # basket: eight filaments joined by a ring on the side of the nucleus
        f = (k + .5) / 8 * 2 * np.pi; u = np.linspace(0, 1, 9); r_ = 45 - 1.5 * np.sin(u * np.pi) - (45 - rr) * u ** 1.5; q = c - n * 22 + axis * u[:, None] + (t * math.cos(f) + b * math.sin(f)) * r_[:, None]; q[1:-1] += R.normal(0, 1.1, (7, 3)); q = resample(chaikin(q, 3), 4.2); q = q[q[:, 2] < 1]; m = len(q) - 1
        if m < 3 or np.linalg.norm(np.diff(q, axis=0), axis=1).max() > 9: continue
        tube(q, 1.5 + .42 * np.sin(np.arange(m + 1) * 1.9 + k) + .9 * (np.arange(m + 1) % 7 == 3), np.where(np.arange(m) < m * .5, CYN[2], CYN[0]), C_NPC, 0, kd='basket'); occ(q, 3)
    f = np.linspace(0, 2 * np.pi, 41); q = c - n * 22 + axis + (t * np.cos(f)[:, None] + b * np.sin(f)[:, None]) * rr; k = q[:, 2] < 1; [tube(g, 2.1, CYN[1], C_NPC, 0, kd='basket') for g in np.split(q, np.where(np.diff(k.astype(int)) != 0)[0] + 1) if len(g) > 1 and g[:, 2].max() < 1]
    for k in range(16):                                                                                       # cytoplasmic filaments
        f = R.uniform(0, 6.283); p0 = W(np.array(26.), np.array(R.uniform(36, 48)), np.array(f))
        if p0[2] > -2: continue
        w = coil(p0, n * .4 + t * math.cos(f) + b * math.sin(f), R.integers(7, 13), 6.0, 2.2, lambda q: q[2] < 1 and val(NEO, q[None])[0] > 4); w = spline(w, 3.4); tube(w, .8, WHT[0] if R.random() < .7 else SAL[2], C_NPC, 4, kd='cytofil'); j = R.integers(3, len(w) - 1, 2); add('ran', w[j], None, pick(np.r_[SAL[2:], CYN[2:], WHT[:1]], 2), C_NPC, 'cytofil', .55)
    # the way of a cargo through the pore: along its axis, then down into the depth on either side
    way = [c + n * 26 + np.array([0, -70, -96]), c + n * 34 + np.array([0, -46, -52]), c + n * 40 + np.array([0, -16, -20]), c + n * 24, c, c - n * 40, c - n * 84, c - n * 118 + np.array([0, 0, -18]), c - n * 140 + np.array([0, 0, -44])]; LIVE['pores'].append(dict(c=c.round(1).tolist(), n=n.round(4).tolist(), way=np.array(way).round(1).tolist()))
PORE = np.array([p['c'] for p in LIVE['pores']]); pore_d = lambda P: np.min([np.linalg.norm(P - q, axis=1) for q in PORE], 0)
log('pores', len(PORE), 'tubes', len(TB))
# ================================================================ nuclear envelope: membrane proteins, lamina, bridges
def on_ne(P, N): inner = val(ENV, P) < 0; k = pore_d(P) > 64; return P[k], N[k], inner[k]
for zz, dens in (((-1., .6), None), ((-70., -3.), 1 / 170.)):
    if dens is None: Q = [stations(q, 'ne', 14, 26) for q, _ in ne_c]; P, N = np.concatenate([a for a, _ in Q]), np.concatenate([b for _, b in Q])
    else: P, N = surface('ne', 5200, zz)
    P, N, inner = on_ne(P, N); studs(P[inner], N[inner], ['dgat', 'linc'], [(3, 1), (2, 1)], ERM, C_MEM, 'inm', .8, .9); studs(P[~inner], N[~inner], ['serca', 'dgat', 'cyp', 'emc'], [(3, 1), (1.6, 0), (2, 1), (1.4, -1)], ERM, C_MEM, '', .82, 1.)
nl = 0
for p in spots((NIN < -7) & (NIN > -22), 5200, (-64, -2)):                                                      # lamina: a felt of 3.5-nm filaments lining the inner membrane
    if nl > 620: break
    g = grad(ENV, p)[0]; d = np.cross(g, R.normal(size=3)); d /= np.linalg.norm(d); L = R.uniform(50, 150); u = np.arange(0, L, 9.)[:, None]; q = p + d * u; q = onto(NIN, q, val(NIN, p[None])[0], 3); 
    if q[:, 2].max() > -1 or q[:, 2].min() < -80 or pore_d(q).min() < 58: continue
    tube(q, 1.75, pick(np.r_[NBLU[3][:2], NBLU[1][:2]], 1)[0], C_CHROM, 2, kd='lamin'); nl += 1; occ(q[::2], 1.6)
log('envelope; lamin filaments', nl)
# ================================================================ ribosomes: every one the scan found
RI = np.array(GEO['ribo']); RI = RI[(np.abs(RI[:, 0]) < 1990) & (np.abs(RI[:, 1]) < 1390) & (RI[:, 2] < 6) & (RI[:, 2] > -84)]; P = RI[:, :3].copy(); P[:, 2] = np.minimum(P[:, 2], -7.); near = np.minimum(val('er', P), np.where(val(NEO, P) < 60, val(NEO, P), 99)); f_er = np.where(val('er', P) < val(NEO, P), 0, 1); BD = (near > -4) & (near < 27); LIVE['erribo'] = []; nb = 0
P2 = P[BD]; g = np.where((f_er[BD] == 0)[:, None], grad('er', P2), grad(NEO, P2)); d0 = np.where(f_er[BD] == 0, val('er', P2), val(NEO, P2)); P2 = P2 + g * (HT + 14.2 - d0)[:, None]
more, mg = [], []                                                                                              # rough ER: more bound ribosomes around the measured ones, at the usual spacing
for f in ('er',):
    A, Ng = surface(f, 60000, (-60., -8.)); q = A + Ng * (HT + 14.2); tr = cKDTree(P2); dn, _ = tr.query(q); k = (dn > 26) & (dn < 74) & (val(FREE, q) > 13) & (q[:, 2] < -9); more.append(q[k]); mg.append(Ng[k])
P3, g3 = np.r_[P2, np.concatenate(more)], np.r_[g, np.concatenate(mg)]; ok = (val(PMf, P3) < -16) & (np.minimum.reduce([val(k, P3) for k in ('om', 'body', 'gol')]) > 13); ok &= tryocc(P3, 12.0, .4); nm_ = ok[:len(P2)].sum(); keep = np.where(ok)[0]; keep = np.r_[keep[keep < len(P2)], keep[keep >= len(P2)][:190]]; P3, g3 = P3[keep], g3[keep]
add('ribo', P3, frame(-g3, spin=R.uniform(0, 6.283, len(P3))), pick(RBO, len(P3), [4, 3, 2, 2, 2]), C_RIBO, 'erribo', .97); LIVE['erribo'] = [[*(p - q * (14.2 + 2 * HT + 1)).round(1).tolist(), *q.round(3).tolist()] for p, q in zip(P3, g3) if p[2] > -34]; log('ribosomes on the ER: measured', int(nm_), 'added', len(P3) - int(nm_))
FR = P[~BD]; ok = tryocc(FR, 11.6, .2) & (val(FREE, FR) > 9); FR = FR[ok]; LIVE['poly'] = []; used = np.zeros(len(FR), bool); np_ = 0
for i in np.argsort(-FR[:, 2]):                                                                                 # free ribosomes that lie close together are read as beads on one message
    if used[i]: continue
    ch = [i]; used[i] = True; d = None
    while len(ch) < 11:
        v = FR - FR[ch[-1]]; r_ = np.linalg.norm(v, axis=1); c_ = np.where(~used & (r_ < 46))[0]
        if not len(c_): break
        s_ = r_[c_] + (0 if d is None else 16 * (1 - (v[c_] @ d) / r_[c_])); j = c_[np.argmin(s_)]; d = v[j] / r_[j]; ch.append(j); used[j] = True
    Q = FR[ch]
    if len(ch) < 3: add('ribo', Q, None, pick(POLY, len(Q)), C_RIBO, 'polysome', .97); continue
    np_ += 1; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; axx = np.cross(T, R.normal(size=3) * [.4, .4, 1]); axx /= np.linalg.norm(axx, axis=1)[:, None]; rec = []; cc = pick(POLY, 1)[0]; add('ribo', Q, frame(axx, T), cc, C_RIBO, 'polysome', .97); core = Q - axx * 3.5; path = np.r_[coil(core[0] - T[0] * 11, -T[0], 5, 5, 3)[::-1], core, coil(core[-1] + T[-1] * 11, T[-1], 8, 5, 3)]; path[:, 2] = np.minimum(path[:, 2], -2); tube(spline(path, 4), 1.15, col('#FF6A38')[0], C_RNA, 0, kd='mrna')
    LIVE['poly'].append([[*Q[i].round(1).tolist(), *axx[i].round(3).tolist(), round((i + 1) / len(Q), 2)] for i in range(len(Q))])
log('free ribosomes', len(FR), 'in', np_, 'polysomes of', [len(p) for p in LIVE['poly']])
# ================================================================ ER
log('ER proteins', dress('er', er_c, ['ost', 'serca', 'emc', 'spc', 'soat', 'ip3r', 'dgat', 'cyp'], [(3, -1), (3, 1), (2.6, -1), (2, -1), (1.6, 0), (.35, 1), (1.6, 0), (2.4, 1)], ERM, C_MEM, cw=ERW, dens=1 / 170.))
# ================================================================ mitochondrion
LIVE['atp'] = []; im, om = F_['im'], F_['om']; tips = []
curv = ndimage.gaussian_laplace(np.where(im < 60, im, 60).astype(np.float32), 2.2)                                # sharp folds of the inner membrane: that is where the synthase dimers sit
A, Ng = surface('im', 30000, (-46., 0.)); kv = val(curv, A); ok = np.argsort(kv)[:9000]; n_a = 0
E_, Eg = np.concatenate([stations(q, 'im', 9, 15)[0] for q, _ in im_c]), np.concatenate([stations(q, 'im', 9, 15)[1] for q, _ in im_c]) if False else None
E1 = [stations(q, 'im', 10, 17) for q, _ in im_c]; E1p, E1n = np.concatenate([a for a, _ in E1]), np.concatenate([b for _, b in E1]); ke = val(curv, E1p); o = np.argsort(ke)[:int(len(ke) * .5)]; Pa, Na = np.r_[E1p[o], A[ok]], np.r_[E1n[o], Ng[ok]]
for p, g_ in zip(Pa, Na):
    if n_a >= 170: break
    z_ = -g_; hd = p + z_ * 13.5                                                                                # the head points into the matrix (field negative inside)
    if hd[2] > 6 or val(im, hd[None])[0] > -6.5: continue
    if not tryocc(np.array([hd]), 5.6, .2)[0]: continue
    occ(p + z_ * 5, 3.5); qn = frame(z_, spin=np.array([R.uniform(0, 6.283)]))[0]; add('atps', p, qn, 0, C_MITO, 'atpsyn'); LIVE['atp'].append([*p.round(2).tolist(), *qn.round(4).tolist(), 0]); n_a += 1
P, N = surface('im', 9000, (-56., -5.)); C = P - N * 9; ok = tryocc(C, 7.5, .1, 130) & (val(im, C) < -5); add('resp', P[ok], frame(-N[ok], spin=R.uniform(0, 6.283, ok.sum())), 0, C_MITO, 'respirasome', .9)
E1 = [stations(q, 'im', 34, 62) for q, _ in im_c]; P, N = np.concatenate([a for a, _ in E1]), np.concatenate([b for _, b in E1]); C = P - N * 9; ok = tryocc(C, 7.5, .1); add('resp', P[ok] - [0, 0, 3], frame(-N[ok], spin=R.uniform(0, 6.283, ok.sum())), 0, C_MITO, 'respirasome', .9)
dress('im', im_c, ['ant', 'mcu', 'tim22', 'sdh'], [(7, 0), (.8, -1), (.6, 0), (1.8, -1)], np.r_[MIM, MIM, ERM[:1]], C_MITO, dens=1 / 90., smin=.92); dress('om', om_c, ['vdac', 'tom', 'hxk', 'miro'], [(4, 0), (2.4, 1), (2, 1), (1.8, 1)], np.r_[MIM, MIM, ERM], C_MEM, dens=1 / 90.)
MATm = im < -(HT + 4)
for key, r_, n_, kd, cc, sc in [('e2core', 14, 5, 'pdh', '#4FD6EE', 1.12), ('mitorib', 14, 11, 'mitoribo', None, 1), ('hsp60', 10, 22, 'hsp60', '#5AA8F8', 1)]:
    P = spots(im < -(r_ + 4), 900, (-46, -r_ * .5)); P = P[tryocc(P, r_ * .92, 0., n_)]; add(key, P, None, col(cc)[0] if cc else 0, C_LUMEN if key != 'mitorib' else C_RIBO, kd, sc)
P = spots(im < -17, 200, (-20, -10)); P = P[tryocc(P, 13, 0., 4)]
for p in P:                                                                                                    # nucleoid: compact loops of mitochondrial DNA with TFAM
    th = np.linspace(0, 2 * np.pi * 5, 90); r_ = 15 + 3 * np.sin(th * 2.2 + 1); q = p + np.c_[r_ * np.cos(th), r_ * .8 * np.sin(th * 1.02 + .5), 5 * np.sin(th * 1.6)]; q = q[val(im, q) < -4]; q[:, 2] = np.minimum(q[:, 2], -2)
    if len(q) > 20: tube(q, 1.1, col('#3FE0E6')[0], C_CHROM, 1, kd='nucleoid'); add('tfam', q[::7] + R.normal(0, 1.5, (len(q[::7]), 3)), None, col('#8FF0F0')[0], C_LUMEN, '', .9)
IMS = (om < -(HT + 2)) & (im > HT + 2); log('mitochondrion:', n_a, 'ATP synthases')
# ================================================================ Golgi: from the ER side to the exit side, blue -> gold -> orange -> red
CISR = [col('#2F63F0')[0], col('#38A0E8')[0], col('#C2DC2C')[0], col('#D8CF2A')[0], col('#F48C24')[0], col('#F2742A')[0], col('#EE5530')[0]]; CISL = [np.r_[MAT[[1, 0, 5]]], np.r_[MAT[[2, 3]], MAT[[0]]], np.r_[GOLD[:2], col('#97AE22')], np.r_[GOLD[:1], col('#F0C23C'), ORNG[:1]], np.r_[ORNG[:2], GOLD[:1]], np.r_[ORNG], np.r_[LYSC[:2], ORNG[2:]]]
gm = F_['gol'] < 0; big = ndimage.binary_closing(np.pad(F_['gol'] < 14, 6), iterations=3)[6:-6, 6:-6, 6:-6]; gl, gk = ndimage.label(big[:, :, KZ - 14:KZ + 2]); gs = np.bincount(gl.ravel()); gs[0] = 0; GST = np.full((NX, NY), 3, np.int8); LIVE['gol'] = []; a_ = []
for i in np.argsort(-gs)[:9]:
    if gs[i] < 5000: continue
    q = np.argwhere((gl == i).any(2)); c = q.mean(0); w_, V_ = np.linalg.eigh(np.cov((q - c).T)); nrm = V_[:, 0]; t_ = (q - c) @ nrm; s_ = (q - c) @ V_[:, 1]; bend = np.polyfit(s_, t_, 2)[0]; nrm = nrm * (-1 if bend < 0 else 1); t_ = (q - c) @ nrm; s2 = (q - c) @ V_[:, 1]; cf = np.polyfit(s2, t_, 2); u = t_ - np.polyval(cf, s2); lo, hi = np.percentile(u, [3, 97]); lv = np.clip(np.floor((u - lo) / max(hi - lo, 1) * 6.999), 0, 6).astype(int); GST[q[:, 0], q[:, 1]] = lv; a_.append((i, int(gs[i]), c, V_[:, 1], cf, lo, hi, nrm, np.ptp(s2)))      # the hollow side is the exit side
def lev(P): i = np.clip(((P[:, 0] - X0) / h).astype(int), 0, NX - 1); j = np.clip(((P[:, 1] - Y0) / h).astype(int), 0, NY - 1); return GST[i, j]
for (i, n_, c, ls, cf, lo, hi, nrm, wd) in a_[:3]:                                                                  # ends of the sheets, between which COPI vesicles shuttle
    for sg in (-1, 1):
        L_ = []
        for v in np.linspace(lo * .8, hi * .8, 5): s_ = sg * wd * .46; q = c + ls * s_ + nrm * (np.polyval(cf, s_) + v); L_.append([round(X0 + q[0] * h, 1), round(Y0 + q[1] * h, 1)])
        LIVE['gol'].append(L_)
n_ = 0
for q, _ in gol_c: P, N = stations(q, 'gol', 9, 16); c = np.array(CISR)[lev(P)]; s_ = R.random(len(P)) < .55; ok = tryocc(P, 2.2, 0.); [add(k_, P[m_], frame(-N[m_], spin=R.uniform(0, 6.283, m_.sum())), c[m_], C_MEM, '', .98) for k_, m_ in (('galt', s_ & ok), ('man2', ~s_ & ok))]; n_ += ok.sum()
P, N = surface('gol', 16000, (-60., -4.)); ok = tryocc(P, 2.6, 0., 3200); add('galt', P[ok], frame(N[ok] * R.choice([-1, 1], ok.sum())[:, None], spin=R.uniform(0, 6.283, ok.sum())), np.array(CISR)[lev(P[ok])], C_MEM, '', .9); n_ += ok.sum(); GOLl = F_['gol'] < -(HT + 2)
log('Golgi', len(a_), 'stacks;', n_, 'enzymes in the membrane')
# ================================================================ lysosomes (dark in the microscope), clear vacuoles and endosomes
from hslab import em, lab, smooth; E_ = em(); LYL = lab('lyso'); bl, bk = ndimage.label(F_['body'] < 0); LIVE['body'] = []; BLAB = np.zeros(bk + 1, np.int8); cutb = (bl[:, :, KZ - 1])
for i in range(1, bk + 1):
    m = cutb == i; n_ = m.sum(); whole = (bl == i).sum()
    if whole < 60: continue
    e = E_[m].mean() if n_ > 20 else None; ls = LYL[bl == i].mean(); BLAB[i] = (1 if e < .43 or (e < .52 and ls > .4) else 3 if e > .60 else 2) if e is not None else (1 if ls > .5 else 2); q = np.argwhere(bl == i).mean(0); LIVE['body'].append([round(float(X0 + q[0] * h)), round(float(Y0 + q[1] * h)), round(float(ZC[int(q[2])])), int(BLAB[i]), int(n_ * h * h), int(whole)])
kindof = lambda P: BLAB[bl[np.clip(((P[:, 0] - X0) / h).astype(int), 0, NX - 1), np.clip(((P[:, 1] - Y0) / h).astype(int), 0, NY - 1), np.clip(((P[:, 2] - ZC[0]) / h + .5).astype(int), 0, NZ - 1)]]; print('  lysosomes, endosomes, clear vacuoles', [(BLAB == k).sum() for k in (1, 2, 3)], LIVE['body'][:20])
for zz, nn in ((None, 0), ((-62., -4.), 16000)):
    if zz is None: Q = [stations(q, 'body', 9, 18) for q, _ in og_c]; P, N = np.concatenate([a for a, _ in Q]), np.concatenate([b for _, b in Q])
    else: P, N = surface('body', nn, zz)
    kk = kindof(P - N * 6)
    a = kk == 1; va = a & (R.random(len(P)) < .16); studs(P[va], N[va], ['vatp'], [(1, 1)], np.array([0]), C_MEM, 'vatpase', .95, .95, oc=.62); b = a & ~va; studs(P[b][:2600], N[b][:2600], ['npc1', 'trpml', 'clc7'], [(3, -1), (2, -1), (3, 1)], np.r_[BLUV, LYSC[:2]], C_MEM, '', .85, 1.); b = kk == 2; studs(P[b][:1200], N[b][:1200], ['npc1', 'trpml', 'clc7', 'tfr', 'vatp'], [(3, -1), (1.5, 0), (2, 1), (2, -1), (.5, 1)], MVBC, C_MEM, ''); b = kk == 3; studs(P[b][:900], N[b][:900], ['tfr', 'glut', 'npc1'], [(3, -1), (2, 0), (1, -1)], np.r_[ERM, ORNG], C_MEM, '')
log('bodies')
# ================================================================ vesicles: place and size from the scan; the darkest ones in the microscope image wear a clathrin coat, those at the Golgi COPI
VE = np.array(GEO['ves']); VE = VE[(np.abs(VE[:, 0]) < 1975) & (np.abs(VE[:, 1]) < 1370) & (VE[:, 2] - VE[:, 3] < 4) & (VE[:, 2] + VE[:, 3] > -78)]; i, j = ((VE[:, 0] - X0) / h).astype(int), ((VE[:, 1] - Y0) / h).astype(int); dk = np.array([E_[max(0, a - 6):a + 7, max(0, b - 6):b + 7].mean() for a, b in zip(i, j)]); oncut = np.abs(VE[:, 2]) < VE[:, 3] * .6; dg = val('gol', VE[:, :3]); thr = np.sort(dk[oncut])[max(6, int(oncut.sum() * .14))]
VK = np.where(oncut & (dk <= thr) & (VE[:, 3] < 29), 1, np.where((dg < 62) & (R.random(len(VE)) < .62) & (VE[:, 3] < 27), 2, 0)); PHI = (1 + 5 ** .5) / 2
def bucky():
    base = [(0, 1, 3 * PHI), (1, 2 + PHI, 2 * PHI), (PHI, 2, 2 * PHI + 1)]; V = set()
    for b in base:
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    for pr in ((0, 1, 2), (1, 2, 0), (2, 0, 1)): q = (b[0] * sx, b[1] * sy, b[2] * sz); V.add(tuple(round(q[i], 6) + 0.0 for i in pr))
    V = np.array(sorted(V)); E = [(i, j) for i in range(len(V)) for j in range(i) if abs(np.linalg.norm(V[i] - V[j]) - 2) < 1e-3]; return V / 2, np.array(E)
BV, BE = bucky(); EDGE = INFO['clath']['edge']; from scipy.spatial.transform import Rotation as Ro_
def sph(n, r, c): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i + R.uniform(0, 6); u = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; return u, np.asarray(c) + u * r
def cargo(c, r, cols, n):
    Ri = r - HT - 2.5; m = n * 25; u = R.normal(size=(m, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; P = c + u * (Ri * R.random(m) ** .33)[:, None]; P = P[(P[:, 2] < 0) & (P[:, 2] > -62)]; k = tryocc(P, 2.6, .1, n); P = P[k]; add('alb', P[::2], None, pick(cols, len(P[::2])), C_LUMEN, 'vescargo', .82); add('aat', P[1::2], None, pick(cols, len(P[1::2])), C_LUMEN, 'vescargo', .9)
MTT = cKDTree(np.concatenate(MTS)); mtfree = lambda P, m=5.: MTT.query(P)[0] > 12.7 + m                           # nothing grows into a microtubule
ri_ = VE[:, 3] - HT; gl = np.sqrt(np.maximum(ri_ ** 2 - VE[:, 2] ** 2, 0)) < 9; cap_ = gl & (VE[:, 2] > 0); VE[gl & (VE[:, 2] <= 0) & (-VE[:, 2] < VE[:, 3] + HT), 2] -= 9.                 # a glancing cut through the very top or bottom of a vesicle shows nothing: leave it out, or whole
VE, VK = VE[~cap_], VK[~cap_]; HV = int(np.hypot(VE[:, 0] - 140.4, VE[:, 1] - 701.6).argmin()); VK[HV] = 1; LIVE['ccv'] = [round(float(x), 1) for x in VE[HV]]                                      # this one keeps its cage whole
nk = [0, 0, 0]; LIVE['ves'] = []
for iv, ((x, y, z, r), kd) in enumerate(zip(VE, VK)):
    c = np.array([x, y, z]); cut = z + r > .5 and iv != HV; bowl(c, r + HT, -z if cut else 99, TAN, C_MEM, ('vesicle', 'ccv', 'copi')[kd]); nk[kd] += 1; cl = (lambda P: P[:, 2] < 1.5) if iv != HV else (lambda P: np.ones(len(P), bool)); LIVE['ves'].append([round(x, 1), round(y, 1), round(z, 1), round(r, 1), int(kd)])
    if kd == 1:
        M = Ro_.random(random_state=int(R.integers(1 << 30))).as_matrix(); sc = (r + 13.5) / (EDGE * 2.478); V = BV @ M.T * EDGE * sc; mid = (V[BE[:, 0]] + V[BE[:, 1]]) / 2; e = V[BE[:, 1]] - V[BE[:, 0]]; k = cl(mid + c); k &= mtfree(mid + c, 6.); add('clath', mid[k] + c, frame(e[k], mid[k]), pick(CLA, k.sum(), [5, 3, 2]), C_COAT, 'clathrin', sc); occ(mid[k][::2] + c, 6); u, P = sph(26, r + 6.4, c); k = cl(P) & mtfree(P, 4.); add('ap2', P[k], frame(u[k], spin=R.uniform(0, 6.28, k.sum())), pick(APC, k.sum()), C_COAT, 'ap2', .72)
    elif kd == 2: u, P = sph(22, r + 9.2, c); k = cl(P) & (val(FREE, P) > 5) & mtfree(P, 7.); add('copi', P[k], frame(u[k], spin=R.uniform(0, 6.28, k.sum())), 0, C_COAT, 'copi', .72); occ(P[k], 6)
    else: u, P = sph(int(4 * math.pi * r * r / 150), r + .6, c); k = cl(P) & (R.random(len(P)) < .7) & mtfree(P, 5.); add('glut', P[k][::2], frame(u[k][::2]), pick(np.r_[ERM, BLUV, ORNG[:1]], len(P[k][::2]), [2, 2, 2, 1, 2, 1, 3, 2, 1, 1.5]), C_MEM, '', .9); add('gsec', P[k][1::2] + u[k][1::2], frame(u[k][1::2]), pick(np.r_[ERM, BLUV], len(P[k][1::2])), C_MEM, '', .62); add('rab1', P[k][::3] + u[k][::3] * 4.6, frame(u[k][::3]), pick(np.r_[col('#12C4BC'), col('#2A8FE0'), col('#F0C24A')], len(P[k][::3])), C_MEM, 'rab', 1.)
    if cut: cargo(c, r, [ORNG, ORNG, np.r_[BLUV[:1], MVBC[:1]], LYSC[:2], np.r_[col('#C24CC0', '#F24A84')]][R.integers(0, 5)], int(r * 1.6))
log('vesicles', len(VE), 'plain, clathrin, COPI:', nk)
exec(open('scene8c.py').read())
