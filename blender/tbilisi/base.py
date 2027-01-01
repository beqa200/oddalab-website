"""What every part of the Tbilisi scene shares: paths, a fast mesh, the materials. Units are metres; x is east, y is north."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'src')]
import bpy, numpy as np
from lib import *
import lib
H, H0, W, CEIL = 3.45, 4.65, 3.5, 3.02                    # storey, ground floor, one bay of a facade, height of the rooms
BR, CO = .25, .075                                        # one brick with its joint: 46 courses make a storey, 14 bricks a bay

class M3(Mesh):
    """Mesh with quick sharp boxes. UVs are plain metres in the world, so that brick courses run on from box to box."""
    F = ((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)); X = ((1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1))
    def __init__(s): super().__init__(); s.fast = {}
    def bx(s, lo, hi, mat, skip=()):
        s.fast.setdefault(mat, []).append((*np.minimum(lo, hi), *np.maximum(lo, hi)))
    def bxs(s, A, mat):
        """Many boxes at once: rows of x0 y0 z0 x1 y1 z1"""
        A = np.asarray(A, 'f8').reshape(-1, 6); s.fast.setdefault(mat, []).extend(map(tuple, np.c_[np.minimum(A[:, :3], A[:, 3:]), np.maximum(A[:, :3], A[:, 3:])]))
    def make(s, name, col=None, auto=35):
        """Joins what add() collected and the quick boxes into one object."""
        V, LI, LN, UV, MI, SM = [], [], [], [], [], []; n = 0
        if s.v:
            V.append(np.concatenate(s.v)); LI.append(np.concatenate([np.array(f) for f in s.f])); LN.append(np.array([len(f) for f in s.f])); UV.append(np.concatenate([np.array(u, 'f8').reshape(-1, 2) for u in s.uv])); MI.append(np.array(s.m)); SM.append(np.array(s.sm, bool)); n = len(V[0])
        fc = np.array(s.F)[:, [0, 1, 2, 3]]; sel = np.array([[(i >> 2) & 1, (i >> 1) & 1, i & 1] for i in range(8)])   # corner i: bits are x y z
        fc = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); ax = np.array(s.X)
        for mat, B in s.fast.items():
            B = np.array(B); k = len(B); P = np.stack([B[:, None, :3], B[:, None, 3:]], 2)[:, 0]                          # k, 2, 3
            C = np.stack([P[:, sel[:, a], a] for a in range(3)], -1)                                                       # k, 8, 3
            V.append(C.reshape(-1, 3)); f = (fc[None] + (np.arange(k) * 8)[:, None, None]).reshape(-1, 4); LI.append((f + n).ravel()); LN.append(np.full(len(f), 4))
            q = C[:, fc]; u = np.stack([q[:, i][:, :, ax[i]] for i in range(6)], 1).reshape(-1, 2); UV.append(u); MI.append(np.full(len(f), s.mat(mat))); SM.append(np.zeros(len(f), bool)); n += 8 * k
        me = bpy.data.meshes.new(name); V = np.concatenate(V) if V else np.zeros((0, 3)); li = np.concatenate(LI).astype('i4'); ln = np.concatenate(LN)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', np.concatenate(MI).astype('i4')); sm = np.concatenate(SM); me.polygons.foreach_set('use_smooth', sm)
        for m in s.mats: me.materials.append(m)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(UV).astype('f4').ravel()); me.update(calc_edges=True); me.validate()
        if sm.any(): me.set_sharp_from_angle(angle=math.radians(auto))
        o = bpy.data.objects.new(name, me); (col or coll('scene')).objects.link(o); return o

# ---------- materials ----------
def ramp(s, f, cols, const=False):
    r = s.n('ValToRGB', {0: f}); e = r.color_ramp.elements; r.color_ramp.interpolation = 'CONSTANT' if const else 'LINEAR'; k = len(cols); e[0].color = lin(cols[0]); e[0].position = 0; e[1].color = lin(cols[-1]); e[1].position = (k - 1) / k if const else 1
    for i in range(1, k - 1): x = e.new(i / k if const else i / (k - 1)); x.color = lin(cols[i])
    return r.outputs[0]
def bricks(name, cols, mortar, L=BR, C=CO, bump=1., rough=.86, stain=.35, joint=.0055, soldier=0):
    """Facing brick, worked out brick by brick: every one has its own tone, its own face and sits a little in or out."""
    s = N(name); M_ = s.math; sp = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}); u, v = sp.outputs[0], sp.outputs[1]; y = M_('DIVIDE', v, C); row = M_('FLOOR', M_('ADD', y, 1e-4)); x = M_('ADD', M_('DIVIDE', u, L), M_('MULTIPLY', M_('FLOORED_MODULO', row, 2), .5)); cl = M_('FLOOR', x); fx, fy = M_('FRACT', x), M_('FRACT', y)
    ed = lambda f, k: M_('MULTIPLY', M_('MINIMUM', f, M_('SUBTRACT', 1, f)), k); d = M_('MINIMUM', ed(fx, L), ed(fy, C)); face = s.n('MapRange', {0: d, 1: joint * .55, 2: joint * 1.25}, interpolation_type='SMOOTHSTEP').outputs[0]
    wn = s.n('TexWhiteNoise', {'Vector': s.n('CombineXYZ', {0: cl, 1: row}).outputs[0]}, noise_dimensions='2D'); r1 = wn.outputs[0]; rc = s.n('SeparateColor', {0: wn.outputs[1]}); ob = s.n('TexCoord').outputs['Object']
    big = s.n('TexNoise', {'Vector': s.uv((.22, .09, 1)), 'Scale': 1., 'Detail': 5, 'Roughness': .6}).outputs[0]; fine = s.n('TexNoise', {'Vector': s.uv((60, 110, 1)), 'Scale': 1., 'Detail': 4, 'Roughness': .65}).outputs[0]
    c = ramp(s, r1, cols); c = s.n('HueSaturation', {'Color': c, 'Value': M_('MULTIPLY_ADD', rc.outputs[1], .22, .89), 'Saturation': M_('MULTIPLY_ADD', rc.outputs[2], .24, .88)}).outputs[0]; c = s.mix(1, c, s.n('HueSaturation', {'Color': (1, 1, 1, 1), 'Value': M_('MULTIPLY_ADD', fine, .55, .72)}).outputs[0], 'MULTIPLY')
    c = s.mix(face, lin(mortar), c); w = M_('MULTIPLY_ADD', M_('SUBTRACT', big, .5), stain * 2, 1); c = s.mix(1, c, s.n('CombineColor', {0: w, 1: w, 2: M_('MULTIPLY_ADD', w, .97, .03)}).outputs[0], 'MULTIPLY')
    h = M_('ADD', M_('MULTIPLY', face, M_('MULTIPLY_ADD', rc.outputs[0], .5, .7)), M_('MULTIPLY', fine, .22)); b = s.n('Bump', {'Height': h, 'Strength': .75 * bump, 'Distance': .006}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': M_('MULTIPLY_ADD', fine, .2, rough - .1), 'Normal': b, 'Specular IOR Level': .28}).outputs[0])
def plaster(name, col, dirt=.25, rough=.9, bump=.3, scale=1., var=0.):
    """Render on a wall: slow stains, runs of rain from above, a fine grain. var: each house has its own shade."""
    s = N(name); M_ = s.math; big = s.n('TexNoise', {'Vector': s.uv((.35 * scale, .10 * scale, 1)), 'Scale': 1., 'Detail': 6, 'Roughness': .62}).outputs[0]; run = s.n('TexNoise', {'Vector': s.uv((2.2, .12, 1)), 'Scale': 1., 'Detail': 5}).outputs[0]; fine = s.n('TexNoise', {'Vector': s.uv((40, 40, 1)), 'Scale': 1., 'Detail': 3}).outputs[0]
    k = M_('ADD', M_('MULTIPLY_ADD', M_('SUBTRACT', big, .5), dirt * 1.7, 1), M_('MULTIPLY', M_('SUBTRACT', run, .5), dirt)); c = lin(col)
    if var: o = s.n('ObjectInfo').outputs['Random']; c = s.n('HueSaturation', {'Color': c, 'Hue': M_('MULTIPLY_ADD', o, var * .12, .5 - var * .06), 'Saturation': M_('MULTIPLY_ADD', M_('FRACT', M_('MULTIPLY', o, 7.7)), var * .8, 1 - var * .4), 'Value': M_('MULTIPLY_ADD', M_('FRACT', M_('MULTIPLY', o, 31.3)), var * .5, 1 - var * .25)}).outputs[0]
    c = s.mix(1, c, s.n('CombineColor', {0: k, 1: k, 2: M_('MULTIPLY_ADD', k, 1.05, -.05)}).outputs[0], 'MULTIPLY'); return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': .25, 'Normal': s.n('Bump', {'Height': fine, 'Strength': bump, 'Distance': .003}).outputs[0]}).outputs[0])
def tin(name, cols, rust=.5, seam=.55):
    """A roof of folded sheet metal, as on the old houses: standing seams, patches, rust. UV: along the eave, up the slope."""
    s = N(name); M_ = s.math; sp = s.n('SeparateXYZ', {0: s.n('TexCoord').outputs['UV']}); u, v = sp.outputs[0], sp.outputs[1]; x = M_('DIVIDE', u, seam); f = M_('FRACT', x); o = s.n('ObjectInfo').outputs['Random']; e = M_('MULTIPLY', M_('MINIMUM', f, M_('SUBTRACT', 1, f)), seam); rib = s.n('MapRange', {0: e, 1: .012, 2: .03}).outputs[0]
    wn = s.n('TexWhiteNoise', {'Vector': s.n('CombineXYZ', {0: M_('FLOOR', x), 1: M_('FLOOR', M_('DIVIDE', v, 1.9)), 2: M_('MULTIPLY', o, 91)}).outputs[0]}).outputs[0]; big = s.n('TexNoise', {'Vector': s.n('TexCoord').outputs['Object'], 'Scale': .55, 'Detail': 8, 'Roughness': .68}).outputs[0]
    c = ramp(s, o, cols, True); c = s.n('HueSaturation', {'Color': c, 'Value': M_('MULTIPLY_ADD', wn, .35, .80)}).outputs[0]; rs = s.n('MapRange', {0: big, 1: .62 - .25 * rust, 2: .72 - .15 * rust}).outputs[0]; c = s.mix(M_('MULTIPLY', rs, .85), c, ramp(s, big, ['#3d2a1f', '#6d3f27', '#8c5a38'])); c = s.mix(M_('MULTIPLY', M_('SUBTRACT', 1, rib), .5), c, (.03, .025, .02, 1))
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': M_('MULTIPLY_ADD', rs, .4, .42), 'Metallic': M_('MULTIPLY', M_('SUBTRACT', 1, rs), .55), 'Normal': s.n('Bump', {'Height': M_('SUBTRACT', 1, rib), 'Strength': 1., 'Distance': .03}).outputs[0]}).outputs[0])
def wood(name, base='oak_veneer_01', tint='#c9a27c', size=.9, sat=.9, val=.9, rough=.55, rot=0): return pbr(name, base, (size, size), rot=rot, tint=tint, sat=sat, val=val, rmul=1.15, nrm=.7, spec=.35)

def materials():
    import complex as cx
    M = {}
    M['terra'] = bricks('brick_terra', ['#7e4b3a', '#87523e', '#8f5943', '#96614a', '#835040', '#9c6950'], '#9c8d7e', stain=.22)
    M['sand'] = bricks('brick_sand', ['#b9a78e', '#c1b098', '#c9b9a2', '#b5a289', '#cfc0aa', '#ad9a81'], '#c4b8a6', stain=.20)
    M['white'] = bricks('brick_white', ['#d3ccc0', '#dad4c9', '#e1dbd1', '#cec6b9', '#e5e0d7', '#d6cfc3'], '#cbc4b8', stain=.18)
    M['old'] = bricks('brick_old', ['#7a4a35', '#9a6446', '#ad7d5b', '#8b5a42', '#b99070', '#6d4636'], '#b3a48f', L=.23, C=.055, stain=.55, joint=.009)
    M['slab'] = plaster('slab', '#d9d0c1', .16); M['conc'] = plaster('concrete', '#a9a196', .3, bump=.5); M['dark'] = plain('frame_dark', '#2a2522', .42, .75); M['rail'] = plain('rail_iron', '#26231f', .45, .8)
    M['timber'] = wood('timber', tint='#b59a80', val=.74, sat=.62); M['timberd'] = wood('timber_dark', 'smoked_walnut_veneer', '#b39a82', 1.1, .62, .95); M['soffit'] = wood('soffit', tint='#c9ab8a', val=.9, sat=.7, rot=math.pi / 2)
    M['zinc'] = plain('zinc', '#8d8b86', .45, .7); M['roofing'] = pbr('roof_felt', 'bitumen', (3, 3), val=1.5, sat=.5); M['gravel'] = pbr('roof_gravel', 'gravel_floor_02', (1.7, 1.7), val=1.0, sat=.7, nrm=1.2)
    M['rooms'] = cx.roomglass('rooms', .46, 5.0, CEIL, 5.4, 1.0, f0=.085, curtain_=.45); M['roomsc'] = cx.roomglass('rooms_curtains', 1., 5.0, CEIL, 5.4, .8, f0=.07, curtain_=2.); M['rooms2'] = cx.roomglass('rooms_city', .36, 3.4, 2.7, 4.2, .85, f0=.08, curtain_=.6); M['shop'] = cx.roomglass('shops', .96, 7.0, 3.9, 6.5, 1.6, curtain_=0, f0=.06)
    M['glass'] = glass(); M['strip'] = emit('strip', '#ffdcb0', 12); M['strip']['lamp'] = 12.; M['bulb'] = emit('bulb', '#ffe2b8', 10); M['bulb']['lamp'] = 10.
    for k in ('strip', 'bulb'): M[k].cycles.emission_sampling = 'NONE'
    M['tin'] = tin('tin', ['#8f8b84', '#6f5140', '#a29d94', '#7b3b2c', '#8a8378', '#5f6a5c', '#b0a99d', '#7a5a45'], .5); M['cone'] = tin('cone_roof', ['#76705f'], .1, .5)
    import props; props.materials(M); return M
