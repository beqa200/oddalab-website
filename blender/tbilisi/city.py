"""What stands round the complex: a wooded slope with a few low houses in gardens, and beyond it a city of today, houses of many sizes and
makes between trees, woods on the hills. All of it invented, no real place is copied."""
from base import *
from blocks import Side
import green, land
def materials(M):
    if 'rend0' in M: return
    for i, c in enumerate(('#d9d5cc', '#c9c2b5', '#b3aa9c', '#e2dfd8', '#a59a8b', '#8d8479')): M[f'rend{i}'] = plaster(f'render{i}', c, .16, var=.16)
    M['brk0'] = bricks('city_brick0', ['#8a6a58', '#947361', '#80614f', '#9c7c69'], '#9a8c7d', stain=.15, bump=.3); M['brk1'] = bricks('city_brick1', ['#a8998a', '#b3a595', '#9d8e7e', '#bcae9f'], '#aea293', stain=.15, bump=.3); M['brk2'] = bricks('city_brick2', ['#5f5650', '#6a605a', '#574e48', '#746a63'], '#7b726a', stain=.15, bump=.3)
    M['stone'] = plaster('plinth', '#8f877b', .3, bump=.8) if 'stone' not in M else M['stone']; M['clad'] = wood('cladding', tint='#b99b7c', val=.72, sat=.7, rot=math.pi / 2); M['metal'] = plain('city_metal', '#77746e', .5, .6); M['ac'] = plain('ac_unit', '#c9c5bb', .6); M['balg'] = glass('balustrade', .08, (.86, .90, .88, 1))
def house(M, name, seed, nx, ny, floors, wall, w=3.4, h=3.15, win=.55, low=.35, balc='stack', bands=False, frame='dark', setback=0, vert=False, base='stone'):
    """One house. win: how much of a bay is window; low: height of the parapet under it; balc: stack (some bays), wrap (all round, one side), alt (moved from storey to storey), none."""
    c = bpy.data.collections.new(name); m = M3(); r = np.random.default_rng(seed); X, Y = nx * w / 2, ny * w / 2; W_, S_, F = M[wall], M['slab'], M[frame]; m.bx((-X - .05, -Y - .05, -9), (X + .05, Y + .05, .3), M[base]); col_ = {k: set(r.choice(n, max(1, int(n * r.uniform(.25, .5))), False).tolist()) for k, n in ((0, nx), (1, ny), (2, nx), (3, ny))}
    for q in range(floors):
        z0 = .3 + q * h; top = setback and q >= floors - setback; dx = 2.2 if top else 0; x_, y_ = X - dx, Y - dx
        for k in range(4):
            f = Side(m, k, x_, y_); L = f.L; n = (nx if k % 2 == 0 else ny) - (1 if top else 0); bw = L / n; u = seed * 7 + k * 50 + q * 3.4
            for i in range(n):
                a, b = i * bw, (i + 1) * bw; full = top or (balc != 'none' and ((i in col_[k]) if balc == 'stack' else (k in (0, 1) if balc == 'wrap' else (i + q) % 3 == 0))); wr = .86 if full else win; s0 = .06 if full else low; x0, x1 = (a + b - wr * bw) / 2, (a + b + wr * bw) / 2; s1 = h - .42; g = -.18
                f.many([(a, x0, -.3, 0, z0, z0 + h), (x1, b, -.3, 0, z0, z0 + h), (x0, x1, -.3, 0, z0 + s1, z0 + h)] + ([(x0, x1, -.3, 0, z0, z0 + s0)]), W_); f.pane(x0, x1, g, z0 + s0, z0 + s1, M['rooms2'], u + i * .37); mid = (x0 + x1) / 2; f.many([(x0, x0 + .05, g - .04, g + .04, z0 + s0, z0 + s1), (x1 - .05, x1, g - .04, g + .04, z0 + s0, z0 + s1), (x0, x1, g - .04, g + .04, z0 + s1 - .05, z0 + s1), (x0, x1, g - .04, g + .04, z0 + s0, z0 + s0 + .05), (mid - .025, mid + .025, g - .04, g + .04, z0 + s0, z0 + s1)], F)
                if full and not top and q and balc != 'wrap': f.b(a + .08, b - .08, 0, 1.45, z0 - .16, z0 + .02, S_); f.many([(a + .08, b - .08, 1.40, 1.44, z0 + 1.02, z0 + 1.07)] + [(x, x + .018, 1.405, 1.435, z0, z0 + 1.02) for x in np.arange(a + .1, b - .1, .13)] + [(x, x + .03, 0, 1.44, z0 + 1.02, z0 + 1.07) for x in (a + .08, b - .11)], M['rail'])
            if balc == 'wrap' and k in (0, 1) and q and not top: f.b(-.0, L + (1.5 if k == 0 else 0), 0, 1.5, z0 - .18, z0 + .02, S_); f.pane(.05, L - .05, 1.44, z0 + .02, z0 + 1.05, M['balg']); f.b(.0, L, 1.42, 1.46, z0 + 1.03, z0 + 1.07, M['metal'])
            if bands: f.b(-.06, L + .06, 0, .07, z0 - .14, z0 + .10, S_)
            if vert: f.many([(i * bw - .09, i * bw + .09, 0, .22, z0, z0 + h) for i in range(n + 1)], S_ if bands else W_)
        if top and q == floors - setback: m.bx((-X, -Y, z0 - .02), (X, Y, z0 + .03), M['roofing']); m.bxs([(-X, -Y, z0, X, -Y + .2, z0 + 1.0), (-X, Y - .2, z0, X, Y, z0 + 1.0), (-X, -Y, z0, -X + .2, Y, z0 + 1.0), (X - .2, -Y, z0, X, Y, z0 + 1.0)], W_)
    zt = .3 + floors * h; dx = 2.2 if setback else 0; x_, y_ = X - dx, Y - dx; m.bx((-x_ - .05, -y_ - .05, zt), (x_ + .05, y_ + .05, zt + .28), S_); m.bxs([(-x_, -y_, zt, x_, -y_ + .22, zt + .75), (-x_, y_ - .22, zt, x_, y_, zt + .75), (-x_, -y_, zt, -x_ + .22, y_, zt + .75), (x_ - .22, -y_, zt, x_, y_, zt + .75)], W_); m.bx((-x_ + .2, -y_ + .2, zt + .2), (x_ - .2, y_ - .2, zt + .34), M['gravel']); m.bx((-x_ + .3, -y_ + .3, .2), (x_ - .3, y_ - .3, zt), M['dark'])
    for _ in range(int(r.integers(2, 4))): x, y = r.uniform(-x_ * .6, x_ * .6), r.uniform(-y_ * .5, y_ * .5); a, b = r.uniform(1.2, 2.6), r.uniform(1., 1.8); m.bx((x - a, y - b, zt + .2), (x + a, y + b, zt + r.uniform(1.8, 3.)), M[('metal', wall)[int(r.integers(2))]])
    for _ in range(7): x, y = r.uniform(-x_ * .8, x_ * .8), r.uniform(-y_ * .8, y_ * .8); m.bx((x - .5, y - .35, zt + .3), (x + .5, y + .35, zt + 1.1), M['ac'])
    m.make(name, c); c['r'] = math.hypot(X, Y); return c
def villa(M, name, seed, wall='rend3', wing=1):
    """A low house of two storeys with flat roofs: white render below, timber above, large panes to the sun, a terrace."""
    c = bpy.data.collections.new(name); m = M3(); r = np.random.default_rng(seed); W_, T_, S_, F = M[wall], M['clad'], M['slab'], M['dark']
    def box(x0, x1, y0, y1, z0, z1, mt, glassy, over=.5):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for k in range(4):
            f = Side(m, k, (x1 - x0) / 2, (y1 - y0) / 2); f.o = f.o + np.array((cx, cy)); L = f.L; n = max(1, int(round(L / 3.6))); bw = L / n
            for i in range(n):
                a, b = i * bw, (i + 1) * bw; ga = r.random() < glassy[k]; wr = .9 if ga and glassy[k] > .6 else .38; on = ga or r.random() < .35; p0, p1 = (a + b - wr * bw) / 2, (a + b + wr * bw) / 2; s0, s1 = z0 + (.05 if wr > .5 else .9), z1 - .4
                if not on: f.b(a, b, -.3, 0, z0, z1, mt); continue
                f.many([(a, p0, -.3, 0, z0, z1), (p1, b, -.3, 0, z0, z1), (p0, p1, -.3, 0, s1, z1), (p0, p1, -.3, 0, z0, s0)], mt); f.pane(p0, p1, -.2, s0, s1, M['rooms2'], seed * 11 + k * 31 + i * 3.4); f.many([(p0, p0 + .06, -.24, -.14, s0, s1), (p1 - .06, p1, -.24, -.14, s0, s1), (p0, p1, -.24, -.14, s1 - .06, s1), (p0, p1, -.24, -.14, s0, s0 + .06), ((p0 + p1) / 2 - .03, (p0 + p1) / 2 + .03, -.24, -.14, s0, s1)], F)
        m.bx((x0 + .31, y0 + .31, z0), (x1 - .31, y1 - .31, z1 - .1), M['dark']); m.bx((x0 - over, y0 - over * 1.6, z1), (x1 + over, y1 + over, z1 + .3), S_); m.bx((x0 - over + .15, y0 - over * 1.6 + .15, z1 + .28), (x1 + over - .15, y1 + over - .15, z1 + .34), M['gravel'])
    m.bx((-9, -6, -7), (9, 5.5, .15), M['stone']); m.bx((-8.6, -10.5, -7), (8.6, -6, .1), M['deck'] if 'deck' in M else M['clad']); box(-8, 7.5, -5, 5, .15, 3.3, W_, (.9, .4, .3, .4)); box(-8, 1.5, -4.2, 4.6, 3.6, 6.6, T_, (.8, .3, .3, .5), .45) if wing else None
    m.bxs([(x - .06, -6.4, .15, x + .06, -6.28, 3.3) for x in (-7.6, -2.5, 2.5, 7.1)], F); m.bx((3, 1, 3.6), (4.2, 2.4, 4.6), M['metal']); m.make(name, c); c['r'] = 11.; return c
OPEN = True      # False when only the home is pictured: from the balconies the hill where the film begins is a wood like the slopes beside it
def build(M, near=True):
    materials(M); col = coll('city'); R = np.random.default_rng(21); G = green.kinds(M); far, mid = G['far'], G['mid']
    H_ = [house(M, 'c0', 1, 7, 5, 9, 'brk0', win=.5), house(M, 'c1', 2, 9, 4, 7, 'rend0', win=.62, balc='alt'), house(M, 'c2', 3, 6, 5, 16, 'rend3', win=.55, bands=True, balc='stack'), house(M, 'c3', 4, 12, 4, 6, 'brk1', win=.48, setback=1), house(M, 'c4', 5, 8, 4, 11, 'rend1', win=.7, balc='wrap', bands=True), house(M, 'c5', 6, 5, 5, 20, 'brk2', win=.66, vert=True, balc='none'), house(M, 'c6', 7, 10, 5, 8, 'rend2', win=.6, vert=True, balc='none', low=.7), house(M, 'c7', 8, 7, 4, 5, 'rend3', win=.5, setback=1), house(M, 'c8', 9, 6, 6, 13, 'brk1', win=.46, balc='alt'), house(M, 'c9', 10, 14, 4, 5, 'rend4', win=.52, balc='stack'), house(M, 'c10', 11, 6, 4, 7, 'brk0', win=.6, balc='wrap', setback=1), house(M, 'c11', 12, 8, 6, 24, 'rend5', win=.74, vert=True, bands=True, balc='none')]
    V_ = [villa(M, 'v0', 1), villa(M, 'v1', 2, 'rend0', 0), villa(M, 'v2', 3, 'brk1'), villa(M, 'v3', 4, 'rend1')]; K = H_ + V_; P, RO, PK, SC, taken = [], [], [], [], []
    slope = lambda x, y: math.atan2(-(land.z(x, y + 4) - land.z(x, y - 4)), -(land.z(x + 4, y) - land.z(x - 4, y)))
    free = lambda x, y, r: all((x - a) ** 2 + (y - b) ** 2 > (r + q) ** 2 for a, b, q in taken)
    ok = lambda x, y: not (-84 < x < 92 and -122 < y < 64) and math.hypot(x - 66, y + 302) > 84 and not (16 < x < 122 and -300 < y < -222) and land.dline(np.array([x]), np.array([y]), land.RIVER)[0] > 82
    #        x0    x1    y0    y1   tries most  low houses, distance kept, kinds of tall houses
    for x0, x1, y0, y1, tries, most, low, gap, tall in ((-260, 300, -250, -130, 300, 9, 1., 14, ()), (-330, -95, -130, 200, 300, 9, .8, 12, (3, 7)), (105, 340, -210, 200, 300, 10, .7, 12, (3, 7, 9)), (-320, 380, 80, 330, 500, 15, .25, 14, (0, 1, 3, 7, 9, 10)), (-700, 760, 330, 1080, 3000, 170, .0, 7, (0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 5)), (-1000, -400, -640, 420, 1800, 90, .25, 9, (0, 1, 3, 4, 6, 7, 9, 10)), (-1500, -900, -900, 900, 900, 60, .0, 9, (0, 1, 2, 4, 5, 6, 8, 11)), (380, 1000, -300, 500, 900, 46, .15, 10, (0, 1, 3, 4, 7, 9, 10))):
        n = 0
        for _ in range(tries):
            if n >= most: break
            x, y = R.uniform(x0, x1), R.uniform(y0, y1); k = 12 + int(R.integers(4)) if R.random() < low else int(R.choice(tall)) if len(tall) else 12; r = K[k]['r']
            if not ok(x, y) or not free(x, y, r + gap / 2): continue
            z = [land.z(x + r * .7 * math.cos(t), y + r * .7 * math.sin(t)) for t in (0, 1.57, 3.14, 4.71)]
            if max(z) - min(z) > 7.5: continue
            a = slope(x, y) + math.pi / 2 if k >= 12 else R.choice([.12, .12 + math.pi / 2, .5, .5 + math.pi / 2], p=[.35, .35, .15, .15]) + R.normal(0, .05); taken.append((x, y, r + gap / 2)); P.append((x, y, np.mean(z) + .6)); RO.append(a); PK.append(k); SC.append(R.uniform(.94, 1.06)); n += 1
    scatter('city', K, np.array(P), np.c_[np.zeros((len(P), 2)), RO], SC, PK, col); print('houses', len(P), flush=True); tk = np.array(taken)
    # the woods: dense close by, looser in the city, closed on the hills
    from scipy.spatial import cKDTree; kd = cKDTree(tk[:, :2])
    import flight; eye = np.array((66., -302.)); ez = land.z(*eye) + .6; fw = np.array((-80., 302.)) / math.hypot(80, 302); way = flight.at(flight.PATH, np.arange(.4, 5.2, .02))[:, :3]; kw = cKDTree(way[:, :2])
    def clear(q, s):
        """The view from the hill stays open, the sun reaches the dandelion, and nothing grows in the way of the flight."""
        if not OPEN: return np.ones(len(q), bool)
        top = land.height(q[:, 0], q[:, 1]) + 16.5 * s; v = q - eye; a = v @ fw; b = np.abs(v[:, 0] * fw[1] - v[:, 1] * fw[0]); near = np.hypot(*v.T) < 34; view = (a > 0) & (a < 190) & (b < .66 * a + 9) & ((top - ez) / np.maximum(a, 1) > -.045); d, i = kw.query(q); return ~(near | view | ((d < 9) & (top > way[i, 2] - 2.5)))
    def plant(name, x0, x1, y0, y1, dist, kinds, p, s0, s1, seed, amount=1., cut=None):
        r = np.random.default_rng(seed); gx, gy = np.meshgrid(np.arange(x0, x1, dist), np.arange(y0, y1, dist), indexing='ij'); q = np.c_[gx.ravel(), gy.ravel()] + r.uniform(-.42, .42, (gx.size, 2)) * dist; q = q[cut(q[:, 0], q[:, 1])] if cut else q; q = q[r.random(len(q)) < np.clip(land.wood(q[:, 0], q[:, 1]) * amount, 0, 1)]
        d, i = kd.query(q, 4); q = q[np.all(d > tk[:, 2][i] - 1.5, 1)]; names = list(kinds); n_ = .5 + .5 * np.sin(q[:, 0] * .021 + seed) * np.cos(q[:, 1] * .017); fir_ = np.array(['fir' in k for k in names]); W_ = np.array(p)[None] * np.where(fir_[None], .25 + 1.9 * n_[:, None] ** 2, 1.); W_ = np.cumsum(W_ / W_.sum(1, keepdims=True), 1); pk = (r.random((len(q), 1)) > W_).sum(1).clip(0, len(names) - 1); s = r.uniform(s0, s1, len(q)) * np.where(fir_[pk], 1.05, 1.); ok = clear(q, s); q, pk, s = q[ok], pk[ok], s[ok]; scatter(name, [kinds[k] for k in names], np.c_[q, land.height(q[:, 0], q[:, 1]) - .2], np.c_[r.normal(0, .035, (len(q), 2)), r.uniform(0, 6.283, len(q))], s, pk, col); print(name, len(q), flush=True)
    inner = lambda x, y: (x > -230) & (x < 260) & (y > -330) & (y < 90); names = ('oakA', 'oakB', 'limeA', 'limeB', 'mapleA', 'mapleB', 'slimA', 'fira', 'firb', 'firc'); pm = (.16, .15, .14, .13, .12, .10, .05, .05, .05, .05); mid_ = {k: mid[k] for k in names}; far_ = {k: far[k] for k in names}
    plant('woods_near', -230, 260, -330, 90, 6.6, mid_, pm, .62, 1.08, 1, 1.15, inner); plant('woods', -1200, 1100, -700, 1150, 7.4, far_, pm, .65, 1.12, 2, 1.1, lambda x, y: ~inner(x, y) & (np.hypot(x - 66, y + 302) < 1500)); done = lambda x, y: (np.hypot(x - 66, y + 302) < 1500) & (x > -1200) & (x < 1100) & (y > -700) & (y < 1150); plant('hills', -2500, 2000, 300, 2700, 9.5, far_, pm, .85, 1.35, 3, 1.3, lambda x, y: ~done(x, y)); plant('hills_west', -2600, -1000, -900, 300, 11, far_, pm, .85, 1.35, 4, 1.3, lambda x, y: ~done(x, y)); plant('peaks', -2300, 1150, 3150, 4750, 12.5, far_, pm, 1.1, 1.7, 5, 1.25)
