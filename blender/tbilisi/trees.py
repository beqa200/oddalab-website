"""Broad-leaved trees. The branches grow towards the light inside a crown of clumps (space colonisation), their thickness follows from what they
carry; the leaves are photographed twigs of Poly Haven (CC0), set at every thin branch. Each tree is one mesh, in three grades: for close by, for
the slopes, for the far woods."""
from base import *
from scipy.spatial import cKDTree
TW = {}
def twigs(asset, names):
    """The twigs as arrays: points, corners, corners of each face, UV. They grow along +y from the origin, their upper side is +z."""
    k = asset + names[0]
    if k not in TW:
        with bpy.data.libraries.load(f'{A}/models/{asset}/{asset}.blend') as (a, b): b.objects = list(names)
        R_ = []
        for o in b.objects:
            me = o.data; v = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); l = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', l); n = np.zeros(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', n); u = np.zeros(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', u); mi = np.zeros(len(me.polygons), 'i4'); me.polygons.foreach_get('material_index', mi); leaf = np.array(['leaves' in m.name for m in me.materials])[mi]; R_.append((v.reshape(-1, 3), l, n, u.reshape(-1, 2), leaf)); bpy.data.objects.remove(o)
        TW[k] = R_
    return TW[k]
SETS = dict(lime=('tree_small_02', 'tree_small_02_leaves_%s_LOD%d', 'abcd', 'tree_small_02_leaves'), oak=('island_tree_01', 'island_tree_01_leaves_%s_LOD%d', 'abc', 'island_tree_01_leaves'))
def leafmat(name, kind, hue=.5, sat=1., val=1., trans=.42, rough=1., q=.5):
    """The photographed leaf: its own colour and surface, light through it, every twig and every tree a little different."""
    asset, _, _, tex = SETS[kind]; s = N(name); M_ = s.math; uv = s.n('TexCoord').outputs['UV']; p = f'{A}/models/{asset}/textures/{tex}_%s_1k.png'; c = s.n('TexImage', {'Vector': uv}, image=img(p % 'diff')).outputs[0]; ro = s.n('TexImage', {'Vector': uv}, image=img(p % 'rough', True)).outputs[0]; nm = s.n('NormalMap', {'Color': s.n('TexImage', {'Vector': uv}, image=img(p % 'nor_gl', True)).outputs[0], 'Strength': .8}).outputs[0]
    o = s.n('ObjectInfo').outputs['Random']; r = s.n('Attribute', attribute_name='q').outputs['Fac']; c = s.n('HueSaturation', {'Color': c, 'Hue': M_('ADD', M_('MULTIPLY_ADD', o, .030, hue - .015), M_('MULTIPLY', M_('SUBTRACT', r, .5), .025 * q * 2)), 'Saturation': M_('MULTIPLY_ADD', M_('FRACT', M_('MULTIPLY', o, 9.1)), .22 * sat, .89 * sat), 'Value': M_('MULTIPLY', M_('MULTIPLY_ADD', r, q, val * (1 - q / 2)), M_('MULTIPLY_ADD', M_('FRACT', M_('MULTIPLY', o, 5.3)), .3, .85))}).outputs[0]
    d = s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': M_('MULTIPLY', ro, rough), 'Specular IOR Level': .45, 'Normal': nm}).outputs[0]; t = s.n('HueSaturation', {'Color': c, 'Hue': .488, 'Saturation': 1.12, 'Value': 1.65}).outputs[0]; return s.done(s.n('MixShader', {0: trans, 1: d, 2: s.n('BsdfTranslucent', {0: t}).outputs[0]}).outputs[0])
def profile(t, form):
    """How wide the crown is at height t (0 its foot, 1 its top), as a share of its greatest width."""
    a, b = dict(egg=(.62, .62), round=(.80, .50), broad=(.55, .42), slim=(.70, .72), vase=(1.25, .55))[form]; return np.sin(np.pi * np.clip(t, 0, 1) ** a) ** b
def grow(seed, h=14., trunk=2.6, wide=4.4, form='egg', clumps=34, points=2600, step=.34, stems=1, lean=.0, lead=.30):
    """Nodes of a tree: place, parent, thickness."""
    r = np.random.default_rng(seed); cr = h - trunk
    # the crown: clumps of leaves on its outside and some within, with gaps between them
    t = (np.arange(clumps) + r.uniform(.2, .8, clumps)) / clumps; t = .04 + .93 * t ** .85; a = np.arange(clumps) * 2.39996 + r.normal(0, .35, clumps); q = np.sqrt(r.uniform(.22, 1, clumps)); w = wide * profile(t, form); rc = (.17 + .15 * r.random(clumps)) * wide * (1.15 - .45 * t) + .25; d = np.maximum(w - rc * .75, 0) * q; C = np.stack([np.cos(a) * d, np.sin(a) * d * r.uniform(.88, 1.08), trunk + cr * t * .97], 1)
    n = np.maximum((points * rc ** 2.2 / (rc ** 2.2).sum()).astype(int), 6); k = np.repeat(np.arange(clumps), n); v = r.normal(0, 1, (len(k), 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); P = C[k] + v * (r.random(len(k)) ** .42 * rc[k])[:, None] * (1, 1, .74); P = P[(P[:, 2] > trunk * .82) & (P[:, 2] < h)]
    ln = np.array((math.cos(seed), math.sin(seed))) * lean; X, pa = [], []
    for s in range(stems):                                   # the trunk, or several of them from one root
        b = s * 2 * np.pi / stems + seed; o = np.array((math.cos(b), math.sin(b))) * (.10 if stems > 1 else 0); z = 0.; p = np.array((*o, -.15)); i0 = len(X); X.append(p); pa.append(0 if s else -1); top = trunk + cr * (lead if stems == 1 else .12); wob = r.uniform(0, 6, 2); out_ = o * (4.5 if stems > 1 else 0)
        while z < top: z += step; u = z / h; X.append(np.array((*(o + out_ * u * 1.6 + ln * z + .10 * np.array((math.sin(z * .55 + wob[0]), math.sin(z * .43 + wob[1]))) * min(1, z / 2)), z))); pa.append(len(X) - 2 if len(X) - 1 > i0 + 1 else i0)
    X, pa = list(map(np.asarray, X)), list(pa); alive = np.ones(len(P), bool); up = np.array((0, 0, .18)); grown = 0
    for it in range(260):
        if not alive.any(): break
        Q = P[alive]; T_ = cKDTree(np.array(X)); d, i = T_.query(Q, distance_upper_bound=max(9 * step, 30 * step - it * step)); ok = np.isfinite(d)
        if not ok.any(): break
        e = (Q[ok] - np.array(X)[i[ok]]) / np.maximum(d[ok], 1e-6)[:, None]; i = i[ok]; U, inv = np.unique(i, return_inverse=True); D = np.zeros((len(U), 3)); np.add.at(D, inv, e); D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6) + up + r.normal(0, .16, D.shape); D /= np.linalg.norm(D, axis=1, keepdims=True); new = np.array(X)[U] + D * step
        far = T_.query(new)[0] > step * .55; new, U = new[far], U[far]
        if not len(new): break
        X += list(new); pa += U.tolist(); dd = cKDTree(np.array(X)).query(P)[0]; alive &= dd > step * 1.25
    X, pa = np.array(X), np.array(pa); n = len(X); kids = np.bincount(pa[1:], minlength=n); w = np.where(kids == 0, 1., 0.); order = range(n - 1, 0, -1)
    for i in order: w[pa[i]] += w[i]                         # a parent always comes before its child
    return X, pa, w, kids
def tree(name, seed, kind, bark, leaf, grade=0, size=1.5, per=1., tip=.0062, pipe=2.25, flare=1.35, **k):
    """grade 0 close by, 1 for the slopes, 2 for the woods far away."""
    X, pa, w, kids = grow(seed, **k); r = np.random.default_rng(seed + 7); R = tip * w ** (1 / pipe); n = len(X); big = np.zeros(n, int) - 1; best = np.zeros(n)
    for i in range(1, n):
        if w[i] > best[pa[i]]: best[pa[i]] = w[i]; big[pa[i]] = i
    S_ = X.copy()
    for _ in range(2): Y = S_.copy(); ch = big >= 0; m_ = ch & (pa >= 0); S_[m_] = .5 * Y[m_] + .25 * Y[pa[m_]] + .25 * Y[big[m_]]       # less of a zigzag
    X = S_; m = M3(); cut = (0, .010, .028)[grade] ; start = [0] + [i for i in range(1, n) if big[pa[i]] != i]
    for s in start:
        L = [s]
        while big[L[-1]] >= 0: L.append(big[L[-1]])
        P = X[L]; Q = R[L]
        if s: P = np.r_[X[pa[s]][None], P]; Q = np.r_[min(R[pa[s]] * .8, Q[0] * 1.25), Q]
        on = Q > cut if grade else np.ones(len(Q), bool); e = len(Q) if on.all() else int(np.argmin(on)) 
        if e < 2: continue
        P, Q = P[:e], Q[:e].copy()
        if s == 0: Q[:3] *= (flare, 1.18, 1.05)[:len(Q[:3])]
        m.tube(P, Q, bark, int(np.clip(5 + 40 * Q[0], (4, 4, 3)[grade], (16, 9, 6)[grade])))
    # twigs: a fan at every end, one to the side all along the thin branches
    T = twigs(SETS[kind][0], [SETS[kind][1] % (c, 1) for c in SETS[kind][2]]); D = X - X[np.maximum(pa, 0)]; D[0] = (0, 0, 1); D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6); ends = np.nonzero(kids == 0)[0]; thin = np.nonzero((R < tip * 2.3) & (kids > 0))[0]; I = np.concatenate([np.repeat(ends, 3), thin, thin]); fan = np.concatenate([np.tile((-1., 0., 1.), len(ends)), r.uniform(.6, 1.6, len(thin)), -r.uniform(.6, 1.6, len(thin))])
    keep = r.random(len(I)) < per * (1, .36, .060)[grade]; I, fan = I[keep], fan[keep]; sc = size * r.uniform(.75, 1.2, len(I)) * (1, 1.6, 3.3)[grade]; c = X[w > w.max() * .5][-1]; out = X[I] - (c[0], c[1], X[:, 2].max() * .45); out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    d = D[I]; side = np.cross(d, (0, 0, 1.)); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6); y = d * .75 + out * .55 + side * fan[:, None] * .95 + r.normal(0, .22, d.shape) - (0, 0, .18); y /= np.linalg.norm(y, axis=1, keepdims=True); z = np.array((0, 0, 1.)) + out * .45 + r.normal(0, .30, d.shape); x = np.cross(y, z); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6); z = np.cross(x, y); B = np.stack([x, y, z], -1); O = X[I] + r.normal(0, .05, d.shape); pk = r.integers(0, len(T), len(I)); q = r.random(len(I))
    V, LI, LN, UV, Q_, MI = [], [], [], [], [], []; nv = 0
    for j, (v, l, ln, uv, lf) in enumerate(T):
        s_ = np.nonzero(pk == j)[0]
        if not len(s_): continue
        V.append((np.einsum('kab,vb->kva', B[s_], v) * sc[s_, None, None] + O[s_, None]).reshape(-1, 3)); LI.append((l[None] + (np.arange(len(s_)) * len(v))[:, None] + nv).ravel()); LN.append(np.tile(ln, len(s_))); UV.append(np.tile(uv, (len(s_), 1))); Q_.append(np.repeat(q[s_], len(v))); MI.append(np.tile(np.where(lf, 0, 1), len(s_))); nv += len(v) * len(s_)
    V, LI, LN, UV, Q_, MI = map(np.concatenate, (V, LI, LN, UV, Q_, MI)); col = bpy.data.collections.new(name); tr = m.make(name + '_wood', col, 180); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(LI)); me.loops.foreach_set('vertex_index', LI.astype('i4')); me.polygons.add(len(LN)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(LN)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', MI.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(LN), bool)); me.materials.append(leaf); me.materials.append(bark)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.astype('f4').ravel()); me.attributes.new('q', 'FLOAT', 'POINT').data.foreach_set('value', Q_.astype('f4')); me.update(calc_edges=True); o = bpy.data.objects.new(name, me); col.objects.link(o); col['h'] = float(V[:, 2].max()); col['n'] = len(LN); return col
