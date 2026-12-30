"""Mesh and material helpers for the scene. Units are metres; UVs are metres too, so a material sets its own scale."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix
A = os.environ.get('ASSETS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets'); T = os.environ.get('FILM', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/tex'

def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def supers(n, e, a0=0.0, a1=2 * np.pi, closed=True):
    """cos and sin of a superellipse, taken at even steps along its line, so its corners stay round."""
    t = np.linspace(a0, a1, 4001); p = lambda v: np.sign(v) * np.abs(v) ** e; x, y = p(np.cos(t)), p(np.sin(t)); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; u = np.linspace(0, s[-1], n, endpoint=not closed); return np.interp(u, s, x), np.interp(u, s, y)
class Mesh:
    """Collects faces, then makes one object of them."""
    def __init__(s): s.v, s.f, s.uv, s.m, s.sm, s.mats, s.n = [], [], [], [], [], [], 0
    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, v, faces, uvs, mat, smooth=False):
        i = s.mat(mat); v = np.asarray(v, 'f8').reshape(-1, 3); s.v.append(v)
        for f, u in zip(faces, uvs): s.f.append([a + s.n for a in f]); s.uv.append(u); s.m.append(i); s.sm.append(smooth)
        s.n += len(v)
    def grid(s, P, UV, mat, smooth=True, closed_u=False, closed_v=False):
        """P: (nu, nv, 3), UV: (nu + closed_u, nv + closed_v, 2). Faces look along dP/du x dP/dv."""
        P = np.asarray(P, 'f8'); nu, nv = P.shape[:2]; UV = np.asarray(UV); F, U = [], []
        for a in range(nu if closed_u else nu - 1):
            b = (a + 1) % nu
            for c in range(nv if closed_v else nv - 1):
                d = (c + 1) % nv; F.append((a * nv + c, b * nv + c, b * nv + d, a * nv + d)); U.append((UV[a, c], UV[a + 1, c], UV[a + 1, c + 1], UV[a, c + 1]))
        s.add(P.reshape(-1, 3), F, U, mat, smooth)
    def quad(s, a, b, c, d, mat, uv=None):
        a, b, c, d = map(np.asarray, (a, b, c, d)); w, h = np.linalg.norm(b - a), np.linalg.norm(d - a)
        s.add([a, b, c, d], [(0, 1, 2, 3)], [uv or ((0, 0), (w, 0), (w, h), (0, h))], mat)
    def poly(s, pts, z, mat, up=True, off=(0, 0)):
        pts = [tuple(p) for p in pts]; pts = pts if up else pts[::-1]
        s.add([(x, y, z) for x, y in pts], [list(range(len(pts)))], [[(x + off[0], y + off[1]) for x, y in pts]], mat)
    def box(s, lo, hi, mat, r=.006, seg=2, grain='auto', rot=0, pivot=None, uvo=None):
        """A box with rounded edges. grain: the axis the texture's V runs along."""
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); d = hi - lo; c = (lo + hi) / 2; r = min(r, d.min() * .49)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * d[0], v.co.y * d[1], v.co.z * d[2]))
        if r > .0005: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES')
        bm.normal_update(); bm.verts.index_update(); g = {'auto': 2, 'x': 0, 'y': 1, 'z': 2}[grain]
        o = np.array(uvo) if uvo is not None else np.array([(c[0] * .37 + c[1] * .71) % 7, (c[1] * .53 + c[2] * .29) % 7])
        F, U = [], []
        for f in bm.faces:
            k = max(range(3), key=lambda i: abs(f.normal[i])); ax = [i for i in range(3) if i != k]
            va = g if g in ax else ax[1]; ua = [i for i in ax if i != va][0]
            F.append([v.index for v in f.verts]); U.append([(v.co[ua] + o[0], v.co[va] + o[1]) for v in f.verts])
        V = np.array([v.co[:] for v in bm.verts]); bm.free()
        if rot:
            p = np.array(pivot if pivot is not None else c[:2]) - c[:2]; q = V[:, :2] - p; co, si = math.cos(rot), math.sin(rot); V[:, :2] = np.stack([q[:, 0] * co - q[:, 1] * si, q[:, 0] * si + q[:, 1] * co], 1) + p
        s.add(V + c, F, U, mat, r > .0005)
    def cyl(s, c, r, h, mat, r2=None, n=32, axis='z', bev=.004, cap=True):
        r2 = r if r2 is None else r2; b = min(bev, h * .4, r * .4) if cap else 0
        prof = ([(0, 0), (r - b, 0)] if cap else []) + [(r, b), (r2, h - b)] + ([(r2 - b, h), (0, h)] if cap else [])
        s.lathe(c, prof, mat, n, axis)
    def lathe(s, c, prof, mat, n=48, axis='z', sharp=None):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.array([[(r * math.cos(t), r * math.sin(t), z) for r, z in prof] for t in a])
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; R = max(p[0] for p in prof)
        UV = np.array([[(t * R, l) for l in L] for t in np.linspace(0, 2 * np.pi, n + 1)])
        if axis == 'x': P = P[..., [2, 0, 1]]
        if axis == 'y': P = P[..., [1, 2, 0]]
        s.grid(P + np.array(c), UV, mat, True, closed_u=True)
    def tube(s, pts, r, mat, n=10, closed=False):
        P = np.asarray(pts, 'f8'); t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        if not closed: t[0], t[-1] = P[1] - P[0], P[-1] - P[-2]
        t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array([0, 0, 1.]); u = np.cross(t, up); k = np.linalg.norm(u, axis=1) < 1e-3; u[k] = np.cross(t[k], [0, 1., 0]) if k.any() else u[k]
        u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        r = np.broadcast_to(r, len(P)); G = np.array([[P[i] + r[i] * (math.cos(b) * u[i] + math.sin(b) * w[i]) for b in a] for i in range(len(P))])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; UV = np.array([[(r.max() * b, l) for b in np.linspace(0, 6.2832, n + 1)] for l in L[:len(P) + closed]])
        s.grid(G, UV, mat, True, closed_u=closed, closed_v=True)
    def sweep(s, P, N, prof, mat, closed=True, z=0, u0=0, smooth=True):
        """Profile (r along the normal, z) carried along a plan curve P with outward normals N."""
        P, N = np.asarray(P), np.asarray(N); G = np.array([[(p[0] + r * n[0], p[1] + r * n[1], z + h) for r, h in prof] for p, n in zip(P, N)])
        Q = np.r_[P, P[:1]] if closed else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))] + u0
        M = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; s.grid(G, np.array([[(a, b) for b in M] for a in L]), mat, smooth, closed_u=closed)
    def blob(s, c, size, mat, e=(.32, .32), rot=0, tilt=0, n=(96, 48), dent=0, f=None):
        """A soft box: cushions, mattresses, upholstery. e: 1 is an ellipsoid, .2 nearly a box. tilt leans it back."""
        ca, sa = supers(n[0], e[0]); cb, sb = supers(n[1], e[1], -np.pi / 2, np.pi / 2, False); x = ca[:, None] * cb[None] * size[0] / 2; y = sa[:, None] * cb[None] * size[1] / 2; z = np.repeat(sb[None], n[0], 0) * size[2] / 2
        if dent: z -= dent * size[2] * np.exp(-((x / size[0] * 3) ** 2 + (y / size[1] * 3) ** 2)) * (z > 0)
        if f: x, y, z = f(x, y, z)
        ct, st = math.cos(tilt), math.sin(tilt); y, z = y * ct - z * st, y * st + z * ct; cr, sr = math.cos(rot), math.sin(rot); P = np.stack([c[0] + x * cr - y * sr, c[1] + x * sr + y * cr, c[2] + z], -1)
        U = np.stack(np.meshgrid(np.linspace(0, 2, n[0] + 1), np.linspace(0, 1, n[1]), indexing='ij'), -1); s.grid(P, U, mat, True, closed_u=True)
    def arcblob(s, c, R, a0, a1, w, h, z, mat, e=.4, end=.16, tuft=None, lean=0, n=(120, 36)):
        """Upholstery bent along an arc: w across, h high, round at both ends; tuft: channels every so many metres."""
        L = abs(a1 - a0) * R; t = np.unique(np.r_[np.linspace(0, 1, n[0]), (1 - np.cos(np.linspace(0, np.pi / 2, 14))) * end / L, 1 - (1 - np.cos(np.linspace(0, np.pi / 2, 14))) * end / L]); n = (len(t), n[1]); d = np.minimum(t, 1 - t) * L; k = np.sqrt(np.clip(1 - (1 - np.clip(d / end, 0, 1)) ** 2.4, 0, 1)); k = np.maximum(k, .02); n = (n[0], max(n[1], 72)); cf, sf = supers(n[1], e); G = np.zeros((n[0], n[1], 3))
        for i in range(n[0]):
            a = a0 + (a1 - a0) * t[i]; g = 1 - (.10 * (1 - abs(math.sin(math.pi * t[i] * L / tuft)) ** .55) if tuft else 0); r = cf * w / 2 * k[i] * g; q = sf * h / 2 * (.55 + .45 * k[i]); r = r + lean * (q + h / 2)
            G[i, :, 0] = c[0] + (R + r) * math.cos(a); G[i, :, 1] = c[1] + (R + r) * math.sin(a); G[i, :, 2] = z + h / 2 + q
        if a1 < a0: G = G[::-1]
        s.grid(G[:, ::-1] if True else G, np.stack(np.meshgrid(t * L, np.linspace(0, w + h, n[1] + 1), indexing='ij'), -1), mat, True, closed_v=True); 
        for i in (0, -1): s.add(G[i], [list(range(n[1]))[::(1 if i == 0 else -1)]], [[(0, 0)] * n[1]], mat, True)
    def make(s, name, col=None, auto=35):
        me = bpy.data.meshes.new(name); V = np.concatenate(s.v) if s.v else np.zeros((0, 3))
        ln = np.array([len(f) for f in s.f]); li = np.concatenate([np.array(f) for f in s.f]).astype('i4')
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li)
        me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', np.array(s.m, 'i4')); me.polygons.foreach_set('use_smooth', np.array(s.sm, bool))
        for m in s.mats: me.materials.append(m)
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.concatenate([np.array(u, 'f4').reshape(-1, 2) for u in s.uv]).ravel())
        me.update(calc_edges=True); me.validate()
        if any(s.sm): me.set_sharp_from_angle(angle=math.radians(auto))
        o = bpy.data.objects.new(name, me); (col or coll('scene')).objects.link(o); return o

# ---------- materials ----------
_img = {}
def img(path, data=False):
    if path not in _img:
        i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; _img[path] = i
    return _img[path]
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

class N:
    """A short way to write a node tree."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, kind, inp=None, **kw):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inp or {}).items(): s.set(x, k, v)
        return x
    def set(s, x, k, v):
        i = x.inputs[k]
        if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else: i.default_value = v
    def tex(s, path, uv, data=False, **kw): return s.n('TexImage', {'Vector': uv}, image=img(path, data), **kw)
    def math(s, op, a, b=0, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.set(x, 0, a); s.set(x, 1, b)
        if c is not None: s.set(x, 2, c)
        return x.outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=blend, clamp_factor=True); s.set(x, 0, f); s.set(x, 6, a); s.set(x, 7, b); return x.outputs[2]
    def uv(s, scale=(1, 1), rot=0, coord='UV', off=(0, 0)):
        c = s.n('TexCoord'); return s.n('Mapping', {'Vector': c.outputs[coord], 'Scale': (scale[0], scale[1], scale[2] if len(scale) > 2 else 1), 'Rotation': (0, 0, rot), 'Location': (off[0], off[1], 0)}).outputs[0]
    def done(s, sh): s.t.links.new(sh, s.out.inputs[0]); return s.m

def pbr(name, base, size=(1, 1), rot=0, tint=None, sat=1, val=1, nrm=1, rough=None, rmul=1, coord='UV', spec=.5, sheen=0, coat=0, src=None, joints=None, var=0, flat=None, metal=0, exts='jpg'):
    """A material from a texture set. size: metres covered by one tile (u, v). flat: replace the colour, keep the relief."""
    s = N(name); p = (src or A + '/tex') + '/' + base; uv = s.uv((1 / size[0], 1 / size[1]), rot, coord)
    if flat: col = s.n('RGB').outputs[0]; col.default_value = lin(flat)
    else: col = s.tex(f'{p}_d.{exts}', uv).outputs[0]
    if flat and var:
        g = s.tex(f'{p}_d.{exts}', uv).outputs[0]; col = s.mix(var, col, s.mix(1, col, g, 'MULTIPLY'))
    if sat != 1 or val != 1: col = s.n('HueSaturation', {'Color': col, 'Saturation': sat, 'Value': val}).outputs[0]
    if tint: col = s.mix(1, col, lin(tint), 'MULTIPLY')
    r = s.tex(f'{p}_r.{exts}', uv, True).outputs[0]; r = s.math('MULTIPLY', r, rmul, clamp=True) if rough is None else s.math('ADD', rough, s.math('MULTIPLY', s.math('SUBTRACT', r, .5), .25), clamp=True)
    nm = s.n('NormalMap', {'Color': s.tex(f'{p}_n.{exts}', uv, True).outputs[0], 'Strength': nrm}).outputs[0]
    if joints:                                        # thin dark joints every joints[0] x joints[1] metres
        w = s.uv((1 / joints[0], 1 / joints[1])); x = s.n('SeparateXYZ', {0: w}); e = []
        for k, jw in ((0, joints[2] / joints[0]), (1, joints[2] / joints[1])):
            f = s.math('FRACT', x.outputs[k]); e.append(s.math('LESS_THAN', f, jw))
        j = s.math('MAXIMUM', *e); col = s.mix(s.math('MULTIPLY', j, .72), col, (.05, .04, .03, 1)); r = s.math('MAXIMUM', r, j)
    b = s.n('BsdfPrincipled', {'Base Color': col, 'Roughness': r, 'Normal': nm, 'Specular IOR Level': spec, 'Metallic': metal})
    if sheen: s.set(b, 'Sheen Weight', sheen); s.set(b, 'Sheen Roughness', .5)
    if coat: s.set(b, 'Coat Weight', coat); s.set(b, 'Coat Roughness', .18)
    return s.done(b.outputs[0])

def cloth(name, col, kind='linen', size=.4, bump=.5, dist=.002, sheen=.3, rough=.92, mot=.12, deep=.62):
    """Fabric on soft shapes: projected from the sides, so nothing pinches."""
    s = N(name); G = T; uv = s.uv((1 / size,) * 3, coord='Object'); h = s.n('TexImage', {'Vector': uv}, image=img(f'{G}/{kind}_h.jpg', True), projection='BOX', projection_blend=.25).outputs[0]
    n = s.n('TexNoise', {'Vector': s.uv((1, 1, 1), coord='Object'), 'Scale': 2.2, 'Detail': 3}).outputs[0]; c = s.mix(1, lin(col), s.mix(h, (deep, deep * .97, deep * .935, 1), (1.05, 1.05, 1.05, 1)), 'MULTIPLY'); c = s.n('HueSaturation', {'Color': c, 'Value': s.math('MULTIPLY_ADD', n, 2 * mot, 1 - mot)}).outputs[0]
    b = s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .15, 'Sheen Weight': sheen, 'Sheen Roughness': .45, 'Normal': s.n('Bump', {'Height': h, 'Strength': bump, 'Distance': dist}).outputs[0]}); return s.done(b.outputs[0])

def plain(name, col, rough=.5, metal=0, spec=.5, bump=0, coat=0):
    s = N(name); b = s.n('BsdfPrincipled', {'Base Color': lin(col), 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec, 'Coat Weight': coat})
    if bump:
        t = s.n('TexNoise', {'Vector': s.uv((1, 1, 1), coord='Object'), 'Scale': 90, 'Detail': 3}); s.set(b, 'Normal', s.n('Bump', {'Height': t.outputs[0], 'Strength': bump, 'Distance': .002}).outputs[0])
    return s.done(b.outputs[0])

def emit(name, col, k):
    s = N(name); m = s.done(s.n('Emission', {'Color': lin(col), 'Strength': k}).outputs[0]); m.cycles.emission_sampling = 'NONE' if k < 3 else 'AUTO'; return m

def glass(name='glass', f0=.075, tint=(.965, .965, .95, 1)):
    """Architectural glass as one thin sheet: light passes straight through, the sky mirrors in it by angle."""
    s = N(name); lw = s.n('LayerWeight', {'Blend': .5}); f = s.math('MULTIPLY_ADD', s.math('POWER', lw.outputs[1], 5), 1 - f0, f0)
    f = s.math('MULTIPLY', f, s.math('SUBTRACT', 1, s.n('LightPath').outputs['Is Shadow Ray']))
    return s.done(s.n('MixShader', {0: f, 1: s.n('BsdfTransparent', {0: tint}).outputs[0], 2: s.n('BsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': 0}).outputs[0]}).outputs[0])

# ---------- downloaded models ----------
_mod = {}
def model(asset, names=None, key=None):
    """Loads objects of a downloaded .blend once, joins nothing, returns a hidden collection to instance."""
    key = key or asset + '|' + ','.join(names or [])
    if key in _mod: return _mod[key]
    with bpy.data.libraries.load(f'{A}/models/{asset}/{asset}.blend') as (src, dst):
        dst.objects = [n for n in src.objects if (n in names if names else 'LOD' not in n or n.endswith('LOD0'))]
    c = bpy.data.collections.new('m_' + key[:50]); obs = [o for o in dst.objects if o and o.type == 'MESH']
    keep = set(o.name for o in obs)
    for o in [o for o in dst.objects if o]:
        if o.type != 'MESH': continue
        o.hide_render = o.hide_viewport = False; c.objects.link(o)
    bpy.context.view_layer.update()
    for o in obs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for m in list(o.modifiers):
            if m.type in ('SUBSURF', 'MULTIRES'): m.render_levels = 1 if m.type == 'SUBSURF' else m.render_levels
    _mod[key] = c; return c
def center(c, axes='xy', z0=True):
    """Moves a model's origin to the middle of its foot."""
    P = np.array([o.matrix_world @ Vector(b) for o in c.objects for b in o.bound_box]); lo, hi = P.min(0), P.max(0)
    c.instance_offset = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] if z0 else 0)); c['size'] = [float(v) for v in hi - lo]; return c
def put(c, loc, rot=0, scale=1, col=None, tilt=(0, 0)):
    e = bpy.data.objects.new('i_' + c.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = loc; e.rotation_euler = (tilt[0], tilt[1], rot); e.scale = (scale,) * 3 if np.isscalar(scale) else scale
    (col or coll('scene')).objects.link(e); return e

def scatter(name, kinds, pts, rot, scale, pick, col=None):
    """Many instances: a cloud of points, each drawing one of the collections in kinds (Geometry Nodes)."""
    pts = np.asarray(pts, 'f4'); me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', pts.ravel())
    for k, t, d in (('rot', 'FLOAT_VECTOR', np.asarray(rot, 'f4')), ('sc', 'FLOAT', np.asarray(scale, 'f4')), ('pick', 'INT', np.asarray(pick, 'i4'))):
        a = me.attributes.new(k, t, 'POINT'); a.data.foreach_set('vector' if t == 'FLOAT_VECTOR' else 'value', d.ravel())
    o = bpy.data.objects.new(name, me); (col or coll('scene')).objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nd = lambda k, **kw: (lambda x: [setattr(x, a, b) for a, b in kw.items()] and x or x)(g.nodes.new(k)); L = g.links.new
    i, out, jn = nd('NodeGroupInput'), nd('NodeGroupOutput'), nd('GeometryNodeJoinGeometry')
    at = {k: nd('GeometryNodeInputNamedAttribute', data_type=t) for k, t in (('rot', 'FLOAT_VECTOR'), ('sc', 'FLOAT'), ('pick', 'INT'))}
    for k, x in at.items(): x.inputs['Name'].default_value = k
    for n, c in enumerate(kinds):
        ci = nd('GeometryNodeCollectionInfo', transform_space='ORIGINAL'); ci.inputs['Collection'].default_value = c; ci.inputs['Separate Children'].default_value = False
        eq = nd('FunctionNodeCompare', data_type='INT', operation='EQUAL'); L(at['pick'].outputs[0], eq.inputs['A'] if False else [s for s in eq.inputs if s.name == 'A' and s.type == 'INT'][0]); [s for s in eq.inputs if s.name == 'B' and s.type == 'INT'][0].default_value = n
        ip = nd('GeometryNodeInstanceOnPoints'); L(i.outputs[0], ip.inputs['Points']); L(eq.outputs[0], ip.inputs['Selection']); L(ci.outputs[0], ip.inputs['Instance'])
        er = nd('FunctionNodeEulerToRotation'); L(at['rot'].outputs[0], er.inputs[0]); L(er.outputs[0], ip.inputs['Rotation']); L(at['sc'].outputs[0], ip.inputs['Scale']); L(ip.outputs[0], jn.inputs[0])
    L(jn.outputs[0], out.inputs[0]); o.modifiers.new('scatter', 'NODES').node_group = g; return o

def light(kind, loc, power, col='#ffd2a1', size=.3, rot=None, sy=None, name='lamp', spread=None, shape=None, group='lamps', cam=False):
    d = bpy.data.lights.new(name, kind); d.energy = power; d.color = lin(col)[:3]
    if kind == 'AREA':
        d.shape = shape or ('RECTANGLE' if sy else 'DISK'); d.size = size
        if sy: d.size_y = sy
        if spread: d.spread = spread
    elif kind in ('POINT', 'SPOT'): d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot or (0, 0, 0); o.visible_camera = cam; o.visible_glossy = False; o['group'] = group; coll('lights').objects.link(o); return o
