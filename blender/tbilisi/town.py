"""The city round the complex: old brick houses with tin roofs and timber balconies on the slopes, blocks of the seventies and
eighties behind them, a domed church, a mast on the ridge. Invented and set out freely; no real street is copied."""
from base import *
from blocks import Side, window
import flora as fl, land
def hip(m, X, Y, z, rise, mat, eave=.55, under=None):
    """A hipped roof over a rectangle, longer side along x or y."""
    X, Y = X + eave, Y + eave; k = min(X, Y) * .92; A_ = [(-X, -Y, z), (X, -Y, z), (X, Y, z), (-X, Y, z)]; R = [(-X + k, 0, z + rise), (X - k, 0, z + rise)] if X >= Y else [(0, -Y + k, z + rise), (0, Y - k, z + rise)]; sl = lambda d: math.hypot(d, rise)
    if X >= Y: F = [((A_[0], A_[1], R[1], R[0]), 2 * X, k, sl(Y)), ((A_[1], A_[2], R[1]), 2 * Y, k, sl(k)), ((A_[2], A_[3], R[0], R[1]), 2 * X, k, sl(Y)), ((A_[3], A_[0], R[0]), 2 * Y, k, sl(k))]
    else: F = [((A_[0], A_[1], R[0]), 2 * X, k, sl(k)), ((A_[1], A_[2], R[1], R[0]), 2 * Y, k, sl(X)), ((A_[2], A_[3], R[1]), 2 * X, k, sl(k)), ((A_[3], A_[0], R[0], R[1]), 2 * Y, k, sl(X))]
    for P, w, kk, l in F: m.add(P, [tuple(range(len(P)))], [((0, 0), (w, 0), (w - kk, l), (kk, l)) if len(P) == 4 else ((0, 0), (w, 0), (w / 2, l))], mat)
    m.add([(x, y, zz - .02) for x, y, zz in A_], [(3, 2, 1, 0)], [((0, 0), (2 * X, 0), (2 * X, 2 * Y), (0, 2 * Y))], under or mat); m.bxs([(-X, -Y - .02, z - .14, X, -Y + .03, z + .02), (-X, Y - .03, z - .14, X, Y + .02, z + .02), (-X - .02, -Y, z - .14, -X + .03, Y, z + .02), (X - .03, -Y, z - .14, X + .02, Y, z + .02)], under or mat)
def oldhouse(M, name, seed, nx=5, ny=3, floors=2, wall='old', gal='open', w=2.8, h=3.5):
    """gal: open timber gallery along the front, 'glass' glazed one, 'part' over half the front, '' none."""
    c = bpy.data.collections.new(name); m = M3(); r = np.random.default_rng(seed); X, Y = nx * w / 2, ny * w / 2; W_ = M[wall]; TM = M[('wood_a', 'wood_b', 'wood_c')[seed % 3]]; m.bx((-X - .06, -Y - .06, -6), (X + .06, Y + .06, .55), M['stone'])
    for k in range(4):
        f = Side(m, k, X, Y); n = nx if k % 2 == 0 else ny
        for fl_ in range(floors):
            z0 = .5 + fl_ * h; door = fl_ > 0 and k == 0 and gal
            for i in range(n):
                a, b = i * w, (i + 1) * w; ww = .95 if not door else 1.15; x0, x1 = (a + b - ww) / 2, (a + b + ww) / 2; s0, s1 = z0 + (.85 if not door else .1), z0 + 2.75; solid = r.random() < (.12 if k == 0 else .3)
                if solid: f.b(a, b, -.3, 0, z0, z0 + h, W_); continue
                f.many([(a, x0, -.3, 0, z0, z0 + h), (x1, b, -.3, 0, z0, z0 + h), (x0, x1, -.3, 0, z0, s0), (x0, x1, -.3, 0, s1, z0 + h)], W_); F = M['trim'] if seed % 2 else TM; f.pane(x0, x1, -.16, s0, s1, M['rooms2'], seed * 9 + k * 31 + fl_ * 3.4); f.many([(x0, x0 + .07, -.2, -.1, s0, s1), (x1 - .07, x1, -.2, -.1, s0, s1), (x0, x1, -.2, -.1, s1 - .07, s1), (x0, x1, -.2, -.1, s0, s0 + .07), ((x0 + x1) / 2 - .035, (x0 + x1) / 2 + .035, -.19, -.11, s0, s1), (x0, x1, -.19, -.11, s0 + (s1 - s0) * .7, s0 + (s1 - s0) * .7 + .05)], F)
                f.many([(x0 - .16, x1 + .16, 0, .07, s1 + .02, s1 + .2), (x0 - .22, x1 + .22, 0, .13, s1 + .2, s1 + .27), (x0 - .1, x1 + .1, 0, .1, s0 - .09, s0)], M['trim'] if wall != 'old' else W_)
            f.b(0, n * w, 0, .07, z0 + h - .22, z0 + h - .04, M['trim'] if wall != 'old' else W_)
    top = .5 + floors * h; f = Side(m, 0, X, Y); ex = 1.65
    if gal:
        g0, g1 = (0, nx * w) if gal != 'part' else (0, w * math.ceil(nx / 2)); n = int(round((g1 - g0) / 1.4)); st = (g1 - g0) / n
        for fl_ in range(1, floors):
            z0 = .5 + fl_ * h; f.b(g0 - .05, g1 + .05, 0, ex, z0 - .16, z0, TM); [f.b(a - .05, a + .05, 0, ex, z0 - .32, z0 - .16, TM) for a in np.linspace(g0 + .1, g1 - .1, n // 2 + 1)]; hh = h - .25
            f.many([(a - .055, a + .055, ex - .13, ex - .02, z0, z0 + hh) for a in np.linspace(g0 + .05, g1 - .05, n + 1)] + [(g0, g1, ex - .15, ex, z0 + hh - .16, z0 + hh), (g0, g1, ex - .13, ex - .01, z0 + .95, z0 + 1.02), (g0, g1, ex - .11, ex - .04, z0 + .12, z0 + .17)], TM)
            if gal == 'glass': f.b(g0, g1, ex - .10, ex - .05, z0, z0 + .95, TM); f.pane(g0, g1, ex - .06, z0 + 1.0, z0 + hh - .16, M['rooms2'], seed * 3); f.many([(g0, g1, ex - .08, ex - .03, z, z + .03) for z in (z0 + 1.5, z0 + 1.95, z0 + 2.4)] + [(a - .015, a + .015, ex - .08, ex - .03, z0 + 1, z0 + hh) for a in np.arange(g0 + .3, g1, .47)], TM)
            else:
                f.many([(a, a + .035, ex - .09, ex - .06, z0 + .17, z0 + .95) for a in np.arange(g0 + .12, g1, .14)], TM)
                for a in np.linspace(g0 + .05, g1 - .05, n + 1)[:-1]:
                    b = a + st; rr_ = st / 2 - .06; t = np.linspace(0, np.pi, 13); f.curve(np.stack([(a + b) / 2 - rr_ * np.cos(t), z0 + hh - .62 + .42 * np.sin(t)], 1), .06, ex - .10, ex - .05, TM); f.b(a + .05, b - .05, ex - .09, ex - .06, z0 + hh - .22, z0 + hh - .16, TM)
            for x in (g0, g1 - .05): f.many([(x, x + .05, 0, ex, z0 + .95, z0 + 1.02), (x, x + .05, 0, ex, z0 + hh - .16, z0 + hh)] + [(x, x + .035, y, y + .035, z0, z0 + .95) for y in np.arange(.1, ex, .14)], TM)
        m.bx((-X + g0 - .3, -Y - ex - .35, top - .06), (-X + g1 + .3, -Y, top + .02), M['tin'])
    hip(m, X, Y, top, min(X, Y) * .52, M['tin'], .5, TM)
    for _ in range(int(r.integers(1, 4))): x, y = r.uniform(-X * .7, X * .7), r.uniform(-Y * .6, Y * .6); m.bx((x - .3, y - .22, top), (x + .3, y + .22, top + min(X, Y) * .52 + r.uniform(.4, .9)), W_); m.bx((x - .36, y - .28, top + min(X, Y) * .52 + .3), (x + .36, y + .28, top + min(X, Y) * .52 + .38), M['zinc'])
    if r.random() < .5: f = Side(m, 1, X, Y); f.b(.8, 1.5, .02, .35, 1.6, 2.1, M['ac'])
    m.make(name, c); return c
def panel(M, name, seed, nx=14, ny=4, floors=9, w=3.2, h=2.85, tone='panel_a'):
    """A block of concrete panels: loggias that every family has closed in its own way."""
    c = bpy.data.collections.new(name); m = M3(); r = np.random.default_rng(seed); X, Y = nx * w / 2, ny * w / 2; m.bx((-X - .1, -Y - .1, -7), (X + .1, Y + .1, 1.), M['stone']); W_ = M[tone]; infill = [M['inf%d' % i] for i in range(5)]
    logs = {i for i in range(nx) if i % 4 in (1, 2)}
    for k in range(4):
        f = Side(m, k, X, Y); n = nx if k % 2 == 0 else ny
        for q in range(floors):
            z0 = 1. + q * h; u = seed * 7 + k * 50 + q * 3.4
            for i in range(n):
                a, b = i * w, (i + 1) * w
                if k % 2 == 1 and i != 1: f.b(a + .015, b - .015, -.25, 0, z0 + .015, z0 + h - .015, W_); continue
                if k in (0, 2) and i in logs:
                    f.many([(a, a + .16, -1.2, .06, z0, z0 + h), (b - .16, b, -1.2, .06, z0, z0 + h), (a, b, -1.2, .06, z0 + h - .16, z0 + h)], W_); s = r.random()
                    if s < .62: g = infill[int(r.integers(5))]; hh = r.uniform(.8, 1.1); f.b(a + .16, b - .16, -.06, .02, z0, z0 + hh, g); f.pane(a + .16, b - .16, -.02, z0 + hh, z0 + h - .16, M['rooms2'], u + i); f.many([(x - .03, x + .03, -.05, .02, z0 + hh, z0 + h - .16) for x in np.linspace(a + .19, b - .19, int(r.integers(4, 7)))] + [(a + .16, b - .16, -.05, .02, z0 + hh, z0 + hh + .06), (a + .16, b - .16, -.05, .02, z0 + h - .22, z0 + h - .16)], M['trim'] if r.random() < .6 else M['zinc'])
                    else:
                        f.b(a + .16, b - .16, -.04, .03, z0, z0 + 1.0, W_ if s < .85 else infill[int(r.integers(5))]); f.pane(a + .16, b - .16, -1.1, z0, z0 + h - .16, M['rooms2'], u + i)
                        if r.random() < .5: f.many([(x, x + r.uniform(.3, .6), .22, .235, z0 + r.uniform(.1, .5), z0 + 1.05) for x in np.arange(a + .3, b - .6, .62)], M['cloth%d' % r.integers(3)])
                else:
                    x0, x1 = (a + b) / 2 - .72, (a + b) / 2 + .72; s0, s1 = z0 + .85, z0 + 2.3; f.many([(a + .015, x0, -.25, 0, z0 + .015, z0 + h - .015), (x1, b - .015, -.25, 0, z0 + .015, z0 + h - .015), (x0, x1, -.25, 0, z0 + .015, s0), (x0, x1, -.25, 0, s1, z0 + h - .015)], W_); f.pane(x0, x1, -.14, s0, s1, M['rooms2'], u + i); f.many([(x0, x0 + .06, -.17, -.08, s0, s1), (x1 - .06, x1, -.17, -.08, s0, s1), (x0, x1, -.17, -.08, s0, s0 + .06), (x0, x1, -.17, -.08, s1 - .06, s1), (x0 + .5, x0 + .55, -.16, -.09, s0, s1)], M['trim'])
                    if r.random() < .28: f.b(x1 + .08, x1 + .78, .02, .34, s0 - .3, s0 + .22, M['ac'])
    z1 = 1 + floors * h; m.bx((-X + .2, -Y + .2, 0), (X - .2, Y - .2, z1), M['joint']); m.bxs([(-X, -Y, z1, X, -Y + .25, z1 + .7), (-X, Y - .25, z1, X, Y, z1 + .7), (-X, -Y, z1, -X + .25, Y, z1 + .7), (X - .25, -Y, z1, X, Y, z1 + .7)], W_); m.bx((-X, -Y, z1 - .02), (X, Y, z1 + .05), M['roofing']); [m.bx((x - 1.8, -1.8, z1), (x + 1.8, 2, z1 + 2.6), W_) for x in np.arange(-X + 5, X, 14)]
    m.make(name, c); return c
def tower(M, name, seed, nx, ny, floors, wall, w=3.4, h=3.2):
    """A newer building, plain, far away."""
    c = bpy.data.collections.new(name); m = M3(); X, Y = nx * w / 2, ny * w / 2; r = np.random.default_rng(seed); bal = {i for i in range(nx) if r.random() < .4}; m.bx((-X, -Y, -7), (X, Y, 1), M['stone'])
    for k in range(4):
        f = Side(m, k, X, Y); n = nx if k % 2 == 0 else ny
        for q in range(floors):
            z0 = 1 + q * h; A_ = []
            for i in range(n): a, b = i * w, (i + 1) * w; A_ += [(a, a + .5, -.3, 0, z0, z0 + h), (b - .5, b, -.3, 0, z0, z0 + h), (a + .5, b - .5, -.3, 0, z0 + h - .5, z0 + h), (a + .5, b - .5, -.3, 0, z0, z0 + .3)]; f.pane(a + .5, b - .5, -.2, z0 + .3, z0 + h - .5, M['rooms2'], seed * 7 + k * 40 + q * 3.4)
            f.many(A_, M[wall]); f.many([(i * w + .1, (i + 1) * w - .1, 0, 1.3, z0 - .1, z0 + .05) for i in range(n) if i in bal and k != 1], M['slab']); f.many([(i * w + .1, (i + 1) * w - .1, 1.24, 1.3, z0, z0 + 1.) for i in range(n) if i in bal and k != 1], M['rail'])
            f.many([(i * w + w / 2 - .03, i * w + w / 2 + .03, -.24, -.16, z0 + .3, z0 + h - .5) for i in range(n)], M['dark'])
    z1 = 1 + floors * h; m.bx((-X, -Y, z1), (X, Y, z1 + .9), M[wall]); m.bx((-X + .4, -Y + .4, z1), (X - .4, Y - .4, z1 + .95), M['roofing']); m.bx((-3, -2, z1), (3, 3, z1 + 3.4), M[wall]); m.make(name, c); return c
def church(M, name):
    """A cross-domed church: four gabled arms, a tall drum with narrow windows, a pointed cone of stone. A plain type, no real one."""
    c = bpy.data.collections.new(name); m = M3(); S = M['tuff']; R = M['cone']; a, b, h, g = 5.2, 11.5, 11.5, 4.2
    def gable(x0, x1, y0, y1, h, g, along):
        m.bx((x0, y0, -8), (x1, y1, h), S)
        if along == 'x': my = (y0 + y1) / 2; o = .35; m.add([(x0 - o, y0 - o, h - .1), (x1 + o, y0 - o, h - .1), (x1 + o, my, h + g), (x0 - o, my, h + g)], [(0, 1, 2, 3)], [((0, 0), (x1 - x0, 0), (x1 - x0, 6), (0, 6))], R); m.add([(x1 + o, y1 + o, h - .1), (x0 - o, y1 + o, h - .1), (x0 - o, my, h + g), (x1 + o, my, h + g)], [(0, 1, 2, 3)], [((0, 0), (x1 - x0, 0), (x1 - x0, 6), (0, 6))], R); [m.add([(x, y0, h), (x, y1, h), (x, my, h + g - .2)], [(0, 1, 2) if x == x1 else (0, 2, 1)], [((y0, h), (y1, h), (my, h + g))] if x == x1 else [((y0, h), (my, h + g), (y1, h))], S) for x in (x0, x1)]
        else: mx = (x0 + x1) / 2; o = .35; m.add([(x0 - o, y1 + o, h - .1), (x0 - o, y0 - o, h - .1), (mx, y0 - o, h + g), (mx, y1 + o, h + g)], [(0, 1, 2, 3)], [((0, 0), (y1 - y0, 0), (y1 - y0, 6), (0, 6))], R); m.add([(x1 + o, y0 - o, h - .1), (x1 + o, y1 + o, h - .1), (mx, y1 + o, h + g), (mx, y0 - o, h + g)], [(0, 1, 2, 3)], [((0, 0), (y1 - y0, 0), (y1 - y0, 6), (0, 6))], R); [m.add([(x0, y, h), (x1, y, h), (mx, y, h + g - .2)], [(0, 1, 2) if y == y0 else (0, 2, 1)], [((x0, h), (x1, h), (mx, h + g))] if y == y0 else [((x0, h), (mx, h + g), (x1, h))], S) for y in (y0, y1)]
    gable(-b, b, -a, a, h, g, 'x'); gable(-a, a, -b * .85, b * .85, h, g, 'y'); m.bx((-b * .95, -b * .7, -8), (b * .95, b * .7, h * .55), S)
    for x, y, t in [(0, -b * .85 - .03, 0), (0, b * .85 + .03, 0), (-b - .03, 0, 1), (b + .03, 0, 1)]:                    # tall blind arches with a slit window
        for o, ww, hh in ((0, .5, 6.), (-2.4, .32, 4.4), (2.4, .32, 4.4)): lo, hi = ((x + o - ww / 2, y - .05, 3.4), (x + o + ww / 2, y + .05, 3.4 + hh)) if t == 0 else ((x - .05, y + o - ww / 2, 3.4), (x + .05, y + o + ww / 2, 3.4 + hh)); m.bx(lo, hi, M['dark'])
    z0 = h + g - 1.2; m.lathe((0, 0, z0), [(4.3, 0), (4.3, .5), (3.9, .6), (3.9, 7.4), (4.25, 7.6), (4.25, 8.1)], S, 12); m.lathe((0, 0, z0 + 8.0), [(4.55, 0), (.05, 7.6)], R, 12); m.bx((-.05, -.05, z0 + 15.5), (.05, .05, z0 + 17.4), M['gold']); m.bx((-.5, -.05, z0 + 16.6), (.5, .05, z0 + 16.7), M['gold'])
    for i in range(12): an = (i + .5) * math.pi / 6; m.box((3.72 * math.cos(an) - .22, 3.72 * math.sin(an) - .30, z0 + 1.4), (3.72 * math.cos(an) + .22, 3.72 * math.sin(an) + .30, z0 + 6.4), M['dark'], 0, rot=an)
    m.make(name, c); return c
def mast(M, name, h=118):
    c = bpy.data.collections.new(name); m = M3(); lv = np.linspace(0, 1, 17); R = lambda t: 9 * (1 - t) ** 1.5 + .9
    for i, (a, b) in enumerate(zip(lv, lv[1:])):
        mt = M['mast_r'] if (i // 2) % 2 else M['mast_w']; A_ = [np.array((R(a) * math.cos(q), R(a) * math.sin(q), a * h)) for q in (0, 2.094, 4.189)]; B_ = [np.array((R(b) * math.cos(q), R(b) * math.sin(q), b * h)) for q in (0, 2.094, 4.189)]
        for j in range(3): m.tube([A_[j], B_[j]], .38 - .2 * a, mt, 6); m.tube([A_[j], B_[(j + 1) % 3]], .16, mt, 5); m.tube([A_[(j + 1) % 3], B_[j]], .16, mt, 5); m.tube([B_[j], B_[(j + 1) % 3]], .16, mt, 5)
    m.tube([(0, 0, h), (0, 0, h + 26)], [.5, .15], M['mast_r'], 6); [m.cyl((0, 0, h * q), 3.2, 2.2, M['mast_w'], n=20) for q in (.62, .8)]; m.make(name, c); return c
def materials(M):
    for i, c in enumerate(('#cba56a', '#c48e78', '#d9caab', '#a3a788', '#cfc3b0', '#b98360')): M[f'pl{i}'] = plaster(f'house_plaster{i}', c, .42, var=.3)
    M['tuff'] = plaster('tuff', '#b99f78', .35, bump=.8); M['trim'] = plaster('trim', '#d3c9b8', .2); M['wood_a'] = wood('old_wood_a', tint='#8d6547', val=.7, rough=.8); M['wood_b'] = wood('old_wood_b', tint='#b59876', val=.8); M['wood_c'] = wood('old_wood_c', 'smoked_walnut_veneer', '#a4876d', 1.2, .7, .9); M['ac'] = plain('ac_unit', '#c9c5bb', .6)
    M['panel_a'] = plaster('panel_a', '#b5aa99', .5, bump=.6, var=.3); M['panel_b'] = plaster('panel_b', '#c3b195', .5, bump=.6, var=.3); M['joint'] = plain('panel_joint', '#4c463e', .95); M['gold'] = plain('gilt', '#b98d3e', .3, 1.); M['mast_r'] = plain('mast_red', '#a3442f', .6); M['mast_w'] = plain('mast_white', '#d9d3c8', .6)
    for i, c in enumerate(('#cfc5b2', '#8a6f52', '#a8b09a', '#b58a63', '#77736a')): M[f'inf{i}'] = plain(f'infill{i}', c, .75)
    for i, c in enumerate(('#d8cfc0', '#9a5142', '#c9a86a')): M[f'cloth{i}'] = plain(f'laundry{i}', c, .9)
def trees(M):
    """The trees of the city; also used in the yard."""
    if 'trees' in M: return M['trees']
    bark = pbr('bark', 'bark_brown_02', (1.2, 1.2), val=.9) if os.path.exists(A + '/tex/bark_brown_02_d.jpg') else plain('bark', '#5b4c3c', .95, bump=.8); pl = pbr('bark_plane', 'bark_platanus', (1.4, 1.4), val=1.05) if os.path.exists(A + '/tex/bark_platanus_d.jpg') else plain('bark_plane', '#9a8f78', .9, bump=.5)
    g1, g2, g3, g4 = fl.leafmat('leaf_plane', '#4a6426', '#87a046'), fl.leafmat('leaf_lime', '#3b5720', '#6f8d38'), fl.leafmat('leaf_cypress', '#1c2c17', '#3a4f27', .15), fl.leafmat('leaf_pine', '#2b3d1f', '#5b6d36', .15); T_ = {}
    T_['plane'] = [fl.grow(f'plane{i}', 3 + i, pl, g1, 13.5 + i, 3.6, .25, (11, 8, 6), (56, 46, 50), (.50, .50, .46), 'plane', .19, 42, spread=.5) for i in range(3)]; T_['lime'] = [fl.grow(f'lime{i}', 13 + i, bark, g2, 9 + 1.3 * i, 2.2, .17, (11, 7, 6), (50, 46, 50), (.46, .50, .46), 'oval', .13, 48, spread=.4) for i in range(3)]
    T_['cypress'] = [fl.cypress(f'cypress{i}', i, bark, g3, 9.5 + 2.2 * i, .95 + .12 * i) for i in range(3)]; T_['pine'] = [fl.pine(f'pine{i}', i, bark, g4, 10.5 + 2 * i) for i in range(3)]; M['trees'] = T_; return T_
def build(M):
    materials(M); col = coll('town'); R = np.random.default_rng(21); T_ = trees(M); wl = ['old', 'pl0', 'old', 'pl1', 'pl2', 'pl3', 'old', 'pl4', 'pl5', 'pl0']
    O = [oldhouse(M, f'old{i}', i, *(p := [(5, 3, 2), (4, 3, 3), (6, 3, 2), (4, 4, 2), (7, 3, 3), (3, 3, 2), (5, 4, 3), (6, 4, 2), (4, 3, 2), (8, 3, 2)][i]), wall=wl[i], gal=('open', 'glass', 'open', 'part', 'open', '', 'glass', 'open', 'part', 'open')[i]) for i in range(10)]; dim = [(5, 3), (4, 3), (6, 3), (4, 4), (7, 3), (3, 3), (5, 4), (6, 4), (4, 3), (8, 3)]
    PA = [panel(M, 'pan0', 1, 16, 4, 9), panel(M, 'pan1', 2, 12, 4, 9, tone='panel_b'), panel(M, 'pan2', 3, 8, 6, 16), panel(M, 'pan3', 4, 20, 4, 5, tone='panel_b')]; TW = [tower(M, 'tow0', 5, 7, 6, 14, 'pl4'), tower(M, 'tow1', 6, 6, 5, 18, 'sand'), tower(M, 'tow2', 7, 9, 5, 10, 'terra')]
    kinds = O + PA + TW; P, RO, PK, SC = [], [], [], []; taken = [(-342, 520, 30), (-1082, -126, 62)]
    def slope(x, y): g = (land.z(x + 4, y) - land.z(x - 4, y), land.z(x, y + 4) - land.z(x, y - 4)); return math.atan2(-g[1], -g[0])
    def free(x, y, r): return all((x - a) ** 2 + (y - b) ** 2 > (.80 * (r + q)) ** 2 for a, b, q in taken)
    def ok(x, y): return not (-66 < x < 72 and -108 < y < 44) and math.hypot(x - 66, y + 302) > 74 and not (20 < x < 118 and -300 < y < -228) and land.dline(np.array([x]), np.array([y]), land.RIVER)[0] > 74
    for (x0, x1, y0, y1), share, tries, big in (((-190, 190, -222, -104), (1, 0, 0), 900, 0), ((-190, -62, -110, 90), (.95, .05, 0), 700, 0), ((66, 230, -240, 90), (.9, .1, 0), 800, 0), ((-420, 460, 44, 420), (.86, .14, .0), 2600, 1), ((-430, -170, -420, 60), (.94, .06, .0), 1700, 1), ((-700, 760, 380, 1100), (.42, .47, .11), 2600, 1), ((-1000, -420, -640, 420), (.93, .06, .01), 5200, 1), ((-1500, -900, -900, 900), (.2, .62, .18), 1300, 1), ((420, 1000, -300, 500), (.3, .5, .2), 900, 1), ((-480, 30, -900, -420), (.4, .45, .15), 900, 1)):
        for _ in range(tries):
            x, y = R.uniform(x0, x1), R.uniform(y0, y1); q = R.random(); k = int(R.integers(10)) if q < share[0] else 10 + int(R.integers(4)) if q < share[0] + share[1] else 14 + int(R.integers(3)); r = math.hypot(*dim[k]) * 1.4 + 1.2 if k < 10 else (26, 20, 17, 32)[k - 10] if k < 14 else 16
            if k >= 10 and -260 < x < 260 and -260 < y < 130: continue
            if k in (12, 14, 15) and -420 < x < 420 and y > 0 and y < 800: k = 10 if R.random() < .5 else 13; r = (26, 20, 17, 32)[k - 10]
            if not ok(x, y) or not free(x, y, r): continue
            a = slope(x, y) + math.pi / 2 + R.normal(0, .12) if k < 10 else R.choice([.12, .12 + math.pi / 2]) + R.normal(0, .06); h = [land.z(x + r * .6 * math.cos(t), y + r * .6 * math.sin(t)) for t in (0, 1.57, 3.14, 4.71)]
            if max(h) - min(h) > (9 if k < 10 else 11): continue
            taken.append((x, y, r)); P.append((x, y, np.mean(h) + .3)); RO.append(a); PK.append(k); SC.append(R.uniform(.92, 1.08) if k < 10 else 1)
    scatter('town', kinds, np.array(P), np.c_[np.zeros((len(P), 2)), RO], SC, PK, col); print('houses', len(P))
    cx, cy = -342, 520; put(church(M, 'church'), (cx, cy, land.z(cx, cy) + 1.5), *(.35, 1.5), col); put(church(M, 'church2'), (-1082, -126, land.z(-1082, -126) + 2.0), .1, 2.1, col); mx, my = -1085, 1475; put(mast(M, 'mast'), (mx, my, float(land.height(np.array([mx]), np.array([my]))[0]) - 4), .3, 1, col)
    # trees between the houses, dark cypresses, pines on the slopes
    tk = np.array(taken); from scipy.spatial import cKDTree; kd = cKDTree(tk[:, :2]); q = np.r_[np.c_[R.uniform(-420, 460, 26000), R.uniform(-330, 480, 26000)], np.c_[R.uniform(-1500, 1100, 14000), R.uniform(-900, 1150, 14000)]]; d, i = kd.query(q, 4); clear = np.all(d > tk[:, 2][i] * .58, 1); q = q[clear]; q = q[[ok(*p) for p in q]]; q = q[land.fbm(q[:, 0], q[:, 1], .013, 4) + R.normal(0, .3, len(q)) > -.30]
    pk = R.choice(12, len(q), p=[.10, .10, .09, .15, .14, .13, .05, .05, .04, .05, .05, .05]); K_ = [*T_['plane'], *T_['lime'], *T_['cypress'], *T_['pine']]; sc = R.uniform(.55, 1.05, len(q)) * np.where(pk < 3, .85, 1.0); scatter('town_trees', K_, np.c_[q, land.height(q[:, 0], q[:, 1]) - .15], np.c_[R.normal(0, .03, (len(q), 2)), R.uniform(0, 6.28, len(q))], sc, pk, col); print('trees', len(q))
    # woods of pine on the ridges, thinning out
    q = np.c_[R.uniform(-2600, 1500, 26000), R.uniform(650, 2700, 26000)]; h = land.height(q[:, 0], q[:, 1]); keep = (h > 95) & (land.fbm(q[:, 0], q[:, 1], .0045, 5) + R.normal(0, .12, len(q)) > .03); q, h = q[keep], h[keep]; pk = R.integers(0, 3, len(q)); scatter('ridge_pines', T_['pine'], np.c_[q, h - .3], np.c_[0 * q, R.uniform(0, 6.28, len(q))], R.uniform(.8, 1.5, len(q)), pk, col); print('pines', len(q))
