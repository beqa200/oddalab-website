"""The new building: curved travertine terraces over recessed glass, oak underneath, bronze between."""
import math, random, numpy as np
from lib import *
from plan import *
G = os.environ.get('FILM', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/tex'

def materials():
    M = {}
    M['trav'] = pbr('travertine', 'travertine', (2.4, 1.5), src=G, nrm=.8, spec=.4, joints=(2.2, 50, .005))
    M['travwall'] = pbr('travertine_wall', 'travertine_fine', (2.4, 2.4), src=G, nrm=.7, spec=.45, joints=(1.2, .6, .004))
    M['travsm'] = pbr('travertine_smooth', 'travertine_fine', (2.2, 2.2), src=G, nrm=.45, spec=.5, rmul=.62)
    M['silver'] = pbr('silver_travertine', 'silver_travertine', (2.4, 2.4), src=G, nrm=.5, rmul=.8, joints=(1.2, .6, .004))
    M['oak'] = pbr('oak_soffit', 'oak_veneer_01', (.9, .9), rot=math.pi / 2, sat=.86, val=.95, rmul=.95, nrm=.6, joints=(400, .16, .006))
    M['oakv'] = pbr('oak', 'oak_veneer_01', (1.0, 1.0), sat=.82, val=.95, rmul=.9, nrm=.5)
    M['walnut'] = pbr('walnut', 'smoked_walnut_veneer', (1.3, 1.3), rot=math.pi / 2, tint='#aa927a', sat=.62, val=.78, nrm=.4, rmul=.85)
    M['bronze'] = plain('bronze', '#4a3a2c', .34, .95); M['bronzed'] = plain('bronze_dark', '#2b2420', .42, .9); M['brass'] = plain('brass', '#a67f4a', .26, 1)
    M['lime'] = pbr('limewash', 'limewash', (3, 3), src=G, nrm=.7, spec=.3, tint='#f6f0e8'); M['white'] = plain('ceiling', '#efe9df', .9, spec=.2)
    M['stone'] = pbr('terrace_stone', 'silver_travertine', (2.4, 2.4), src=G, nrm=.35, rmul=1.05, val=1.05, joints=(1.2, .6, .004)); M['glass'] = glass()
    M['floor'] = pbr('oak_floor', 'herringbone_parquet', (3.4, 3.4), sat=.50, val=1.62, tint='#f0e6d8', rmul=1.0, nrm=.7, spec=.4)
    M['sheer'] = sheer('sheer', '#efe7da', .42); M['drape'] = sheer('drape', '#b7a58d', .0); M['strip'] = emit('strip', '#ffdcb8', 14); M['strip']['lamp'] = 14.0
    M['bulb'] = emit('bulb', '#ffe8cc', 9); M['bulb']['lamp'] = 9.0; M['dl'] = emit('downlight', '#ffe8cc', 22); M['dl']['lamp'] = 22.0; M['dl'].cycles.emission_sampling = 'NONE'; M['bulb'].cycles.emission_sampling = 'NONE'
    M['soil'] = plain('soil', '#2c2219', .95); M['moss'] = pbr('green_wall', 'limewash', (3, 3), src=G, flat='#5b5d48', nrm=.7, spec=.25); M['clay'] = pbr('clay_wall', 'limewash', (3, 3), src=G, flat='#a9826a', nrm=.7, spec=.25)
    return M

def sheer(name, col, clear):
    s = N(name); g = s.tex(G + '/linen_d.jpg', s.uv((1 / .5, 1 / .5))).outputs[0]; c = s.mix(1, lin(col), g, 'MULTIPLY')
    body = s.n('MixShader', {0: .5, 1: s.n('BsdfDiffuse', {0: c}).outputs[0], 2: s.n('BsdfTranslucent', {0: c}).outputs[0]}).outputs[0]
    return s.done(s.n('MixShader', {0: 1 - clear, 1: s.n('BsdfTransparent').outputs[0], 2: body}).outputs[0]) if clear else s.done(body)

def curtain(m, path, z, h, mat, wave=.055, pitch=.15, fold=1.0):
    """Hanging cloth along a plan curve, in soft folds."""
    P = np.asarray(path, 'f8'); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1], .018); q = np.stack([np.interp(u, s, P[:, i]) for i in (0, 1)], 1)
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1); ph = 2 * np.pi * u / pitch + 1.1 * np.sin(u * 3.1) + .7 * np.sin(u * 1.3 + 1)
    zs = np.array([0, .25, .6, 1]); G3 = np.zeros((len(u), len(zs), 3))
    for j, f in enumerate(zs):
        a = wave * (1.0 - .35 * f) * (1 + .3 * np.sin(u * 2.3 + f)); d = np.sin(ph + .25 * np.sin(4 * f)) * a; G3[:, j, :2] = q + n * d[:, None]; G3[:, j, 2] = z + h * f
    m.grid(G3, np.array([[(a * 1.6 * fold, z + h * f) for f in zs] for a in u]), mat, True)

BAND = [(-.62, -.40), (-.62, -.45), (-.20, -.45), (-.11, -.435), (-.04, -.385), (-.005, -.31), (.0, -.24), (.0, .02), (-.012, .025), (-.012, .045), (.0, .05), (.0, .37), (-.012, .44), (-.055, .495), (-.12, .52), (-.30, .52), (-.36, .505), (-.40, .46), (-.42, .40), (-.42, -.01)]
def ring(m, A1, B1, z, mat, up, uvs):
    """The flat strip between two curves with the same number of points."""
    P = np.stack([np.c_[A1, np.full(len(A1), z)], np.c_[B1, np.full(len(B1), z)]], 1); w = np.linalg.norm(B1 - A1, axis=1); s = np.r_[uvs, uvs[-1] + .15]; w = np.r_[w, w[:1]]
    UV = np.array([[(a, 0), (a, b)] for a, b in zip(s, w)]); 
    if up: P = P[:, ::-1]; UV = UV[:, ::-1]
    m.grid(P, UV, mat, False, closed_u=True)

def obox(m, c, t, L, d, z0, z1, mat, off=0, r=.004, grain='z'):
    """A box standing at plan point c, L long along t, d deep along the normal, moved out by off."""
    n = np.array((t[1], -t[0])); p = np.array(c) + n * off; m.box((p[0] - L / 2, p[1] - d / 2, z0), (p[0] + L / 2, p[1] + d / 2, z1), mat, r, 2, grain, rot=math.atan2(t[1], t[0]))

def facade(M, z, h, kinds, col, inset=0, name='f'):
    m, g = Mesh(), Mesh()
    B = bays(inset); random.seed(int(z * 10))
    for i, b in enumerate(B):
        k = kinds(i, b); a, c = b['a'], b['b']; t, n = b['t'], b['n']
        if not (k == 'open' and kinds(i - 1, B[i - 1]) == 'open'): obox(m, a, t, .055, .20, z, z + h, M['bronze'], .03)
        if k == 'open': obox(m, b['m'], t, b['L'], .09, z + h - .07, z + h, M['bronzed'], 0); continue
        obox(m, b['m'], t, b['L'], .07, z, z + .05, M['bronzed']); obox(m, b['m'], t, b['L'], .09, z + h - .07, z + h, M['bronzed'])
        if k == 'glass':
            e = [random.gauss(0, .0016) for _ in range(4)]                        # each pane sits a hair out of true, as real ones do
            q = [(*(a + n * e[0]), z + .05), (*(c + n * e[1]), z + .05), (*(c + n * e[2]), z + h - .07), (*(a + n * e[3]), z + h - .07)]; g.add(q, [(0, 1, 2, 3)], [((0, 0), (1, 0), (1, 1), (0, 1))], M['glass'])
        elif k == 'flute':
            u = np.linspace(0, b['L'], int(b['L'] / .012)); d = .035 * np.abs(np.sin(np.pi * u / .115)) ** .8; P = np.array([[(*(a + t * x + n * (y + .02)), zz) for zz in (z, z + h)] for x, y in zip(u, d)]); m.grid(P, np.array([[(x, zz) for zz in (z, z + h)] for x in u]), M['travsm'], True)
        elif k == 'wall': obox(m, b['m'], t, b['L'], .22, z, z + h, M['travwall'], 0)
        elif k == 'window':
            obox(m, a + t * .3, t, .6, .22, z, z + h, M['travwall']); obox(m, c - t * .3, t, .6, .22, z, z + h, M['travwall']); obox(m, b['m'], t, b['L'] - 1.2, .22, z, z + .9, M['travwall'])
            g.add([(*(a + t * .6), z + .9), (*(c - t * .6), z + .9), (*(c - t * .6), z + h - .07), (*(a + t * .6), z + h - .07)], [(0, 1, 2, 3)], [((0, 0), (1, 0), (1, 1), (0, 1))], M['glass'])
    m.make(name + '_frame', col); o = g.make(name + '_glass', col); o['glass'] = 1; return o

def floorplate(M, k, z, col, rail=True, planted=True):
    E, n, P, pn, s = edge(k); m = Mesh(); m.sweep(E, n, BAND, M['trav'], z=z)
    ring(m, P, E - n * .60, z - .40, M['oak'], False, s); ring(m, P, E - n * .41, z, M['stone'], True, s)
    if rail:
        q = E - n * .21; m.tube(np.c_[q, np.full(len(q), z + 1.04)], .021, M['bronze'], 10, True); m.tube(np.c_[q, np.full(len(q), z + .79)], .007, M['bronze'], 6, True)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[q, q[:1]], axis=0).T))]
        for d in np.arange(.3, L[-1], 1.75):
            i = min(np.searchsorted(L, d), len(q) - 1); m.cyl((*q[i], z + .5), .011, .53, M['bronze'], n=8, bev=0)
    # a warm line of light where the oak meets the glass, and small lamps in the oak
    lp = P + pn * .22; ring(m, lp, lp + pn * .035, z - .402, M['strip'], False, s)
    mid = P + (E - n * .6 - P) * .55; L = np.r_[0, np.cumsum(np.hypot(*np.diff(mid, axis=0).T))]
    for d in np.arange(1, L[-1], 2.6):
        i = np.searchsorted(L, d); m.cyl((*mid[i], z - .412), .045, .02, M['bronzed'], n=20, bev=0); m.cyl((*mid[i], z - .4135), .030, .002, M['dl'], n=16, bev=0)
    m.make(f'floor{k}', col); return E, n, P, pn, s

def rooms(M, z, col, seed, furnish=True, x0=-15.4, x1=15.4, shell=True):
    """Homes on the other floors, seen from outside: real rooms with walls, cloth, lamps and furniture."""
    rnd = random.Random(seed); m = Mesh(); P, n, s = rrect(inset=.12, step=.4)
    if shell: m.poly(P, z + .012, M['floor']); m.poly(P, z + CEIL, M['white'], up=False)
    m.box((x0 - .1, .5, z), (x1 + .1, .7, z + CEIL), M['lime'], 0); xs = [x0 + rnd.uniform(-.3, .5)]; end = x1
    while xs[-1] < end - 7.5: xs.append(xs[-1] + rnd.uniform(4.6, 6.4))
    walls = [M['lime'], M['lime'], M['moss'], M['clay'], M['walnut'], M['oakv']]
    for x0, x1 in zip(xs, xs[1:] + [end]):
        m.box((x1 - .08, -8.1, z), (x1 + .08, .5, z + CEIL), M['lime'], 0); w = rnd.choice(walls); m.box((x0 + .1, .40, z), (x1 - .1, .5, z + CEIL), w, 0); c = (x0 + x1) / 2; k = rnd.random()
        light('AREA', (c, -3.6, z + CEIL - .05), 95 * (x1 - x0) / 5 * rnd.choice([.35, .8, 1, 1.15]), rnd.choice(['#ffdcb6', '#ffe4c6', '#ffd6a8']), 2.2, sy=2.6)
        if not furnish or x1 - x0 < 3.4: continue
        m.box((c - 1.3, -2.6, z + .02), (c + 1.1, -1.7, z + .42), rnd.choice([M['boucle'], M['linen'], M['olive']]), .14, 3); m.box((c - 1.3, -1.95, z + .02), (c + 1.1, -1.68, z + .78), M['boucle'], .12, 3)
        m.box((c - .5, -4.2, z + .02), (c + .5, -3.5, z + .36), M['walnut'], .03); m.box((c - .9, .36, z + 1.1), (c + .5, .40, z + 2.1), rnd.choice([M['moss'], M['clay'], M['bronzed'], M['travsm']]), .01)
        if k > .3: m.lathe((c + 1.6, -1.6, z + 1.35), [(.0, .0), (.21, .0), (.17, .30), (.0, .30)], M['bulb'], 24); m.cyl((c + 1.6, -1.6, z), .012, 1.4, M['bronzed'], n=8)
        else: m.lathe((c, -4.8, z + 1.7), [(.001, 0), (.2, .03), (.33, .14), (.36, .25), (.33, .36), (.2, .47), (.001, .5)], M['bulb'], 24); m.cyl((c, -4.8, z + 2.2), .004, .9, M['bronzed'], n=6)
    m.make(f'rooms{seed}', col)
    if not shell: return
    cu = Mesh(); L = s[-1]; d = 0
    while d < L * .47:                                                              # cloth at the front and the right, drawn here and there
        w = rnd.uniform(.8, 2.8); i, j = np.searchsorted(s, d), np.searchsorted(s, min(d + w, L)); Q = (P - n * .16)[i:j]
        if len(Q) > 3: curtain(cu, Q, z + .03, CEIL - .05, M['sheer'] if rnd.random() < .75 else M['drape'])
        d += w + rnd.uniform(1.2, 5.5)
    cu.make(f'cloth{seed}', col)

def build(M):
    col = coll('building'); rnd = random.Random(3); out = {}
    for k, z in enumerate(LEVELS): out[k] = floorplate(M, k, z, col)
    def kinds(k):
        r = random.Random(40 + k); pick = {i: r.random() for i in range(80)}
        def f(i, b):
            if b['side'] == 'back': return 'window' if i % 2 else 'wall'
            if b['side'] in ('bl', 'br'): return 'wall'
            if k == APT:
                x = b['m'][0]
                if b['side'] == 'front' and (6.6 < x < 10.5 or -6.8 < x < -2.9): return 'open'
                return 'glass'
            return 'flute' if pick[i] < .17 and b['side'] in ('front', 'left', 'right') else 'glass'
        return f
    for k in range(3): facade(M, LEVELS[k], CEIL + .06, kinds(k), col, name=f'L{k}')
    for k in (0, 2): rooms(M, LEVELS[k], col, 10 + k)
    # the ground floor stands back behind round columns
    z, h = 0.0, 4.6 - .42; facade(M, .12, h - .12, lambda i, b: 'wall' if b['side'] in ('back', 'bl', 'br', 'left') else ('flute' if i in (2, 3) else 'glass'), col, inset=3.0, name='lobby'); m = Mesh()
    P, n, s = rrect(inset=1.2, step=.1)
    for d in np.arange(2.2, s[-1], 5.25):
        i = np.searchsorted(s, d); m.lathe((*P[i], 0), [(.30, 0), (.30, .06), (.27, .07), (.27, h - .05), (.31, h)], M['travsm'], 48)
    P, n, s = rrect(inset=3.1, step=.4); m.poly(P, .13, M['silver']); m.poly(P, h, M['oakv'], up=False); m.box((-12, .4, 0), (12, .7, h), M['walnut'], 0); m.box((-3, -.1, .12), (2.4, .9, 1.2), M['travsm'], .05, 3); m.box((5, -.6, .13), (7.4, .3, .55), M['boucle'], .15, 3); m.box((8, -2.6, .13), (9, -1.6, .55), M['olive'], .2, 3)
    for x in (-9, -4.5, 0, 4.5, 9): light('AREA', (x, -2.2, h - .06), 120, '#ffe0c0', 1.6, sy=2)
    for x in (-6, 0, 6): m.lathe((x, -2.6, 2.6), [(.001, 0), (.25, .03), (.42, .16), (.46, .3), (.42, .44), (.25, .57), (.001, .6)], M['bulb'], 32); m.cyl((x, -2.6, 3.2), .005, 1, M['bronzed'], n=6)
    P0, n0, s0 = rrect(step=.3); O = P0 + n0 * 3.4; m.poly(O, .055, M['silver']); m.sweep(O, n0, [(0, -.3), (0, .05), (-.02, .055)], M['silver'])
    # the top home, set back under a thin roof, with trees on its terrace
    z = LEVELS[3]; ins = 3.6; facade(M, z, CEIL, lambda i, b: 'flute' if b['side'] in ('back', 'bl', 'br') or i in (1, 2, 11) else 'glass', col, inset=ins, name='top'); P, n, s = rrect(inset=ins + .1, step=.4); m.poly(P, z + .012, M['floor']); m.poly(P, z + CEIL, M['white'], up=False); m.box((-11, .5, z), (11, .7, z + CEIL), M['oakv'], 0)
    for x in (-8, -1, 6): light('AREA', (x, -2, z + CEIL - .05), 80, '#ffe0c0', 2, sy=2)
    m.box((3, -2.6, z + .02), (6, -1.6, z + .45), M['boucle'], .15, 3); P, n, s = rrect(inset=0); P1, n1, s1 = rrect(inset=ins); ph = .35 * np.sin(P1[:, 0] * .33 + 1) * np.clip(-n1[:, 1] + .3, 0, 1); E = P1 + n1 * (2.35 + ph)[:, None]
    zr = z + CEIL + .32; m.sweep(E, n1, [(-.5, -.30), (-.10, -.30), (-.03, -.27), (0, -.2), (0, .06), (-.03, .12), (-.10, .15), (-.6, .15)], M['trav'], z=zr); ring(m, P1, E - n1 * .48, zr - .295, M['oak'], False, s1); m.poly(E - n1 * .5, zr + .10, M['stone']); lp = P1 + n1 * .2; ring(m, lp, lp + n1 * .035, zr - .297, M['strip'], False, s1)
    m.box((-6, .5, zr), (5, 5, zr + 1.5), M['bronzed'], .02); m.make('building_parts', col); return out
