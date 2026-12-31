"""The apartment that is visited: living room behind the round corner, dining, kitchen, bedroom, and its terrace."""
import math, random, numpy as np
from lib import *
from plan import *
from building import curtain, rooms, obox
Z = ZA; F = Z + .012; C = Z + CEIL; WB = -9.65          # floor, ceiling, the bedroom's far wall

def rr(x0, z0, x1, z1, r, n=14):
    """A rounded rectangle, in the plane of a wall."""
    P = []
    for cx, cz, a in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)): P += [(cx + r * math.cos(math.radians(a + t)), cz + r * math.sin(math.radians(a + t))) for t in np.linspace(0, 90, n)]
    return np.array(P)
def portal(m, M, x0, x1, z0, z1, y, mat, steps=7, dep=.055, wid=.085):
    """Seven frames, one inside the other, cut into the stone: the doorway of the OddaLab mark."""
    prev = rr(x0, z0, x1, z1, .9)
    for i in range(1, steps + 1):
        cur = rr(x0 + wid * i, z0 + wid * i, x1 - wid * i, z1 - wid * i, max(.9 - wid * i * .75, .2)); ya, yb = y + dep * (i - 1), y + dep * i; k = len(cur)
        A0 = np.c_[prev[:, 0], np.full(k, ya), prev[:, 1]]; B0 = np.c_[cur[:, 0], np.full(k, ya), cur[:, 1]]; B1 = np.c_[cur[:, 0], np.full(k, yb), cur[:, 1]]; uv = lambda P: np.r_[P, P[:1]][:, [0, 2]]
        m.grid(np.stack([A0, B0], 1), np.stack([uv(A0), uv(B0)], 1), mat, False, closed_u=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[B0, B0[:1]], axis=0), axis=1))]
        m.grid(np.stack([B0, B1], 1), np.stack([np.c_[L, L * 0], np.c_[L, L * 0 + dep]], 1), mat, True, closed_u=True); prev = cur
    m.add(np.c_[prev[:, 0], np.full(len(prev), y + dep * steps), prev[:, 1]], [list(range(len(prev)))], [[tuple(p) for p in prev]], mat); return prev
def wall_with_hole(m, x0, x1, z0, z1, y, hole, mat):
    """A flat wall facing the room, with a shaped opening."""
    h = hole; k = len(h); c = h.mean(0); a = np.arctan2(h[:, 1] - c[1], h[:, 0] - c[0]); d = np.stack([np.cos(a), np.sin(a)], 1); t = np.minimum(np.where(d[:, 0] > 0, (x1 - c[0]) / np.where(np.abs(d[:, 0]) < 1e-9, 1e-9, d[:, 0]), (x0 - c[0]) / np.where(np.abs(d[:, 0]) < 1e-9, -1e-9, d[:, 0])), np.where(d[:, 1] > 0, (z1 - c[1]) / np.where(np.abs(d[:, 1]) < 1e-9, 1e-9, d[:, 1]), (z0 - c[1]) / np.where(np.abs(d[:, 1]) < 1e-9, -1e-9, d[:, 1])))
    o = c + d * t[:, None]
    for q in ((x1, z0), (x1, z1), (x0, z1), (x0, z0)): i = np.argmin(np.hypot(*(o - q).T)); o[i] = q
    A0 = np.c_[o[:, 0], np.full(k, y), o[:, 1]]; B0 = np.c_[h[:, 0], np.full(k, y), h[:, 1]]; uv = lambda P: np.r_[P, P[:1]][:, [0, 2]]; m.grid(np.stack([A0, B0], 1), np.stack([uv(A0), uv(B0)], 1), mat, False, closed_u=True)

def pillow(m, c, s, mat, rot=0, tilt=1.15):
    def f(x, y, z): k = (1 - np.abs(2 * x / s) ** 2.6) * (1 - np.abs(2 * y / s) ** 2.6); return x * (1 - .07 * (1 - np.abs(2 * y / s) ** 2)), y * (1 - .07 * (1 - np.abs(2 * x / s) ** 2)), np.sign(z) * np.clip(k, 0, 1) ** .55 * .085 * (s / .5)
    m.blob(c, (s, s, .16), mat, (.22, .8), rot, tilt, (72, 24), f=f)
def paper_mat():
    """Lantern paper: brighter where it faces us, a thin rib every few centimetres."""
    s = N('paper'); lw = s.n('LayerWeight', {'Blend': .5}).outputs[1]; v = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}).outputs[1]; rib = s.math('POWER', s.math('ABSOLUTE', s.math('SINE', s.math('MULTIPLY', v, 88))), .35)
    k = s.math('MULTIPLY', s.math('SUBTRACT', 1, s.math('MULTIPLY', lw, .62)), s.math('MULTIPLY_ADD', rib, .28, .72)); c = s.mix(lw, lin('#ffe9cf'), lin('#f2c795')); e = s.n('Emission', {'Color': s.mix(1, c, s.n('CombineColor', {0: k, 1: k, 2: k}).outputs[0], 'MULTIPLY'), 'Strength': .95}).outputs[0]
    m = s.done(s.n('AddShader', {0: e, 1: s.n('BsdfDiffuse', {0: lin('#8f8574')}).outputs[0]}).outputs[0]); m['lamp'] = .95; m.cycles.emission_sampling = 'NONE'; return m
def lantern(m, M, x, y, z, r, k=.8, top=C, p=38):
    """A paper lantern with fine ribs."""
    t = np.linspace(.12, np.pi - .12, 64); m.lathe((x, y, z), [(r * math.sin(a) * (1 + .012 * math.cos(a * 34)), -r * k * math.cos(a)) for a in t], M['paper'], 64); m.cyl((x, y, z + r * k * .98), .003, top - z - r * k * .98, M['bronzed'], n=6, bev=0); m.cyl((x, y, top - .02), .05, .02, M['bronze'], n=24)
    light('POINT', (x, y, z), p, '#ffe3c6', r * .55, name='lantern')
def chair(m, M, x, y, rot, cloth_):
    """A dining chair: round seat, a back that wraps around it, four thin legs."""
    co, si = math.cos(rot), math.sin(rot); w = lambda a, b: (x + a * co - b * si, y + a * si + b * co); m.blob((x, y, F + .46), (.50, .50, .10), cloth_, (.75, .42)); m.arcblob((x, y), .245, rot - 2.45, rot - .69, .055, .30, F + .50, cloth_, .5, .10, lean=.12, n=(60, 24))
    for a, b in ((.17, .17), (-.17, .17), (.17, -.17), (-.17, -.17)): p, q = w(a, b), w(a * 1.28, b * 1.28); m.tube([(*q, F), (*p, F + .43)], [.010, .014], M['walnut'], 10)
def stool(m, M, x, y, cloth_):
    m.blob((x, y, F + .69), (.42, .42, .09), cloth_, (.8, .42)); m.arcblob((x, y), .20, math.radians(-160), math.radians(-20), .045, .17, F + .73, cloth_, .5, .08, n=(50, 20))
    for a in (45, 135, 225, 315): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m.tube([(x + .23 * c, y + .23 * s, F), (x + .14 * c, y + .14 * s, F + .66)], .0095, M['bronze'], 8)
    m.tube([(x + .2 * math.cos(a), y + .2 * math.sin(a), F + .24) for a in np.linspace(0, 6.283, 32, endpoint=False)], .007, M['bronze'], 8, True)
def lamp_floor(m, M, x, y):
    m.cyl((x, y, F), .15, .02, M['bronze'], n=40); m.cyl((x, y, F + .02), .009, 1.42, M['bronze'], n=12); m.lathe((x, y, F + 1.32), [(.20, 0), (.145, .26)], M['shade'], 48); m.lathe((x, y, F + 1.40), [(.001, 0), (.045, .03), (.05, .07), (.001, .12)], M['bulb'], 20); light('POINT', (x, y, F + 1.46), 26, '#ffdfbe', .06, name='floor_lamp')
def lamp_table(m, M, x, y, z, p=14):
    m.lathe((x, y, z), [(.001, 0), (.07, .003), (.085, .05), (.075, .12), (.03, .18), (.02, .22), (.001, .22)], M['ceramic'], 40); m.lathe((x, y, z + .22), [(.16, 0), (.12, .19)], M['shade'], 48); m.lathe((x, y, z + .25), [(.001, 0), (.04, .03), (.04, .07), (.001, .1)], M['bulb'], 20); light('POINT', (x, y, z + .31), p, '#ffdcb8', .05, name='table_lamp')

def build(M):
    col = coll('interior'); rnd = random.Random(2); M['paper'] = paper_mat(); M['ceramic'] = plain('ceramic', '#d9cdbb', .55, bump=.25); M['ceramicd'] = plain('ceramic_dark', '#4c4037', .6, bump=.4); M['black'] = plain('black_glass', '#0d0c0b', .08, spec=.6); M['steel'] = plain('steel', '#9a9286', .28, 1)
    s = N('shade'); M['shade'] = s.done(s.n('AddShader', {0: s.n('BsdfTranslucent', {0: lin('#e9dcc6')}).outputs[0], 1: s.n('BsdfDiffuse', {0: lin('#8d8474')}).outputs[0]}).outputs[0]); M['leather'] = pbr('leather', 'brown_leather', (.9, .9), tint='#d8b08a', val=1.3, sat=.85, nrm=.8)
    M['travi'] = pbr('travertine_in', 'travertine_fine', (2.4, 2.4), src=T, nrm=.5, spec=.5, rmul=.8); M['oakslat'] = pbr('oak_slat', 'oak_veneer_01', (1.1, 1.1), sat=.80, val=.86, rmul=.95, nrm=.5)
    M['rugm'] = cloth('rug', '#d9ccb6', 'boucle', 1.5, 1., .02, .3, deep=.45); M['rugm2'] = cloth('rug_bed', '#cdbfaa', 'boucle', 1.3, 1., .02, .3, deep=.45); M['lime2'] = plain('wardrobe', '#d8ccb9', .62, spec=.3)
    s = N('art1'); M['art1'] = s.done(s.n('BsdfPrincipled', {'Base Color': s.tex(T + '/art1.jpg', s.n('TexCoord').outputs['UV']).outputs[0], 'Roughness': .8}).outputs[0])
    s = N('art2'); M['art2'] = s.done(s.n('BsdfPrincipled', {'Base Color': s.tex(T + '/art2.jpg', s.n('TexCoord').outputs['UV']).outputs[0], 'Roughness': .8}).outputs[0])
    m = Mesh(); P, n, s_ = rrect(inset=.12, step=.3); m.poly(P, F, M['floor']); m.poly(P, C, M['white'], up=False); m.poly(P, C + .3, M['white'], up=False)
    # ---- shell: the back wall, the wall between the rooms with its opening, skirting ----
    fx0, fx1 = 8.2, 13.4; hole = rr(9.35, F + .30, 12.25, F + 2.72, .9); wall_with_hole(m, fx0, fx1, Z, C, .10, hole, M['travi']); prev = portal(m, M, 9.35, 12.25, F + .30, F + 2.72, .10, M['travi']); m.box((fx0, .10, Z), (fx0 + .001, .6, C), M['travi'], 0); m.box((fx1 - .001, .10, Z), (fx1, .6, C), M['travi'], 0)
    m.box((fx1, .5, Z), (17, .7, C), M['lime'], 0); m.box((6.05, .5, Z), (fx0, .7, C), M['lime'], 0); m.box((WB, .5, Z), (-1.35, .7, C), M['lime'], 0); m.box((-1.35, .56, Z), (6.05, .7, C), M['lime'], 0)
    oy0, oy1, oh = -5.45, -3.95, Z + 2.72; xw0, xw1 = -1.62, -1.38
    for y0, y1, z0, z1 in ((-8.3, oy0, Z, C), (oy1, .5, Z, C), (oy0, oy1, oh, C)): m.box((xw0, y0, z0), (xw1, y1, z1), M['lime'], 0)
    for y0, y1, z0, z1 in ((oy0 - .002, oy0 + .035, Z, oh), (oy1 - .035, oy1 + .002, Z, oh), (oy0, oy1, oh - .035, oh + .002)): m.box((xw0 - .015, y0, z0), (xw1 + .015, y1, z1), M['walnut'], .003, grain='z' if z0 == Z else 'y')
    m.box((WB - .2, -8.3, Z), (WB, .7, C), M['lime'], 0); m.box((14.6, .46, Z), (15.7, .5, Z + 2.5), M['walnut'], .004); m.cyl((14.72, .45, Z + 1.0), .010, .32, M['brass'], n=12)
    for a, b in (((6.05, .485), (fx0, .5)), ((fx1, .485), (14.5, .5))): m.box((*a, F), (*b, F + .07), M['white'], .002)
    ax_, ya, yb, za, zb = xw1, -2.95, -1.25, F + 1.02, F + 2.244; m.add([(ax_ + .03, ya, za), (ax_ + .03, yb, za), (ax_ + .03, yb, zb), (ax_ + .03, ya, zb)], [(0, 1, 2, 3)], [((0, 0), (1, 0), (1, 1), (0, 1))], M['art2']); [m.box(a, b, M['walnut'], .003) for a, b in (((ax_, ya - .03, za - .03), (ax_ + .045, yb + .03, za)), ((ax_, ya - .03, zb), (ax_ + .045, yb + .03, zb + .03)), ((ax_, ya - .03, za), (ax_ + .045, ya, zb)), ((ax_, yb, za), (ax_ + .045, yb + .03, zb)))]
    # ---- ceiling: small lamps, an oak field over the kitchen, a line of light along the window wall ----
    for x, y in [(x, y) for x in (-8.3, -6.2, -4.1) for y in (-6.9, -1.0)] + [(x, y) for x in (8, 10.2, 12.4, 14.6) for y in (-7.0, -.75)] + [(0, -7.6), (5.4, -7.6)]: m.cyl((x, y, C - .012), .042, .014, M['bronzed'], n=24, bev=0); m.cyl((x, y, C - .0135), .026, .002, M['dl'], n=16, bev=0); light('SPOT', (x, y, C - .03), 20, '#ffe6cc', .03, name='down').data.spot_size = 1.35
    for y in np.arange(-4.0, .52, .092): m.box((-1.36, y, C - .085), (6.0, y + .040, C - .012), M['oakslat'], .003, 1, 'x')
    m.box((-1.36, -4.06, C - .10), (6.05, -4.02, C), M['oakslat'], .003, 1, 'x'); m.box((6.0, -4.06, C - .10), (6.04, .5, C), M['oakslat'], .003, 1, 'y')
    # ---- living room ----
    rug = lambda x0, y0, x1, y1, mat, r=.03: m.box((x0, y0, F), (x1, y1, F + .022), mat, .01, 2)
    rug(8.1, -6.9, 14.4, -2.2, M['rugm']); c0 = (11.1, -5.1); R0 = 2.35
    for a0, a1 in ((38, 77), (78.2, 117), (118.2, 157)): m.arcblob(c0, R0, math.radians(a0), math.radians(a1), 1.02, .27, F + .19, M['boucle'], .42, .10)
    m.arcblob(c0, R0 + .03, math.radians(35), math.radians(160), .98, .15, F + .05, M['boucle'], .3, .2); m.arcblob(c0, R0 + .47, math.radians(33), math.radians(162), .27, .66, F + .12, M['boucle'], .45, .22, tuft=.20, lean=.10, n=(420, 36))
    for a, r, s, mt, rt in ((52, 2.52, .52, 'olive', -.2), (64, 2.50, .46, 'linen', .15), (128, 2.52, .50, 'rust', .25), (143, 2.50, .46, 'ivory', -.1)): t = math.radians(a); pillow(m, (c0[0] + r * math.cos(t), c0[1] + r * math.sin(t), F + .66), s, M[mt], t - math.pi / 2 + rt * .5)
    m.cyl((10.9, -5.0, F + .022), .62, .31, M['travi'], bev=.03, n=72); m.cyl((11.75, -5.45, F + .022), .36, .42, M['travi'], bev=.03, n=56); m.lathe((10.75, -4.9, F + .335), [(.001, .0), (.13, .005), (.20, .05), (.215, .075), (.20, .072), (.12, .02), (.001, .018)], M['ceramicd'], 48)
    for i, (w, d, h, mt) in enumerate(((.30, .22, .032, 'linen'), (.27, .20, .026, 'rust'), (.22, .17, .022, 'ivory'))): m.box((11.05 - w / 2, -5.2 - d / 2, F + .335 + [0, .033, .06][i]), (11.05 + w / 2, -5.2 + d / 2, F + .335 + [0, .033, .06][i] + h), M[mt], .003, rot=.3 + .15 * i)
    lamp_floor(m, M, 8.35, -2.0); m.cyl((13.75, -4.05, F), .19, .48, M['walnut'], bev=.02, n=48); lamp_table(m, M, 13.75, -4.05, F + .48)
    m.box((fx0 + .15, -.32, F + .22), (fx1 - .15, .10, F + .30), M['walnut'], .008, grain='x'); m.box((fx0 + .6, -.25, F), (fx0 + 1.0, .05, F + .22), M['travi'], .01); m.box((fx1 - 1.0, -.25, F), (fx1 - .6, .05, F + .22), M['travi'], .01)
    light('AREA', (10.8, .20, F + 2.02), 5, '#ffdfbe', 1.1, (math.radians(-28), 0, 0), .05, 'niche'); light('AREA', (10.8, -.6, C - .06), 55, '#ffe6cc', 3.6, (math.radians(-22), 0, 0), .06, 'wash')
    for x0, mt, w in ((6.25, 'moss_art', 1.25),): m.add([(6.55, .455, F + .95), (7.75, .455, F + .95), (7.75, .455, F + 2.45), (6.55, .455, F + 2.45)], [(0, 1, 2, 3)], [((0, 0), (1, 0), (1, 1), (0, 1))], M['art1']); fr = M['walnut']; [m.box(a, b, fr, .003) for a, b in (((6.52, .45, F + .92), (7.78, .50, F + .95)), ((6.52, .45, F + 2.45), (7.78, .50, F + 2.48)), ((6.52, .45, F + .92), (6.55, .50, F + 2.48)), ((7.75, .45, F + .92), (7.78, .50, F + 2.48)))]
    for y in np.arange(-1.55, .45, .105): m.box((6.0, y, F), (6.085, y + .035, C - .1), M['oakslat'], .003, 1)
    # ---- kitchen: a walnut wall with a stone niche, an island cut from one stone ----
    y0 = -.10; g = .0035
    def door(x0, x1, z0, z1, mt=None): m.box((x0 + g, y0 - .02, z0 + g), (x1 - g, y0 + .004, z1 - g), mt or M['walnut'], .002, grain='z')
    m.box((-1.35, y0, F), (.55, .56, C - .1), M['bronzed'], 0); m.box((4.15, y0, F), (5.95, .56, C - .1), M['bronzed'], 0); m.box((.55, y0, F), (4.15, .56, F + .88), M['bronzed'], 0); m.box((.55, y0 + .22, F + 1.62), (4.15, .56, C - .1), M['bronzed'], 0)
    for x0, x1 in ((-1.35, -.72), (-.72, -.08), (-.08, .55), (4.80, 5.38), (5.38, 5.95)): door(x0, x1, F + .08, F + 2.28); door(x0, x1, F + 2.28, C - .11)
    door(4.15, 4.80, F + .08, F + .74); door(4.15, 4.80, F + 2.0, C - .11); m.box((4.16, y0 - .022, F + .745), (4.79, y0, F + 1.34), M['black'], .003); m.box((4.16, y0 - .022, F + 1.35), (4.79, y0, F + 1.995), M['black'], .003); m.box((4.24, y0 - .055, F + 1.25), (4.71, y0 - .043, F + 1.262), M['brass'], .002); m.box((4.24, y0 - .055, F + 1.90), (4.71, y0 - .043, F + 1.912), M['brass'], .002)
    for i in range(6): door(.55 + .6 * i, 1.15 + .6 * i, F + .08, F + .855)
    for i in range(6): m.box((.55 + .6 * i + g, y0 + .20, F + 1.625), (1.15 + .6 * i - g, y0 + .224, C - .11), M['walnut'], .002)
    m.box((.55, y0 - .03, F + .88), (4.15, .56, F + .92), M['travi'], .003, grain='y'); m.box((.55, .52, F + .92), (4.15, .56, F + 1.62), M['travi'], 0, grain='x'); m.box((.6, .30, F + 1.612), (4.1, .32, F + 1.619), M['strip'], 0); light('AREA', (2.35, .30, F + 1.60), 34, '#ffe0c0', 3.4, None, .04, 'niche_line')
    for x, r, h, mt in ((.85, .055, .20, 'ceramic'), (1.0, .045, .14, 'ceramicd'), (3.75, .06, .24, 'ceramic')): m.lathe((x, .33, F + .92), [(.001, 0), (r * .8, .0), (r, h * .35), (r * .8, h * .75), (r * .45, h * .9), (r * .5, h), (r * .4, h), (.001, h * .5)], M[mt], 36)
    m.box((3.1, .44, F + .93), (3.42, .465, F + 1.36), M['oakslat'], .01); ix0, ix1, iy0, iy1 = .5, 3.7, -3.02, -1.98; m.box((ix0, iy0, F), (ix1, iy1, F + .92), M['travi'], .006, grain='y'); m.box((ix0 + .06, iy0 - .001, F + .0), (ix1 - .06, iy0 + .02, F + .06), M['bronzed'], 0)
    m.box((ix0 + .35, -2.62, F + .9195), (ix0 + .95, -2.22, F + .9215), M['black'], 0); m.tube([(1.15, -2.12, F + .92), (1.15, -2.12, F + 1.20), (1.15, -2.16, F + 1.265), (1.15, -2.25, F + 1.285), (1.15, -2.33, F + 1.27), (1.15, -2.355, F + 1.22)], .012, M['brass'], 12); m.box((2.25, -2.75, F + .9195), (3.05, -2.25, F + .9225), M['black'], 0)
    for x in (.95, 1.75, 2.55): stool(m, M, x + .35, -3.42, M['leather'])
    m.tube([(1.0, -2.5, F + 1.98), (3.2, -2.5, F + 1.98)], .017, M['brass'], 16); m.box((1.04, -2.507, F + 1.957), (3.16, -2.493, F + 1.9645), M['strip'], 0); [m.cyl((x, -2.5, F + 1.99), .0022, C - .1 - F - 1.99, M['bronzed'], n=6, bev=0) for x in (1.3, 2.9)]; light('AREA', (2.1, -2.5, F + 1.95), 30, '#ffe0c0', 2.1, None, .03, 'island_line')
    # ---- dining ----
    tx, ty = 2.35, -6.62; t = np.linspace(0, 2 * np.pi, 96, endpoint=False); p = lambda v, e: np.sign(v) * np.abs(v) ** e; O = np.stack([tx + 1.35 * p(np.cos(t), .72), ty + .56 * p(np.sin(t), .72)], 1); d = np.roll(O, -1, 0) - np.roll(O, 1, 0); d /= np.linalg.norm(d, axis=1, keepdims=True); on = np.stack([d[:, 1], -d[:, 0]], 1); m.sweep(O, on, [(-.10, -.045), (-.012, -.012), (0, -.004), (0, .004), (-.004, .008)], M['walnut'], z=F + .735); m.poly(O - on * .004, F + .743, M['walnut']); m.poly(O - on * .1, F + .69, M['walnut'], up=False)
    for x in (tx - .72, tx + .72): m.lathe((x, ty, F), [(.24, 0), (.24, .02), (.10, .30), (.10, .42), (.22, .69)], M['travi'], 56)
    for x, y, r in ((tx - .8, ty + .78, math.pi), (tx, ty + .80, math.pi), (tx + .8, ty + .78, math.pi), (tx - .8, ty - .78, 0), (tx, ty - .80, 0), (tx + .8, ty - .78, 0)): chair(m, M, x + rnd.uniform(-.03, .03), y, r + rnd.uniform(-.09, .09), M['mocha'])
    lantern(m, M, tx - .62, ty, F + 1.95, .30, .72, p=26); lantern(m, M, tx + .28, ty + .05, F + 2.12, .42, .66, p=34); lantern(m, M, tx + 1.02, ty - .05, F + 1.82, .22, .9, p=16)
    m.lathe((tx + .05, ty, F + .744), [(.001, 0), (.075, .004), (.115, .09), (.10, .19), (.045, .25), (.05, .29), (.038, .288), (.035, .24), (.001, .2)], M['ceramic'], 48)
    # ---- bedroom ----
    bx, by = WB + .16, -3.6; m.box((WB, -7.6, F), (WB + .05, .45, F + 1.42), M['walnut'], .002)
    for y in np.arange(-7.6, .44, .062): m.box((WB + .045, y, F), (WB + .072, y + .034, F + 1.42), M['oakslat'], .004, 1)
    m.box((WB, -7.62, F + 1.42), (WB + .11, .46, F + 1.45), M['walnut'], .003, grain='y'); light('AREA', (WB + .07, -3.6, F + 1.47), 15, '#ffdcb8', .05, (math.pi, 0, 0), 7.4, 'head_line'); m.box((WB + .03, -7.4, F + 1.451), (WB + .05, .3, F + 1.455), M['strip'], 0)
    m.box((bx - .05, by - 1.02, F + .06), (bx + 2.12, by + 1.02, F + .30), M['mocha'], .05, 3)
    for k in (-1, 1): m.blob((bx + .02, by + k * .53, F + .72), (.17, 1.04, .72), M['mocha'], (.35, .35))
    m.blob((bx + 1.06, by, F + .42), (2.08, 1.96, .28), M['ivory'], (.14, .3), n=(96, 24)); wr = np.random.default_rng(4); ks = [(wr.uniform(-6, 6), wr.uniform(-9, 9), wr.uniform(0, 6.3), wr.uniform(.3, 1)) for _ in range(16)]
    nu, nv = 150, 170; U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij'); W = 1.36; yy = V * W; over = np.maximum(np.abs(yy) - 1.0, 0); xx = bx + .62 + 1.55 * U; fold = sum(a * np.sin(p_ * U * 1.5 + q_ * V + r_) for p_, q_, r_, a in ks) / 6
    zz = F + .60 + .020 * fold + .035 * np.sin(np.pi * np.clip(U, 0, 1)) - .10 * np.clip((U - .93) / .07, 0, 1) ** 2; Yc = by + np.sign(yy) * np.minimum(np.abs(yy), 1.0 + .035 * np.sin(np.minimum(over / .05, 1.57)) + .012 * np.sin(U * 40 + 3 * np.sin(U * 9)) * np.clip(over / .2, 0, 1)); zz = zz - np.maximum(over - .02, 0) * .98 - .012 * np.clip(over / .02, 0, 1); m.grid(np.stack([xx, Yc, zz], -1)[:, ::1], np.stack([U * 1.6, V], -1), M['linen'], True)
    for k in (-1, 1): m.blob((bx + .34, by + k * .48, F + .66), (.46, .78, .20), M['ivory'], (.5, .72), 0, 0, dent=.2); pillow(m, (bx + .42, by + k * .44, F + .83), .56, M['ivory'], math.pi / 2, 1.1)
    pillow(m, (bx + .62, by - .26, F + .78), .46, M['olive'], math.pi / 2 + .1, 1.0); pillow(m, (bx + .64, by + .30, F + .77), .42, M['rust'], math.pi / 2 - .12, 1.0)
    xs = np.linspace(bx + 1.42, bx + 2.02, 40); U, V = np.meshgrid(xs, np.linspace(-1.12, 1.12, 120), indexing='ij'); ov = np.maximum(np.abs(V) - 1.03, 0); m.grid(np.stack([U + .03 * np.sin(V * 5), by + np.sign(V) * np.minimum(np.abs(V), 1.055), F + .665 + .012 * np.sin(U * 60 + V * 3) - ov * 3.2], -1), np.stack([U, V], -1), M['rust'], True)
    for k in (-1, 1): m.cyl((WB + .42, by + k * 1.46, F), .24, .46, M['travi'], bev=.02, n=56); lamp_table(m, M, WB + .42, by + k * 1.46, F + .46)
    m.box((WB + 2.62, by - .75, F + .20), (WB + 3.08, by + .75, F + .45), M['boucle'], .08, 4); [m.box((WB + 2.70, by + y - .03, F), (WB + 3.0, by + y + .03, F + .22), M['walnut'], .004) for y in (-.6, .6)]; m.box((WB + .9, -6.1, F), (WB + 4.6, -1.1, F + .022), M['rugm2'], .01)
    for i in range(9): x0 = WB + .12 + i * .74; m.box((x0 + .002, -.14, F + .06), (x0 + .738, -.115, C - .06), M['lime2'], .002); m.box((x0 + (.69 if i % 2 == 0 else .03), -.165, F + .85), (x0 + (.71 if i % 2 == 0 else .05), -.14, F + 1.65), M['bronze'], .003)
    m.box((WB, -.115, F), (WB + 6.8, .5, C), M['white'], 0); lamp_floor(m, M, -8.85, -7.55)
    # ---- terrace ----
    for x, y, r in ((12.6, -10.05, .35), (14.35, -9.0, .75), (-9.0, -10.1, -.1)):
        co, si = math.cos(r), math.sin(r); w = lambda a, b, z: (x + a * co - b * si, y + a * si + b * co, z); m.blob(w(0, 0, Z + .36), (.74, .76, .17), M['ivory'], (.25, .4), r); m.blob(w(0, .33, Z + .62), (.72, .17, .50), M['ivory'], (.3, .4), r, -.22)
        for a in (-.42, .42): m.tube([w(a, -.40, Z), w(a, -.38, Z + .56), w(a, .42, Z + .56), w(a, .50, Z)], .02, M['oakslat'], 10)
        m.box((x - .42, y - .38, Z + .22), (x + .42, y + .42, Z + .265), M['oakslat'], .006, rot=r)
    m.cyl((13.5, -10.0, Z), .26, .40, M['travi'], bev=.02, n=48)
    m.make('apartment', col)
    # ---- cloth at the windows, the doors that slid aside ----
    cu = Mesh(); P, n, s_ = rrect(inset=.30, step=.05); near = lambda x0, x1: P[(P[:, 1] < -2) & (P[:, 0] > x0) & (P[:, 0] < x1) & (n[:, 1] < -.05)]
    for x0, x1, mt in ((5.2, 6.3, 'drape'), (10.75, 11.35, 'sheer'), (-1.2, -.35, 'drape'), (-2.75, -1.75, 'drape'), (-9.4, -8.2, 'drape'), (-8.2, -7.0, 'sheer')): curtain(cu, near(x0, x1), F + .01, CEIL - .03, M[mt], .06, .13)
    side = P[(P[:, 0] > 16) & (P[:, 1] > -1.6) & (P[:, 1] < .4)]; curtain(cu, side, F + .01, CEIL - .03, M['drape'], .06, .13); cu.make('curtains', col); g_ = Mesh(); fr = Mesh()
    for x0, x1 in ((4.75, 6.65), (-8.65, -6.75)):
        g_.add([(x0, -8.40, F + .06), (x1, -8.40, F + .06), (x1, -8.40, C - .1), (x0, -8.40, C - .1)], [(0, 1, 2, 3)], [((0, 0), (1, 0), (1, 1), (0, 1))], M['glass'])
        for a, b in (((x0, F), (x0 + .05, C - .05)), ((x1 - .05, F), (x1, C - .05)), ((x0, F), (x1, F + .06)), ((x0, C - .1), (x1, C - .05))): fr.box((a[0], -8.43, a[1]), (b[0], -8.37, b[1]), M['bronzed'], .003)
    g_.make('slid_glass', col)['glass'] = 1; fr.make('slid_frame', col)
    # ---- downloaded furniture, books, plants ----
    one = lambda a, nn=None: center(model(a, nn)); ch = one('mid_century_lounge_chair'); put(ch, (12.9, -7.55, F + .02), math.radians(207), 1, col); put(ch, (14.55, -5.9, F + .02), math.radians(262), 1, col); ac = one('modern_arm_chair_01'); put(ac, (-8.0, -7.05, F), math.radians(35), 1, col)
    leaf = one('searsia_lucida', ['searsia_lucida_g_LOD0']); put(leaf, (tx + .05, ty, F + .95), .6, .85, col); put(leaf, (tx + .04, ty + .01, F + .95), 2.8, .7, col, (.25, .1)); put(leaf, (10.8, .36, F + .84), 1.2, 1.15, col); put(one('ceramic_vase_01'), (10.8, .36, F + .60), .5, 1.05, col)
    pot = Mesh(); [pot.lathe((x, y, F), [(.001, 0), (r * .78, 0), (r, h * .55), (r * .94, h), (r * .84, h), (r * .82, h * .86), (.001, h * .86)], M['ceramicd' if k else 'travi'], 56) for x, y, r, h, k in ((15.5, -3.2, .30, .52, 0), (-3.1, -7.55, .24, .42, 1), (7.0, -.95, .22, .38, 1))]; pot.make('pots', col)
    olive = one('island_tree_02', ['island_tree_02_LOD0']); put(olive, (15.5, -3.2, F + .43), 1.0, .62, col); pac = one('pachira_aquatica_01', ['pachira_aquatica_01_leaves_c', 'pachira_aquatica_01_bark_c']); k = pac['size'][2]; put(pac, (-3.1, -7.55, F + .35), .4, 1.5 / k, col); pb = one('pachira_aquatica_01', ['pachira_aquatica_01_leaves_d', 'pachira_aquatica_01_bark_d']); put(pb, (7.0, -.95, F + .31), 2, 1.7 / pb['size'][2], col)
    bowl = one('wooden_bowl_01'); put(bowl, (3.05, -2.78 + .35, F + .922), .3, 1.1, col); lem = one('lemon'); [put(lem, (3.05 + a, -2.43 + b, F + .955 + c_), r, 1, col, (1.3, r)) for a, b, c_, r in ((.04, .02, 0, 0), (-.05, .03, 0, 1.2), (.0, -.05, 0, 2.2), (.0, .0, .05, 3))]; put(one('wooden_cutting_board'), (1.9, -2.32, F + .922), .15, 1, col)
    bk = [o.name for o in model('book_encyclopedia_set_01').objects if 'book' in o.name and 'stash' not in o.name.lower()]
    rooms(M, Z, col, 11, x0=-15.4, x1=WB - .25, shell=False)
