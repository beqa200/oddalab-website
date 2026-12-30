"""The raw room becomes a home before the visitor's eyes. Everything that belongs to it comes in through the open glass door and
takes its place: first what the builders left goes out and the pipes draw back into the walls; stone slabs cover the back wall and
the doorway of the OddaLab mark is cut into them, ring after ring; plaster spreads over the concrete; the ceiling closes; the floor
is laid board by board; the lamps come on one after the other; cloth, rug, furniture and plants arrive.
A frame says how far it is with build=0..1; pose(p) puts every piece where it is at that moment."""
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector, Euler
from mathutils.bvhtree import BVHTree
import lib; from lib import *
from plan import *
Z = ZA; F = Z + .012; C = Z + CEIL; GONE = np.array((0, 0, -60.)); DOOR = np.array((8.5, -9.7, F + 1.5))
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1)); over = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)
S = {}

def labels(me):
    """Which vertices hang together, numbered in the order of their first face; and for every number its first face."""
    n = len(me.vertices); e = np.zeros(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); L = np.arange(n)
    while True:
        m = np.minimum(L[e[:, 0]], L[e[:, 1]]); M = L.copy(); np.minimum.at(M, e[:, 0], m); np.minimum.at(M, e[:, 1], m); M = M[M]
        if (M == L).all(): break
        L = M
    k = len(me.polygons); ls = np.zeros(k, 'i4'); me.polygons.foreach_get('loop_start', ls); v = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', v); u, first = np.unique(L[v[ls]], return_index=True); o = np.argsort(first); num = np.zeros(n, 'i4'); num[u[o]] = np.arange(len(u)); return num[L], first[o]
def rot(axis, a):
    """Turning matrices, one per row."""
    x, y, z = (axis / np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-9)).T; c, s = np.cos(a), np.sin(a); t = 1 - c
    return np.stack([np.stack([t * x * x + c, t * x * y - s * z, t * x * z + s * y], -1), np.stack([t * x * y + s * z, t * y * y + c, t * y * z - s * x], -1), np.stack([t * x * z - s * y, t * y * z + s * x, t * z * z + c], -1)], -2)
def clear(q, eye, half):
    """Nothing flies into the visitor's face: what comes too near passes beside him."""
    v = q - eye; l = np.maximum(np.linalg.norm(v, axis=1), 1e-6); R = .85 + np.minimum(half, 1.3) * 1.1; return eye + v * ((l ** 4 + R ** 4) ** .25 / l)[:, None]
class Way:
    """How each of n pieces travels: from `at` over `via` to its place, turning as it goes, and at the end straight on along `press` until it sits."""
    def __init__(s, n): s.n = n; s.t0 = np.zeros(n); s.t1 = np.ones(n); s.at = np.zeros((n, 3)); s.via = np.zeros((n, 3)); s.press = np.zeros((n, 3)); s.axis = np.tile((0, 0, 1.), (n, 1)); s.turn = np.zeros(n); s.grow = np.ones(n); s.out = np.zeros(n, bool); s.free = np.zeros(n, bool)
    def now(s, p, c):
        """Where the middle of each piece is, how it is turned, how large it is, and whether it is there at all."""
        k = np.clip((p - s.t0) / np.maximum(s.t1 - s.t0, 1e-6), 0, 1); there = np.where(s.out, k < 1, k > 0) | s.free; k = np.where(s.out, 1 - k, k); e = 1 - (1 - np.clip(k / .84, 0, 1)) ** 2.3; f = 1 - smooth((k - .62) / .38); T = c + s.press * f[:, None]
        e_ = e[:, None]; q = (1 - e_) ** 2 * s.at + 2 * e_ * (1 - e_) * s.via + e_ ** 2 * T; return q, rot(s.axis, s.turn * (1 - smooth(k / .80))), s.grow + (1 - s.grow) * smooth(k / .9), there, (k > 0) & (k < 1)
class Dyn:
    """A mesh in many pieces, each on its own way."""
    def __init__(s, ob, lab=None, group=None):
        me = ob.data; s.ob = ob; s.me = me; s.n = len(me.vertices); s.V = np.zeros(s.n * 3, 'f4'); me.vertices.foreach_get('co', s.V); s.V = s.V.reshape(-1, 3).astype('f8'); L, s.first = labels(me) if lab is None else (lab, np.arange(lab.max() + 1))
        if group is not None: g = np.array([group(i) for i in s.first]); u, inv = np.unique(g, return_inverse=True); L = inv[L]; s.names = u
        s.L = L; k = int(L.max()) + 1; cnt = np.bincount(L, minlength=k)[:, None]; s.c = np.stack([np.bincount(L, s.V[:, i], k) for i in range(3)], 1) / np.maximum(cnt, 1); s.lo = np.full((k, 3), 1e9); s.hi = -s.lo; np.minimum.at(s.lo, L, s.V); np.maximum.at(s.hi, L, s.V); s.w = Way(k); s.k = k; s.moving = np.zeros(k, bool); s.bend = None
    def pose(s, p, eye):
        V = s.V if s.bend is None else s.bend(p, s.V.copy()); q, R, g, there, s.moving = s.w.now(p, s.c); q = np.where(s.moving[:, None], clear(q, eye, .5 * (s.hi - s.lo).max(1)), q); X = np.einsum('nij,nj->ni', R[s.L], (V - s.c[s.L]) * g[s.L][:, None]) + q[s.L]; X[~there[s.L]] = GONE; s.X = X; s.me.vertices.foreach_set('co', X.astype('f4').ravel()); s.me.update()
def cut_grid(ob, xs, ys, axes=(0, 1), back=(0, 0, .014), gap=0.):
    """Cuts a flat surface into slabs along a grid, gives them a thickness, and says for each vertex which slab it belongs to."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for ax, vals in ((axes[0], xs), (axes[1], ys)):
        for v in vals:
            n = [0, 0, 0]; n[ax] = 1; o = [0, 0, 0]; o[ax] = v; r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=o, plane_no=n, dist=1e-5); bmesh.ops.split_edges(bm, edges=[g for g in r['geom_cut'] if isinstance(g, bmesh.types.BMEdge)])
    cell = lambda c: int(np.searchsorted(xs, c[axes[0]])) * 100 + int(np.searchsorted(ys, c[axes[1]]))
    lay = bm.verts.layers.int.new('slab')
    for f in bm.faces:
        for v in f.verts: v[lay] = cell(f.calc_center_median())
    ed = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=ed); bmesh.ops.translate(bm, vec=back, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]); bm.verts.index_update(); lab = np.array([v[lay] for v in bm.verts]); bm.to_mesh(ob.data); bm.free(); u, inv = np.unique(lab, return_inverse=True)
    ob.data.polygons.foreach_set('use_smooth', np.zeros(len(ob.data.polygons), bool)); ob.data.update()
    if gap:
        V = np.zeros(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        for k in range(len(u)): m = inv == k; c = (V[m].min(0) + V[m].max(0)) / 2; h = np.maximum((V[m].max(0) - V[m].min(0)) / 2, 1e-3); d = np.where(np.arange(3) == ({0, 1, 2} - set(axes)).pop(), 0, 1); V[m] = c + (V[m] - c) * (1 - d * gap / 2 / h)
        ob.data.vertices.foreach_set('co', V.ravel()); ob.data.update()
    return inv, u
def part(ap, keep, name, col):
    """A copy of some faces of the apartment. keep: bool per face. Also returns their old numbers."""
    me = ap.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~keep)[0]], context='FACES'); bm.to_mesh(me); bm.free(); me.name = name; o = bpy.data.objects.new(name, me); col.objects.link(o); return o, np.nonzero(keep)[0]

# ---------- the floor, board by board ----------
def parquet_mat():
    """Oak: every board has its own tone and its own piece of the grain."""
    s = N('boards'); uv = s.uv((1 / 1.3, 1 / 1.3)); t = A + '/tex/oak_veneer_01'; at = s.n('Attribute', attribute_name='tone'); q = s.n('SeparateColor', {0: at.outputs['Color']}); c = s.tex(t + '_d.jpg', uv).outputs[0]
    c = s.n('HueSaturation', {'Color': c, 'Saturation': .56, 'Value': s.math('MULTIPLY_ADD', q.outputs[0], .44, .74), 'Hue': s.math('MULTIPLY_ADD', q.outputs[1], .018, .490)}).outputs[0]; c = s.mix(1, c, lin('#f0dcc2'), 'MULTIPLY')
    r = s.math('ADD', s.math('MULTIPLY', s.tex(t + '_r.jpg', uv, True).outputs[0], .42), s.math('MULTIPLY_ADD', q.outputs[2], .10, .12), clamp=True); nm = s.n('NormalMap', {'Color': s.tex(t + '_n.jpg', uv, True).outputs[0], 'Strength': .55}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': nm, 'Specular IOR Level': .45}).outputs[0])
def clip(P, Q):
    """The part of the polygon P inside the convex polygon Q (both counter-clockwise)."""
    for a, b in zip(Q, np.roll(Q, -1, 0)):
        if len(P) < 3: return P
        d = (b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0]); o = []
        if (d >= 0).all(): continue
        for i in range(len(P)):
            j = (i + 1) % len(P)
            if d[i] >= 0: o.append(P[i])
            if (d[i] >= 0) != (d[j] >= 0): o.append(P[i] + (P[j] - P[i]) * d[i] / (d[i] - d[j]))
        P = np.array(o).reshape(-1, 2)
    return P
def boards(col, L=.90, W=.15, x0=-1.46):
    """A herringbone floor of real boards for the open rooms: one mesh, a number for each board."""
    Q, _, _ = rrect(inset=.10, step=.5); Q = clip(Q, np.array([(x0, -20), (30, -20), (30, .58), (x0, .58)], 'f8')); r = np.random.default_rng(6); V, fs, uvs, lab, tone, n, k = [], [], [], [], [], 0, 0; c45 = math.sqrt(.5); lo, hi = Q.min(0) - 1, Q.max(0) + 1; mid = (lo + hi) / 2; T_ = .014
    for m in range(-14, 15):
        for j in range(-140, 141):
            for ax, (u0, v0) in ((0, (m * 2 * L + j * W, j * W)), (1, (m * 2 * L + j * W + L, j * W + W - L))):
                w, h = (L, W) if ax == 0 else (W, L); R_ = np.array([(u0, v0), (u0 + w, v0), (u0 + w, v0 + h), (u0, v0 + h)]); G = np.stack([(R_[:, 0] - R_[:, 1]) * c45, (R_[:, 0] + R_[:, 1]) * c45], 1) + mid
                if (G.max(0) < lo).any() or (G.min(0) > hi).any(): continue
                P = clip(G, Q)
                if len(P) < 3: continue
                ar = .5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1)))
                if ar < 1e-3: continue
                c = P.mean(0); d = (G[1] - G[0]) if ax == 0 else (G[3] - G[0]); d = d / np.linalg.norm(d); e = np.array((-d[1], d[0])); q = np.stack([(P - c) @ e, (P - c) @ d], 1); rad = np.linalg.norm(P - c, axis=1, keepdims=True); I = P - (P - c) / rad * .0016 * 1.4; o = r.uniform(0, 9, 2); N_ = len(P); up = r.uniform(-.0003, .0003)
                V.append(np.r_[np.c_[I, np.full(N_, F + .001 + up)], np.c_[P, np.full(N_, F - .0002 + up)], np.c_[P, np.full(N_, F + .001 - T_)]]); a = list(range(n, n + N_)); b = list(range(n + N_, n + 2 * N_)); g = list(range(n + 2 * N_, n + 3 * N_)); uv = (q + o).tolist(); fs.append(a); uvs.append(uv); fs.append(g[::-1]); uvs.append(uv[::-1])
                for i in range(N_): i2 = (i + 1) % N_; fs += [[b[i], b[i2], a[i2], a[i]], [g[i], g[i2], b[i2], b[i]]]; uvs += [[uv[i], uv[i2], uv[i2], uv[i]]] * 2
                lab += [k] * (3 * N_); tone += [(r.beta(2.2, 2.2), r.random(), r.random(), 1)] * (3 * N_); n += 3 * N_; k += 1
    me = bpy.data.meshes.new('boards'); V = np.concatenate(V); ln = np.array([len(f) for f in fs]); li = np.concatenate([np.array(f) for f in fs]).astype('i4'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('use_smooth', np.zeros(len(ln), bool)); me.materials.append(parquet_mat())
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.concatenate([np.array(x, 'f4') for x in uvs]).ravel()); t = me.attributes.new('tone', 'FLOAT_COLOR', 'POINT'); t.data.foreach_set('color', np.array(tone, 'f4').ravel()); me.update(calc_edges=True); o = bpy.data.objects.new('boards', me); col.objects.link(o); return o, np.array(lab)

# ---------- plaster that spreads over the concrete ----------
def plaster_mat(src):
    """The finished wall, but only as far as the plaster has come: wet and dark where it is fresh, with the marks of the trowel."""
    mt = src.copy(); mt.name = 'plaster'; nt = mt.node_tree; nd = lambda k, **kw: (lambda x: [setattr(x, a, b) for a, b in kw.items()] and x or x)(nt.nodes.new('ShaderNode' + k)); K = nt.links.new
    def m(op, a, b=0., c=0., cl=False):
        x = nd('Math', operation=op, use_clamp=cl)
        for i, v in enumerate((a, b, c)): K(v, x.inputs[i]) if hasattr(v, 'links') else setattr(x.inputs[i], 'default_value', v)
        return x.outputs[0]
    pos = nd('NewGeometry').outputs['Position']; sp = nd('SeparateXYZ'); K(pos, sp.inputs[0]); t = nd('Value'); t.name = 'far'; big = nd('TexNoise'); big.inputs['Scale'].default_value = 1.1; big.inputs['Detail'].default_value = 5; big.inputs['Roughness'].default_value = .62; K(pos, big.inputs['Vector']); st = nd('Mapping'); st.inputs['Scale'].default_value = (2.2, 1, 9); K(pos, st.inputs[0]); fine = nd('TexNoise'); fine.inputs['Scale'].default_value = 1.6; fine.inputs['Detail'].default_value = 6; K(st.outputs[0], fine.inputs['Vector'])
    d = m('ADD', m('ABSOLUTE', m('SUBTRACT', sp.outputs[0], 10.8)), m('MULTIPLY', m('SUBTRACT', sp.outputs[2], Z), .35)); d = m('ADD', d, m('ADD', m('MULTIPLY', m('SUBTRACT', big.outputs[0], .5), 2.6), m('MULTIPLY', m('SUBTRACT', fine.outputs[0], .5), .9))); g = m('SUBTRACT', t.outputs[0], d); hole = m('MULTIPLY', m('LESS_THAN', m('ABSOLUTE', m('SUBTRACT', sp.outputs[0], 15.15)), .55), m('LESS_THAN', sp.outputs[2], Z + 2.5)); there = m('GREATER_THAN', m('SUBTRACT', g, m('MULTIPLY', hole, 1e3)), 0.); wet = m('SUBTRACT', 1, m('DIVIDE', g, 1.5), cl=True)
    out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'); pb = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); bc, ro, nm = pb.inputs['Base Color'], pb.inputs['Roughness'], pb.inputs['Normal']
    mx = nd('Mix', data_type='RGBA', blend_type='MULTIPLY'); K(wet, mx.inputs[0]); K(bc.links[0].from_socket, mx.inputs[6]); mx.inputs[7].default_value = (.60, .56, .52, 1); K(mx.outputs[2], bc)
    rr = m('MULTIPLY_ADD', wet, -.45, .80); K(rr, ro); bp = nd('Bump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .012; K(m('ADD', m('MULTIPLY', fine.outputs[0], m('MULTIPLY_ADD', wet, .9, .1)), m('MULTIPLY', m('MINIMUM', m('MULTIPLY', g, 14), 1), .6)), bp.inputs['Height'])
    if nm.links: K(nm.links[0].from_socket, bp.inputs['Normal'])
    K(bp.outputs[0], nm); tr = nd('BsdfTransparent'); ms = nd('MixShader'); K(there, ms.inputs[0]); K(tr.outputs[0], ms.inputs[1]); K(pb.outputs[0], ms.inputs[2]); K(ms.outputs[0], out.inputs[0]); S['far'] = t; return mt

# ---------- everything together ----------
def prepare(ap, sec, cen, room, first):
    """ap: the apartment's one mesh; sec: which faces belong to which part of it; cen: their middles; room: what stage.py has made; first: where the parts begin."""
    col = bpy.data.collections.new('build'); bpy.context.scene.collection.children.link(col); r = np.random.default_rng(3); D = []; names = [m.name for m in ap.data.materials]; mi = np.zeros(len(cen), 'i4'); ap.data.polygons.foreach_get('material_index', mi); idx = np.arange(len(cen)); rng = lambda a, b: (idx >= a) & (idx < b)
    door = lambda n, s=.5, z=0: DOOR + np.c_[r.choice([-1, 1], n) * r.uniform(1.3, 2.3, n), r.uniform(-1.2, .2, n), r.uniform(-.8, .9, n) + z]     # to the left and to the right of the visitor
    def add(o, **k): d = Dyn(o, **k); D.append(d); return d
    # the stone of the back wall, in slabs, and the doorway in its middle
    stone = mi == names.index('travertine_in'); wall, _ = part(ap, sec['shell'] & (cen[:, 1] > .0999) & (cen[:, 1] < .1001) & stone & rng(first['shell'], first['shell'] + 56), 'b_stone', col); xs = np.array([8.2 + 5.2 * k / 4 for k in (1, 2, 3)]); zs = np.array([Z + 1.04, Z + 2.07]); lab, u = cut_grid(wall, xs, zs, (0, 2), (0, .035, 0), .003); d = add(wall, lab=lab); w = d.w; n = d.k; cx, cz = d.c[:, 0], d.c[:, 2]; order = .5 * (cx - 8.2) / 5.2 + .5 * (cz - Z) / 3.1; w.t0 = .095 + .095 * order; w.t1 = w.t0 + .10; w.at = door(n, .5, .4); w.via = np.c_[cx * .7 + 2.4, np.full(n, -4.2), cz + .5]; w.press = np.tile((0, -.42, 0), (n, 1)); w.axis = np.c_[r.normal(0, .5, n), r.normal(0, .3, n), np.ones(n)]; w.turn = r.uniform(1.2, 2.2, n) * r.choice([-1, 1], n)
    ring, _ = part(ap, rng(first['shell'] + 56, first['shell'] + 841), 'b_doorway', col); d = add(ring, lab=np.zeros(len(ring.data.vertices), 'i4')); w = d.w; w.t0[:] = .155; w.t1[:] = .26; w.at = DOOR[None] + (0, -.6, .3); w.via = np.array([[10.0, -4.0, F + 1.9]]); w.press = np.array([[0, -.5, 0]]); w.axis = np.array([[.2, .1, 1.]]); w.turn[:] = -1.5; lev = np.round((d.V[:, 1] - .10) / .055).astype(int)
    def carve(p, V): V[:, 1] = .10 + .055 * np.stack([smooth(over(.265 + .017 * i, .300 + .017 * i, p)) for i in range(7)] + [np.zeros(1)[0]] * 1)[None, :7].cumsum(1)[0][np.clip(lev - 1, 0, 6)] * (lev > 0); return V
    d.bend = carve; d.c[:] = (10.8, .10, F + 1.51)
    side, _ = part(ap, rng(first['shell'] + 841, first['shell'] + 853), 'b_returns', col); d = add(side); d.w.t0[:] = .20; d.w.t1[:] = .30; d.w.at = d.c + (0, .55, 0); d.w.via = d.c + (0, .3, 0)
    # plaster on the walls beside it
    o, _ = part(ap, sec['shell'] & (mi == names.index('limewash')), 'b_plaster', col); V = np.zeros(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); V[(np.abs(V[:, 1] - .5) < .001)] -= (0, .006, 0); o.data.vertices.foreach_set('co', V.ravel()); k = [m.name for m in o.data.materials].index('limewash'); o.data.materials[k] = plaster_mat(o.data.materials[k]); S['plaster'] = o
    o, old = part(ap, sec['shell'] & ~stone & (mi != names.index('limewash')), 'b_joinery', col); d = add(o); w = d.w; n = d.k; near = d.c[:, 0] > 5; w.t0 = np.where(near, .47 + .02 * np.arange(n) / n, .40); w.t1 = w.t0 + .09; w.at = np.where(near[:, None], door(n), d.c + (0, 0, -3)); w.via = np.where(near[:, None], np.c_[d.c[:, 0] * .8 + 1.5, np.full(n, -4.), np.full(n, F + 1.6)], d.c + (0, 0, -1)); w.press = np.where(near[:, None], (0, -.3, 0), 0); w.turn = np.where(near, 1.4, 0)
    # the ceiling closes plate by plate; then the small lamps
    o, _ = part(ap, rng(1, 2), 'b_ceiling', col); lab, u = cut_grid(o, np.arange(-14.4, 17, 2.4), np.arange(-7.2, 8, 1.2), (0, 1), (0, 0, .013)); d = add(o, lab=lab); w = d.w; n = d.k; x, y = d.c[:, 0], d.c[:, 1]; seen = (x > 3) & (y < .7); order = np.where(seen, .75 * np.clip((x - 4) / 12, 0, 1) + .25 * np.clip((.5 - y) / 9, 0, 1), 0); w.t0 = np.where(seen, .20 + .17 * order, .1); w.t1 = w.t0 + np.where(seen, .085, .01); w.at = np.c_[8.5 + (x - 9) * .25, np.full(n, -11.5), np.full(n, C - .42)]; w.via = np.c_[8.5 + (x - 9) * .8, np.full(n, -6.), np.full(n, C - .40)]; w.press = np.tile((0, 0, -.24), (n, 1)); w.axis = np.c_[np.ones(n), r.normal(0, .5, n), r.normal(0, .2, n)]; w.turn = r.uniform(.10, .30, n)
    o, old = part(ap, sec['ceiling'], 'b_lamps', col); d = add(o); w = d.w; n = d.k; small = d.hi[:, 0] - d.lo[:, 0] < .2; seen = d.c[:, 0] > 5; t = .405 + .012 * np.round(d.c[:, 0] - 5) + .02 * (d.c[:, 1] < -4); w.t0 = np.where(small & seen, t, .22 + .1 * np.clip(-d.c[:, 1] / 4, 0, 1)); w.t1 = w.t0 + np.where(small, .02, .06); w.at = d.c + np.where(small[:, None], (0, 0, .06), (0, 0, .36)); w.via = d.c + np.where(small[:, None], (0, 0, .03), (0, 0, .2)); S['down'] = lambda q: .425 + .012 * round(q.x - 5) + .02 * (q.y < -4) if q.x > 5 else .4
    # the floor
    d = Dyn(twin(S['boards'], col), lab=S['board_no']); D.append(d); w = d.w; n = d.k; x, y = d.c[:, 0], d.c[:, 1]; far = np.hypot(x - 6.2, (y - .6) * 1.0); far = np.where(x < 5, 1.2 + (5 - x) * .25, far); far = far / 13.5 + r.normal(0, .005, n); w.t0 = .32 + .235 * np.clip(far, 0, 1.05); w.t1 = w.t0 + .115 + r.uniform(0, .01, n); side_ = np.where(np.sin(x * 2.1 + y * 1.3) + r.normal(0, .5, n) > 0, 1, -1)       # two streams, one on each side of the visitor
    w.at = np.c_[8.4 + side_ * (1.0 + .12 * np.abs(y) + r.uniform(0, .25, n)), -10.6 + .1 * y, F + .35 + .08 * (x - 6) + r.uniform(0, .4, n)]; w.via = np.c_[.55 * x + 3.8 + side_ * .6, .45 * y - 3.2, F + 1.25 + .22 * np.sin(x * .9) + r.uniform(-.08, .08, n)]; w.press = np.c_[np.zeros((n, 2)), .55 + .18 * np.sin(far * 21) + r.uniform(-.04, .04, n)]
    v = np.stack([x - 6.2, y - .6], 1); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-6; w.axis = np.c_[-v[:, 1], v[:, 0], np.zeros(n)] + r.normal(0, .10, (n, 3)); w.turn = 2.7 + .5 * np.sin(far * 13) + r.normal(0, .12, n)      # all turn over the same way, one after the other: a wave runs through the room
    # the kitchen behind rises from the floor, and so do the oak slats of the partition
    o, _ = part(ap, sec['kitchen'], 'b_kitchen', col); d = add(o); w = d.w; n = d.k; w.t0 = .24 + .20 * np.clip((6 - d.c[:, 0]) / 7.5, 0, 1) + .05 * np.clip((d.c[:, 2] - F) / 3, 0, 1); w.t1 = w.t0 + .10; w.at = d.c - (0, 0, 3.3); w.via = d.c - (0, 0, 1.2)
    slat = sec['living'] & (np.abs(cen[:, 0] - 6.045) < .06); o, _ = part(ap, slat, 'b_slats', col); d = add(o); w = d.w; n = d.k; w.t0 = .235 + .075 * (.45 - d.c[:, 1]) / 2.1; w.t1 = w.t0 + .06; w.at = d.c - (0, 0, 3.2); w.via = d.c - (0, 0, .9)
    # ---- the living room. Which faces make one thing; when it comes; how ----
    f0 = first['living']; T = dict(seat1=(6111, 16553), seat2=(16553, 26995), seat3=(26995, 37437), base=(37437, 47879), back=(47879, 79921), p1=(79921, 81577), p2=(81577, 83233), p3=(83233, 84889), p4=(84889, 86545), table1=(86545, 86905), table2=(86905, 87185), bowl=(87185, 87473), book1=(87473, 87527), book2=(87527, 87581), book3=(87581, 87635), lamp=(87635, 88003), side=(88003, 88243), light=(88243, 88591), shelf=(88591, 88645), foot1=(88645, 88699), foot2=(88699, 88753), art=(88753, 88970)); key = list(T)
    def which(i): return next(k for k, (a, b) in T.items() if a <= i < b)
    keep = sec['living'] & ~slat & ~rng(f0, 6111); o, old = part(ap, keep, 'b_things', col); d = add(o, group=lambda i: key.index(which(old[i]))); w = d.w; P = dict(foot1=(.50, .08, (0, 0, .3), 0), foot2=(.505, .08, (0, 0, .3), 0), shelf=(.52, .08, (0, 0, .35), .8), art=(.535, .08, (0, -.35, 0), 1.2), lamp=(.60, .085, (0, 0, .2), 2.), base=(.665, .09, (0, 0, .16), -1.2), back=(.69, .095, (0, 0, .22), -1.3), seat3=(.715, .085, (0, 0, .4), 1.), seat2=(.73, .085, (0, 0, .4), 1.1), seat1=(.745, .085, (0, 0, .4), 1.2), table1=(.775, .085, (0, 0, .45), 3.), table2=(.795, .085, (0, 0, .5), -3.), p4=(.805, .08, (0, 0, .6), 3.6), p3=(.82, .08, (0, 0, .6), -3.4), p2=(.835, .08, (0, 0, .6), 3.2), p1=(.85, .08, (0, 0, .6), -3.6), side=(.80, .08, (0, 0, .35), 2.), light=(.86, .08, (0, 0, .3), 1.5), bowl=(.87, .075, (0, 0, .4), 4.), book1=(.875, .07, (0, 0, .35), 2.), book2=(.89, .07, (0, 0, .4), -2.4), book3=(.905, .07, (0, 0, .45), 2.6))
    for k, nm in enumerate(d.names): t0, dt, pr, tn = P[key[nm]]; w.t0[k], w.t1[k], w.press[k], w.turn[k] = t0, t0 + dt, pr, tn; low = key[nm] in ('base', 'back', 'seat1', 'seat2', 'seat3', 'table1', 'table2', 'side'); w.at[k] = (8.6 + r.normal(0, .25), -10.6, F + (.7 if low else 1.4)); w.via[k] = (.5 * d.c[k, 0] + 4.6, -6.8, F + (1.0 if low else 1.9)); w.axis[k] = (0, 0, 1) if low or key[nm] in ('light', 'lamp') else (r.normal(0, .5), r.normal(0, .5), 1)
    S['rug'] = rug(col, bpy.data.materials['rug'])
    # what stands on the terrace glides along it; the rooms that are not in sight are simply there
    o, old = part(ap, sec['terrace'], 'b_terrace', col); tc = np.array([(12.6, -10.05), (14.35, -9.0), (-9.0, -10.1), (13.5, -10.0)]); d = Dyn(o); g = np.array([np.argmin(np.hypot(*(tc - c[:2]).T)) for c in d.c]); lab = g[d.L]; u, lab = np.unique(lab, return_inverse=True); d = add(o, lab=lab); n = d.k; w = d.w; w.t0 = .50 + .03 * np.arange(n); w.t1 = w.t0 + .1; w.at = np.c_[np.full(n, 3.0), np.full(n, -10.4), np.full(n, Z + .6)]; w.via = np.c_[np.full(n, 8.), np.full(n, -10.3), np.full(n, Z + .6)]; w.press = np.tile((0, 0, .1), (n, 1)); w.turn = np.full(n, 1.2)
    o, _ = part(ap, sec['dining'] | sec['bedroom'], 'b_rest', col); S['rest'] = [o]
    # ---- downloaded things and pots, cloth ----
    S['things'] = []; TH = {'chair0': (.755, .10, 3.4), 'chair1': (.785, .10, -3.2), 'tree': (.63, .20, 1.6), 'vase': (.60, .075, 2.), 'leaf': (.665, .14, .8), 'palm': (.60, .16, 1.2)}
    for o in room['things']:
        if o.name in ('curtains', 'pots'): continue
        nm = o.name; k = ('chair1' if nm.endswith('.001') else 'chair0') if 'lounge' in nm else 'tree' if 'island_tree' in nm else 'vase' if 'ceramic_vase' in nm else 'leaf' if 'searsia' in nm and nm.endswith('.002') else 'palm' if 'leaves_d' in nm else None
        if k: S['things'].append((o, k, TH[k], o.matrix_world.copy() if o.matrix_world.translation.length > 1 else Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)))
        else: S['rest'].append(o)
    pots = next(o for o in room['things'] if o.name == 'pots'); d = Dyn(twin(pots, col)); D.append(d); n = d.k; w = d.w; w.t0 = np.where(d.c[:, 0] > 14, .585, .565); w.t1 = w.t0 + .085; w.at = np.tile((8.6, -10.6, F + .9), (n, 1)); w.via = np.c_[.5 * d.c[:, 0] + 4.4, np.full(n, -6.5), np.full(n, F + 1.3)]; w.press = np.tile((0, 0, .25), (n, 1)); w.turn = np.full(n, 2.5)
    cu = next(o for o in room['things'] if o.name == 'curtains'); S['cloth'] = drapes(twin(cu, col))
    # ---- what goes: the builders' things, pipes, trays, studs ----
    raw = next(o for o in room['raw'] if o.name == 'raw_shell'); d = Dyn(raw); S['raw_faces'] = d.first; D.append(d); w = d.w; n = d.k; w.out[:] = True; big = (d.hi - d.lo).max(1) > 6; x, y, z = d.c.T; high = z > C - .35; inwall = (y > .40) & ~big; stud = (np.abs(x - 6.04) < .08) & (y > -1.7)
    fixed = (big & ~high) | (d.lo[:, 1] > .49) & (d.hi[:, 2] - d.lo[:, 2] > 2) & (x > 14) | (np.abs(x + 1.5) < .3) & (d.hi[:, 2] - d.lo[:, 2] > 2) | (x < -9); flat = (d.hi[:, 2] - d.lo[:, 2] < .001) & big; fixed |= flat; w.free = fixed; w.t0 = np.full(n, 2.); w.t1 = np.full(n, 3.); w.at = d.c.copy(); w.via = d.c.copy()
    def go(m, t0, dt, at, via, turn=0): w.t0[m] = t0[m] if np.ndim(t0) else t0; w.t1[m] = w.t0[m] + dt; w.at[m] = at[m]; w.via[m] = via[m]; w.turn[m] = turn[m] if np.ndim(turn) else turn
    go(high & ~fixed, .055 + .05 * np.clip((x + 2) / 18, 0, 1), .07, d.c + (0, 0, .5), d.c + (0, 0, .2)); go(inwall & ~fixed & ~high, .045 + .06 * np.clip((x - 7) / 9, 0, 1), .06, d.c + (0, .16, 0), d.c + (0, .08, 0)); go(stud & ~fixed, .20 + .03 * (.5 - y), .06, d.c + (0, 0, 3.4), d.c + (0, 0, 1.))
    loose = ~(fixed | high | inwall | stud); i = np.cumsum(loose); go(loose, .008 + .060 * i / max(i.max(), 1), .085, door(n, .6), np.c_[.5 * x + 4.3, np.full(n, -4.6), np.full(n, F + 1.7)], r.uniform(1.5, 3.5, n)); w.axis[loose] = np.c_[r.normal(0, .5, loose.sum()), r.normal(0, .5, loose.sum()), np.ones(loose.sum())]; w.press[loose] = (0, 0, .25)
    S['tools'] = [(o, i, Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)) for i, o in enumerate(o for o in room['raw'] if o.instance_type == 'COLLECTION')]
    S.update(D=D, col=col, room=room); return S
def twin(o, col): q = o.copy(); q.data = o.data.copy(); q.name = 'b_' + o.name; col.objects.link(q); return q

def rug(col, mt, x0=8.1, x1=14.4, y0=-6.9, y1=-2.2, h=.022):
    """A rug that comes as a roll and is rolled out."""
    n = 460; s = np.linspace(0, x1 - x0, n); m = Mesh(); ys = np.linspace(y0, y1, 5); X, Y = np.meshgrid(x0 + s, ys, indexing='ij'); up, lo = np.stack([X, Y, X * 0 + F + h], -1), np.stack([X, Y, X * 0 + F], -1); uv = np.stack([X * .37 + 1.3 + (X - x0), Y], -1); m.grid(up, uv, mt, True); m.grid(lo[:, ::-1], uv[:, ::-1], mt, True)
    for j in (0, -1): e = np.stack([lo[:, j], up[:, j]], 1); m.grid(e if j else e[::-1], np.zeros((n, 2, 2)) + .3, mt, True)
    for i in (0, -1): e = np.stack([lo[i], up[i]], 1); m.grid(e[::-1] if i else e, np.zeros((5, 2, 2)) + .3, mt, True)
    o = m.make('b_rug', col); V = np.zeros(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype('f8'); L = x1 - x0; r0 = .035
    def pose(p):
        o.hide_render = p < .565
        if p < .565: return
        a = 1 - (1 - over(.565, .615, p)) ** 2; k = smooth(over(.605, .69, p)); xr = k * L; s = V[:, 0] - x0; z = V[:, 2] - F; R = lambda s: np.sqrt(np.maximum(L - s, 0) * h / math.pi + r0 * r0); Ro = R(np.array(xr)); rad = R(s); th = 2 * math.pi * (Ro - rad) / h; q = rad - z; X = V.copy(); on = s > xr; X[on, 0] = x0 + xr + np.sin(th[on]) * q[on]; X[on, 2] = F + Ro - np.cos(th[on]) * q[on]
        if a < 1:                                        # the roll comes in through the door
            c = np.array((x0, (y0 + y1) / 2, F + Ro)); g = (1 - a); ang = 1.45 * smooth(g); Y = X - c; X = np.stack([Y[:, 0] * math.cos(ang) - Y[:, 1] * math.sin(ang), Y[:, 0] * math.sin(ang) + Y[:, 1] * math.cos(ang), Y[:, 2]], 1) + c + np.array((-.2 * g, -7.6 * g, 1.1 * math.sin(math.pi * min(1, g * 1.05))))
        o.data.vertices.foreach_set('co', X.astype('f4').ravel()); o.data.update()
    return pose
def drapes(o):
    """The cloth at the windows is drawn along its rail."""
    P, nn, sp = rrect(inset=.30, step=.05); me = o.data; V = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype('f8'); L, first = labels(me); from mathutils.kdtree import KDTree
    kd = KDTree(len(P)); [kd.insert((*q, 0), i) for i, q in enumerate(P)]; kd.balance(); ix = np.array([kd.find((x, y, 0))[1] for x, y, _ in V]); T = np.stack([-nn[:, 1], nn[:, 0]], 1); s = sp[ix] + ((V[:, :2] - P[ix]) * T[ix]).sum(1); d = ((V[:, :2] - P[ix]) * nn[ix]).sum(1); k = L.max() + 1; c = np.array([V[L == i].mean(0) for i in range(k)]); lo = np.array([s[L == i].min() for i in range(k)]); hi = np.array([s[L == i].max() for i in range(k)]); park = sp[np.argmin(np.hypot(P[:, 0] - 16.7, P[:, 1] - 1.6))]
    def pose(p):
        X = V.copy()
        for i in range(k):
            m = L == i; x = c[i, 0]
            if x < 2: continue
            t = dict(a=(.50, .60), b=(.53, .68), c=(.49, .60))['c' if x > 15 else 'b' if x > 9 else 'a']; e = smooth(over(*t, p)); q = 1 - e
            if e <= 0: X[m] = GONE; continue
            if x > 9: a = park if x < 15 else hi[i]; w = .25 + .75 * e; u = a + (hi[i] - a) * e - (hi[i] - s[m]) * w     # from the corner behind
            else: a = lo[i] - 3.2; u = a + (lo[i] - a) * e + (s[m] - lo[i]) * (.25 + .75 * e)
            X[m, 0] = np.interp(u, sp, P[:, 0]) + np.interp(u, sp, nn[:, 0]) * d[m]; X[m, 1] = np.interp(u, sp, P[:, 1]) + np.interp(u, sp, nn[:, 1]) * d[m]
        me.vertices.foreach_set('co', X.astype('f4').ravel()); me.update()
    return pose
def travel(M, t0, dt, turn, p, low=.9, press=.3, grow=False, out=False, axis=(0, 0, 1)):
    """The same way for a whole object."""
    c = np.array(M.translation)[None]; w = Way(1); w.t0[:] = t0; w.t1[:] = t0 + dt; w.out[:] = out; w.at = np.array([(8.6, -10.7, F + low)]); w.via = np.array([(.5 * c[0, 0] + 4.5, -6.6, F + low + .5)]); w.press = np.array([(0, 0, press)]); w.turn[:] = turn; w.axis = np.array([axis], 'f8')
    if grow: k = over(t0, t0 + dt, p); g = 1 - (1 - k) ** 2.4; return M @ Matrix.Rotation(turn * (1 - g), 4, 'Z') @ Matrix.Scale(max(g, 1e-3), 4), k > 0
    q, R, g, there, _ = w.now(p, c); return Matrix.Translation(Vector(q[0])) @ Matrix(R[0].tolist()).to_4x4() @ Matrix.Translation(-Vector(c[0])) @ M, bool(there[0])
def pose(p, eye):
    """The room at the moment p, seen from eye."""
    eye = np.array(eye, 'f8'); [d.pose(p, eye) for d in S['D']]
    S['rug'](p); S['cloth'](p); S['far'].outputs[0].default_value = -2.5 + 11.5 * float(over(.13, .36, p)); S['plaster'].hide_render = p < .12; [setattr(o, 'hide_render', p < .5) for o in S['rest']]
    for o, k, (t0, dt, tn), M in S['things']: m, there = travel(M, t0, dt, tn, p, grow=k in ('tree', 'leaf', 'palm')); o.matrix_world = m; o.hide_render = not there
    for o, i, M in S['tools']: m, there = travel(M, .010 + .006 * i, .09, 1.6 + .37 * (i % 5) * (-1) ** i, p, 1.3, .25, out=True, axis=(.3 * math.sin(i), .3 * math.cos(i * 2), 1)); o.matrix_world = m; o.hide_render = not there
    def on(t, dt=.018): k = float(over(t, t + dt, p)); return k * (1 if k >= 1 or k <= 0 else .55 + .45 * math.sin(k * 23))      # a lamp flickers once when it comes on
    for l in S['room']['L']:
        nm = l.name.split('.')[0]; l['on'] = on(S['down'](l.location)) if nm == 'down' else on({'niche': .40, 'wash': .385, 'niche_line': .43, 'island_line': .45, 'lantern': .52, 'floor_lamp': .69, 'table_lamp': .945}.get(nm, .5)); l.hide_render = l['on'] <= 0
    for l in S['room']['work']: l['on'] = 1 - float(smooth(over(.16, .40, p))); l.hide_render = l['on'] <= 0
def rest():
    """Everything back in its place, for the pictures in which nothing moves."""
    for o, k, _, M in S['things']: o.matrix_world = M
    for o, i, M in S['tools']: o.matrix_world = M; o.hide_render = False
    d = next(d for d in S['D'] if d.ob.name == 'raw_shell'); d.me.vertices.foreach_set('co', d.V.astype('f4').ravel()); d.me.update()
    for l in S['room']['L'] + S['room']['work']: l['on'] = 1.
def shade():
    """What is on its way, for the sunbeams in the air: their shadows cut through the light."""
    V, Fq, n = [], [], 0
    for d in S['D']:
        m = d.moving[d.L]
        if not m.any() or d.ob.name == 'raw_shell' and not d.moving.any(): continue
        ls = np.zeros(len(d.me.polygons), 'i4'); d.me.polygons.foreach_get('loop_start', ls); lv = np.zeros(len(d.me.loops), 'i4'); d.me.loops.foreach_get('vertex_index', lv); keep = np.nonzero(m[lv[ls]])[0]
        if len(keep) > 60000: continue
        V += d.X.tolist(); Fq += [[v + n for v in d.me.polygons[int(i)].vertices] for i in keep]; n += d.n
    return BVHTree.FromPolygons(V, Fq) if Fq else None
