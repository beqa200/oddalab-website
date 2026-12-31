"""What moves in the film, for every picture: the dandelion on its stem, in flight and when it bursts, the meadow in the gust, the sheers and the
lamps in the draught, the lamps that come on room by room. shoot.py calls setup() once and apply(f) before each picture; f['s'] is the place on the way.
Everything follows from that place alone: scrolled back, the seeds return to where they came from."""
import math, numpy as np, bpy
import flight as fl
F = fl.F; T0 = float(fl.seconds(fl.BURST)); N = 760; NH = 170; AWAY = 14.75; K = 1.12 * 1.30; DT = 1 / 60; ST = {}; PAGE = (-19.70, 6.482, F + .842)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def euler(d, roll):
    """Turns +z to d after a turn about itself, as Euler angles."""
    from mathutils import Vector, Quaternion
    return np.array([(Vector(v).to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), float(q))).to_euler() for v, q in zip(d, roll)], 'f4')
def turn(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); C = 1 - c; return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def ball(n, k=3):
    r = np.random.default_rng(k); i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; q = np.sqrt(1 - z * z); D = np.stack([q * np.cos(a), q * np.sin(a), z], 1) + r.normal(0, .035, (n, 3)); return unit(D)
def swirl(p, t, k=0):
    """Air that turns: a sum of waves whose sideways flow has neither source nor sink."""
    v = np.zeros_like(p); r = np.random.default_rng(90 + k)
    for i in range(7):
        w = r.normal(0, 1, 3); w /= np.linalg.norm(w); f = r.uniform(1.6, 6.5); a = np.cross(w, r.normal(0, 1, 3)); a /= np.linalg.norm(a); v += a * np.sin((p @ w) * f + r.uniform(0, 6.28) + t * r.uniform(.6, 2.2))[:, None] / (1 + .25 * f)
    return v * .8
def drop(ct):
    """How far the head has fallen: robbed of most of its seeds it no longer floats. It must be gone before the cloud opens, nothing of it may be left to see."""
    f = max(0., ct - 1.10); return np.array((-.05 * f, .10 * f, -.9 * f - 4.9 * f * f))
def head_turn(t):
    """How the ball turns in the air while it flies."""
    return turn((.2, .1, .97), .35 * t + .25 * math.sin(.7 * t)) @ turn((1, 0, 0), .16 * math.sin(.9 * t)) @ turn((0, 1, 0), .14 * math.sin(1.13 * t + 1))
def burst(floor, eye):
    """The way of every seed from the moment the head opens, 60 steps a second. floor(x, y): the height of what lies under it; eye(t): where the camera is.
    The draught comes from the balcony door: it carries most of them across the room, some straight at the visitor, and turns others in the air."""
    r = np.random.default_rng(8); D = np.r_[ball(NH), unit(r.normal(0, 1, (N - NH, 3)))]; R = head_turn(T0); d = D @ R.T; E0 = eye(1.); to = unit(E0 - np.array(fl.D0)); door = unit(np.array((.30, .92, .05)))
    m = r.choice(3, N, p=(.42, .36, .22)); W = np.where((m == 0)[:, None], door, np.where((m == 1)[:, None], unit(to * .8 + door * .45), unit(door * .2 - to * .3 + np.array((0, 0, .5))))); W = unit(W + r.normal(0, .24, (N, 3)))
    # the side the wind meets first opens first, then one after the other; those from within follow
    open_ = np.empty(N); o = d[:NH] @ -door; open_[:NH] = 1.30 * (np.argsort(np.argsort(-o + r.normal(0, .30, NH))) / NH) ** .8; open_[NH:] = .22 + 1.45 * np.sort(r.random(N - NH)) ** .85; n = int(16 / DT); P, A = np.empty((n, N, 3), 'f4'), np.empty((n, N, 3), 'f4'); roll = r.uniform(0, 6.28, N); spin = r.normal(0, .9, N); big = np.zeros((n, N), 'f4')
    p = np.zeros((N, 3)); v = np.zeros((N, 3)); down = np.zeros(N, bool); a = d.copy(); fall = r.uniform(.05, .13, N); push = r.uniform(.35, 1.5, N); own = unit(np.c_[r.normal(0, 1, (N, 2)), np.zeros(N)]) * (np.abs(r.normal(0, .55, N))[:, None]); rock = r.uniform(.8, 2.6, N); wide = r.uniform(.15, .75, N); lie = unit(np.c_[r.normal(0, 1, (N, 2)), r.uniform(.12, .5, N)])
    for i in range(n):
        t = i * DT; H = fl.at(fl.HEAD, place(T0 + t)) + drop(t); free = t > open_; age = np.clip(t - open_, 0, None); p[~free] = H + d[~free] * .0036 * K; a[~free] = d[~free]
        gust = .40 * np.exp(-(age / 1.5) ** 2) + .055; w = W * (gust * push)[:, None] + swirl(p, t) * (.13 + .16 * np.exp(-age * .5))[:, None] + unit(p - H + 1e-6) * (.34 * np.exp(-age * 3.6))[:, None]; w[:, 2] -= fall * (1 - np.exp(-age * .55)) - .03 * np.exp(-age)
        c = p - eye(t); q = np.linalg.norm(c, axis=1); near = np.clip((.20 - q) / .12, 0, 1); side = c.copy(); side[:, 2] *= .7; w += unit(side) * (near * 1.3)[:, None]          # past the lens, not into it
        go = free & ~down; v[go] += (w[go] - v[go]) * (DT / (.10 + .05 * push[go]))[:, None]; p[go] += v[go] * DT; p[:, 0] = np.clip(p[:, 0], -24.0, -14.2); p[go, 1] = np.maximum(p[go, 1], .55); p[:, 1] = np.minimum(p[:, 1], 6.85)
        h = floor(p[:, 0], p[:, 1]); hit = go & (p[:, 2] < h + .006); p[hit, 2] = h[hit] + .006; down |= hit; v[down] = 0
        up = unit(np.array((0, 0, 1.)) + own + (w - v) * 1.6 + v * 2.2 + np.stack([wide * np.sin(rock * t + roll), wide * np.cos(rock * .83 * t + roll * 2), 0 * roll], 1)); k = np.where(down, .06, np.where(free, .07, 0))[:, None]; a = unit(a + (np.where(down[:, None], lie, up) - a) * k)
        P[i], A[i] = p, a; big[i] = np.where(np.arange(N) < NH, 1, np.clip(age / .10, 0, 1))
    return dict(P=P, A=A, open=open_, roll=roll, spin=spin, D=D, big=big)
_s = np.linspace(0, fl.END, 9000); _t = fl.seconds(_s)
def place(t): return float(np.interp(t, _t, _s))
def cloud(name, n):
    from lib import scatter, coll
    seeds = [bpy.data.collections[f'seed{i}'] for i in range(8)]; pick = np.where(np.arange(n) < NH, np.arange(n) % 4, np.arange(n) * 5 % 8); return scatter(name, seeds, np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n), pick, coll('film'))
def lay(o, P, E, sc):
    me = o.data; me.vertices.foreach_set('co', np.asarray(P, 'f4').ravel()); me.attributes['rot'].data.foreach_set('vector', np.asarray(E, 'f4').ravel()); me.attributes['sc'].data.foreach_set('value', np.asarray(sc, 'f4')); me.update()
def setup():
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    O = bpy.data.objects
    if 'hero_seeds' in O: O['hero_seeds'].hide_render = O['hero_seeds'].hide_viewport = True
    if 'seed0' in bpy.data.collections:
        ST['seeds'] = cloud('film_seeds', N)
        from base import M3, lin; from lib import coll
        m = M3(); mt = O['hero_stem'].data.materials; g = lambda k: next(q for q in mt if q.name.startswith(k)); s = 1.3; m.lathe((0, 0, -.0045 * s), [(.0001, 0), (.0024 * s, .0004), (.0042 * s, .0022 * s), (.0044 * s, .0045 * s), (.0030 * s, .0072 * s), (.0001, .0080 * s)], g('beak'), 20); t = np.linspace(0, 1, 14); m.tube(np.stack([.010 * t ** 2, .004 * t ** 2, -.004 * s - .062 * t], 1), np.linspace(.0014, .0011, 14) * s, g('dandelion_stem'), 10)
        import flora; a = np.linspace(0, 6.28, 15)[:-1]; flora.leaves(m, np.array((0, 0, -.0042 * s)) + np.stack([np.cos(a), np.sin(a), 0 * a], 1) * .0022 * s, np.stack([np.cos(a) * .5, np.sin(a) * .5, -1 + .3 * np.sin(a * 5)], 1), .013 * s, 'lance', next(q for q in mt if 'bract' in q.name), np.random.default_rng(0), .2, .3, .4); ST['core'] = flora.finish(m, 'film_core', coll('film')); ST['core'] = bpy.data.objects['film_core']      # what holds the seeds goes with them, the stem stays
        st = O['hero_stem']; v = np.empty(len(st.data.vertices) * 3, 'f4'); st.data.vertices.foreach_get('co', v); ST['stem'] = (st, v.reshape(-1, 3).copy()); k = np.zeros(len(st.data.vertices), bool); [k.__setitem__(list(q.vertices), True) for q in st.data.polygons if not mt[q.material_index].name.startswith('dandelion_stem')]; ST['knob'] = k, v.reshape(-1, 3)[~k][np.argmax(v.reshape(-1, 3)[~k][:, 2])]
    if 'hill_meadow' in O: me = O['hill_meadow'].data; r = np.empty(len(me.vertices) * 3, 'f4'); me.attributes['rot'].data.foreach_get('vector', r); c = np.empty_like(r); me.vertices.foreach_get('co', c); ST['meadow'] = (me, r.reshape(-1, 3).copy(), c.reshape(-1, 3).copy()); ST['calm'] = None
    ST['plants'] = []
    for k, q in LEAVES.items():
        if k in O: me = O[k].data; v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); a = -2.1 if k.startswith('pach') else 0.; ST['plants'].append((me, v, q, (.31 * math.cos(a) - .95 * math.sin(a), .31 * math.sin(a) + .95 * math.cos(a))))
    ST['pages'] = []
    if 'home' in bpy.data.objects or 'pachira_aquatica_01_leaves_d' in O:
        from lib import coll
        for i in range(3):
            me = bpy.data.meshes.new(f'film_page{i}'); me.from_pydata([(0, 0, 0)] * 28, [], [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(13)]); me.materials.append(next(m for m in bpy.data.materials if m.name.startswith('ivory'))); me.polygons.foreach_set('use_smooth', [True] * 13); o = bpy.data.objects.new(f'film_page{i}', me); o.location = PAGE; coll('film').objects.link(o); ST['pages'].append(o)
    # the heights of what stands in the living room, for the seeds to settle on
    V, Q, n = [], [], 0; dg = bpy.context.evaluated_depsgraph_get()
    for i in dg.object_instances:
        o = i.object
        if o.type != 'MESH' or o.name.startswith(('film', 'sheer', 'pendant', 'curtain', 'hill', 'lawn')): continue
        b = np.array([i.matrix_world @ Vector(c) for c in o.bound_box]); lo, hi = b.min(0), b.max(0)
        if hi[0] < -24.2 or lo[0] > -14 or hi[1] < .3 or lo[1] > 7 or hi[2] < F - .1 or lo[2] > F + 1.4: continue
        me = o.data; v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); M = np.array(i.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); c = v[t].mean(1); k = (c[:, 0] > -24.3) & (c[:, 0] < -13.9) & (c[:, 1] > .2) & (c[:, 1] < 7.1) & (c[:, 2] > F - .05) & (c[:, 2] < F + 1.45); V.append(v); Q.append(t[k] + n); n += len(v)
    if V:
        T = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(Q).tolist()); xs, ys = np.arange(-24.1, -14.05, .06), np.arange(.4, 7.0, .06); G = np.full((len(xs), len(ys)), F)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys): h = T.ray_cast(Vector((x, y, F + 1.35)), Vector((0, 0, -1)), 1.5)[0]; G[i, j] = h.z if h else F
    else: xs, ys, G = np.array([0., 1.]), np.array([0., 1.]), np.full((2, 2), F)
    fx = lambda x, y: G[np.clip(np.round((x - xs[0]) / (xs[1] - xs[0])).astype(int), 0, len(xs) - 1), np.clip(np.round((y - ys[0]) / (ys[1] - ys[0])).astype(int), 0, len(ys) - 1)]; ST['fly'] = burst(fx, lambda t: fl.at(fl.PATH, place(T0 + t))[:3]); print('film: seeds', N, 'down after', int((ST['fly']['P'][-1, :, 2] < fx(*ST['fly']['P'][-1, :, :2].T) + .01).sum()), flush=True)
    import home as hm; ST['hm'] = hm; ST['sheers'] = [(k, O[k]) for k in hm.SHEERS if k in O]; ST['pend'] = [O[f'pendant{i}'] for i in range(3) if f'pendant{i}' in O]; ST['rooms'] = [(o, o['room']) for o in O if o.type == 'LIGHT' and 'room' in o]; ST['mats'] = [(m, m['room']) for m in bpy.data.materials if 'room' in m]
def wind(s):
    """How strong the draught is in the home, from 0 to 1: it lives while the dandelion comes, blows when it bursts, and dies down."""
    t = float(fl.seconds(s)) - T0; return .42 + .75 * float(np.exp(-((t - .3) / 1.4) ** 2)) - .22 * float(fl.smooth(3, 7, t))
def meadow(s):
    me, r0, c = ST['meadow']
    if s > 3.2 and ST['calm'] is not None: return
    ST['calm'] = True if s > 3.2 else None; t = float(fl.seconds(s)); d = np.array((-.26, .966)); x = (c[:, :2] - np.array(fl.EYE[:2])) @ d; y = (c[:, :2] - np.array(fl.EYE[:2])) @ np.array((.966, .26)); front = np.clip((s - fl.GUST) * 16 - x * .35 + 1.2, 0, 1); g = front * front * (3 - 2 * front) * math.exp(-max(0, s - 1.1) * .9)
    a = .05 + .30 * g; w = a * (.75 + .5 * np.sin(x * 1.3 - 3.4 * t + .8 * np.sin(y * .7)) + .22 * np.sin(x * 4.1 - 7 * t + y * 1.7)); k = np.stack([-d[1] * w, d[0] * w], 1); z = r0[:, 2]; co, si = np.cos(z), np.sin(z); q = r0.copy(); q[:, 0] += k[:, 0] * co + k[:, 1] * si; q[:, 1] += -k[:, 0] * si + k[:, 1] * co; me.attributes['rot'].data.foreach_set('vector', q.astype('f4').ravel()); me.update()
def dandelion(s):
    t = float(fl.seconds(s)); H = fl.at(fl.HEAD, s).copy(); st, rest = ST['stem']; off = float(fl.smooth(fl.LIFT, fl.LIFT + .1, s)); sw = .0
    # on its stem it leans with the wind; when the head has gone the stem swings back
    g = float(fl.smooth(fl.GUST - .10, fl.LIFT, s)); lean = np.array((-.26, .966, -.10)) * (.004 * math.sin(1.7 * t) + .036 * g) if s < fl.LIFT else np.array((-.26, .966, -.06)) * .036 * math.exp(-(s - fl.LIFT) * 5) * math.cos((s - fl.LIFT) * 26)
    if s < 3: z = rest[:, 2]; k = np.clip((z - z.min()) / (z.max() - z.min()), 0, 1) ** 1.8; v = rest + k[:, None] * lean; v[ST['knob'][0]] = np.where(s > fl.LIFT, ST['knob'][1] + lean, v[ST['knob'][0]]); st.data.vertices.foreach_set('co', v.astype('f4').ravel()); st.data.update()
    H0 = np.array(fl.HEAD[0]); H = H + (lean * (1 - off) if s < fl.LIFT + .1 else 0); fly = ST['fly']; ct = t - T0
    if ct <= 0:
        a = (0 if s < fl.LIFT else 1); R = head_turn(t) if s > fl.LIFT + 1 else np.eye(3) * (1 - fl.smooth(fl.LIFT, fl.LIFT + 1, s)) + head_turn(t) * fl.smooth(fl.LIFT, fl.LIFT + 1, s); D = fly['D'][:NH] @ np.asarray(R).T; r = np.random.default_rng(5); w = r.uniform(0, 6.28, (NH, 2)); am = .02 + .07 * g; D = unit(D + am * np.stack([np.sin(4.1 * t + w[:, 0]), np.sin(3.3 * t + w[:, 1]), 0 * w[:, 0]], 1)); P = np.zeros((N, 3)); E = np.zeros((N, 3)); sc = np.zeros(N); P[:NH] = H + D * .0036 * K; P[NH:] = H; E[:NH] = euler(D, fly['roll'][:NH]); sc[:NH] = K; core = 1.
    else:
        i = min(ct / DT, len(fly['P']) - 1.001); j = int(i); q = i - j; P = fly['P'][j] * (1 - q) + fly['P'][j + 1] * q; A = unit(fly['A'][j] * (1 - q) + fly['A'][j + 1] * q); E = euler(A, fly['roll'] + fly['spin'] * np.clip(ct - fly['open'], 0, 9)); sc = K * (fly['big'][j] * (1 - q) + fly['big'][j + 1] * q); H = H + drop(ct); core = float(H[2] > F + .02)       # the bare head has dropped out of the picture while the cloud was thick
    lay(ST['seeds'], P, E, sc); o = ST['core']; R = head_turn(t); o.location = H; o.rotation_euler = (.30 * math.sin(.8 * t), .30 * math.sin(.66 * t + 1), .3 * t); o.scale = (1.,) * 3; o.hide_render = not (fl.LIFT < s and core > .5); ST['seeds'].hide_render = s > AWAY
LEAVES = dict(pachira_aquatica_01_leaves_d=(.050, .011, 1.65), pachira_aquatica_01_bark_d=(.050, .011, 1.65), geran0=(.016, .006, .45), geran1=(.016, .006, .45), laven=(.030, .007, .42))      # how far the top of a plant leans in the draught, how far its leaves tremble, its height
def plants(b, t):
    """The leaves in the draught: every point moves by where it is, so what hangs together stays together."""
    for me, v, (lean, tr, h), d in ST['plants']:
        k = np.clip(v[:, 2] / h, 0, 1.1) ** 1.4; ph = v @ np.array((13., 10., 8.)); r = np.hypot(v[:, 0], v[:, 1]) / h; q = v.copy(); w = lean * b * k * (.62 + .38 * np.sin(1.9 * t + 2 * v[:, 2])); q[:, 0] += d[0] * w; q[:, 1] += d[1] * w; u = tr * b * b * np.clip(.25 + 2.2 * r, 0, 1.4) * k ** .5
        q[:, 2] += u * np.sin(6.1 * t + ph); q[:, 0] += .6 * u * np.sin(4.7 * t + ph * .8 + 1); q[:, 1] += .6 * u * np.sin(5.3 * t + ph * .9 + 2); me.vertices.foreach_set('co', q.astype('f4').ravel()); me.update()
def pages(s, b, t):
    """The music on the piano: as the draught comes in one page turns, the others lift and settle."""
    for i, o in enumerate(ST['pages']):
        turn_ = float(fl.smooth(9.35 + .12 * i, 10.15 + .12 * i, s)) if i < 1 else 0.; a = (.10 + .05 * i) + b * (.16 + .10 * math.sin(2.3 * t + 1.7 * i)) + turn_ * (math.pi - .34); curl = .9 * math.sin(math.pi * min(1, turn_)) - .35 * b * (1 - 2 * turn_) * (1 + .4 * math.sin(3.7 * t + i)); u = np.linspace(0, 1, 14); th = a + curl * (u - .5) * np.sin(np.pi * np.clip(u, 0, 1)) ** .3; du = .215 / 13; x = np.r_[0, np.cumsum(np.cos(th[:-1]) * du)]; y = np.r_[0, np.cumsum(np.sin(th[:-1]) * du)]
        P = np.empty((14, 2, 3), 'f4'); P[..., 0] = x[:, None]; P[..., 1] = -np.maximum(y, .0006 * (3 - i))[:, None]; P[..., 2] = (0, .285); o.data.vertices.foreach_set('co', P.ravel()); o.data.update()
OWN = ('seed', 'film_seeds', 'film_core')
def flying(f):
    """What gets its own pass in this picture, and the part of the picture it is in: x0, y0, x1, y1 in pixels from the top left, and how far away it reaches."""
    if 'seeds' not in ST or f['s'] > AWAY: return None
    O = [o for o in (ST['seeds'], ST['core']) if not o.hide_render]; me = ST['seeds'].data; P = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); k = np.empty(len(P), 'f4'); me.attributes['sc'].data.foreach_get('value', k); P = P[k > 0]; R = np.full(len(P), .034)
    c = np.array(f['pos']); d = unit(np.array(f['look']) - c); r = unit(np.cross(d, (0, 0, 1.))); u = np.cross(r, d); q = P - c; z = q @ d; k = z > .03; z = z[k]; t = math.tan(math.radians(f['fov'] / 2)); W, H = f['w'], f['h']; x = W / 2 * (1 + (q[k] @ r) / z / t); y = H / 2 - W / 2 * (q[k] @ u) / z / t; e = R[k] / z / t * W / 2 * 1.1 + 4; on = (x + e > 0) & (x - e < W) & (y + e > 0) & (y - e < H)
    if not on.any(): return None
    x, y, e, z = x[on], y[on], e[on], z[on]; far = float((z * np.hypot(1, t * math.hypot(1, H / W))).max()) + .05; return O, (int(max(0, (x - e).min())), int(max(0, (y - e).min())), int(min(W, (x + e).max() + 1)), int(min(H, (y + e).max() + 1))), far
def apply(f):
    s = f['s']
    if 'meadow' in ST: meadow(s)
    if 'seeds' in ST: dandelion(s)
    b = wind(s); t = float(fl.seconds(s)); plants(b, t); pages(s, b, t); out = float(fl.smooth(18.2, 19.7, s))
    for k, o in ST['sheers']:
        P, pitch, wave, way, seed = ST['hm'].SHEERS[k]; bl = dict(sheer_a=.95, sheer_b=1.0, sheer_bed=.7)[k] * (b if k != 'sheer_bed' else .25 + .55 * out); G = ST['hm'].folds(P, F + .02, ST['hm'].C - .27, pitch, wave, bl, way if k != 'sheer_bed' else (.25, -1 if False else 1), seed, t)[0]; o.data.vertices.foreach_set('co', G.reshape(-1, 3).astype('f4').ravel()); o.data.update()
    for i, o in enumerate(ST['pend']): o.rotation_euler = (-.05 * b * math.sin(2.3 * t + i), .06 * b * math.sin(2.5 * t + .7 * i), 0)
    on = f.get('on', {}); inner = f.get('inner', 1.)
    for o, r in ST['rooms']: o['on'] = on.get(r, 1.) * inner
    for m, r in ST['mats']: m['on'] = on.get(r, 1.) * inner
