# build.py — loads the prepared cell into Blender for one shot (geometry outside the shot's view is left out) and renders it
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cellbl import *
TAN15 = math.tan(math.radians(15)); HT = 3.2
def camframe(v):
    t, a, D = max(v['t'], .0016), v['a'], v['D']; st, ct, sa, ca = math.sin(t), math.cos(t), math.sin(a), math.cos(a); T = np.array([v['x'], v['y'], v['z']], float); off = np.array([st * sa, -st * ca, ct]); P = T + off * D; f = -off; r = np.array([ca, sa, 0.]); u = np.cross(r, f); return P, r, u, f
class Shot:
    def __init__(s, views, w=2560, h=1440, spp=64, thr=.02, bg='dark'):
        s.views = views; s.w, s.h = w, h; s.as_ = w / h; s.sc = fresh(w, h, spp, thr); s.M = materials(); s.D = min(v['D'] for v in views); s.px = 2 * s.D * TAN15 / h; s.Dmax = max(v['D'] for v in views); s.frames = [camframe(v) for v in views]; s.rg = np.random.default_rng(5); s.light(); s.cam()
    # ---------------------------------------------------------------- which points can be seen (or shade what is seen)
    def seen(s, P, m=70., far=None):
        far = far or s.Dmax * 7 + 900
        k = np.zeros(len(P), bool)
        for C, r, u, f in s.frames:
            d = P - C.astype(np.float32); z = d @ f.astype(np.float32); k |= (np.abs(d @ r.astype(np.float32)) < z * TAN15 * s.as_ + m) & (np.abs(d @ u.astype(np.float32)) < z * TAN15 + m) & (z > 0) & (z < far)
        return k
    def cullmesh(s, v, f, m, *att):
        if not len(f): return (v[:0], f[:0], *[a[:0] for a in att])
        k = s.seen(v, m); kf = k[f].any(1); f = f[kf]; use = np.zeros(len(v), bool); use[f.ravel()] = True; idx = np.cumsum(use) - 1; return (v[use], idx[f].astype(np.int32), *[a[use] for a in att])
    # ---------------------------------------------------------------- light and camera
    def light(s):
        W = bpy.data.worlds.new('W'); s.sc.world = W; W.use_nodes = True; n, l = W.node_tree.nodes, W.node_tree.links; n.clear(); tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.045, .035, .030, 1); cr.color_ramp.elements[1].color = (.98, 1.0, 1.05, 1)
        for p, c in ((.42, (.10, .085, .075, 1)), (.62, (.46, .45, .45, 1))): e = cr.color_ramp.elements.new(p); e.color = c
        l.new(tc.outputs['Generated'], sx.inputs[0]); l.new(sx.outputs['Z'], mr.inputs['Value']); l.new(mr.outputs[0], cr.inputs[0]); a = n.new('ShaderNodeBackground'); l.new(cr.outputs[0], a.inputs[0]); a.inputs[1].default_value = float(os.environ.get('SKY', .58)); s.sky = a.inputs[1]; b = n.new('ShaderNodeBackground'); b.inputs[0].default_value = (.0045, .0065, .013, 1); s.bg = b.inputs[0]; ln = n.new('ShaderNodeVectorMath'); ln.operation = 'DISTANCE'; ln.inputs[1].default_value = (.5, .46, 0); wp = n.new('ShaderNodeVectorMath'); wp.operation = 'MULTIPLY'; wp.inputs[1].default_value = (1., 1., 0); l.new(tc.outputs['Window'], wp.inputs[0]); l.new(wp.outputs[0], ln.inputs[0]); gr = n.new('ShaderNodeValToRGB'); gr.color_ramp.elements[0].color = (.0195, .0270, .0480, 1); gr.color_ramp.elements[1].color = (.0022, .0030, .0062, 1); gr.color_ramp.elements[1].position = .72; e_ = gr.color_ramp.elements.new(.34); e_.color = (.0085, .0120, .0230, 1); l.new(ln.outputs['Value'], gr.inputs[0]); l.new(gr.outputs[0], b.inputs[0]); lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMixShader'); l.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); l.new(a.outputs[0], mx.inputs[1]); l.new(b.outputs[0], mx.inputs[2]); o = n.new('ShaderNodeOutputWorld'); l.new(mx.outputs[0], o.inputs[0])
        sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = float(os.environ.get('SUN', 4.3)); sun.angle = math.radians(24); sun.color = (1., .955, .88); s.sun = obj('sun', sun); rl = bpy.data.lights.new('rimsun', 'SUN'); rl.energy = 0.; rl.angle = math.radians(18); rl.color = (.50, .68, 1.); s.rim = obj('rimsun', rl); s.setsun(s.views[0]['a'])
    def setsun(s, az, d=(-.62, .50, .92)):
        from mathutils import Vector; x, y, z = d; c, q = math.cos(az), math.sin(az); s.sun.rotation_euler = Vector((x * c - y * q, x * q + y * c, z)).to_track_quat('Z', 'Y').to_euler(); x, y, z = .62, .80, -.10; s.rim.rotation_euler = Vector((x * c - y * q, x * q + y * c, z)).to_track_quat('Z', 'Y').to_euler()
    def cam(s):
        c = bpy.data.cameras.new('cam'); c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.lens = 12 / TAN15; c.clip_start = .005; c.clip_end = 1000; c.dof.use_dof = True; c.dof.aperture_blades = 0; s.c = c; s.co = obj('cam', c); s.sc.camera = s.co; s.look(s.views[0])
    def look(s, v, A=None):
        from mathutils import Matrix; P, r, u, f = camframe(v); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, P * U; s.co.matrix_world = Matrix(m.tolist()); D = v['D']; far = min(1, max(0, (math.log10(D) - 2.1) / 1.2)); A = A if A is not None else D * (.0115 - .0085 * far) * (.55 if s.h > 1500 else 1); s.c.dof.focus_distance = v.get('focus', D) * U; s.c.dof.aperture_fstop = s.c.lens * 1e-3 / (2 * max(A, 1e-3) * U)
        haze_group(); HZ['near'].default_value = D * U * 1.05; HZ['scale'].default_value = D * U * 2.4; HZ['color'].default_value = (.040, .030, .022, 1); HZ['amt'].default_value = 1.
    # ---------------------------------------------------------------- what stands still
    def membranes(s, m=70.):
        M = s.M; far = s.px > .95; L = {}
        if s.px < .35: M['_wall'].p.inputs['Base Color'].default_value = (*(TAN * [.62, .56, .46]), 1)
        def heads(fn, name, mat, r=.50 if s.px > .35 else .56, col=None, keep=None, z=None):
            d = np.load(f'{G}/{fn}.npz'); p = d['p']; k = s.seen(p, m); p = p[k]
            if far and len(p) > 1e6: q = s.rg.random(len(p)) < (.45 / s.px) ** 2 * 1.35; p = p[q]; r = r * max(1, s.px / .72)
            if len(p): points(name, p, r * s.rg.uniform(.90, 1.10, len(p)).astype(np.float32), mat, col(p) if col else None)
            log(name, len(p), 'r', round(r, 2))
        heads('heads', 'heads', M['lipid']); heads('bowl_heads', 'bowl_heads', M['lipid'])
        for fn, mat in (('walls', 'wall'), ('bowl', 'wall')): d = np.load(f'{G}/{fn}.npz'); v, f = s.cullmesh(d['v'], d['f'], m); obj(fn, mesh(fn, v, f), [M[mat]]) if len(f) else None
        d = np.load(f'{G}/rim.npz'); v, f, a = s.cullmesh(d['v'], d['f'], m, d['s']); v = v - np.array([0, 0, 0 if s.px > .75 else 2.3], np.float32); obj('rim', mesh('rim', v, f, {'s': ('FLOAT', 'value', a)}), [M['rim' if s.px > .75 else 'rimdark']])
        d = np.load(f'{G}/bowl_rim.npz'); v, f, a = s.cullmesh(d['v'], d['f'], m, d['s'])
        if len(f): v = v - np.array([0, 0, 0 if s.px > .75 else 2.3], np.float32); obj('bowl_rim', mesh('bowl_rim', v, f, {'s': ('FLOAT', 'value', a)}), [M['rim' if s.px > .75 else 'rimdark']])
        if s.px <= .75: s.tails(m)
        # floors
        FC = np.array([lin(c) for c in ['#0A1440', '#3A2510', '#3A2510', '#12324E', '#5A1024', '#B9A078', '#1A2A66', '#4A3A26', '#142C74', '#22305E', '#1E4A56', '#5C4A1C', '#70421A', '#743318', '#7A2A18', '#155A52', '#6E1A10', '#4A5A1E', '#6A5638', '#F2BE3E']]); F = np.load(f'{R}/data/film_floor.npz'); LAB = F['lab']; x0, y0, H = float(F['x0']), float(F['y0']), float(F['h'])
        for fn in ('floor_lum', 'floor_cyt', 'floor_nuc'):
            d = np.load(f'{G}/{fn}.npz'); v, f, a = s.cullmesh(d['v'], d['f'], m, d['lab'])
            if len(f): obj(fn, mesh(fn, v, f, {'col': ('FLOAT_COLOR', 'color', rgba(FC[np.minimum(a, 19)] * (.55 if fn == 'floor_lum' else .8)))}), [M['floor']])
        def fcol(p): i = np.clip(np.round((p[:, 0] - x0) / H).astype(int), 0, LAB.shape[0] - 1); j = np.clip(np.round((p[:, 1] - y0) / H).astype(int), 0, LAB.shape[1] - 1); l = np.minimum(LAB[i, j], 19); c = FC[l] * .55 + TAN * .45 * np.where((l == 5)[:, None], 1., .55); return c
        heads('heads_floor', 'heads_floor', M['lipidc'], col=fcol)
        d = np.load(f'{G}/droplet.npz'); k = s.seen(d['p'], m)
        if k.any(): points('fat', d['p'][k], d['r'][k], M['fat']); c = d['c0']; n = 128; t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; v = np.r_[[[c[0], c[1], -2.]], np.c_[c[0] + (c[2] + 1) * np.cos(t), c[1] + (c[2] + 1) * np.sin(t), np.full(n, -2.)]]; f = np.c_[np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n]; obj('fatbase', mesh('fatbase', v, f, {'col': ('FLOAT_COLOR', 'color', rgba(np.tile(lin('#C8821E'), (n + 1, 1))))}), [M['floor']])
    def tails(s, m):
        """two acyl chains per lipid on the cut edge, in three layers, on both leaflets"""
        D = np.load(f'{R}/data/film_mem.npz'); o = 0; P, N, HO = [], [], []; rg = s.rg
        def run(q, nn, ho, z): 
            k = s.seen(np.c_[q, z].astype(np.float32), 25.); P.append(np.c_[q, z][k]); N.append(nn[k]); HO.append(ho[k])
        for n, pr in zip(D['n'], D['prof']):
            p = D['p'][o:o + n].astype(float); o += n
            if pr == 'ld': continue
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            for side in (1, -1):
                for lay in range(3):
                    u = np.arange(rg.random() * .5, sl[-1], .80); u = np.clip(u + rg.normal(0, .10, len(u)) + (lay % 2) * .4, 0, sl[-1] - 1e-3); i = np.clip(np.searchsorted(sl, u, 'right') - 1, 0, len(p) - 2); f = ((u - sl[i]) / np.maximum(sl[i + 1] - sl[i], 1e-9))[:, None]; q = p[i] * (1 - f) + p[i + 1] * f; t = p[np.minimum(i + 2, len(p) - 1)] - p[np.maximum(i - 1, 0)]; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; nn = np.c_[t[:, 1], -t[:, 0]] * side; run(q, nn, np.full(len(q), HT), -.25 - .78 * lay + rg.normal(0, .08, len(q)))
        for i, b in enumerate(D['bowls']):
            r, h = b[3], b[4]
            if h >= r: continue
            ri = r - 2 * HT; a0, a1 = math.sqrt(max(r * r - h * h, 0)), math.sqrt(max(ri * ri - h * h, 0)); mid = (a0 + a1) / 2; half = (a0 - a1) / 2; sd = (i * .618) % 1 * 6.28
            for side in (1, -1):
                for lay in range(3): n = max(8, int(2 * math.pi * mid / .80)); th = np.arange(n) / n * 2 * math.pi + rg.normal(0, .1 / mid, n) + lay * .4 / mid; w = 1 + b[12] * (np.sin(2 * th + sd) + .6 * np.sin(3 * th + sd * 2.3)); e = np.c_[np.cos(th), np.sin(th)]; run(b[:2] + e * (mid * w)[:, None], e * side, np.full(n, half), b[2] + h - .25 - .78 * lay + rg.normal(0, .08, n))
        P, N, HO = np.concatenate(P), np.concatenate(N), np.concatenate(HO); n = len(P)
        if not n: return
        T = np.c_[-N[:, 1], N[:, 0]]; K = 6; pts = np.zeros((n, 2, K, 3), np.float32); w = np.linspace(0, 1, K)
        for j in (0, 1):
            ph, fr, am = rg.uniform(0, 6.28, (n, 1)), rg.uniform(4., 7.5, (n, 1)), rg.uniform(.05, .17, (n, 1)); dr = rg.normal(0, .16, (n, 1)); lat = (j - .5) * .44 + am * np.sin(ph + fr * w[None]) * (w[None] ** .5) + dr * w[None]; so = (HO[:, None] - .80) * (1 - w[None]) + rg.uniform(-.05, .30, (n, 1)) * w[None]; zz = P[:, 2:3] + am * .8 * np.cos(ph * 1.7 + fr * w[None]) * w[None]; pts[:, j, :, :2] = P[:, None, :2] + N[:, None] * so[..., None] + T[:, None] * lat[..., None]; pts[:, j, :, 2] = zz
        cu = bpy.data.hair_curves.new('tails'); cu.add_curves([K] * (n * 2)); cu.attributes['position'].data.foreach_set('vector', (pts * U).ravel()); ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.full(n * 2 * K, .185 * U, np.float32)); obj('tails', cu, [s.M['tail']]); s.sc.cycles_curves.shape = 'THICK' if s.px < .30 else 'RIBBONS'; s.sc.cycles_curves.subdivisions = 2; log('tails', n * 2)
    def body(s, m=200.):
        d = np.load(f'{G}/body.npz'); v, f = s.cullmesh(d['v'], d['f'], m)
        if not len(f): return
        obj('body', mesh('body', v, f), [s.M['wall']]); p = np.load(f'{G}/body_heads.npz')['p']; k = s.seen(p, 30.); p = p[k]; r = .50 if s.px > .35 else .56
        if s.px > .8: q = s.rg.random(len(p)) < (.46 / s.px) ** 2 * 1.35; p = p[q]; r *= max(1, s.px / .72)
        if len(p): points('body_heads', p, r, s.M['lipidb'])
        if os.path.exists(f'{G}/body_top.npz'):                                                         # near the cut the heads keep the colour of the rim
            p = np.load(f'{G}/body_top.npz')['p']; p = p[s.seen(p, 30.)]
            if s.px > .8: p = p[s.rg.random(len(p)) < (.46 / s.px) ** 2 * 1.35]
            if len(p): points('body_top', p, r, s.M['lipid'])
        log('body', len(f), len(p))
    def strands(s, m=60.):
        d = np.load(f'{G}/beads.npz'); p = d['p']; k = s.seen(p, m); r = d['r'][k]; c = d['c'][k].astype(np.float32); p = p[k]
        if len(p): points('beads', p, r, s.M['bead'], c)
        log('beads', len(p)); d = np.load(f'{G}/coll.npz'); v, f, a, c = s.cullmesh(d['v'], d['f'], m, d['s'], d['c'])
        if len(f): obj('coll', mesh('coll', v, f, {'s': ('FLOAT', 'value', a), 'col': ('FLOAT_COLOR', 'color', rgba(c))}), [s.M['coll']])
    def finekeys(s, S, lim=.085):
        """species that come so close to the camera that single atoms show"""
        P, sid, ok, out = S['P'].astype(np.float32), S['sid'], S['S'] > 0, set(); X = getattr(s, 'extra', None)
        if X is not None: P = np.r_[P, X[0]]; sid = np.r_[sid, X[1]]; ok = np.r_[ok, np.ones(len(X[1]), bool)]
        for C, r, u, f in s.frames[len(s.frames) // 3:]: d = P - C.astype(np.float32); z = d @ f.astype(np.float32); k = ok & (z > 0) & (np.abs(d @ r.astype(np.float32)) < z * TAN15 * s.as_ + 10) & (np.abs(d @ u.astype(np.float32)) < z * TAN15 + 10) & (2 * z * TAN15 / s.h < lim); out |= set(np.unique(sid[k]).tolist())
        return {s.keys[i] for i in out}
    def molecules(s, skip=None):
        S = np.load(f'{G}/film_scene.npz' if os.path.exists(f'{G}/film_scene.npz') else f'{R}/data/film_scene.npz'); s.S = S; s.keys = [str(k) for k in S['keys']]; s.lib = Library(s.keys, s.M['protein'], s.finekeys(S)); s.pal = np.array([lin(str(h)) for h in S['pal']]); n = len(S['sid']); rg = np.random.default_rng(3); c = s.pal[S['C']]; c = c * np.exp(rg.normal(0, .10, (n, 1))) * np.exp(rg.normal(0, .035, (n, 3))); c = c * S['DK'][:, None] if 'DK' in S.files else c; s.col = np.clip(c, 0, 1).astype(np.float32); s.P0, s.Q0, s.S0 = S['P'].astype(np.float32), S['Q'].astype(np.float32), S['S'].astype(np.float32); k = np.ones(n, bool) if skip is None else ~skip(S); s.kk = k; s.mols = s.lib.cloud('mols', S['sid'][k], s.P0[k], s.Q0[k], s.S0[k], s.col[k]); log('molecules', k.sum())
    def save(s, path, exr=True):
        i = s.sc.render.image_settings; i.media_type = 'IMAGE' if hasattr(i, 'media_type') else None
        if exr: i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.exr_codec = 'DWAA'; i.color_mode = 'RGB'
        else: i.file_format = 'PNG'; i.color_mode = 'RGB'
        s.sc.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); log('rendered', path, f'{time.time() - t:.1f}s')
