"""The hill where the film begins: a dandelion before the camera, grass, poppies and daisies round it. And the dandelion itself, seed by seed."""
from base import *
import flora as fl, land
def clock_mats(M):
    if 'pappus' in M: return
    s = N('pappus'); M['pappus'] = s.done(s.n('AddShader', {0: s.n('MixShader', {0: .62, 1: s.n('BsdfDiffuse', {0: lin('#f1ece2')}).outputs[0], 2: s.n('BsdfTranslucent', {0: lin('#fbf6ec')}).outputs[0]}).outputs[0], 1: s.n('BsdfGlossy', {'Color': (.05, .05, .05, 1), 'Roughness': .35}).outputs[0]}).outputs[0])
    M['achene'] = plain('achene', '#7a5b38', .7); M['beak'] = plain('beak', '#c9bd9c', .6); M['dstem'] = fl.leafmat('dandelion_stem', '#8d9a5c', '#a98f6d', .3, .4, .2); M['bract'] = fl.leafmat('dandelion_bract', '#5f7a34', '#8a9a55', .3)
def seed(M, name, k=0, hairs=46):
    """One seed: the grain at the origin, its stalk along +z, and the parachute of fine hairs. Lengths in metres."""
    clock_mats(M); r = np.random.default_rng(k); c = bpy.data.collections.new(name); m = M3(); m.lathe((0, 0, 0), [(.00005, 0), (.0004, .0008), (.0005, .0022), (.0003, .0034), (.00008, .0040)], M['achene'], 7); top = .0128; m.tube([(0, 0, .0038), (.0001, 0, .008), (0, .0001, top)], .00006, M['beak'], 4)
    for i in range(hairs):
        a = i * 2.39996 + r.normal(0, .1); e = r.uniform(.10, .42); l = r.uniform(.0062, .0078); d = np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); Q = [np.array((0, 0, top)) + d * l * u + np.array((0, 0, .0012 * u * u)) for u in (0, .35, .7, 1)]; m.tube(Q, [.000034, .000030, .000025, .000014], M['pappus'], 3)
    m.cyl((0, 0, top - .0002), .0003, .0003, M['pappus'], n=6, bev=0); m.make(name, c); return c
def sphere(n, r=None, gap=()):
    """Even directions over a ball."""
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; q = np.sqrt(1 - z * z); return np.stack([q * np.cos(a), q * np.sin(a), z], 1)
def euler_to(d, roll):
    """Euler angles that turn +z to every direction of d, after a turn about itself."""
    d = d / np.linalg.norm(d, axis=1, keepdims=True); from mathutils import Vector, Quaternion; return np.array([(Vector(v).to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), float(q))).to_euler() for v, q in zip(d, roll)])
def clock(M, name, at, foot, scale=1., n=135, col=None, seeds=None, lost=0., k=0):
    """A whole seed head at `at` on a stem from `foot`. lost: the share of seeds that have gone, from one side."""
    clock_mats(M); r = np.random.default_rng(k); col = col or coll('meadow'); seeds = seeds or [seed(M, f'seed{i}', i) for i in range(3)]; D = sphere(n) + r.normal(0, .035, (n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); keep = (D[:, 2] > -.93)
    if lost: keep &= (D @ np.array((.7, .3, .65))) < 1 - 2 * lost
    D = D[keep]; at = np.array(at, 'f8'); scatter(name + '_seeds', seeds, at + D * .0036 * scale, euler_to(D, r.uniform(0, 6.28, len(D))), np.full(len(D), 1.12 * scale) * r.uniform(.96, 1.04, len(D)), r.integers(0, len(seeds), len(D)), col)
    m = M3(); m.lathe(tuple(at - (0, 0, .0045 * scale)), [(.0001, 0), (.0024 * scale, .0004), (.0042 * scale, .0022 * scale), (.0044 * scale, .0045 * scale), (.0030 * scale, .0072 * scale), (.0001, .0080 * scale)], M['beak'], 20); f = np.array(foot, 'f8'); t = np.linspace(0, 1, 26)[:, None]; mid = (f + at) / 2 + np.array((r.normal(0, .02), r.normal(0, .02), .05)) * scale + np.array((.045, .02, 0)); Q = (1 - t) ** 2 * f + 2 * t * (1 - t) * mid + t ** 2 * (at - (0, 0, .004 * scale)); m.tube(Q, np.linspace(.0021, .0013, 26) * scale, M['dstem'], 14)
    a = np.linspace(0, 6.28, 15)[:-1]; P = np.repeat((at - (0, 0, .0042 * scale))[None], 14, 0) + np.stack([np.cos(a), np.sin(a), 0 * a], 1) * .0022 * scale; fl.leaves(m, P, np.stack([np.cos(a) * .5, np.sin(a) * .5, -1 + .3 * np.sin(a * 5)], 1), .013 * scale, 'lance', M['bract'], r, .2, .3, .4); return fl.finish(m, name + '_stem', col)
def poppy(M, name, k, h=.42):
    r = np.random.default_rng(k); m = M3(); q = np.array((r.normal(0, .04), r.normal(0, .04), h)); m.tube([(0, 0, 0), q * .5 + (.015, 0, 0), q], [.0016, .0013, .0012], M['pstem'], 6)
    for i in range(4):
        a = i * math.pi / 2 + r.normal(0, .12); u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 11), indexing='ij'); R_ = .036 * (1 if i % 2 else .9); w = np.sin(np.pi * np.clip(u * .62 + .08, 0, 1)) ** .8; el = .35 + .75 * u; x = R_ * u * np.cos(el * .9); z_ = R_ * u * np.sin(el) * .9 + .0025 * np.sin(v * 9 + i) * u + .001 * i; y = R_ * w * v * .95; P = np.stack([q[0] + x * math.cos(a) - y * math.sin(a), q[1] + x * math.sin(a) + y * math.cos(a), q[2] + z_], -1); m.grid(P, np.stack([np.full(u.shape, .2 + .2 * i), u], -1), M['poppy'], True)
    m.lathe(tuple(q + (0, 0, .001)), [(.0001, 0), (.004, .001), (.0048, .005), (.0055, .008), (.0001, .009)], M['pcore'], 12); b = np.arange(26) * .2417; fl.leaves(m, q + np.stack([np.cos(b) * .006, np.sin(b) * .006, 0 * b + .008], 1), np.stack([np.cos(b), np.sin(b), .8 + 0 * b], 1), .009, 'lance', M['pcore'], r, .2); a = r.uniform(0, 6.28, 9); fl.leaves(m, np.stack([0 * a, 0 * a, r.uniform(.01, h * .45, 9)], 1), np.stack([np.cos(a), np.sin(a), .5 + 0 * a], 1), r.uniform(.05, .10, 9), 'lance', M['pleaf'], r, .4); return fl.finish(m, name)
def daisy(M, name, k, h=.26, n=5):
    r = np.random.default_rng(k); m = M3()
    for j in range(n):
        f = np.append(r.normal(0, .03, 2), 0); q = f + np.append(r.normal(0, .05, 2), h * r.uniform(.65, 1.1)); m.tube([f, (f + q) / 2 + np.append(r.normal(0, .01, 2), 0), q], [.0011, .001, .0008], M['pstem'], 5); a = np.arange(17) * 2 * np.pi / 17; u = np.append(r.normal(0, .3, 2), 1); u /= np.linalg.norm(u); e1 = np.cross(u, (1, 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); D = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2 + u * .12; V = q + D * .003; m2 = SH_petal(m, V, D, u, .0125, M['petal'], r); m.lathe(tuple(q - (0, 0, .001)), [(.0001, 0), (.0042, .0005), (.004, .0028), (.0001, .0042)], M['yolk'], 12)
    a = r.uniform(0, 6.28, 34); fl.leaves(m, np.stack([r.normal(0, .03, 34), r.normal(0, .03, 34), r.uniform(.01, h * .6, 34)], 1), np.stack([np.cos(a), np.sin(a), .8 + 0 * a], 1), r.uniform(.03, .06, 34), 'lance', M['pleaf'], r, .4); return fl.finish(m, name)
def SH_petal(m, P, D, up, s, mat, r):
    Q = np.array([(-.10, 0), (.10, 0), (.17, .6), (.10, .97), (-.10, .97), (-.17, .6)]); D = D / np.linalg.norm(D, axis=1, keepdims=True); X = np.cross(D, up); V = P[:, None] + s * (Q[None, :, :1] * X[:, None] + Q[None, :, 1:] * D[:, None]); n = len(P); m.__dict__.setdefault('leafy', []).append((V.reshape(-1, 3), np.arange(n * 6).reshape(n, 6), np.stack([np.repeat(r.random(n), 6), np.tile(Q[:, 1], n)], 1), mat))
def frame(cam, look):
    F = np.array(look, 'f8') - cam; F /= np.linalg.norm(F); R_ = np.cross(F, (0, 0, 1.)); R_ /= np.linalg.norm(R_); return F, R_, np.cross(R_, F)
EYE = np.array((66., -302., 0.)); LOOK = np.array((-14., 0., 33.)); EYE[2] = land.z(66., -302.) + .60
HEAD = (.40, -.105, .012)                                # where the dandelion is, seen from the camera: ahead, to the right, up
def build(M):
    col = coll('meadow'); clock_mats(M); R = np.random.default_rng(4); F, X, U = frame(EYE, LOOK)
    M['pstem'] = fl.leafmat('flower_stem', '#6d7d43', '#8a9458', .3); M['pleaf'] = fl.leafmat('flower_leaf', '#4b6429', '#87a04c', .4); M['pcore'] = plain('poppy_core', '#1d1a16', .8); M['petal'] = fl.leafmat('daisy_petal', '#ebe5d8', '#f7f3ea', .45, .5, .1); M['yolk'] = plain('daisy_core', '#d9a02c', .8, bump=.6)
    M['poppy'] = fl.leafmat('poppy_petal', '#b3261a', '#e2492c', .55, .5, .3); g1, g2, g3 = fl.leafmat('grass_a', '#46602a', '#86a04c'), fl.leafmat('grass_b', '#64743a', '#a8ab62'), fl.leafmat('grass_dry', '#a08c55', '#d3bf8b'); ear = fl.leafmat('grass_ear', '#b9a271', '#e2d2a4', .5)
    seeds = [seed(M, f'seed{i}', i) for i in range(4)]; p = EYE + F * HEAD[0] + X * HEAD[1] + U * HEAD[2]; g = lambda q: np.array((q[0], q[1], land.z(q[0], q[1]))); clock(M, 'hero', p, g(p + X * -.03 - F * .02), 1.30, 138, col, seeds, k=3); M['hero'] = p
    for i, (a, b, c, s) in enumerate(((1.05, .30, -.13, 1.), (1.6, -.78, -.26, 1.), (1.9, .86, -.30, .95), (2.4, .12, -.42, 1.), (3.1, -1.1, -.52, 1.05), (3.3, 1.55, -.55, 1.), (4.2, .5, -.8, 1.))): q = EYE + F * a + X * b; h = land.z(q[0], q[1]); q[2] = max(q[2] + c, h + .22); q[2] = min(q[2], h + .42); clock(M, f'clock{i}', q, g(q + R.normal(0, .02, 3)), s, 130, col, seeds, lost=.35 if i == 4 else 0, k=10 + i)
    tall = [fl.tuft(f'meadow{i}', i, [g1, g2, g1, g3][: 3 + i % 2], 60, .24 + .05 * i, .15, .0026, .05, (ear, .07, .06)) for i in range(4)]; low = [fl.tuft(f'sward{i}', 20 + i, [g1, g1, g2], 70, .11 + .03 * i, .08, .0024, .06) for i in range(3)]; dry = [fl.tuft(f'straw{i}', 30 + i, [g3, g3, g2], 46, .34 + .05 * i, .13, .0016, .04, (ear, .5, .09)) for i in range(2)]; pop = [poppy(M, f'poppy{i}', i, .27 + .04 * i) for i in range(4)]; dai = [daisy(M, f'daisy{i}', i, .19) for i in range(3)]
    dn = [center(model('dandelion_01', [f'dandelion_01_{k}_LOD0'])) for k in 'abc']; kinds = tall + low + dry + pop + dai + dn; w = np.array([.17, .16, .12, .05, .17, .15, .12, .016, .012, .006, .005, .005, .004, .009, .008, .007, .006, .006, .006]); w /= w.sum()
    # the nearer, the denser; a clear lane from the lens to the dandelion and to the complex
    n = 60000; d = .45 * (75 / .45) ** (R.random(n) ** .86); a = R.uniform(-.80, .80, n); f2, x2 = F[:2] / np.linalg.norm(F[:2]), X[:2]; q = EYE[:2] + (d * np.cos(a))[:, None] * f2 + (d * np.sin(a))[:, None] * x2; pk = R.choice(len(kinds), n, p=w); sc = R.uniform(.75, 1.2, n); hz = land.height(q[:, 0], q[:, 1])
    ahead, side = (q - EYE[:2]) @ f2, (q - EYE[:2]) @ x2; tallk = np.isin(pk, [0, 1, 2, 3, 7, 8, 9, 10, 11, 12]); near = ahead < 2.2; lane = np.abs(side - ahead * HEAD[1] / HEAD[0]) < .10 + .05 * ahead; pk = np.where(near & (lane | (ahead < .85)) & tallk, R.integers(4, 7, n), pk); sc = np.where(near & tallk & ~lane, sc * .8, sc); keep = ~((ahead < .7) & (np.abs(side) < .5) & (R.random(n) < .4)); q, pk, sc, hz = q[keep], pk[keep], sc[keep], hz[keep]; scatter('hill_meadow', kinds, np.c_[q, hz - .005], np.c_[R.normal(0, .10, (len(q), 2)), R.uniform(0, 6.28, len(q))], sc, pk, col); print('meadow', len(q))
