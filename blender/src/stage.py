"""What the draft film shows and the walk does not: the living room as raw concrete and without furniture (render.py with
stage=room; a frame then names its state), and the hillside and the city round the house (draft_valley.py)."""
import bpy, bmesh, json, os, math, numpy as np
from mathutils import Vector
import lib; from lib import *
from plan import *
G = T; HERE = os.path.dirname(os.path.abspath(__file__)); Z = ZA; F = Z + .012; C = Z + CEIL
vis = lambda obs, on: [setattr(o, 'hide_render', not on) for o in obs]
S = {}

def split(ob, parts):
    """Cuts one object into several by the numbers of its faces. parts: {name: bool per face}"""
    out = {}
    for name, keep in parts.items():
        me = ob.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~keep)[0]], context='FACES'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('ap_' + name, me); coll('interior').objects.link(o); out[name] = o
    ob.hide_render = True; return out

def concrete(name, base='concrete_wall_006', size=(3.2, 3.2), panel=(2.5, 1.25), val=1.0, ties=True, tint='#d9d3c9', rough=.72):
    """Concrete as it comes out of its moulds: the joints of the panels, four small holes in each, stains."""
    s = N(name); t = A + '/tex/' + base; uv = s.uv((1 / size[0], 1 / size[1])); c = s.tex(t + '_d.jpg', uv).outputs[0]; tc = s.n('TexCoord').outputs['UV']
    c = s.n('HueSaturation', {'Color': c, 'Saturation': .45, 'Value': val}).outputs[0]; c = s.mix(1, c, lin(tint), 'MULTIPLY')
    st = s.n('TexNoise', {'Vector': s.n('Mapping', {'Vector': tc, 'Scale': (.55, .35, 1)}).outputs[0], 'Scale': 1.3, 'Detail': 6, 'Roughness': .62}).outputs[0]; c = s.n('HueSaturation', {'Color': c, 'Value': s.math('MULTIPLY_ADD', st, 1.0, .48)}).outputs[0]
    x = s.n('SeparateXYZ', {0: s.uv((1 / panel[0], 1 / panel[1]))}); fx, fy = [s.math('FRACT', x.outputs[k]) for k in (0, 1)]
    edge_ = s.math('MAXIMUM', s.math('LESS_THAN', fx, .008 / panel[0]), s.math('LESS_THAN', fy, .008 / panel[1])); dark = s.math('MULTIPLY', edge_, .45); h = s.math('MULTIPLY', edge_, -1)
    if ties:
        q = lambda f, k: s.math('SUBTRACT', s.math('ABSOLUTE', s.math('SUBTRACT', f, .5)), k); r = s.math('SQRT', s.math('ADD', s.math('POWER', s.math('MULTIPLY', q(fx, .25), panel[0]), 2), s.math('POWER', s.math('MULTIPLY', q(fy, .25), panel[1]), 2))); hole = s.math('LESS_THAN', r, .016); dark = s.math('MAXIMUM', dark, s.math('MULTIPLY', hole, .8)); h = s.math('SUBTRACT', h, s.math('MULTIPLY', hole, 2))
    # every panel comes out a little lighter or darker than its neighbour
    wn = s.n('TexWhiteNoise', {'Vector': s.n('CombineXYZ', {0: s.math('FLOOR', x.outputs[0]), 1: s.math('FLOOR', x.outputs[1])}).outputs[0]}).outputs[0]; c = s.n('HueSaturation', {'Color': c, 'Value': s.math('MULTIPLY_ADD', wn, .16, .92)}).outputs[0]
    c = s.mix(dark, c, (.03, .028, .025, 1)); nm = s.n('NormalMap', {'Color': s.tex(t + '_n.jpg', uv, True).outputs[0], 'Strength': .9}).outputs[0]; b = s.n('Bump', {'Height': h, 'Strength': .5, 'Distance': .006, 'Normal': nm}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': s.math('ADD', rough - .1, s.math('MULTIPLY', st, .25)), 'Normal': b, 'Specular IOR Level': .35}).outputs[0])

def room():
    """Apartment 301 without anything in it, and then without furniture."""
    ap = bpy.data.objects['apartment']; cut = json.load(open(HERE + '/apartment.json')); n = len(ap.data.polygons); assert n == cut['n'], (n, cut['n']); K = dict(cut['cuts']); K['end'] = n; names = [k for k, _ in cut['cuts']]; idx = np.arange(n); sec = {k: (idx >= K[k]) & (idx < K[(names + ['end'])[i + 1]]) for i, k in enumerate(names)}; sec['base'] = idx < K['shell']
    cen = np.zeros(n * 3, 'f4'); ap.data.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3); slats = sec['living'] & (np.abs(cen[:, 0] - 6.045) < .06)
    P = split(ap, dict(fin=sec['base'] | sec['shell'] | sec['ceiling'] | sec['kitchen'] | slats, furn=(sec['living'] & ~slats) | sec['dining'] | sec['bedroom'] | sec['terrace']))
    things = [o for o in coll('interior').objects if o.name in ('curtains', 'pots') or o.instance_type == 'COLLECTION']; L = [o for o in bpy.data.objects if o.type == 'LIGHT' and Z - .1 < o.location.z < Z + 3.3 and -13 < o.location.y < 1 and o.location.x > WBX and o.get('group') == 'lamps']
    small = [o for o in L if o.name.split('.')[0] in ('floor_lamp', 'table_lamp', 'lantern', 'niche')]; import assemble; bd, bn = assemble.boards(coll('interior')); assemble.S.update(boards=bd, board_no=bn)
    # ---- the raw room ----
    col = bpy.data.collections.new('raw'); bpy.context.scene.collection.children.link(col); m = Mesh(); Q, qn, s_ = rrect(inset=.12, step=.3)
    wall, soff, flo = concrete('raw_wall', val=2.5), concrete('raw_soffit', size=(4, 4), panel=(2.5, 1.25), val=2.6, ties=False), concrete('raw_floor', 'brushed_concrete_04', (3.6, 3.6), (60, 60), 2.9, False, '#d8d3cb', .5)
    zinc = plain('zinc', '#a9aaa8', .38, .9); gyp = plain('gypsum', '#c9c4ba', .9, bump=.2); ply = pbr('plywood', 'oak_veneer_01', (1.2, 1.2), sat=.7, val=1.25, rmul=1.3); cable = plain('cable', '#1b1a19', .5); orange = plain('conduit', '#b9632a', .5); dark = plain('shaft', '#14120f', .9)
    m.poly(Q, F - .004, flo); m.poly(Q, C + .05, soff, up=False)
    for x0, x1, z0, z1 in ((-9.6, 14.6, Z, C + .05), (15.7, 17, Z, C + .05), (14.6, 15.7, Z + 2.5, C + .05)): m.add([(x0, .5, z0), (x1, .5, z0), (x1, .5, z1), (x0, .5, z1)], [(0, 1, 2, 3)], [((x0, z0), (x1, z0), (x1, z1), (x0, z1))], wall)
    m.box((14.55, .5, Z), (15.75, 2.2, C), dark, 0); m.box((-1.62, -8.3, Z), (-1.38, .5, C + .05), wall, 0); m.box((WBX - .2, -8.3, Z), (WBX, .7, C + .05), wall, 0)
    # a partition of steel studs, half of it closed with boards
    for y in np.arange(-1.62, .45, .40): m.box((6.0, y - .025, F), (6.075, y + .025, C + .05), zinc, .002, 1)
    for a, b in ((F, F + .04), (C + .0, C + .05)): m.box((5.99, -1.66, a), (6.085, .5, b), zinc, .002, 1)
    m.box((5.975, -.82, F + .01), (5.9875, .5, F + 2.6), gyp, .001, 1); m.box((6.0875, -.42, F + .01), (6.10, .5, F + 2.6), gyp, .001, 1)
    # under the ceiling: a cable tray, pipes, ends of cable where the lamps will be
    m.box((-1.3, -.95, C - .16), (16.4, -.65, C - .15), zinc, .001, 1); [m.box((-1.3, y, C - .16), (16.4, y + .004, C - .10), zinc, 0) for y in (-.95, -.654)]; [m.tube([(x, y, C + .05), (x, y, C - .15)], .004, zinc, 6) for x in np.arange(-.8, 16.4, 1.5) for y in (-.94, -.66)]
    for i, (y, r, mt) in enumerate(((-.90, .012, cable), (-.86, .016, orange), (-.81, .010, cable), (-.77, .013, cable), (-.71, .016, orange))): m.tube([(x, y + .01 * math.sin(x * 2 + i), C - .15 + r + .004 * math.sin(x * 3 + i)) for x in np.linspace(-1.2, 16.3, 90)], r, mt, 8)
    [m.tube([(x, y, C - .10) for x in (-1.3, 16.3)], .032, zinc, 14) for y in (-.42, -.31)]
    for x, y, l in ((8, -4.4, .5), (10.2, -4.4, .42), (12.4, -4.4, .55), (8, -7.0, .4), (12.4, -7.0, .5), (2.4, -5.2, .5)): a = x * 3.1; m.tube([(x + .02 * math.sin(a + t * 3) * t, y + .03 * math.cos(a + t * 4) * t, C + .05 - l * t) for t in np.linspace(0, 1, 12)], .006, cable, 8); m.cyl((x, y, C + .035), .04, .015, orange, n=20)
    # chases and boxes in the wall for the switches
    for x, z in ((8.7, .42), (13.0, .42), (8.0, 1.12), (14.2, 1.12), (10.4, 1.35), (10.8, 1.35)): m.box((x - .012, .47, F + z), (x + .012, .505, C + .04), orange, .003, 1); m.cyl((x, .49, F + z), .034, .02, dark, n=20, axis='y', bev=0)
    # what the builders left: boards against the wall, sacks, planks, a ladder, a lamp
    for i in range(7): y = .30 - i * .0145; m.add([(6.75 + i * .012, y - .42, F), (7.95 + i * .012, y - .42, F), (7.95 + i * .012, y + .13, F + 2.42), (6.75 + i * .012, y + .13, F + 2.42), (6.75 + i * .012, y - .407, F), (7.95 + i * .012, y - .407, F), (7.95 + i * .012, y + .143, F + 2.42), (6.75 + i * .012, y + .143, F + 2.42)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7)], [[(0, 0), (1.2, 0), (1.2, 2.5), (0, 2.5)]] * 5, gyp if i < 6 else ply)
    for i in range(3): m.box((11.55, -1.25 + .55 * i, F), (13.1, -1.13 + .55 * i, F + .09), ply, .004, 1, 'x')
    for i, (o, w) in enumerate(((0, .20), (.02, .20), (-.015, .20), (.01, .2), (0, .2), (.03, .2))): m.box((11.4 + o + .02 * i, -1.32 + .205 * i, F + .09), (13.3 + o, -1.32 + .205 * i + w, F + .125), ply, .003, 1, 'x')
    m.tube([(9.35 + .9 * math.cos(t) * (1 - t / 40), -2.2 + .5 * math.sin(t) * (1 - t / 50), F + .01) for t in np.linspace(0, 11, 120)], .008, cable, 8)
    m.make('raw_shell', col); one = lambda a, nn=None: center(model(a, nn)); bag = dull(one('cement_bag'), .22, 1.0); r = np.random.default_rng(3)
    for k, (x, y, z_) in enumerate([(x, y, z_) for z_ in range(3) for x in (11.75, 12.5) for y in (-1.0, -.52)] + [(12.2, -.8, 3)]): put(bag, (x + r.normal(0, .02), y + r.normal(0, .02), F + .125 + z_ * .155), math.pi / 2 + r.normal(0, .06), 1, col)
    put(bag, (13.75, -1.3, F), .5, 1, col); put(one('wooden_ladder_02'), (9.2, -1.15, F), 2.75, 1.12, col); put(one('plastic_broom'), (14.1, -.2, F), 2.2, 1.05, col); put(dull(one('industrial_pastic_container'), .12, .8), (10.2, -.75, F), 1.9, 1, col)
    lamps = [light('POINT', (2.4, -3.2, C - .62), 40, '#ffd9a8', .05, name='work_lamp'), light('AREA', (7.2, -4.6, F + .5), 60, '#ffd7ae', 1.2, (math.radians(150), 0, math.radians(-30)), 1.2, 'work_lamp'), light('AREA', (13, -5, F + .4), 45, '#ffe2c4', 1.6, (math.pi, 0, 0), 1.6, 'work_lamp')]
    S['room'] = dict(P=P, things=things, L=L, small=small, raw=list(col.objects), work=lamps, boards=bd); S['build'] = (ap, sec, cen, {k: v for k, v in K.items()})
WBX = -9.65
def dull(c, sat, val):
    """Takes the loud colour out of a downloaded thing."""
    for o in c.objects:
        for mt in o.data.materials:
            nt = mt.node_tree; pb = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); i = pb.inputs['Base Color']
            if i.links: hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val; nt.links.new(i.links[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], i)
    return c

def apply(f):
    """state: raw, bare (finished, without furniture), full, or build: on the way from the first to the last, as far as f['build'] says (assemble.py)."""
    import assemble; s = f.get('state', 'full'); r = S.get('room'); B = assemble.S
    if not r: return
    if s == 'build' and 'D' not in B: assemble.prepare(*S['build'][:3], r, S['build'][3])
    if 'D' in B: vis(B['col'].objects, s == 'build'); s != 'build' and assemble.rest()
    raw, bare = s in ('raw', 'build'), s == 'bare'; vis([r['P']['fin']], not raw); vis([r['boards']], not raw); vis([r['P']['furn'], *r['things']], s == 'full'); vis(r['L'], not raw); vis(r['small'], s == 'full'); vis(r['raw'] + r['work'], raw)
    if s == 'build': assemble.pose(f['build'], f['pos'])

# ======================================================================================================================
# The land round the house: a green hillside above a city.
# ======================================================================================================================
ROAD = [(96, -520), (170, -420), (60, -335), (150, -245), (70, -165), (27, -108)]
def fields(x, y):
    """Height of the land, and how far (in metres) each place is from the road."""
    import land
    from land import ss, dist_line, catmull
    r = np.random.default_rng(11); h = land.ground(x, y); d = np.hypot(x, y); far = ss(130, 700, d); south = ss(120, 455, -y)
    big = sum(a * np.sin(x * f * math.cos(t) + y * f * math.sin(t) + p) * np.cos(-x * f * 1.2 * math.sin(t + .6) + y * f * 1.1 * math.cos(t) + q) for f, a, t, p, q in [(f, a, *r.uniform(0, 6.28, 3)) for f, a in ((.0016, 1), (.0031, .6), (.0062, .34), (.012, .17), (.026, .07))])
    up = 165 * ss(90, 1900, y) * (.75 + .25 * np.tanh(big * 1.4)) + 60 * ss(260, 1500, np.abs(x)) * (1 - south) + 34 * big * far
    ridge = sum(a * (1 - np.abs(np.sin(x * f + 1.7 * np.sin(y * f * .6 + p)))) for f, a, p in ((.00042, 1, 1), (.0011, .45, 4), (.0024, .2, 2))); up = up + ss(1700, 9000, d) * (1 - south) * (150 + 330 * ss(2500, 9000, d)) * ridge
    h = (h + up) * (1 - south) + (-9 - 53) * south; p = np.c_[x.ravel(), y.ravel()]
    rd = catmull(ROAD, 12); near = (np.abs(p[:, 0]) < 400) & (p[:, 1] < 60) & (p[:, 1] > -700); dr = np.full(len(p), 400.); dr[near] = dist_line(p[near], rd)
    return h, dr.reshape(x.shape)
def height(p): return fields(p[:, 0].astype('f8'), p[:, 1].astype('f8'))[0]

def attr(me, name, v, kind='FLOAT', dom='POINT'): a = me.attributes.new(name, kind, dom); a.data.foreach_set('value' if kind == 'FLOAT' else 'color', np.asarray(v, 'f4').ravel())
def soup(name, V, Fq, UV, mats, mi, col, tint=None):
    """A mesh of quads straight from arrays."""
    me = bpy.data.meshes.new(name); V = np.asarray(V, 'f4').reshape(-1, 3); Fq = np.asarray(Fq, 'i4').reshape(-1, 4); me.from_pydata(V, [], Fq); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.asarray(UV, 'f4').ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', np.asarray(mi, 'i4')); me.polygons.foreach_set('use_smooth', np.zeros(len(Fq), bool))
    if tint is not None: attr(me, 'tint', np.c_[tint, np.ones(len(tint))], 'FLOAT_COLOR', 'FACE')
    me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o

def hill_mat():
    s = N('hill'); t = A + '/tex/'; tc = s.n('TexCoord').outputs['Object']; uv = lambda k, r=0: s.n('Mapping', {'Vector': tc, 'Scale': (k, k, k), 'Rotation': (0, 0, r)}).outputs[0]; at = lambda n: s.n('Attribute', attribute_name=n).outputs['Fac']; nz = lambda k, d=5, r=.6: s.n('TexNoise', {'Vector': tc, 'Scale': k, 'Detail': d, 'Roughness': r}).outputs[0]
    ramp = lambda x, a, b: s.math('DIVIDE', s.math('SUBTRACT', x, a), b - a, clamp=True)
    g = s.mix(ramp(nz(.02), .38, .62), lin('#36431c'), lin('#6f7038')); g = s.mix(ramp(nz(.16, 7, .68), .42, .66), g, lin('#3f4822')); g = s.mix(s.math('MULTIPLY', ramp(nz(.055, 8, .7), .52, .6), .75), g, lin('#2f3a1a')); g = s.mix(s.math('MULTIPLY', ramp(nz(.75, 6, .7), .56, .7), .6), g, lin('#9a8c5c')); tex = s.n('HueSaturation', {'Color': s.tex(t + 'leafy_grass_d.jpg', uv(.3)).outputs[0], 'Value': .62, 'Saturation': .85, 'Hue': .53}).outputs[0]; g = s.mix(.4, g, tex)
    c = s.mix(s.math('MULTIPLY', at('garden'), .45), s.n('HueSaturation', {'Color': g, 'Value': 1.0, 'Saturation': 1.05}).outputs[0], s.mix(.5, tex, lin('#434a22')))
    dr = at('droad'); c = s.mix(s.math('SUBTRACT', 1, ramp(s.math('ADD', dr, s.math('MULTIPLY', nz(.5), 1.5)), 4.6, 5.6)), c, lin('#8b7a61')); road = s.math('SUBTRACT', 1, ramp(dr, 3.2, 3.4)); c = s.mix(road, c, s.mix(nz(.4), lin('#4c4a47'), lin('#615d58')))
    c = s.mix(at('city'), c, s.mix(nz(.05), lin('#6d675e'), lin('#857c6f'))); bp = s.n('Bump', {'Height': s.math('ADD', nz(.5, 8, .7), s.math('MULTIPLY', nz(3.0, 5), .25)), 'Strength': .8, 'Distance': .5}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .93, 'Specular IOR Level': .15, 'Normal': bp}).outputs[0])

def facade_mat():
    """Walls of the city: rows of windows, some of them lit."""
    s = N('city_wall'); x = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}); u, v = s.math('DIVIDE', x.outputs[0], 3.3), s.math('DIVIDE', x.outputs[1], 3.2); fu, fv = s.math('FRACT', u), s.math('FRACT', v); cell = s.n('TexWhiteNoise', {'Vector': s.n('CombineXYZ', {0: s.math('FLOOR', u), 1: s.math('FLOOR', v)}).outputs[0]}, noise_dimensions='2D')
    ins = lambda f, a, b: s.math('MULTIPLY', s.math('GREATER_THAN', f, a), s.math('LESS_THAN', f, b)); w = s.math('MULTIPLY', ins(fu, .2, .8), ins(fv, .24, .82)); tint = s.n('Attribute', attribute_name='tint').outputs['Color']; band = ins(fv, .0, .07); wall = s.mix(s.math('MULTIPLY', band, .5), tint, (.62, .58, .52, 1)); stain = s.n('TexNoise', {'Vector': s.n('TexCoord').outputs['Object'], 'Scale': .12, 'Detail': 4}).outputs[0]; wall = s.n('HueSaturation', {'Color': wall, 'Value': s.math('MULTIPLY_ADD', stain, .5, .72)}).outputs[0]
    gl = s.n('BsdfPrincipled', {'Base Color': (.035, .035, .035, 1), 'Roughness': .12, 'Specular IOR Level': .8, 'Emission Color': lin('#ffcf94'), 'Emission Strength': s.math('MULTIPLY', s.math('GREATER_THAN', cell.outputs[0], .86), .55)}).outputs[0]
    return s.done(s.n('MixShader', {0: w, 1: s.n('BsdfPrincipled', {'Base Color': wall, 'Roughness': .85}).outputs[0], 2: gl}).outputs[0])
def tint_mat(name, rough=.9, noise=1.5):
    s = N(name); n = s.n('TexNoise', {'Vector': s.n('TexCoord').outputs['Object'], 'Scale': noise, 'Detail': 4}).outputs[0]; c = s.n('HueSaturation', {'Color': s.n('Attribute', attribute_name='tint').outputs['Color'], 'Value': s.math('MULTIPLY_ADD', n, .7, .65)}).outputs[0]; return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .25}).outputs[0])
def crown_mat():
    s = N('crown'); oi = s.n('ObjectInfo').outputs['Random']; tc = s.n('TexCoord').outputs['Object']; n = s.n('TexNoise', {'Vector': tc, 'Scale': 5.5, 'Detail': 6, 'Roughness': .7}).outputs[0]; c = s.mix(oi, lin('#28311b'), lin('#494f2b')); c = s.n('HueSaturation', {'Color': c, 'Value': s.math('MULTIPLY_ADD', n, 1.5, .2)}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .9, 'Specular IOR Level': .1, 'Normal': s.n('Bump', {'Height': n, 'Strength': 1, 'Distance': .25}).outputs[0]}).outputs[0])
def crowns(col):
    """Trees that are only seen from far away: rough round crowns."""
    from mathutils import noise; mt = crown_mat(); out = []
    for k in range(4):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.5)
        for v in bm.verts:
            p = v.co.copy(); d = noise.noise(p * 3.1 + Vector((k * 7, 0, 0))) * .20 + noise.noise(p * 7 + Vector((0, k * 5, 0))) * .13 + noise.noise(p * 16) * .07; v.co = p * (1 + d * 1.35); v.co.z = v.co.z * (.95 if k % 2 else 1.25) + .42
        me = bpy.data.meshes.new(f'crown{k}'); bm.to_mesh(me); bm.free(); me.materials.append(mt); o = bpy.data.objects.new(f'crown{k}', me); c = bpy.data.collections.new(f'crown{k}'); c.objects.link(o); out.append(c)
    return out

def boxes(L):
    """L: rows of x, y, z, w, d, h, turn. Returns corners, faces (four walls and the top), and UVs in metres."""
    L = np.asarray(L, 'f8'); n = len(L); c, s_ = np.cos(L[:, 6]), np.sin(L[:, 6]); q = np.array([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]); lx, ly = q[None, :, 0] * L[:, 3:4], q[None, :, 1] * L[:, 4:5]; X = L[:, 0:1] + lx * c[:, None] - ly * s_[:, None]; Y = L[:, 1:2] + lx * s_[:, None] + ly * c[:, None]
    V = np.stack([np.c_[X, X], np.c_[Y, Y], np.c_[np.repeat(L[:, 2:3], 4, 1), np.repeat(L[:, 2:3] + L[:, 5:6], 4, 1)]], -1); f = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]); Fq = (np.arange(n)[:, None, None] * 8 + f[None]); w, d, h = L[:, 3], L[:, 4], L[:, 5]; o = np.zeros(n); r = np.floor(L[:, 0] * 3.7) * 3.3; e = np.floor(L[:, 1] * 1.3) * 3.2
    U = lambda a, b, r, e: np.stack([np.stack([r, e], -1), np.stack([r + a, e], -1), np.stack([r + a, e + b], -1), np.stack([r, e + b], -1)], 1)
    return V, Fq, np.stack([U(w, h, r, e), U(d, h, r + 33, e), U(w, h, r + 66, e), U(d, h, r + 99, e), U(w, d, o, o)], 1)

def city(col):
    r = np.random.default_rng(21); rows, tint, trees, cars, yards = [], [], [], [], []; ca, sa = math.cos(.16), math.sin(.16); bw, bd, st = 66, 46, 15; pal = np.array([lin(c)[:3] for c in ('#c9bba2', '#b7a58a', '#d6cbb8', '#a88f74', '#bfa58c', '#9d8b78', '#cdbfae', '#b98f74')])
    for i in range(-16, 17):
        for j in range(0, 17):
            cx, cy = i * (bw + st), -505 - j * (bd + st) + 18 * math.sin(i * .5); W = lambda x, y: (cx * ca - cy * sa * 0 + x * ca - y * sa, cy + cx * sa * .55 + x * sa + y * ca); q = W(0, 0)
            if abs(q[0]) > 1150 or r.random() < .05: trees += [(*W(r.uniform(-30, 30), r.uniform(-20, 20)), r.uniform(8, 13)) for _ in range(34)]; continue
            yards.append((*q, -62.1, bw, bd, .35, .16)); x = -bw / 2 + 1; dist = -q[1]; top = 3 + 5 * r.random() + 4 * max(0, min(1, (dist - 600) / 400))
            for side in (-1, 1):
                x = -bw / 2 + 1
                while x < bw / 2 - 9:
                    w = min(r.uniform(11, 22), bw / 2 - 1 - x); d = r.uniform(11, 15); fl = max(2, int(round(r.normal(top, 1.6)))); fl = int(r.uniform(12, 19)) if r.random() < .035 else fl
                    if r.random() > .1: rows.append((*W(x + w / 2, side * (bd / 2 - d / 2 - 1)), -62, w - r.choice([0, 0, 1.5]), d, fl * 3.2 + .9, .16)); tint.append(pal[r.integers(len(pal))] * r.uniform(.8, 1.12))
                    else: trees += [(*W(x + r.uniform(0, w), side * r.uniform(8, 18)), r.uniform(6, 10)) for _ in range(4)]
                    x += w + r.choice([0, 0, 0, 3])
            trees += [(*W(r.uniform(-28, 28), r.uniform(-7, 7)), r.uniform(5, 10)) for _ in range(7)]; trees += [(*W(a, b * (bd / 2 + 3)), r.uniform(4.5, 7)) for a in np.arange(-30, 31, 10) for b in (-1, 1) if r.random() < .6]
            for _ in range(6): b = r.choice([-1, 1]); cars.append((*W(r.uniform(-bw / 2, bw / 2), b * (bd / 2 + st / 2 - r.choice([2.2, 5]))), -62, 4.3, 1.8, 1.45, .16))
    # houses on the slope, with gardens
    for _ in range(420):
        x, y = r.uniform(-620, 620), r.uniform(-470, 260)
        if math.hypot(x, y + 20) < 150 or abs(x - 60) < 75 and y < 0 or r.random() > .16 + .5 * max(0, min(1, (-y - 150) / 300)): continue
        z = float(height(np.array([[x, y]]))[0]); rows.append((x, y, z - 2.5, r.uniform(9, 15), r.uniform(8, 11), r.choice([6.4, 9.6]) + 2.6, r.uniform(-.4, .4))); tint.append(pal[r.integers(len(pal))] * r.uniform(.95, 1.2)); trees += [(x + r.normal(0, 13), y + r.normal(0, 13), r.uniform(4, 8)) for _ in range(5)]
    B = np.array(rows); tint = np.array(tint); V, Fq, U = boxes(B); n = len(B); wm, rm = facade_mat(), tint_mat('city_roof'); hip = (B[:, 5] < 19) & (r.random(n) < .55); flat = ~hip; tl = np.array([lin(c)[:3] for c in ('#9c5a3c', '#a8684a', '#8a5138', '#7d6a5a')])[r.integers(0, 4, n)] * r.uniform(.8, 1.15, (n, 1)); gr = np.array([lin(c)[:3] for c in ('#8f887c', '#a39b8d', '#777067')])[r.integers(0, 3, n)]
    T_ = np.repeat(tint[:, None], 5, 1); T_[:, 4] = np.where(hip[:, None], tl, gr); soup('city', V, Fq.reshape(-1, 4), U, [wm, rm], np.tile([0, 0, 0, 0, 1], n), col, T_.reshape(-1, 3))
    # pitched roofs, with eaves
    H = B[hip]; k = len(H); c, s_ = np.cos(H[:, 6]), np.sin(H[:, 6]); w, d = H[:, 3] / 2 + .5, H[:, 4] / 2 + .5; z0 = H[:, 2] + H[:, 5] - .1; z1 = z0 + d * .62; q = np.stack([np.stack([-w, -d, z0], -1), np.stack([w, -d, z0], -1), np.stack([w, d, z0], -1), np.stack([-w, d, z0], -1), np.stack([-(w - d * .85), d * 0, z1], -1), np.stack([w - d * .85, d * 0, z1], -1)], 1); X = H[:, 0:1] + q[..., 0] * c[:, None] - q[..., 1] * s_[:, None]; Y = H[:, 1:2] + q[..., 0] * s_[:, None] + q[..., 1] * c[:, None]
    f = np.array([(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5, 5), (3, 0, 4, 4)]); me = bpy.data.meshes.new('roofs'); fs = [tuple(dict.fromkeys(int(v) + i * 6 for v in g)) for i in range(k) for g in f]; me.from_pydata(np.stack([X, Y, q[..., 2]], -1).reshape(-1, 3), [], fs); me.materials.append(rm); attr(me, 'tint', np.c_[np.repeat(tl[hip], 4, 0), np.ones(4 * k)], 'FLOAT_COLOR', 'FACE'); col.objects.link(bpy.data.objects.new('roofs', me))
    # parapets, stairs and machines on the flat roofs
    D = B[flat]; o = []; tc = []
    for b in D:
        zt = b[2] + b[5]; c, s_ = math.cos(b[6]), math.sin(b[6]); at = lambda x, y: (b[0] + x * c - y * s_, b[1] + x * s_ + y * c); o += [(*at(0, -b[4] / 2 + .15), zt, b[3], .3, .8, b[6]), (*at(0, b[4] / 2 - .15), zt, b[3], .3, .8, b[6]), (*at(-b[3] / 2 + .15, 0), zt, .3, b[4], .8, b[6]), (*at(b[3] / 2 - .15, 0), zt, .3, b[4], .8, b[6])]; tc += [(.5, .46, .4)] * 4
        for _ in range(int(r.integers(1, 5))): o.append((*at(r.uniform(-.3, .3) * b[3], r.uniform(-.3, .3) * b[4]), zt, r.uniform(1, 4), r.uniform(1, 3), r.uniform(.8, 2.6), b[6])); tc.append(np.array((.5, .47, .42)) * r.uniform(.6, 1.2))
    V, Fq, U = boxes(o); soup('roof_things', V, Fq.reshape(-1, 4), U, [rm], np.zeros(5 * len(o)), col, np.repeat(np.array(tc), 5, 0))
    V, Fq, U = boxes(yards); soup('yards', V, Fq.reshape(-1, 4), U, [rm], np.zeros(5 * len(yards)), col, np.tile(np.array(lin('#8f8676')[:3]), (5 * len(yards), 1))); cp = np.array([(.6, .6, .58), (.12, .12, .12), (.35, .35, .36), (.4, .1, .07), (.75, .73, .7)]); V, Fq, U = boxes(cars); soup('cars', V, Fq.reshape(-1, 4), U, [tint_mat('car', .35)], np.zeros(5 * len(cars)), col, np.repeat(cp[r.integers(0, 5, len(cars))], 5, 0))
    return np.array(trees)

CORE = (-100, 100, -100, 86)                                                        # here the garden's own ground lies; the hillside dips under it
def valley():
    """The hillside, the woods and the city round the house and its garden."""
    import land; from land import ss
    col = bpy.data.collections.new('valley'); bpy.context.scene.collection.children.link(col); r = np.random.default_rng(8); x0, x1, y0, y1 = CORE
    ax = lambda a, lo, hi, b, s, n: np.unique(np.r_[lo - (lo - a) * np.linspace(1, 0, n) ** 2.6, np.arange(lo, hi, s), hi + (b - hi) * np.linspace(0, 1, n) ** 2.6]); X, Y = np.meshgrid(ax(-6600, x0, 206, 6600, 3.0, 130), ax(-3600, -480, y1, 7000, 2.6, 150), indexing='ij'); Zz, dr = fields(X, Y); inside = (X > x0 + 1) & (X < x1 - 1) & (Y > y0 + 1) & (Y < y1 - 1); Zz = np.where(inside, Zz - 3, Zz)
    m = Mesh(); m.grid(np.stack([X, Y, Zz], -1), np.stack([X, Y], -1), hill_mat(), True); t = m.make('hillside', col); [attr(t.data, k, v) for k, v in (('droad', dr), ('city', ss(440, 480, -Y)), ('garden', 1 - ss(100, 300, np.hypot(X, Y + 10))))]
    te = bpy.data.objects['terrain']; bm = bmesh.new(); bm.from_mesh(te.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (x0 - 3 < f.calc_center_median().x < x1 + 3 and y0 - 3 < f.calc_center_median().y < y1 + 3)], context='FACES'); bm.to_mesh(te.data); bm.free()
    q = land.catmull([(27, -108), (19, -98), (15.5, -86), (15, -70.5)], 12); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([d[:, 1], -d[:, 0]], 1); m = Mesh(); g = [np.c_[q + n * w, height(q + n * w) + .07 - .05 * (abs(w) > 1.7)] for w in (-1.9, -1.0, 0, 1.0, 1.9)]; m.grid(np.stack(g, 1)[:, ::-1], np.stack([np.stack([np.arange(len(q)) * .9, np.full(len(q), w)], 1) for w in (-1.9, -1, 0, 1, 1.9)], 1)[:, ::-1], pbr('drive', 'gravel_floor_02', (2, 2), tint='#d8c4a4', val=1.3, sat=.6), True); m.make('drive', col)
    tr = city(col); cr = crowns(col)
    # woods on the hills, thinner where the meadows are; the real trees stand round the garden
    p = np.r_[np.c_[r.uniform(-1700, 1700, 110000), r.uniform(-470, 3000, 110000)], np.c_[r.uniform(-560, 560, 34000), r.uniform(-470, 460, 34000)]]; z, d2 = fields(p[:, 0], p[:, 1]); q = land.nz(p[:, 0], p[:, 1], .16, 3) + .5 * land.nz(p[:, 0], p[:, 1], .5, 1); inner = np.hypot((p[:, 0] - 5) / 146, p[:, 1] / 131) < 1 + .1 * land.nz(p[:, 0], p[:, 1], .9, 2); k = (q > -.25 + .5 * (p[:, 1] < -120)) & ~inner & (d2 > 9); p, z = p[k], z[k]; dd = np.hypot(p[:, 0], p[:, 1]); sc = r.uniform(3.4, 7.4, len(p)) * (1 + np.clip(dd / 1300, 0, 1.5))
    b = np.c_[r.uniform(-700, 700, 26000), r.uniform(-470, 560, 26000)]; zb, db = fields(b[:, 0], b[:, 1]); qb = land.nz(b[:, 0], b[:, 1], .35, 7); kb = (qb > .02) & ~((np.abs(b[:, 0] - 5) < 112) & (b[:, 1] > -108) & (b[:, 1] < 104)) & (db > 6); b, zb = b[kb], zb[kb]; p = np.r_[p, b]; z = np.r_[z, zb]; sc = np.r_[sc, r.uniform(.7, 1, len(b)) ** 3 * 3.6]
    tz = np.where(tr[:, 1] < -470, -62, 0); s_ = tr[:, 1] >= -470; tz[s_] = height(tr[s_, :2]); p = np.r_[np.c_[p, z - .4], np.c_[tr[:, :2], tz - .2]]; sc = np.r_[sc, tr[:, 2]]; n = len(p); scatter('crowns', cr, p, np.c_[np.zeros((n, 2)), r.uniform(0, 6.28, n)], sc, r.integers(0, 4, n), col); print('crowns', n, flush=True)
