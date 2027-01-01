"""The garden between the houses: trees on lawns, a pergola of vines with a long table under it, a still pool, a place to play, lamps;
the wall it stands on, the planted slope round the complex, and what people keep on their balconies."""
from base import *
import flora as fl, land, city, green
import quarter as qt
Y0, X0, X1 = -57., -35.2, 32.8                            # the south edge of the yard, its sides
PERG = (-17.5, -7.0, -41.0, -25.0)                         # the pergola: x0 x1 y0 y1
POOL = (3.4, 8.0, -33.0, -21.5)                             # the pool: x0 x1 y0 y1
# the trees: place, size, kind
PLANES = [(20.5, -34.5, .92, 'oakA'), (-26.5, -15.0, .82, 'mapleA'), (-27.0, -48.5, .86, 'limeA'), (23.5, -11.0, .74, 'mapleB'), (10.5, -50.0, .80, 'mapleA'), (25.0, -50.5, .74, 'limeA'), (-28.5, -31.0, .80, 'oakA'), (15.2, -29.0, .95, 'slimA'), (26.0, -29.5, .90, 'slimA'), (-22.5, -36.0, 1.0, 'stems'), (5.6, -47.0, .95, 'stems'), (-1.2, -14.8, 1.0, 'stemsB'), (-23.3, -44.0, .9, 'stemsB'), (16.4, -39.3, .9, 'stemsB'), (20.0, -7.3, .9, 'stems')]
BEDS = [(-33.2, -20.8, -20.4, -8.0), (-33.2, -39.5, -20.4, -23.6), (-33.2, -55.4, -20.6, -42.4), (12.4, -41.0, 28.8, -26.4), (17.6, -16.6, 28.8, -5.4), (3.6, -55.0, 15.6, -44.0), (-3.6, -20.0, .8, -9.0), (19.0, -55.0, 30.6, -45.4), (-17.5, -47.5, -8.5, -44.4)]
def inbed(x, y, e=0.): return any(a - e < x < c + e and b - e < y < d + e for a, b, c, d in BEDS)
def post(m, M, x, y, h=3.6):
    """A lamp on a slim pole: a flat ring of light under a disc."""
    m.cyl((x, y, 0), .075, .02, M['rail'], n=20); m.cyl((x, y, .02), .034, h - .02, M['rail'], n=16); m.lathe((x, y, h), [(.001, .034), (.235, .034), (.245, .026), (.245, .006), (.236, 0), (.20, 0)], M['rail'], 40); m.lathe((x, y, h), [(.20, .002), (.05, .002)], M['bulb'], 40); light('POINT', (x, y, h - .10), 120, '#ffd6a0', .16, name='post')
def bench(m, M, x, y, a, l=2.2):
    """A seat of thick timber laths on two steel blades."""
    co, si = math.cos(a), math.sin(a); w = lambda u, v: (x + u * co - v * si, y + u * si + v * co)
    for v in np.arange(-.21, .22, .07): p = w(0, v); m.box((p[0] - l / 2, p[1] - .029, .40), (p[0] + l / 2, p[1] + .029, .455), M['timber'], .005, 1, 'x', rot=a)
    for u in (-l * .34, l * .34): p = w(u, 0); m.box((p[0] - .03, p[1] - .22, 0), (p[0] + .03, p[1] + .22, .40), M['rail'], .003, 1, 'x', rot=a)
from props import jug, plate, tumbler, bread, bowl, fruit, thing, pot_plant
import props as pr
def still():
    """Water that hardly moves, over a dark ground."""
    s = N('still'); n = s.n('TexNoise', {'Vector': s.n('TexCoord').outputs['Object'], 'Scale': 1.6, 'Detail': 3}).outputs[0]; nm = s.n('Bump', {'Height': n, 'Strength': .05, 'Distance': .05}).outputs[0]; f = s.n('Fresnel', {'IOR': 1.333, 'Normal': nm}).outputs[0]; return s.done(s.n('MixShader', {0: s.math('MULTIPLY_ADD', f, .95, .03), 1: s.n('BsdfDiffuse', {0: lin('#1d211d')}).outputs[0], 2: s.n('BsdfGlossy', {'Roughness': .03, 'Normal': nm}).outputs[0]}).outputs[0])
def things(M):
    """What stands on tables."""
    pr.materials(M)
    M['lampglass'] = glass('lampglass', .05, (.95, .88, .74, 1)); M['clear'] = glass('tumbler', .06, (.93, .93, .90, 1)); M['wine'] = plain('wine_amber', '#c9792b', .08); M['vstem'] = plain('vine_stem', '#5a4634', .95, bump=.7); M['vleaf'] = fl.vinemat('vine_leaf', sat=.86, val=.86, trans=.38); M['vdry'] = fl.vinemat('vine_leaf_dry', '#d9a25c', .85, 1.0, .15, 1.); M['grape0'] = plain('grape_dark', '#2b1a35', .35, coat=.2); M['grape1'] = plain('grape_green', '#9aa450', .3, coat=.2); M['signtext'] = emit('sign_text', '#ffe3b8', 2.6); M['signtext']['lamp'] = 2.6; M['clothw'] = plain('table_cloth', '#dcd2bf', .9, bump=.2); M['still'] = still(); M['rubber'] = plain('play_floor', '#9b8a72', .95, bump=.6)
def flat_plants(M):
    """Shrubs, flowers and grass for beds and pots."""
    if 'plants' in M: return M['plants']
    g = [fl.leafmat('sh_box', '#33491f', '#5d7a35', .3), fl.leafmat('sh_silver', '#8a9478', '#b3b99c', .3), fl.leafmat('sh_fresh', '#567330', '#93ad55', .4)]; pet = [fl.leafmat('fl_red', '#a32219', '#cf3d2a', .4), fl.leafmat('fl_rose', '#c98a86', '#e6bcae', .4), fl.leafmat('fl_white', '#e9e2d3', '#f7f2e6', .4), fl.leafmat('fl_purple', '#6a5688', '#9482ae', .4)]
    M['plants'] = dict(shrub=[fl.bush('box0', 1, g[0], (1.2, 1.2, .9), 9000, s=.045), fl.bush('box1', 2, g[2], (1.5, 1.3, 1.1), 7000, s=.06), fl.bush('rose', 3, g[0], (1.1, 1.1, .9), 5000, s=.06, flowers=(pet[1], 90, .055)), fl.bush('rose_w', 4, g[2], (1.0, 1.2, .8), 5000, s=.06, flowers=(pet[2], 110, .05)), fl.bush('silver', 5, g[1], (.9, .9, .6), 6000, 'lance', .09)],
                       pot=[fl.bush('geran0', 6, g[2], (.55, .5, .36), 1500, s=.055, flowers=(pet[0], 70, .036)), fl.bush('geran1', 7, g[2], (.5, .55, .38), 1500, s=.055, flowers=(pet[1], 70, .034)), fl.bush('herb', 8, g[1], (.5, .5, .5), 2600, 'lance', .07), fl.bush('green', 9, g[0], (.6, .6, .8), 3000, s=.06)],
                       lav=[fl.tuft('laven', 11, [g[1], g[2]], 120, .42, .16, .0022, .08, (pet[3], .8, .10))], grass=[fl.tuft(f'lawn{i}', 40 + i, [fl.leafmat(f'lawn_l{i}', '#4b6826', '#86a548', .4)], 150, .055, .03, .0017, .17, seg=2) for i in range(3)], tall=[fl.tuft(f'bedgrass{i}', 50 + i, [g[2], g[1]], 90, .5 + .1 * i, .3, .003, .08, (fl.leafmat('bed_ear', '#c4b184', '#e5d6ae', .5), .4, .12)) for i in range(2)]); return M['plants']
def vine(M, name, x0, x1, y0, y1, z, seed=2, n=42000, hang=.5):
    """Vines over a roof of beams: stems along it, leaves in a thick, uneven cover, shoots and grapes that hang down."""
    r = np.random.default_rng(seed); m = M3()
    for i in range(16): x, y = r.uniform(x0, x1), r.choice([y0, y1]); q = np.array([(x + .5 * math.sin(t * 5 + i), y + (y1 + y0 - 2 * y) * t, z + .13 + .06 * math.sin(t * 9 + i)) for t in np.linspace(0, .9, 14)]); m.tube(q, np.linspace(.022, .006, 14), M['vstem'], 6)
    p = np.stack([r.uniform(x0 - .3, x1 + .3, n * 2), r.uniform(y0 - .3, y1 + .3, n * 2)], 1); k = np.sin(p[:, 0] * 1.9 + seed) * np.sin(p[:, 1] * 1.6 + 1) + .5 * np.sin(p[:, 0] * 4.1 + p[:, 1] * 3.3) + r.normal(0, .5, n * 2) > -.32; p = p[k][:n]; zz = z + .12 + np.abs(r.normal(0, .15, len(p))) - np.where(r.random(len(p)) < .18, r.random(len(p)) * hang, 0); LP, LD, LS = [np.c_[p, zz]], [np.c_[r.normal(0, 1, (len(p), 2)), r.uniform(-.5, .1, len(p))]], [r.uniform(.09, .19, len(p))]
    for i in range(int((y1 - y0) * (x1 - x0) * .55)):       # shoots
        x, y = r.uniform(x0, x1), r.uniform(y0, y1); l = r.uniform(.25, .8) * (1.5 if min(x - x0, x1 - x) < .6 else .7); q = np.array([(x + .06 * math.sin(t * 6 + i), y + .05 * math.cos(t * 5 + i), z + .05 - l * t) for t in np.linspace(0, 1, 6)]); m.tube(q, .003, M['vstem'], 4); j = int(l / .06); t = r.random(j); LP.append(np.stack([np.interp(t, np.linspace(0, 1, 6), q[:, a]) for a in range(3)], 1)); LD.append(np.c_[r.normal(0, 1, (j, 2)), -.4 + 0 * t]); LS.append(r.uniform(.07, .14, j))
    kinds = fl.vineleaves('vineleaf', M['vleaf']); fl.leafcloud(name + '_leaves', np.concatenate(LP), np.concatenate(LD), np.concatenate(LS), kinds, r, coll('yard'), .62, .2)
    # some have fallen and lie dry on the stones and the table
    g = M3()
    for i in range(int((y1 - y0) * (x1 - x0) * .42)):
        x, y = r.uniform(x0 + .2, x1 - .2), r.uniform(y0 + .2, y1 - .2); l = r.uniform(.14, .22)
        g.tube([(x, y, z - .01), (x, y, z - .07 - l * .8)], .0022, M['vstem'], 5)
        for j in range(84): t = ((j + .5) / 84) ** .9; a = j * 2.4 + r.uniform(-.3, .3); q = .044 * (1 - t) ** .6 * min(1, .45 + 4 * t) + .004 + r.uniform(-.004, .003); k = r.uniform(.0092, .0112); g.lathe((x + q * math.cos(a), y + q * math.sin(a), z - .06 - l * t - k), [(.0004, 0), (k * .72, k * .31), (k, k), (k * .72, k * 1.69), (.0004, k * 2)], M['grape%d' % (i % 2)], 10)
    g.make(name + '_grapes', coll('yard')); return fl.finish(m, name, coll('yard'))
def clay_pot(M): return pr.pot(M)
def balconies(M, spots, col):
    """Chairs, tables, pots: every family its own."""
    R = np.random.default_rng(31); set_ = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01', 'chair_02')]; pl = flat_plants(M); pot = clay_pot(M); box = bpy.data.collections.new('trough'); m = M3(); m.bx((-.45, -.13, 0), (.45, .13, .24), M['clay']); m.make('trough', box)
    kinds = [*set_, pot, box, *pl['pot'], *pl['lav']]; P, RO, S, K_ = [], [], [], []
    def add(k, x, y, z, a, s=1.): P.append((x, y, z)); RO.append((0, 0, a)); S.append(s); K_.append(k)
    for x, y, z, a, w, f, n, i in spots:
        if n == 'a' and f == qt.APT - 1 and i < 2: continue
        c, s = math.cos(a), math.sin(a); L = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
        if R.random() < .5: u = R.uniform(-.5, .5); add(0, *L(u, 0), z + .02, R.uniform(0, 6)); add(1, *L(u - .72, .1), z + .02, a + R.normal(-1.3, .25)); add(2, *L(u + .74, .05), z + .02, a + R.normal(1.4, .25))
        for q in range(int(R.integers(0, 4))):
            u, v = R.uniform(-w / 2 + .35, w / 2 - .35), R.choice([-.62, .55]); k = int(R.integers(0, 4)); sc = R.uniform(.8, 1.15); add(3, *L(u, v), z + .02, R.uniform(0, 6), sc); add(5 + k, *L(u, v), z + .02 + .27 * sc, R.uniform(0, 6), sc * R.uniform(.8, 1.1))
        if R.random() < .4: u = R.uniform(-w / 2 + .6, w / 2 - .6); add(4, *L(u, -.68), z + .02, a); [add(5 + int(R.choice([0, 0, 1, 2])), *L(u + e, -.68), z + .22, R.uniform(0, 6), .9) for e in (-.24, .22)]
    scatter('balcony_things', kinds, np.array(P), np.array(RO), np.array(S), np.array(K_), col); print('things on balconies', len(P))
def street():
    """The middle of the street round the complex."""
    from scipy.interpolate import splprep, splev; way = np.array([(-120, -62), (-84, -72), (-58, -98), (-20, -108), (24, -104), (58, -92), (88, -66), (92, -20), (80, 30), (40, 48), (-20, 44), (-66, 34), (-96, 4)], 'f8'); k, _ = splprep(way.T, s=0); return np.stack(splev(np.linspace(0, 1, 420), k), 1)
def build(M, info):
    M['turf'] = pbr('turf', 'forrest_ground_01', (1.9, 1.9), sat=1.0, val=.5, tint='#a9c76a')
    col = coll('yard'); city.materials(M); G = green.kinds(M); T_ = G['near']; LW = green.lawns(M); SH = green.shrubs(M); pl = flat_plants(M); R = np.random.default_rng(17)
    M['paver'] = bricks('paver', ['#a39b8f', '#aaa297', '#b1a99e', '#9c9488', '#b6aea3', '#a69e92'], '#6f6961', L=1.05, C=.525, bump=.22, rough=.74, stain=.13, joint=.0045); M['band'] = bricks('stone_band', ['#77706a', '#7e7770', '#857e76', '#726b65'], '#55504b', L=.90, C=.45, bump=.22, rough=.70, stain=.13, joint=.0045); M['curb'] = bricks('curb', ['#aca498', '#b4aca0', '#bab2a7', '#a89f93'], '#7b746b', L=1.2, C=.9, bump=.2, rough=.76, stain=.16, joint=.004); M['soil'] = plain('soil', '#3d3125', .95, bump=.6); M['pebble'] = pbr('pebble', 'clean_pebbles', (1.6, 1.6), val=.95, sat=.6, nrm=1.2)
    things(M)
    m = M3(); m.bx((X0, Y0, -.6), (X1, 1.0, 0), M['paver'])
    for y in (-5.2, -22.6, -42.6): m.bx((X0, y - .45, -.1), (X1, y + .45, .006), M['band'])
    for x in (-19.6, 10.2, 30.6): m.bx((x - .45, Y0, -.1), (x + .45, 0, .007), M['band'])
    # ---- lawns with a low edge: mown grass, clipped hedges along the sides, shrubs and tall grasses in groups ----
    LP, LA, SP, SK, SS, SA = [], [], [], [], [], []; kinds_ = [*SH['free'], *SH['ball'], *SH['hedge'], *pl['lav'], *pl['tall']]; nf, nb_ = len(SH['free']), len(SH['ball'])
    for j, (a, b, c, d) in enumerate(BEDS):
        w = .16; m.bxs([(a, b, 0, c, b + w, .40), (a, d - w, 0, c, d, .40), (a, b + w, 0, a + w, d - w, .40), (c - w, b + w, 0, c, d - w, .40)], M['curb']); m.bx((a + w, b + w, 0), (c - w, d - w, .33), M['turf']); big = (c - a) * (d - b) > 60
        for x in np.arange(a + .75, c - .6, 1.02):
            for y in np.arange(b + .75, d - .6, 1.02): LP.append((min(x + R.normal(0, .06), c - .8), min(y + R.normal(0, .06), d - .8))); LA.append(R.integers(0, 4) * np.pi / 2 + R.normal(0, .2))
        def put_(x, y, k, s, an=None): SP.append((x, y)); SK.append(k); SS.append(s); SA.append(R.uniform(0, 6.28) if an is None else an)
        if big:                                              # a hedge on two sides, a planted band behind it, groups at the corners
            inner = (c < 0); xh = a + .62 if inner else c - .62
            for y in np.arange(b + 1.3, d - 1.0, 1.96): put_(xh, y, nf + nb_ + int(R.integers(2)), 1., np.pi / 2)
            for cx, cy in ((a + 2.3, b + 1.7), (c - 2.3, d - 1.7), (a + 2.5, d - 1.8), (c - 2.6, b + 1.6)):
                if R.random() < .2: continue
                for _ in range(int(R.integers(7, 12))): x, y = np.clip(cx + R.normal(0, 1.25), a + .8, c - .8), np.clip(cy + R.normal(0, .55), b + .7, d - .7); k = int(R.choice([0, 1, 2, 3, 4, 5, 8, 9, 10], p=[.08, .04, .12, .05, .14, .14, .17, .13, .13])); put_(x, y, k, R.uniform(.65, 1.0) * (.8 if k < nf else 1.))
        else:
            for x in np.arange(a + .7, c - .5, .78):
                for y in np.arange(b + .7, d - .5, .8): k = int(R.choice([2, 4, 5, 8, 9, 10], p=[.10, .16, .16, .22, .18, .18])); put_(x + R.normal(0, .12), y + R.normal(0, .12), k, R.uniform(.6, .9))
    LP = np.array(LP); scatter('lawn', LW['mown'], np.c_[LP, np.full(len(LP), .325)], np.c_[np.zeros((len(LP), 2)), LA], R.uniform(.95, 1.1, len(LP)), R.integers(0, 3, len(LP)), col); SP = np.array(SP); scatter('shrubs', kinds_, np.c_[SP, np.full(len(SP), .32)], np.c_[0 * SP, SA], np.array(SS), np.array(SK), col)
    for x, y, s, k in PLANES: put(T_[k], (x, y, .31 if inbed(x, y) else 0), x * 1.7, s, col)
    # ---- the pergola, its vines, the long table ----
    a, b, c, d = PERG; TI = M['timber']; h = 2.75
    for x in (a + .1, (a + b) / 2 - 3.05, (a + b) / 2 + 3.05, b - .1)[::3]:
        for y in np.linspace(c, d, 6): m.bx((x - .075, y - .075, 0), (x + .075, y + .075, h), TI); m.bx((x - .085, y - .085, 0), (x + .085, y + .085, .05), M['rail'])
        m.bx((x - .06, c - .5, h), (x + .06, d + .5, h + .20), TI)
    m.bxs([(a - .5, y - .04, h + .20, b + .5, y + .04, h + .36) for y in np.arange(c - .3, d + .35, .8)], TI); m.bxs([(x - .02, c - .5, h + .36, x + .02, d + .5, h + .40) for x in np.arange(a - .3, b + .35, .55)], TI)
    for q in range(3):                                       # vine trunks at the posts
        for x in (a + .1, b - .1): y = np.linspace(c, d, 6)[q * 2 + (x > a + 1)]; m.tube([(x + .13 * math.cos(t * 7 + q), y + .13 * math.sin(t * 7 + q), h * 1.05 * t) for t in np.linspace(0, 1, 22)], np.linspace(.045, .02, 22), M['vstem'], 8)
    vine(M, 'vines', a - .4, b + .4, c - .4, d + .4, h + .36)
    tx, y0, y1 = (a + b) / 2, c + 2.6, d - 2.6; m.box((tx - .55, y0, .70), (tx + .55, y1, .755), M['timberd'], .012, 2, 'y'); [m.box((tx - .42, y - .05, 0), (tx + .42, y + .05, .70), M['timberd'], .01) for y in np.linspace(y0 + .6, y1 - .6, 4)]; m.bx((tx - .30, y0 - .10, .757), (tx + .30, y1 + .10, .761), M['clothw']); m.bx((tx - .30, y0 - .105, .45), (tx + .30, y0 - .10, .761), M['clothw'])
    for s in (-1, 1): x = tx + s * .98; m.box((x - .19, y0 + .1, .42), (x + .19, y1 - .1, .47), M['timberd'], .01, 2, 'y'); [m.box((x - .15, y - .04, 0), (x + .15, y + .04, .42), M['timberd'], .008) for y in np.linspace(y0 + .8, y1 - .8, 4)]
    zt = .762; n = int((y1 - y0) / .78)
    for i in range(n):
        y = y0 + .5 + i * .78
        for s in (-1, 1): plate(m, M, tx + s * .40, y + R.normal(0, .02), .756, .125); tumbler(m, M, tx + s * .27, y + .17 + R.normal(0, .02), zt - .004)
        yy = y + .32; j_ = R.normal(0, .03); k = i % 6
        if k == 0: jug(m, M, tx + j_, yy, zt, 1.0); tumbler(m, M, tx + .16, yy + .10, zt - .003)
        elif k == 1: put(thing('wooden_cutting_board'), (tx + .02, yy, zt), 1.45 + j_, .95, col); bread(m, M, tx - .03, yy, zt + .042, 1.35); bread(m, M, tx + .06, yy + .03, zt + .046, 1.62)
        elif k == 2: bowl(m, M, tx + .02, yy, zt, .155, 'clayg'); fruit(col, tx + .02, yy, zt, R, .115, .06, ('food_pomegranate_01', 'food_apple_01', 'food_pomegranate_01'), 7)
        elif k == 3: jug(m, M, tx - .07, yy, zt, .82); put(thing('wine_bottles_01', ['wine_bottles_01_burgundy']), (tx + .10, yy + .05, zt), j_ * 30, .95, col); bowl(m, M, tx + .02, yy - .20, zt, .075, 'clayd')
        elif k == 4: put(thing('wicker_basket_01'), (tx, yy, zt), 1.57 + j_, .92, col); [put(thing('hamburger_buns', [f'hamburger_buns_0{1 + q % 3}']), (tx + p_, yy + o_, zt + .045 + .03 * (q == 4)), q * 2., 1.05, col, (R.normal(0, .15), R.normal(0, .15))) for q, (p_, o_) in enumerate(((-.07, -.10), (.06, -.09), (-.06, .06), (.065, .08), (0, .0)))]
        else: put(thing('wooden_bowl_01'), (tx, yy, zt), R.uniform(0, 6), .95, col); fruit(col, tx, yy, zt, R, .085, .055, ('food_pears_asian_01', 'lemon', 'food_pears_asian_01', 'food_apple_01'), 8)
    # strings of small lamps between the posts
    for y in np.linspace(c, d, 6)[:-1]:
        for x0, x1 in ((a + .1, b - .1),): t = np.linspace(0, 1, 40); q = np.stack([x0 + (x1 - x0) * t, y + .3 + (d - c) / 5 * t, h - .12 - .42 * (4 * t * (1 - t))], 1); m.tube(q, .004, M['rail'], 4); [m.lathe((*(p - (0, 0, .055)),), [(0.001, 0), (0.0046, 0.0006), (0.0089, 0.0024), (0.0127, 0.0053), (0.0158, 0.0091), (0.0179, 0.0136), (0.0189, 0.0185), (0.0188, 0.0235), (0.0176, 0.0283), (0.0153, 0.0327), (0.0121, 0.0363), (0.008, 0.0449), (0.008, 0.052), (0.001, 0.052)], M['bulb'], 16) for p in q[3:-2:5]]; light('POINT', (tx, y + 1.6, h - .5), 60, '#ffd29a', .4, name='string')
    # ---- the pool: dark stone, water to the brim, a strip of pebbles round it ----
    x0, x1, y0, y1 = POOL; m.bx((x0 - .5, y0 - .5, -.1), (x1 + .5, y1 + .5, .008), M['pebble']); m.bxs([(x0, y0, 0, x1, y0 + .30, .34), (x0, y1 - .30, 0, x1, y1, .34), (x0, y0 + .30, 0, x0 + .30, y1 - .30, .34), (x1 - .30, y0 + .30, 0, x1, y1 - .30, .34)], M['band']); m.quad((x0 + .29, y0 + .29, .318), (x1 - .29, y0 + .29, .318), (x1 - .29, y1 - .29, .318), (x0 + .29, y1 - .29, .318), M['still'])
    for y in np.linspace(y0 + 1.5, y1 - 1.5, 4): light('POINT', ((x0 + x1) / 2, y, .55), 16, '#ffd9a8', .2, name='fountain')
    # ---- the café: tables under linen parasols, small trees in clay pots between the shops ----
    s3 = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01', 'chair_02')]; M['wallstone'] = pbr('wall_stone', 'silver_travertine', (2.4, 2.4), src=T, nrm=.8, val=.62, sat=.5, joints=(1.2, .6, .012)); M['metalpot'] = plain('metal_pot', '#3a3733', .6, .3); M['parasol'] = plain('parasol', '#ded8cc', .95, bump=.4); M['parasol'].use_backface_culling = False; P, RO, K_ = [], [], []
    for i, (x, y) in enumerate(((-21.3, -4.2), (-18.6, -5.0), (-15.9, -4.1), (3.4, -4.4), (6.2, -5.2), (9.1, -4.3), (12.0, -5.1))):
        a = R.uniform(0, 6.28); P.append((x, y, 0)); RO.append((0, 0, a)); K_.append(0)
        for q in range(3 if i % 3 else 2): b_ = a + q * 2.1 + R.normal(0, .15); P.append((x + .74 * math.cos(b_), y + .74 * math.sin(b_), 0)); RO.append((0, 0, b_ - math.pi / 2)); K_.append(1 + q % 2)
        if i % 2 == 0:
            m.cyl((x, y, 0), .28, .07, M['curb'], n=28); m.cyl((x, y, .07), .022, 2.55, M['timber'], n=12); t = np.linspace(0, 2 * np.pi, 9)[:-1] + .2; rim = np.stack([x + 1.42 * np.cos(t), y + 1.42 * np.sin(t), 0 * t + 2.18], 1); top = np.array((x, y, 2.66))
            for j in range(8): p0, p1 = rim[j], rim[(j + 1) % 8]; d_ = np.array((0, 0, -.17)); m.add([top, p0, p1, p1 + d_, p0 + d_], [(0, 1, 2), (1, 4, 3, 2)], [[(0, 1), (0, 0), (1, 0)], [(0, 0), (0, -.1), (1, -.1), (1, 0)]], M['parasol']); m.tube([top - (0, 0, .05), p0 + (0, 0, -.01)], .009, M['timber'], 6)
    scatter('cafe', s3, P, RO, np.ones(len(P)), K_, col); potc = bpy.data.collections.new('bigpot'); mm = M3(); mm.bx((-.36, -.36, 0), (.36, .36, .62), M['metalpot']); mm.bx((-.33, -.33, .60), (.33, .33, .625), M['soil']); mm.make('bigpot', potc)
    for i, x in enumerate((-20.0, -13.0, -6.0, 1.2, 8.0, 15.0, 22.0)): put(potc, (x, -1.15, 0), 0, 1, col); put(SH['ball'][i % 2], (x, -1.15, .56), x, .92, col)
    m.bx((-.42, -.07, 0), (.11, .4, H0 + 8 * H), M['terra'])                                # the seam between the two houses
    for x, y, s, k in PLANES[:8]: light('SPOT', (x + 1.3, y - 1.5, .5), 420, '#ffcf96', .1, rot=(math.radians(158), 0, math.radians(40)), name='uplight'); bpy.data.objects[-1] if False else None
    for (x, y, z), a, i in info['signs']: light('AREA', (x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), 3.3 + z - 3.6), 34, '#ffd9a6', 1.6, name='shoplight')
    # small lamps on lines across the yard
    for p0, p1 in (((-7.2, -26, 3.4), (9.8, -12, 4.3)), ((9.8, -12, 4.3), (9.8, -31, 4.3)), ((9.8, -31, 4.3), (-7.2, -33, 3.4)), ((-7.2, -26, 3.4), (9.8, -31, 4.3))):
        t = np.linspace(0, 1, 60); q = np.stack([np.interp(t, (0, 1), (p0[i], p1[i])) for i in range(3)], 1); q[:, 2] -= 1.1 * 4 * t * (1 - t) * .55; m.tube(q, .005, M['rail'], 4); [m.lathe(tuple(p_ - (0, 0, .07)), [(0.001, 0), (0.0063, 0.0008), (0.0122, 0.0033), (0.0174, 0.0072), (0.0216, 0.0124), (0.0245, 0.0186), (0.0259, 0.0253), (0.0257, 0.0321), (0.0241, 0.0387), (0.0209, 0.0447), (0.0166, 0.0497), (0.011, 0.0598), (0.011, 0.068), (0.001, 0.068)], M['bulb'], 20) for p_ in q[2:-1:3]]; [light('POINT', tuple(p_ - (0, 0, .15)), 14, '#ffd29a', .3, name='line') for p_ in q[8:-4:12]]
    # ---- a place to play ----
    px, py = 21.5, -21.5; m.bx((px - 5.5, py - 4.2, 0), (px + 5.5, py + 4.2, .012), M['rubber'])
    for x in (px - 4.4, px - .6): m.tube([(x, py - 1.0, 0), (x, py, 2.5), (x, py + 1.0, 0)], .06, TI, 8)
    m.tube([(px - 4.6, py, 2.5), (px - .4, py, 2.5)], .06, TI, 8)
    for x in (px - 3.4, px - 1.7): m.tube([(x - .22, py, 2.46), (x - .22, py + .12, .5)], .006, M['rail'], 5); m.tube([(x + .22, py, 2.46), (x + .22, py + .12, .5)], .006, M['rail'], 5); m.box((x - .25, py + .02, .47), (x + .25, py + .22, .50), M['timberd'], .008)
    for x, y in ((px + 2.0, py - .8), (px + 3.6, py - .8), (px + 2.0, py + .8), (px + 3.6, py + .8)): m.bx((x - .06, y - .06, 0), (x + .06, y + .06, 2.6), TI)
    m.bx((px + 1.9, py - .9, 1.2), (px + 3.7, py + .9, 1.28), TI); m.add([(px + 1.7, py - 1.1, 2.55), (px + 3.9, py - 1.1, 2.55), (px + 3.9, py, 3.35), (px + 1.7, py, 3.35), (px + 3.9, py + 1.1, 2.55), (px + 1.7, py + 1.1, 2.55)], [(0, 1, 2, 3), (4, 5, 3, 2)], [((0, 0), (2.2, 0), (2.2, 1.4), (0, 1.4))] * 2, M['tin']); m.tube([(px + 3.7 + t * 2.0, py, 1.25 - 1.05 * t) for t in np.linspace(0, 1, 8)], .24, M['zinc'], 12)
    # ---- lamps, benches ----
    for x, y in ((-19.6, -30), (-19.6, -43.4), (9.9, -31.5), (9.9, -12), (-5.6, -7.2), (-5.4, -43.4), (17, -43), (30.2, -24), (-10, -53), (2.0, -38.5)): post(m, M, x, y)
    for x, y, an in ((-3.6, -31, math.pi / 2), (-3.6, -36, math.pi / 2), (11.2, -23, math.pi / 2), (1.9, -24.5, math.pi / 2), (1.9, -29.5, math.pi / 2), (-19.4, -35.5, math.pi / 2), (-19.4, -26, math.pi / 2), (0, -55.8, 0), (-8, -55.8, 0), (18.5, -43.2, 0)): bench(m, M, x, y, an)
    # ---- the edge to the south: a wall of large stones with ivy hanging over it, a rail above, steps down ----
    from blocks import Side, rail
    f = Side(m, 0, 0, 0); f.o = np.array((X0, Y0), 'f8'); L = X1 - X0; f.b(0, L, -.5, 0, -8, .25, M['wallstone']); f.b(-.1, L + .1, -.55, .06, .25, .35, M['curb'])
    st = (24.0, 29.5); fall = []
    for x in np.arange(.6, L - .5, .42):
        if st[0] + 10.8 < x < st[1] + 11.6 or math.sin(x * .55) + .6 * math.sin(x * 1.37 + 1) < -.35: continue
        for z in np.arange(.15, -1.0 - 1.9 * abs(math.sin(x * .41 + .6)) - R.random() * 1.2, -.36): fall.append((X0 + x + R.normal(0, .12), Y0 - .16 - R.random() * .08, z))
    fall = np.array(fall); scatter('ivy', [green.hedge(M, f'ivy{i}', (.55, .28, .5), 60 + i, 'ash', .36, 520, 1) for i in range(3)], fall - (0, 0, .3), np.c_[np.zeros((len(fall), 2)), R.normal(0, .5, len(fall))], R.uniform(.8, 1.25, len(fall)), R.integers(0, 3, len(fall)), col)
    for a_, b_ in ((0, st[0] + 11.2), (st[1] + 11.2, L)): rail(f, M, a_, b_, -.22, .35, .95, (False, False))
    for i in range(40): m.bx((X0 + st[0] + 11.2, Y0 - .32 * i - .34, -8.5), (X0 + st[1] + 11.2, Y0 - .32 * i, -.175 * i), M['curb'])
    m.make('yard', col); balconies(M, info['spots'], col)
    P = np.array(info['roofs']); k = len(P); scatter('roof_garden', [*pl['tall'], SH['free'][2], *SH['ball']], P + (0, 0, .45), np.c_[np.zeros((k, 2)), R.uniform(0, 6.28, k)], R.uniform(.7, 1.1, k), R.integers(0, 5, k), col)
    # ---- the park on the slope round the complex: trees in groups on a lawn, shrubs, a path of pebbles down to the street ----
    feet = [(-34.6, 34.4, -58, 26), (-54, -34, -47, -1), (31.5, 52, -53, -7), (-35, 4, -93, -75), (-12, 30, -76, -56)]; hit = lambda q, e: np.array([any(a - e < x < b + e and c - e < y < d + e for a, b, c, d in feet) for x, y in q]); W_ = street(); near = lambda q, L, d: np.min(np.linalg.norm(q[:, None] - L[None, ::3], axis=2), 1) < d
    PA = np.array([(-7.6, -69.5), (-3, -76), (6, -80.5), (17, -82), (27, -86), (33, -93), (32, -100.5)]); from scipy.interpolate import splprep, splev; tk_, _ = splprep(PA.T, s=0); PA = np.stack(splev(np.linspace(0, 1, 90), tk_), 1); t = np.gradient(PA, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn_ = np.stack([-t[:, 1], t[:, 0]], 1); z_ = land.height(PA[:, 0], PA[:, 1]) + .10; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PA, axis=0), axis=1))]; pm_ = M3(); pm_.grid(np.stack([np.c_[PA + nn_ * .95, z_], np.c_[PA - nn_ * .95, z_]], 1), np.stack([np.c_[s_, 0 * s_], np.c_[s_, 0 * s_ + 1.9]], 1), M['pebble'], False); [pm_.tube(np.c_[PA + nn_ * o, z_ - .02], .05, M['rail'], 4) for o in (-.97, .97)]; pm_.make('path', col)
    q = np.c_[R.uniform(-80, 86, 5200), R.uniform(-124, 54, 5200)]; q = q[~hit(q, 3.4)]; q = q[~near(q, W_, 7.2) & ~near(q, PA, 2.6)]; view = (q[:, 0] > 3 + (q[:, 1] + 57) * -.16) & (q[:, 0] < 34 - (q[:, 1] + 57) * .10) & (q[:, 1] < -57); grp = land.fbm(q[:, 0], q[:, 1], .05, 3); keep = []
    for i, p in enumerate(q):
        if all((p[0] - q[j][0]) ** 2 + (p[1] - q[j][1]) ** 2 > 6.2 ** 2 for j in keep) and grp[i] > (.22 if view[i] else -.22): keep.append(i)
    p = q[keep]; mk_ = G['mid']; tr = [mk_[k] for k in ('oakA', 'oakB', 'limeA', 'limeB', 'mapleA', 'mapleB', 'slimA', 'stems')]; low = view[keep]; pk = np.where(low, R.choice([4, 5, 6, 7], len(p), p=[.25, .25, .2, .3]), R.choice(8, len(p), p=[.16, .14, .17, .15, .13, .11, .08, .06])); scatter('slope_trees', tr, np.c_[p, land.height(p[:, 0], p[:, 1]) - .15], np.c_[R.normal(0, .03, (len(p), 2)), R.uniform(0, 6.28, len(p))], np.where(low, R.uniform(.55, .78, len(p)), R.uniform(.66, 1.0, len(p))), pk, col); print('trees on the slope', len(p))
    q = np.c_[R.uniform(-80, 86, 3600), R.uniform(-126, 54, 3600)]; q = q[~hit(q, 1.2)]; q = q[~near(q, W_, 6.2) & ~near(q, PA, 2.0)]; q = q[land.fbm(q[:, 0], q[:, 1], .085, 3) + R.normal(0, .1, len(q)) > .20]; k = len(q); scatter('slope_shrubs', [*SH['free'], *SH['wild'][:2], *pl['tall']], np.c_[q, land.height(q[:, 0], q[:, 1]) - .05], np.c_[np.zeros((k, 2)), R.uniform(0, 6.28, k)], R.uniform(.7, 1.25, k), R.choice(8, k, p=[.17, .14, .15, .14, .06, .06, .14, .14]), col)
    gx, gy = np.meshgrid(np.arange(-66, 74, 1.32), np.arange(-124, 46, 1.32), indexing='ij'); q = np.c_[gx.ravel(), gy.ravel()] + R.normal(0, .10, (gx.size, 2)); q = q[~hit(q, .7)]; q = q[~near(q, W_, 5.6) & ~near(q, PA, 1.55)]; dx_, dy_ = (land.height(q[:, 0] + .5, q[:, 1]) - land.height(q[:, 0] - .5, q[:, 1])), (land.height(q[:, 0], q[:, 1] + .5) - land.height(q[:, 0], q[:, 1] - .5)); wildk = (land.fbm(q[:, 0], q[:, 1], .07, 3) > .25) & (q[:, 1] < -62); scatter('park', [*LW['park'], *LW['wild']], np.c_[q, land.height(q[:, 0], q[:, 1]) - .012], np.c_[np.arctan(dy_), -np.arctan(dx_), R.normal(0, .12, len(q))], R.uniform(.95, 1.1, len(q)), R.integers(0, 4, len(q)) + 4 * wildk, col); print('grass', len(q), flush=True)
    # an avenue: trees along the street
    t = np.gradient(W_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn_ = np.stack([-t[:, 1], t[:, 0]], 1); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]
    for o in (-6.3, 6.3): u = np.arange(3, s_[-1], 9.5); q = np.stack([np.interp(u, s_, (W_ + nn_ * o)[:, i]) for i in (0, 1)], 1); q = q[~hit(q, 2.5)]; k = len(q); scatter(f'avenue{o:.0f}', [mk_['limeA'], mk_['limeB']], np.c_[q, land.height(q[:, 0], q[:, 1]) - .1], np.c_[R.normal(0, .02, (k, 2)), R.uniform(0, 6.28, k)], R.uniform(.66, .82, k), R.integers(0, 2, k), col)
    # a street below with a pavement
    W_ = street(); t = np.gradient(W_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn_ = np.stack([-t[:, 1], t[:, 0]], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]; asp = pbr('asphalt', 'clean_asphalt', (4, 4), val=1.7, sat=.5); m = M3(); base = land.height(W_[:, 0], W_[:, 1])
    from scipy.ndimage import gaussian_filter1d; hh = gaussian_filter1d(np.max([land.height(*(W_ + nn_ * o).T) for o in (-4.5, -2, 0, 2, 4.5)], 0), 5) + .22
    for o0, o1, dz, mt in ((-3.2, 3.2, 0, asp), (3.2, 5.0, .12, M['band']), (-5.0, -3.2, .12, M['band'])): m.grid(np.stack([np.c_[W_ + nn_ * o1, hh + dz], np.c_[W_ + nn_ * o0, hh + dz]], 1), np.stack([np.c_[s, 0 * s], np.c_[s, 0 * s + o1 - o0]], 1), mt, False)
    for o in (-5.0, -3.2, 3.2, 5.0): m.grid(np.stack([np.c_[W_ + nn_ * o, hh + .12], np.c_[W_ + nn_ * o, hh - 1.2]], 1)[:: -1 if o in (3.2, -5.0) else 1], np.stack([np.c_[s, 0 * s], np.c_[s, 0 * s + 1]], 1), M['curb'], False)
    m.make('street', col)
