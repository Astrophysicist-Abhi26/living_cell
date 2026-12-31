# cellbl.py — assembles the cell in Blender from the prepared arrays (1 Blender unit = 100 nm)
import bpy, numpy as np, json, os, math, sys, time
R = os.path.expanduser('~/living_cell'); G = os.environ.get('GEO') or f'{R}/data/geo'; U = 0.01; T0 = time.time(); FINE = os.environ.get('FINE') or '/media/user/Elements/living_cell/mesh_f'; CLIPS = os.environ.get('CLIPS') or f'{R}/clips72'
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
def lin(h): h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def fresh(w=2560, h=1440, spp=64, thr=.02):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c = s.cycles; c.device = 'GPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = 12; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.max_bounces = 5; c.diffuse_bounces = 4; c.glossy_bounces = 1; c.transmission_bounces = 0; c.volume_bounces = 0; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.35
    s.render.use_persistent_data = True; s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.render.fps = 24; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.render.film_transparent = False; return s
# ------------------------------------------------------------------------------------------------ geometry helpers
def obj(name, data, mats=(), coll=None):
    o = bpy.data.objects.new(name, data)
    for m in mats: data.materials.append(m)
    (coll or bpy.context.scene.collection).objects.link(o); return o
def mesh(name, v, f, attrs=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', (np.asarray(v, np.float32) * U).ravel())
    if f is not None: k = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
    for n, (t, fld, a) in (attrs or {}).items(): me.attributes.new(n, t, 'POINT').data.foreach_set(fld, np.asarray(a).ravel())
    return me
def rgba(c, a=1.0): c = np.asarray(c, np.float32); o = np.ones((len(c), 4), np.float32); o[:, :3] = c; o[:, 3] = a; return o
def points(name, p, r, mat, col=None):
    pc = bpy.data.pointclouds.new(name); pc.resize(len(p)); pc.attributes['position'].data.foreach_set('vector', (np.asarray(p, np.float32) * U).ravel()); ra = pc.attributes.get('radius') or pc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', (np.broadcast_to(np.asarray(r, np.float32), (len(p),)) * U).astype(np.float32))
    if col is not None: pc.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', rgba(col).ravel())
    return obj(name, pc, [mat])
# ------------------------------------------------------------------------------------------------ materials
HZ = {}
def haze_group():
    g = bpy.data.node_groups.get('Haze')
    if g: return g
    g = bpy.data.node_groups.new('Haze', 'ShaderNodeTree'); I = g.interface; I.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); I.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); n, l = g.nodes, g.links; gi, go = n.new('NodeGroupInput'), n.new('NodeGroupOutput'); cd = n.new('ShaderNodeCameraData'); lp = n.new('ShaderNodeLightPath')
    a = n.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; b = n.new('ShaderNodeMath'); b.operation = 'DIVIDE'; c = n.new('ShaderNodeMath'); c.operation = 'MAXIMUM'; c.inputs[1].default_value = 0; e = n.new('ShaderNodeMath'); e.operation = 'MULTIPLY'; e.inputs[1].default_value = -1; x = n.new('ShaderNodeMath'); x.operation = 'EXPONENT'; m = n.new('ShaderNodeMath'); m.operation = 'SUBTRACT'; m.inputs[0].default_value = 1; k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; em = n.new('ShaderNodeEmission'); mx = n.new('ShaderNodeMixShader')
    l.new(cd.outputs['View Distance'], a.inputs[0]); l.new(a.outputs[0], b.inputs[0]); l.new(b.outputs[0], c.inputs[0]); l.new(c.outputs[0], e.inputs[0]); l.new(e.outputs[0], x.inputs[0]); l.new(x.outputs[0], m.inputs[1]); l.new(m.outputs[0], k.inputs[0]); l.new(lp.outputs['Is Camera Ray'], k.inputs[1]); l.new(k.outputs[0], mx.inputs[0]); l.new(gi.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], go.inputs[0]); HZ.update(near=a.inputs[1], scale=b.inputs[1], color=em.inputs['Color'], amt=em.inputs['Strength']); HZ['scale'].default_value = 1e6; return g
class Mat:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.n, s.l = s.t.nodes, s.t.links; s.n.clear()
    def new(s, t, **k):
        x = s.n.new(t)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def attr(s, name, kind='GEOMETRY'): return s.new('ShaderNodeAttribute', attribute_name=name, attribute_type=kind)
    def mix(s, a, b, fac, mode='MIX'):
        x = s.new('ShaderNodeMix', data_type='RGBA', blend_type=mode); 
        for i, v in ((0, fac), (6, a), (7, b)):
            if hasattr(v, 'links') or hasattr(v, 'is_output'): s.l.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[2]
    def math(s, op, a, b=0., clamp=False):
        x = s.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in ((0, a), (1, b)):
            if hasattr(v, 'is_output'): s.l.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def surf(s, col, rough=.52, spec=.32, sss=0., sssr=.012, normal=None, sheen=0., emit=None, estr=0.):
        p = s.new('ShaderNodeBsdfPrincipled'); 
        if hasattr(col, 'is_output'): s.l.new(col, p.inputs['Base Color'])
        else: p.inputs['Base Color'].default_value = (*col[:3], 1)
        p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = spec
        if sss: p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (1., .75, .6); p.inputs['Subsurface Scale'].default_value = sssr
        if sheen: p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = .45
        if normal: s.l.new(normal, p.inputs['Normal'])
        if emit is not None: s.l.new(emit, p.inputs['Emission Color']) if hasattr(emit, 'is_output') else None; p.inputs['Emission Strength'].default_value = estr
        g = s.new('ShaderNodeGroup'); g.node_tree = haze_group(); s.l.new(p.outputs[0], g.inputs[0]); o = s.new('ShaderNodeOutputMaterial'); s.l.new(g.outputs[0], o.inputs['Surface']); s.p = p; return s.m
    def hsv(s, c, sat=1., val=1., hue=.5): x = s.new('ShaderNodeHueSaturation'); x.inputs['Saturation'].default_value = sat; x.inputs['Value'].default_value = val; x.inputs['Hue'].default_value = hue; s.l.new(c, x.inputs['Color']); return x.outputs[0]
TAN = lin('#D9C6A0')
def materials(sss=.0):
    m = {}
    a = Mat('protein'); ci, tg = a.attr('col', 'INSTANCER'), a.attr('tint'); c = a.mix(a.mix(ci.outputs['Color'], tg.outputs['Color'], 1., 'MULTIPLY'), tg.outputs['Color'], tg.outputs['Alpha']); m['protein'] = a.surf(a.hsv(c, 1.06, 1.12), .50, .30, sss, .016, sheen=.10); m['_protein'] = a
    a = Mat('bead'); m['bead'] = a.surf(a.hsv(a.attr('col').outputs['Color'], 1.04, 1.10), .5, .3)
    a = Mat('lipid'); pi = a.new('ShaderNodePointInfo'); r = pi.outputs['Random']; v = a.new('ShaderNodeValToRGB'); cr = v.color_ramp; cr.interpolation = 'CONSTANT'; cr.elements[0].position = 0; cr.elements[0].color = (*(TAN * .98), 1); cr.elements[1].position = .42; cr.elements[1].color = (*(TAN * 1.12), 1)
    for pos, col in ((.66, TAN * [.82, .80, .76]), (.80, TAN * [1.02, .93, .84]), (.90, TAN * [.62, .58, .52]), (.955, TAN * [1.18, 1.17, 1.16])): e = cr.elements.new(pos); e.color = (*np.clip(col, 0, 1), 1)
    a.l.new(r, v.inputs[0]); m['lipid'] = a.surf(v.outputs[0], .46, .34)
    a = Mat('lipidb'); pi = a.new('ShaderNodePointInfo'); r = pi.outputs['Random']; v = a.new('ShaderNodeValToRGB'); cr = v.color_ramp; cr.interpolation = 'CONSTANT'; cr.elements[0].position = 0; cr.elements[0].color = (*(TAN * .98), 1); cr.elements[1].position = .42; cr.elements[1].color = (*(TAN * 1.12), 1)
    for pos, col in ((.66, TAN * [.82, .80, .76]), (.80, TAN * [1.02, .93, .84]), (.90, TAN * [.62, .58, .52]), (.955, TAN * [1.18, 1.17, 1.16])): e = cr.elements.new(pos); e.color = (*np.clip(col, 0, 1), 1)
    a.l.new(r, v.inputs[0]); tc = a.new('ShaderNodeTexCoord'); ns = a.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = .28; ns.inputs['Detail'].default_value = 4.; a.l.new(pi.outputs['Position'], ns.inputs['Vector']); n2 = a.new('ShaderNodeValToRGB'); n2.color_ramp.elements[0].position = .36; n2.color_ramp.elements[0].color = (1.0, .80, .66, 1); n2.color_ramp.elements[1].position = .62; n2.color_ramp.elements[1].color = (.93, 1.0, 1.0, 1); a.l.new(ns.outputs[0], n2.inputs[0]); m['lipidb'] = a.surf(a.mix(v.outputs[0], n2.outputs[0], 1., 'MULTIPLY'), .44, .36)
    a = Mat('lipidc'); pi = a.new('ShaderNodePointInfo'); m['lipidc'] = a.surf(a.mix(a.attr('col').outputs['Color'], (0, 0, 0), a.math('MULTIPLY', pi.outputs['Random'], .35)), .5, .3)
    a = Mat('wall'); m['wall'] = a.surf(TAN * [.46, .41, .33], .8, .1); m['_wall'] = a
    a = Mat('tail'); pi = a.new('ShaderNodeHairInfo'); m['tail'] = a.surf(a.mix(lin('#F3E3BC'), lin('#C9AE7C'), pi.outputs['Random']), .42, .4)
    a = Mat('rim'); s = a.attr('s'); ab = a.math('ABSOLUTE', s.outputs['Fac']); f = a.math('SMOOTH_MAX', a.math('DIVIDE', a.math('SUBTRACT', ab, .10), .55), 0.); f = a.math('MINIMUM', f, 1.); m['rim'] = a.surf(a.mix(TAN * .20, a.mix(lin('#EAD9B0'), lin('#D9C6A0'), a.math('GREATER_THAN', ab, 2.2)), f), .6, .2)
    a = Mat('rimdark'); m['rimdark'] = a.surf(TAN * [.115, .092, .062], .9, .05)
    a = Mat('floor'); m['floor'] = a.surf(a.attr('col').outputs['Color'], .85, .1)
    a = Mat('coll'); s = a.attr('s'); x = a.math('SINE', a.math('MULTIPLY', a.math('SUBTRACT', s.outputs['Fac'], .27), 6.2832)); x = a.math('ADD', a.math('MULTIPLY', x, .5, ), .5); tc = a.new('ShaderNodeTexCoord'); ns = a.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 26.; ns.inputs['Detail'].default_value = 3.; a.l.new(tc.outputs['Object'], ns.inputs['Vector']); bmp = a.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = .55; bmp.inputs['Distance'].default_value = .02; a.l.new(ns.outputs[0], bmp.inputs['Height']); m['coll'] = a.surf(a.mix(a.attr('col').outputs['Color'], (0, 0, 0), a.math('MULTIPLY', a.math('SUBTRACT', 1., x), .34)), .55, .3, normal=bmp.outputs[0]); o = [x for x in a.n if x.type == 'OUTPUT_MATERIAL'][0]; src = o.inputs['Surface'].links[0].from_socket; mx = a.new('ShaderNodeMixShader'); tr = a.new('ShaderNodeBsdfTransparent'); a.l.new(a.attr('fd').outputs['Fac'], mx.inputs[0]); a.l.new(tr.outputs[0], mx.inputs[1]); a.l.new(src, mx.inputs[2]); a.l.new(mx.outputs[0], o.inputs['Surface'])
    a = Mat('fat'); pi = a.new('ShaderNodePointInfo'); m['fat'] = a.surf(a.mix(lin('#F6C64A'), lin('#D98A1C'), pi.outputs['Random']), .3, .5, .0)
    return m
# ------------------------------------------------------------------------------------------------ instancing
class Library:
    def __init__(s, keys, mat, fine=()):
        s.keys = list(keys); nf = 0; s.idx = {k: i for i, k in enumerate(s.keys)}; s.c = bpy.data.collections.new('LIB'); n = 0
        for i, k in enumerate(s.keys):
            fn = f'{R}/mesh/{k}.npz'
            if k in fine and os.path.exists(f'{FINE}/{k}.npz'): fn = f'{FINE}/{k}.npz'; nf += 1                      # atom-by-atom surface where the molecule is seen from close by
            if k == 'dot' or not os.path.exists(fn): t = np.linspace(0, 2 * np.pi, 25)[:-1]; ph = np.linspace(0, np.pi, 13); A, B = np.meshgrid(ph, t, indexing='ij'); v = np.c_[(np.sin(A) * np.cos(B)).ravel(), (np.sin(A) * np.sin(B)).ravel(), np.cos(A).ravel()]; q = (np.arange(12)[:, None] * 24 + np.arange(24)[None]).ravel(); w = (np.arange(12)[:, None] * 24 + (np.arange(24)[None] + 1) % 24).ravel(); f = np.c_[q, q + 24, w + 24, w]; c = np.ones((len(v), 3)); a = np.zeros(len(v))
            else: d = np.load(fn); v, f, c, a = d['v'], d['f'], d['c'], d['a']; c = c.astype(np.float32); k = a > 0; c[k] = np.where(c[k] <= .04045, c[k] / 12.92, ((np.maximum(c[k], 0) + .055) / 1.055) ** 2.4)      # own colours are given in sRGB
            col = rgba(c.astype(np.float32)); col[:, 3] = a; me = mesh(f'M{i:03d}_{k}', v, f, {'tint': ('FLOAT_COLOR', 'color', col)}); me.materials.append(mat); s.c.objects.link(bpy.data.objects.new(f'M{i:03d}_{k}', me)); n += len(f)
        g = bpy.data.node_groups.new('Inst', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, Lk = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); io = N.new('GeometryNodeInstanceOnPoints'); ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = s.c; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; io.inputs['Pick Instance'].default_value = True
        def na(name, t): x = N.new('GeometryNodeInputNamedAttribute'); x.data_type = t; x.inputs['Name'].default_value = name; return x.outputs[0]
        Lk.new(gi.outputs[0], io.inputs['Points']); Lk.new(ci.outputs[0], io.inputs['Instance']); Lk.new(na('sid', 'INT'), io.inputs['Instance Index']); Lk.new(na('rot', 'QUATERNION'), io.inputs['Rotation']); Lk.new(na('scl', 'FLOAT'), io.inputs['Scale']); Lk.new(io.outputs[0], go.inputs[0]); s.g = g; log('library', len(s.keys), 'species', nf, 'of them fine', n, 'triangles')
    def cloud(s, name, sid, P, Q, S, C):
        """instances: species index, position (nm), quaternion xyzw, scale, linear colour"""
        me = bpy.data.meshes.new(name); s.fill(me, sid, P, Q, S, C); o = obj(name, me); o.modifiers.new('Inst', 'NODES').node_group = s.g; return o
    def fill(s, me, sid, P, Q, S, C):
        n = len(sid)
        if len(me.vertices) != n: me.clear_geometry(); me.vertices.add(n)
        me.vertices.foreach_set('co', (np.asarray(P, np.float32) * U).ravel())
        for nm, t, fld, a in (('sid', 'INT', 'value', np.asarray(sid, np.int32)), ('rot', 'QUATERNION', 'value', np.asarray(Q, np.float32)[:, [3, 0, 1, 2]]), ('scl', 'FLOAT', 'value', np.asarray(S, np.float32)), ('col', 'FLOAT_COLOR', 'color', rgba(C))): at = me.attributes.get(nm) or me.attributes.new(nm, t, 'POINT'); at.data.foreach_set(fld, np.ascontiguousarray(a).ravel())
        me.update_tag()

