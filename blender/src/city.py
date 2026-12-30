"""What lies round the complex: paving, a promenade, the river, and a city on both banks, every house with real windows."""
import math, random, numpy as np
from lib import *
from complex import block, roof, roomglass, G
import court
from building import obox
QY = -80.0; RY = -2.4; FAR = -265.0                      # the quay, the level of the river, the other bank

def river_mat():
    s = N('river'); c = s.n('TexCoord').outputs['Object']; n = lambda k, st, r=0: s.n('NormalMap', {'Color': s.tex(G + '/ripple_n.jpg', s.n('Mapping', {'Vector': c, 'Scale': (k, k * 1.7, k), 'Rotation': (0, 0, r)}).outputs[0], True).outputs[0], 'Strength': st}).outputs[0]
    nm = s.n('VectorMath', {0: n(.021, .10), 1: n(.09, .13, .5)}, operation='ADD').outputs[0]; nm = s.n('VectorMath', {0: nm, 1: n(.37, .10, 1.1)}, operation='ADD').outputs[0]; nm = s.n('VectorMath', {0: nm}, operation='NORMALIZE').outputs[0]
    f = s.n('Fresnel', {'IOR': 1.333, 'Normal': nm}).outputs[0]
    return s.done(s.n('MixShader', {0: s.math('MULTIPLY_ADD', f, .96, .04), 1: s.n('BsdfDiffuse', {0: lin('#26291f')}).outputs[0], 2: s.n('BsdfGlossy', {'Color': (.96, .96, .95, 1), 'Roughness': .07, 'Normal': nm}).outputs[0]}).outputs[0])

def hole_plane(m, x0, x1, y0, y1, hx0, hx1, hy0, hy1, z, mat):
    for a, b in (((x0, y0), (x1, hy0)), ((x0, hy1), (x1, y1)), ((x0, hy0), (hx0, hy1)), ((hx1, hy0), (x1, hy1))): m.poly([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], z, mat)

def build(M, trees, seed=8):
    col = coll('city'); R = np.random.default_rng(seed); m = Mesh()
    pave = pbr('paving', 'silver_travertine', (2.4, 2.4), src=G, nrm=.5, val=.86, sat=.8, rmul=1.0, joints=(.9, .45, .006)); quay = pbr('quay', 'silver_travertine', (2.4, 2.4), src=G, nrm=.6, val=.62, sat=.7, joints=(1.6, .8, .012)); road = pbr('road', 'clean_asphalt', (4, 4), val=2.0, sat=.5, tint='#e9dfd2'); far = plain('town_floor', '#6f675b', .95)
    hole_plane(m, -92, 92, QY, 84, court.GX0, court.GX1, court.GY0, court.GY1, 0, pave); hole_plane(m, -2500, 2500, QY, 5000, -92, 92, QY, 84, -.03, far); m.poly([(-2500, -5000), (2500, -5000), (2500, FAR), (-2500, FAR)], -.03, far)
    m.poly([(-2500, FAR - 1), (2500, FAR - 1), (2500, QY + 1), (-2500, QY + 1)], RY, river_mat())
    for y, d in ((QY, 1), (FAR, -1)): m.box((-900, y - .35, RY - 1), (900, y + .35, .02), quay, 0, grain='z'); m.box((-900, y - .45, 0), (900, y + .3, .16), pave, .01, grain='x')
    # the rail along the quay
    for x in np.arange(-150, 150, 1.6): m.box((x - .02, QY - .03, .1), (x + .02, QY + .03, 1.06), M['bronzed'], .004, 1)
    for z, r in ((1.08, .024), (.82, .009), (.6, .009), (.38, .009)): m.tube([(-150, QY, z), (150, QY, z)], r, M['bronze'], 8)
    # slender lamps on the promenade and in the court
    def post(x, y, a=0, h=4.6): m.cyl((x, y, 0), .055, h, M['bronzed'], r2=.04, n=16); m.cyl((x, y, 0), .11, .12, M['bronzed'], n=20); ca, sa = math.cos(a), math.sin(a); m.tube([(x, y, h - .02), (x + .7 * ca, y + .7 * sa, h + .05)], .025, M['bronzed'], 8); m.cyl((x + .7 * ca, y + .7 * sa, h - .01), .19, .05, M['bronzed'], n=28); m.cyl((x + .7 * ca, y + .7 * sa, h - .02), .16, .012, M['bulb'], n=24, bev=0); light('SPOT', (x + .7 * ca, y + .7 * sa, h - .03), 60, '#ffdcb0', .1, name='post').data.spot_size = 2.4
    for x in range(-84, 90, 14): post(x, QY + 5.5, -math.pi / 2)
    for x, y, a in ((-36.8, -52, 0), (-36.8, -38, 0), (-36.8, -24, 0), (29.8, -52, math.pi), (29.8, -38, math.pi), (29.8, -20, math.pi)): post(x, y, a, 4.2)
    m.make('quay_and_paving', col)
    # ---- trees along the quay and the streets ----
    sm, ol, jac = trees['sm'], trees['ol'], trees['jac']; kinds = [sm, ol[0], ol[1]]; mul = np.array([2.3, 2.0, 2.2]); print('tree heights', [round(c['size'][2] * k, 1) for c, k in zip([*kinds, jac], [2.3, 2.0, 2.2, .55])])
    P = [(x + R.normal(0, .3), QY + 9) for x in range(-91, 95, 7) if not -22 < x < 24] + [(x, FAR - 8 + R.normal(0, 1)) for x in np.arange(-500, 500, 9)] + [(x, FAR - 16 + R.normal(0, 2)) for x in np.arange(-500, 500, 12)] + [(34, y) for y in (-56, -46, -36, -26, -16)] + [(-34.5 - 2.2, y) for y in (3, 12, 22)] + [(x, 76) for x in range(-84, 90, 9)] + [(R.uniform(-320, 320), R.uniform(88, 420)) for _ in range(240)] + [(R.uniform(-420, 420), R.uniform(-640, FAR - 22)) for _ in range(520)] + [(s_ * R.uniform(80, 300), R.uniform(-72, 90)) for s_ in (-1, 1) for _ in range(60)]
    P = np.array(P); pk = R.choice(3, len(P), p=[.55, .25, .2]); scatter('street_trees', kinds, np.c_[P, np.zeros(len(P))], np.c_[0 * P, R.uniform(0, 6.28, len(P))], mul[pk] * R.uniform(.75, 1.15, len(P)), pk, col)
    # ---- green on the quay: ivy down its wall, beds of grass and shrubs along the walk, benches ----
    qp = [(x, QY - .36, .12) for x in np.arange(-150, 120, .5) if math.sin(x * .21) + .8 * math.sin(x * .083 + 2) + .5 * math.sin(x * .47) > -.25]; k = len(qp); scatter('quay_ivy', trees['ivy'], np.array(qp), np.zeros((k, 3)), R.uniform(1.0, 1.9, k), R.integers(0, 3, k), col)
    m = Mesh(); beds = [(x, x + 9.5) for x in np.arange(-88, 80, 14)]; soil = M['soil']; seat = pbr('bed_stone', 'silver_travertine', (2.4, 2.4), src=G, nrm=.4, val=.95, joints=(1.8, 50, .006)); gp, gk, gs = [], [], []
    for a, b in beds:
        y0, y1 = QY + 7.2, QY + 9.6
        for p, q in (((a, y0), (b, y0 + .3)), ((a, y1 - .3), (b, y1)), ((a, y0), (a + .3, y1)), ((b - .3, y0), (b, y1))): m.box((*p, 0), (*q, .42), seat, .008)
        m.box((a + .3, y0 + .3, .1), (b - .3, y1 - .3, .34), soil, 0); n_ = 120; gp += list(np.c_[R.uniform(a + .4, b - .4, n_), R.uniform(y0 + .4, y1 - .4, n_), np.full(n_, .34)]); gk += list(R.choice(7, n_, p=[.2, .2, .15, .2, .15, .05, .05])); gs += list(R.uniform(.7, 1.1, n_))
        m.box((a + 1.5, y0 - .75, .40), (a + 4.2, y0 - .25, .46), M['oakslat'] if 'oakslat' in M else M['oakv'], .008, 2, 'x'); [m.box((x, y0 - .7, 0), (x + .06, y0 - .3, .40), M['bronzed'], .004) for x in (a + 1.7, a + 3.9)]
    m.make('quay_beds', col); gk = np.array(gk); scatter('quay_grass', [*trees['tall'], *trees['gold'], trees['sh'][3]], np.array(gp), np.c_[R.normal(0, .06, (len(gp), 2)), R.uniform(0, 6.28, len(gp))], np.array(gs) * np.where(gk == 6, .7, 1), gk, col)
    # ---- the houses ----
    T = []
    def kind(name, nx, ny, w, h, wall, glass, h0=4.5, n=2, balc=None, lo=5, hi=12, gl=None, plant=True, **kw):
        b = [block(M, f'{name}{i}', nx, ny, w, h, wall, glass, balc=(balc(i) if balc else ()), seed=i, **kw) for i in range(n)]; g_ = dict(kw); g_.update(sill=0, head=.7); T.append(dict(fl=b, g=block(M, name + '_g', nx, ny, w, h0, wall, gl or M['shop'], **g_), r=roof(M, name + '_r', nx, ny, w, wall, plant=plant), nx=nx, ny=ny, w=w, h=h, h0=h0, lo=lo, hi=hi))
    kind('c_cream', 9, 4, 3.3, 3.2, M['cream'], M['rooms2'], balc=lambda i: {(0, 1 + i), (0, 4), (0, 6 + i), (2, 2 + i), (2, 5), (1, 1), (3, 2)}, pier=1.5, sill=.85, head=.5, lo=5, hi=9)
    kind('c_terra', 6, 5, 3.4, 3.3, M['terra'], M['rooms2'], balc=lambda i: {(0, i), (0, 4), (1, 2), (2, 3 - i), (3, 1 + i)}, pier=1.0, sill=.5, head=.5, lo=7, hi=15)
    kind('c_pale', 11, 5, 3.2, 3.3, M['pale'], M['rooms2'], balc=lambda i: {(0, 2 + i), (0, 5 + i), (0, 8 + i), (2, 3), (2, 7), (1, 1 + i), (3, 2 + i)}, pier=.7, sill=.0, head=.5, lo=6, hi=13)
    kind('c_grey', 7, 7, 3.3, 3.4, M['stonegrey'], M['rooms2'], pier=1.1, sill=.6, head=.6, lo=9, hi=22, balc=lambda i: {(0, 3), (1, 3), (2, 3), (3, 3), (0, 0 + i), (2, 5 + i)})
    kind('c_greige', 5, 6, 3.6, 3.4, M['greige'], M['rooms'], pier=.8, sill=.3, head=.5, lo=10, hi=24, balc=lambda i: {(0, i), (0, 3 + i), (1, 2), (1, 4), (3, 1 + i), (2, 2)})
    kind('c_office', 16, 10, 1.8, 3.9, M['bronzed'], M['office'], pier=.12, sill=.0, head=.55, mull=0, lo=9, hi=20, n=1)
    kind('c_glass', 14, 14, 1.8, 3.9, M['metal'], M['office'], pier=.10, sill=.0, head=.45, mull=0, lo=22, hi=44, n=1)
    allk = [c for t in T for c in (*t['fl'], t['g'], t['r'])]; idx = {id(c): i for i, c in enumerate(allk)}; Q, QR, QP = [], [], []
    def house(t, x, y, a, n, dz=0):
        z = dz
        for c, h in [(t['g'], t['h0'])] + [(t['fl'][i % len(t['fl'])], t['h']) for i in range(n)] + [(t['r'], 0)]: Q.append((x, y, z)); QR.append(a); QP.append(idx[id(c)]); z += h
    zones = [(-760, 760, 104, 900), (-760, -112, -66, 96), (112, 760, -66, 96), (-900, 900, -1150, FAR - 24)]
    for zi, (x0, x1, y0, y1) in enumerate(zones):
        for gx in np.arange(x0 + 24, x1, 52):
            for gy in np.arange(y0 + 20, y1, 47):
                d = math.hypot(gx, gy) if zi < 3 else math.hypot(gx, gy + 265)
                if R.random() < .12: continue
                core = math.exp(-(((gx - 210) / 170) ** 2 + ((gy + 620) / 190) ** 2)) + .7 * math.exp(-(((gx + 330) / 120) ** 2 + ((gy + 560) / 130) ** 2)) + .6 * math.exp(-(((gx + 170) / 130) ** 2 + ((gy - 420) / 160) ** 2)); k = int(R.choice(7, p=[.27, .19, .22, .13, .11, .06, .02])) if R.random() > core * .75 else int(R.choice([4, 5, 6, 6, 3]))
                t = T[k]; n = int(R.integers(t['lo'], t['hi'] + 1)); n = max(4, int(n * (.8 if zi == 3 and gy > FAR - 90 else 1) * (1 + .35 * core)))
                if zi == 2 and gx < 260: n = min(n, 5)                # low to the right: the evening sun comes over them
                a = float(R.choice([0, math.pi / 2, math.pi, -math.pi / 2])) + R.normal(0, .02) + (.08 if zi == 3 else 0); house(t, gx + R.normal(0, 3), gy + R.normal(0, 3), a, n)
    scatter('town', allk, np.array(Q), np.c_[np.zeros((len(Q), 2)), QR], np.ones(len(Q)), np.array(QP), col); print('town', len(Q), 'storeys', len(allk), 'kinds')
    # ---- hills at the edge of the plain ----
    hm = plain('hills', '#4a4a36', .95); m = Mesh(); a = np.linspace(0, 2 * np.pi, 500, endpoint=False)
    for r, h, sd in ((3600, 260, 1), (5200, 520, 2), (7800, 900, 3)):
        q = np.random.default_rng(sd); e = sum(k * np.abs(np.sin(a * f + p)) for f, k, p in [(f, k, q.uniform(0, 6)) for f, k in ((1.5, .5), (3.5, .35), (8, .2), (17, .1), (41, .045), (90, .02))]); e = h * (.25 + .75 * e / e.max()); G3 = np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(500, -20.)], 1), np.stack([np.cos(a) * r * 1.18, np.sin(a) * r * 1.18, e], 1)], 1); m.grid(G3[::-1], np.zeros((501, 2, 2)), hm, True, closed_u=True)
    m.make('hills', col)
