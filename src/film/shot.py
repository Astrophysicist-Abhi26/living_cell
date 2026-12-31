# shot.py — renders one shot of the film: the still cell plus everything that moves, frame by frame
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *
AMP = np.array([0.75, 0.6, 0.55, 0.22, 0.05, 0.06, 0.0, 0.25, 0.18, 0.12, 0.05, 0.4, 0.22, 0.4, 0.45, 0.06], np.float32)
def fr(x): return x - np.floor(x)
def hh(n): return fr(np.sin(n) * 43758.5453123)
def rdir(s): z = hh(s) * 2 - 1; a = hh(s + 1.7) * 2 * np.pi; r = np.sqrt(np.maximum(0, 1 - z * z)); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def qmul(a, b): v = a[:, 3:] * b[:, :3] + b[:, 3:] * a[:, :3] + np.cross(a[:, :3], b[:, :3]); return np.c_[v, a[:, 3] * b[:, 3] - (a[:, :3] * b[:, :3]).sum(1)]
def qax(ax, an): return np.c_[ax * np.sin(an / 2)[:, None], np.cos(an / 2)]
def seed(P):
    with np.errstate(over='ignore'): k = np.round(P * 16).astype(np.int32).astype(np.uint32); h = k[:, 0] * np.uint32(73856093) ^ k[:, 1] * np.uint32(19349663) ^ k[:, 2] * np.uint32(83492791); h ^= h >> np.uint32(13); h = h * np.uint32(1540483477); h ^= h >> np.uint32(15)
    return (h & np.uint32(1023)).astype(np.float64) * .0974
class Jitter:
    """the same thermal shiver and drift as in the live model"""
    def __init__(s, P, Q, cat): s.P, s.Q, s.c = P.astype(np.float64), Q.astype(np.float64), cat; s.sd = seed(P); s.a = AMP[cat].astype(float); s.r1 = rdir(s.sd + 11); s.r2 = rdir(s.sd + 3); s.w = (hh(s.sd + 5) - .5) * 1.1; s.free = cat <= 2; s.g = np.where(cat == 0, 1., .62) * s.free
    def at(s, t, k=1.):
        d, a = s.sd, s.a * k; C = s.P + a[:, None] * np.stack([np.sin(t * 1.7 + d * 13) + .5 * np.sin(t * 3.9 + d), np.sin(t * 1.31 + d * 7 + 1.7) + .5 * np.sin(t * 4.3 + d * 5), .7 * np.sin(t * 2.07 + d * 3 + .5)], 1); q = qmul(qax(s.r1, a * (.16 * np.sin(t * .9 + d) + .10 * np.sin(t * 2.3 + d * 2))), s.Q)
        C += (s.g * k)[:, None] * np.stack([2.6 * np.sin(t * .31 + d * 3.1) + 1.4 * np.sin(t * .83 + d * 9), 2.6 * np.sin(t * .27 + d * 5.3 + 1) + 1.4 * np.sin(t * .91 + d * 4), 1.1 * np.sin(t * .37 + d * 7.7)], 1); f = s.free; q[f] = qmul(qax(s.r2[f], t * s.w[f] * k), q[f]); return C.astype(np.float32), (q / np.linalg.norm(q, axis=1)[:, None]).astype(np.float32)
RT = np.random.default_rng(42).random((40000, 6)).astype(np.float32)                     # one fixed table of random numbers, read by position along the strand, so beads never flicker
def strand_beads(T, pal):
    """moving strands as beads: RNA, protein chains and coiled coils. T: rows of ax ay az bx by bz ra rb colour style arc kind"""
    P, Rr, C = [], [], []; n = len(T)
    if not n: return np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32)
    A, B = T[:, :3], T[:, 3:6]; br = np.r_[True, (np.abs(B[:-1] - A[1:]).max(1) > .02) | (T[1:, 9] != T[:-1, 9]) | (T[1:, 11] != T[:-1, 11]) | (T[1:, 8] != T[:-1, 8])]; st = np.where(br)[0]; en = np.r_[st[1:], n]
    for a, b in zip(st, en):
        p = np.vstack([A[a:b], B[b - 1:b]]).astype(float); sty = int(T[a, 9]); r = float(T[a, 6]); col = pal[int(T[a, 8])]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; L = s[-1]
        if L < .4: continue
        if len(p) > 3:                                                                     # round the corners
            u = np.linspace(0, len(p) - 1, (len(p) - 1) * 6 + 1); i = np.clip(u.astype(int), 0, len(p) - 2); f = (u - i)[:, None]; pp = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); p0, p1, p2, p3 = pp[i], pp[i + 1], pp[i + 2], pp[i + 3]; p = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; L = s[-1]
        step = .36 if sty != 2 else .15 * 2; u = np.arange(0, L, step); m = len(u); q = np.stack([np.interp(u, s, p[:, k]) for k in range(3)], 1); t = np.gradient(q, axis=0) if m > 1 else np.array([[0, 0, 1.]]); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; h = np.where(np.abs(t[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = np.cross(t, h); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9; y = np.cross(t, x); W = RT[(np.arange(m) + int(T[a, 11]) * 977) % len(RT)]
        def put(pos, rad, w): P.append(pos); Rr.append(rad); C.append(np.clip(col[None] * (.80 + .34 * w)[:, None], 0, 1))
        if sty == 2:
            for k in range(2):
                f = k * np.pi - u / 14.5 * 2 * np.pi; c0 = q + (x * np.cos(f)[:, None] + y * np.sin(f)[:, None]) * min(r * .52, .62 if r < 1.4 else r * .5); g = np.arange(m) * np.radians(200) + k; d = x * np.cos(g)[:, None] + y * np.sin(g)[:, None]; put(c0, np.full(m, .40 if r < 1.4 else r * .42), W[:, k]); put(c0 + d * (.35 + .27 * W[:, 2 + k])[:, None] * (1 if r < 1.4 else 1.7), .22 + .11 * W[:, 4], W[:, 3])
        elif sty == 4 or r < .95:
            th = np.arange(m) * 1.75 + W[:, 0] * .9; off = x * np.cos(th)[:, None] + y * np.sin(th)[:, None]; w = min(r, .8); put(q + off * .16, np.full(m, .28), W[:, 1]); k = W[:, 2] < .85; put((q + off * (.16 + w * (.35 + .5 * W[:, 3]))[:, None])[k], (.21 + .12 * W[:, 4])[k], W[k, 5])
        else:
            nr = max(3, int(round(2 * np.pi * r * step / .30)))
            for j in range(nr): w = RT[(np.arange(m) * 7 + j * 1301) % len(RT)]; th = w[:, 0] * 2 * np.pi; bump = 1 + .16 * np.sin(u * 1.9 + 2.2 * np.sin(th + u * .4)); put(q + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None]) * (r * bump * (.72 + .26 * w[:, 1]))[:, None], .28 + .18 * w[:, 2], w[:, 3])
            put(q, np.full(m, r * .72), W[:, 0])
    return np.concatenate(P).astype(np.float32), np.concatenate(Rr).astype(np.float32), np.concatenate(C).astype(np.float32)
class Points:
    """a point cloud that can change every frame"""
    def __init__(s, name, mat, cap=None): s.pc = bpy.data.pointclouds.new(name); s.pc.resize(1); s.o = obj(name, s.pc, [mat]); s.n = 1; s.name = name
    def set(s, p, r, c=None):
        if not len(p): p = np.array([[0, 0, -1e5]], np.float32); r = np.array([.1], np.float32); c = None if c is None else np.zeros((1, 3), np.float32)
        if len(p) != s.n: s.pc.resize(len(p)); s.n = len(p)
        s.pc.attributes['position'].data.foreach_set('vector', (np.asarray(p, np.float32) * U).ravel()); a = s.pc.attributes.get('radius') or s.pc.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.broadcast_to(np.asarray(r, np.float32), (len(p),)) * U).astype(np.float32))
        if c is not None: a = s.pc.attributes.get('col') or s.pc.attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', rgba(c).ravel())
        s.pc.update_tag()
class Vesicles:
    """whole transport vesicles: three sizes, every lipid head in place"""
    def __init__(s, M, k=8):
        s.S = {}
        for r in (22, 25, 28):
            d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'ves{r}.npz')); pc = bpy.data.pointclouds.new(f'ves{r}'); pc.resize(len(d['p'])); pc.attributes['position'].data.foreach_set('vector', (d['p'] * U).ravel()); (pc.attributes.get('radius') or pc.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.full(len(d['p']), .56 * U, np.float32)); pc.materials.append(M['lipid']); me = mesh(f'vesw{r}', d['v'], d['f']); me.materials.append(M['wall']); s.S[r] = [(bpy.data.objects.new(f'v{r}_{i}', pc), bpy.data.objects.new(f'w{r}_{i}', me)) for i in range(k)]
            for a in s.S[r]:
                for o in a: bpy.context.scene.collection.objects.link(o); o.location = (0, 0, -900)
    def set(s, B):
        use = {22: 0, 25: 0, 28: 0}
        for x, y, z, r, h, pit, c in B:
            if h < r or r < .5: continue
            k = min(use, key=lambda q: abs(q - r) if r > 20 else abs(q - 25)); i = use[k]
            if i >= len(s.S[k]): continue
            use[k] += 1
            for o in s.S[k][i]: o.location = (x * U, y * U, z * U); o.scale = (r / k,) * 3
        for k, v in s.S.items():
            for a in v[use[k]:]:
                for o in a: o.location = (0, 0, -900)
def fib(n): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** .5) * i; return np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
class Pit:
    """the coated pit: a hole in the flat membrane filled by a surface of revolution (shoulder, neck, bulb) that changes from frame to frame, and the vesicle once it has been cut off"""
    RM, G, R0, H0 = 25.8, 16., 46., -.31
    def __init__(s, S, site, n, z0=-3., r=29.):
        s.S, s.o, s.nn, s.z0, s.r = S, np.array([*site, 0.]), np.array([*n, 0.]), z0, r; s.T = np.array([-n[1], n[0], 0.]); s.Z = np.array([0, 0, 1.]); rg = np.random.default_rng(8); s.lv = []; M = S.M
        for w in (1, -1):                                                                                # the lipid heads of the two leaflets: each keeps its place, counted as area from the bottom of the bulb
            m = int(1.54 * (18500 if w < 0 else 14500)); a = (np.arange(m) + .5) / 1.54; q = np.sqrt(np.maximum(a, 1) / math.pi); a = a + rg.normal(0, .145, m) * 2 * math.pi * q; s.lv.append((w * (HT - .46), np.maximum(a, 1e-3), np.arange(m) * 2.399963 + rg.normal(0, .145, m) / q, rg.normal(0, .11, m)))
        s.heads = Points('pit_heads', M['lipid']); s.nc = 97; s.nr = 4 + 45 + 40 + 6; g = np.arange((s.nr - 1) * (s.nc - 1)).reshape(s.nr - 1, s.nc - 1); a = (np.arange(s.nr - 1)[:, None] * s.nc + np.arange(s.nc - 1)[None]).ravel(); F = np.c_[a, a + 1, a + s.nc + 1, a + s.nc]; s.wall = obj('pit_wall', mesh('pit_wall', np.zeros((2 * s.nr * s.nc, 3), np.float32), np.r_[F, F + s.nr * s.nc]), [M['wall']])
        s.nd = 220; a = np.arange(s.nd - 1); q = np.concatenate([np.c_[a * 2, a * 2 + 1, a * 2 + 3, a * 2 + 2] + k * 2 * s.nd for k in (0, 1)]); s.dark = obj('pit_dark', mesh('pit_dark', np.zeros((4 * s.nd, 3), np.float32), q, {'s': ('FLOAT', 'value', np.tile([HT, -HT], 2 * s.nd).astype(np.float32))}), [M['rimdark']])
        m = 190; s.tm = m; k = 12 * m; s.su = np.concatenate([(np.arange(m) + .5) * .80 + rg.normal(0, .10, m) + (l % 2) * .4 for l in range(3)]); s.tw = [(rg.uniform(0, 6.28, (k, 1)), rg.uniform(4., 7.5, (k, 1)), rg.uniform(.05, .17, (k, 1)), rg.normal(0, .16, (k, 1)), rg.uniform(-.05, .3, (k, 1))) for _ in (0, 1)]; s.cu = s.curves('pit_tails', 2 * k)
        # the vesicle: a sphere cut at the height of the slice
        ri, h = r - 2 * HT, -z0
        def heads(R, sg, k): u = fib(k) + rg.normal(0, .13 / R, (k, 3)); p = u * (R - sg * (.46 + rg.normal(0, .11, k)))[:, None]; return p[p[:, 2] < h + .1]
        s.vh = np.r_[heads(r, 1, int(4 * math.pi * r * r * 1.54)), heads(ri, -1, int(4 * math.pi * ri * ri * 1.54))].astype(np.float32); s.vheads = Points('cut_heads', M['lipid']); nt = 96; th = np.linspace(0, 2 * math.pi, nt + 1); V, F, nv = [], [], 0
        for rad in (r - .95, ri + .95): p0 = math.acos((h - .8) / rad); ph = np.linspace(math.pi, p0, 41); A, B = np.meshgrid(ph, th, indexing='ij'); v = np.c_[(rad * np.sin(A) * np.cos(B)).ravel(), (rad * np.sin(A) * np.sin(B)).ravel(), (rad * np.cos(A)).ravel()]; a = (np.arange(40)[:, None] * (nt + 1) + np.arange(nt)[None]).ravel(); F.append(np.c_[a, a + 1, a + nt + 2, a + nt + 1] + nv); V.append(v); nv += len(v)
        s.v = np.concatenate(V).astype(np.float32); s.vwall = obj('cut_wall', mesh('cut_wall', s.v, np.concatenate(F)), [M['wall']]); a0, a1 = math.sqrt(r * r - h * h), math.sqrt(ri * ri - h * h); mid, half = (a0 + a1) / 2, (a0 - a1) / 2; P, D_ = [], []
        a = np.arange(nt + 1); e = np.c_[np.cos(th), np.sin(th), np.zeros(nt + 1)]; s.dv = np.r_[e * a0, e * a1].astype(np.float32) + np.float32([0, 0, h - 2.3]); a = a[:-1]; s.vdark = obj('cut_dark', mesh('cut_dark', s.dv, np.c_[a, a + 1, a + nt + 2, a + nt + 1], {'s': ('FLOAT', 'value', np.repeat([HT, -HT], nt + 1).astype(np.float32))}), [M['rimdark']])
        for side in (1, -1):
            for lay in range(3): m = int(2 * math.pi * mid / .80); t = np.arange(m) / m * 2 * math.pi + lay * .4 / mid; e = np.c_[np.cos(t), np.sin(t), np.zeros(m)]; P.append(e * mid + [0, 0, h - .25 - .78 * lay]); D_.append(e * side)
        P, D_ = np.concatenate(P), np.concatenate(D_); m = len(P); s.pts = s.chains(P, D_, np.full(m, half), [(rg.uniform(0, 6.28, (m, 1)), rg.uniform(4., 7.5, (m, 1)), rg.uniform(.05, .17, (m, 1)), rg.normal(0, .16, (m, 1)), rg.uniform(-.05, .3, (m, 1))) for _ in (0, 1)]); s.vcu = s.curves('cut_tails', 2 * m)
    def curves(s, name, n): cu = bpy.data.hair_curves.new(name); cu.add_curves([6] * n); cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); obj(name, cu, [s.S.M['tail']]); return cu
    def chains(s, P, D_, half, tw):
        w = np.linspace(0, 1, 6)[None]; T_ = np.c_[-D_[:, 1], D_[:, 0], D_[:, 2]]; out = np.zeros((len(P), 2, 6, 3), np.float32)
        for j, (ph, fq, am, dr, en) in enumerate(tw): lat = (j - .5) * .44 + am * np.sin(ph + fq * w) * w ** .5 + dr * w; so = (half[:, None] - .80) * (1 - w) + en * w; out[:, j] = P[:, None] + D_[:, None] * so[..., None] + T_[:, None] * lat[..., None]
        return out
    def fill(s, cu, pts, on): cu.attributes['position'].data.foreach_set('vector', (pts.astype(np.float32) * U).ravel()); cu.attributes['radius'].data.foreach_set('value', np.repeat(np.where(on, .185 * U, 0), 12).astype(np.float32)); cu.update_tag()
    def shape(s, d): rc = math.sqrt(max((s.G + s.RM) ** 2 - (d - s.G) ** 2, 1e-4)); return rc, math.atan2(rc, s.G - d)
    def spot(s, d, off, a):
        """distance from the axis, height and normal of the place with the area a between itself and the bottom of the bulb, on the surface off nm from the middle of the membrane"""
        rc, t1 = s.shape(d); Rw, Gw = s.RM - off, s.G + off; A2 = 2 * math.pi * Rw * Rw * (1 - math.cos(t1)); tg = np.linspace(0, t1, 500); Ag = 2 * math.pi * Gw * (rc * tg - Gw * (1 - np.cos(tg))); A1 = Ag[-1]; b = np.arccos(np.clip(1 - a / (2 * math.pi * Rw * Rw), -1, 1)); t = np.interp(A1 + A2 - a, Ag, tg); fl = a >= A1 + A2; bu = a < A2
        rho = np.where(bu, Rw * np.sin(b), np.where(fl, np.sqrt(np.maximum((a - A1 - A2) / math.pi + rc * rc, 0)), rc - Gw * np.sin(t))); h = np.where(bu, -d - Rw * np.cos(b), np.where(fl, off, Gw * np.cos(t) - s.G)); return rho, h, np.where(bu, -np.sin(b), np.where(fl, 0, -np.sin(t))), np.where(bu, np.cos(b), np.where(fl, 1., np.cos(t))), A1 + A2 + math.pi * (s.R0 ** 2 - rc * rc)
    def put(s, rho, h, ph): return s.o + s.nn * (s.H0 + h)[..., None] + s.T * (rho * np.cos(ph))[..., None] + s.Z * (s.z0 + rho * np.sin(ph))[..., None]
    def section(s, d, off, zc, n=(200, 260, 60)):
        """the cut edge at the height zc above the axis, from the bottom of the bulb to the flat membrane: sideways, height, normal in the plane of the cut and its share of the full normal"""
        rc, t1 = s.shape(d); Rw, Gw = s.RM - off, s.G + off; q = math.sqrt(Rw * Rw - zc * zc); al = np.linspace(0, math.atan2(math.sqrt(max((Rw * math.sin(t1)) ** 2 - zc * zc, 0)), Rw * math.cos(t1)), n[0]); t = t1 * (1 - np.linspace(0, 1, n[1])); rf = np.maximum(rc - Gw * np.sin(t), .05); fl = np.linspace(rc, s.R0 + .4, n[2]); rho = np.r_[np.hypot(q * np.sin(al), zc), rf, fl]
        y = np.r_[q * np.sin(al), np.sqrt(np.maximum(rf ** 2 - zc * zc, 0)), np.sqrt(np.maximum(fl ** 2 - zc * zc, 0))]; h = np.r_[-d - q * np.cos(al), Gw * np.cos(t) - s.G, np.full(n[2], off)]; Nr = np.r_[-np.sqrt(np.maximum(0, 1 - (q * np.cos(al) / Rw) ** 2)), -np.sin(t), np.zeros(n[2])]; Nh = np.r_[q * np.cos(al) / Rw, np.cos(t), np.ones(n[2])]; ny = Nr * y / np.maximum(rho, .05); l = np.maximum(np.hypot(ny, Nh), 1e-3); return y, h, ny / l, Nh / l, l
    def take(s, S):
        """open the still membrane where the pit forms"""
        rho = lambda p: np.hypot((p - s.o) @ s.T, p[:, 2] - s.z0); inn = lambda p, m=0.: (rho(p) < s.R0 + m) & (np.abs((p - s.o) @ s.nn) < 14)
        for nm in ('heads', 'body_heads', 'body_top'):
            o = bpy.data.objects.get(nm)
            if o is None: continue
            pc = o.data; n = len(pc.points); p = np.empty(n * 3, np.float32); pc.attributes['position'].data.foreach_get('vector', p); p = p.reshape(-1, 3) / U; r = np.empty(n, np.float32); pc.attributes['radius'].data.foreach_get('value', r); k = ~inn(p); log('pit: took', int((~k).sum()), 'of', nm); pc.resize(int(k.sum())); pc.attributes['position'].data.foreach_set('vector', (p[k] * U).ravel()); pc.attributes['radius'].data.foreach_set('value', r[k]); pc.update_tag()
        for nm in ('walls', 'rim', 'body'):
            o = bpy.data.objects.get(nm)
            if o is None: continue
            me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) / U; f = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', f); k = len(me.loops) // len(me.polygons); f = f.reshape(-1, k); q = inn(v, -.5)[f].any(1); at = {a.name: a for a in me.attributes if a.domain == 'POINT' and a.name not in ('position',) and not a.name.startswith('.')}; A = {}
            for a, x in at.items(): c = {'FLOAT': 1, 'FLOAT_COLOR': 4}.get(x.data_type); y = np.empty(len(me.vertices) * c, np.float32) if c else None; c and x.data.foreach_get('value' if c == 1 else 'color', y); A[a] = (x.data_type, 'value' if c == 1 else 'color', y) if c else None
            log('pit: opened', nm, int(q.sum()), 'faces'); o.data = mesh(nm + '_o', v, f[~q], {a: x for a, x in A.items() if x}); o.data.materials.append(me.materials[0])
        o = bpy.data.objects.get('tails')
        if o is not None: cu = o.data; n = len(cu.points); p = np.empty(n * 3, np.float32); cu.attributes['position'].data.foreach_get('vector', p); q = inn(p.reshape(-1, 3) / U).reshape(-1, 6).any(1).repeat(6); r = np.empty(n, np.float32); cu.attributes['radius'].data.foreach_get('value', r); cu.attributes['radius'].data.foreach_set('value', np.where(q, 0, r).astype(np.float32)); cu.update_tag()
    def set(s, pit, B):
        d = max(pit[0], -s.RM + .02) if pit[3] > 1 else -s.RM + .02; P, R = [], []; zc = -s.z0
        for off, a, ph, j in s.lv: rho, h, nr, nh, A = s.spot(d, off, a); p = s.put(rho + nr * j, h + nh * j, ph); A = A + 2 * math.pi * s.R0 * .5; k = (a < A) & (p[:, 2] < .1); P.append(p[k]); R.append(.50 * np.clip((A - a[k]) / 90, .2, 1))
        s.heads.set(np.concatenate(P), np.concatenate(R)); rc, t1 = s.shape(d); V = []
        for off in (HT - .95, .95 - HT):
            Rw, Gw = s.RM - off, s.G + off; bc = min(math.asin((zc - .8) / Rw), t1); t = np.linspace(0, t1, 45); b = np.r_[t1 + (bc - t1) * (1 - (1 - np.linspace(0, 1, 40)) ** 2), bc * (1 - np.arange(1, 7) / 6)]; f = np.linspace(s.R0 + 18, rc, 4); rho = np.maximum(np.r_[f, rc - Gw * np.sin(t), Rw * np.sin(b)], .02); h = np.r_[np.full(4, off), Gw * np.cos(t) - s.G, -d - Rw * np.cos(b)]; f0 = np.arcsin(np.clip((zc - .8) / rho, -1, 1)); ph = f0[:, None] - (math.pi + 2 * f0[:, None]) * np.linspace(0, 1, s.nc)[None]; V.append(s.put(rho[:, None] * np.ones_like(ph), h[:, None] * np.ones_like(ph), ph).reshape(-1, 3))
        s.wall.data.vertices.foreach_set('co', (np.concatenate(V).astype(np.float32) * U).ravel()); s.wall.data.update_tag(); V = []
        for sd in (1, -1):
            E = [s.section(d, o_, zc - 2.3, (80, 110, 30)) for o_ in (HT - .9, .9 - HT)]; v = np.zeros((s.nd, 2, 3))
            for k, (y, h, *_) in enumerate(E): v[:, k] = s.o + s.T * (sd * y)[:, None] + s.nn * (s.H0 + h)[:, None] - s.Z * 2.3
            V.append(v.reshape(-1, 3))
        s.dark.data.vertices.foreach_set('co', (np.concatenate(V).astype(np.float32) * U).ravel()); s.dark.data.update_tag(); P, D_, Hf, on = [], [], [], []
        for lay in range(3):
            z = -.25 - .78 * lay; y, h, ny, nh, l = s.section(d, 0., zc + z); c = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(h)))]; u = s.su[lay * s.tm:(lay + 1) * s.tm]; g = lambda q: np.interp(u, c, q); Y, H_, NY, NH, L_ = g(y), g(h), g(ny), g(nh), g(l)
            for sd in (1, -1):
                for lf in (1, -1): P.append(s.o + s.T * (sd * Y)[:, None] + s.nn * (s.H0 + H_)[:, None] + s.Z * z); D_.append((s.T * (sd * NY)[:, None] + s.nn * NH[:, None]) * lf); Hf.append(HT / np.maximum(L_, .7)); on.append((u < c[-1]) & (u > 0))
        s.fill(s.cu, s.chains(np.concatenate(P), np.concatenate(D_), np.concatenate(Hf), s.tw), np.concatenate(on)); b = [b for b in B if b[4] < b[3] and b[3] > 25]
        if not b: s.vheads.set(np.zeros((0, 3)), 0.); s.vwall.location = s.vdark.location = (0, 0, -900); s.fill(s.vcu, s.pts, np.zeros(len(s.pts), bool)); return
        x, y, z, r, *_ = b[0]; c = np.array([x, y, z]); f = r / s.r; s.vheads.set(s.vh * f + c, .50); s.vwall.location = s.vdark.location = (0, 0, 0)
        for o, v in ((s.vwall, s.v), (s.vdark, s.dv)): o.data.vertices.foreach_set('co', ((v * f + c).astype(np.float32) * U).ravel()); o.data.update_tag()
        s.fill(s.vcu, s.pts * f + c, np.ones(len(s.pts), bool))
class Clip:
    def __init__(s, cid):
        s.J = J = json.load(open(f'{CLIPS}/{cid}.json')); a = np.fromfile(f'{CLIPS}/{cid}.bin', np.float32); nm, nt, nb = sum(J['cm']), sum(J['ct']), sum(J['cb']); s.m = a[:nm * 12].reshape(-1, 12); s.t = a[nm * 12:(nm + nt) * 12].reshape(-1, 12); s.b = a[(nm + nt) * 12:].reshape(-1, 7); assert len(s.b) == nb; s.om, s.ot, s.ob = [np.r_[0, np.cumsum(J[k])] for k in ('cm', 'ct', 'cb')]; s.pal = np.array([lin(h) for h in J['pal']]); s.n = J['n']
    def view(s, f): return dict(zip(('x', 'y', 'z', 'D', 't', 'a'), s.J['views'][f]))
    def mol(s, f): return s.m[s.om[f]:s.om[f + 1]]
    def seg(s, f): return s.t[s.ot[f]:s.ot[f + 1]]
    def bow(s, f): return s.b[s.ob[f]:s.ob[f + 1]]
class Film(Shot):
    def __init__(s, cid, w, h, spp, thr=.02):
        s.C = C = Clip(cid); s.cid = cid; idx = np.unique(np.linspace(0, C.n - 1, 9).round().astype(int)); super().__init__([C.view(i) for i in idx], w, h, spp, thr); s.setsun(C.view(C.n - 1)['a']); s.px = 2 * s.D * TAN15 / h * (1 if s.Dmax / s.D < 1.8 else (s.Dmax / s.D) ** .5); s.membranes()
        s.body(); s.rim.data.energy = {'open': 3.0, 'whole': 3.0, 'surface': 1.6, 'endo': 1.2}.get(cid, 0.)
        s.strands_live(); e = [C.mol(int(f)) for f in idx[len(idx) // 3:]]; e = np.concatenate(e) if e else np.zeros((0, 12), np.float32); s.extra = (e[:, 1:4].astype(np.float32), e[:, 0].astype(int)); s.molecules(); S = s.S; assert s.keys == C.J['keys'], 'species order differs'; s.J = Jitter(np.round(s.P0 * 16) / 16, s.Q0, S['CA'].astype(int)); s.sid = S['sid'].astype(np.int32); s.dyn = s.lib.cloud('dyn', [0], np.array([[0, 0, -1e5]]), np.array([[0, 0, 0, 1.]]), [1.], np.ones((1, 3))); s.sb = Points('strands', s.M['bead']); s.ves = Vesicles(s.M); s.pit = None
        if cid == 'endo': L = json.load(open(f'{R}/data/live.json'))['live'] if os.path.exists(f'{R}/data/live.json') else None; e = L['endo']; s.pit = Pit(s, e[:2], e[2:4]); s.pit.take(s); s.untake()
        s.lid = s.make_lid() if C.J.get('lid') else None; log('ready', cid, C.n, 'frames')
    def untake(s):
        """proteins and sugar chains that the pit takes along are drawn by the recording, not by the still scene"""
        k = s.C.J.get('taken') or {}; m, t = np.array(k.get('m') or np.zeros((0, 3))), np.array(k.get('t') or np.zeros((0, 6))); near = lambda P, Q, r: np.array([(np.sum((P - q) ** 2, 1) < r * r) for q in Q]).any(0)
        if len(m): q = near(s.P0, m, .3); s.S0 = s.S0.copy(); s.S0[q] = 0; log('pit: proteins taken', int(q.sum()), 'of', len(m))
        if len(t) and len(s.bp): w = np.linspace(0, 1, 9)[:, None, None]; q = ~near(s.bp, (t[None, :, :3] * (1 - w) + t[None, :, 3:] * w).reshape(-1, 3), 1.5); log('pit: sugar beads taken', int((~q).sum())); s.bp, s.br, s.bw, s.bc = s.bp[q], s.br[q], s.bw[q], s.bc[q]; s.beads.set(s.bp, s.br, s.bc)
    def make_lid(s):
        """the upper half of the cell: the lower half mirrored, with its receptors"""
        e = bpy.data.objects.new('lid', None); s.sc.collection.objects.link(e); kids = []
        for nm in ('body', 'body_heads', 'body_top'):
            if nm not in bpy.data.objects: continue
            o = bpy.data.objects.new(nm + '_l', bpy.data.objects[nm].data); s.sc.collection.objects.link(o); kids.append(o)
        if os.path.exists(f'{G}/lid.npz'): d = np.load(f'{G}/lid.npz'); kids.append(obj('lidwall', mesh('lidwall', d['v'], d['f']), [s.M['wall']])); p = np.load(f'{G}/lid_heads.npz')['p']; r = .50 * max(1, s.px / .72); k = s.rg.random(len(p)) < min(1, (.45 / s.px) ** 2 * 1.35); kids.append(points('lidheads', p[k], r, s.M['lipidb']))
        S = s.S; k = (S['CA'] == 11) & (S['P'][:, 2] < -64); kids.append(s.lib.cloud('lidrec', S['sid'][k], s.P0[k], s.Q0[k], s.S0[k], s.col[k]))
        for o in kids: o.parent = e
        return e
    def move_lid(s, f):
        t = f / 24.; e = min(1, max(0, (t - 1.1) / 3.3)); e = e * e * (3 - 2 * e); s.lid.scale = (1, 1, -1); s.lid.location = (-500 * e * U, 1500 * e * U, (0.4 + 4300 * e ** 1.35) * U); s.lid.rotation_euler = (math.radians(24) * e, math.radians(-8) * e, 0)
        if e >= 1: s.lid.location = (0, 0, 5000)
    def strands_live(s, m=60.):
        d = np.load(f'{G}/beads.npz'); p = d['p']; k = s.seen(p, m); s.bp, s.br, s.bw = p[k].astype(np.float64), d['r'][k], d['w'][k]; s.bc = d['c'][k].astype(np.float32); s.beads = Points('beads', s.M['bead']); s.beads.set(s.bp, s.br, s.bc); log('beads', len(s.bp)); d = np.load(f'{G}/coll.npz'); v, f, a, c = s.cullmesh(d['v'], d['f'], m, d['s'], d['c'])
        if len(f): rr = np.linalg.norm(v - np.array([190, 0, -300], np.float32), axis=1); fd = 1 - np.clip((rr - 1500) / 480, 0, 1) ** 2 * (3 - 2 * np.clip((rr - 1500) / 480, 0, 1)); obj('coll', mesh('coll', v, f, {'s': ('FLOAT', 'value', a), 'fd': ('FLOAT', 'value', fd.astype(np.float32)), 'col': ('FLOAT_COLOR', 'color', rgba(c))}), [s.M['coll']])
    def frame(s, f):
        C = s.C; t = C.J['time'][f]; v = C.view(f); s.look(v); s.lid and s.move_lid(f); P, Q = s.J.at(t); s.lib.fill(s.mols.data, s.sid, P, Q, s.S0, s.col); m = C.mol(f)
        if len(m): sid = m[:, 0].astype(int); P, Q, sc, c, ca = m[:, 1:4].copy(), m[:, 4:8].copy(), m[:, 8], m[:, 9].astype(int), m[:, 10].astype(int); jt = ca < 16
        if len(m) and jt.any(): P[jt], Q[jt] = Jitter(np.round(P[jt] * 16) / 16, Q[jt], ca[jt] & 15).at(t)
        s.lib.fill(s.dyn.data, sid, P, Q, sc, np.clip(C.pal[c] * 1.0, 0, 1)) if len(m) else None; s.sb.set(*strand_beads(C.seg(f), C.pal)); s.ves.set(C.bow(f)); s.pit and s.pit.set(C.J['pit'][f], C.bow(f))
        if s.D < 760 and len(s.bp): q = s.bp @ np.array([.031, .027, .037]); s.beads.set(s.bp + s.bw[:, None] * np.stack([np.sin(t * 1.3 + q * 9), np.sin(t * 1.1 + q * 7 + 1), np.sin(t * .9 + q * 8 + 2)], 1), s.br)
if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--') + 1:]; cid, W, H, SPP, spec, out = A[0], int(A[1]), int(A[2]), int(A[3]), A[4], A[5]; F = Film(cid, W, H, SPP); N = F.C.n; fs = range(N) if spec == 'all' else range(*[int(x) if x else d for x, d in zip(spec.split(':'), (0, N, 1))]) if ':' in spec else [min(N - 1, int(float(x) * (N - 1)) if '.' in x else int(x)) for x in spec.split(',')]; os.makedirs(out, exist_ok=True)
    for f in fs:
        p = f'{out}/{cid}_{f:04d}'
        if any(os.path.exists(p + e) for e in ('.exr', '.jpg', '.png')): continue
        t = time.time(); F.frame(f); t1 = time.time(); F.save(p + '.tmp.exr'); os.rename(p + '.tmp.exr', p + '.exr'); log('frame', f, 'update', round(t1 - t, 2), 's')
