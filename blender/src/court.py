"""The green court of the complex: a still pond, stone path, trees, shrubs, grasses, inside a low stone seat; paving round it."""
import math, numpy as np
from lib import *
from plan import *
G = os.environ.get('FILM', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/tex'; R = np.random.default_rng(5)

def catmull(pts, n=40, closed=False):
    P = np.array(pts, 'f8'); k = len(P); out = []
    for i in range(k if closed else k - 1):
        p = [P[(i + j) % k] if closed else P[min(max(i + j, 0), k - 1)] for j in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t ** 2 + (-p[0] + 3 * p[1] - 3 * p[2] + p[3]) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)
POND = catmull([(-27, -24), (-20, -17.6), (-9, -16.4), (2, -17.4), (9.6, -20.5), (10.2, -27), (7.6, -34), (4, -41), (-6, -44.5), (-15, -42), (-19, -35), (-26, -31)], 14, True)
PATH = catmull([(15, -72), (13.2, -60), (11.2, -50), (12.4, -40), (15.2, -31), (14.6, -23), (10.5, -16), (7.2, -11.2)], 20)
SPUR = catmull([(12.9, -36), (18, -33), (26, -31), (38, -33)], 20)

def dist_poly(p, poly):
    """Signed distance to a closed curve: negative inside."""
    p = np.asarray(p, 'f8'); d = np.full(len(p), 1e9); ins = np.zeros(len(p), bool); a = poly; b = np.roll(poly, -1, 0)
    for u, v in zip(a, b):
        e = v - u; w = p - u; t = np.clip((w @ e) / (e @ e), 0, 1)[:, None]; d = np.minimum(d, np.hypot(*(w - e * t).T))
        c = (u[1] > p[:, 1]) != (v[1] > p[:, 1]); 
        with np.errstate(divide='ignore', invalid='ignore'): x = u[0] + (p[:, 1] - u[1]) * e[0] / (e[1] if e[1] else 1e-9)
        ins ^= c & (p[:, 0] < x)
    return np.where(ins, -d, d)
def dist_line(p, line):
    p = np.asarray(p, 'f8'); d = np.full(len(p), 1e9)
    for u, v in zip(line, line[1:]):
        e = v - u; w = p - u; t = np.clip((w @ e) / (e @ e + 1e-12), 0, 1)[:, None]; d = np.minimum(d, np.hypot(*(w - e * t).T))
    return d
_n = [(R.uniform(0, 6.28), R.uniform(0, 6.28), f, a) for f, a in ((.05, 1), (.09, .6), (.17, .35), (.33, .18), (.6, .1))]; _d = [R.uniform(0, 6.28) for _ in _n]
def nz(x, y, s=1.0, o=0): return sum(a * np.sin(x * f * s * math.cos(d + o) + y * f * s * math.sin(d + o) + p + o * 7) * np.cos(y * f * s * 1.3 * math.cos(d + o) - x * f * s * 1.1 * math.sin(d) + q) for (p, q, f, a), d in zip(_n, _d))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
GX0, GX1, GY0, GY1 = -34.0, 27.0, -61.0, -12.4                  # the planted part of the court
def ground(x, y):
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8'); p = np.c_[x.ravel(), y.ravel()]; e = np.minimum.reduce([p[:, 0] - GX0, GX1 - p[:, 0], p[:, 1] - GY0, GY1 - p[:, 1]])
    flat = ss(.6, 6, np.minimum.reduce([dist_line(p, PATH) - 1.3, dist_poly(p, POND) - .5, e - .6])).reshape(x.shape); return (.22 + nz(x, y, 1.6) * .16) * flat

def clump(name, blades, hgt, spread, width, cols, lean=.6, plume=None, seed=1, base=.05, seg=4):
    """A grass plant: arching blades, with or without feathery heads."""
    r = np.random.default_rng(seed); m = Mesh()
    for b in range(blades):
        a = r.uniform(0, 6.283); rad = base * math.sqrt(r.random()); h = hgt * r.uniform(.55, 1.08); l = spread * r.uniform(.25, 1.1); w = width * r.uniform(.7, 1.2); d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); tw = r.uniform(-.6, .6); q = q * math.cos(tw) + np.array([0, 0, math.sin(tw)]) * .3
        t = np.linspace(0, 1, seg + 1); c = np.array([d * rad + d * l * u ** (1.2 + lean) + np.array([0, 0, h * (u - lean * .42 * u ** 3.2)]) for u in t]); ww = w * (1 - t ** 2.2) + .0004
        P = np.stack([c - q * ww[:, None], c + q * ww[:, None]], 1); m.grid(P, np.stack([np.stack([t * 0 + .1, t], 1), np.stack([t * 0 + .9, t], 1)], 1), cols[int(r.integers(len(cols)))], True)
        if plume and r.random() < plume[0]:
            e = c[-1]; dr = c[-1] - c[-2]; dr /= np.linalg.norm(dr)
            for k in range(plume[2]):
                u = r.random(); o = r.normal(0, 1, 3); o -= dr * (o @ dr); o /= np.linalg.norm(o); s0 = e + dr * plume[1] * (u - .35); s1 = s0 + (dr * .7 + o * .55) * plume[1] * .30 * (1.1 - u); g = np.cross(dr, o) * .0011
                m.add([s0 - g, s0 + g, s1], [(0, 1, 2)], [((0, 0), (1, 0), (.5, 1))], plume[3])
    o = m.make(name, bpy.data.collections.new(name)); c = o.users_collection[0]; return c

def trailer(name, strands, drop, cols, seed):
    """A plant that hangs over the stone edge: strands with small leaves."""
    r = np.random.default_rng(seed); m = Mesh(); V, F, U = [[] for _ in cols], [[] for _ in cols], [[] for _ in cols]
    for k in range(strands):
        x = r.uniform(-.55, .55); l = drop * r.uniform(.3, 1.05) * (1 - .55 * abs(x) / .55); y0 = r.uniform(-.30, -.12); n = int(l / .022) + 6; sw = r.uniform(-.10, .10); ph = r.uniform(0, 6)
        for i in range(n):
            t = i / n; y = y0 + (.5 - y0 - .32) * min(1, t * 3.2) * .62 + r.normal(0, .02); y = min(y, .10) if t < .3 else r.uniform(.03, .13); z = .16 * math.sin(min(t * 3.2, 1) * math.pi) - max(0, t - .22) * l * 1.25; c = np.array([x + sw * t + .03 * math.sin(t * 9 + ph) + r.normal(0, .022), y, z + .53])
            a = r.uniform(0, 6.283); s = r.uniform(.017, .034); d = np.array([math.cos(a) * .8, r.uniform(-.2, .6), -abs(math.sin(a)) - .3]); d /= np.linalg.norm(d); q = np.cross(d, r.normal(0, 1, 3)); q /= np.linalg.norm(q); j = int(r.integers(len(cols))); b = len(V[j]); V[j] += [c, c + d * s + q * s * .52, c + d * 2 * s, c + d * s - q * s * .52]; F[j].append((b, b + 1, b + 2, b + 3)); U[j].append(((.5, .2), (0, .6), (.5, 1), (1, .6)))
    for j, c in enumerate(cols):
        if V[j]: m.add(V[j], F[j], U[j], c)
    o = m.make(name, bpy.data.collections.new(name)); return o.users_collection[0]

def leafmat(name, a, b, trans=.35):
    s = N(name); uv = s.n('TexCoord').outputs['UV']; y = s.n('SeparateXYZ', {0: uv}).outputs[1]; oi = s.n('ObjectInfo').outputs['Random']; c = s.mix(y, lin(a), lin(b)); c = s.n('HueSaturation', {'Color': c, 'Hue': s.math('MULTIPLY_ADD', oi, .03, .485), 'Value': s.math('MULTIPLY_ADD', oi, .5, .75)}).outputs[0]
    d = s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .55, 'Specular IOR Level': .35}).outputs[0]; return s.done(s.n('MixShader', {0: trans, 1: d, 2: s.n('BsdfTranslucent', {0: c}).outputs[0]}).outputs[0])

def ground_mat():
    s = N('ground'); t = A + '/tex/'; tc = s.n('TexCoord').outputs['Object']; uv = lambda k, r=0: s.n('Mapping', {'Vector': tc, 'Scale': (k, k, k), 'Rotation': (0, 0, r)}).outputs[0]
    n1 = s.n('TexNoise', {'Vector': tc, 'Scale': .16, 'Detail': 5, 'Roughness': .62}).outputs[0]; n2 = s.n('TexNoise', {'Vector': tc, 'Scale': 1.7, 'Detail': 4}).outputs[0]
    f = s.math('MULTIPLY', s.math('SUBTRACT', s.math('ADD', n1, s.math('MULTIPLY', n2, .3)), .5), 5, clamp=True); a, b = s.tex(t + 'leafy_grass_d.jpg', uv(.33)).outputs[0], s.tex(t + 'forrest_ground_01_d.jpg', uv(.27, .7)).outputs[0]
    c = s.n('HueSaturation', {'Color': s.mix(f, a, b), 'Hue': .52, 'Saturation': .95, 'Value': .50}).outputs[0]; c = s.mix(.5, c, lin('#4d5229')); nm = s.n('NormalMap', {'Color': s.tex(t + 'leafy_grass_n.jpg', uv(.33), True).outputs[0], 'Strength': 1.0}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .92, 'Normal': nm, 'Specular IOR Level': .2}).outputs[0])

def water_mat():
    s = N('water'); c = s.n('TexCoord').outputs['Object']; n = lambda k, st: s.n('NormalMap', {'Color': s.tex(G + '/ripple_n.jpg', s.n('Mapping', {'Vector': c, 'Scale': (k, k, k)}).outputs[0], True).outputs[0], 'Strength': st}).outputs[0]
    nm = s.n('VectorMath', {0: n(.16, .030), 1: n(.61, .014)}, operation='ADD').outputs[0]; nm = s.n('VectorMath', {0: nm}, operation='NORMALIZE').outputs[0]
    g = s.n('NewGeometry'); inc = s.n('VectorMath', {0: g.outputs['Incoming']}, operation='SCALE'); inc.inputs['Scale'].default_value = -1; refl = s.n('VectorMath', {0: inc.outputs[0], 1: (0, 0, 1)}, operation='REFLECT').outputs[0]
    rc = s.n('Raycast', {'Position': g.outputs['Position'], 'Direction': refl, 'Length': 900}); ao = s.n('OutputAOV', {'Value': s.math('ADD', rc.outputs['Hit Distance'], s.math('MULTIPLY', s.math('SUBTRACT', 1, rc.outputs['Is Hit']), 900))}, aov_name='mirror')
    f = s.n('Fresnel', {'IOR': 1.333, 'Normal': nm}).outputs[0]; deep = s.n('BsdfDiffuse', {0: lin('#1d2117')}).outputs[0]
    return s.done(s.n('MixShader', {0: s.math('MULTIPLY_ADD', f, .97, .03), 1: deep, 2: s.n('BsdfGlossy', {'Color': (.95, .95, .93, 1), 'Roughness': .015, 'Normal': nm}).outputs[0]}).outputs[0])

def build(M, dens=1.0):
    col = coll('land'); m = Mesh()
    X, Y = np.meshgrid(np.arange(GX0, GX1 + .01, .4), np.arange(GY0, GY1 + .01, .4), indexing='ij'); Z = ground(X, Y); p = np.c_[X.ravel(), Y.ravel()]; dp = dist_poly(p, POND).reshape(X.shape); Z = np.where(dp < .25, -.9 * ss(.25, -1.2, dp) - .12 * (dp < .1), Z)
    gm = ground_mat(); m.grid(np.stack([X, Y, Z], -1), np.stack([X, Y], -1), gm, True); m.make('terrain', col)
    m = Mesh(); t = np.roll(POND, -1, 0) - np.roll(POND, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1)
    Q = np.roll(POND, -1, 0)
    if (POND[:, 0] * Q[:, 1] - POND[:, 1] * Q[:, 0]).sum() < 0: n = -n; P, n = POND[::-1], n[::-1]
    else: P = POND
    m.poly(P, -.055, water_mat()); st = pbr('basalt', 'silver_travertine', (2.4, 2.4), src=G, val=.34, sat=.6, nrm=.4, rmul=.9, joints=(1.6, 50, .006)); m.sweep(P, n, [(-.02, -.5), (-.02, .0), (0, .03), (.03, .04), (.42, .04), (.45, .03), (.46, -.1)], st, smooth=False); m.make('pond', col)
    # the path: long slabs, laid across the walk, with grass between
    m = Mesh(); slab = pbr('path_stone', 'silver_travertine', (2.4, 2.4), src=G, nrm=.5, val=.92, rmul=1.05)
    for line, w0 in ((PATH, 2.3), (SPUR, 1.7)):
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; d = .3
        while d < L[-1] - .5:
            c = np.array([np.interp(d, L, line[:, i]) for i in (0, 1)]); e = np.array([np.interp(d + .1, L, line[:, i]) for i in (0, 1)]) - c; a = math.atan2(e[1], e[0]); w = w0 + R.uniform(-.12, .12); o = R.uniform(-.1, .1); z = float(ground(*[np.array([v]) for v in c])[0])
            if dist_poly([c], POND)[0] > .8 and c[1] < -12.1 and not (line is SPUR and dist_line(np.array([c]), PATH)[0] < 1.75): m.box((c[0] - .36, c[1] - w / 2 + o, z - .08), (c[0] + .36, c[1] + w / 2 + o, z + .045), slab, .012, 2, 'y', rot=a)
            d += .86
    m.make('path', col)
    # ---- planting ----
    g1, g2, g3 = leafmat('blade', '#3c4a1f', '#7d8f45'), leafmat('blade_b', '#4a5426', '#9aa257'), leafmat('blade_dry', '#6b6634', '#c2ac6c'); pl = leafmat('plume', '#cdb58a', '#e8d9b8', .5)
    lawn = [clump(f'lawn{i}', 70, .075, .035, .0021, [g1, g1, g2], .3, seed=i, base=.17, seg=2) for i in range(4)]
    tall = [clump(f'tall{i}', 190, .78 + .12 * i, .55, .0032, [g1, g2, g2, g3], .75, (.22, .22, 26, pl), seed=20 + i, base=.10, seg=5) for i in range(3)]
    gold = [clump(f'gold{i}', 210, .62 + .1 * i, .38, .0022, [g3, g3, g2], .6, (.4, .20, 22, pl), seed=30 + i, base=.09, seg=5) for i in range(3)]
    one = lambda a, n: center(model(a, [n])); sh = [one('searsia_lucida', f'searsia_lucida_{k}_LOD0') for k in 'abcde'] + [one('searsia_burchellii', 'searsia_burchellii_medium_LOD0')]; fern = [one('fern_02', f'fern_02_{k}') for k in 'abcd']; rb = [one('wild_rooibos_bush', f'wild_rooibos_bush_{k}') for k in 'abc']
    rock = [one('namaqualand_boulder_02', 'namaqualand_boulder_02_LOD0'), one('namaqualand_boulder_05', 'namaqualand_boulder_05_LOD0'), one('boulder_01', 'boulder_01_LOD0')]
    for c in rock:
        for o in c.objects:
            for mt in o.data.materials:                 # the scans are red desert stone; here they are grey
                nt = mt.node_tree; pb = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); i = pb.inputs['Base Color']
                if i.links: hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .38; hs.inputs['Value'].default_value = .85; nt.links.new(i.links[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], i)
    def drop(kinds, p, smin, smax, name, tilt=.12, sink=.0, pick=None):
        inside = (p[:, 0] > GX0 + .5) & (p[:, 0] < GX1 - .5) & (p[:, 1] > GY0 + .5) & (p[:, 1] < GY1 - .4); p = p[inside]; pick = None if pick is None else np.asarray(pick)[inside]
        k = len(p); z = ground(p[:, 0], p[:, 1]); rot = np.c_[R.normal(0, tilt, k), R.normal(0, tilt, k), R.uniform(0, 6.283, k)]; return scatter(name, kinds, np.c_[p, z - sink], rot, R.uniform(smin, smax, k), R.integers(0, len(kinds), k) if pick is None else pick, col)
    def pts(k, x0, x1, y0, y1): return np.c_[R.uniform(x0, x1, k), R.uniform(y0, y1, k)]
    clear = lambda p, a=1.5, b=.55, c=.9: (np.minimum(dist_line(p, PATH) - a, dist_line(p, SPUR) - c) > 0) & (dist_poly(p, POND) > b) & ~((np.abs(p[:, 0]) < 20.8) & (p[:, 1] > -12.4) & (p[:, 1] < 12))
    p = pts(int(90000 * dens), -30, 34, -62, -11); d = dist_line(p, PATH); keep = (np.minimum(np.abs(d), dist_poly(p, POND)) < R.uniform(2, 26, len(p))) & (dist_poly(p, POND) > .5) & ((d > 1.18) | (R.random(len(p)) < .25)) & ~((np.abs(p[:, 0]) < 20.5) & (p[:, 1] > -12.2)); drop(lawn, p[keep], .8, 1.5, 'lawn', .05)
    bed = lambda p: nz(p[:, 0], p[:, 1], 3.2, 1); dp = lambda p: dist_poly(p, POND)
    p = pts(int(9000 * dens), -36, 36, -64, -10); q = dp(p); e = dist_line(p, PATH); front = (p[:, 1] > -15.6) & (np.abs(p[:, 0]) < 24); wt = np.exp(-((q - 1.5) / 1.3) ** 2) + np.exp(-((e - 2.5) / .8) ** 2) * .8 + front * .9 + .05; k = clear(p, 1.75, .75) & (wt * (.55 + .75 * (bed(p) > .05)) > R.uniform(.35, 1.6, len(p))); p = p[k]; b = bed(p + 9)
    drop(tall, p[b > .15], .75, 1.25, 'tallgrass'); drop(gold, p[b <= .15], .75, 1.3, 'goldgrass')
    p = pts(1500, -44, 44, -66, -10); k = clear(p, 2.4, 1.6) & (bed(p * 1.3 + 4) > .42) & ~((p[:, 0] < 8) & (p[:, 1] < -38) & (p[:, 0] > -22)); drop(sh, p[k][:200], .7, 1.3, 'shrubs', .06, .04)
    p = pts(1500, -24, 24, -17, -11.5); k = clear(p, 1.6, .6); drop(fern, p[k][:260], .8, 1.5, 'ferns'); p = pts(700, -34, 34, -60, -12); k = clear(p, 1.9, .8) & (bed(p * .8 + 20) > .3); drop(rb, p[k][:170], 1.0, 1.8, 'rooibos', .05)
    rk = np.array([(-22.6, -17.6), (10.9, -23.5), (11.3, -31), (9.2, -35.2), (-17.6, -43.6), (-27.8, -27.6), (17.4, -26), (17.9, -38), (-1, -15.6), (3, -45.2), (9.3, -44), (-29, -40), (24, -18)]); drop(rock, rk, .7, 1.35, 'rocks', .1, .12)
    fl = [clump(f'flower{i}', 46, .52 + .1 * i, .30, .0020, [g1, g2], .35, (.55, .055, 34, leafmat(f'petal{i}', a, b, .5)), seed=40 + i, base=.12, seg=4) for i, (a, b) in enumerate((('#e9dcc0', '#fff4de'), ('#c98f6a', '#efc09a')))]
    p = pts(5200, GX0, GX1, GY0, -34); q = dp(p); k = clear(p, 1.7, .7) & (q > .7) & (bed(p * .9 + 13) + .55 * np.exp(-((p[:, 1] + 58) / 3.5) ** 2) + .5 * np.exp(-((q - 1.6) / 1.4) ** 2) > R.uniform(-.15, 1.1, len(p))); p = p[k]; drop([*tall[:2], *gold, *fl], p, .62, 1.12, 'front_meadow', .1, 0, R.choice(7, len(p), p=[.16, .14, .17, .16, .15, .13, .09]))
    # trees: a wide one leaning over the pond, olives, slender ones before the house, a wood on the slope
    jac = center(model('jacaranda_tree', ['jacaranda_tree_LOD0'])); ol = [center(model('island_tree_01', ['island_tree_01_LOD0'])), center(model('island_tree_02', ['island_tree_02_LOD0']))]; sm = center(model('tree_small_02', ['tree_small_02_LOD0'])); zz = lambda x, y: float(ground(np.array([x]), np.array([y]))[0]) - .1
    for c, x, y, s, r in ((jac, -29.5, -27, .62, .4), (ol[0], 18.5, -31, 1.25, 1), (ol[1], -13.4, -14.2, 1.15, 2.2), (ol[1], 20.6, -18.2, 1.35, .3), (ol[0], -21.5, -13.2, 1.5, 4), (sm, -5.2, -14.3, 1.45, 0), (sm, 1.4, -14.6, 1.25, 2.4), (sm, 15.4, -14.0, 1.6, 4), (ol[0], -24, -48, 1.4, 5), (ol[1], 22, -47, 1.4, 1.7), (jac, 23.5, -52, .5, 2.1), (sm, 24.5, -25, 1.9, 1), (sm, -31.5, -36, 1.8, 3), (sm, -30, -16, 2.0, 3), (sm, -31, -55, 1.7, 1)): put(c, (x, y, zz(x, y)), r, s, col)
    # plants on the terraces, behind the stone edge
    P3, S3, K3 = [], [], []
    for k, z in enumerate(LEVELS):
        E, n, *_ = edge(k); s = np.r_[0, np.cumsum(np.hypot(*np.diff(E, axis=0).T))]; d = 0
        while d < s[-1] * .97:
            if R.random() < .52:
                for u in np.arange(d, d + R.uniform(2, 5.5), .34):
                    i = min(np.searchsorted(s, u), len(E) - 1)
                    if n[i, 1] > .4 or (k == APT and (6 < E[i, 0] < 12 or -8.5 < E[i, 0] < -1) and n[i, 1] < -.5): continue
                    P3.append((*(E[i] - n[i] * R.uniform(.55, .85)), z + .22)); S3.append(R.uniform(.85, 1.35)); K3.append(R.choice(9, p=[.13, .13, .13, .13, .1, .1, .1, .09, .09]))
            d += R.uniform(2.5, 7)
    ivy = [trailer(f'ivy{i}', 60, d, [leafmat(f'ivy_a{i}', '#33451f', '#5f7a3a', .3), leafmat(f'ivy_b{i}', '#445428', '#7f9150', .3)], 60 + i) for i, d in enumerate((.75, 1.15, .95))]; PI, RI, SI = [], [], []
    for k, z in enumerate(LEVELS):
        E, n, *_ = edge(k); s = np.r_[0, np.cumsum(np.hypot(*np.diff(E, axis=0).T))]; d = R.uniform(0, 5)
        while d < s[-1] * .97:
            for u in np.arange(d, d + R.uniform(1.2, 5.0), .55):
                i = min(np.searchsorted(s, u), len(E) - 1)
                if n[i, 1] > .5 or (k == APT and 7.5 < E[i, 0] < 11.2 and n[i, 1] < -.5): continue
                PI.append((*E[i], z)); RI.append((0, 0, math.atan2(n[i, 1], n[i, 0]) - math.pi / 2)); SI.append(R.uniform(.8, 1.2))
            d += R.uniform(6, 15)
    scatter('ivy', ivy, np.array(PI), np.array(RI), np.array(SI), R.integers(0, 3, len(PI)), col)
    kinds = tall[:2] + gold[:2] + [sh[2], sh[3], sh[4]] + fern[2:]; S3 = np.array(S3) * np.array([1, .9, 1.05, 1, .42, .45, .55, 1.25, 1.2])[np.array(K3)]
    scatter('terrace_plants', kinds, np.array(P3), np.c_[R.normal(0, .1, (len(P3), 2)), R.uniform(0, 6.28, len(P3))], S3, K3, col)
    for x, y, s, r in ((-9.5, -7.2, .62, 1), (9.4, -6.6, .7, 3), (14.6, -3.2, .55, 5), (-14.6, -2, .6, 2)): put(ol[1] if s > .58 else ol[0], (x, y, LEVELS[-1]), r, s, col)
    # the low stone seat round the garden, a line of light under it
    m = Mesh(); seat = pbr('seat_stone', 'silver_travertine', (2.4, 2.4), src=G, nrm=.4, val=1.0, joints=(1.8, 50, .006)); gaps = dict(s=(13.4, 1.9), e=(-31.6, 1.4), n=(8.2, 2.2))
    def run(a, b, w=.5):
        a, b = np.array(a, 'f8'), np.array(b, 'f8'); t = (b - a) / np.hypot(*(b - a)); L_ = np.hypot(*(b - a)); d_ = 0
        while d_ < L_ - .05:
            l = min(1.8, L_ - d_); c = a + t * (d_ + l / 2); r_ = math.atan2(t[1], t[0]); m.box((c[0] - l / 2 + .003, c[1] - w / 2, .30), (c[0] + l / 2 - .003, c[1] + w / 2, .46), seat, .008, 2, 'x', rot=r_); m.box((c[0] - l / 2, c[1] - w / 2 + .09, -.1), (c[0] + l / 2, c[1] + w / 2 - .09, .30), M['bronzed'], 0, rot=r_); d_ += l
        for s_ in (-1, 1): n_ = np.array((t[1], -t[0])) * s_ * (w / 2 - .075); c = (a + b) / 2 + n_; m.box((c[0] - L_ / 2, c[1] - .008, .283), (c[0] + L_ / 2, c[1] + .008, .299), M['strip'], 0, rot=math.atan2(t[1], t[0]))
    for a, b in (((GX0, GY0), (gaps['s'][0] - gaps['s'][1], GY0)), ((gaps['s'][0] + gaps['s'][1], GY0), (GX1, GY0)), ((GX1, GY0), (GX1, gaps['e'][0] - gaps['e'][1])), ((GX1, gaps['e'][0] + gaps['e'][1]), (GX1, GY1)), ((GX0, GY0), (GX0, GY1)), ((GX0, GY1), (-20, GY1)), ((20, GY1), (GX1, GY1))): run(a, b)
    m.make('garden_seat', col)
    # low lamps along the path
    m = Mesh(); L = np.r_[0, np.cumsum(np.hypot(*np.diff(PATH, axis=0).T))]
    for i, d in enumerate(np.arange(8, L[-1] - 2, 5.2)):
        j = np.searchsorted(L, d); e = PATH[min(j + 1, len(PATH) - 1)] - PATH[j - 1]; e /= np.hypot(*e); c = PATH[j] + np.array([e[1], -e[0]]) * 1.55 * (1 if i % 2 else -1)
        if dist_poly([c], POND)[0] < .7: continue
        z = float(ground(*[np.array([v]) for v in c])[0]); m.cyl((*c, z), .035, .52, M['bronzed'], n=20); m.cyl((*c, z + .53), .11, .018, M['bronzed'], n=28); m.cyl((*c, z + .516), .075, .012, M['bulb'], n=24, bev=0); light('SPOT', (*c, z + .51), 12, '#ffdcb8', .05, name='path_lamp')
    for o in [o for o in coll('lights').objects if o.name.startswith('path_lamp')]: o.data.spot_size = 2.5; o.data.spot_blend = .8
    m.make('path_lamps', col); return dict(sm=sm, ol=ol, jac=jac, sh=sh, tall=tall, gold=gold, ivy=ivy)
