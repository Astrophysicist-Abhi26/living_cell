# scene2.py — organelles, vesicles, chromatin, junctions, cytoskeleton, polysomes and the protein soups (runs inside scene.py)
def rim_studs(P, n, species, w, cols, cw, cat, kd, zlo=-.8, zhi=1.2, smin=1., smax=1., side=None, oc=.6):
    """proteins sitting in the cut edge of a membrane; side +1 = big domain outside, -1 = inside"""
    m = len(P)
    if not m: return
    sp = R.choice(len(species), m, p=np.asarray([w_[0] for w_ in w], float) / sum(w_[0] for w_ in w)); sg = np.array([w_[1] for w_ in w])[sp] if side is None else np.full(m, side); sg = np.where(sg == 0, R.choice([-1, 1], m), sg); s = R.uniform(smin, smax, m); z = R.uniform(zlo, zhi, m); c = pick(cols, m, cw)
    for j, k_ in enumerate(species):
        q = sp == j
        if q.any(): add(k_, v3(P[q], z[q]), frame(v3(n[q] * sg[q][:, None]), spin=R.uniform(0, 6.283, q.sum())), c[q], cat, kd, s[q], oc)
# ================================================================ ER: membrane machines in the rim, ribosomes on the cytosolic wall
nb = 0
for q, n in er_c:
    P, nn, u = stations(q, 7, 17); f = bil(NEout, P); k = f > 6; P, nn = P[k], nn[k]; dp = np.min([np.hypot(P[:, 0] - x, P[:, 1] - y) for x, y, _ in LIVE['pores']], 0); k = dp > 58; P, nn = P[k], nn[k]
    rim_studs(P, nn, ['ost', 'serca', 'emc', 'spc', 'soat', 'ip3r', 'dgat', 'cyp'], [(3, -1), (3, 1), (2.6, -1), (2, -1), (1.6, 0), (.35, 1), (1.6, 0), (2.4, 1)], ERM, ERW, C_MEM, '', smin=.82, smax=1.0)
    for z0, dens in ((-17, 25), (-44, 27)):
        P, nn, u = stations(q, dens * .82, dens * 1.35); near = np.exp(-(np.maximum(bil(NEout, P) - 40, 0) / 190) ** 2); keep = R.random(len(P)) < .16 + .84 * near; P, nn = P[keep], nn[keep]
        if not len(P): continue
        z = z0 + R.uniform(-5, 5, len(P)); C = P + nn * (HT + bulge('er', z) + 14.2)[:, None]; ok = (bil(ER, C) > 12) & (bil(SOLID, C) > 13) & (bil(PM, C) < -16); C, nn, z = C[ok], nn[ok], z[ok]; P3 = v3(C, z); ok = tryocc(P3, 11.8, .2); add('ribo', P3[ok], frame(-v3(nn[ok], .25), spin=R.uniform(0, 6.283, ok.sum())), pick(RBO, ok.sum(), [4, 3, 2, 2, 2]), C_RIBO, 'erribo', .97); nb += ok.sum(); LIVE.setdefault('erribo', []).extend([[*(p - m * (14.2 + 2 * HT + 1)).round(1).tolist(), round(float(z_), 1), *m.round(2).tolist()] for p, m, z_ in zip(C[ok], nn[ok], z[ok]) if z_ > -30])
log('ER ribosomes', nb)
# ================================================================ mitochondria
def crista_tips(m): return [(p[-1], (p[-1] - p[-3]) / (np.linalg.norm(p[-1] - p[-3]) + 1e-9)) for p in m['cr']] + [(p[0], (p[0] - p[2]) / (np.linalg.norm(p[0] - p[2]) + 1e-9)) for p in m['cr'][-3:] if len(p) < 40]
LIVE['atp'] = []; MB = []
for mi, m in enumerate(MI):
    om, im = m['om'], m['im']; pts = np.concatenate([q for q, _ in im_c[mi]]); nrm_ = np.concatenate([n for _, n in im_c[mi]]); tree = cKDTree(pts)
    for tip, d in crista_tips(m):                                                                                                       # ATP synthase dimers on the crista rims
        for z0 in (.5, -13, -27):
            for sg in (-1, 1):
                a = math.radians(43 + R.normal(0, 4)) * sg; dd = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)]); _, i = tree.query(tip + dd * 11); p, nn = pts[i], -nrm_[i]
                if nn @ d < -.2 or np.linalg.norm(p - tip) > 22: continue
                nn = nn * .55 + dd * .45; nn /= np.linalg.norm(nn); c = np.array([*p, z0 + sg * .6]); hd = c + v3(nn)[0] * 13.5
                if bil(im, hd[None, :2])[0] > -4.5: continue
                if not tryocc(hd[None], 5.6, 0.)[0]: continue
                occ(c + v3(nn)[0] * 5, 3.5); qn = frame(v3(nn, .03), spin=np.array([R.uniform(0, 6.283)]))[0]; add('atps', c, qn, 0, C_MITO, 'atpsyn'); LIVE['atp'].append([*c.round(2).tolist(), *qn.round(4).tolist(), mi])
    if mi == 2:                                                                                                                         # the featured synthase (same choice as in tour.js): nothing between it and the camera
        Q_ = [e for e in LIVE['atp'] if e[7] == 2 and e[2] > -3]; e = min(Q_, key=lambda e: math.hypot(e[0] - 521, e[1] + 822)); from scipy.spatial.transform import Rotation as Ro_; zz = Ro_.from_quat(e[3:7]).apply([0, 0, 1.]); sd_ = np.array([-zz[1], zz[0], 0]); sd_ /= np.linalg.norm(sd_); featured = np.array(e[:3]); occ(np.array([featured + zz * a_ + sd_ * b_ + [0, 0, z_] for a_ in (2, 13, 24) for b_ in (12, 24, 36) for z_ in (-9, 2)]), 7.5)
    c0 = m['sp'][int(len(m['sp']) * .62)]; ok = False                                                                                 # pyruvate dehydrogenase core, mitoribosomes, HSP60, DNA nucleoid
    for key, r_, n_, kd, cc, sc in [('e2core', 14, 2, 'pdh', '#4FD6EE', 1.12), ('mitorib', 14, 3, 'mitoribo', None, 1), ('hsp60', 10, 5, 'hsp60', '#5AA8F8', 1), ('gdh', 6, 8, '', '#D94FC8', 1)]:
        ij = np.argwhere(im < -(r_ + 4)); 
        if not len(ij): continue
        k = ij[R.integers(0, len(ij), 500)]; P = np.c_[X0 + k[:, 0] * H, Y0 + k[:, 1] * H, -R.uniform(r_ * .35, r_ * 1.4, 500)]; P = P[tryocc(P, r_ * .92, 0., n_)]; add(key, P, None, col(cc)[0] if cc else 0, C_LUMEN if key != 'mitorib' else C_RIBO, kd, sc)
    ij = np.argwhere(im < -13); k = ij[R.integers(0, len(ij), 60)]; P = np.c_[X0 + k[:, 0] * H, Y0 + k[:, 1] * H, np.full(60, -11.)]; P = P[tryocc(P, 11, 0., 2)]
    for p in P:                                                                                                                         # nucleoid: compact loops of mtDNA with TFAM
        th = np.linspace(0, 2 * np.pi * 5, 90); ax = R.normal(size=(5, 3)); r_ = 15 + 3 * np.sin(th * 2.2 + 1); q = p + np.c_[r_ * np.cos(th), r_ * .8 * np.sin(th * 1.02 + .5), 5 * np.sin(th * 1.6)]; q = q[bil(im, q[:, :2]) < -3]; q[:, 2] = np.minimum(q[:, 2], -2)
        if len(q) > 20: tube(q, 1.1, col('#3FE0E6')[0], C_CHROM, 1, kd='nucleoid'); add('tfam', q[::7] + R.normal(0, 1.5, (len(q[::7]), 3)), None, col('#8FF0F0')[0], C_LUMEN, '', .9)
    for q, n in im_c[mi]:                                                                                                               # respiratory chain and carriers in the inner membrane
        P, nn, u = stations(q, 34, 66); C = v3(P - nn * 9, -4); ok = tryocc(C, 7.5, .1); ok &= bil(im, C[:, :2]) < -5; k = np.where(ok)[0]; add('resp', v3(P[k], R.uniform(-9, -3, len(k))), frame(v3(-nn[k]), spin=R.uniform(0, 6.283, len(k))), 0, C_MITO, 'respirasome', .9)
        P, nn, u = stations(q, 8, 15); rim_studs(P, nn, ['ant', 'mcu', 'tim22', 'sdh'], [(7, 0), (.8, -1), (.6, 0), (1.8, -1)], np.r_[MIM, MIM, ERM[:1]], None, C_MITO, '', -.6, .5, .92, 1.0, oc=.5)
    for q, n in om_c[mi]:
        P, nn, u = stations(q, 9, 20); rim_studs(P, nn, ['vdac', 'tom', 'hxk', 'miro'], [(4, 0), (2.4, 1), (2, 1), (1.8, 1)], np.r_[MIM, MIM, ERM], None, C_MEM, '', -.6, .8, .85, 1.0)
        for z0 in (-22, -44): P, nn, u = stations(q, 26, 60); P = P + nn * (HT - .5 + bulge('om', np.full(len(P), z0)))[:, None]; add('tom', v3(P, z0 + R.uniform(-6, 6, len(P))), frame(v3(nn), spin=R.uniform(0, 6.283, len(P))), pick(np.r_[MIM, ERM[:2]], len(P)), C_MEM, '', .8, .4)
    MB.append(fill((im < -4), lambda P, r: bil(im, P[:, :2]) < -(HT + .3 + r), ['aco', 'mdh', 'cs', 'aldh2', 'sod2', 'fum', 'tfp', 'thio', 'gdh', 'hsp60', 'clpp', 'tfam'], MAT, .033, (-50, 1.5), C_LUMEN, '', .1, .68, [6, 8, 7, 5, 8, 4, 1.5, 4, 1.6, .5, .8, 1.5], MATW, 1.55, 14, .85, 1.1))
    fill((om < -5) & (im > 5), lambda P, r: (bil(om, P[:, :2]) < -(HT + r * .8)) & (bil(im, P[:, :2]) > HT + r * .8), ['cytc', 'ak2'], MAT[[1, 3, 5, 7]], .020, (-40, 0), C_LUMEN, '', .2, .74, [5, 2], None, 1.2, 8, .95, 1.05)
log('mitochondria', len(LIVE['atp']), 'ATP synthases; matrix', MB)
# ================================================================ Golgi: cisterna colours run cis (blue) → trans (red-orange)
CISL = [np.r_[MAT[[1, 0, 5]], CYT[4]], np.r_[CYT[4:6], MAT[[0]], GOLD[:1]], np.r_[GOLD[:1], CYT[[9]], ORNG[:2], CYT[4:5]], np.r_[ORNG[:2], GOLD[:1], CYT[13:]], np.r_[ORNG], np.r_[LYSC[:2], ORNG[2:]]]; CISR = [col('#2F63F0')[0], col('#C2DC2C')[0], col('#D8CF2A')[0], col('#F48C24')[0], col('#F2742A')[0], col('#EE5530')[0]]; LIVE['golgi'] = []
def cis_of(P):
    d = np.stack([bil(f, P) for g in D['G'] for f in g['f']], 1); k = d.argmin(1); lv = np.concatenate([np.round(np.linspace(0, 5, len(g['f']))) for g in D['G']]).astype(int); return lv[k], d.min(1), np.concatenate([np.full(len(g['f']), i) for i, g in enumerate(D['G'])])[k]
for q, n in gol_c:
    P, nn, u = stations(q, 9, 16); lv, dd, _ = cis_of(P); c = np.array(CISR)[lv]; m = len(P); sp = R.random(m) < .55
    for k_, s_, sg in (('galt', sp, -1), ('man2', ~sp, -1)): add(k_, v3(P[s_], R.uniform(-.6, .7, s_.sum())), frame(v3(-nn[s_]), spin=R.uniform(0, 6.283, s_.sum())), c[s_], C_MEM, '', .98, .5)
    for z0 in (-24, -48): P, nn, u = stations(q, 26, 52); lv, dd, _ = cis_of(P); P = P + nn * (HT - .3); add('galt', v3(P, z0 + R.uniform(-8, 8, len(P))), frame(v3(nn), spin=R.uniform(0, 6.283, len(P))), np.array(CISR)[lv], C_MEM, '', .9)
fill(GOL < -4, lambda P, r: bil(GOL, P[:, :2]) < -(HT + r * .80), ['galt', 'man2', 'alb', 'aat', 'hexa', 'gba'], None, .052, (-34, 1.0), C_LUMEN, '', .05, .62, [3, 2, 4, 3, 1, 1], None, 1.45, 16, .8, 1.0, lambda P, sp: np.array([pick(CISL[l], 1)[0] for l in cis_of(P[:, :2])[0]], np.uint8) if len(P) else np.zeros(0, np.uint8))
for gi, g in enumerate(D['G']):                                                                                                                             # golgins and GRASP tethers bridging the cisternae
    for a, b in zip(g['ks'][:-1], g['ks'][1:]):
        for t_ in range(R.integers(2, 4)):
            r_ = g['rc'] + (a + .5) * g['sp']; hw = min(g['half'][g['ks'].index(a)], g['half'][g['ks'].index(b)]) * .82; arc0 = R.uniform(-hw, hw)
            for j in range(R.integers(2, 6)):
                arc = arc0 + j * 9.5
                if abs(arc) > hw: continue
                th = g['ang'] + arc / r_; e = np.array([math.cos(th), math.sin(th)]); tt = np.array([-e[1], e[0]]); w_ = 5.5 * math.sin(arc / 38 + (a + .5) * 1.7); p = g['cc'] + e * (r_ + w_); hh_ = R.uniform(-3, 2)
                if j % 3 == 0: add('trapp', v3(p, hh_), frame(v3(tt), spin=np.array([R.uniform(0, 6.28)])), pick(WHT, 1)[0], C_MEM, 'golgin', .78, .4)
                else: q3 = np.array([[*(p + e * s_ * 9.5 + tt * R.normal(0, 1.2)), hh_ + 2.5 * (1 - s_ * s_)] for s_ in np.linspace(-1, 1, 6)]); tube(q3, 1.25, pick(WHT, 1)[0], C_MEM, 2, kd='golgin')
LIVE['gol'] = [[[*(g['cc'] + np.array([math.cos(g['ang'] + sg * h_ / (g['rc'] + k_ * g['sp'])), math.sin(g['ang'] + sg * h_ / (g['rc'] + k_ * g['sp']))]) * (g['rc'] + k_ * g['sp'])).round(1).tolist()] for k_, h_ in zip(g['ks'], g['half'])] for g in D['G'] for sg in (-1, 1)]
log('Golgi')
# ================================================================ lysosomes, multivesicular body, peroxisomes, endosome, lipid droplet
def lumen(k, sp, cols, dens, kd, w=None, cw=None, extra=None, pack=.68):
    f = OG[k][0]; IL = D['ILV'].get(k, [])
    clr = lambda P, r: (bil(f, P[:, :2]) < -(HT + r * .9)) & (np.min([np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) - s for q, s in IL], 0) > r * .8 + 3.5 if IL else True)
    return fill(f < -4, clr, sp, cols, dens, (-56, 1.5), C_LUMEN, '', .1, pack, w, cw, 1.5, 14)
def ilvs(k, cols, sp):
    for q, s in D['ILV'].get(k, []):
        z = -s * R.uniform(.12, .42); bowl((*q, z), s, -z, TAN, C_MEM, 'ilv', wob=R.uniform(.02, .09)); occ([(*q, z)], min(14, s)); m = int((s - 5) ** 2 * .085) + 2; Ri = s - 5.6
        if Ri > 5: a = R.uniform(0, 6.283, m * 12); r_ = Ri * np.sqrt(R.random(m * 12)); P = np.c_[q[0] + r_ * np.cos(a), q[1] + r_ * np.sin(a), np.full(m * 12, 0.)]; P[:, 2] = 1.0 - R.random(m * 12) ** 1.5 * np.sqrt(np.maximum(Ri ** 2 - r_ ** 2, 0)) * .9; ok = np.linalg.norm(P - [*q, z], axis=1) < Ri - 2.4; P = P[ok]; P = P[local_rsa(P, 2.55, m)]; add(sp[0], P[::2], None, pick(cols, len(P[::2])), C_LUMEN, 'ilvcargo', .72); add(sp[1], P[1::2], None, pick(cols, len(P[1::2])), C_LUMEN, 'ilvcargo', .72)
        a = np.arange(0, 6.283, 10 / s) + R.uniform(0, 6); a = a[R.random(len(a)) < .55]; rc = math.sqrt(max(s * s - z * z, 1)) - 2.6; add(sp[0], np.c_[q[0] + rc * np.cos(a), q[1] + rc * np.sin(a), R.uniform(-1, 1, len(a))], None, pick(cols, len(a)), C_MEM, 'ilvcargo', .7)
def local_rsa(P, r, n):
    keep = []
    for i, p in enumerate(P):
        if len(keep) >= n: break
        if all(np.sum((p - P[j]) ** 2) > (2 * r) ** 2 for j in keep): keep.append(i)
    return np.array(keep, int)
ilvs('mvb', MVBC, ['eno', 'gapdh'])
for k in ('lyso1', 'lyso2'): ilvs(k, np.r_[LYSC, BLUV[:1]], ['eno', 'gapdh'])
ilvs('endo', ORNG, ['eno', 'gapdh'])
lumen('mvb', ['ctsd', 'gba', 'hexa', 'alb', 'tf'], MVBC, .029, 'mvbprot', [4, 3, 3, 3, 2], [5, 4, 1.2, 1.4, .8, 3])
for k in ('lyso1', 'lyso2'): lumen(k, ['ctsd', 'gba', 'hexa'], LYSC, .044, 'lysenz', [5, 4, 3], [4, 4, 3, 2, 2])
for k in ('perox1', 'perox2'): lumen(k, ['cat', 'acaa'], PERC, .034, 'perenz', [6, 4])
lumen('endo', ['tf', 'alb', 'igg'], np.r_[ORNG, BLUV[:1], GOLD[:1]], .016, 'endocargo')
for k in OG:                                                                                                                                                # proteins in and on the limiting membranes
    for q, n in og_c[k]:
        P, nn, u = stations(q, 8, 17)
        if k == 'mvb': rim_studs(P, nn, ['npc1', 'trpml', 'clc7', 'arp23'], [(3, -1), (1.5, 0), (2, 1), (2.4, 1)], MVBC, [5, 4, 1.4, 1.2, 1, 3], C_MEM, '', -1, 1.6, .8, 1.0); P, nn, u = stations(q, 13, 26); add('arp23', v3(P + nn * (HT + 4.5 + bulge('org', np.full(len(P), 14.)))[:, None], R.uniform(-22, -6, len(P))), None, pick(MVBC, len(P), [5, 4, 1.4, 1.2, 1, 3]), C_MEM, '', .85, .5)
        elif 'lyso' in k:
            rim_studs(P, nn, ['npc1', 'trpml', 'clc7'], [(3, -1), (2, -1), (3, 1)], np.r_[BLUV, LYSC[:2]], [4, 4, 2, 1, 1], C_MEM, '', -1, 1, .85, 1.0)
            for z0 in (-3, -34): P, nn, u = stations(q, 38, 74); add('vatp', v3(P + nn * bulge('org', np.full(len(P), z0))[:, None], z0 + R.uniform(-3, 2, len(P))), frame(v3(nn), spin=R.uniform(0, 6.283, len(P))), 0, C_MEM, 'vatpase', .95, .5)
            for z0 in (-14, -30): P, nn, u = stations(q, 60, 130); add('mtor', v3(P + nn * (HT + 4 + bulge('org', np.full(len(P), z0)))[:, None], z0 + R.uniform(-5, 5, len(P))), None, pick(BLUV, len(P)), C_MEM, '', .7, .4)
        elif k == 'ld':
            for z0 in (-1, -10, -20, -30, -40):                                                                                              # perilipin: amphipathic helices lying on the lipid monolayer
                P, nn, u = stations(q, 7, 15); tt = np.c_[-nn[:, 1], nn[:, 0]]; [tube(np.array([[*(p_ + n_ * (3.4 + bulge('ld', np.array([z0]))[0]) + t_ * s_ * L_), min(z0 + dz * s_, 1.5)] for s_ in (-1, -.3, .3, 1)]), .85, c_, C_MEM, 2, kd='perilipin') for p_, n_, t_, L_, dz, c_ in zip(P, nn, tt, R.uniform(2.5, 6, len(P)), R.normal(0, 3, len(P)), pick(np.r_[GOLD[:2], CYT[4:5], ERM[:2]], len(P)))]
            P, nn, u = stations(q, 110, 190); add('seipin', v3(P + nn * 4.5, -2), frame(v3(nn)), pick(ERM, len(P)), C_MEM, '')
        else: rim_studs(P, nn, ['abcd1'] if 'perox' in k else ['tfr', 'glut', 'npc1'], [(1, 1)] if 'perox' in k else [(3, -1), (2, 0), (1, -1)], np.r_[ERM, PERC[:2]] if 'perox' in k else np.r_[ERM, ORNG], None, C_MEM, '', -.6, .8, .85, 1.0)
log('organelles')
# ================================================================ vesicles: clathrin cages, COPI, COPII, plain transport vesicles
PHI = (1 + 5 ** .5) / 2
def bucky():
    base = [(0, 1, 3 * PHI), (1, 2 + PHI, 2 * PHI), (PHI, 2, 2 * PHI + 1)]; V = set()
    for b in base:
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    for pr in ((0, 1, 2), (1, 2, 0), (2, 0, 1)): q = (b[0] * sx, b[1] * sy, b[2] * sz); V.add(tuple(round(q[i], 6) + 0.0 for i in pr))
    V = np.array(sorted(V)); E = [(i, j) for i in range(len(V)) for j in range(i) if abs(np.linalg.norm(V[i] - V[j]) - 2) < 1e-3]; return V / 2, np.array(E)
BV, BE = bucky(); EDGE = INFO['clath']['edge']
def cage(c, scale, q=None, keep=None, colr=CLA):
    """60 clathrin triskelia on a truncated icosahedron; every edge is the real leg bundle cut from the 1XI4 coat"""
    from scipy.spatial.transform import Rotation as Ro
    M = Ro.from_quat(q if q is not None else rq(1)[0]).as_matrix(); V = BV @ M.T * EDGE * scale; mid = (V[BE[:, 0]] + V[BE[:, 1]]) / 2; e = V[BE[:, 1]] - V[BE[:, 0]]; k = np.ones(len(mid), bool) if keep is None else keep(mid + c); add('clath', mid[k] + c, frame(e[k], mid[k]), pick(colr, k.sum(), [5, 3, 2]), C_COAT, 'clathrin', scale); return V + c, mid[k]
def sph(n, r, c, zmax=None): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i + R.uniform(0, 6); u = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; return u, np.asarray(c) + u * r
def vesicle(kd, x, y, z, r, cut=None):
    c = np.array([x, y, z]); cut = R.random() < .5 if cut is None else cut
    if kd == 'ccv':
        z = -46 + 6; c[2] = z; rv = min(r, 29); bowl(c, rv, 99, TAN, C_MEM, 'ccv'); cage(c, 1.0); u, P = sph(26, rv + 5.4, c); add('ap2', P, frame(u, spin=R.uniform(0, 6.28, len(u))), pick(APC, len(P)), C_COAT, 'ap2', .72); u, P = sph(9, rv + .4, c); add('glut', P, frame(u), pick(ERM, len(P)), C_MEM, '', .8); occ(sph(40, 36, c)[1], 12); return
    if kd == 'copi':
        cut = R.random() < .45; c[2] = z = -r * .18 if cut else -r - 10; bowl(c, r, -z if cut else 99, TAN, C_MEM, 'copi'); u, P = sph(20, r + 8.2, c); k = P[:, 2] < (4 if cut else 99); add('copi', P[k], frame(u[k], spin=R.uniform(0, 6.28, k.sum())), 0, C_COAT, 'copi', .72); occ(sph(30, r + 6, c)[1], 9)
        if cut: carg(c, r, ORNG, 26)
        return
    if kd == 'copii':
        cut = R.random() < .5; c[2] = z = -r * .15 if cut else -r - 8; bowl(c, r, -z if cut else 99, TAN, C_MEM, 'copii'); V = BV * 0; t = 24; u, P = sph(t, r + 5.8, c); k = P[:, 2] < (3 if cut else 99); tg = np.cross(u, rq(t)[:, :3]); add('copii', P[k], frame(tg[k], u[k]), 0, C_COAT, 'copii', .9); occ(sph(30, r + 5, c)[1], 8)
        if cut: carg(c, r, np.r_[ERL[:3]], 26)
        return
    if cut: c[2] = z = -r * R.uniform(.05, .3); bowl(c, r, -z, TAN, C_MEM, 'vesicle'); carg(c, r, [ORNG, ORNG, np.r_[BLUV[:1], CYT[4:5]], LYSC[:2], np.r_[CYT[[4, 9, 11, 13]]]][R.integers(0, 5)], int(r * 1.5))
    else: c[2] = z = -r + R.uniform(-1, 6); bowl(c, r, 99, TAN, C_MEM, 'vesicle')
    u, P = sph(int(4 * math.pi * r * r / 150), r + .6, c); k = (P[:, 2] < (2 if cut else 99)) & (R.random(len(P)) < .62); add('glut', P[k][::2], frame(u[k][::2]), pick(np.r_[ERM, BLUV, ORNG[:1]], len(P[k][::2]), [2, 2, 2, 1, 2, 1, 3, 2, 1, 1.5]), C_MEM, '', .9); add('gsec', P[k][1::2] + u[k][1::2], frame(u[k][1::2]), pick(np.r_[ERM, BLUV], len(P[k][1::2])), C_MEM, '', .62); occ(sph(24, r - 3, c)[1], 9)
def carg(c, r, cols, n):
    Ri = r - 6.5; m = n * 25; u = R.normal(size=(m, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; P = c + u * (Ri * R.random(m) ** .33)[:, None]; P = P[(P[:, 2] < 1.5) & (P[:, 2] > c[2] - Ri * .75)]; P = P[np.argsort(-P[:, 2] + R.random(len(P)) * 14)]; k = local_rsa(P, 2.75, n); add('alb', P[k][::2], None, pick(cols, len(P[k][::2])), C_LUMEN, 'vescargo', .82); add('aat', P[k][1::2], None, pick(cols, len(P[k][1::2])), C_LUMEN, 'vescargo', .9)
for kd, x, y, z, r in D['VES']: vesicle(kd, x, y, z, r)
log('vesicles', len(BW))
exec(open('scene3.py').read())
