"""A residential complex in the city: curved travertine towers and brick ones round a green court.
The first tower is built in full, with real rooms behind its glass, because the camera goes up along it and in. The others
share its floors, and their windows show rooms that are worked out in the glass itself."""
import math, random, numpy as np
from lib import *
from plan import *
import building
from building import *

def roomglass(name, share=.55, W=4.8, Hh=3.2, D=5.2, power=1.0, f0=.09, day=.035, curtain_=.35, tint=(1, 1, 1, 1), cool=0.0):
    """Glass with a lit room behind it. No geometry: each pane works out where the line of sight meets the walls of a room.
    UVs are metres: along the wall, and up from the floor."""
    s = N(name); sep = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}); u, v = sep.outputs[0], sep.outputs[1]; g = s.n('NewGeometry'); n, I = g.outputs['Normal'], g.outputs['Incoming']
    vm = lambda op, a, b, o=0: s.n('VectorMath', {0: a, 1: b}, operation=op).outputs[o]; M_ = s.math
    t = vm('CROSS_PRODUCT', (0, 0, 1), n); du = M_('MULTIPLY', vm('DOT_PRODUCT', I, t, 1), -1); dv = M_('MULTIPLY', vm('DOT_PRODUCT', I, (0, 0, 1), 1), -1); dw = M_('MAXIMUM', vm('DOT_PRODUCT', I, n, 1), .03)
    du = M_('ADD', du, 1.3e-4); dv = M_('ADD', dv, 1.1e-4); cell = M_('FLOOR', M_('DIVIDE', u, W)); fu = M_('SUBTRACT', u, M_('MULTIPLY', cell, W)); oi = s.n('ObjectInfo').outputs['Random']
    wn = s.n('TexWhiteNoise', {'Vector': s.n('CombineXYZ', {0: M_('ADD', cell, .5), 1: M_('MULTIPLY', oi, 977), 2: M_('FLOOR', M_('DIVIDE', M_('ADD', v, .2), 3.6))}).outputs[0]}, noise_dimensions='3D'); r0 = wn.outputs[0]; rc = s.n('SeparateColor', {0: wn.outputs[1]}); r1, r2, r3 = rc.outputs[0], rc.outputs[1], rc.outputs[2]
    px = lambda d_, a, b: M_('DIVIDE', M_('SUBTRACT', M_('MULTIPLY', M_('GREATER_THAN', d_, 0), b), a), d_); tx, ty, tz = px(du, fu, W), px(dv, v, Hh), M_('DIVIDE', D, dw); tm = M_('MINIMUM', M_('MINIMUM', tx, ty), tz)
    at = lambda q: (M_('MULTIPLY_ADD', du, q, fu), M_('MULTIPLY_ADD', dv, q, v), M_('MULTIPLY', dw, q)); hx, hy, hz = at(tm)
    back = M_('LESS_THAN', tz, M_('ADD', M_('MINIMUM', tx, ty), 1e-4)); fc = M_('MULTIPLY', M_('LESS_THAN', ty, M_('MINIMUM', tx, tz)), 1); ceil_ = M_('MULTIPLY', fc, M_('GREATER_THAN', dv, 0)); flo = M_('SUBTRACT', fc, ceil_)
    ramp = s.n('ValToRGB', {0: r1}); e = ramp.color_ramp.elements; ramp.color_ramp.interpolation = 'CONSTANT'; cols = ('#d9cbb6', '#8a6a4a', '#cdbfa9', '#6d6a50', '#b08a68', '#e3d8c6'); e[0].color = lin(cols[0]); e[1].position = .3; e[1].color = lin(cols[1])
    for i, p in enumerate((.42, .62, .72, .84)): x = e.new(p); x.color = lin(cols[i + 2])
    c = s.mix(back, lin('#d8cbb8'), ramp.outputs[0]); c = s.mix(flo, c, lin('#6e5138')); c = s.mix(ceil_, c, lin('#efe6d8'))
    # a picture on the back wall, a sofa in the middle of the room, a cabinet
    mid = M_('MULTIPLY', M_('MULTIPLY_ADD', r2, .4, .3), W); box = lambda x, y, cx, w, y0, y1: M_('MULTIPLY', M_('LESS_THAN', M_('ABSOLUTE', M_('SUBTRACT', x, cx)), w), M_('MULTIPLY', M_('GREATER_THAN', y, y0), M_('LESS_THAN', y, y1)))
    c = s.mix(M_('MULTIPLY', back, box(hx, hy, mid, .62, 1.25, 2.1)), c, s.mix(r3, lin('#3c3a30'), lin('#b98a63'))); c = s.mix(M_('MULTIPLY', back, box(hx, hy, M_('SUBTRACT', W, mid), .45, 0, 2.3)), c, lin('#4b3626'))
    # light: a lamp under the ceiling, a bright spot over the back wall
    d2 = M_('ADD', M_('ADD', M_('POWER', M_('SUBTRACT', hx, mid), 2), M_('POWER', M_('SUBTRACT', hy, 2.3), 2)), M_('POWER', M_('SUBTRACT', hz, D * .55), 2)); li = M_('ADD', M_('DIVIDE', 1.9, M_('MULTIPLY_ADD', d2, .55, 1)), .22)
    tq = M_('DIVIDE', D * .5, dw); qx, qy, _ = at(tq); front = M_('LESS_THAN', tq, tm); sofa = M_('MULTIPLY', front, box(qx, qy, mid, 1.05, 0, .82)); c = s.mix(sofa, c, s.mix(r3, lin('#a99a84'), lin('#4c4636')))
    lx = M_('ADD', mid, M_('MULTIPLY_ADD', M_('GREATER_THAN', r3, .5), 2.8, -1.4)); lamp = M_('MULTIPLY', front, M_('LESS_THAN', M_('ADD', M_('POWER', M_('SUBTRACT', qx, lx), 2), M_('POWER', M_('MULTIPLY', M_('SUBTRACT', qy, 1.55), 1.25), 2)), .045)); li = M_('MULTIPLY_ADD', lamp, 7, li)
    # cloth just behind the glass: drawn aside in most rooms, closed in some
    tk = M_('DIVIDE', .22, dw); kx, ky, _ = at(tk); shut = M_('LESS_THAN', r2, curtain_ * .6); w0 = M_('MULTIPLY', M_('ADD', M_('MULTIPLY', r3, .26), .04), W); w1 = M_('MULTIPLY', M_('SUBTRACT', .97, M_('MULTIPLY', r1, .28)), W); cl = M_('MAXIMUM', shut, M_('MAXIMUM', M_('LESS_THAN', kx, w0), M_('GREATER_THAN', kx, w1)))
    fold = M_('MULTIPLY_ADD', M_('SINE', M_('ADD', M_('MULTIPLY', kx, 44), M_('MULTIPLY', M_('SINE', M_('MULTIPLY', kx, 7)), 2.2))), .22, .78); on = M_('LESS_THAN', r0, share); warm = s.mix(r3, lin('#ffc98a'), lin('#ffe0b8'))
    if cool: warm = s.mix(cool, warm, lin('#e9efff'))
    lum = M_('MULTIPLY', M_('ADD', M_('MULTIPLY', M_('MULTIPLY', on, li), M_('MULTIPLY_ADD', r2, .7, .45)), day), 1); room = s.mix(1, c, s.n('CombineColor', {0: lum, 1: lum, 2: lum}).outputs[0], 'MULTIPLY'); room = s.mix(1, room, warm, 'MULTIPLY')
    cb = M_('MULTIPLY', fold, M_('MULTIPLY_ADD', on, .42, .06)); cc = s.mix(1, s.mix(1, lin('#d9cbb5'), s.n('CombineColor', {0: cb, 1: cb, 2: cb}).outputs[0], 'MULTIPLY'), warm, 'MULTIPLY'); room = s.mix(M_('MULTIPLY', cl, .88), room, cc)
    em = s.n('Emission', {'Color': room, 'Strength': 1.25 * power}); lw = s.n('LayerWeight', {'Blend': .5}); f = M_('MULTIPLY_ADD', M_('POWER', lw.outputs[1], 5), 1 - f0, f0)
    # every pane sits a hair out of true
    pn = s.n('TexNoise', {'Vector': s.n('TexCoord').outputs['Object'], 'Scale': .55, 'Detail': 1}).outputs[1]; nn_ = vm('NORMALIZE', vm('ADD', n, s.n('VectorMath', {0: vm('SUBTRACT', pn, (.5, .5, .5)), 'Scale': .022}, operation='SCALE').outputs[0]), (0, 0, 0))
    m = s.done(s.n('MixShader', {0: f, 1: em.outputs[0], 2: s.n('BsdfGlossy', {'Color': tint, 'Roughness': 0, 'Normal': nn_}).outputs[0]}).outputs[0]); m['lamp'] = 1.25 * power; m.cycles.emission_sampling = 'NONE'; return m

def shell(M, z, h, kinds, col, glass, inset=0, name='s', uv0=0.0):
    """The glass line of a floor that nobody enters: the same frames as facade(), rooms in the glass."""
    m = Mesh(); B = bays(inset); L = uv0; random.seed(int(z * 10) + 5)
    for i, b in enumerate(B):
        k = kinds(i, b); a, c, t, n = b['a'], b['b'], b['t'], b['n']; obox(m, a, t, .055, .20, z, z + h, M['bronze'], .03, 0); obox(m, b['m'], t, b['L'], .09, z + h - .07, z + h, M['bronzed'], 0, 0)
        if k == 'glass': obox(m, b['m'], t, b['L'], .07, z, z + .05, M['bronzed'], 0, 0); m.add([(*a, z + .05), (*c, z + .05), (*c, z + h - .07), (*a, z + h - .07)], [(0, 1, 2, 3)], [((L, .05), (L + b['L'], .05), (L + b['L'], h - .07), (L, h - .07))], glass)
        elif k == 'flute':
            u = np.linspace(0, b['L'], int(b['L'] / .0288)); d = .035 * np.abs(np.sin(np.pi * u / .115)) ** .8; m.grid(np.array([[(*(a + t * x + n * (y + .02)), zz) for zz in (z, z + h)] for x, y in zip(u, d)]), np.array([[(x, zz) for zz in (z, z + h)] for x in u]), M['travsm'], True)
        else: obox(m, b['m'], t, b['L'], .22, z, z + h, M['travwall'], 0, 0)
        L += b['L']
    return m.make(name, col)

def ground(M, col, glass=None):
    """The open ground floor behind round columns: a lobby, shops."""
    z, h = 0.0, 4.6 - .42; kinds = lambda i, b: 'wall' if b['side'] in ('back', 'bl', 'br') else ('flute' if i in (2, 3) else 'glass'); m = Mesh(); P, n, s = rrect(inset=1.2, step=.1)
    if glass: shell(M, .12, h - .12, kinds, col, glass, 3.0, 'lobby')
    else: facade(M, .12, h - .12, kinds, col, inset=3.0, name='lobby')
    for d in np.arange(2.2, s[-1], 5.25): i = np.searchsorted(s, d); m.lathe((*P[i], 0), [(.30, 0), (.30, .06), (.27, .07), (.27, h - .05), (.31, h)], M['travsm'], 48)
    P, n, s = rrect(inset=3.1, step=.4); m.poly(P, .13, M['silver']); m.poly(P, h, M['oakv'], up=False)
    if not glass:
        m.box((-12, .4, 0), (12, .7, h), M['walnut'], 0); m.box((-3, -.1, .12), (2.4, .9, 1.2), M['travsm'], .05, 3); m.box((5, -.6, .13), (7.4, .3, .55), M['boucle'], .15, 3); m.box((8, -2.6, .13), (9, -1.6, .55), M['olive'], .2, 3)
        for x in (-9, -4.5, 0, 4.5, 9): light('AREA', (x, -2.2, h - .06), 120, '#ffe0c0', 1.6, sy=2)
        for x in (-6, 0, 6): m.lathe((x, -2.6, 2.6), [(.001, 0), (.25, .03), (.42, .16), (.46, .3), (.42, .44), (.25, .57), (.001, .6)], M['bulb'], 32); m.cyl((x, -2.6, 3.2), .005, 1, M['bronzed'], n=6)
    P0, n0, s0 = rrect(step=.3); O = P0 + n0 * 3.4; m.poly(O, .055, M['silver']); m.sweep(O, n0, [(0, -.3), (0, .05), (-.02, .055)], M['silver']); m.make('ground_floor', col)

def crown(M, col, z, glass=None):
    """The top home, set back under a thin roof."""
    ins = 3.6; kinds = lambda i, b: 'flute' if b['side'] in ('back', 'bl', 'br') or i in (1, 2, 11) else 'glass'; m = Mesh()
    if glass: shell(M, z, CEIL, kinds, col, glass, ins, 'top')
    else:
        facade(M, z, CEIL, kinds, col, inset=ins, name='top'); P, n, s = rrect(inset=ins + .1, step=.4); m.poly(P, z + .012, M['floor']); m.poly(P, z + CEIL, M['white'], up=False); m.box((-11, .5, z), (11, .7, z + CEIL), M['oakv'], 0); m.box((3, -2.6, z + .02), (6, -1.6, z + .45), M['boucle'], .15, 3)
        for x in (-8, -1, 6): light('AREA', (x, -2, z + CEIL - .05), 80, '#ffe0c0', 2, sy=2)
    P1, n1, s1 = rrect(inset=ins); ph = .35 * np.sin(P1[:, 0] * .33 + 1) * np.clip(-n1[:, 1] + .3, 0, 1); E = P1 + n1 * (2.35 + ph)[:, None]
    zr = z + CEIL + .32; m.sweep(E, n1, [(-.5, -.30), (-.10, -.30), (-.03, -.27), (0, -.2), (0, .06), (-.03, .12), (-.10, .15), (-.6, .15)], M['trav'], z=zr); ring(m, P1, E - n1 * .48, zr - .295, M['oak'], False, s1); m.poly(E - n1 * .5, zr + .10, M['stone']); lp = P1 + n1 * .2; ring(m, lp, lp + n1 * .035, zr - .297, M['strip'], False, s1)
    m.box((-6, .5, zr), (5, 5, zr + 1.5), M['bronzed'], .02); m.make('crown', col)

# ---------- brick towers and the rest of the city: a grid of deep windows ----------
def block(M, name, nx, ny, w, h, wall, glass, pier=.9, dep=.42, sill=.55, head=.35, mull=1, balc=(), rail='bar', slab=None, frame='bronzed', pilot=False, seed=1):
    """One floor of a rectangular building, middle at the origin: deep piers, windows set back, balconies on some bays. Returns its collection."""
    c = bpy.data.collections.new(name); m = Mesh(); fr = M[frame]; X, Y = nx * w / 2, ny * w / 2; L = 0.0; rnd = random.Random(seed); slab = slab or wall
    sides = [((-X, -Y), (1, 0), nx, 0), ((X, -Y), (0, 1), ny, 1), ((X, Y), (-1, 0), nx, 2), ((-X, Y), (0, -1), ny, 3)]
    for (x0, y0), t, k, sd in sides:
        t = np.array(t, 'f8'); n = np.array((t[1], -t[0])); o = np.array((x0, y0), 'f8'); bx = lambda a, b, d0, d1, z0, z1, mt, r=0: obox(m, o + t * (a + b) / 2, t, b - a, d1 - d0, z0, z1, mt, (d0 + d1) / 2, r)
        bx(-.0, k * w, -.42, 0, 0, sill if sill > .02 else .02, wall) if sill > 0 else None; bx(0, k * w, -.42, 0, h - head, h, wall)
        for i in range(k + 1):
            a, b = max(i * w - pier / 2, 0), min(i * w + pier / 2, k * w); bx(a, b, -.42, dep - .30, 0, h, wall)
        for i in range(k):
            a, b = i * w + pier / 2, (i + 1) * w - pier / 2; z0, z1 = max(sill, .02), h - head; g = -.30; q = lambda s_, z_: (*(o + t * s_ + n * g), z_)
            m.add([q(a, z0), q(b, z0), q(b, z1), q(a, z1)], [(0, 1, 2, 3)], [((L + a, z0), (L + b, z0), (L + b, z1), (L + a, z1))], glass)
            for s0, s1 in ((a, a + .06), (b - .06, b)): bx(s0, s1, g - .04, g + .06, z0, z1, fr)
            for zz in ((z0, z0 + .06), (z1 - .06, z1)): bx(a, b, g - .04, g + .06, *zz, fr)
            for j in range(1, mull + 1): x = a + (b - a) * j / (mull + 1); bx(x - .03, x + .03, g - .03, g + .05, z0, z1, fr)
            if sill > .3: bx(a - .02, b + .02, -.30, .05, z0 - .05, z0 + .015, fr if frame != 'bronzed' else slab)
            if (sd, i) in balc or (sd, -1) in balc and i % 2 == seed % 2:
                bx(a - pier * .3, b + pier * .3, 0, 1.55, -.16, .03, slab); e0, e1 = a - pier * .3, b + pier * .3
                if rail == 'bar':
                    for q0, q1, d0, d1 in ((e0, e1, 1.47, 1.52), (e0, e0 + .05, 0, 1.52), (e1 - .05, e1, 0, 1.52)): bx(q0, q1, d0, d1, 1.05, 1.09, fr)
                    for x in np.arange(e0 + .02, e1, .11): bx(x, x + .014, 1.49, 1.504, .03, 1.05, fr)
                    for d in np.arange(.08, 1.5, .11): bx(e0 + .015, e0 + .03, d, d + .014, .03, 1.05, fr); bx(e1 - .03, e1 - .015, d, d + .014, .03, 1.05, fr)
                else: bx(e0, e1, 1.46, 1.53, .03, 1.0, wall); bx(e0, e0 + .07, 0, 1.5, .03, 1.0, wall); bx(e1 - .07, e1, 0, 1.5, .03, 1.0, wall)
        L += k * w + 7.3
    m.box((-X + .4, -Y + .4, h - .12), (X - .4, Y - .4, h - .10), M['white'], 0); m.make(name, c); return c

def roof(M, name, nx, ny, w, wall, h=1.1, plant=True):
    c = bpy.data.collections.new(name); m = Mesh(); X, Y = nx * w / 2, ny * w / 2
    for a, b in (((-X, -Y), (X, -Y + .35)), ((-X, Y - .35), (X, Y)), ((-X, -Y), (-X + .35, Y)), ((X - .35, -Y), (X, Y))): m.box((*a, 0), (*b, h), wall, 0)
    m.box((-X + .3, -Y + .3, 0), (X - .3, Y - .3, .15), M['roofing'], 0); r = random.Random(nx * 7 + ny)
    if plant: m.box((-X * .4, -Y * .45, .1), (X * .35, Y * .4, 3.2), M['metal'], .02); [m.box((x, y, .1), (x + r.uniform(1, 2.4), y + r.uniform(1, 2), r.uniform(.9, 1.7)), M['metal2'], .02) for x, y in [(r.uniform(-X * .85, X * .6), r.uniform(-Y * .85, Y * .6)) for _ in range(6)]]
    m.make(name, c); return c
def stack(fl, top, base, pos, rot, n, h, h0, col, sc=1.0):
    """Puts a building together from a ground floor, storeys and a roof."""
    z = pos[2] if len(pos) > 2 else 0
    if base: put(base, (pos[0], pos[1], z), rot, sc, col)
    for i in range(n): put(fl[i % len(fl)] if not callable(fl) else fl(i), (pos[0], pos[1], z + (h0 + i * h) * sc), rot, sc, col)
    if top: put(top, (pos[0], pos[1], z + (h0 + n * h) * sc), rot, sc, col)

def brick(name, base, size, tint, sat=.7, val=1.0): return pbr(name, base, size, tint=tint, sat=sat, val=val, nrm=.8, spec=.3)
def palette(M):
    M['roofing'] = plain('roofing', '#6b665e', .95); M['metal'] = plain('roof_metal', '#8b867d', .55, .3); M['metal2'] = plain('roof_metal2', '#b4aea2', .6, .2)
    M['sand'] = brick('brick_sand', 'brick_wall_12', (1.7, 1.7), '#e8d2b4', .62, 1.25); M['umber'] = brick('brick_umber', 'brick_wall_10', (1.7, 1.7), '#e8cfb8', .9, 1.7); M['greige'] = brick('brick_greige', 'brick_wall_13', (1.7, 1.7), '#e9dccb', .8, 1.35)
    M['terra'] = brick('brick_terra', 'brick_wall_12', (1.7, 1.7), '#d99a78', .9, 1.05); M['pale'] = plain('render_pale', '#d8cdbc', .85, bump=.1); M['cream'] = plain('render_cream', '#cbb898', .85, bump=.1); M['stonegrey'] = plain('render_grey', '#a59c8f', .8, bump=.1)
    M['rooms'] = roomglass('rooms', .52); M['rooms2'] = roomglass('rooms_city', .42, 3.6, 3.0, 4.6, .9); M['office'] = roomglass('rooms_office', .62, 7.2, 3.3, 8.0, .8, curtain_=.0, cool=.35, f0=.14); M['shop'] = roomglass('shops', .92, 6.0, 4.0, 6.5, 1.5, curtain_=0)

def build(M):
    palette(M); col = coll('building'); out = {}
    # ---- the tower that is visited ----
    for k, z in enumerate(LEVELS): out[k] = floorplate(M, k, z, col)
    def kinds(k):
        r = random.Random(40 + k); pick = {i: r.random() for i in range(80)}
        def f(i, b):
            if b['side'] == 'back': return 'window' if i % 2 else 'wall'
            if b['side'] in ('bl', 'br'): return 'wall'
            if k == APT: x = b['m'][0]; return 'open' if b['side'] == 'front' and (6.6 < x < 10.5 or -6.8 < x < -2.9) else 'glass'
            return 'flute' if pick[i] < .15 and b['side'] in ('front', 'left', 'right') else 'glass'
        return f
    for k in range(len(LEVELS) - 1): facade(M, LEVELS[k], CEIL + .06, kinds(k), col, name=f'L{k}')
    for k in range(len(LEVELS) - 1):
        if k != APT: rooms(M, LEVELS[k], col, 10 + k)
    ground(M, col); crown(M, col, LEVELS[-1])
    # ---- its two sisters: the same floors, turned, lower and higher ----
    fl = []
    for k in range(5): c = bpy.data.collections.new(f'sister{k}'); floorplate(M, k, 0, c); kk = kinds(k + 20); shell(M, 0, CEIL + .06, lambda i, b, kk=kk: 'wall' if b['side'] == 'back' and i % 2 == 0 else ('glass' if b['side'] == 'back' else kk(i, b)), c, M['rooms'], name=f'sister_glass{k}', uv0=k * 11); fl.append(c)
    gr = bpy.data.collections.new('sister_ground'); ground(M, gr, M['shop']); cr = bpy.data.collections.new('sister_crown'); floorplate(M, 3, 0, cr); crown(M, cr, 0, M['rooms'])
    town = coll('sisters'); stack(lambda i: fl[(i * 2 + 1) % 5], cr, gr, (-54, -20), math.pi / 2, 6, H, 4.6, town); stack(lambda i: fl[(i * 3 + 2) % 5], cr, gr, (43, 26), -math.pi / 2, 17, H, 4.6, town)
    # ---- two brick towers behind ----
    b1 = [block(M, f'umber{i}', 7, 5, 3.5, 3.5, M['umber'], M['rooms'], .95, .5, .5, .45, 1, {(0, 1 + i), (0, 4 + i), (1, 1), (3, 2 + i), (2, 2)}, 'bar', M['bronzed'], seed=i) for i in range(2)]; g1 = block(M, 'umber_g', 7, 5, 3.5, 4.8, M['umber'], M['shop'], .95, .5, 0, .7, 1)
    stack(b1, roof(M, 'umber_r', 7, 5, 3.5, M['umber']), g1, (-23, 47), 0, 13, 3.5, 4.8, town)
    b2 = [block(M, f'sand{i}', 6, 6, 3.6, 3.5, M['sand'], M['rooms'], .8, .5, .3, .45, 1, {(0, i), (0, 3 + i), (1, 1 + i), (1, 4), (3, 1), (3, 3 + i)}, 'bar', M['pale'], seed=i + 3) for i in range(2)]; g2 = block(M, 'sand_g', 6, 6, 3.6, 4.8, M['sand'], M['shop'], .8, .5, 0, .7, 1)
    stack(b2, roof(M, 'sand_r', 6, 6, 3.6, M['sand']), g2, (10, 60), 0, 20, 3.5, 4.8, town)
    return out
