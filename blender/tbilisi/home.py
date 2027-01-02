"""The home that is visited: the living and dining room on the corner. The other rooms are in rooms.py. Finished and lived in."""
from base import *
from blocks import Side
import quarter as qt, yard as yd
import interior as it, building as bd
import props as pr
F = qt.ZA + .02; C = F + 3.0; X0, X1, Y0, Y1 = -24.09, -14.10, .41, 6.95     # the living room; the others are in rooms.py
ART = os.path.join(HERE, 'art')
def pic(name, file, rough=.6, coat=0.):
    s = N(name); return s.done(s.n('BsdfPrincipled', {'Base Color': s.n('TexImage', {'Vector': s.n('TexCoord').outputs['UV']}, image=img(f'{ART}/{file}.jpg')).outputs[0], 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .05, 'Specular IOR Level': .3}).outputs[0])
def opal():
    """Opal glass: the lamp inside it shows as a soft bright middle, the rim is darker, and the room mirrors in it. It lets the light of the lamp out."""
    s = N('opal'); lw = s.n('LayerWeight', {'Blend': .5}).outputs[1]; k = s.math('POWER', s.math('SUBTRACT', 1, lw), .85); c = s.mix(lw, lin('#fff0d8'), lin('#e8b377')); g = s.math('MULTIPLY_ADD', k, .80, .20); e = s.n('Emission', {'Color': s.mix(1, c, s.n('CombineColor', {0: g, 1: g, 2: g}).outputs[0], 'MULTIPLY'), 'Strength': 1.5}).outputs[0]
    b = s.n('BsdfPrincipled', {'Base Color': lin('#d9d2c4'), 'Roughness': .12, 'Specular IOR Level': .5}).outputs[0]; m = s.done(s.n('MixShader', {0: s.n('LightPath').outputs['Is Shadow Ray'], 1: s.n('AddShader', {0: e, 1: b}).outputs[0], 2: s.n('BsdfTransparent').outputs[0]}).outputs[0]); m.cycles.emission_sampling = 'NONE'; return m
def materials(M):
    M['wall'] = pbr('wall_plaster', 'limewash', (3, 3), src=T, flat='#ebe6dc', nrm=.34, spec=.25, rough=.82); M['wallb'] = pbr('wall_clay', 'limewash', (3, 3), src=T, flat='#dbd1c3', nrm=.36, spec=.22, rough=.82); M['ceil'] = plain('ceiling', '#f1ece2', .92, spec=.2); M['trim'] = plain('trim', '#efe8dc', .45, spec=.4)
    M['walnut'] = pbr('walnut', 'smoked_walnut_veneer', (1.3, 1.3), rot=math.pi / 2, tint='#c4a386', sat=.78, val=.95, nrm=.4, rmul=.75); M['walnutx'] = pbr('walnut_x', 'smoked_walnut_veneer', (1.3, 1.3), tint='#c4a386', sat=.78, val=.95, nrm=.4, rmul=.75); M['oakd'] = wood('oak_door', tint='#c39a70', val=.82, sat=.8, rot=math.pi / 2)
    M['brass'] = plain('brass', '#a67f4a', .28, 1); M['bronze'] = plain('bronze', '#4a3a2c', .34, .95); M['bronzed'] = plain('bronze_dark', '#2b2420', .42, .9); M['ceramic'] = plain('ceramic', '#cbbba3', .45); M['shade'] = bd.sheer('lamp_shade', '#e8d5b4', 0); M['black'] = plain('piano_lacquer', '#17110d', .12, coat=.6); M['ivory'] = plain('ivory', '#e6dcc6', .3); M['marble'] = pbr('marble', 'marble_01', (1.6, 1.6), val=1.05, sat=.7, rmul=.6)
    M['linen'] = pr.weave('linen_sofa', 'rough_linen', .36, flat='#d3c8b4', wrinkle=.35); M['linend'] = pr.weave('linen_deep', 'rough_linen', .32, flat='#6f6354', wrinkle=.3); M['indigo'] = pr.weave('wool_grey', 'poly_wool_herringbone', .30, flat='#77736a', wrinkle=.3); M['ochre'] = pr.weave('linen_clay', 'wool_boucle', .42, flat='#b08462', wrinkle=.25); M['bed'] = pr.weave('bed_linen', 'cotton_jersey', .30, flat='#ece7dc', wrinkle=.8, sheen=.2); M['jacq'] = pr.weave('boucle_cream', 'wool_boucle', .40, flat='#d8cfbf', wrinkle=.25); M['sheer'] = bd.sheer('sheer', '#f0e6d6', .34); M['drape'] = bd.sheer('drape', '#c9b393', .0); M['rug'] = cloth('rug_living', '#cdc4b4', 'boucle', 1.5, 1., .02, .3, deep=.5); M['rugline'] = cloth('rug_line', '#8c8273', 'boucle', 1.5, 1., .02, .3, deep=.5); M['cane'] = pbr('cane', 'oak_veneer_01', (.3, .3), tint='#e0c08d', val=1.1); M['fringe'] = plain('fringe', '#d8c8a8', .9)
    M['opal'] = opal(); M['opal']['lamp'] = 1.5; M['painting'] = pic('painting', 'painting', .5); M['cushion'] = pr.weave('linen_sage', 'rough_linen', .30, flat='#8b8f7b', wrinkle=.3); [M.__setitem__(f'photo{i}', pic(f'photo{i}', f'photo{i}', .35, .3)) for i in range(16)]; M['painting4'] = pic('painting4', 'painting4', .5)
def boards(col, name, x0, y0, x1, y1, L=.60, W_=.10, seed=6):
    """Oak in a herringbone, board by board."""
    from assemble import clip, parquet_mat
    Q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'f8'); r = np.random.default_rng(seed); V, fs, uvs, tone, n = [], [], [], [], 0; c45 = math.sqrt(.5); lo, hi = Q.min(0), Q.max(0); mid = (lo + hi) / 2; R_ = int(np.hypot(*(hi - lo)) / W_) + 6; q_ = int(np.hypot(*(hi - lo)) / L) + 3
    for m in range(-q_, q_ + 1):
        for j in range(-R_, R_ + 1):
            for ax, (u0, v0) in ((0, (m * 2 * L + j * W_, j * W_)), (1, (m * 2 * L + j * W_ + L, j * W_ + W_ - L))):
                w, h = (L, W_) if ax == 0 else (W_, L); B = np.array([(u0, v0), (u0 + w, v0), (u0 + w, v0 + h), (u0, v0 + h)]); G = np.stack([(B[:, 0] - B[:, 1]) * c45, (B[:, 0] + B[:, 1]) * c45], 1) + mid
                if (G.max(0) < lo).any() or (G.min(0) > hi).any(): continue
                P = clip(G, Q)
                if len(P) < 3: continue
                c = P.mean(0); d = (G[1] - G[0]) if ax == 0 else (G[3] - G[0]); d = d / np.linalg.norm(d); e = np.array((-d[1], d[0])); q = np.stack([(P - c) @ e, (P - c) @ d], 1); rad = np.linalg.norm(P - c, axis=1, keepdims=True); I = P - (P - c) / rad * .0018; o = r.uniform(0, 9, 2); k = len(P); up = r.uniform(-.0004, .0003); V.append(np.r_[np.c_[I, np.full(k, F + up)], np.c_[P, np.full(k, F - .0016 + up)]]); uv = (q + o).tolist(); fs.append(list(range(n, n + k))); uvs.append(uv)
                for i in range(k): i2 = (i + 1) % k; fs.append([n + k + i, n + k + i2, n + i2, n + i]); uvs.append([uv[i], uv[i2], uv[i2], uv[i]])
                tone += [(r.beta(2.2, 2.2), r.random(), r.random(), 1)] * (2 * k); n += 2 * k
    me = bpy.data.meshes.new(name); V = np.concatenate(V); ln = np.array([len(f) for f in fs]); li = np.concatenate([np.array(f) for f in fs]).astype('i4'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('use_smooth', np.zeros(len(ln), bool)); me.materials.append(bpy.data.materials.get('boards') or parquet_mat())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate([np.array(x, 'f4') for x in uvs]).ravel()); t = me.attributes.new('tone', 'FLOAT_COLOR', 'POINT'); t.data.foreach_set('color', np.array(tone, 'f4').ravel()); me.update(calc_edges=True); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def folds(path, z0, z1, pitch, wave, blow, out, seed, t=0.):
    """The points of a hanging cloth. t: the time in seconds; the waves run down and along it."""
    P = np.asarray(path, 'f8'); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1] + .001, .012); q = np.stack([np.interp(u, s, P[:, i]) for i in (0, 1)], 1); e = np.gradient(q, axis=0); e /= np.linalg.norm(e, axis=1, keepdims=True); n = np.stack([e[:, 1], -e[:, 0]], 1); r = np.random.default_rng(seed); a_ = r.uniform(0, 6, 5); zs = np.linspace(0, 1, 44); G = np.zeros((len(u), len(zs), 3)); o = np.array(out, 'f8'); v = u / s[-1]
    ph = 2 * np.pi * u / pitch + 1.2 * np.sin(u * 3.1 + a_[0]) + .8 * np.sin(u * 1.3 + a_[1]); ab = abs(blow)
    for j, f in enumerate(zs):
        g = 1 - f; am = wave * (.55 + .45 * g) * (1 + .3 * np.sin(u * 2.3 + a_[2])); d = np.sin(ph + .5 * np.sin(3 * f + a_[3]) + .35 * ab * g * np.sin(1.7 * t + 3 * f)) * am; sw = blow * g ** 1.7 * (.55 + .45 * np.sin(v * np.pi * .9 + .5)) * (1 + .16 * np.sin(1.9 * t + a_[0])) + blow * .16 * g * np.sin(v * 7 + g * 5.2 + a_[4] - 3.1 * t) + blow * .06 * g * np.sin(v * 17 - g * 9 - 5.3 * t); G[:, j, :2] = q + n * d[:, None] + o * sw[:, None]; G[:, j, 2] = z0 + (z1 - z0) * f + ab * .30 * g ** 2 * (.6 + .4 * np.sin(v * 5 + a_[0] - 1.3 * t))
    return G, np.array([[(a * 1.7, z0 + (z1 - z0) * f) for f in zs] for a in u])
def drape(m, path, z0, z1, mat, pitch=.16, wave=.05, blow=0., out=(0, 1), seed=1, t=0.):
    """Cloth that hangs in folds, and that the wind lifts: blow is how far its foot swings, out where to."""
    G, UV = folds(path, z0, z1, pitch, wave, blow, out, seed, t); m.grid(G, UV, mat, True)
def frame(m, M, c, w, h, ax, picm, fr='bronzed', mat_=.05, wf=.022, d=.025, passe=True):
    """A picture on a wall. ax: the way it faces, 'y-' 'y+' 'x-' 'x+'."""
    a = 0 if ax[0] == 'y' else 1; sg = 1 if ax[1] == '+' else -1; pt = lambda u, v, o: (c[0] + u, c[1] + sg * o, c[2] + v) if a == 0 else (c[0] + sg * o, c[1] + u, c[2] + v); q = lambda u0, u1, v0, v1, o0, o1, mt: m.box(np.minimum(pt(u0, v0, o0), pt(u1, v1, o1)), np.maximum(pt(u0, v0, o0), pt(u1, v1, o1)), mt, .002, 1); W2, H2 = w / 2, h / 2
    for r in ((-W2, W2, H2 - wf, H2), (-W2, W2, -H2, -H2 + wf), (-W2, -W2 + wf, -H2 + wf, H2 - wf), (W2 - wf, W2, -H2 + wf, H2 - wf)): q(*r, 0, d, M[fr])
    q(-W2 + wf, W2 - wf, -H2 + wf, H2 - wf, 0, d * .45, M['ivory']); e = mat_ + wf if passe else wf; V = [pt(-W2 + e, -H2 + e, d * .5), pt(W2 - e, -H2 + e, d * .5), pt(W2 - e, H2 - e, d * .5), pt(-W2 + e, H2 - e, d * .5)]; im_ = next((n.image for n in M[picm].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None); ar = (w - 2 * e) / (h - 2 * e) / (im_.size[0] / im_.size[1]); ku, kv = min(1, ar) / 2, min(1, 1 / ar) / 2; U = [(.5 - ku, .5 - kv), (.5 + ku, .5 - kv), (.5 + ku, .5 + kv), (.5 - ku, .5 + kv)]; fl = (a == 0 and sg > 0) or (a == 1 and sg < 0); U = [(1 - x, y) for x, y in U] if fl else U; m.add(V[::-1] if fl else V, [(0, 1, 2, 3)], [U[::-1] if fl else U], M[picm])
def bent(m, M, x, y, rot):
    """A chair for the table: round tapered legs of walnut, a bent back rail that runs on into arms, a seat covered in linen."""
    co, si = math.cos(rot), math.sin(rot); w = lambda a, b, z: (x + a * co - b * si, y + a * si + b * co, F + z); K = M['walnut']
    for sx, sy, lean in ((-1, 1, .02), (1, 1, .02), (-1, -1, .035), (1, -1, .035)):
        top = .66 if sy < 0 else .44; m.tube([w(sx * (.215 + .012 * (1 - t)), sy * (.20 + lean * (1 - t)), top * t) for t in (0, .35, .7, 1)], [.0105, .0155, .0175, .0150], K, 12)
    a = np.linspace(-.62, np.pi + .62, 46); m.grid(np.array([[w(.262 * math.cos(q) * (1 + .02 * v), -.02 - .262 * math.sin(q) * (1 + .03 * v), .655 + u + .055 * max(0, math.sin(q)) ** 1.5) for u, v in ((-.030, -1), (-.022, -1.6), (.022, -1.6), (.030, -1), (.030, 1), (.022, 1.6), (-.022, 1.6), (-.030, 1))] for q in a]) if False else np.array([[w((.255 + d) * math.cos(q), -.01 - (.245 + d) * math.sin(q), .668 + u * (1 + .75 * max(0, math.sin(q)) ** 2) + .050 * max(0, math.sin(q)) ** 1.5) for u, d in ((-.022, -.007), (-.024, 0), (-.022, .007), (.022, .007), (.024, 0), (.022, -.007))] for q in a]), np.zeros((46, 7, 2)), K, True, closed_v=True)
    for q0, q1 in ((-.215, .215),): m.tube([w(q0, .20, .405), w(q1, .20, .405)], .011, K, 10); m.tube([w(q0, -.20, .405), w(q1, -.20, .405)], .011, K, 10); m.tube([w(q0, -.20, .405), w(q0, .20, .405)], .011, K, 10); m.tube([w(q1, -.20, .405), w(q1, .20, .405)], .011, K, 10)
    u, v = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(-1, 1, 19), indexing='ij'); e = np.clip(1 - np.maximum(np.abs(u), np.abs(v)) ** 7, 0, 1); G = np.array([[w(.222 * u[i, j], .215 * v[i, j], .415 + .052 * e[i, j] + .006 * e[i, j] * (1 - u[i, j] ** 2)) for j in range(19)] for i in range(19)]); m.grid(G, np.stack([u * .22, v * .22], -1), M['linen'], True)
books = pr.books
def shell(m, M):
    """Walls inside the brick, reveals, ceiling, skirting and cornice."""
    X, Y = 12.25, 8.75
    def side(k): f = Side(m, k, X, Y); f.o = f.o + np.array((-12.25, 8.75)); return f
    S, W_ = side(0), side(3); h = C - F; g = lambda z: z - .02
    def wall(f, a, b, holes, mat):
        xs = a; hs = sorted(holes)
        for q0, q1, z0, z1 in hs:
            f.b(xs, q0, -.41, -.38, F, C, mat); f.b(q0, q1, -.41, -.38, F + z1, C, mat); z0 > .03 and f.b(q0, q1, -.41, -.38, F, F + z0, mat); f.many([(q0 - .001, q0 + .018, -.41, -.24, F + z0, F + z1), (q1 - .018, q1 + .001, -.41, -.24, F + z0, F + z1), (q0 + .018, q1 - .018, -.41, -.24, F + z1 - .018, F + z1 + .001)], M['trim']); z0 > .03 and f.b(q0 - .04, q1 + .04, -.47, -.24, F + z0 - .02, F + z0 + .02, M['marble'])
            t = .085; f.many([(q0 - t, q0, -.43, -.40, F + (z0 if z0 > .03 else 0), F + z1 + t), (q1, q1 + t, -.43, -.40, F + (z0 if z0 > .03 else 0), F + z1 + t), (q0, q1, -.43, -.40, F + z1, F + z1 + t), (q0 - t - .02, q1 + t + .02, -.45, -.40, F + z1 + t, F + z1 + t + .03)], M['trim']); xs = q1
        f.b(xs, b, -.41, -.38, F, C, mat)
        ed = [a] + [v for q in hs if q[2] < .03 for v in (q[0] - .085, q[1] + .085)] + [b]
        for p, q in zip(ed[::2], ed[1::2]): f.many([(p, q, -.432, -.40, F, F + .15), (p, q, -.425, -.40, F + .15, F + .172), (p, q, -.445, -.40, F, F + .02)], M['trim'])
    wall(S, .38, 10.45, [(.32, 6.68, 0, 2.76), (7.5, 10.0, .28, 2.83)], M['wall']); wall(W_, 10.5, 17.1, [(11.0, 13.5, .28, 2.83), (14.5, 17.0, .28, 2.83)], M['wall'])
    def inner(x0, x1, y, sg, mat, hole=None):              # a wall along x; sg: the way it faces
        lo, hi = (y, y + .14) if sg < 0 else (y - .14, y); R = [(x0, x1, F, C)] if not hole else [(x0, hole[0], F, C), (hole[1], x1, F, C), (hole[0], hole[1], F + hole[2], C)]
        for a, b, z0, z1 in R: m.bx((a, lo, z0), (b, hi, z1), mat)
        for a, b in ([(x0, x1)] if not hole else [(x0, hole[0] - .1), (hole[1] + .1, x1)]): y_ = (lo if sg < 0 else hi); m.bxs([(a, y_, F, b, y_ + sg * .03, F + .15), (a, y_, F + .15, b, y_ + sg * .022, F + .172)], M['trim'])
    inner(X0, X1, Y1, -1, M['wall'], (-18.45, -17.05, 2.62)); m.bx((X1, Y0 - .1, F), (X1 + .10, Y1, C), M['wall']); m.bxs([(X1 - .03, Y0, F, X1, Y1, F + .15)], M['trim'])
    T_ = M['trim']                                         # the frame of the double doors
    for x in (-18.45, -17.05 - .02): m.bx((x, Y1 - .02, F), (x + .02, Y1 + .16, F + 2.62), T_)
    m.bxs([(-18.45 - .10, Y1 - .035, F, -18.45, Y1, F + 2.72), (-17.05, Y1 - .035, F, -16.95, Y1, F + 2.72), (-18.45, Y1 - .035, F + 2.62, -17.05, Y1, F + 2.72), (-18.60, Y1 - .055, F + 2.72, -16.90, Y1, F + 2.76)], T_)
    return S, W_, wall
def leaf(m, M, hinge, ang, w, h, sg=1):
    """One half of a tall double door, with panes above and a panel below; ang turns it on its hinge."""
    co, si = math.cos(ang), math.sin(ang)
    def b(u0, u1, z0, z1, d0=-.02, d1=.02, mt='oakd'):
        V = [(hinge[0] + u * co - d * si, hinge[1] + u * si + d * co, F + z) for z in (z0, z1) for u, d in ((u0, d0), (u1, d0), (u1, d1), (u0, d1))]; L_ = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; m.add(V, L_, [[(V[i][2] if k > 1 else 0, (u0, u1, u1, u0)[i % 4] if k in (2, 4) else (d0, d0, d1, d1)[i % 4]) for i in f] for k, f in enumerate(L_)], M[mt])
    s = .10; b(0, s, 0.01, h); b(w - s, w, 0.01, h); b(s, w - s, .01, .16); b(s, w - s, .78, .90); b(s, w - s, h - s, h); b(s - .004, w - s + .004, .155, .785, -.010, .010); b(s + .06, w - s - .06, .24, .70, -.018, .018); b(w / 2 - .014, w / 2 + .014, .90, h - s, -.014, .014)
    for z in (1.42, 1.94): b(s, w - s, z - .014, z + .014, -.014, .014)
    V = [(hinge[0] + u * co, hinge[1] + u * si, F + z) for u, z in ((s, .9), (w - s, .9), (w - s, h - s), (s, h - s))]; m.add(V, [(0, 1, 2, 3)], [[(0, 0)] * 4], M['glass']); q = w - .05; m.tube([(hinge[0] + q * co - d * si, hinge[1] + q * si + d * co, F + 1.05) for d in (-.06, .06)], .008, M['brass'], 8)
    for d in (-.055, .055): m.tube([(hinge[0] + (q - u) * co - d * si, hinge[1] + (q - u) * si + d * co, F + 1.05) for u in (0, .11)], .008, M['brass'], 8)
def rug(m, M, x, y, l, w, h=.016, edge=.11):
    gx, gy = np.meshgrid(np.r_[-.5, np.linspace(-.5, .5, 80), .5], np.r_[-.5, np.linspace(-.5, .5, 50), .5], indexing='ij'); zz = h + .0016 * np.sin(gx * l * 7) * np.sin(gy * w * 5 + 1); zz[[0, -1]] = .001; zz[:, [0, -1]] = .001; m.grid(np.stack([x + gx * l, y + gy * w, F + zz], -1), np.stack([gx * l, gy * w], -1), M['rug'], True)
    for a, b, c, d in ((-l / 2 + edge, -w / 2 + edge, l / 2 - edge, -w / 2 + edge + .018), (-l / 2 + edge, w / 2 - edge - .018, l / 2 - edge, w / 2 - edge), (-l / 2 + edge, -w / 2 + edge, -l / 2 + edge + .018, w / 2 - edge), (l / 2 - edge - .018, -w / 2 + edge, l / 2 - edge, w / 2 - edge)): m.bx((x + a, y + b, F + h - .004), (x + c, y + d, F + h + .0024), M['rugline'])
# sheers that the wind moves: their line, top and bottom, how they hang
SHEERS = dict(sheer_a=([(-23.95, .61), (-22.55, .61)], .15, .045, (.30, 1), 4), sheer_b=([(-19.75, .61), (-18.35, .61)], .15, .045, (-.35, 1), 9), sheer_bed=([(-9.95, .60), (-8.70, .60)], .15, .045, (.25, 1), 3))
def sheer(M, k, col, blow=.8, t=0.):
    P, pitch, wave, out, seed = SHEERS[k]; q = M3(); drape(q, P, F + .02, C - .27, M['sheer'], pitch, wave, blow, out, seed, t); return q.make(k, col)
def pendant(M, name, at, l, col):
    """A ball of opal glass on a thin rod. It hangs from its own origin, so it can swing."""
    m = M3(); z = -l; m.tube([(0, 0, z + .13), (0, 0, 0)], .0035, M['bronzed'], 6); m.lathe((0, 0, -.034), [(.008, 0), (.05, .004), (.062, .034)], M['brass'], 32); m.lathe((0, 0, z), [(.001, -.125)] + [(.125 * math.sin(a), -.125 * math.cos(a)) for a in np.linspace(.1, 2.8, 30)], M['opal'], 48); m.lathe((0, 0, z + .115), [(.045, 0), (.045, .035), (.012, .05), (.001, .05)], M['brass'], 32); o = m.make(name, col); o.location = at; l_ = light('POINT', (0, 0, z), 13, '#ffe2c2', .12, name=name + '_light'); l_.parent = o; return o
def living(m, M, S, W_, col):
    r = np.random.default_rng(3); T_ = M['timber']
    # ---- the doors to the balcony: four leaves in timber, the two in the middle slid behind the others ----
    def pan(a, b, d):
        w = .075; S.many([(a, a + w, d - .028, d + .028, F + .02, F + 2.76), (b - w, b, d - .028, d + .028, F + .02, F + 2.76), (a, b, d - .028, d + .028, F + .02, F + .14), (a, b, d - .028, d + .028, F + 2.67, F + 2.76), (a, b, d - .02, d + .02, F + 2.18, F + 2.22)] + [(a + (b - a) * q - .013, a + (b - a) * q + .013, d - .016, d + .016, F + .14, F + 2.67) for q in (1 / 3, 2 / 3)], M['oakd']); S.pane(a + w, b - w, d, F + .14, F + 2.67, M['glass'])
    a, b = .335, 6.665; o0, o1 = 2.05, 4.75; pan(a, o0 + .02, -.27); pan(o1 - .02, b, -.27); pan(a + .10, o0 + .10, -.335); pan(o1 - .10, b - .10, -.335); S.b(a, b, -.38, -.22, F - .01, F + .012, M['bronze'])
    m.tube([(X0 + .05, Y0 + .20, C - .26), (-17.45, Y0 + .20, C - .26)], .014, M['brass'], 12); [m.lathe((x, Y0 + .20, C - .26), [(.001, -.03), (.028, -.012), (.03, .0), (.028, .012), (.001, .03)], M['brass'], 16, axis='x') for x in (X0 + .06, -17.45)]
    c_ = bpy.data.objects; q = M3(); yy = Y0 + .20; zt = C - .27
    drape(q, [(-24.02, yy), (-23.70, yy)], F + .015, zt, M['drape'], .10, .055, 0, seed=5); drape(q, [(-18.10, yy), (-17.66, yy)], F + .015, zt, M['drape'], .10, .055, 0, seed=6)
    for y0, y1 in ((.48, .66), (3.20, 3.52), (3.72, 3.98), (6.56, 6.80)): drape(q, [(X0 + .13, y1), (X0 + .13, y0)], F + .015, zt, M['drape'], .10, .04, 0, seed=int(y0 * 10))
    m.tube([(X0 + .13, .45, C - .26), (X0 + .13, 6.85, C - .26)], .014, M['brass'], 12); q.make('curtains', col); [sheer(M, k, col) for k in ('sheer_a', 'sheer_b')]
    for x0, x1 in ((-17.3, -16.98), (-14.52, -14.2)): q = M3(); drape(q, [(x0, yy - .06), (x1, yy - .06)], F + .015, zt, M['drape'], .10, .04, 0, seed=int(-x0)); q.make('curtain_b', col)
    # ---- the doors to the hall ----
    leaf(m, M, (-18.43, Y1 + .07), math.radians(96), .69, 2.60); leaf(m, M, (-17.02, Y1 + .22), math.radians(2), .69, 2.60)
    # ---- the rug: thick wool, a darker line near its edge ----
    rug(m, M, -21.75, 3.35, 3.45, 2.45)
    # ---- the sofa under the painting ----
    sx, sy = -22.15, 6.05; L2 = 1.42; Q = M['linen']; m.box((sx - L2, sy - .46, F + .13), (sx + L2, sy + .46, F + .30), Q, .035, 3)
    for i in (-1, 0, 1): pr.lay(M, 'seat', 'linen', (sx + i * .805, sy - .09, F + .285), (0, 0, math.pi * (i == 0)), (.945, .94, .78), col); pr.lay(M, 'back', 'linen', (sx + i * .805, sy + .365, F + .735), (1.47, 0, .012 * i), (.93 * (-1 if i == 0 else 1), .96, .84), col)
    for s in (-1, 1): m.box((sx + s * (L2 + .01) - .10, sy - .47, F + .13), (sx + s * (L2 + .01) + .10, sy + .46, F + .62), Q, .06, 4); [m.cyl((sx + s * (L2 - .1), sy + y, F), .018, .14, M['walnut'], n=14) for y in (-.38, .38)]
    m.box((sx - L2, sy + .36, F + .3), (sx + L2, sy + .47, F + .80), Q, .045, 3)
    pr.pillow(M, 'pillow_c', 'jacq', (sx - 1.08, sy + .06, F + .72), 1.22, .18, .98, .66, col); pr.pillow(M, 'pillow_a', 'cushion', (sx - .72, sy - .02, F + .69), 1.12, -.16, .92, .66, col, True); pr.pillow(M, 'pillow_b', 'ochre', (sx + 1.02, sy + .03, F + .70), 1.16, -.24, 1.0, .66, col)
    frame(m, M, (sx + .02, Y1, F + 1.78), 1.75, 1.06, 'y-', 'painting', 'walnut', 0, .03, .045, False)
    pr.lay(M, 'sofa_throw', 'indigo', (sx - L2 - .005, sy, F + .622), (0, 0, 0), (1, 1, .80), col, .006)      # a throw over the arm
    # ---- the low table, two chairs, a lamp ----
    tx, ty = -21.95, 4.05; m.lathe((tx, ty, F + .345), [(.001, 0), (.44, 0), (.462, .008), (.468, .018), (.462, .028), (.44, .034), (.001, .034)], M['marble'], 80); [m.tube([(tx + .33 * math.cos(a), ty + .33 * math.sin(a), F + .345), (tx + .40 * math.cos(a), ty + .40 * math.sin(a), F + .015)], [.018, .012], M['walnut'], 12) for a in (.6, 2.7, 4.8)]; z = F + .380
    for k_, a_, dz in ((3, .2, 0), (6, .05, 1)): b_ = pr.bound(M, col, k_); w_, d_, h_ = b_['size']; put(b_, (tx - .06 + .01 * dz, ty + .05, z + (w0 if dz else 0) + w_ / 2), a_, 1, col, (0, -math.pi / 2)); w0 = w_
    put(pr.thing('round_spectacles'), (tx - .19, ty + .06, z + w0 + w_ + .001), .9, .92, col); pr.tumbler(m, M, tx + .16, ty - .20, z, True); put(pr.thing('ceramic_vase_03'), (tx + .17, ty + .15, z), .4, .62, col); put(pr.thing('wooden_bowl_01'), (tx - .02, ty - .23, z), 2., .72, col); pr.fruit(col, tx - .02, ty - .23, z, r, .06, .04, ('food_pomegranate_01', 'food_pears_asian_01'), 5)
    ch = center(model('modern_arm_chair_01')); put(ch, (-23.05, 2.35, F), math.radians(-48), 1, col); put(ch, (-20.48, 2.06, F), math.radians(38), 1, col); it.F = F; it.lamp_floor(m, M, -23.85, 5.1)
    pr.pot_plant(M, col, 'tree', -23.62, 3.45, F, .98, 1.1)
    # ---- the piano, photographs on it ----
    px, py = -19.72, Y1 - .04; K = M['black']; m.box((px - .74, py - .40, F + .62), (px + .74, py - .02, F + 1.18), K, .008); m.box((px - .77, py - .44, F + 1.18), (px + .77, py, F + 1.215), K, .008, 3); m.box((px - .74, py - .36, F + .06), (px + .74, py - .02, F + .62), K, .006); m.box((px - .74, py - .66, F + .60), (px + .74, py - .36, F + .70), K, .012, 3); m.box((px - .72, py - .37, F + .12), (px + .72, py - .355, F + .56), K, .004)
    for s in (-1, 1): m.box((px + s * .715 - .035, py - .66, F + .70), (px + s * .715 + .035, py - .38, F + .83), K, .02, 3); m.box((px + s * .70 - .03, py - .62, F), (px + s * .70 + .03, py - .56, F + .60), K, .006)
    n = 52; w = 1.34 / n; m.bxs([(px - .67 + i * w + .0008, py - .645, F + .70, px - .67 + (i + 1) * w - .0008, py - .50, F + .724) for i in range(n)], M['ivory']); m.bxs([(px - .67 + (i + 1) * w - .006, py - .60, F + .72, px - .67 + (i + 1) * w + .006, py - .50, F + .735) for i in range(n) if i % 7 in (0, 1, 3, 4, 5)], K); m.box((px - .30, py - .47, F + .92), (px + .30, py - .44, F + 1.12), K, .004, tilt=0) if False else None
    m.box((px - .21, py - .425, F + .84), (px + .02, py - .415, F + 1.13), M['ivory'], .001); m.box((px + .02, py - .425, F + .84), (px + .25, py - .415, F + 1.13), M['ivory'], .001)
    for x, w_, h_, k in ((-.55, .20, .26, 0), (-.32, .15, .20, 3), (.52, .24, .18, 1)): z_ = F + 1.216 + h_ / 2; frame(m, M, (px + x, py - .22, z_), w_, h_, 'y-', f'photo{k}', 'brass' if k == 3 else 'walnut', .02, .012, .016)
    pr.turned(m, (px + .22, py - .22, F + 1.215), [(.0005, .003), (.040, .003), (.047, 0), (.050, .004), (.072, .06), (.062, .13), (.030, .19), (.024, .225), (.033, .250), (.031, .2525), (.020, .228), (.022, .19)], M['clayd']); fl_ = yd.flat_plants(M); fw = M3()
    for i in range(9): a_ = i * 2.4; l = r.uniform(.30, .46); t = np.linspace(0, 1, 9); fw.tube(np.stack([px + .22 + .16 * t ** 1.6 * math.cos(a_) * (.5 + i % 3 * .3), py - .22 + .10 * t ** 1.6 * math.sin(a_), F + 1.42 + l * t], 1), .0016, M['vstem'], 5); yd.fl.leaves(fw, np.stack([px + .22 + .16 * t[4:] ** 1.6 * math.cos(a_) * (.5 + i % 3 * .3), py - .22 + .10 * t[4:] ** 1.6 * math.sin(a_), F + 1.42 + l * t[4:]], 1), r.normal(0, 1, (5, 3)), np.full(5, .035), 'oval', M['ear'], r, .3, .1, .1)
    fw.make('piano_grass', col); m.cyl((px, py - .98, F + .46), .17, .06, M['linend'], n=40, bev=.02); m.cyl((px, py - .98, F + .02), .02, .44, M['walnut'], n=16); [m.tube([(px, py - .98, F + .16), (px + .19 * math.cos(a), py - .98 + .19 * math.sin(a), F + .015)], .014, M['walnut'], 8) for a in (.8, 2.9, 5.0)]
    # ---- a low cabinet, a print over it ----
    cb = model('modern_wooden_cabinet', ['modern_wooden_cabinet_door_r', 'modern_wooden_cabinet_door_l', 'modern_wooden_cabinet_body'])
    for o in cb.objects:                                                           # its doors hang on a path that does not come with them: closed, they stand here
        if 'door' in o.name: o.constraints.clear(); o.animation_data_clear(); o.matrix_world = Matrix.Translation((1.19 if o.name.endswith('_r') else -1.19, -.23, .164)) @ Matrix.Rotation(math.pi if o.name.endswith('_r') else 0, 4, 'Z')
    bpy.context.view_layer.update(); center(cb); put(cb, (-15.62, Y1 - .30, F), 0, .98, col); put(pr.thing('ceramic_vase_04'), (-16.42, Y1 - .28, F + .668), .4, .9, col); put(pr.thing('brass_vase_04'), (-16.18, Y1 - .24, F + .668), 1.4, 1.2, col); pr.pot_plant(M, col, 'broad2', -14.80, Y1 - .30, F + .668, .60, 1.2); frame(m, M, (-15.62, Y1, F + 1.62), .74, .92, 'y-', 'photo4', 'walnut', .09, .020)
    # ---- the long table for guests ----
    X_, Y_, L_, B_ = -17.55, 3.05, 1.55, .50; m.box((X_ - L_, Y_ - B_, F + .715), (X_ + L_, Y_ + B_, F + .755), M['walnutx'], .012, 3, 'x'); m.box((X_ - L_ + .28, Y_ - B_ + .14, F + .64), (X_ + L_ - .28, Y_ + B_ - .14, F + .715), M['walnutx'], .004)
    for sx_ in (-1, 1):
        for sy_ in (-1, 1): m.lathe((X_ + sx_ * (L_ - .24), Y_ + sy_ * (B_ - .16), F), [(.024, 0), (.026, .02), (.022, .05), (.030, .30), (.042, .52), (.034, .58), (.045, .62), (.045, .715)], M['walnut'], 28)
    zt = F + .756; m.bx((X_ - L_ - .004, Y_ - .19, F + .52), (X_ - L_ - .001, Y_ + .19, zt + .003), M['runner']); m.bx((X_ + L_ + .001, Y_ - .19, F + .52), (X_ + L_ + .004, Y_ + .19, zt + .003), M['runner']); m.bx((X_ - L_ - .004, Y_ - .19, zt), (X_ + L_ + .004, Y_ + .19, zt + .003), M['runner']); zt += .003
    for i, x in enumerate((-1.05, -.36, .36, 1.05)): bent(m, M, X_ + x + r.normal(0, .02), Y_ + B_ + .22 + r.uniform(0, .05), math.pi + r.normal(0, .06)); bent(m, M, X_ + x + r.normal(0, .02), Y_ - B_ - (.22 if i != 2 else .42) - r.uniform(0, .05), r.normal(0, .06) + (.35 if i == 2 else 0))
    pr.jug(m, M, X_ - .10, Y_ + .02, zt, 1.05); put(pr.thing('ceramic_vase_04'), (X_ + .16, Y_ - .04, zt), 2.2, .80, col); bx = X_ + .56; pr.bowl(m, M, bx, Y_, zt, .175, 'clayg'); pr.fruit(col, bx, Y_, zt, r, .125, .068, ('food_pomegranate_01', 'food_apple_01', 'food_pomegranate_01', 'food_pears_asian_01'), 8)
    put(pr.thing('wooden_cutting_board'), (X_ - .68, Y_, zt), .06, 1.05, col); pr.bread(m, M, X_ - .74, Y_ - .02, zt + .046, .12); pr.bread(m, M, X_ - .62, Y_ + .05, zt + .052, -.35); put(pr.thing('brass_candleholders', ['brass_candleholder_01']), (X_ + 1.02, Y_ + .03, zt), .5, .9, col)
    for x, y in ((-.62, -.36), (.05, -.36), (.18, .37), (-.75, .37)): yd.plate(m, M, X_ + x, Y_ + y, zt - .003, .115); yd.tumbler(m, M, X_ + x + .19, Y_ + y * .75, zt - .003)
    for i, x in enumerate((-.62, 0, .62)): pendant(M, f'pendant{i}', (X_ - .45 + x, Y_ + .15, C), 1.18 - (.0, .12, .04)[i], col)
    # ---- on the balcony ----
    s3 = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01', 'chair_02')]; put(s3[0], (-19.0, -.86, F), .4, 1, col); put(s3[1], (-19.75, -.70, F), 1.35, 1, col); put(s3[2], (-18.32, -.95, F), -1.7, 1, col)
    pot = yd.clay_pot(M)
    for x, y, k, s in ((-24.0, -1.40, 0, 1.15), (-23.45, -1.42, 1, 1.0), (-22.95, -1.44, 0, .9), (-24.0, -.75, 3, 1.25), (-17.75, -1.40, 1, 1.1), (-20.9, -1.45, 0, .95), (-20.45, -1.44, 2, 1.)): put(pot, (x, y, F), x * 3, s, col); put(fl_['pot'][k], (x, y, F + .27 * s), x * 2, s, col)
def build(M):
    if 'wine' not in M: yd.things(M)
    materials(M); [M.__setitem__(f'bk{i}', cloth(f'book{i}', c, 'linen', .2, .3, sheen=0)) for i, c in enumerate(('#5b2a22', '#2f3a34', '#c7b592', '#28304a', '#8a5a2c', '#6d6353'))]; M['runner'] = cloth('runner', '#d6c8ae', 'linen', .25, .8); M['ear'] = yd.fl.leafmat('dry_ear', '#b99a62', '#dcc593', .4)
    import rooms as rm; rm.materials(M); col = coll('home'); m = M3()
    with rm.Room('living'): S, W_, line = shell(m, M); boards(col, 'parquet', X0 - .02, Y0 - .06, X1, 7.03); living(m, rm.lamps(M, 'living'), S, W_, col)
    rm.shell(m, M, col, S, W_, line)
    with rm.Room('kitchen'): rm.kitchen(m, rm.lamps(M, 'kitchen'), W_, col)
    with rm.Room('hall'): rm.hall(m, rm.lamps(M, 'hall'), col)
    with rm.Room('child'): rm.child(m, rm.lamps(M, 'child'), col)
    with rm.Room('bed'): rm.bedroom(m, rm.lamps(M, 'bed'), S, col); sheer(M, 'sheer_bed', col, .35)
    m.make('home', col)
