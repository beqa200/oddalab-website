"""The rest of the home, on the way of the visitor: kitchen, hall, the child's room, the bedroom over the yard."""
from base import *
from home import *
import home as hm, interior as it, yard as yd, props as pr
KX1, KY0, KY1 = -13.40, 7.09, 10.90                       # kitchen: from the west side of the house to KX1
HX0, HX1, HY1 = -13.26, -6.40, 8.69                       # hall
CX0, CX1 = -13.95, -10.64                                 # child's room
BX0, BX1, BY1 = -10.50, -4.20, 5.05                       # bedroom
PX0, PX1 = -8.65, -7.25                                   # the way from the hall to the bedroom, with wardrobes
T_ = 'trim'
def lamps(M, g):
    """The glowing parts of the lamps of one room, so that they can be switched on by themselves."""
    q = dict(M)
    for k in ('opal', 'bulb', 'strip'):
        n = f'{k}_{g}'
        if n not in M: c = M[k].copy(); c.name = n; c['lamp'] = M[k]['lamp']; c['room'] = g; M[n] = c
        q[k] = M[n]
    s = f'shade_{g}'
    if s not in M: M[s] = M['shade']
    return q
def lit(g, *a, **k): o = light(*a, **k); o['room'] = g; return o
def tag(g, n0):
    """Lamps that others made since n0 belong to room g."""
    for o in list(bpy.data.objects)[n0:]:
        if o.type == 'LIGHT': o['room'] = g
class Room:
    """Remembers the lamps that are made inside it."""
    def __init__(s, g): s.g = g
    def __enter__(s): s.old = {o.name for o in bpy.data.objects if o.type == 'LIGHT'}; return s
    def __exit__(s, *a):
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.name not in s.old: o['room'] = s.g
def wall(m, M, ax, at, a, b, mats, holes=(), th=.14, trims=(True, True), top=None):
    """A wall inside the home. ax 'x': it runs along x from a to b, its middle at y = at. mats: the side that looks down the other axis, and the one that looks up it."""
    C_ = top or C; T = M[T_]; hs = sorted(holes)
    def bx(u0, u1, v0, v1, z0, z1, mt): m.bx((u0, v0, z0) if ax == 'x' else (v0, u0, z0), (u1, v1, z1) if ax == 'x' else (v1, u1, z1), mt)
    for sg, mt, on in ((-1, mats[0], trims[0]), (1, mats[1], trims[1])):
        v = sorted((at, at + sg * th / 2)); f = at + sg * th / 2; o = lambda d: sorted((f, f + sg * d)); x = a
        for h0, h1, hh in hs: bx(x, h0, *v, F, C_, mt); bx(h0, h1, *v, F + hh, C_, mt); x = h1
        bx(x, b, *v, F, C_, mt)
        for h0, h1, hh in hs: bx(h0 - .10, h0, *o(.028), F, F + hh + .10, T); bx(h1, h1 + .10, *o(.028), F, F + hh + .10, T); bx(h0, h1, *o(.028), F + hh, F + hh + .10, T); bx(h0 - .14, h1 + .14, *o(.05), F + hh + .10, F + hh + .135, T)
        if not on: continue
        ed = [a] + [q for h in hs for q in (h[0] - .10, h[1] + .10)] + [b]
        for p, q in zip(ed[::2], ed[1::2]):
            if q > p: bx(p, q, *o(.03), F, F + .15, T); bx(p, q, *o(.022), F + .15, F + .172, T)
        for d, z0, z1 in ((.03, .155, .13), (.025, .13, .09), (.05, .09, .06), (.09, .06, .03), (.13, .03, 0)): bx(a, b, *o(d), C - z0, C - z1, T)
    for h0, h1, hh in hs: v = (at - th / 2 - .002, at + th / 2 + .002); bx(h0, h0 + .018, *v, F, F + hh, T); bx(h1 - .018, h1, *v, F, F + hh, T); bx(h0, h1, *v, F + hh - .018, F + hh, T)
def globe(m, M, x, y, z, r=.125, top=None):
    """A ball of opal glass on a thin rod."""
    top = top or C; m.tube([(x, y, z + r), (x, y, top)], .0035, M['bronzed'], 6); m.lathe((x, y, top - .034), [(.008, 0), (.05, .004), (.062, .034)], M['brass'], 32); m.lathe((x, y, z), [(.001, -r)] + [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(.1, 2.8, 30)], M['opal'], 48); m.lathe((x, y, z + r * .92), [(r * .36, 0), (r * .36, .035), (.012, .05), (.001, .05)], M['brass'], 32)
def sconce(m, M, x, y, z, sg, g):
    """A half ball of glass on the wall. sg: the way along y it looks."""
    m.lathe((x, y, z), [(.055, 0), (.055, sg * .012), (.02, sg * .02), (.012, sg * .07)][::int(sg)], M['brass'], 28, 'y'); m.lathe((x, y + sg * .12, z), [(.001, -.075)] + [(.075 * math.sin(a), -.075 * math.cos(a)) for a in np.linspace(.12, 3.0, 24)], M['opal'], 40); lit(g, 'POINT', (x, y + sg * .12, z), 7, '#ffe2c2', .08, name='sconce')
def materials(M):
    M['wallk'] = pbr('wall_kitchen', 'limewash', (3, 3), src=T, nrm=.55, spec=.25, tint='#f5eee2'); M['wallh'] = pbr('wall_hall', 'limewash', (3, 3), src=T, flat='#cdbfab', nrm=.6, spec=.22); M['wallc'] = pbr('wall_child', 'limewash', (3, 3), src=T, flat='#d9d1b9', nrm=.55, spec=.22)
    M['front'] = plain('kitchen_front', '#4c5340', .36, spec=.45, bump=.06); M['zellige'] = bricks('zellige', ['#ddd3bf', '#e6ddcb', '#d3c7b0', '#ece4d5', '#d8c9ae'], '#c9bfac', L=.105, C=.105, bump=.6, rough=.22, stain=.1, joint=.003); M['tiles'] = pic('floor_tiles', 'tiles', .38); M['copper'] = plain('copper', '#a8623e', .25, 1); M['hob'] = plain('hob', '#0f0e0d', .1, coat=.5)
    for k, c in (('toyr', '#a5402c'), ('toyo', '#c98a3a'), ('toyg', '#5f6b45'), ('toyb', '#39435c'), ('toyw', '#ddd0b8')): M[k] = plain(k, c, .5, bump=.1)
    M['quilt'] = pr.weave('quilt', 'rough_linen', .4, flat='#b0694a', wrinkle=.8); M['quilt2'] = pr.weave('quilt2', 'wool_boucle', .4, flat='#7a825f', wrinkle=.3); M['towel'] = pr.weave('towel', 'terry_cloth', .25, flat='#d9cbb2', wrinkle=.2); M['towel2'] = pr.weave('towel_stripe', 'hessian_230', .3, flat='#8c5a43', wrinkle=.2); M['wool'] = pr.weave('coat_wool', 'poly_wool_herringbone', .30, flat='#5a5f55', wrinkle=.2); M['wool2'] = pr.weave('coat_linen', 'rough_linen', .32, flat='#c2ab86', wrinkle=.3); M['rugc'] = cloth('rug_child', '#d5bf94', 'boucle', 1.2, 1., .02, .3, deep=.45); M['rugb'] = cloth('rug_bed', '#c8b697', 'boucle', 1.3, 1., .02, .3, deep=.45); M['mirror'] = plain('mirror', '#d8d4cc', .03, 1)
def shell(m, M, col, S, W_, line):
    """Walls, floors, ceilings. S, W_: the south and the west side of the house, line: the lining of an outer wall, from home.shell."""
    line(W_, 6.60, 10.41, [(7.32, 10.18, 0, 2.76)], M['wallk']); wall(m, M, 'x', KY1 + .07, X0 - .1, KX1 + .1, (M['wallk'], M['wallk'])); wall(m, M, 'y', KX1 + .07, KY0, KY1, (M['wallk'], M['wallh']), [(7.26, 8.54, 2.45)])
    # the living room's north wall, seen from the kitchen and the hall
    wall(m, M, 'x', 7.02 + .07, X0, KX1, (M['wallk'], M['wallk']), [(-18.45, -17.05, 2.62)], th=.02, trims=(False, True)); wall(m, M, 'x', 7.02, HX0 - .1, HX1, (M['wallc'], M['wallh']), [(-12.85, -11.65, 2.45), (PX0, PX1, 2.45)]); wall(m, M, 'x', HY1 + .07, HX0, HX1, (M['wallh'], M['wallh']), [(-10.95, -9.95, 2.25)]); wall(m, M, 'y', HX1 + .07, 6.9, HY1 + .1, (M['wallh'], M['wallh']))
    line(S, 10.53, 13.88, [(10.875, 11.625, .43, 2.83), (12.875, 13.625, .43, 2.83)], M['wallc']); wall(m, M, 'y', CX1 + .07, Y0 - .1, 6.95, (M['wallc'], M['wallb'])); m.bxs([(CX0 - .01, Y0, F, CX0 + .02, 6.95, F + .15)], M[T_]); m.bx((X1 + .10, Y0 - .1, F), (CX0, 6.95, C), M['wallc'])
    line(S, 13.98, 20.32, [(14.32, 17.18, 0, 2.76)], M['wallb']); wall(m, M, 'x', BY1 + .07, BX0, BX1, (M['wallb'], M['wallb']), [(PX0, PX1, 2.45)]); wall(m, M, 'y', BX1 + .07, Y0 - .1, BY1 + .1, (M['wallb'], M['wallb']))
    for x, sg in ((PX0, -1), (PX1, 1)):                     # wardrobes on both sides of the way to the bedroom
        a, b = sorted((x, x + sg * .62)); m.bx((a, 5.17, F), (b, 6.93, C), M['walnut'])
        for i in range(3): y = 5.20 + i * .575; q = sorted((x - sg * .002, x - sg * .022)); m.box((q[0], y, F + .08), (q[1], y + .565, F + 2.42), M['walnut'], .004); m.tube([(x - sg * .045, y + (.05 if i % 2 else .515), z) for z in (F + 1.0, F + 1.28)], .006, M['brass'], 8)
    m.bx((X0 - .3, Y0 - .1, C), (BX1 + .3, KY1 + .2, C + .1), M['ceil'])
    # floors
    boards(col, 'parquet_hall', HX0 - .15, 6.94, HX1, HY1, seed=9); boards(col, 'parquet_child', CX0, Y0 - .06, CX1, 6.96, seed=11); boards(col, 'parquet_bed', BX0, Y0 - .06, BX1, BY1 + .06, seed=8); boards(col, 'parquet_way', PX0, BY1 + .06, PX1, 6.95, seed=13)
    m.add([(X0 - .1, KY0 - .14, F), (KX1 + .03, KY0 - .14, F), (KX1 + .03, KY1, F), (X0 - .1, KY1, F)], [(0, 1, 2, 3)], [[(x / .8, y / .8) for x, y in ((0, 0), (KX1 - X0 + .13, 0), (KX1 - X0 + .13, KY1 - KY0 + .14), (0, KY1 - KY0 + .14))]], M['tiles'])
SHELF = ('plates', 'bowls', 'white', 'glasses', 'tea', 'brass', 'books', 'plant', 'jug', 'vase')
def kitchen(m, M, W_, col):
    n_ = 0; r = np.random.default_rng(21); K = M['front']; yb = KY1                      # the back of the units
    pan = lambda a, b, d: (W_.many([(a, a + .07, d - .028, d + .028, F + .02, F + 2.76), (b - .07, b, d - .028, d + .028, F + .02, F + 2.76), (a, b, d - .028, d + .028, F + .02, F + .14), (a, b, d - .028, d + .028, F + 2.67, F + 2.76)] + [(a + (b - a) * .5 - .013, a + (b - a) * .5 + .013, d - .016, d + .016, F + .14, F + 2.67)], M['oakd']), W_.pane(a + .07, b - .07, d, F + .14, F + 2.67, M['glass'])); pan(7.33, 8.76, -.27); pan(8.74, 10.17, -.27)
    def door(x0, x1, z0, z1, y, mt='front'): m.box((x0 + .003, y - .022, z0 + .003), (x1 - .003, y, z1 - .003), M[mt], .003, 1); m.box((x0 + .055, y - .026, z0 + .055), (x1 - .055, y - .021, z1 - .055), M[mt], .003, 1) if z1 - z0 > .25 else None
    # tall units with the ovens
    x0, xs = -20.85, -18.95; m.bx((x0, yb - .62, F + .08), (xs, yb, F + 2.42), K); m.bx((x0, yb - .56, F), (xs, yb, F + .08), M['bronzed']); w = (xs - x0) / 3
    for i in range(3):
        a = x0 + i * w
        if i == 1: door(a, a + w, F + .08, F + .70, yb - .62); door(a, a + w, F + 1.92, F + 2.42, yb - .62); [(m.box((a + .02, yb - .645, F + z), (a + w - .02, yb - .62, F + z + .58), M['hob'], .004), m.tube([(a + .06, yb - .675, F + z + .50), (a + w - .06, yb - .675, F + z + .50)], .008, M['brass'], 8)) for z in (.72, 1.32)]
        else: door(a, a + w, F + .08, F + 1.42, yb - .62); door(a, a + w, F + 1.42, F + 2.42, yb - .62); m.tube([(a + (w - .06 if i == 0 else .06), yb - .665, z) for z in (F + 1.02, F + 1.34)], .007, M['brass'], 8)
    # the long counter: marble, handmade tiles behind it, a walnut shelf, a plaster hood
    a, b = xs, KX1; m.bx((a, yb - .60, F + .08), (b, yb, F + .88), K); m.bx((a, yb - .54, F), (b, yb, F + .08), M['bronzed']); m.box((a, yb - .64, F + .88), (b, yb, F + .915), M['marble'], .004); m.bx((a, yb - .012, F + .915), (b, yb, F + 1.62), M['zellige']); n = 9; w = (b - a) / n
    for i in range(n): x = a + i * w; [door(x, x + w, F + z0, F + z1, yb - .60) for z0, z1 in (((.08, .36), (.36, .62), (.62, .88)) if i in (0, 4, 7) else ((.08, .88),))]; [m.tube([(x + w / 2 - .07, yb - .645, F + z), (x + w / 2 + .07, yb - .645, F + z)], .006, M['brass'], 8) for z in ((.31, .57, .83) if i in (0, 4, 7) else (.80,))]
    hx = a + 4.5 * w; m.box((hx - .43, yb - .55, F + .915), (hx + .43, yb - .10, F + .922), M['hob'], .003); V = [(hx - .50, yb, F + 1.70), (hx + .50, yb, F + 1.70), (hx + .50, yb - .52, F + 1.70), (hx - .50, yb - .52, F + 1.70), (hx - .27, yb, C), (hx + .27, yb, C), (hx + .27, yb - .34, C), (hx - .27, yb - .34, C)]; m.add(V, [(3, 2, 6, 7), (0, 3, 7, 4), (2, 1, 5, 6), (0, 1, 2, 3)], [[(0, 0), (1, 0), (.8, 1.3), (.2, 1.3)]] * 3 + [[(0, 0), (1, 0), (1, .5), (0, .5)]], M['wallk']); m.box((hx - .53, yb - .55, F + 1.62), (hx + .53, yb, F + 1.71), M['walnutx'], .006, 2, 'x')
    for p, q in ((a, hx - .53), (hx + .53, b)):
        m.box((p, yb - .24, F + 1.62), (q, yb, F + 1.66), M['walnutx'], .005, 2, 'x'); m.bx((p + .03, yb - .20, F + 1.612), (q - .03, yb - .185, F + 1.62), M['strip']); lit('kitchen', 'AREA', ((p + q) / 2, yb - .20, F + 1.60), 11, '#ffe6cb', q - p - .1, sy=.03, name='shelf_light'); x = p + .06
        while x < q - .30:
            k = SHELF[n_ % len(SHELF)]; n_ += 1; z = F + 1.661; put_ = lambda q, dx, a_=0., s_=1.: put(q, (x + dx, yb - .125, z), a_, s_, col)
            if k == 'plates': [yd.plate(m, M, x + .10, yb - .125, z + i * .0125, .098) for i in range(7)]; x += .26
            elif k == 'jug': yd.jug(m, M, x + .06, yb - .12, z, .74); x += .23
            elif k == 'glasses': [yd.tumbler(m, M, x + .035 + i * .079 + .035 * (q % 2), yb - .085 - q * .075, z, False) for i in range(3) for q in range(2)]; x += .30
            elif k == 'bowls': [pr.bowl(m, M, x + .09, yb - .12, z + i * .021, .088, ('clayg', 'clay', 'clayg')[i]) for i in range(3)]; x += .24
            elif k == 'tea': put_(pr.thing('tea_set_01', ['tea_set_01_teapot_01', 'tea_set_01_teapot_01_lid']), .13, .5, .95); x += .29
            elif k == 'vase': put_(pr.thing('ceramic_vase_02'), .10, 1., .62); x += .22
            elif k == 'white': put_(pr.thing('ceramic_vase_04'), .09, 2.4, .72); x += .22
            elif k == 'brass': put_(pr.thing('brass_vase_04'), .06, .3, 1.15); x += .15
            elif k == 'plant': put_(pr.thing('potted_plant_04'), .10, 1.2, .85); x += .22
            else: pr.books(m, M, x, x + .24, yb - .02, z, r, 0, .235, col); x += .27
    sx = a + 1.35; m.box((sx - .30, yb - .53, F + .905), (sx + .30, yb - .14, F + .918), M['bronzed'], .004); t = np.linspace(0, np.pi, 14); m.tube([(sx, yb - .10, F + .915), (sx, yb - .10, F + 1.20)] + [(sx, yb - .10 - .10 * (1 - math.cos(q)), F + 1.20 + .10 * math.sin(q)) for q in t[1:]] + [(sx, yb - .30, F + 1.12)], .011, M['brass'], 12); m.tube([(sx + .10, yb - .10, F + .915), (sx + .10, yb - .10, F + .98), (sx + .10, yb - .17, F + 1.0)], .008, M['brass'], 8)
    kz = F + .9225; put(pr.thing('brass_pot_01'), (hx - .20, yb - .24, kz), .4, .82, col); put(pr.thing('brass_pan_01'), (hx + .22, yb - .40, kz), 2.7, .95, col); cz = F + .916
    q_ = pr.thing('wooden_cutting_board'); put(q_, (b - .92, yb - .055, cz + .225), 0, 1., col, (math.pi / 2 - .10, math.pi / 2)); put(pr.thing('wine_bottles_01', ['wine_bottles_01_bordeaux']), (b - .62, yb - .13, cz), 1., 1., col); put(pr.thing('wine_bottles_01', ['wine_bottles_01_alsace']), (b - .53, yb - .20, cz), 2., 1., col); yd.jug(m, M, b - .30, yb - .20, cz, 1.0)
    pr.turned(m, (hx + .62, yb - .16, cz), [(.0005, .004), (.055, .003), (.060, 0), (.064, .005), (.069, .07), (.066, .145), (.069, .150), (.066, .152), (.060, .145), (.062, .07), (.055, .012), (.0005, .010)], M['clayd']); sp_ = pr.thing('wooden_spoon'); [put(sp_, (hx + .62 + .022 * math.cos(a_), yb - .16 + .022 * math.sin(a_), cz + .135), a_, 1.05, col, (math.pi / 2 - .16, 0)) for a_ in (.4, 2.2, 4.0)]
    put(pr.thing('pot_enamel_01'), (a + .62, yb - .30, cz), .9, 1., col); pr.lay(M, 'towel', 'towel', (x0 + 1.5 * (xs - x0) / 3, yb - .690, F + 1.225), (0, 0, 0), (.80, .75, .74), col, .003)
    # the island: walnut, marble on it, three stools
    ix0, ix1, iy0, iy1 = -16.95, -14.55, 8.98, 9.66; m.bx((ix0 + .05, iy0 + .26, F), (ix1 - .05, iy1 - .03, F + .87), M['walnutx']); [m.bx((x - .02, iy0 + .03, F), (x + .02, iy1 - .03, F + .87), M['walnut']) for x in (ix0 + .04, ix1 - .04)]; m.box((ix0, iy0, F + .87), (ix1, iy1, F + .915), M['marble'], .005)
    for i, x in enumerate((-16.35, -15.70, -15.05)): it.stool(m, M, x, iy0 - .08 + (.0, .03, -.05)[i], M['linend'])
    z = F + .916; q = (-15.35, 9.36); pr.bowl(m, M, *q, z, .20, 'clayg'); pr.fruit(col, *q, z, r, .14, .078, ('food_pomegranate_01', 'food_apple_01', 'food_pomegranate_01', 'food_pears_asian_01', 'lemon'), 10)
    put(pr.thing('wooden_cutting_board'), (-16.36, 9.34, z), .06, 1.12, col); yd.bread(m, M, -16.42, 9.31, z + .048, .1); yd.bread(m, M, -16.28, 9.38, z + .055, -.25); yd.jug(m, M, -15.86, 9.42, z, 1.02); [yd.tumbler(m, M, x, y, z - .001) for x, y in ((-15.95, 9.16), (-15.78, 9.21))]; pr.lay(M, 'pillow_b', 'towel2', (-16.72, 9.20, z + .012), (0, 0, .3), (.46, .34, .10), col)
    fl_ = yd.flat_plants(M); pot = yd.clay_pot(M); pr.pot_plant(M, col, 'broad2', -14.84, 9.38, z, .58, 2.)
    for i, x in enumerate((-16.3, -15.2)): globe(m, M, x, 9.32, F + 1.80, .14); lit('kitchen', 'POINT', (x, 9.32, F + 1.80), 24, '#ffe2c2', .13, name='kitchen_globe')
    # the small table by the balcony door
    x, y = -22.35, 9.05; m.lathe((x, y, F + .72), [(.001, 0), (.52, 0), (.54, .012), (.54, .024), (.52, .032), (.001, .032)], M['walnut'], 72); m.lathe((x, y, F), [(.001, 0), (.26, 0), (.26, .02), (.05, .06), (.035, .30), (.05, .60), (.10, .72)], M['walnut'], 40)
    for a_ in (.5, 2.4, 4.3): bent(m, M, x + .66 * math.cos(a_), y + .66 * math.sin(a_), a_ + math.pi / 2)
    put(pot, (x, y, F + .753), 0, .7, col); put(fl_['pot'][1], (x, y, F + .753 + .19), 1., .7, col); globe(m, M, x, y, F + 1.95, .16); lit('kitchen', 'POINT', (x, y, F + 1.95), 22, '#ffe2c2', .15, name='kitchen_globe')
    pr.pot_plant(M, col, 'broad', X0 + .55, 10.40, F, 1., 1.); put(center(model('potted_plant_01')), (X0 + .5, 7.55, F), 2., 1.05, col); frame(m, M, (-15.2, KY0 + .01, F + 1.62), 1.0, .68, 'y+', 'photo2', 'walnut', .07); frame(m, M, (KX1, 9.62, F + 1.72), .62, .82, 'x-', 'photo1', 'oakd', .07); frame(m, M, (KX1, 10.28, F + 1.56), .42, .54, 'x-', 'photo3', 'oakd', .055); m.make('kitchen_', col) if False else None
def hall(m, M, col):
    r = np.random.default_rng(22)
    # a long rug, a gallery of old photographs, a bench under it, the front door, a table with a lamp at the end
    rx, ry, rl, rw = -9.9, 7.86, 5.0, .92; gx, gy = np.meshgrid(np.linspace(-.5, .5, 90), np.linspace(-.5, .5, 24), indexing='ij'); P = np.stack([rx + gx * rl, ry + gy * rw, F + .010 + .0018 * np.sin(gx * 60) * np.sin(gy * 7 + 1)], -1); m.grid(P, np.stack([gy * .62 + .5, gx * 2.4 * .7 + .5], -1), M['rug'], True)
    for s in (-1, 1): [m.tube([(rx + s * rl / 2, ry + y, F + .010), (rx + s * (rl / 2 + .08), ry + y + r.normal(0, .01), F + .003)], .0022, M['fringe'], 5) for y in np.linspace(-rw / 2 + .01, rw / 2 - .01, 60)]
    yw = HY1; G = ((-12.75, 1.92, .52, .66, 0), (-12.12, 2.02, .42, .54, 1), (-12.18, 1.42, .46, .36, 3), (-12.78, 1.30, .40, .32, 2), (-11.58, 1.70, .50, .64, 2)); [frame(m, M, (x, yw, F + z), w, h, 'y-', f'photo{k}', 'walnut' if i % 2 else 'bronzed', .055, .018) for i, (x, z, w, h, k) in enumerate(G)]
    m.box((-12.95, yw - .40, F + .42), (-11.35, yw - .03, F + .46), M['walnutx'], .01, 2, 'x'); [m.box((x, yw - .37, F), (x + .04, yw - .06, F + .42), M['walnut'], .004) for x in (-12.85, -11.49)]; pr.pillow(M, 'pillow_b', 'ochre', (-12.60, yw - .17, F + .67), 1.2, .1, .82, .6, col); pr.pillow(M, 'pillow_a', 'cushion', (-11.74, yw - .17, F + .67), 1.18, -.12, .80, .6, col, True); put(pr.thing('wicker_basket_02'), (-12.45, yw - .22, F), .4, 1.35, col); put(pr.thing('wicker_basket_01'), (-11.85, yw - .22, F), .05, 1.05, col)
    x0, x1 = -10.93, -9.97; m.box((x0, yw + .02, F + .01), (x1, yw + .065, F + 2.23), M['oakd'], .004); [m.box((x0 + .12, yw + .008, F + z0), (x1 - .12, yw + .022, F + z1), M['oakd'], .006) for z0, z1 in ((.14, .92), (1.08, 2.08))]; m.lathe((x1 - .07, yw - .02, F + 1.05), [(.001, -.03), (.024, -.022), (.028, 0), (.02, .02), (.012, .045)], M['brass'], 24, 'y'); [m.box((x - .012, yw - .02, F + 1.72), (x + .012, yw, F + 1.80), M['brass'], .003) for x in np.linspace(-9.55, -8.75, 5)]; m.box((-9.68, yw - .02, F + 1.70), (-8.62, yw, F + 1.82), M['walnutx'], .004); [m.tube([(x, yw - .02, F + 1.75), (x, yw - .09, F + 1.74), (x, yw - .10, F + 1.79)], .007, M['brass'], 8) for x in np.linspace(-9.55, -8.75, 5)]
    pr.lay(M, 'coat', 'wool', (-9.35, yw - .10, F + 1.78), (0, 0, 0), (1.25, .95, .92), col, .008); pr.lay(M, 'coat', 'wool2', (-8.95, yw - .095, F + 1.78), (0, 0, 0), (-1.1, .9, .80), col, .006); pr.lay(M, 'towel2', 'linend', (-9.15, yw - .10, F + 1.79), (0, 0, .2), (1, 1, 1.2), col, .004)
    ex = HX1; m.box((ex - .36, 7.35, F + .80), (ex - .01, 8.45, F + .835), M['walnut'], .008); [m.box((ex - .33, y, F), (ex - .05, y + .04, F + .80), M['walnut'], .004) for y in (7.40, 8.36)]; frame(m, M, (ex, 7.90, F + 1.66), 1.10, .92, 'x-', 'painting', 'walnut', 0, .03, .04, False); it.lamp_table(m, M, ex - .19, 8.20, F + .835); put(pr.thing('antique_ceramic_vase_01'), (ex - .19, 7.60, F + .835), .4, .80, col); put(pr.thing('mantel_clock_01', ['mantel_clock_01', 'mantel_clock_01_glass']), (ex - .17, 7.92, F + .835), -math.pi / 2, .9, col); pr.pot_plant(M, col, 'tree2', ex - .55, 7.02 + .42, F, .9, .4) if False else None
    [frame(m, M, (x, KY0, F + z), w, h, 'y+', f'photo{k}', 'walnut', .06, .02) for x, z, w, h, k in ((-10.95, 1.66, .72, .52, 2), (-9.95, 1.66, .56, .72, 0), (-9.12, 1.66, .56, .72, 3))]
    for x in (-11.2, -8.45): sconce(m, M, x, yw - .0, F + 2.02, -1, 'hall')
    for x in (-11.9, -8.0): globe(m, M, x, 7.88, C - .42, .12); lit('hall', 'POINT', (x, 7.88, C - .42), 16, '#ffe2c2', .12, name='hall_globe')
def child(m, M, col):
    r = np.random.default_rng(23); xw = CX0 + .02
    m.box((xw, 2.55, F + .10), (xw + .98, 4.65, F + .30), M['oakd'], .012, 2, 'y'); m.box((xw, 4.62, F), (xw + .98, 4.67, F + .92), M['oakd'], .02, 3); m.box((xw, 2.53, F), (xw + .98, 2.58, F + .52), M['oakd'], .02, 3); m.blob((xw + .49, 3.60, F + .39), (.92, 1.98, .20), M['bed'], (.14, .14), n=(70, 30)); m.blob((xw + .50, 3.28, F + .46), (1.0, 1.36, .13), M['quilt'], (.18, .22), n=(80, 30)); pr.pillow(M, 'bedpillow', 'bed', (xw + .49, 4.33, F + .58), .55, 0, .92, .70, col); pr.pillow(M, 'pillow_a', 'ochre', (xw + .24, 4.10, F + .66), 1.0, .4, .68, .7, col); m.blob((xw + .50, 2.72, F + .53), (1.0, .42, .06), M['quilt2'], (.2, .3), n=(60, 20))
    # a bear, sitting on the bed
    b = np.array((xw + .60, 4.02, F + .56)); [m.blob(tuple(b + o), s, M['ochre'], (.9, .9), n=(36, 20)) for o, s in (((0, 0, .06), (.17, .15, .20)), ((0, -.02, .22), (.14, .13, .13)), ((-.05, -.01, .285), (.05, .03, .05)), ((.05, -.01, .285), (.05, .03, .05)), ((-.07, -.11, 0), (.06, .15, .06)), ((.07, -.11, 0), (.06, .15, .06)), ((-.10, -.05, .10), (.05, .12, .05)), ((.10, -.05, .10), (.05, .12, .05)), ((0, -.085, .205), (.055, .05, .045)))]
    # desk at the windows, shelves on the east wall
    m.box((CX0 + .75, .50, F + .70), (CX1 - .55, 1.08, F + .735), M['oakd'], .008, 2, 'x'); [m.tube([(x, y, F), (x, y, F + .70)], [.013, .018], M['oakd'], 10) for x in (CX0 + .82, CX1 - .62) for y in (.56, 1.02)]; bent(m, M, -12.2, 1.42, math.pi); it.lamp_table(m, M, CX1 - .80, .72, F + .735); hm.books(m, M, CX0 + .90, CX0 + 1.25, .72, F + .736, r); [m.cyl((-12.3 + i * .03, .70 + .02 * (i % 2), F + .736), .004, .15, M[k], n=8, bev=0) for i, k in enumerate(('toyr', 'toyo', 'toyg', 'toyb'))]
    xe = CX1 - .02; y0, y1 = 3.0, 5.0; [m.box((xe - .30, y0, F + z), (xe, y1, F + z + .03), M['oakd'], .004, 1, 'y') for z in (.04, .42, .80, 1.18)]; [m.box((xe - .30, y, F), (xe, y + .03, F + 1.21), M['oakd'], .004) for y in (y0 - .03, (y0 + y1) / 2 - .015, y1)]
    for z in (.07, .45, .83): hm.books(m, M, y0 + .05 + .1 * z, y0 + .55 + .25 * z, xe - .03, F + z, r, 1, .27); hm.books(m, M, (y0 + y1) / 2 + .40 - .2 * z, y1 - .06, xe - .03, F + z, r, 1, .25)
    # wooden houses on the shelf and on the floor: the child builds too
    def house(x, y, z, s, a, k, h=1.): co, si = math.cos(a), math.sin(a); w = lambda u, v, q: (x + (u * co - v * si) * s, y + (u * si + v * co) * s, z + q * s); V = [w(*p) for p in ((-.5, -.4, 0), (.5, -.4, 0), (.5, .4, 0), (-.5, .4, 0), (-.5, -.4, h), (.5, -.4, h), (.5, .4, h), (-.5, .4, h), (0, -.4, h + .45), (0, .4, h + .45))]; m.add(V, [(0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7)], [[(0, 0)] * 5] * 2 + [[(0, 0)] * 4] * 2, M['toyw']); R = [w(*p) for p in ((-.58, -.46, h - .05), (-.58, .46, h - .05), (0, .46, h + .50), (0, -.46, h + .50), (.58, -.46, h - .05), (.58, .46, h - .05))]; m.add(R, [(3, 2, 1, 0), (4, 5, 2, 3)], [[(0, 0)] * 4] * 2, M[k]); [m.box(np.array(w(u, -.41, q)) - .07 * s, np.array(w(u, -.41, q)) + .07 * s, M['toyb'], .001, 1, rot=a) for u in (-.22, .22) for q in np.arange(.3, h, .42)]
    for x, y, s, a, k, h in ((-12.55, 5.25, .17, .3, 'toyr', 1.), (-12.25, 5.42, .15, -.2, 'toyo', 1.8), (-11.95, 5.22, .17, .15, 'toyg', 1.2), (-12.42, 4.95, .12, .8, 'toyb', .8)): house(x, y, F + .012, s, a, k, h)
    for y, s, k, h in ((3.35, .20, 'toyr', 1.), (3.66, .17, 'toyg', 1.7), (3.98, .21, 'toyo', .9), (4.55, .18, 'toyb', 1.3)): house(xe - .15, y, F + 1.21, s, math.pi / 2 * -1, k, h)
    m.lathe((-12.25, 4.55, F + .001), [(.001, .010), (1.02, .012), (1.05, .008), (1.05, 0)], M['rugc'], 96)
    # flags across the room, a moon that hangs from the ceiling
    t = np.linspace(0, 1, 60); q = np.stack([CX0 + .05 + (CX1 - CX0 - .1) * t, 3.1 + 0 * t, C - .32 - .34 * 4 * t * (1 - t)], 1); m.tube(q, .0025, M['fringe'], 4)
    for i in range(13): p = q[3 + i * 4]; d = np.array((.075, 0, 0)); m.add([p - d, p + d, p + (0, .004, -.19)], [(0, 2, 1), (0, 1, 2)], [[(0, 0)] * 3] * 2, M[('toyr', 'toyo', 'toyw', 'toyg', 'toyb')[i % 5]])
    globe(m, M, -12.25, 4.45, C - .80, .19); lit('child', 'POINT', (-12.25, 4.45, C - .80), 30, '#ffe4c6', .18, name='moon'); frame(m, M, (CX0, 3.55, F + 1.62), .62, .80, 'x+', 'photo3', 'oakd', .06); q = M3(); [hm.drape(q, [(x - .16, .55), (x + .16, .55)], F + .30, C - .22, M['sheer'], .11, .035, 0, seed=int(-x * 9)) for x in (-13.75, -12.75, -11.75, -10.95)]; q.make('curtains_child', col); m.tube([(CX0 + .05, .55, C - .21), (CX1 - .05, .55, C - .21)], .011, M['brass'], 10)
def bedroom(m, M, S, col):
    pan = lambda a, b, d: (S.many([(a, a + .07, d - .028, d + .028, F + .02, F + 2.76), (b - .07, b, d - .028, d + .028, F + .02, F + 2.76), (a, b, d - .028, d + .028, F + .02, F + .14), (a, b, d - .028, d + .028, F + 2.67, F + 2.76)] + [(a + (b - a) * .5 - .013, a + (b - a) * .5 + .013, d - .016, d + .016, F + .14, F + 2.67)], M['oakd']), S.pane(a + .07, b - .07, d, F + .14, F + 2.67, M['glass'])); pan(14.33, 15.78, -.27); pan(14.40, 15.86, -.335)
    q = M3(); hm.drape(q, [(-7.10, .60), (-6.72, .60)], F + .02, C - .27, M['drape'], .10, .055, 0, seed=8); hm.drape(q, [(-10.42, .60), (-10.02, .60)], F + .02, C - .27, M['drape'], .10, .055, 0, seed=8); q.make('curtains_bed', col); m.tube([(-10.45, .60, C - .26), (-6.5, .60, C - .26)], .014, M['brass'], 10)
    # the bed stands with its head to the west
    by = 2.95; x0 = BX0 + .02; m.box((x0 + .06, by - .92, F + .14), (x0 + 2.16, by + .92, F + .30), M['walnutx'], .02, 2, 'x'); m.box((x0, by - 1.02, F + .08), (x0 + .09, by + 1.02, F + 1.18), M['linend'], .035, 3); m.blob((x0 + 1.12, by, F + .43), (2.04, 1.80, .27), M['bed'], (.12, .14), n=(90, 40)); pr.lay(M, 'bed_blanket', 'bed', (x0 + 1.14, by, F + .565), (0, 0, 0), (1, 1, .85), col, .035); pr.lay(M, 'bed_throw', 'ochre', (x0 + 1.14, by, F + .600), (0, 0, 0), (1, 1.02, .85), col, .010); [pr.pillow(M, 'bedpillow', 'bed', (x0 + .36, by + s * .46, F + .75), 1.02, math.pi / 2, (1.02, -1.02)[s > 0], .68, col) for s in (-1, 1)]; pr.pillow(M, 'pillow_c', 'jacq', (x0 + .60, by - .30, F + .76), 1.05, math.pi / 2 + .1, .92, .66, col); pr.pillow(M, 'pillow_a', 'cushion', (x0 + .66, by + .24, F + .73), 1.0, math.pi / 2 - .15, .82, .66, col, True)
    for s in (-1, 1): y = by + s * 1.30; m.box((x0 + .02, y - .24, F + .42), (x0 + .44, y + .24, F + .46), M['walnut'], .008); m.box((x0 + .04, y - .22, F + .12), (x0 + .42, y + .22, F + .42), M['walnut'], .006); it.lamp_table(m, M, x0 + .22, y, F + .46, 26)
    frame(m, M, (BX0, by, F + 1.92), 1.15, .72, 'x+', 'photo1', 'walnut', .06, .022); rx, ry = x0 + 1.75, by; gx, gy = np.meshgrid(np.linspace(-.5, .5, 40), np.linspace(-.5, .5, 40), indexing='ij'); m.grid(np.stack([rx + gx * 1.9, ry + gy * 2.9, F + .014 + .003 * np.sin(gx * 23) * np.sin(gy * 31)], -1), np.stack([gx * 1.9, gy * 2.9], -1), M['rugb'], True)
    # a chest with a mirror, an arm chair to read in, a lamp by it
    xe = BX1; m.box((xe - .50, 2.05, F + .10), (xe - .02, 3.75, F + .82), M['walnutx'], .01, 2, 'y'); [m.box((xe - .515, 2.08 + i * .56, F + z), (xe - .50, 2.62 + i * .56, F + z + .33), M['walnut'], .005) for i in range(3) for z in (.13, .47)]; [m.lathe((xe - .52, 2.35 + i * .56, F + z), [(.014, 0), (.018, -.012), (.001, -.02)][::-1], M['brass'], 16, 'x') for i in range(3) for z in (.30, .64)]
    m.lathe((xe - .03, 2.9, F + 1.62), [(.001, 0), (.46, 0)], M['mirror'], 72, 'x'); m.tube([(xe - .03, 2.9 + .47 * math.cos(a), F + 1.62 + .47 * math.sin(a)) for a in np.linspace(0, 6.283, 72, endpoint=False)], .016, M['brass'], 10, True); put(pr.thing('ceramic_vase_02'), (xe - .26, 2.32, F + .82), .3, .95, col); b_ = pr.bound(M, col, 5); put(b_, (xe - .26, 3.32, F + .82 + b_['size'][0] / 2), 1.7, 1, col, (0, -math.pi / 2)); put(pr.thing('brass_candleholders', ['brass_candleholder_02']), (xe - .20, 2.92, F + .82), math.pi / 2, .8, col)
    put(center(model('modern_arm_chair_01')), (-5.25, 1.15, F), math.radians(35), 1, col); it.lamp_floor(m, M, -4.65, .85); pr.pot_plant(M, col, 'tree', -6.28, .98, F, .92, .4); lit('bed', 'POINT', (-7.4, 2.8, C - .35), 44, '#ffe2c2', .3, name='bed_room')
    pot = yd.clay_pot(M); fl_ = yd.flat_plants(M)
    for x, y, k, s in ((-10.15, -1.40, 1, 1.1), (-9.6, -1.42, 0, 1.), (-9.05, -1.42, 2, .95)): put(pot, (x, y, F), x * 3, s, col); put(fl_['pot'][k], (x, y, F + .27 * s), x * 2, s, col)
    s3 = [center(model('outdoor_table_chair_set_01', [f'outdoor_table_chair_set_01_{k}'])) for k in ('table', 'chair_01')]; put(s3[0], (-9.55, -.72, F), .4, .9, col); put(s3[1], (-10.05, -.55, F), 1.1, 1, col)
