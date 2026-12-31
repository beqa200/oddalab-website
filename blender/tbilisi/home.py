"""The home that is visited: living and dining room on the corner, and the bedroom over the yard. Finished and lived in."""
from base import *
from blocks import Side
import quarter as qt, yard as yd
import interior as it, building as bd
F = qt.ZA + .02; C = F + 3.0; X0, X1, Y0, Y1 = -24.09, -14.10, .41, 6.95; BX0, BX1, BY1 = -13.95, -7.05, 5.05     # the two rooms
ART = os.path.join(HERE, 'art')
def pic(name, file, rough=.6, coat=0.):
    s = N(name); return s.done(s.n('BsdfPrincipled', {'Base Color': s.n('TexImage', {'Vector': s.n('TexCoord').outputs['UV']}, image=img(f'{ART}/{file}.jpg')).outputs[0], 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .05, 'Specular IOR Level': .3}).outputs[0])
def rug_mat():
    s = N('rug'); uv = s.n('TexCoord').outputs['UV']; c = s.n('TexImage', {'Vector': uv}, image=img(ART + '/rug.jpg')).outputs[0]; w = s.n('TexNoise', {'Vector': s.uv((420, 160, 1)), 'Scale': 1., 'Detail': 3}).outputs[0]; k = s.math('MULTIPLY_ADD', w, .6, .7); c = s.mix(1, c, s.n('CombineColor', {0: k, 1: k, 2: k}).outputs[0], 'MULTIPLY')
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .95, 'Specular IOR Level': .12, 'Sheen Weight': .35, 'Sheen Roughness': .5, 'Normal': s.n('Bump', {'Height': w, 'Strength': .6, 'Distance': .003}).outputs[0]}).outputs[0])
def materials(M):
    M['wall'] = pbr('wall_plaster', 'limewash', (3, 3), src=T, nrm=.55, spec=.25, tint='#efe2cd'); M['wallb'] = pbr('wall_clay', 'limewash', (3, 3), src=T, flat='#b78a6c', nrm=.6, spec=.22); M['ceil'] = plain('ceiling', '#ece4d6', .92, spec=.2); M['trim'] = plain('trim', '#e6dccb', .45, spec=.4)
    M['walnut'] = pbr('walnut', 'smoked_walnut_veneer', (1.3, 1.3), rot=math.pi / 2, tint='#c4a386', sat=.78, val=.95, nrm=.4, rmul=.75); M['walnutx'] = pbr('walnut_x', 'smoked_walnut_veneer', (1.3, 1.3), tint='#c4a386', sat=.78, val=.95, nrm=.4, rmul=.75); M['oakd'] = wood('oak_door', tint='#c39a70', val=.82, sat=.8, rot=math.pi / 2)
    M['brass'] = plain('brass', '#a67f4a', .28, 1); M['bronze'] = plain('bronze', '#4a3a2c', .34, .95); M['bronzed'] = plain('bronze_dark', '#2b2420', .42, .9); M['ceramic'] = plain('ceramic', '#cbbba3', .45); M['shade'] = bd.sheer('lamp_shade', '#e8d5b4', 0); M['black'] = plain('piano_lacquer', '#17110d', .12, coat=.6); M['ivory'] = plain('ivory', '#e6dcc6', .3); M['marble'] = pbr('marble', 'marble_01', (1.6, 1.6), val=1.05, sat=.7, rmul=.6)
    M['linen'] = cloth('linen_sofa', '#cdbfa6', 'linen', .34, .7); M['linend'] = cloth('linen_deep', '#5f3a2a', 'linen', .3, .7); M['indigo'] = cloth('linen_indigo', '#2b3145', 'linen', .3, .7); M['ochre'] = cloth('linen_ochre', '#b07a35', 'linen', .3, .7); M['bed'] = cloth('bed_linen', '#e4dccb', 'linen', .5, .5); M['sheer'] = bd.sheer('sheer', '#f0e6d6', .34); M['drape'] = bd.sheer('drape', '#c9b393', .0); M['rug'] = rug_mat(); M['cane'] = pbr('cane', 'oak_veneer_01', (.3, .3), tint='#e0c08d', val=1.1); M['fringe'] = plain('fringe', '#d8c8a8', .9)
    M['opal'] = emit('opal', '#ffe3bf', 2.4); M['opal']['lamp'] = 2.4; M['painting'] = pic('painting', 'painting', .5); M['cushion'] = pic('cushion', 'cushion', .95); [M.__setitem__(f'photo{i}', pic(f'photo{i}', f'photo{i}', .35, 1.)) for i in range(4)]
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
def drape(m, path, z0, z1, mat, pitch=.16, wave=.05, blow=0., out=(0, 1), seed=1, gather=0.):
    """Cloth that hangs in folds, and that the wind lifts: blow is how far its foot swings, out where to."""
    P = np.asarray(path, 'f8'); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1] + .001, .012); q = np.stack([np.interp(u, s, P[:, i]) for i in (0, 1)], 1); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1); r = np.random.default_rng(seed); a_ = r.uniform(0, 6, 5); zs = np.linspace(0, 1, 44); G = np.zeros((len(u), len(zs), 3)); o = np.array(out, 'f8'); v = u / s[-1]
    ph = 2 * np.pi * u / pitch + 1.2 * np.sin(u * 3.1 + a_[0]) + .8 * np.sin(u * 1.3 + a_[1])
    for j, f in enumerate(zs):
        g = 1 - f; am = wave * (.55 + .45 * g) * (1 + .3 * np.sin(u * 2.3 + a_[2])); d = np.sin(ph + .5 * np.sin(3 * f + a_[3])) * am; sw = blow * g ** 1.7 * (.55 + .45 * np.sin(v * np.pi * .9 + .5)) + blow * .16 * g * np.sin(v * 7 + g * 5.2 + a_[4]) + blow * .06 * g * np.sin(v * 17 - g * 9); G[:, j, :2] = q + n * d[:, None] + o * sw[:, None]; G[:, j, 2] = z0 + (z1 - z0) * f + abs(blow) * .30 * g ** 2 * (.6 + .4 * np.sin(v * 5 + a_[0]))
    m.grid(G, np.array([[(a * 1.7, z0 + (z1 - z0) * f) for f in zs] for a in u]), mat, True)
def frame(m, M, c, w, h, ax, picm, fr='bronzed', mat_=.05, wf=.022, d=.025, passe=True):
    """A picture on a wall. ax: the way it faces, 'y-' 'y+' 'x-' 'x+'."""
    a = 0 if ax[0] == 'y' else 1; sg = 1 if ax[1] == '+' else -1; pt = lambda u, v, o: (c[0] + u, c[1] + sg * o, c[2] + v) if a == 0 else (c[0] + sg * o, c[1] + u, c[2] + v); q = lambda u0, u1, v0, v1, o0, o1, mt: m.box(np.minimum(pt(u0, v0, o0), pt(u1, v1, o1)), np.maximum(pt(u0, v0, o0), pt(u1, v1, o1)), mt, .002, 1); W2, H2 = w / 2, h / 2
    for r in ((-W2, W2, H2 - wf, H2), (-W2, W2, -H2, -H2 + wf), (-W2, -W2 + wf, -H2, H2), (W2 - wf, W2, -H2, H2)): q(*r, 0, d, M[fr])
    q(-W2 + wf, W2 - wf, -H2 + wf, H2 - wf, 0, d * .45, M['ivory']); e = mat_ + wf if passe else wf; V = [pt(-W2 + e, -H2 + e, d * .5), pt(W2 - e, -H2 + e, d * .5), pt(W2 - e, H2 - e, d * .5), pt(-W2 + e, H2 - e, d * .5)]; U = [(0, 0), (1, 0), (1, 1), (0, 1)]; fl = (a == 0 and sg > 0) or (a == 1 and sg < 0); U = [(1 - x, y) for x, y in U] if fl else U; m.add(V[::-1] if fl else V, [(0, 1, 2, 3)], [U[::-1] if fl else U], M[picm])
def bent(m, M, x, y, rot):
    """A bentwood chair with a cane seat, as they stand in half the kitchens of the city."""
    co, si = math.cos(rot), math.sin(rot); w = lambda a, b, z: (x + a * co - b * si, y + a * si + b * co, F + z); K = M['walnut']; t = np.linspace(0, 2 * np.pi, 41)[:-1]; m.tube([w(.205 * math.cos(a), .205 * math.sin(a), .455) for a in t], .0185, K, 10, True); m.lathe(w(0, 0, .458), [(.001, 0), (.19, 0), (.19, .006), (.001, .004)], M['cane'], 40)
    a = np.linspace(0, np.pi, 30); m.tube([w(-.185, -.21, 0), w(-.180, -.19, .25), w(-.175, -.165, .46)] + [w(-.195 * math.cos(q), -.17 - .085 * (.35 + .65 * math.sin(q)), .52 + .40 * math.sin(q) ** .75) for q in a] + [w(.175, -.165, .46), w(.180, -.19, .25), w(.185, -.21, 0)], .0145, K, 10); m.tube([w(-.115 * math.cos(q), -.175 - .075 * math.sin(q), .47 + .30 * math.sin(q) ** .8) for q in a], .011, K, 8)
    for s in (-1, 1): m.tube([w(s * .15, .13, .45), w(s * .165, .16, .22), w(s * .19, .19, 0)], [.017, .015, .011], K, 10)
    m.tube([w(.155 * math.cos(q), .155 * math.sin(q), .20) for q in t], .009, K, 8, True)
def books(m, M, x0, x1, y, z, r, ax=0, h=.24):
    cs = [M[k] for k in ('bk0', 'bk1', 'bk2', 'bk3', 'bk4', 'bk5')]; x = x0
    while x < x1 - .02:
        w = r.uniform(.014, .042); hh = h * r.uniform(.74, 1.); d = r.uniform(.13, .17); lo, hi = ((x, y - d, z), (x + w - .0015, y, z + hh)) if ax == 0 else ((y - d, x, z), (y, x + w - .0015, z + hh)); m.box(lo, hi, cs[r.integers(6)], .002, 1); x += w
def shell(m, M):
    """Walls inside the brick, reveals, ceiling, skirting and cornice."""
    X, Y = 12.25, 8.75
    def side(k): f = Side(m, k, X, Y); f.o = f.o + np.array((-12.25, 8.75)); return f
    S, W_ = side(0), side(3); h = C - F; g = lambda z: z - .02
    def wall(f, a, b, holes, mat):
        xs = a; hs = sorted(holes)
        for q0, q1, z0, z1 in hs:
            f.b(xs, q0, -.41, -.38, F, C, mat); f.b(q0, q1, -.41, -.38, F + z1, C, mat); z0 > .03 and f.b(q0, q1, -.41, -.38, F, F + z0, mat); f.many([(q0 - .001, q0 + .018, -.41, -.24, F + z0, F + z1), (q1 - .018, q1 + .001, -.41, -.24, F + z0, F + z1), (q0, q1, -.41, -.24, F + z1 - .018, F + z1 + .001)], M['trim']); z0 > .03 and f.b(q0 - .04, q1 + .04, -.47, -.24, F + z0 - .02, F + z0 + .02, M['marble'])
            t = .085; f.many([(q0 - t, q0, -.43, -.40, F + (z0 if z0 > .03 else 0), F + z1 + t), (q1, q1 + t, -.43, -.40, F + (z0 if z0 > .03 else 0), F + z1 + t), (q0, q1, -.43, -.40, F + z1, F + z1 + t), (q0 - t - .02, q1 + t + .02, -.45, -.40, F + z1 + t, F + z1 + t + .03)], M['trim']); xs = q1
        f.b(xs, b, -.41, -.38, F, C, mat)
        ed = [a] + [v for q in hs if q[2] < .03 for v in (q[0] - .085, q[1] + .085)] + [b]
        for p, q in zip(ed[::2], ed[1::2]): f.many([(p, q, -.432, -.40, F, F + .15), (p, q, -.425, -.40, F + .15, F + .172), (p, q, -.445, -.40, F, F + .02)], M['trim'])
        f.many([(a, b, -.43, -.40, C - .155, C - .13), (a, b, -.425, -.40, C - .13, C - .09), (a, b, -.45, -.40, C - .09, C - .06), (a, b, -.49, -.40, C - .06, C - .03), (a, b, -.53, -.40, C - .03, C)], M['trim'])
    wall(S, .38, 10.45, [(.32, 6.68, 0, 2.76), (7.5, 10.0, .28, 2.83)], M['wall']); wall(S, 10.5, 17.45, [(10.875, 11.625, .43, 2.83), (12.875, 13.625, .43, 2.83), (14.32, 17.18, 0, 2.76)], M['wallb']); wall(W_, 10.5, 17.1, [(11.0, 13.5, .28, 2.83), (14.5, 17.0, .28, 2.83)], M['wall'])
    def inner(x0, x1, y, sg, mat, hole=None):              # a wall along x; sg: the way it faces
        lo, hi = (y, y + .14) if sg < 0 else (y - .14, y); R = [(x0, x1, F, C)] if not hole else [(x0, hole[0], F, C), (hole[1], x1, F, C), (hole[0], hole[1], F + hole[2], C)]
        for a, b, z0, z1 in R: m.bx((a, lo, z0), (b, hi, z1), mat)
        for a, b in ([(x0, x1)] if not hole else [(x0, hole[0] - .1), (hole[1] + .1, x1)]): y_ = (lo if sg < 0 else hi); m.bxs([(a, y_, F, b, y_ + sg * .03, F + .15), (a, y_, F + .15, b, y_ + sg * .022, F + .172)], M['trim'])
        y_ = lo if sg < 0 else hi; m.bxs([(x0, y_, C - .155, x1, y_ + sg * .03, C - .13), (x0, y_, C - .13, x1, y_ + sg * .025, C - .09), (x0, y_, C - .09, x1, y_ + sg * .05, C - .06), (x0, y_, C - .06, x1, y_ + sg * .09, C - .03), (x0, y_, C - .03, x1, y_ + sg * .13, C)], M['trim'])
    inner(X0, X1, Y1, -1, M['wall'], (-18.45, -17.05, 2.62)); m.bxs([(X1, Y0 - .1, F, X1 + .14, Y1, C), (BX1, .3, F, BX1 + .1, BY1 + .1, C)], M['wall']); m.bxs([(X1 - .03, Y0, F, X1, Y1, F + .15), (X1 - .09, Y0, C - .06, X1, Y1, C)], M['trim']); inner(BX0, BX1, BY1, -1, M['wallb'])
    m.bx((X0 - .3, Y0 - .1, C), (X1 + .1, 9.4, C + .1), M['ceil']); m.bx((BX0, Y0 - .1, C), (BX1 + .1, BY1 + .1, C + .1), M['ceil'])
    # a rose of plaster in the middle of the ceiling, where the lamp hangs
    m.lathe((-18.0, 3.2, C - .07), [(.001, .04), (.10, .03), (.13, .0), (.17, .0), (.20, .03), (.36, .045), (.39, .03), (.42, .03), (.44, .068)], M['trim'], 64)
    # the hall behind the double doors
    m.bxs([(-20.0, 8.6, F, -15.4, 8.7, C), (-20.1, Y1 + .1, F, -20.0, 8.7, C), (-15.4, Y1 + .1, F, -15.3, 8.7, C)], M['wallb']); T_ = M['trim']
    for x in (-18.45, -17.05 - .02): m.bx((x, Y1 - .02, F), (x + .02, Y1 + .16, F + 2.62), T_)
    m.bxs([(-18.45 - .10, Y1 - .035, F, -18.45, Y1, F + 2.72), (-17.05, Y1 - .035, F, -16.95, Y1, F + 2.72), (-18.45, Y1 - .035, F + 2.62, -17.05, Y1, F + 2.72), (-18.60, Y1 - .055, F + 2.72, -16.90, Y1, F + 2.76)], T_)
    return S, W_
def leaf(m, M, hinge, ang, w, h, sg=1):
    """One half of a tall double door, with panes above and a panel below; ang turns it on its hinge."""
    co, si = math.cos(ang), math.sin(ang)
    def b(u0, u1, z0, z1, d0=-.02, d1=.02, mt='oakd'):
        V = [(hinge[0] + u * co - d * si, hinge[1] + u * si + d * co, F + z) for z in (z0, z1) for u, d in ((u0, d0), (u1, d0), (u1, d1), (u0, d1))]; L_ = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; m.add(V, L_, [[(V[i][2] if k > 1 else 0, (u0, u1, u1, u0)[i % 4] if k in (2, 4) else (d0, d0, d1, d1)[i % 4]) for i in f] for k, f in enumerate(L_)], M[mt])
    s = .10; b(0, s, 0.01, h); b(w - s, w, 0.01, h); b(s, w - s, .01, .16); b(s, w - s, .78, .90); b(s, w - s, h - s, h); b(s + .01, w - s - .01, .16, .78, -.010, .010); b(s + .06, w - s - .06, .24, .70, -.018, .018); b(w / 2 - .014, w / 2 + .014, .90, h - s, -.014, .014)
    for z in (1.42, 1.94): b(s, w - s, z - .014, z + .014, -.014, .014)
    V = [(hinge[0] + u * co, hinge[1] + u * si, F + z) for u, z in ((s, .9), (w - s, .9), (w - s, h - s), (s, h - s))]; m.add(V, [(0, 1, 2, 3)], [[(0, 0)] * 4], M['glass']); q = w - .05; m.tube([(hinge[0] + q * co - d * si, hinge[1] + q * si + d * co, F + 1.05) for d in (-.06, .06)], .008, M['brass'], 8)
    for d in (-.055, .055): m.tube([(hinge[0] + (q - u) * co - d * si, hinge[1] + (q - u) * si + d * co, F + 1.05) for u in (0, .11)], .008, M['brass'], 8)
def living(m, M, S, W_, col):
    r = np.random.default_rng(3); T_ = M['timber']
    # ---- the doors to the balcony: four leaves in timber, the two in the middle slid behind the others ----
    def pan(a, b, d):
        w = .075; S.many([(a, a + w, d - .028, d + .028, F + .02, F + 2.76), (b - w, b, d - .028, d + .028, F + .02, F + 2.76), (a, b, d - .028, d + .028, F + .02, F + .14), (a, b, d - .028, d + .028, F + 2.67, F + 2.76), (a, b, d - .02, d + .02, F + 2.18, F + 2.22)] + [(a + (b - a) * q - .013, a + (b - a) * q + .013, d - .016, d + .016, F + .14, F + 2.67) for q in (1 / 3, 2 / 3)], M['oakd']); S.pane(a + w, b - w, d, F + .14, F + 2.67, M['glass'])
    a, b = .335, 6.665; o0, o1 = 2.05, 4.75; pan(a, o0 + .02, -.27); pan(o1 - .02, b, -.27); pan(a + .10, o0 + .10, -.335); pan(o1 - .10, b - .10, -.335); S.b(a, b, -.38, -.22, F - .01, F + .012, M['bronze'])
    m.tube([(X0 + .05, Y0 + .20, C - .26), (-17.45, Y0 + .20, C - .26)], .014, M['brass'], 12); [m.lathe((x, Y0 + .20, C - .26), [(.001, -.03), (.028, -.012), (.03, .0), (.028, .012), (.001, .03)], M['brass'], 16, axis='x') for x in (X0 + .06, -17.45)]
    c_ = bpy.data.objects; q = M3(); yy = Y0 + .20; zt = C - .27
    drape(q, [(-23.95, yy), (-22.55, yy)], F + .02, zt, M['sheer'], .15, .045, .75, (.30, 1), 4); drape(q, [(-19.75, yy), (-18.35, yy)], F + .02, zt, M['sheer'], .15, .045, 1.05, (-.35, 1), 9); drape(q, [(-24.02, yy), (-23.70, yy)], F + .015, zt, M['drape'], .10, .055, 0, seed=5); drape(q, [(-18.10, yy), (-17.66, yy)], F + .015, zt, M['drape'], .10, .055, 0, seed=6)
    for y0, y1 in ((.48, .66), (3.20, 3.52), (3.72, 3.98), (6.56, 6.80)): drape(q, [(X0 + .13, y1), (X0 + .13, y0)], F + .015, zt, M['drape'], .10, .04, 0, seed=int(y0 * 10))
    m.tube([(X0 + .13, .45, C - .26), (X0 + .13, 6.85, C - .26)], .014, M['brass'], 12); q.make('curtains', col)
    for x0, x1 in ((-17.3, -16.98), (-14.52, -14.2)): q = M3(); drape(q, [(x0, yy - .06), (x1, yy - .06)], F + .015, zt, M['drape'], .10, .04, 0, seed=int(-x0)); q.make('curtain_b', col)
    # ---- the doors to the hall ----
    leaf(m, M, (-18.43, Y1 + .07), math.radians(96), .69, 2.60); leaf(m, M, (-17.07, Y1 + .07), math.radians(84), .69, 2.60); light('POINT', (-17.7, 7.9, F + 2.3), 42, '#ffd3a0', .15, name='hall'); frame(m, M, (-17.75, 8.6, F + 1.55), .62, .78, 'y-', 'photo2', 'walnut'); m.box((-18.5, 8.3, F + .80), (-17.0, 8.6, F + .84), M['walnutx'], .006); [m.box((x, 8.34, F), (x + .04, 8.56, F + .8), M['walnut'], .004) for x in (-18.45, -17.09)]
    # ---- the rug, with its fringe ----
    rx, ry, rl, rw = -21.75, 3.35, 3.45, 2.35; n = 60; gx, gy = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, 40), indexing='ij'); zz = .010 + .0022 * np.sin(gx * 21) * np.sin(gy * 9 + 1); P = np.stack([rx + gx * rl, ry + gy * rw, F + zz], -1); m.grid(P, np.stack([gy + .5, gx + .5], -1), M['rug'], True)
    for s in (-1, 1):
        for y in np.linspace(-rw / 2 + .01, rw / 2 - .01, 150): e = r.normal(0, .012, 2); m.tube([(rx + s * rl / 2, ry + y, F + .010), (rx + s * (rl / 2 + .035), ry + y + e[0] * .5, F + .006), (rx + s * (rl / 2 + .085), ry + y + e[0], F + .003)], .0022, M['fringe'], 5)
    # ---- the sofa under the painting ----
    sx, sy = -22.15, 6.05; L2 = 1.42; Q = M['linen']; m.box((sx - L2, sy - .46, F + .13), (sx + L2, sy + .46, F + .30), Q, .035, 3)
    for i in (-1, 0, 1): m.blob((sx + i * .80, sy - .10, F + .385), (.795, .78, .19), Q, (.22, .16), n=(80, 32)); m.blob((sx + i * .80, sy + .30, F + .66), (.79, .23, .48), Q, (.25, .3), n=(80, 40), tilt=0)
    for s in (-1, 1): m.box((sx + s * (L2 + .01) - .10, sy - .47, F + .13), (sx + s * (L2 + .01) + .10, sy + .46, F + .62), Q, .06, 4); [m.cyl((sx + s * (L2 - .1), sy + y, F), .018, .14, M['walnut'], n=14) for y in (-.38, .38)]
    m.box((sx - L2, sy + .36, F + .3), (sx + L2, sy + .47, F + .80), Q, .045, 3)
    for x, k, a_ in ((-1.12, 'linend', .15), (-.78, 'cushion', -.12), (1.08, 'ochre', -.2)): it.pillow(m, (sx + x, sy + .02, F + .70), .50, M[k], a_, 1.2)
    frame(m, M, (sx + .02, Y1, F + 1.78), 1.75, 1.06, 'y-', 'painting', 'walnut', 0, .03, .045, False)
    # throw over the arm
    t = np.linspace(0, 1, 40); prof = np.array([(sx - L2 - .125, F + .22), (sx - L2 - .122, F + .60), (sx - L2 - .09, F + .635), (sx - L2 + .07, F + .635), (sx - L2 + .105, F + .60), (sx - L2 + .11, F + .50), (sx - L2 + .25, F + .488), (sx - L2 + .52, F + .492)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; X_, Z_ = np.interp(t * s[-1], s, prof[:, 0]), np.interp(t * s[-1], s, prof[:, 1]); v = np.linspace(-.24, .20, 30); m.grid(np.array([[(x + .004 * math.sin(b_ * 40), sy - .12 + b_ + .02 * math.sin(a_ * 6), z + .010 + .005 * math.sin(b_ * 55 + a_ * 5)) for b_ in v] for a_, x, z in zip(t, X_, Z_)])[:, ::-1], np.array([[(a_, b_) for b_ in v] for a_ in t]), M['indigo'], True)
    # ---- the low table, two chairs, a lamp ----
    tx, ty = -21.95, 4.05; m.lathe((tx, ty, F + .345), [(.001, 0), (.44, 0), (.462, .008), (.468, .018), (.462, .028), (.44, .034), (.001, .034)], M['marble'], 80); [m.tube([(tx + .33 * math.cos(a), ty + .33 * math.sin(a), F + .345), (tx + .40 * math.cos(a), ty + .40 * math.sin(a), F + .015)], [.018, .012], M['walnut'], 12) for a in (.6, 2.7, 4.8)]; z = F + .380
    m.box((tx - .30, ty - .02, z), (tx - .04, ty + .17, z + .025), M['bk1'], .003, rot=.2); m.box((tx - .28, ty - .01, z + .0255), (tx - .05, ty + .15, z + .047), M['bk4'], .003, rot=.05); yd.tumbler(m, M, tx + .16, ty - .20, z, True); m.lathe((tx + .15, ty + .14, z), [(.001, 0), (.05, .001), (.075, .05), (.062, .11), (.03, .15), (.026, .19), (.034, .205), (.030, .205), (.022, .19), (.022, .15)], M['ceramic'], 40)
    ch = center(model('modern_arm_chair_01')); put(ch, (-23.05, 2.35, F), math.radians(-48), 1, col); put(ch, (-20.55, 2.30, F), math.radians(38), 1, col); it.F = F; it.lamp_floor(m, M, -23.85, 5.1)
    pp = center(model('potted_plant_01')); put(pp, (-23.70, 3.62, F), 1.1, 1.05, col)
    # ---- the piano, photographs on it ----
    px, py = -19.72, Y1 - .04; K = M['black']; m.box((px - .74, py - .40, F + .62), (px + .74, py - .02, F + 1.18), K, .008); m.box((px - .77, py - .44, F + 1.18), (px + .77, py, F + 1.215), K, .008, 3); m.box((px - .74, py - .36, F + .06), (px + .74, py - .02, F + .62), K, .006); m.box((px - .74, py - .66, F + .60), (px + .74, py - .36, F + .70), K, .012, 3); m.box((px - .72, py - .37, F + .12), (px + .72, py - .355, F + .56), K, .004)
    for s in (-1, 1): m.box((px + s * .715 - .035, py - .66, F + .70), (px + s * .715 + .035, py - .38, F + .83), K, .02, 3); m.box((px + s * .70 - .03, py - .62, F), (px + s * .70 + .03, py - .56, F + .60), K, .006)
    n = 52; w = 1.34 / n; m.bxs([(px - .67 + i * w + .0008, py - .645, F + .70, px - .67 + (i + 1) * w - .0008, py - .50, F + .724) for i in range(n)], M['ivory']); m.bxs([(px - .67 + (i + 1) * w - .006, py - .60, F + .72, px - .67 + (i + 1) * w + .006, py - .50, F + .735) for i in range(n) if i % 7 in (0, 1, 3, 4, 5)], K); m.box((px - .30, py - .47, F + .92), (px + .30, py - .44, F + 1.12), K, .004, tilt=0) if False else None
    m.box((px - .21, py - .425, F + .84), (px + .02, py - .415, F + 1.13), M['ivory'], .001); m.box((px + .02, py - .425, F + .84), (px + .25, py - .415, F + 1.13), M['ivory'], .001)
    for x, w_, h_, k in ((-.55, .20, .26, 0), (-.32, .15, .20, 3), (.52, .24, .18, 1)): z_ = F + 1.216 + h_ / 2; frame(m, M, (px + x, py - .22, z_), w_, h_, 'y-', f'photo{k}', 'brass' if k == 3 else 'walnut', .02, .012, .016)
    m.lathe((px + .22, py - .22, F + 1.215), [(.001, 0), (.045, .001), (.07, .06), (.06, .13), (.028, .19), (.024, .23), (.034, .25), (.028, .25), (.018, .23)], M['clay'], 40); fl_ = yd.flat_plants(M); fw = M3()
    for i in range(9): a_ = i * 2.4; l = r.uniform(.30, .46); t = np.linspace(0, 1, 9); fw.tube(np.stack([px + .22 + .16 * t ** 1.6 * math.cos(a_) * (.5 + i % 3 * .3), py - .22 + .10 * t ** 1.6 * math.sin(a_), F + 1.42 + l * t], 1), .0016, M['vstem'], 5); yd.fl.leaves(fw, np.stack([px + .22 + .16 * t[4:] ** 1.6 * math.cos(a_) * (.5 + i % 3 * .3), py - .22 + .10 * t[4:] ** 1.6 * math.sin(a_), F + 1.42 + l * t[4:]], 1), r.normal(0, 1, (5, 3)), np.full(5, .035), 'oval', M['ear'], r, .3, .1, .1)
    fw.make('piano_grass', col); m.cyl((px, py - .98, F + .46), .17, .06, M['linend'], n=40, bev=.02); m.cyl((px, py - .98, F + .02), .02, .44, M['walnut'], n=16); [m.tube([(px, py - .98, F + .16), (px + .19 * math.cos(a), py - .98 + .19 * math.sin(a), F + .015)], .014, M['walnut'], 8) for a in (.8, 2.9, 5.0)]
    # ---- the cabinet with the good glasses ----
    cb = center(model('vintage_cabinet_01')); put(cb, (-15.62, Y1 - .34, F), 0, .98, col)
    # ---- the long table for guests ----
    X_, Y_, L_, B_ = -17.55, 3.05, 1.55, .50; m.box((X_ - L_, Y_ - B_, F + .715), (X_ + L_, Y_ + B_, F + .755), M['walnutx'], .012, 3, 'x'); m.box((X_ - L_ + .28, Y_ - B_ + .14, F + .64), (X_ + L_ - .28, Y_ + B_ - .14, F + .715), M['walnutx'], .004)
    for sx_ in (-1, 1):
        for sy_ in (-1, 1): m.lathe((X_ + sx_ * (L_ - .24), Y_ + sy_ * (B_ - .16), F), [(.024, 0), (.026, .02), (.022, .05), (.030, .30), (.042, .52), (.034, .58), (.045, .62), (.045, .715)], M['walnut'], 28)
    zt = F + .756; m.bx((X_ - L_ - .004, Y_ - .19, F + .52), (X_ - L_ - .001, Y_ + .19, zt + .003), M['runner']); m.bx((X_ + L_ + .001, Y_ - .19, F + .52), (X_ + L_ + .004, Y_ + .19, zt + .003), M['runner']); m.bx((X_ - L_ - .004, Y_ - .19, zt), (X_ + L_ + .004, Y_ + .19, zt + .003), M['runner']); zt += .003
    for i, x in enumerate((-1.05, -.36, .36, 1.05)): bent(m, M, X_ + x + r.normal(0, .02), Y_ + B_ + .22 + r.uniform(0, .05), math.pi + r.normal(0, .06)); bent(m, M, X_ + x + r.normal(0, .02), Y_ - B_ - (.22 if i != 2 else .42) - r.uniform(0, .05), r.normal(0, .06) + (.35 if i == 2 else 0))
    yd.jug(m, M, X_ - .10, Y_ + .02, zt, 1.12); pom = center(model('food_pomegranate_01')); bx = X_ + .52; m.lathe((bx, Y_, zt), [(.001, 0), (.075, .001), (.09, .012), (.17, .075), (.178, .085), (.168, .085), (.085, .020), (.001, .014)], M['clay'], 56); [put(pom, (bx + p, Y_ + q, zt + o), r.uniform(0, 6), .95, col, (r.normal(0, .3), r.normal(0, .3))) for p, q, o in ((.06, .035, .022), (-.062, .03, .022), (.0, -.07, .022), (.005, .0, .095))]
    m.box((X_ - .95, Y_ - .13, zt), (X_ - .42, Y_ + .13, zt + .018), M['oakd'], .006, 2, 'x'); yd.bread(m, M, X_ - .74, Y_ - .02, zt + .022, .12); yd.bread(m, M, X_ - .62, Y_ + .05, zt + .030, -.35)
    for x, y in ((-.62, -.36), (.05, -.36), (.18, .37), (-.75, .37)): yd.plate(m, M, X_ + x, Y_ + y, zt - .003, .115); yd.tumbler(m, M, X_ + x + .19, Y_ + y * .75, zt - .003)
    for i, x in enumerate((-.62, 0, .62)): z = F + 1.72 + (.0, .12, .04)[i]; m.tube([(X_ - .45 + x, Y_ + .15, z + .13), (X_ - .45 + x, Y_ + .15, C - .0)], .0035, M['bronzed'], 6); m.lathe((X_ - .45 + x, Y_ + .15, C - .034), [(.008, 0), (.05, .004), (.062, .034)], M['brass'], 32); m.lathe((X_ - .45 + x, Y_ + .15, z), [(.001, -.125)] + [(.125 * math.sin(a), -.125 * math.cos(a)) for a in np.linspace(.1, 2.8, 30)], M['opal'], 48); m.lathe((X_ - .45 + x, Y_ + .15, z + .115), [(.045, 0), (.045, .035), (.012, .05), (.001, .05)], M['brass'], 32); light('POINT', (X_ - .45 + x, Y_ + .15, z), 13, '#ffd6a6', .12, name='pendant')
    # ---- on the balcony ----
    s3 = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01', 'chair_02')]; put(s3[0], (-19.0, -.86, F), .4, 1, col); put(s3[1], (-19.75, -.70, F), 1.35, 1, col); put(s3[2], (-18.32, -.95, F), -1.7, 1, col)
    pot = bpy.data.collections['pot']
    for x, y, k, s in ((-24.0, -1.40, 0, 1.15), (-23.45, -1.42, 1, 1.0), (-22.95, -1.44, 0, .9), (-24.0, -.75, 3, 1.25), (-17.75, -1.40, 1, 1.1), (-20.9, -1.45, 0, .95), (-20.45, -1.44, 2, 1.)): put(pot, (x, y, F), x * 3, s, col); put(fl_['pot'][k], (x, y, F + .27 * s), x * 2, s, col)
def bedroom(m, M, S, col):
    pan = lambda a, b, d: (S.many([(a, a + .07, d - .028, d + .028, F + .02, F + 2.76), (b - .07, b, d - .028, d + .028, F + .02, F + 2.76), (a, b, d - .028, d + .028, F + .02, F + .14), (a, b, d - .028, d + .028, F + 2.67, F + 2.76)] + [(a + (b - a) * .5 - .013, a + (b - a) * .5 + .013, d - .016, d + .016, F + .14, F + 2.67)], M['oakd']), S.pane(a + .07, b - .07, d, F + .14, F + 2.67, M['glass']))
    pan(14.33, 15.78, -.27); pan(14.40, 15.86, -.335); q = M3(); drape(q, [(-10.05, .60), (-9.35, .60)], F + .02, C - .27, M['sheer'], .15, .045, .35, (.2, 1), 3); drape(q, [(-7.75, .60), (-7.25, .60)], F + .02, C - .27, M['drape'], .10, .055, 0, seed=8); drape(q, [(-10.35, .60), (-10.05, .60)], F + .02, C - .27, M['drape'], .10, .055, 0, seed=8); q.make('curtains_bed', col); m.tube([(-10.4, .60, C - .26), (-7.2, .60, C - .26)], .014, M['brass'], 10)
    bx, by = -10.3, 3.95; m.box((bx - .92, by - 1.1, F + .16), (bx + .92, by + 1.0, F + .32), M['walnutx'], .02); m.box((bx - .98, by + .98, F + .1), (bx + .98, by + 1.06, F + 1.15), M['linend'], .035, 3); m.blob((bx, by - .06, F + .44), (1.80, 2.06, .26), M['bed'], (.12, .14), n=(90, 40)); m.blob((bx, by - .42, F + .52), (1.94, 1.38, .20), M['bed'], (.18, .2), n=(90, 40)); [it.pillow(m, (bx + s * .45, by + .72, F + .74), .56, M['bed'], 0, 1.0) for s in (-1, 1)]; it.pillow(m, (bx, by + .52, F + .72), .44, M['cushion'], 0, 1.05); m.blob((bx, by - .85, F + .60), (1.98, .55, .07), M['ochre'], (.2, .3), n=(70, 20))
    for s in (-1, 1): x = bx + s * 1.28; m.box((x - .24, by + .62, F + .42), (x + .24, by + 1.04, F + .46), M['walnutx'], .008); m.box((x - .22, by + .64, F + .12), (x + .22, by + 1.02, F + .42), M['walnut'], .006); it.lamp_table(m, M, x, by + .83, F + .46)
    frame(m, M, (bx, BY1, F + 1.85), .95, .62, 'y-', 'photo1', 'walnut', .06, .02); light('POINT', (bx, 2.2, C - .5), 30, '#ffd6a6', .3, name='bed_room')
def drift(M, col, n=34):
    """Seeds of the dandelion that the wind has carried in through the balcony door. For the film; the still has none."""
    import meadow as md
    r = np.random.default_rng(12); S = [md.seed(M, f'drift{i}', 40 + i, 60) for i in range(3)]; P = np.array([(-21.3, -.2, F + 1.75), (-20.3, 1.6, F + 1.95), (-18.4, 3.1, F + 1.66), (-16.4, 4.2, F + 1.50), (-15.3, 4.9, F + 1.46)]); t = r.random(n) ** .72 * 4; i = np.minimum(t.astype(int), 3); q = P[i] + (P[i + 1] - P[i]) * (t - i)[:, None] + r.normal(0, 1, (n, 3)) * np.array((.40, .40, .17)) * (1.15 - .16 * t)[:, None]; scatter('drift', S, q, np.c_[r.normal(.5, .5, n), r.normal(0, .5, n), r.uniform(0, 6.28, n)], r.uniform(1.3, 1.8, n), r.integers(0, 3, n), col)
def build(M):
    if 'wine' not in M: yd.things(M)
    materials(M); [M.__setitem__(f'bk{i}', cloth(f'book{i}', c, 'linen', .2, .3, sheen=0)) for i, c in enumerate(('#5b2a22', '#2f3a34', '#c7b592', '#28304a', '#8a5a2c', '#6d6353'))]; M['runner'] = cloth('runner', '#d6c8ae', 'linen', .25, .8); M['ear'] = yd.fl.leafmat('dry_ear', '#b99a62', '#dcc593', .4)
    col = coll('home'); m = M3(); S, W_ = shell(m, M); boards(col, 'parquet', X0 - .02, Y0 - .06, X1, 8.62); boards(col, 'parquet_bed', BX0, Y0 - .06, BX1, BY1, seed=8); living(m, M, S, W_, col); bedroom(m, M, S, col); m.make('home', col)
