# scene.py — builds the whole v4 cell from the plan: every molecule, tube and membrane with its colour, category and info card
from sc_core import *
import time, sys
T0 = time.time()
def log(*a): print(f'{time.time() - T0:6.1f}s', *a, flush=True)
PM, NB, ER, NE, NUC, GOL, SOLID, MTD = (D[k] for k in ('PM', 'NB', 'ER', 'NE', 'NUC', 'GOL', 'SOLID', 'MTD')); NC, RN, DNE, CEN = D['NC'], D['RN'], D['DNE'], D['CEN']; OG = D['OG']; MI = D['MI']
xs = X0 + np.arange(SH[0]) * H; ys = Y0 + np.arange(SH[1]) * H; GX, GY = np.meshgrid(xs, ys, indexing='ij'); rnuc = np.hypot(GX - NC[0], GY - NC[1]); INNUC = NUC < 0
ORGF = np.minimum.reduce([f for f, _ in OG.values()]); OMF = np.minimum.reduce([m['om'] for m in MI]); NEout = NUC - DNE          # >0 outside the envelope
LIVE = dict()                                                                                                                                    # things the page animates
# ================================================================ colours
TAN = col('#D9C6A0')[0]
CYT = col('#D9A413', '#CB9118', '#B768E4', '#BC34DC', '#14A590', '#1F9288', '#C96420', '#B8541C', '#E08A2C', '#97AE22', '#2F9640', '#2F88F4', '#DA3C6E', '#F0C23C'); CYTW = [9.5, 7.5, 3, 4.4, 4.2, 3.4, 5, 3.2, 3.6, 2, 1.6, 1.1, 1.4, 3.6]
ERM = col('#F2E0B8', '#F6CBA8', '#D2BECE', '#E9E6AE', '#F1E8D4', '#E7D3B0'); ERW = [5, 4, 3.5, 2, 3, 3]; ERL = col('#E6381E', '#2E6EEE', '#F08C24', '#2CA894', '#E4B324', '#8C42D6', '#9CC02A'); ERLW = [9, 7, 4, 2.4, 2, 1, 1]
RBO = col('#DCC2A2', '#DBC6C2', '#CBAE94', '#EBD6B8', '#CDB4BC'); POLY = col('#4CB8FC', '#7FD0FA', '#38A4F2')
MTC_ = col('#D8C8A2')[0]; GOLD = col('#DDA41E', '#EBC244', '#B07F16'); CENC = col('#DDCFAE')[0]; ACT = col('#E4D6AC', '#DCCB9A', '#EADFBE')
MAT = col('#3179F8', '#2154E6', '#4ABBFA', '#42D4F2', '#2D90F0', '#6E44EA', '#CC40CE', '#1D3CD0', '#59A6FF'); MATW = [6.5, 4.6, 4, 2.4, 3.4, 1.2, .8, 1.8, 2]; MIM = col('#4198FA', '#2D70F4', '#63C6FC')
NBLU = [col('#2C8ADC', '#2478CC', '#3B9CE8'), col('#4C4CCB', '#4238B4', '#5E62DE'), col('#1FA39A', '#168A88', '#2ABBA0'), col('#2A62C8', '#2350B0', '#3676DA')]
SPK = col('#F2B254', '#F8CA70', '#E29E40'); NOLR = col('#DC2058', '#B41A3C', '#C62A62'); NOLO = col('#F46E48', '#F68E54', '#F05A34'); FCP = col('#D87890', '#F6C494', '#EA9490', '#E6A080'); DFC = col('#F4701E', '#D61440', '#F08A2C')
MVBC = col('#42DCC2', '#30C292', '#C2E058', '#309FE4', '#F2B432', '#6FE8D6'); LYSC = col('#E63C1E', '#F2661E', '#F79C2A', '#B42414', '#D84A24'); PERC = col('#D3E44C', '#90CA42', '#F4C634', '#B8D83C')
ORNG = col('#F27C1E', '#F7A02C', '#E4581E'); BLUV = col('#2F62F4', '#7C54DC', '#4E46D6'); CLA = col('#F6D216', '#D6D422', '#EBBE12'); APC = col('#C09040', '#A87A30')
CADR = col('#FF4A28', '#F4341E', '#FF6A48'); CADC = col('#35E0DA', '#22C8D2', '#5BEBE2'); CATB = col('#3F50F0', '#2E88F4', '#2B3AD0'); ANG = col('#F4B90A', '#E4A408'); GJ = col('#2F9EF2', '#2478DC', '#4AB6F8'); CLD = col('#3C6EF6', '#5A8CFA')
KER = col('#2EB8DC', '#2094CC'); IFC = col('#A8884A', '#C4A25E', '#8E7038'); MRN = col('#F6F0DC')[0]; NRNA = col('#FF6A30', '#FF8A3A', '#F04A28'); EXB = col('#2F5EEA', '#3C8AF4', '#5E4EE2', '#2CBAEA', '#1F3EC4'); ECMC = col('#3350D8', '#4F78F0')
YG = col('#F4DC3C', '#C6DC50', '#F2E684', '#F7B733'); WHT = col('#F4EFE4', '#EDE4D4', '#FAF7F0'); SAL = col('#D09A84', '#B27C68', '#E0AE98'); CYN = col('#8FE4F4', '#5FD0EC', '#C4F2F8'); DNAC = col('#2FCDB0', '#46B2F2', '#7C74EE')
# ================================================================ membranes: outlines the page turns into walls and rims
def ring(p): return p if np.linalg.norm(p[0] - p[-1]) < 1e-3 else p
er_c = []
PM0 = D['PM0']
for p in D['C']['PM']:
    q, n = contour(p, 'pm', PM, 4.6, TAN, C_MEM, 'pm')
    if len(q) < 200: CT.pop(); continue
    PMQ = (q, n); CT.pop(); mv = bil(PM0, q) > 9; k = np.where(np.diff(mv.astype(int)) != 0)[0]; r0_ = k[0] + 1; q2 = np.r_[q[r0_:-1], q[:r0_ + 1]]; m2 = np.r_[mv[r0_:-1], mv[:r0_ + 1]]; e = np.r_[0, np.where(np.diff(m2.astype(int)) != 0)[0] + 1, len(q2) - 1]      # body wall and microvilli get their own depth profile
    for u, v in zip(e[:-1], e[1:]):
        if v - u > 1: CT.append(dict(p=q2[u:v + 1], prof='mv' if m2[(u + v) // 2] else 'pm', closed=False, c=int(TAN), cat=C_MEM, kd=kind('mv' if m2[(u + v) // 2] else 'pm')))
for p in D['C']['ER']:
    if np.linalg.norm(p - NC, axis=1).max() < RN + DNE + 14: contour(p, 'ne', ER, 3.6, TAN, C_MEM, 'ne')
    else: er_c.append(contour(p, 'er', ER, 4.4, TAN, C_MEM, 'er'))
gol_c = [contour(p, 'gol', GOL, 4.0, TAN, C_MEM, 'golgi') for p in D['C']['GOL']]
om_c = [[contour(p, 'om', m['om'], 4.6, TAN, C_MEM, 'om') for p in m['com']] for m in MI]; im_c = [[contour(p, 'im', m['im'], 3.4, TAN, C_MEM, 'im') for p in m['cim'] if len(p) > 24] for m in MI]
og_c = {k: [contour(p, 'ld' if k == 'ld' else 'org', f, 4.4, TAN, C_MEM, k.rstrip('123')) for p in c if len(p) > 30] for k, (f, c) in OG.items()}
log('outlines', len(CT), 'stations', sum(len(c['p']) for c in CT))
# ================================================================ nuclear pores: cross-section of PDB 7R5J, FG strands, basket and cytoplasmic filaments
LIVE['pores'] = []
for a in D['PORES']:
    e = np.array([math.cos(a), math.sin(a), 0]); t = np.array([-e[1], e[0], 0]); up = np.array([0, 0, 1.]); c = np.array([*NC, 0]) + e * (RN + DNE / 2); W = lambda ax, r, ph: c + e * np.asarray(ax)[..., None] + (t * np.cos(ph)[..., None] + up * np.sin(ph)[..., None]) * np.asarray(r)[..., None]
    M = np.stack([np.cross(up, e), up, e], 1)[None]; add('npc', c + [0, 0, -2.5], m2q(M), 0, C_NPC, 'npc'); LIVE['pores'].append([*c[:2].round(1).tolist(), round(float(a), 4)])
    for s_ in (-1, 1): occ(np.stack([c + e * z_ + t * s_ * 50 + up * -h_ for z_ in (-24, -8, 8, 24) for h_ in (6, 30, 54)]), 13)
    # FG repeats: disordered chains anchored on the inner ring, filling the channel
    n = 54
    for k in range(n):
        ph_ = R.uniform(math.pi * .98, math.pi * 2.02); ax_ = R.normal(0, 9); p0 = W(np.array(ax_), np.array(R.uniform(22, 29)), np.array(ph_)); inw = c + e * R.normal(0, 22) + up * R.uniform(-20, 1) - p0
        box = lambda q: (np.hypot((q - c) @ t, (q - c)[2]) < 25 + max(0, abs((q - c) @ e) - 18) * .5) and abs((q - c) @ e) < 46 and q[2] < 3.5
        w = coil(p0, inw, R.integers(9, 15), 4.6, 1.15, box); tube(spline(w, 2.9), .62, pick(np.r_[WHT, WHT, SAL], 1)[0], C_NPC, 3, kd='fg')
    # nuclear basket: eight filaments joined by a distal ring, then loose TPR tails
    dep, rr = R.uniform(86, 104), 16.5; tl = R.normal(0, 7, 2); axis = -e * dep + t * tl[0]
    for k in range(8):
        f = (k + .5) / 8 * 2 * np.pi; u = np.linspace(0, 1, 9); r_ = 45 - 1.5 * np.sin(u * np.pi) - (45 - rr) * u ** 1.5; q = c - e * 22 + axis * u[:, None] + (t * math.cos(f) + up * math.sin(f) * .72) * r_[:, None] + up * -11 * u[:, None]; q[1:-1] += R.normal(0, 1.1, (7, 3)); q = resample(chaikin(q, 3), 4.2); m = len(q) - 1
        tube(q, 1.5 + .42 * np.sin(np.arange(m + 1) * 1.9 + k) + .9 * (np.arange(m + 1) % 7 == 3), np.where(np.arange(m) < m * .40, WHT[0], np.where(np.arange(m) < m * .62, CYN[2], CYN[0])), C_NPC, 0, kd='basket')
        w = coil(q[-1], axis / dep + (t * math.cos(f) + up * math.sin(f) * .4) * .8, R.integers(7, 14), 6.5, 2.4, drift=-e * .25 + up * -.05); tube(spline(w, 4.2), np.linspace(1.15, .6, len(spline(w, 4.2))), pick(CYN[:2], 1)[0], C_NPC, 4, kd='basket')
    f = np.linspace(0, 2 * np.pi, 15); tube(c - e * 22 + axis + up * -11 + (t * np.cos(f)[:, None] + up * np.sin(f)[:, None] * .72) * rr, 2.1, CYN[1], C_NPC, 0, kd='basket')
    # cytoplasmic filaments (Nup358)
    for k in range(13):
        f = R.uniform(math.pi * .95, math.pi * 2.05); p0 = W(np.array(26.), np.array(R.uniform(36, 48)), np.array(f)); w = coil(p0, e + t * math.cos(f) * .9, R.integers(7, 13), 6.0, 2.2, lambda q: q[2] < 5, drift=e * .1); w = spline(w, 3.4); cc = WHT[0] if R.random() < .7 else SAL[2]; tube(w, .8, cc, C_NPC, 4, kd='cytofil')
        j = R.integers(3, len(w) - 1, 2); add('ran', w[j], None, pick(np.r_[SAL[2:], CYN[2:], WHT[:1]], 2), C_NPC, 'cytofil', .55)
# perinuclear space, lamina, LINC bridges
for p in D['C']['ER']:
    P, n, u = stations(p, 14, 24); rr = np.linalg.norm(P - NC, axis=1); k = rr < RN + 6; Pi, ni = P[k], n[k]                                                                # inner nuclear membrane
    dp = np.abs((np.arctan2(*(Pi - NC).T[::-1])[:, None] - D['PORES'] + np.pi) % (2 * np.pi) - np.pi).min(1) * RN; k2 = dp > 60; add('dgat', v3(Pi[k2], R.uniform(-1, 1, k2.sum())), frame(v3(ni[k2]), spin=R.uniform(0, 6.28, k2.sum())), pick(ERM, k2.sum(), ERW), C_MEM, 'inm', .8); kl = k2 & (R.random(len(k2)) < .4); add('linc', v3(Pi[kl] + ni[kl] * 22, -4), frame(v3(-ni[kl])), pick(ERM[3:], kl.sum()), C_MEM, 'linc'); [tube(np.array([[*(p_ + n_ * 3), -4], [*(p_ + n_ * 17), -4]]), 1.3, ERM[4], C_MEM, 2, kd='linc') for p_, n_ in zip(Pi[kl], ni[kl])]
for a0 in np.arange(0, 2 * np.pi, .055):
    for lay in range(2):
        a = a0 + R.normal(0, .03); L = R.uniform(.10, .22) * R.choice([-1, 1]); u = np.linspace(0, 1, 8); r_ = RN - 8 - 7 * lay - R.uniform(0, 5) + R.normal(0, 3) * np.sin(u * 3.1); th = a + L * u; z_ = R.uniform(-46, -5) + R.uniform(-14, 14) * u; q = np.c_[NC[0] + r_ * np.cos(th), NC[1] + r_ * np.sin(th), np.minimum(z_, -3)]
        d = np.abs((th[:, None] - D['PORES'] + np.pi) % (2 * np.pi) - np.pi).min(1) * RN
        if d.min() > 58: tube(resample(q, 9), 1.75, pick(np.r_[NBLU[3][:2], NBLU[1][:2]], 1)[0], C_CHROM, 2, kd='lamin')
log('pores', len(TB))
# ================================================================ centrosome
def centriole(c, axis, L, x, cart, minus):
    """nine microtubule triplets on a 9-fold pinwheel; A tubule 13, B and C 10 protofilaments, from the 3JAR tubulin dimer"""
    axis = np.asarray(axis, float) / np.linalg.norm(axis); x = np.asarray(x, float); x = x - (x @ axis) * axis; x /= np.linalg.norm(x); y = np.cross(axis, x); r0 = INFO['tub']['ring']; ps, qs, cs = [], [], []
    for k in range(9):
        a = k / 9 * 2 * np.pi; er = x * math.cos(a) + y * math.sin(a); et = -x * math.sin(a) + y * math.cos(a); tw = math.radians(42); d = -et * math.cos(tw) + er * math.sin(tw)                              # triplets lean like a turbine blade: clockwise seen from the distal (plus) end
        for j, (n, start) in enumerate([(13, 0), (13, 4), (13, 4)]):
            o = c + er * 78 + d * (j * 19.6); base = math.atan2(-d @ y, -d @ x)
            for i in range(13):
                ph = base + (i / 13) * 2 * np.pi
                if j and (i <= 1 or i >= 12): continue
                u = x * math.cos(ph) + y * math.sin(ph)
                for s in np.arange(-L / 2 + 4 + (-i * .944) % 8.1, L / 2 - 2, 8.1): ps.append(o + u * r0 + axis * s); qs.append((axis, u))
    P = np.array(ps); Z = np.array([q[0] for q in qs]); X = np.array([q[1] for q in qs]); return P, Z, X
def put_centriole(c, axis, L, x, topcut, kd):
    P, Z, X = centriole(np.asarray(c, float), axis, L, x, 0, 0); k = P[:, 2] < topcut if topcut is not None else np.ones(len(P), bool); axis = np.asarray(axis, float)
    if topcut is None: rad = P - np.asarray(c) - ((P - np.asarray(c)) @ axis)[:, None] * axis; vis = (rad[:, 2] > -30) | (np.abs((P - np.asarray(c)) @ axis) > L / 2 - 26); k = vis & (P[:, 2] > -190)
    add('tub', P[k], frame(Z[k], X[k]), CENC, C_CENTRO, kd); occ(P[k][::3], 5); return P[k]
put_centriole([*CEN, -58], [0, 0, -1], 118, [1, 0, 0], 1.5, 'procentriole'); dc, da, dl = D['DAU']; ax2 = np.array([math.cos(da), math.sin(da), 0]); put_centriole([*dc, -118], ax2, dl, [0, .3, 1], None, 'centriole')
for z_ in (-6, -23, -40, -57):                                                                                                                                                               # cartwheel: SAS-6 hub ring with nine spokes and pinheads
    f = np.linspace(0, 2 * np.pi, 19); tube(np.c_[CEN[0] + 11 * np.cos(f), CEN[1] + 11 * np.sin(f), np.full(19, z_)], 1.9, YG[2], C_CENTRO, 0, kd='cartwheel')
    for k in range(9): a = k / 9 * 2 * np.pi; u = np.linspace(11, 64, 9); tube(np.c_[CEN[0] + u * math.cos(a), CEN[1] + u * math.sin(a), np.full(9, z_)], [1.7, 1.5, 1.5, 1.5, 1.6, 2.0, 2.6, 3.2, 2.4], np.r_[np.full(6, YG[2]), GOLD[1], GOLD[1]], C_CENTRO, 0, kd='cartwheel')
for k in range(27):                                                                                                                                                                         # microtubule inner proteins and linkers on the mother wall
    s = R.uniform(-dl / 2 + 10, dl / 2 - 10); w = R.uniform(-90, 90); add('p1433', [[*(dc + ax2[:2] * s + np.array([-ax2[1], ax2[0]]) * w), -118 + math.sqrt(max(0, 122 ** 2 - w * w)) + 1]], None, GOLD[1], C_CENTRO, 'pcm', .62)
def pcm(c, r0, r1, n, z0=-60): a = R.uniform(0, 2 * np.pi, n); r_ = r0 + (r1 - r0) * R.random(n) ** 1.5; return np.c_[c[0] + r_ * np.cos(a), c[1] + r_ * np.sin(a), R.uniform(z0, -3, n)]
P = np.r_[pcm(CEN, 112, 196, 1500), pcm(CEN, 14, 72, 260, -70)]; k = tryocc(P, 4.6, .1, 520); P = P[k]; add('gtusc', P, None, pick(GOLD, len(P)), C_CENTRO, 'pcm', .8)
for k in range(520):                                                                                                                                                                        # A–C linkers and scaffold between the triplet blades of the mother
    s = R.uniform(-dl / 2 + 5, dl / 2 - 5); a = R.uniform(.12, math.pi - .12); rr_ = R.uniform(74, 101); p = np.array([*(dc + ax2[:2] * s + np.array([-ax2[1], ax2[0]]) * rr_ * math.cos(a)), -118 + rr_ * math.sin(a)])
    if tryocc(p[None], 3.0, 0.)[0]: add('p1433' if k % 3 else 'tfam', p, None, pick(np.r_[CENC, CENC, GOLD], 1), C_CENTRO, 'centriole', .85)
nrm = np.array([-ax2[1], ax2[0]]); n = 1000; s = R.uniform(-dl / 2 - 26, dl / 2 + 26, n); w = R.choice([-1, 1], n) * (126 + 44 * R.random(n) ** 1.5); P = np.c_[dc + s[:, None] * ax2[:2] + w[:, None] * nrm, R.uniform(-80, -4, n)]; P = P[tryocc(P, 4.6, .1, 260)]; add('gtusc', P, None, pick(GOLD, len(P)), C_CENTRO, 'pcm', .8)
def dau_out(P): rel = P[:, :2] - dc; return np.hypot(np.maximum(np.abs(rel @ ax2[:2]) - dl / 2, 0), np.maximum(np.abs(rel @ nrm) - 116, 0))                                                     # in-plane distance from the mother barrel
n = 60000; P = np.c_[R.uniform(CEN[0] - 215, dc[0] + dl / 2 + 120, n), R.uniform(min(CEN[1], dc[1]) - 225, max(CEN[1], dc[1]) + 225, n), -2 - 84 * R.random(n) ** 1.25]; rc = np.hypot(P[:, 0] - CEN[0], P[:, 1] - CEN[1]); do_ = dau_out(P); rw = (P[:, :2] - dc) @ nrm; rs = (P[:, :2] - dc) @ ax2[:2]
inbar = (np.hypot(rw, P[:, 2] + 118) < 126) & (np.abs(rs) < dl / 2 + 9); dn_ = np.minimum(np.maximum(rc - 112, 0), do_); k = ~inbar & (rc > 113) & (dn_ < 84) & (R.random(n) < np.exp(-dn_ / 62)); inn = (rc < 60) & (rc > 15) & (P[:, 2] < -9); P = np.r_[P[k], P[inn] * [1, 1, 1.15]]                 # pericentriolar matrix: fills the space around both centrioles
sp_ = R.choice(5, len(P), p=[.30, .26, .18, .14, .12]); SPN = ['gtusc', 'p1433', 'bcat', 'cam', 'csn']; k = tryocc(P, np.array([4.6, 3.0, 3.2, 2.1, 5.2])[sp_], .1, 2700); P, sp_ = P[k], sp_[k]; [add(SPN[j], P[sp_ == j], None, pick(GOLD, (sp_ == j).sum()), C_CENTRO, 'pcm', .92) for j in range(5)]; print('pericentriolar matrix', len(P))
for _ in range(260):                                                                                                                                                                         # pericentrin-like coiled coils
    if R.random() < .5: a = R.uniform(0, 6.283); p0 = np.array([CEN[0] + 122 * math.cos(a), CEN[1] + 122 * math.sin(a), R.uniform(-40, -3)]); d0 = np.array([math.cos(a), math.sin(a), 0])
    else: s_, w_ = R.uniform(-dl / 2, dl / 2), R.choice([-1, 1]); p0 = np.array([*(dc + ax2[:2] * s_ + nrm * w_ * 118), R.uniform(-40, -3)]); d0 = np.array([*(nrm * w_), 0])
    tube(spline(coil(p0, d0 + R.normal(0, .5, 3) * [1, 1, .3], R.integers(5, 10), 7.5, 3.0, lambda q: q[2] < 2), 7), .75, pick(GOLD, 1)[0], C_CENTRO, 2, kd='pcm')
log('centrosome')
# ================================================================ microtubules from the 3JAR lattice: left-handed three-start helix (0.944 nm down per protofilament, measured in 3JAR), so a seam closes it
def tangent(P): T = np.gradient(P, axis=0); return T / (np.linalg.norm(T, axis=1)[:, None] + 1e-9)
r0 = INFO['tub']['ring']; LIVE['mt'] = []; nmt = 0
for mi, (path, cen) in enumerate(zip(D['MT'], D['MTC'])):
    q = resample(path, 1.0); q[:, 2] = ndimage.gaussian_filter1d(q[:, 2], 30, mode='nearest'); q = resample(q, 1.0); T = tangent(q); N = np.stack([-T[:, 1], T[:, 0], np.zeros(len(T))], 1); N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N); end = q[-1]; live = q[-1][2] > -26 and q[-95][2] > -26 and len(q) > 330; tip = q[-92:][::4].round(1).tolist() if live else None; qf = q; q = q[:-91] if live else q; T, N, B = T[:len(q)], N[:len(q)], B[:len(q)]; L = len(q)
    ph0 = []
    for i in range(13):
        ph = i / 13 * 2 * np.pi + .24; s = np.arange(2 + (-i * .944) % 8.2, L - 3, 8.2); ax_ = np.arange(L); ip = lambda A: np.stack([np.interp(s, ax_, A[:, k_]) for k_ in range(3)], 1); rad = ip(N) * math.cos(ph) + ip(B) * math.sin(ph); keep = (math.sin(ph) > -.42) | (s < 40) | (s > L - 90); add('tub', (ip(q) + rad * r0)[keep], frame(ip(T)[keep], rad[keep]), MTC_, C_MT, 'mt'); nmt += keep.sum(); ph0.append(round(float(s[-1] + 8.2 - (L - 1)), 3))
        m = R.integers(1, 7); bend = math.radians(R.uniform(7, 14)); p = q[-1] + (N[-1] * math.cos(ph) + B[-1] * math.sin(ph)) * r0; rd = N[-1] * math.cos(ph) + B[-1] * math.sin(ph); ang = 0                               # curved protofilaments at the growing plus end
        for k in range(0 if live else m):
            ang += bend * min(1, .4 + k * .3); d = T[-1] * math.cos(ang) + rd * math.sin(ang); x_ = -T[-1] * math.sin(ang) + rd * math.cos(ang); p = p + d * 8.2
            if p[2] < 8: add('tub', p - d * 4.1, frame(d, x_), MTC_, C_MT, 'mtplus')
    occ(qf[::9], 13.6 if not live else 14)
    if cen: add('gturc', q[0] - T[0] * 5.0, frame(T[0], N[0]), GOLD[0], C_CENTRO, 'gturc', .92)
    n = 30; P = end + T[-1] * (R.uniform(6, 62, n))[:, None] + N[-1] * R.normal(0, 17, n)[:, None] + np.c_[np.zeros((n, 2)), R.uniform(-22, 14, n)]; P[:, 2] = np.minimum(P[:, 2], -3); P = P[tryocc(P, 3.6, .3)]; add('tub', P, None, MTC_, C_MT, 'mtplus', .92)
    ph = 3 / 13 * 2 * np.pi + .24; sk = np.arange(2 + (-3 * .944) % 8.2, len(qf) - 3, 8.2); ipf = lambda A: np.stack([np.interp(sk, np.arange(len(A)), A[:, k_]) for k_ in range(3)], 1); Tf = tangent(qf); Nf = np.stack([-Tf[:, 1], Tf[:, 0], np.zeros(len(Tf))], 1); Nf /= np.linalg.norm(Nf, axis=1)[:, None]; Bf = np.cross(Tf, Nf); trk = ipf(qf) + (ipf(Nf) * math.cos(ph) + ipf(Bf) * math.sin(ph)) * r0                # tubulin dimers of the uppermost protofilament: the motors' footholds
    LIVE['mt'].append(dict(p=qf[::8].round(1).tolist(), cen=bool(cen), tip=tip, tip0=ph0 if live else None, trk=trk.round(2).tolist())); up = trk[trk[:, 2] > -30]
    if len(up): occ(up[::2] + [0, 0, 7.5], 9.5); occ(up[::3] + [0, 0, 17], 14); sd_ = np.stack([-np.gradient(up[:, 1]), np.gradient(up[:, 0]), np.zeros(len(up))], 1) if len(up) > 2 else np.zeros((len(up), 3)); sd_ /= np.linalg.norm(sd_, axis=1)[:, None] + 1e-9; [occ(up[::2] + sd_[::2] * w_ + [0, 0, 3], 10) for w_ in (-22, 22)]; [occ(up[::2] + sd_[::2] * w_ + [0, 0, h_], 8) for w_, h_ in ((-34, 17), (34, 17), (-48, 20), (48, 20), (-62, 23), (62, 23))]                                                       # the motors' lane stays free
log('microtubules', nmt)
exec(open('scene2.py').read())
