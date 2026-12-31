"""Things at hand: what stands on tables, shelves and floors. Photo-scanned objects from Poly Haven (CC0) where there are any, and things made here where not:
clay thrown on a wheel, flat bread, china; pillows and blankets that cloth.py let fall."""
from base import *
from scipy.interpolate import PchipInterpolator
import json
HERE_ = os.path.dirname(os.path.abspath(__file__)); _soft = {}
# ---------- materials ----------
def clay_mat(name, cols, rough=.78, glaze=None, spec=.3):
    """Fired clay: the rings of the wheel, pores, smoke and lime on it. glaze: (colour, height) of a glaze that ran down from the lip. UV.y is the height."""
    s = N(name); M_ = s.math; o = s.n('TexCoord').outputs['Object']; z = s.n('SeparateXYZ', {0: o}).outputs[2]; n = lambda k, d=5, r=.6, sc=(1, 1, 1): s.n('TexNoise', {'Vector': s.n('Mapping', {'Vector': o, 'Scale': tuple(k * v for v in sc)}).outputs[0], 'Scale': 1., 'Detail': d, 'Roughness': r}).outputs[0]
    big, mid, fine, ring = n(9), n(46, 6, .68), n(420, 3), n(1., 4, .7, (3, 3, 260)); f = M_('ADD', M_('MULTIPLY', big, .55), M_('ADD', M_('MULTIPLY', mid, .30), M_('MULTIPLY', ring, .15))); c = ramp(s, s.n('MapRange', {0: f, 1: .34, 2: .66}).outputs[0], cols); lime = s.n('MapRange', {0: M_('ADD', M_('MULTIPLY', mid, .6), M_('MULTIPLY', fine, .4)), 1: .60, 2: .74}).outputs[0]; c = s.mix(M_('MULTIPLY', lime, .30), c, lin('#d8c3a6')); pore = s.n('MapRange', {0: fine, 1: .36, 2: .28}).outputs[0]; c = s.mix(M_('MULTIPLY', pore, .5), c, lin('#3a2117'))
    ro = M_('MULTIPLY_ADD', mid, .3, rough - .15); h = M_('ADD', M_('MULTIPLY', ring, .8), M_('ADD', M_('MULTIPLY', fine, .22), M_('MULTIPLY', mid, .35))); coat = 0.
    if glaze:
        v = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}).outputs[1]; e = M_('ADD', v, M_('MULTIPLY', M_('SUBTRACT', n(1., 3, .5, (30, 30, 3)), .5), .10)); g = s.n('MapRange', {0: e, 1: glaze[1] - .004, 2: glaze[1] + .004}).outputs[0]; gc = s.mix(s.n('MapRange', {0: big, 1: .35, 2: .65}).outputs[0], lin(glaze[0]), lin(glaze[2])); c = s.mix(g, c, gc); ro = s.n('Mix', {0: g, 2: ro, 3: .16}).outputs[0]; coat = M_('MULTIPLY', g, .6)
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': ro, 'Specular IOR Level': spec, 'Coat Weight': coat, 'Coat Roughness': .08, 'Normal': s.n('Bump', {'Height': h, 'Strength': .55, 'Distance': .0012}).outputs[0]}).outputs[0])
def crust_mat():
    """The crust of bread from a clay oven: pale where the flour is, brown on the ridges, burnt in spots."""
    s = N('crust'); M_ = s.math; o = s.n('TexCoord').outputs['Object']; n = lambda k, d=5, r=.6: s.n('TexNoise', {'Vector': o, 'Scale': k, 'Detail': d, 'Roughness': r}).outputs[0]; a, b, c_ = n(16, 6), n(70, 6, .7), n(420, 4); f = M_('ADD', M_('MULTIPLY', a, .6), M_('MULTIPLY', b, .4)); c = ramp(s, s.n('MapRange', {0: f, 1: .34, 2: .66}).outputs[0], ['#e9cf9c', '#d9a862', '#b97a3a', '#8a4f22', '#4d2a14']); c = s.mix(M_('MULTIPLY', s.n('MapRange', {0: M_('ADD', M_('MULTIPLY', n(38, 6, .7), .7), M_('MULTIPLY', c_, .3)), 1: .52, 2: .66}).outputs[0], .6), c, lin('#f1e4cc'))
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .72, 'Specular IOR Level': .3, 'Subsurface Weight': .08, 'Subsurface Radius': (.01, .005, .002), 'Normal': s.n('Bump', {'Height': M_('ADD', M_('MULTIPLY', b, .7), M_('MULTIPLY', c_, .3)), 'Strength': .7, 'Distance': .0035}).outputs[0]}).outputs[0])
def china_mat(name='china', col='#e9e4d8', line='#3d4a63'):
    """White ware with a thin painted line under the glaze near the rim. UV.y runs over the profile."""
    s = N(name); M_ = s.math; o = s.n('TexCoord').outputs['Object']; sp = s.n('TexNoise', {'Vector': o, 'Scale': 900, 'Detail': 2}).outputs[0]; c = s.mix(M_('MULTIPLY', s.n('MapRange', {0: sp, 1: .66, 2: .72}).outputs[0], .35), lin(col), lin('#8d7a60')); return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .22, 'Coat Weight': .7, 'Coat Roughness': .05, 'Specular IOR Level': .5, 'Normal': s.n('Bump', {'Height': s.n('TexNoise', {'Vector': o, 'Scale': 60, 'Detail': 2}).outputs[0], 'Strength': .12, 'Distance': .002}).outputs[0]}).outputs[0])
def weave(name, base, size, tint='#ffffff', sat=1., val=1., wrinkle=.5, sheen=.35, rough=.9, flat=None, nrm=1.):
    """A photo-scanned cloth, projected from the sides, with creases a hand wide on top of it."""
    s = N(name); M_ = s.math; p = f'{A}/tex/{base}'; uv = s.uv((1 / size,) * 3, coord='Object'); t = lambda k, d=False: s.n('TexImage', {'Vector': uv}, image=img(f'{p}_{k}.jpg', d), projection='BOX', projection_blend=.2).outputs[0]; c = t('d')
    if flat: g = s.n('RGBToBW', {0: c}).outputs[0]; g = s.n('MapRange', {0: g, 1: .05, 2: .75, 3: .55, 4: 1.25}).outputs[0]; c = s.mix(1, lin(flat), s.n('CombineColor', {0: g, 1: g, 2: g}).outputs[0], 'MULTIPLY')
    else: c = s.n('HueSaturation', {'Color': s.mix(1, c, lin(tint), 'MULTIPLY'), 'Saturation': sat, 'Value': val}).outputs[0]
    o = s.n('TexCoord').outputs['Object']; w1 = s.n('TexNoise', {'Vector': o, 'Scale': 7., 'Detail': 3, 'Roughness': .55, 'Distortion': 1.6}).outputs[0]; w2 = s.n('TexNoise', {'Vector': o, 'Scale': 2.2, 'Detail': 2}).outputs[0]; c = s.n('HueSaturation', {'Color': c, 'Value': M_('MULTIPLY_ADD', w2, .22, .89)}).outputs[0]
    b = s.n('Bump', {'Height': w1, 'Strength': wrinkle, 'Distance': .012}).outputs[0]; b = s.n('Bump', {'Height': t('h', True) if os.path.exists(p + '_h.jpg') else s.n('RGBToBW', {0: t('d')}).outputs[0], 'Strength': .8 * nrm, 'Distance': .0016, 'Normal': b}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .2, 'Sheen Weight': sheen, 'Sheen Roughness': .4, 'Normal': b}).outputs[0])
def materials(M):
    if 'clayd' in M: return
    ('bronzed' in M) or M.__setitem__('brassl', plain('brass_leaf', '#a67f4a', .35, 1))
    M['clay'] = clay_mat('terracotta', ['#7d4128', '#a05a3a', '#b86f4a', '#c78a63']); M['clayd'] = clay_mat('clay_dark', ['#2c2019', '#46332a', '#5d4538', '#7a5d49'], .55, spec=.45); M['clayg'] = clay_mat('clay_glazed', ['#8a5236', '#aa6c49', '#c08a63'], .8, ('#1f3b33', .17, '#4b6a4e')); M['crust'] = crust_mat(); M['china'] = china_mat()
    M['paper'] = plain('book_paper', '#d9cdb4', .9, bump=.4)
# ---------- made here ----------
def turned(m, c, prof, mat, n=88, k=7):
    """A body thrown on a wheel: the points of the profile are joined by a soft curve, and it is a little out of true, as everything made by hand."""
    P = np.array(prof, 'f8'); L = np.r_[0, np.cumsum(np.maximum(np.hypot(*np.diff(P, axis=0).T), 1e-6))]; t = np.unique(np.concatenate([np.linspace(a, b, k, endpoint=False) for a, b in zip(L, L[1:])] + [L[-1:]])); f = PchipInterpolator(L, P)(t); a = np.linspace(0, 2 * np.pi, n, endpoint=False); h = (hash((round(c[0], 3), round(c[1], 3))) % 1000) / 159.; wob = 1 + .006 * np.sin(2 * a + h)[:, None] + .003 * np.sin(3 * a + 2 * h + f[None, :, 1] * 30) if False else 1 + .007 * np.sin(2 * a + h)[:, None] * np.ones((1, len(f)))
    R_ = np.maximum(f[None, :, 0] * wob, .0004); G = np.stack([c[0] + R_ * np.cos(a)[:, None], c[1] + R_ * np.sin(a)[:, None], c[2] + np.repeat(f[None, :, 1], n, 0)], -1); m.grid(G, np.stack(np.broadcast_arrays(np.linspace(0, 1, n + 1)[:, None], f[None, :, 1]), -1), mat, True, closed_u=True)
def kind(x, y, n): return int(abs(math.sin(x * 12.9898 + y * 78.233) * 43758.5453)) % n
def strap(m, Q, a, b, side, mat, n=16):
    """A bent rod of oval section whose curve lies in a plane; side: the direction across that plane."""
    T_ = np.gradient(Q, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N_ = np.cross(np.repeat(side[None], len(Q), 0), T_); c = np.linspace(0, 2 * np.pi, n, endpoint=False); G = Q[:, None] + (np.cos(c)[None, :, None] * N_[:, None] * a[:, None, None] + np.sin(c)[None, :, None] * side[None, None] * b[:, None, None]); m.grid(G, np.zeros((len(Q), n + 1, 2)), mat, True, closed_v=True)
def jug(m, M, x, y, z, s=1., mat='clay'):
    """A clay jug for wine, thrown on a wheel; some raw, some dark, some with a glaze that ran from the lip."""
    k = kind(x, y, 4); mt = M[('clay', 'clayg', 'clay', 'clayd')[k]] if mat == 'clay' and 'clayd' in M else M[mat]; tall = (1., .94, 1.08, .9)[k]; fat = (1., 1.08, .93, 1.12)[k]
    P = [(.0005, .004), (.045, .003), (.056, .0), (.060, .006), (.078, .045), (.101, .098), (.104, .128), (.094, .172), (.064, .218), (.036, .250), (.0285, .276), (.0270, .300), (.031, .322), (.043, .343), (.0465, .350), (.0445, .3535), (.0400, .3510), (.029, .328), (.0235, .300), (.0240, .275), (.030, .250)]; P = [(r * s * (fat if h < .24 else 1), h * s * tall) for r, h in P]; turned(m, (x, y, z), P, mt)
    a = .9 * k + x; ca, sa = math.cos(a), math.sin(a); t = np.linspace(0, 1, 22); B = np.array([(.029, .318), (.060, .334), (.092, .318), (.112, .270), (.110, .215), (.0985, .165)]); B[:, 0] *= np.where(B[:, 1] < .24, fat, 1); B[:, 1] *= tall; q = PchipInterpolator(np.linspace(0, 1, 6), B * s)(t); w = np.interp(t, (0, .12, .5, .88, 1), (.0125, .0088, .0080, .0090, .0145)) * s; Q = np.stack([x + q[:, 0] * ca, y + q[:, 0] * sa, z + q[:, 1]], 1); strap(m, Q, w, w * 1.35, np.array((-sa, ca, 0.)), mt)
def bowl(m, M, x, y, z, r=.15, mat='clay'): h = r * .42; turned(m, (x, y, z), [(.0005, .004), (r * .36, .003), (r * .42, 0), (r * .46, .004), (r * .62, h * .26), (r * .90, h * .72), (r, h), (r * 1.005, h + .004), (r * .975, h + .004), (r * .87, h * .74), (r * .58, h * .30), (r * .3, h * .16), (.0005, h * .13)], M[mat], 96)
def plate(m, M, x, y, z, r=.13, mat='china'): turned(m, (x, y, z), [(.0005, .003), (r * .55, .003), (r * .58, 0), (r * .61, .003), (r * .80, .008), (r * .97, .0165), (r, .0185), (r * .992, .0205), (r * .95, .0185), (r * .74, .0105), (r * .62, .0075), (.0005, .0065)], M[mat], 96, 5)
def tumbler(m, M, x, y, z, wine=True):
    P = [(.0005, .002), (.024, .002), (.0275, .0), (.0290, .004), (.0305, .030), (.0345, .092), (.0348, .0935), (.0338, .0935), (.0300, .032), (.0272, .010), (.0005, .009)]; turned(m, (x, y, z), P, M['clear'], 48, 5); wine and turned(m, (x, y, z), [(.0005, .0095), (.0268, .0105), (.0297, .034), (.0318, .058), (.0312, .0590), (.0005, .0585)], M['wine'], 40, 4)
def bread(m, M, x, y, z, a, s=1.):
    """Bread from a clay oven: a long flat boat with pointed ends and a slit in the middle."""
    r = np.random.default_rng(int(abs(x * 977 + y * 131)) + 3); nu, nv = 90, 44; u = np.linspace(-1, 1, nu)[:, None]; v = np.linspace(0, 2 * np.pi, nv, endpoint=False)[None]; L, W_ = .200 * s, .064 * s; k = np.clip(1 - np.abs(u) ** 2.3, 0, 1) ** .75; w = W_ * k + .0035; bow = .010 * np.sin(np.pi * (u + 1) / 2 * 1.1) * r.choice([-1, 1]); th = .021 * s * (k * .85 + .15); c, s_ = np.cos(v), np.sin(v); X_ = np.repeat(u * L, nv, 1); Y_ = w * np.sign(c) * np.abs(c) ** .85 + bow; Z_ = th * np.sign(s_) * np.abs(s_) ** .8; p = r.uniform(0, 6, 6); bump = .0028 * np.sin(X_ * 70 + p[0]) * np.sin(Y_ * 95 + p[1]) + .0016 * np.sin(X_ * 170 + p[2] + Y_ * 60) + .0012 * np.sin(Y_ * 260 + p[3]) * np.sin(X_ * 210 + p[4]); up = Z_ > 0; slit = np.exp(-(X_ / .017) ** 2 - ((Y_ - bow) / .010) ** 2) * .016; Z_ = Z_ + np.where(up, bump - slit + .006 * np.exp(-((np.abs(Y_ - bow) - w * .72) / (w * .22 + 1e-4)) ** 2) * k, 0); Z_ = Z_ + .010 * u ** 2 * s + th.max() * .55
    ca, sa = math.cos(a), math.sin(a); G = np.stack([x + X_ * ca - Y_ * sa, y + X_ * sa + Y_ * ca, z - .016 + np.maximum(Z_, .001)], -1); m.grid(G, np.zeros((nu, nv + 1, 2)), M['crust'], True, closed_v=True)
def soft(name):
    if name not in _soft: _soft[name] = np.load(f'{HERE_}/cloth/{name}.npz')
    return _soft[name]
def lay(M, name, mat, at, rot=(0, 0, 0), scale=1., col=None, thick=0., level=1, whole=False):
    """A thing of cloth, as its own object: smooth, and with some body if it is a single sheet."""
    q = soft(name); me = bpy.data.meshes.get('cloth_' + name + '_' + mat)
    if not me:
        me = bpy.data.meshes.new('cloth_' + name + '_' + mat); f = q['f']; me.from_pydata(q['v'].tolist(), [], f.tolist()); u = q['uv']; u = (u - u.min(0)) / np.maximum(u.max(0) - u.min(0), 1e-6) if whole else u; me.uv_layers.new(name='UVMap').data.foreach_set('uv', u[f.ravel()].astype('f4').ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.materials.append(M[mat]); me.update()
    o = bpy.data.objects.new('cloth_' + name, me); (col or coll('scene')).objects.link(o); o.location = at; o.rotation_euler = rot; o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    if thick: s = o.modifiers.new('body', 'SOLIDIFY'); s.thickness = thick; s.offset = 1; s.use_rim = True
    if level: s = o.modifiers.new('soft', 'SUBSURF'); s.levels = s.render_levels = level
    return o
def pillow(M, name, mat, at, lean=1.15, turn=0., size=1., flat=.72, col=None, whole=False):
    """A pillow that stands leaning (lean 1.57: upright) and looks along turn: 0 is to the south."""
    return lay(M, name, mat, at, (lean, 0, turn), (size, size, size * flat), col, whole=whole)
# ---------- scanned ----------
def thing(asset, names=None, *a, **k): return center(model(asset, names))
_books = None
COVERS = ('#6a2f26', '#2f3f39', '#c9b48c', '#2c3552', '#8d5f30', '#74695a', '#a9a08c', '#45302a')
def bound(M, col, i):
    """A book bound in cloth: boards, a rounded back with a label, a block of paper set back from them. It stands like the scanned ones: thickness along x, back to -y."""
    n = f'bound{i}'
    if n in bpy.data.collections: return bpy.data.collections[n]
    r = np.random.default_rng(60 + i); w, d, h = r.uniform(.016, .044), r.uniform(.135, .165), r.uniform(.19, .25); c = bpy.data.collections.new(n); m = M3(); mt = weave(f'cover{i}', 'rough_linen', .16, flat=COVERS[i % len(COVERS)], wrinkle=.0, sheen=.1, rough=.75); y0, y1 = -d / 2, d / 2
    for s in (-1, 1): m.box((s * w / 2, y0 + .004, 0), (s * (w / 2 - .0026), y1, h), mt, .0009, 2)
    a = np.linspace(-1, 1, 11); O = np.stack([w / 2 * a, y0 + .004 - .0045 * np.sqrt(np.clip(1 - a * a, 0, 1)) , 0 * a], 1); I = O + (0, .0026, 0); m.grid(np.stack([O, O + (0, 0, h)], 1), np.stack(np.meshgrid(a * .02, (0, h), indexing='ij'), -1), mt, True); m.grid(np.stack([I + (0, 0, h), I], 1), np.zeros((11, 2, 2)), mt, True); m.grid(np.stack([O + (0, 0, h), I + (0, 0, h)], 1), np.zeros((11, 2, 2)), mt, False)
    m.box((-w / 2 + .0026, y0 + .006, .003), (w / 2 - .0026, y1 - .003, h - .003), M['paper'], .0006, 1); g = 'brass' if 'brass' in M else 'brassl'
    for z0, z1 in ((.68, .69), (.80, .81), (.86, .865), (.12, .125)): k = np.abs(a) < .93; m.grid(np.stack([(O + (0, -.0004, h * z0))[k], (O + (0, -.0004, h * z1))[k]], 1), np.zeros((k.sum(), 2, 2)), M[g], True)
    m.make(n, c); c['size'] = [w, d, h]; return c
def books(m, M, x0, x1, y, z, r, ax=0, h=.24, col=None):
    """A row of old books from x0 to x1, their backs at y towards the room. ax 1: the row runs along y, and the backs look to -x."""
    global _books
    if _books is None: _books = [center(model('book_encyclopedia_set_01', [f'book_encyclopedia_set_01_book{i:02d}'])) for i in range(1, 21) if f'book_encyclopedia_set_01_book{i:02d}' in BOOKS]
    x = x0; col = col or coll('home'); last = None
    while x < x1 - .02:
        run = last if last and r.random() < .72 else r.choice(['old', 'own', 'own']); last = run; b = _books[int(r.integers(len(_books)))] if run == 'old' else bound(M, col, int(r.integers(14))); w, d, hh = b['size']; s = r.uniform(.94, 1.02) * h / .245; w *= s
        if x + w > x1: break
        q = (x + w / 2, y - .085 - r.uniform(0, .012)) if ax == 0 else (y - .085 - r.uniform(0, .012), x + w / 2); put(b, (*q, z), (0 if ax == 0 else -math.pi / 2) + r.normal(0, .012), (s * r.uniform(.96, 1.04), s, s), col); x += w + r.uniform(.0005, .003)
        if r.random() < .05: x += r.uniform(.03, .08)
BOOKS = [f'book_encyclopedia_set_01_book{i:02d}' for i in range(1, 21)]
def fruit(col, x, y, z, r, R=.11, h=.05, what=('food_pomegranate_01', 'food_apple_01'), n=7):
    """Fruit heaped in a bowl whose inside is about R wide and h deep."""
    K_ = [thing(w) if w != 'food_pears_asian_01' else thing(w, [f'food_pears_asian_01_{r.choice(list("abc"))}']) for w in what]; k0 = max(1, n - 3)
    for i in range(n):
        a = i * 2 * math.pi / k0 + .3; ring = i < k0; rr = R * (.62 if ring else .24); zz = z + (h * .30 if ring else h * .30 + .058); b = K_[int(r.integers(len(K_)))] if i else K_[0]; aa = a if ring else (i - k0) * 2.09 + .5; put(b, (x + rr * math.cos(aa), y + rr * math.sin(aa), zz), r.uniform(0, 6.28), r.uniform(.78, .92), col, (r.normal(0, .35), r.normal(0, .35)))
def pot(M):
    """The scanned clay pot with soil in it, 0.32 high, soil at 0.27."""
    if 'pot' in bpy.data.collections: return bpy.data.collections['pot']
    c = bpy.data.collections.new('pot'); q = model('planter_pot_clay'); center(q); o = q.objects[0]; me = o.data.copy(); k = .325 / q['size'][2]; me.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-q.instance_offset) @ o.matrix_world); p = bpy.data.objects.new('pot', me); c.objects.link(p); w = q['size'][0] * k / 2; m = M3(); a = np.linspace(0, 2 * np.pi, 40, endpoint=False); m.grid(np.array([[(w * .86 * u * math.cos(b), w * .86 * u * math.sin(b), .272 + .006 * math.sin(b * 5 + u * 9) - .004 * u) for u in np.linspace(0, 1, 9)] for b in a]), np.zeros((41, 9, 2)), soil(M), True, closed_u=True); m.make('pot_soil', c); return c
def soil(M):
    if 'soil' not in M: M['soil'] = plain('soil', '#3b2c1f', .95, bump=.9)
    return M['soil']
def pot_plant(M, col, k, x, y, z, s=1., rot=0.):
    """A plant from the photo-scans in a clay pot. k: 'tree' and 'tree2' (tall), 'broad', 'broad2' (striped leaves), 'dark' (low and glossy)."""
    P = dict(tree=('pachira_aquatica_01', ['pachira_aquatica_01_leaves_d', 'pachira_aquatica_01_bark_d'], 1.45), tree2=('pachira_aquatica_01', ['pachira_aquatica_01_leaves_c', 'pachira_aquatica_01_bark_c'], 1.2), broad=('calathea_orbifolia_01', ['calathea_orbifolia_01_a'], 1.25), broad2=('calathea_orbifolia_01', ['calathea_orbifolia_01_c'], .8), dark=('anthurium_botany_01', ['anthurium_botany_01_b'], 1.05))[k]; pot = thing('planter_pot_clay'); put(pot, (x, y, z), rot, P[2] * s, col); w = pot['size'][0] * P[2] * s / 2; hh = pot['size'][2] * P[2] * s
    m = M3(); a = np.linspace(0, 2 * np.pi, 40, endpoint=False); q = np.linspace(0, 1, 9); R_ = np.random.default_rng(int(x * 100) % 97); G = np.array([[(x + w * .84 * u * math.cos(b), y + w * .84 * u * math.sin(b), z + hh * .80 + .006 * math.sin(b * 5 + u * 9) + .008 * (1 - u)) for u in q] for b in a]); m.grid(G, np.zeros((41, 9, 2)), soil(M), True, closed_u=True); m.make('soil', col); put(center(model(P[0], P[1])), (x, y, z + hh * .78), rot + 1, s * 1.0, col)
