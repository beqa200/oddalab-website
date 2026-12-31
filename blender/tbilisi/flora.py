"""Trees, vines, shrubs, grass and flowers, grown here: a trunk that divides, twigs, and leaves of the right shape on them."""
from base import *
def leafmat(name, a, b, trans=.42, rough=.5, var=.5):
    """UV: x is chance, the same all over one leaf; y runs along it."""
    s = N(name); M_ = s.math; sp = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}); q, y = sp.outputs[0], sp.outputs[1]; o = s.n('ObjectInfo').outputs['Random']; c = s.mix(M_('MULTIPLY_ADD', M_('FRACT', M_('MULTIPLY', q, 7.3)), .8, M_('MULTIPLY', y, .2)), lin(a), lin(b))
    c = s.n('HueSaturation', {'Color': c, 'Hue': M_('ADD', M_('MULTIPLY_ADD', o, .03, .485), M_('MULTIPLY', M_('SUBTRACT', q, .5), .02)), 'Value': M_('MULTIPLY_ADD', q, var, 1 - var * .5), 'Saturation': M_('MULTIPLY_ADD', o, .3, .8)}).outputs[0]
    d = s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .4}).outputs[0]; t = s.n('HueSaturation', {'Color': c, 'Hue': .485, 'Saturation': 1.15, 'Value': 1.5}).outputs[0]; return s.done(s.n('MixShader', {0: trans, 1: d, 2: s.n('BsdfTranslucent', {0: t}).outputs[0]}).outputs[0])
def palm(l=5, deep=.45, k=1):
    """The outline of a leaf with pointed lobes, plane or vine; its foot is at 0,0 and its tip at 0,1."""
    A = np.radians(np.linspace(-125, 125, l)); R = np.array([.52, .80, 1.0, .80, .52]) if l == 5 else np.array([.7, 1, .7]); P = [(0, 0)]
    for i in range(l):
        P.append((R[i] * .62 * math.sin(A[i]), .36 + R[i] * .62 * math.cos(A[i])))
        if i < l - 1: m = (A[i] + A[i + 1]) / 2; q = (1 - deep) * .5; P.append((q * math.sin(m), .36 + q * math.cos(m)))
    return np.array(P)
SHAPE = dict(plane=palm(), oval=np.array([(0, 0), (.26, .30), (.24, .62), (0, 1), (-.24, .62), (-.26, .30)]), lance=np.array([(0, 0), (.10, .4), (0, 1), (-.10, .4)]), quad=np.array([(0, 0), (.32, .5), (0, 1), (-.32, .5)]), needle=np.array([(-.02, 0), (.02, 0), (0, 1)]))
def leaves(m, P, D, S, shape, mat, r, up=.5, fold=.25, droop=.0):
    """Puts a leaf at every point of P, growing along D, S long, turned mostly to the sky."""
    P, D = np.asarray(P, 'f8'), np.asarray(D, 'f8'); n = len(P); D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6); D[:, 2] -= droop; D /= np.linalg.norm(D, axis=1, keepdims=True); N_ = r.normal(0, 1, (n, 3)) * (1 - up) + np.array((0, 0, 1.)) * up; X = np.cross(D, N_); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6); N_ = np.cross(X, D); Q = SHAPE[shape]; k = len(Q); S = np.broadcast_to(S, n)
    V = P[:, None] + S[:, None, None] * (Q[None, :, :1] * X[:, None] + Q[None, :, 1:] * D[:, None] + (np.abs(Q[:, 0]) * fold - .15 * Q[:, 1] ** 2)[None, :, None] * N_[:, None]); F = np.arange(n * k).reshape(n, k); q = r.random(n)
    s_ = m.__dict__.setdefault('leafy', []); s_.append((V.reshape(-1, 3), F, np.stack([np.repeat(q, k), np.tile(Q[:, 1], n)], 1), mat))
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art')
def vinemat(name, tint='#ffffff', sat=1., val=1.15, trans=.45, dry=0.):
    """The painted vine leaf: waxy above, light through it from behind. Every leaf has its own shade."""
    s = N(name); M_ = s.math; uv = s.n('TexCoord').outputs['UV']; o = s.n('ObjectInfo').outputs['Random']; c = s.n('TexImage', {'Vector': uv}, image=img(ART + '/vine_d.jpg'), extension='EXTEND').outputs[0]; h = s.n('TexImage', {'Vector': uv}, image=img(ART + '/vine_h.jpg', True), extension='EXTEND').outputs[0]; q = M_('FRACT', M_('MULTIPLY', o, 13.7)); q2 = M_('FRACT', M_('MULTIPLY', o, 71.3))
    c = s.n('HueSaturation', {'Color': s.mix(1, c, lin(tint), 'MULTIPLY'), 'Hue': M_('MULTIPLY_ADD', q, .05, .478 - dry * .06), 'Saturation': M_('MULTIPLY_ADD', q2, .35, sat * .8), 'Value': M_('MULTIPLY_ADD', q, .55, val * .72)}).outputs[0]; b = s.n('Bump', {'Height': h, 'Strength': .9, 'Distance': .0035}).outputs[0]
    d = s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .42, 'Specular IOR Level': .45, 'Normal': b}).outputs[0]; t = s.n('HueSaturation', {'Color': c, 'Hue': .488, 'Saturation': 1.2, 'Value': 1.7}).outputs[0]; return s.done(s.n('MixShader', {0: trans, 1: d, 2: s.n('BsdfTranslucent', {0: t, 'Normal': b}).outputs[0]}).outputs[0])
def vineleaves(name, mat, n=6, curl=1., seed=0):
    """Kinds of a vine leaf as small meshes: five lobes with a toothed edge, folded along the veins, the rim turned down. The leaf grows along +y, its face to +z."""
    K_ = []
    for i in range(n):
        r = np.random.default_rng(seed + i); A = np.linspace(-162, 162, 64); lob = sum(l * np.exp(-((A - a) / w) ** 2) for a, l, w in ((0, .50, 25), (56, .42, 23), (-56, .42, 23), (112, .30, 24), (-112, .30, 24))); base = .30 + .05 * np.cos(np.radians(A)); saw = .030 * (np.abs(((A / 11.) % 1) - .5) * 2 - .5) * (1 + .4 * r.normal(0, 1, 64)); R_ = (base + lob * r.uniform(.72, 1.0) + saw) * (1 + .05 * r.normal(0, 1, 64) * .4); R_[[0, -1]] *= .55; th = np.radians(A); c0 = np.array((0, .20)); E = np.stack([c0[0] + R_ * np.sin(th) * .92, c0[1] + R_ * np.cos(th) * .95], 1); E[:, 0] *= .60 / np.abs(E[:, 0]).max(); E[:, 1] = E[:, 1] * (1 / E[:, 1].max())
        rings = (0., .35, .7, 1.); V = [np.r_[c0, 0]]; c_ = np.array((0, .12))
        for q in rings[1:]: P = c_ + (E - c_) * q; V += [np.r_[p, 0] for p in P]
        V = np.array(V); V[0, :2] = c_; a = np.arctan2(V[:, 0] - c_[0], V[:, 1] - c_[1]); d = np.hypot(V[:, 0] - c_[0], V[:, 1] - c_[1]); fold = sum(np.exp(-((np.degrees(a) - u) / 13) ** 2) for u in (0, 54, -54, 108, -108)); V[:, 2] = -.13 * d * fold - curl * (.24 + .10 * r.normal()) * d ** 2 + .035 * r.normal() * np.sin(a * 3 + i) * d + .05 * np.sin(a * 2 + 1.3 * i) * d ** 2; V[:, 2] -= V[0, 2]
        F, k = [], 64; F += [(0, 1 + j + 1, 1 + j) for j in range(k - 1)]
        for q in range(2): F += [(1 + q * k + j, 1 + q * k + j + 1, 1 + (q + 1) * k + j + 1, 1 + (q + 1) * k + j) for j in range(k - 1)]
        U = np.stack([(V[:, 0] + .75) / 1.5, (V[:, 1] + .25) / 1.5], 1); c = bpy.data.collections.new(f'{name}{i}'); m = M3(); m.add(V, F, [[tuple(U[j]) for j in f] for f in F], mat, True); st = np.linspace(0, 1, 6); m.tube(np.stack([.03 * np.sin(st * 2) * r.normal(), .12 - .42 * st, -.10 * st ** 2], 1), .012, mat, 4); m.make(f'{name}{i}', c, 80); K_.append(c)
    return K_
def leafcloud(name, P, D, S, kinds, r, col, up=.5, droop=.2):
    """Scatters leaves: at P, growing along D, S long, turned mostly to the sky. For leaves that are seen close by."""
    P, D = np.asarray(P, 'f8'), np.asarray(D, 'f8'); n = len(P); D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6); D[:, 2] -= droop; D /= np.linalg.norm(D, axis=1, keepdims=True); N_ = r.normal(0, 1, (n, 3)) * (1 - up) + np.array((0, 0, 1.)) * up; X = np.cross(D, N_); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6); N_ = np.cross(X, D); E = np.stack([np.arctan2(D[:, 2], N_[:, 2]), -np.arcsin(np.clip(X[:, 2], -1, 1)), np.arctan2(X[:, 1], X[:, 0])], 1); return scatter(name, kinds, P, E, np.broadcast_to(S, n), r.integers(0, len(kinds), n), col)
def finish(m, name, col=None):
    """Writes trunk and leaves into one object."""
    L = m.__dict__.get('leafy', []); i0 = m.mats[:] ; me_parts = []
    V = [np.concatenate(m.v)] if m.v else []; LI, LN, UV, MI, SM = [], [], [], [], []; n = len(V[0]) if V else 0
    if m.v: LI.append(np.concatenate([np.array(f) for f in m.f])); LN.append(np.array([len(f) for f in m.f])); UV.append(np.concatenate([np.array(u, 'f8').reshape(-1, 2) for u in m.uv])); MI.append(np.array(m.m)); SM.append(np.ones(len(m.f), bool))
    for v, f, u, mt in L: V.append(v); LI.append((f + n).ravel()); LN.append(np.full(len(f), f.shape[1])); UV.append(u); MI.append(np.full(len(f), m.mat(mt))); SM.append(np.zeros(len(f), bool)); n += len(v)
    me = bpy.data.meshes.new(name); V = np.concatenate(V); li = np.concatenate(LI).astype('i4'); ln = np.concatenate(LN); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', np.concatenate(MI).astype('i4')); me.polygons.foreach_set('use_smooth', np.concatenate(SM)); [me.materials.append(q) for q in m.mats]
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(UV).astype('f4').ravel()); me.update(calc_edges=True); o = bpy.data.objects.new(name, me); c = col or bpy.data.collections.new(name); c.objects.link(o); return c
def grow(name, seed, bark, leaf, height=14., trunk=3.2, r0=.24, kids=(9, 7, 5), ang=(52, 45, 48), ratio=(.52, .48, .46), shape='plane', size=.15, per=9, up=.55, tropism=.10, wob=.12, taper=.55, col=None, spread=.09, droop=.25, first=None):
    """A tree. kids: how many branches at each step; per: leaves on a twig."""
    r = np.random.default_rng(seed); m = M3(); P, D = [], []; deep = len(kids); SIDES = (12, 8, 5, 3, 3)
    def go(p, d, l, rad, lev):
        n = max(4, int(l / (.55 if lev == 0 else .35 if lev == 1 else .22)) + 1); st = l / (n - 1); Q = [p]; dd = d.copy(); DD = [d]
        for i in range(n - 1): dd = dd + r.normal(0, wob * (.5 if lev == 0 else 1), 3) + np.array((0, 0, tropism * (0 if lev == 0 else 1) * (1 if lev < deep - 1 else -.3))); dd /= np.linalg.norm(dd); Q.append(Q[-1] + dd * st); DD.append(dd)
        Q = np.array(Q); R = rad * (1 - np.linspace(0, 1, n) * (taper if lev < deep else .8)); 
        if lev == 0: R[0] *= 1.45; 
        m.tube(Q, np.maximum(R, .0035), bark, SIDES[lev])
        if lev == deep:
            k = per; t = r.uniform(.15, 1, k) * (n - 1); i = np.minimum(t.astype(int), n - 2); q = Q[i] + (Q[i + 1] - Q[i]) * (t - i)[:, None]; P.append(q + r.normal(0, spread * .3, (k, 3))); D.append(r.normal(0, 1, (k, 3)) + DD[-1] * .6); return
        k = kids[lev]; s0 = (trunk / l) if lev == 0 else .22; az = r.uniform(0, 6.28)
        for j in range(k):
            t = s0 + (1 - s0) * ((j + r.uniform(.2, .8)) / k); x = t * (n - 1); i = min(int(x), n - 2); q = Q[i] + (Q[i + 1] - Q[i]) * (x - i); az += 2.4 + r.normal(0, .35); d_ = DD[i]; a = np.cross(d_, (0, 0, 1.) if abs(d_[2]) < .9 else (1., 0, 0)); a /= np.linalg.norm(a); b = np.cross(d_, a); th = math.radians(ang[lev] * r.uniform(.75, 1.2)) * (1 - .35 * (t if lev == 0 else 0)); nd = d_ * math.cos(th) + (a * math.cos(az) + b * math.sin(az)) * math.sin(th)
            go(q, nd / np.linalg.norm(nd), l * ratio[lev] * r.uniform(.75, 1.15) * (1.12 - .45 * (t - s0) / (1 - s0)), max(rad * (1 - t * taper) * (.55 if lev == 0 else .5), .006), lev + 1)
        go(Q[-1], DD[-1], l * ratio[lev] * .7, R[-1] * .9, lev + 1)
    go(np.array((0, 0, -.2)), np.array((r.normal(0, .03), r.normal(0, .03), 1.)), height * .74, r0, 0); P, D = np.concatenate(P), np.concatenate(D); leaves(m, P, D, size * r.uniform(.7, 1.2, len(P)), shape, leaf, r, up, .25, droop); c = finish(m, name, col); c['h'] = float(P[:, 2].max()); c['n'] = len(P); return c
def cypress(name, seed, bark, leaf, h=11., w=1.15, n=26000):
    """A dark column of fine sprays."""
    r = np.random.default_rng(seed); m = M3(); m.tube([(0, 0, -.3), (0, 0, h * .8)], [.14, .03], bark, 8); t = r.random(n) ** .85; z = .5 + (h - .5) * t; prof = w * np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .62) ** .75 * (1 - .15 * t); a = r.uniform(0, 6.283, n); lob = 1 + .13 * np.sin(a * 5 + z * 1.7 + seed) + .10 * np.sin(a * 3 - z * 2.9); rad = prof * lob * r.uniform(.72, 1.02, n)
    P = np.stack([np.cos(a) * rad, np.sin(a) * rad, z], 1); D = np.stack([np.cos(a) * .35, np.sin(a) * .35, np.full(n, 1.)], 1) + r.normal(0, .25, (n, 3)); leaves(m, P, D, r.uniform(.12, .26, n), 'quad', leaf, r, .1, .3); return finish(m, name)
def pine(name, seed, bark, leaf, h=13., n=1500, crown=.45):
    """A dry-hill pine: a bare trunk, tiers of branches, round tufts of needles."""
    r = np.random.default_rng(seed); m = M3(); k = 9; Q = np.array([(.25 * math.sin(i * .9 + seed) * i / k, .22 * math.cos(i * 1.3 + seed) * i / k, h * i / k - .2) for i in range(k + 1)]); m.tube(Q, np.linspace(.20, .03, k + 1), bark, 9); T, TD = [], []
    for i in range(34):
        t = crown + (1 - crown) * (i / 34) ** .9; z = t * h; q = np.array([np.interp(z, Q[:, 2], Q[:, j]) for j in range(3)]); l = h * .30 * (1 - ((t - crown) / (1 - crown)) ** 1.6 * .82) * r.uniform(.6, 1.1); a = i * 2.4 + r.normal(0, .3); d = np.array((math.cos(a), math.sin(a), r.uniform(-.05, .35))); B = np.array([q + d * l * u + np.array((0, 0, .10 * l * u * u)) for u in np.linspace(0, 1, 6)]); m.tube(B, np.linspace(.05, .012, 6) * (1.2 - t * .5), bark, 5)
        for _ in range(int(n / 34)): u = r.uniform(.3, 1.0); p = np.array([np.interp(u, np.linspace(0, 1, 6), B[:, j]) for j in range(3)]) + r.normal(0, .16, 3) * (.5 + l * .35) * np.array((1, 1, .45)); T.append(p); TD.append(d)
    T, TD = np.array(T), np.array(TD); j = 13; P = np.repeat(T, j, 0); D = np.repeat(TD, j, 0) * .3 + r.normal(0, 1, (len(P), 3)) + (0, 0, .45); leaves(m, P, D, r.uniform(.16, .30, len(P)), 'lance', leaf, r, .2, .1); return finish(m, name)
def bush(name, seed, leaf, size=(1, 1, .8), n=5000, shape='oval', s=.06, flowers=None, bark=None, hollow=.6):
    """A shrub, clipped or loose; flowers: (material, how many, how large)"""
    r = np.random.default_rng(seed); m = M3(); d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d[:, 2] = np.abs(d[:, 2]) * 1.15 - .1; bump = 1 + .16 * np.sin(d[:, 0] * 5 + seed) * np.sin(d[:, 1] * 6 + d[:, 2] * 4) + .1 * np.sin(d[:, 0] * 11 + d[:, 1] * 9); k = (hollow + (1 - hollow) * r.random(n) ** .5) * bump; P = d * k[:, None] * np.array(size) / 2; P[:, 2] = P[:, 2] * 1.6 + .06; leaves(m, P, d + r.normal(0, .7, (n, 3)) + (0, 0, .4), s * r.uniform(.7, 1.25, n), shape, leaf, r, .4)
    if flowers:
        mt, q, fs = flowers; i = r.choice(n, q); F = d[i] * (bump[i] * 1.03)[:, None] * np.array(size) / 2; F[:, 2] = F[:, 2] * 1.6 + .06
        for j in range(6): a = j * math.pi / 3; leaves(m, F, d[i] * .45 + np.array((math.cos(a), math.sin(a), .3)) + r.normal(0, .15, (q, 3)), fs * r.uniform(.8, 1.2, q), 'oval', mt, r, .6, .5)
    return finish(m, name)
def tuft(name, seed, mats, n=60, h=.3, spread=.16, w=.0035, base=.06, head=None, seg=5, lean=.8):
    """A plant of grass: arching blades. head: (material, share, length) feathery ears."""
    r = np.random.default_rng(seed); m = M3(); k = len(mats); V = [[] for _ in mats]; F = [[] for _ in mats]; U = [[] for _ in mats]; t = np.linspace(0, 1, seg + 1); HP, HD = [], []
    for b in range(n):
        a = r.uniform(0, 6.283); d = np.array((math.cos(a), math.sin(a), 0)); rad = base * math.sqrt(r.random()); H_ = h * r.uniform(.5, 1.1); l = spread * r.uniform(.2, 1.2); c = np.array([d * (rad + l * u ** (1 + lean)) + np.array((0, 0, H_ * (u - .34 * lean * u ** 3))) for u in t]); tw = a + r.uniform(-.9, .9) + math.pi / 2; q = np.array((math.cos(tw), math.sin(tw), 0)); ww = w * r.uniform(.7, 1.3) * (1 - t ** 2.4) + .0003; j = int(r.integers(k)); i0 = sum(len(x) for x in V[j]); V[j].append(np.stack([c - q * ww[:, None], c + q * ww[:, None]], 1).reshape(-1, 3)); F[j] += [(i0 + 2 * i, i0 + 2 * i + 1, i0 + 2 * i + 3, i0 + 2 * i + 2) for i in range(seg)]; x = r.random(); U[j] += [((x, t[i]), (x, t[i]), (x, t[i + 1]), (x, t[i + 1])) for i in range(seg)]
        if head and r.random() < head[1]: e = c[-1] - c[-2]; e /= np.linalg.norm(e); u = r.random(16)[:, None] * head[2]; HP.append(c[-1] + e * (u - head[2] * .2)); HD.append(e + r.normal(0, .35, (16, 3)))
    for j in range(k):
        if V[j]: m.add(np.concatenate(V[j]), F[j], U[j], mats[j], True)
    if HP: leaves(m, np.concatenate(HP), np.concatenate(HD), head[2] * .30, 'lance', head[0], r, .3)
    return finish(m, name)
