"""The yard between the houses: plane trees, a pergola of vines with a long table under it, a fountain, a place to play, lamps;
the wall it stands on, the planted slope round the complex, and what people keep on their balconies."""
from base import *
import flora as fl, land, town
import quarter as qt
Y0, X0, X1 = -57., -35.2, 32.8                            # the south edge of the yard, its sides
PERG = (-17.5, -7.0, -41.0, -25.0)                         # the pergola: x0 x1 y0 y1
FOUNT = (5.5, -24.0)
PLANES = [(19.5, -33.5, 1.05, 0), (-26.5, -14.5, .95, 1), (-25.5, -49.0, 1.1, 2), (23.0, -10.5, .85, 1), (15.5, -51.5, .92, 0), (25.5, -50.5, .8, 2)]
BEDS = [(-31.0, -20.5, -20.5, -8.0), (-31.0, -53.5, -20.8, -43.0), (12.5, -41.0, 27.5, -26.5), (18.0, -16.5, 28.0, -5.5), (4.0, -54.0, 15.0, -45.5), (-4.0, -20.5, 1.0, -9.0), (20.5, -54.5, 29.5, -46.5), (-17.5, -47.5, -8.5, -44.2)]
def inbed(x, y, e=0.): return any(a - e < x < c + e and b - e < y < d + e for a, b, c, d in BEDS)
def post(m, M, x, y, h=4.2):
    """A lamp on a post: a plain iron lantern."""
    m.cyl((x, y, 0), .085, .5, M['rail'], n=14); m.cyl((x, y, .5), .045, h - .5, M['rail'], n=12); m.cyl((x, y, h), .05, .06, M['rail'], r2=.15, n=6); m.lathe((x, y, h + .06), [(.12, 0), (.17, .36)], M['lampglass'], 6); m.lathe((x, y, h + .42), [(.20, 0), (.03, .14), (.01, .22)], M['rail'], 6); m.lathe((x, y, h + .12), [(.001, 0), (.045, .02), (.05, .12), (.001, .16)], M['bulb'], 10); light('POINT', (x, y, h + .24), 150, '#ffd6a0', .12, name='post')
def bench(m, M, x, y, a, l=2.0):
    co, si = math.cos(a), math.sin(a); w = lambda u, v: (x + u * co - v * si, y + u * si + v * co)
    for v, z in ((-.20, .43), (-.10, .44), (0., .44), (.10, .44)): p = w(0, v); m.box((p[0] - l / 2, p[1] - .042, z), (p[0] + l / 2, p[1] + .042, z + .032), M['timber'], .006, 1, 'x', rot=a)
    for v, z in ((.215, .58), (.245, .70), (.275, .82)): p = w(0, v); m.box((p[0] - l / 2, p[1] - .014, z), (p[0] + l / 2, p[1] + .014, z + .085), M['timber'], .006, 1, 'x', rot=a)
    for u in (-l * .38, l * .38): m.tube([(*w(u, -.23), 0), (*w(u, -.21), .42), (*w(u, .13), .42), (*w(u, .30), .92)], .018, M['rail'], 8); m.tube([(*w(u, .13), .42), (*w(u, .17), 0)], .018, M['rail'], 8)
def jug(m, M, x, y, z, s=1., mat='clay'):
    """A clay jug for wine: round belly, narrow neck, a spout and one handle."""
    m.lathe((x, y, z), [(.001, 0), (.055 * s, .001), (.085 * s, .05 * s), (.105 * s, .115 * s), (.095 * s, .175 * s), (.055 * s, .225 * s), (.030 * s, .262 * s), (.028 * s, .315 * s), (.044 * s, .345 * s), (.040 * s, .347 * s), (.024 * s, .312 * s), (.024 * s, .27 * s)], M[mat], 40); t = np.linspace(0, 1, 14); m.tube(np.stack([x + (.032 + .085 * np.sin(np.pi * t) ** .8 + .055 * t) * s, 0 * t + y, z + (.325 - .165 * t) * s], 1), .0095 * s, M[mat], 8)
def plate(m, M, x, y, z, r=.13, mat='china'): m.lathe((x, y, z), [(.001, .002), (r * .6, .002), (r * .96, .014), (r, .017), (r * .97, .019), (r * .6, .007), (.001, .006)], M[mat], 40)
def tumbler(m, M, x, y, z, wine=True): m.lathe((x, y, z), [(.001, .001), (.028, .001), (.034, .09), (.0325, .09), (.0268, .006), (.001, .006)], M['clear'], 24); wine and m.lathe((x, y, z + .006), [(.001, 0), (.0264, 0), (.0295, .045), (.001, .045)], M['wine'], 24)
def things(M):
    """What stands on tables."""
    M['lampglass'] = glass('lampglass', .05, (.95, .88, .74, 1)); M['china'] = plain('china', '#ddd5c6', .25, coat=.5); M['clear'] = glass('tumbler', .06, (.93, .93, .90, 1)); M['wine'] = plain('wine_amber', '#c9792b', .08); M['crust'] = plain('crust', '#b9783a', .75, bump=.5); M['vstem'] = plain('vine_stem', '#5a4634', .95, bump=.7); M['vleaf'] = fl.leafmat('vine_leaf', '#4a6a22', '#9ab549', .5); M['grape0'] = plain('grape_dark', '#2b1a35', .35, coat=.2); M['grape1'] = plain('grape_green', '#9aa450', .3, coat=.2); M['signtext'] = emit('sign_text', '#ffe3b8', 2.6); M['signtext']['lamp'] = 2.6; M['clothw'] = plain('table_cloth', '#dcd2bf', .9, bump=.2); M['rubber'] = plain('play_floor', '#a5714c', .95, bump=.6)
def bread(m, M, x, y, z, a):
    """Shoti: the long bread with pointed ends from the clay oven."""
    t = np.linspace(-1, 1, 30); w = .072 * (1 - np.abs(t) ** 2.2) + .006; b = .06 * (np.abs(t) ** 2); P = []
    for q, ww, bb in zip(t, w, b):
        u, v = .21 * q, bb; c = np.array((x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))); n = np.array((-math.sin(a), math.cos(a))); P.append([(*(c + n * ww * math.cos(f)), z + .028 * (1 - abs(q) ** 3) * (1 if math.sin(f) > 0 else .3) * abs(math.sin(f)) ** .8 * np.sign(math.sin(f)) + .009) for f in np.linspace(0, 6.283, 16, endpoint=False)])
    P = np.array(P); m.grid(P[:, ::-1], np.stack(np.meshgrid(t * .2, np.linspace(0, .3, 17), indexing='ij'), -1), M['crust'], True, closed_v=True)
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
    p = np.stack([r.uniform(x0 - .3, x1 + .3, n * 2), r.uniform(y0 - .3, y1 + .3, n * 2)], 1); k = np.sin(p[:, 0] * 1.9 + seed) * np.sin(p[:, 1] * 1.6 + 1) + .5 * np.sin(p[:, 0] * 4.1 + p[:, 1] * 3.3) + r.normal(0, .5, n * 2) > -.32; p = p[k][:n]; zz = z + .12 + np.abs(r.normal(0, .15, len(p))) - np.where(r.random(len(p)) < .18, r.random(len(p)) * hang, 0); fl.leaves(m, np.c_[p, zz], np.c_[r.normal(0, 1, (len(p), 2)), r.uniform(-.5, .1, len(p))], r.uniform(.09, .17, len(p)), 'plane', M['vleaf'], r, .7, .2, .2)
    for i in range(int((y1 - y0) * (x1 - x0) * .55)):       # shoots
        x, y = r.uniform(x0, x1), r.uniform(y0, y1); l = r.uniform(.25, .8) * (1.5 if min(x - x0, x1 - x) < .6 else .7); q = np.array([(x + .06 * math.sin(t * 6 + i), y + .05 * math.cos(t * 5 + i), z + .05 - l * t) for t in np.linspace(0, 1, 6)]); m.tube(q, .003, M['vstem'], 4); j = int(l / .06); t = r.random(j); fl.leaves(m, np.stack([np.interp(t, np.linspace(0, 1, 6), q[:, a]) for a in range(3)], 1), np.c_[r.normal(0, 1, (j, 2)), -.4 + 0 * t], r.uniform(.07, .13, j), 'plane', M['vleaf'], r, .5, .2, .2)
    g = M3()
    for i in range(int((y1 - y0) * (x1 - x0) * .42)):
        x, y = r.uniform(x0 + .2, x1 - .2), r.uniform(y0 + .2, y1 - .2); l = r.uniform(.14, .22)
        for _ in range(34): t = r.random() ** .8; a = r.uniform(0, 6.28); q = .042 * (1 - t) ** .6 + .006; g.lathe((x + q * math.cos(a), y + q * math.sin(a), z - .06 - l * t), [(.0004, 0), (.0078, .0045), (.0088, .009), (.006, .015), (.0004, .0175)], M['grape%d' % (i % 2)], 8)
    g.make(name + '_grapes', coll('yard')); return fl.finish(m, name, coll('yard'))
def clay_pot(M):
    if 'pot' in bpy.data.collections: return bpy.data.collections['pot']
    pot = bpy.data.collections.new('pot'); m = M3(); m.lathe((0, 0, 0), [(.001, 0), (.13, 0), (.185, .27), (.20, .27), (.20, .32), (.175, .32), (.165, .27), (.001, .27)], M['clay'], 28); m.make('pot', pot); return pot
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
def signs(M, S, col):
    f = bpy.data.fonts.load(T + '/georgian.ttf'); W_ = ('საცხობი', 'აფთიაქი', 'ყავა', 'მარკეტი', 'ყვავილები', 'წიგნები', 'თონე', 'ღვინო', 'სალონი', 'ხილი'); mt = M['signtext']
    for (x, y, z), a, i in S:
        c = bpy.data.curves.new('sign', 'FONT'); c.font = f; c.body = W_[i % len(W_)]; c.size = .34; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .012; c.materials.append(mt); o = bpy.data.objects.new('sign', c); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, a); col.objects.link(o)
def build(M, info):
    col = coll('yard'); town.materials(M) if 'wood_a' not in M else None; T_ = town.trees(M); pl = flat_plants(M); R = np.random.default_rng(17)
    M['paver'] = bricks('paver', ['#857566', '#958575', '#a39482', '#7b6c5f', '#aea08d', '#8c7a6a'], '#6f6659', L=.2, C=.1, bump=.7, rough=.8, stain=.3, joint=.004); M['band'] = pbr('stone_band', 'silver_travertine', (2.4, 2.4), src=T, nrm=.5, val=.88, sat=.8, joints=(.9, .45, .006)); M['curb'] = pbr('curb', 'silver_travertine', (2.4, 2.4), src=T, nrm=.4, val=.95, joints=(1.2, 50, .006)); M['soil'] = plain('soil', '#4a3a2a', .95, bump=.6)
    things(M)
    m = M3(); m.bx((X0, Y0, -.6), (X1, 1.0, 0), M['paver'])
    for y in (-5.2, -22.6, -42.6): m.bx((X0, y - .45, -.1), (X1, y + .45, .006), M['band'])
    for x in (-19.6, 10.2, 30.6): m.bx((x - .45, Y0, -.1), (x + .45, 0, .007), M['band'])
    # ---- beds with a low stone edge: lawn, shrubs, grasses ----
    LP, SP, SK, SS = [], [], [], []
    for a, b, c, d in BEDS:
        w = .32; m.bxs([(a, b, 0, c, b + w, .42), (a, d - w, 0, c, d, .42), (a, b + w, 0, a + w, d - w, .42), (c - w, b + w, 0, c, d - w, .42)], M['curb']); m.bx((a + w, b + w, 0), (c - w, d - w, .34), M['soil']); ar = (c - a) * (d - b); n = int(ar * 26); q = np.c_[R.uniform(a + .45, c - .45, n), R.uniform(b + .45, d - .45, n)]; e = np.minimum.reduce([q[:, 0] - a, c - q[:, 0], q[:, 1] - b, d - q[:, 1]]); LP.append(q[(e > 1.2) | (R.random(n) < .5)])
        L = 2 * (c - a + d - b)
        for s in np.arange(0, L, .62):
            if R.random() < .22: continue
            s_ = s % L; p = (a + s_, b) if s_ < c - a else (c, b + s_ - (c - a)) if s_ < c - a + d - b else (c - (s_ - (c - a) - (d - b)), d) if s_ < 2 * (c - a) + d - b else (a, d - (s_ - 2 * (c - a) - (d - b))); p = np.clip(p, (a + .85, b + .85), (c - .85, d - .85)) + R.normal(0, .12, 2); SP.append(p); k = int(R.choice(8, p=[.13, .11, .13, .11, .10, .22, .10, .10])); SK.append(k); SS.append(R.uniform(.6, 1.0))
    LP = np.concatenate(LP); scatter('lawn', pl['grass'], np.c_[LP, np.full(len(LP), .33)], np.c_[R.normal(0, .06, (len(LP), 2)), R.uniform(0, 6.28, len(LP))], R.uniform(.8, 1.35, len(LP)), R.integers(0, 3, len(LP)), col); SP = np.array(SP); scatter('shrubs', [*pl['shrub'], *pl['lav'], *pl['tall']], np.c_[SP, np.full(len(SP), .33)], np.c_[0 * SP, R.uniform(0, 6.28, len(SP))], np.array(SS), np.array(SK), col)
    for x, y, s, k in PLANES: put(T_['plane'][k], (x, y, .3), x * 1.7, s, col)
    # ---- the pergola, its vines, the long table ----
    a, b, c, d = PERG; TI = M['timber']; h = 2.75
    for x in (a + .1, (a + b) / 2 - 3.05, (a + b) / 2 + 3.05, b - .1)[::3]:
        for y in np.linspace(c, d, 6): m.bx((x - .075, y - .075, 0), (x + .075, y + .075, h), TI); m.bx((x - .13, y - .13, 0), (x + .13, y + .13, .32), M['curb']); f = 1 if x < (a + b) / 2 else -1; t = np.linspace(0, np.pi / 2, 8); m.tube([(x + f * .55 * (1 - math.cos(q)), y, h - .60 + .60 * math.sin(q) - .02) for q in t], .035, TI, 6)
        m.bx((x - .06, c - .5, h), (x + .06, d + .5, h + .20), TI)
    m.bxs([(a - .5, y - .04, h + .20, b + .5, y + .04, h + .36) for y in np.arange(c - .3, d + .35, .8)], TI); m.bxs([(x - .02, c - .5, h + .36, x + .02, d + .5, h + .40) for x in np.arange(a - .3, b + .35, .55)], TI)
    for q in range(3):                                       # vine trunks at the posts
        for x in (a + .1, b - .1): y = np.linspace(c, d, 6)[q * 2 + (x > a + 1)]; m.tube([(x + .13 * math.cos(t * 7 + q), y + .13 * math.sin(t * 7 + q), h * 1.05 * t) for t in np.linspace(0, 1, 22)], np.linspace(.045, .02, 22), M['vstem'], 8)
    vine(M, 'vines', a - .4, b + .4, c - .4, d + .4, h + .36)
    tx, y0, y1 = (a + b) / 2, c + 2.6, d - 2.6; m.box((tx - .55, y0, .70), (tx + .55, y1, .755), M['timberd'], .012, 2, 'y'); [m.box((tx - .42, y - .05, 0), (tx + .42, y + .05, .70), M['timberd'], .01) for y in np.linspace(y0 + .6, y1 - .6, 4)]; m.bx((tx - .30, y0 - .10, .757), (tx + .30, y1 + .10, .761), M['clothw']); m.bx((tx - .30, y0 - .105, .45), (tx + .30, y0 - .10, .761), M['clothw'])
    for s in (-1, 1): x = tx + s * .98; m.box((x - .19, y0 + .1, .42), (x + .19, y1 - .1, .47), M['timberd'], .01, 2, 'y'); [m.box((x - .15, y - .04, 0), (x + .15, y + .04, .42), M['timberd'], .008) for y in np.linspace(y0 + .8, y1 - .8, 4)]
    zt = .762; pom = center(model('food_pomegranate_01')); n = int((y1 - y0) / .78)
    for i in range(n):
        y = y0 + .5 + i * .78
        for s in (-1, 1): plate(m, M, tx + s * .40, y + R.normal(0, .02), .756, .125); tumbler(m, M, tx + s * .27, y + .17 + R.normal(0, .02), zt - .004)
        k = i % 4
        if k == 0: jug(m, M, tx + R.normal(0, .05), y + .3, zt, 1.0)
        elif k == 1: bread(m, M, tx - .02, y + .32, zt + .015, 1.2); bread(m, M, tx + .09, y + .40, zt + .015, 1.35)
        elif k == 2: m.lathe((tx, y + .32, zt), [(.001, 0), (.07, .001), (.15, .055), (.155, .06), (.145, .06), (.07, .012), (.001, .01)], M['clay'], 40); [put(pom, (tx + p, y + .32 + q, zt + o), R.uniform(0, 6), .85, col, (R.normal(0, .3), 0)) for p, q, o in ((.05, .03, .012), (-.055, .02, .012), (.0, -.06, .012), (0, .0, .08))]
        else: jug(m, M, tx - .06, y + .34, zt, .8, 'clay'); plate(m, M, tx + .10, y + .3, zt, .10)
    # strings of small lamps between the posts
    for y in np.linspace(c, d, 6)[:-1]:
        for x0, x1 in ((a + .1, b - .1),): t = np.linspace(0, 1, 40); q = np.stack([x0 + (x1 - x0) * t, y + .3 + (d - c) / 5 * t, h - .12 - .42 * (4 * t * (1 - t))], 1); m.tube(q, .004, M['rail'], 4); [m.lathe((*(p - (0, 0, .055)),), [(.001, 0), (.016, .012), (.019, .03), (.009, .05), (.001, .052)], M['bulb'], 10) for p in q[3:-2:5]]; light('POINT', (tx, y + 1.6, h - .5), 60, '#ffd29a', .4, name='string')
    # ---- the fountain ----
    fx, fy = FOUNT; m.lathe((fx, fy, 0), [(2.65, 0), (2.65, .40), (2.60, .46), (2.28, .46), (2.24, .42), (2.24, .1), (.001, .1)], M['curb'], 72, sharp=1); m.lathe((fx, fy, .34), [(2.235, 0), (.02, .0)], land.water(), 72); m.lathe((fx, fy, .1), [(.34, 0), (.30, .2), (.16, .35), (.13, .8), (.20, .95), (.72, 1.10), (.80, 1.16), (.78, 1.19), (.66, 1.16), (.10, 1.10), (.09, 1.5), (.001, 1.52)], M['curb'], 48); jm = glass('jet', .10, (.97, .97, .95, 1))
    for i in range(16): an = i * 2 * math.pi / 16; t = np.linspace(0, 1, 16); rr = .76 + .62 * t; z_ = 1.24 + .10 * np.sin(np.pi * np.minimum(t * 2.4, 1)) - .92 * np.clip((t - .12) / .88, 0, 1) ** 1.8; m.tube(np.stack([fx + rr * math.cos(an), fy + rr * math.sin(an), z_], 1), np.linspace(.013, .008, 16), jm, 6)
    light('POINT', (fx, fy, .75), 90, '#ffd9a8', .3, name='fountain')
    # ---- the café: tables under linen parasols, small trees in clay pots between the shops ----
    s3 = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01', 'chair_02')]; M['parasol'] = plain('parasol', '#e3d8c4', .95, bump=.4); M['parasol'].use_backface_culling = False; P, RO, K_ = [], [], []
    for i, (x, y) in enumerate(((-21.3, -4.2), (-18.6, -5.0), (-15.9, -4.1), (3.4, -4.4), (6.2, -5.2), (9.1, -4.3), (12.0, -5.1))):
        a = R.uniform(0, 6.28); P.append((x, y, 0)); RO.append((0, 0, a)); K_.append(0)
        for q in range(3 if i % 3 else 2): b_ = a + q * 2.1 + R.normal(0, .15); P.append((x + .74 * math.cos(b_), y + .74 * math.sin(b_), 0)); RO.append((0, 0, b_ - math.pi / 2)); K_.append(1 + q % 2)
        if i % 2 == 0:
            m.cyl((x, y, 0), .28, .07, M['curb'], n=28); m.cyl((x, y, .07), .022, 2.55, M['timber'], n=12); t = np.linspace(0, 2 * np.pi, 9)[:-1] + .2; rim = np.stack([x + 1.42 * np.cos(t), y + 1.42 * np.sin(t), 0 * t + 2.18], 1); top = np.array((x, y, 2.66))
            for j in range(8): p0, p1 = rim[j], rim[(j + 1) % 8]; d_ = np.array((0, 0, -.17)); m.add([top, p0, p1, p1 + d_, p0 + d_], [(0, 1, 2), (1, 4, 3, 2)], [[(0, 1), (0, 0), (1, 0)], [(0, 0), (0, -.1), (1, -.1), (1, 0)]], M['parasol']); m.tube([top - (0, 0, .05), p0 + (0, 0, -.01)], .009, M['timber'], 6)
    scatter('cafe', s3, P, RO, np.ones(len(P)), K_, col); potc = bpy.data.collections.new('bigpot'); mm = M3(); mm.lathe((0, 0, 0), [(.001, 0), (.24, 0), (.36, .50), (.40, .50), (.40, .58), (.34, .58), (.32, .50), (.001, .50)], M['clay'], 36); mm.make('bigpot', potc)
    for x in (-20.0, -13.0, -6.0, 1.2, 8.0, 15.0, 22.0): put(potc, (x, -1.15, 0), x, 1, col); put(T_['lime'][int(abs(x)) % 2], (x, -1.15, .45), x * 2, .26, col)
    for x, y, s in ((-1.4, -14.5, .62), (23.8, -31.0, .7), (-29.5, -33.5, .75)): put(T_['lime'][int(abs(x)) % 2], (x, y, .3 if inbed(x, y) else 0), x * 2, s, col); inbed(x, y) or m.bxs([(x - 1.1, y - 1.1, 0, x + 1.1, y - .9, .3), (x - 1.1, y + .9, 0, x + 1.1, y + 1.1, .3), (x - 1.1, y - .9, 0, x - .9, y + .9, .3), (x + .9, y - .9, 0, x + 1.1, y + .9, .3)], M['curb'])
    m.bx((-.42, -.07, 0), (.11, .4, H0 + 8 * H), M['terra'])                                # the seam between the two houses
    for x, y, s, k in PLANES: light('SPOT', (x + 1.3, y - 1.5, .5), 420, '#ffcf96', .1, rot=(math.radians(158), 0, math.radians(40)), name='uplight'); bpy.data.objects[-1] if False else None
    for (x, y, z), a, i in info['signs']: light('AREA', (x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), 3.3 + z - 3.6), 34, '#ffd9a6', 1.6, name='shoplight')
    # small lamps on lines across the yard
    for p0, p1 in (((-7.2, -26, 3.4), (9.8, -12, 4.3)), ((9.8, -12, 4.3), (9.8, -31, 4.3)), ((9.8, -31, 4.3), (-7.2, -33, 3.4)), ((-7.2, -26, 3.4), (9.8, -31, 4.3))):
        t = np.linspace(0, 1, 60); q = np.stack([np.interp(t, (0, 1), (p0[i], p1[i])) for i in range(3)], 1); q[:, 2] -= 1.1 * 4 * t * (1 - t) * .55; m.tube(q, .005, M['rail'], 4); [m.lathe(tuple(p_ - (0, 0, .07)), [(.001, 0), (.022, .015), (.026, .04), (.012, .065), (.001, .068)], M['bulb'], 10) for p_ in q[2:-1:3]]; [light('POINT', tuple(p_ - (0, 0, .15)), 14, '#ffd29a', .3, name='line') for p_ in q[8:-4:12]]
    # ---- a place to play ----
    px, py = 21.5, -21.5; m.bx((px - 5.5, py - 4.2, 0), (px + 5.5, py + 4.2, .012), M['rubber'])
    for x in (px - 4.4, px - .6): m.tube([(x, py - 1.0, 0), (x, py, 2.5), (x, py + 1.0, 0)], .06, TI, 8)
    m.tube([(px - 4.6, py, 2.5), (px - .4, py, 2.5)], .06, TI, 8)
    for x in (px - 3.4, px - 1.7): m.tube([(x - .22, py, 2.46), (x - .22, py + .12, .5)], .006, M['rail'], 5); m.tube([(x + .22, py, 2.46), (x + .22, py + .12, .5)], .006, M['rail'], 5); m.box((x - .25, py + .02, .47), (x + .25, py + .22, .50), M['timberd'], .008)
    for x, y in ((px + 2.0, py - .8), (px + 3.6, py - .8), (px + 2.0, py + .8), (px + 3.6, py + .8)): m.bx((x - .06, y - .06, 0), (x + .06, y + .06, 2.6), TI)
    m.bx((px + 1.9, py - .9, 1.2), (px + 3.7, py + .9, 1.28), TI); m.add([(px + 1.7, py - 1.1, 2.55), (px + 3.9, py - 1.1, 2.55), (px + 3.9, py, 3.35), (px + 1.7, py, 3.35), (px + 3.9, py + 1.1, 2.55), (px + 1.7, py + 1.1, 2.55)], [(0, 1, 2, 3), (4, 5, 3, 2)], [((0, 0), (2.2, 0), (2.2, 1.4), (0, 1.4))] * 2, M['tin']); m.tube([(px + 3.7 + t * 2.0, py, 1.25 - 1.05 * t) for t in np.linspace(0, 1, 8)], .24, M['zinc'], 12)
    # ---- lamps, benches ----
    for x, y in ((-19.8, -30), (-19.6, -43.4), (9.8, -31), (9.8, -12), (-6, -6.5), (-21, -40), (17, -44), (29.8, -28), (-10, -52), (1, -34)): post(m, M, x, y)
    for x, y, an in ((-3.6, -31, -math.pi / 2), (-3.6, -36, -math.pi / 2), (10.6, -21, math.pi / 2), (2.5, -29.5, math.pi), (8.8, -29.3, math.pi), (-5.6, -46.8, math.pi * .5), (-23.5, -30, math.pi / 2), (-23.5, -36, math.pi / 2), (0, -55.6, math.pi), (-8, -55.6, math.pi), (18.5, -43.2, 0)): bench(m, M, x, y, an)
    # ---- the edge to the south: a wall of brick arches below, an iron rail above, steps down ----
    from blocks import Side, rail
    f = Side(m, 0, 0, 0); f.o = np.array((X0, Y0), 'f8'); L = X1 - X0; f.b(0, L, -.5, 0, -8, .25, M['old']); f.b(-.1, L + .1, -.55, .06, .25, .35, M['curb'])
    st = (24.0, 29.5)
    for a_, b_ in ((0, st[0] + 11.2), (st[1] + 11.2, L)): rail(f, M, a_, b_, -.22, .35, .95, (False, False))
    for i in range(11): x = 3.2 + i * 5.9; t = np.linspace(0, np.pi, 17); P = np.stack([x - 1.9 * np.cos(t), -4.0 + 1.9 * np.sin(t)], 1); V = [f.p(q[0], .004, q[1]) for q in P] + [f.p(x + 1.9, .004, -8), f.p(x - 1.9, .004, -8)]; m.add(V[::-1], [tuple(range(len(V)))], [[(0, 0)] * len(V)], M['dark']); f.curve(np.stack([x - 2.05 * np.cos(t), -4.0 + 2.05 * np.sin(t)], 1), .3, 0, .05, M['curb'])
    for i in range(40): m.bx((X0 + st[0] + 11.2, Y0 - .32 * i - .34, -8.5), (X0 + st[1] + 11.2, Y0 - .32 * i, -.175 * i), M['curb'])
    m.make('yard', col); balconies(M, info['spots'], col); signs(M, info['signs'], col)
    P = np.array(info['roofs']); k = len(P); scatter('roof_garden', [*pl['tall'], *pl['shrub'][:3]], P + (0, 0, .45), np.c_[np.zeros((k, 2)), R.uniform(0, 6.28, k)], R.uniform(.7, 1.1, k), R.integers(0, 5, k), col)
    # ---- the slope round the complex: trees, shrubs, paths ----
    q = np.c_[R.uniform(-78, 84, 5200), R.uniform(-128, 52, 5200)]; feet = [(-34.6, 34.4, -58, 26), (-54, -34, -47, -1), (31.5, 52, -53, -7), (-35, 4, -93, -75), (-12, 30, -72, -56)]
    ok = np.array([not any(a - 1.6 < x < b + 1.6 and c - 1.6 < y < d + 1.6 for a, b, c, d in feet) for x, y in q]); q = q[ok]; view = (q[:, 0] > 3 + (q[:, 1] + 57) * -.16) & (q[:, 0] < 34 - (q[:, 1] + 57) * .10) & (q[:, 1] < -57); tr = [T_['plane'][1], *T_['lime'], *T_['cypress'], *T_['pine'][:2]]
    keep = []; 
    for i, p in enumerate(q):
        if len(keep) >= 330: break
        if all((p[0] - q[j][0]) ** 2 + (p[1] - q[j][1]) ** 2 > 4.2 ** 2 for j in keep[-330:]) and not (view[i] and R.random() < .75): keep.append(i)
    p = q[keep]; low = view[keep]; pk = np.where(low, R.choice([1, 4, 5], len(p)), R.choice(9, len(p), p=[.12, .17, .16, .15, .08, .08, .06, .09, .09])); scatter('slope_trees', tr, np.c_[p, land.height(p[:, 0], p[:, 1]) - .15], np.c_[R.normal(0, .03, (len(p), 2)), R.uniform(0, 6.28, len(p))], np.where(low, R.uniform(.35, .5, len(p)), R.uniform(.55, 1.0, len(p))), pk, col)
    p = q[2000:4600]; p = p[land.fbm(p[:, 0], p[:, 1], .09, 3) > -.05]; k = len(p); scatter('slope_shrubs', [*pl['shrub'], *pl['tall']], np.c_[p, land.height(p[:, 0], p[:, 1]) - .05], np.c_[np.zeros((k, 2)), R.uniform(0, 6.28, k)], R.uniform(.9, 1.9, k), R.integers(0, 7, k), col)
    # a street below with a pavement
    way = np.array([(-120, -62), (-84, -72), (-58, -98), (-20, -108), (24, -104), (58, -92), (88, -66), (92, -20), (80, 30), (40, 48), (-20, 44), (-66, 34), (-96, 4)], 'f8'); from scipy.interpolate import splprep, splev
    tck, _ = splprep(way.T, s=0); W_ = np.stack(splev(np.linspace(0, 1, 420), tck), 1); t = np.gradient(W_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn_ = np.stack([-t[:, 1], t[:, 0]], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]; asp = pbr('asphalt', 'clean_asphalt', (4, 4), val=1.7, sat=.5); m = M3(); base = land.height(W_[:, 0], W_[:, 1])
    from scipy.ndimage import gaussian_filter1d; hh = gaussian_filter1d(np.max([land.height(*(W_ + nn_ * o).T) for o in (-4.5, -2, 0, 2, 4.5)], 0), 5) + .22
    for o0, o1, dz, mt in ((-3.2, 3.2, 0, asp), (3.2, 5.0, .12, M['band']), (-5.0, -3.2, .12, M['band'])): m.grid(np.stack([np.c_[W_ + nn_ * o1, hh + dz], np.c_[W_ + nn_ * o0, hh + dz]], 1), np.stack([np.c_[s, 0 * s], np.c_[s, 0 * s + o1 - o0]], 1), mt, False)
    for o in (-5.0, -3.2, 3.2, 5.0): m.grid(np.stack([np.c_[W_ + nn_ * o, hh + .12], np.c_[W_ + nn_ * o, hh - 1.2]], 1)[:: -1 if o in (3.2, -5.0) else 1], np.stack([np.c_[s, 0 * s], np.c_[s, 0 * s + 1]], 1), M['curb'], False)
    m.make('street', col)
