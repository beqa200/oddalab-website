"""What only someone who walks through the home by himself gets to see, because the film never looks there: pictures on the walls behind the camera,
a console with a lamp, a child's drawings, lamps on the balconies, and the lamp to the light in the middle of the bedroom. build.py adds it when walk.json is rendered."""
from base import *
import land, town
from home import *
import home as hm, interior as it, props as pr, rooms as rm
def build(M):
    for n in ('painting2', 'painting3', 'draw0', 'draw1', 'draw2'): M[n] = pic(n, n, .5 if n[0] == 'p' else .9)
    for n in ('photo4', 'photo5'): M[n] = pic(n, n, .35, 1.)
    col = coll('home'); m = M3(); r = np.random.default_rng(31); W = M['walnut']
    with rm.Room('living'):
        q = rm.lamps(M, 'living'); frame(m, q, (X1, 3.35, F + 1.72), 1.60, 1.08, 'x-', 'painting2', 'walnut', 0, .03, .045, False)
        x1 = X1 - .035; m.box((x1 - .36, 2.55, F + .78), (x1, 4.15, F + .815), W, .008, 2, 'y'); m.box((x1 - .34, 2.60, F + .20), (x1 - .02, 4.10, F + .225), W, .006, 2, 'y'); [m.box((x1 - .34, y, F), (x1 - .02, y + .04, F + .78), W, .004) for y in (2.60, 4.06)]
        it.F = F; it.lamp_table(m, q, x1 - .19, 2.86, F + .815, 20); put(pr.thing('ceramic_vase_02'), (x1 - .18, 3.84, F + .815), .7, .95, col); pr.books(m, M, 3.20, 3.52, x1 - .05, F + .225, r, 1, .25, col); put(pr.thing('brass_vase_04'), (x1 - .17, 3.60, F + .815), .3, 1.1, col); put(pr.thing('wicker_basket_02'), (x1 - .18, 3.82, F + .225), .4, .62, col)
        it.lamp_floor(m, q, -23.72, 1.02)
    with rm.Room('kitchen'):
        frame(m, M, (-21.95, rm.KY1, F + 1.78), .92, 1.03, 'y-', 'painting3', 'walnut', 0, .028, .04, False); frame(m, M, (-20.55, rm.KY0 + .01, F + 1.66), 1.02, .74, 'y+', 'photo5', 'walnut', .08); frame(m, M, (-21.65, rm.KY0 + .01, F + 1.66), .74, .74, 'y+', 'photo4', 'walnut', .08)
    with rm.Room('hall'):
        frame(m, M, (-7.75, rm.HY1, F + 1.64), .66, .66, 'y-', 'photo4', 'walnut', .07, .02); frame(m, M, (-6.98, rm.HY1, F + 1.64), .66, .66, 'y-', 'photo5', 'walnut', .07, .02)
    # the child's room: its north wall reaches the corner, drawings on the walls
    m.bx((rm.CX0 - .05, 6.951, F), (rm.HX0 - .06, 7.07, C), M['wallc']); m.bx((rm.CX0, 6.92, F), (rm.HX0 - .10, 6.952, F + .15), M['trim']); [m.bx((rm.CX0, 6.95 - d, C - a), (rm.HX0 - .10, 6.952, C - b), M['trim']) for d, a, b in ((.03, .155, .13), (.025, .13, .09), (.05, .09, .06), (.09, .06, .03), (.13, .03, 0))]
    for y, z, w, h, k in ((5.35, 1.66, .46, .34, 0), (5.92, 1.56, .46, .34, 2), (5.38, 1.24, .46, .34, 1)): frame(m, M, (rm.CX0, y, F + z), w, h, 'x+', f'draw{k}', 'oakd', .0, .012, .018, False)
    for y, z, w, h, k in ((5.62, 1.60, .58, .43, 1), (6.30, 1.52, .46, .34, 0)): frame(m, M, (rm.CX1, y, F + z), w, h, 'x-', f'draw{k}', 'oakd', .0, .014, .02, False)
    with rm.Room('child'): it.lamp_table(m, rm.lamps(M, 'child'), rm.CX1 - .17, 4.80, F + 1.21, 9)
    # the bedroom: a globe where its light has always been, two pictures by the door
    with rm.Room('bed'): rm.globe(m, rm.lamps(M, 'bed'), -7.4, 2.8, C - .42, .15)
    frame(m, M, (-5.75, rm.BY1, F + 1.68), 1.06, .76, 'y-', 'photo5', 'walnut', .08, .022)
    # lamps under the ceilings of the balconies
    with rm.Room('porch'):
        q = rm.lamps(M, 'porch')
        for x in (-22.55, -19.35, -8.75): rm.globe(m, q, x, -.98, F + 2.86, .10, F + 3.20); light('POINT', (x, -.98, F + 2.86), 11, '#ffdcb4', .10, name='porch_lamp')
    m.make('home_more', col)
    # the hill where the film begins is kept bare for the camera; seen from the balconies it is a wood with glades, like the slopes beside it
    R = np.random.default_rng(77); x0, y0 = land.CAM; q = np.c_[R.uniform(x0 - 90, x0 + 90, 2600), R.uniform(y0 - 90, y0 + 90, 2600)]; bare = np.hypot(q[:, 0] - 66, q[:, 1] + 302) < 76; bare |= (q[:, 0] > 18) & (q[:, 0] < 120) & (q[:, 1] > -302) & (q[:, 1] < -226)
    q = q[bare & (land.fbm(q[:, 0], q[:, 1], .021, 4) + R.normal(0, .22, len(q)) > -.06)]; T_ = town.trees(M); K = [*T_['plane'], *T_['lime'], *T_['cypress'], *T_['pine']]; pk = R.choice(12, len(q), p=[.10, .10, .09, .15, .14, .13, .05, .05, .04, .05, .05, .05])
    scatter('glade', K, np.c_[q, land.height(q[:, 0], q[:, 1]) - .15], np.c_[R.normal(0, .03, (len(q), 2)), R.uniform(0, 6.28, len(q))], R.uniform(.4, .95, len(q)), pk, col); print('trees on the hill', len(q))
