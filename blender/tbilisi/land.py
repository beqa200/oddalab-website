"""The ground: the slope the complex stands on, the valley, the hill the film begins on, the river, and the ridges round the city."""
from base import *
import flora as fl
CAM = (66., -302.)                                        # the place on the hill where the film begins
K = np.array([(0, 30, 3.2), (-40, 22, -.5), (52, 12, 4), (70, -30, 4), (-62, -25, -5.5), (-72, -62, -10), (-15, -66, -7), (20, -66, -7), (55, -66, -5), (-15, -100, -11.5), (30, -96, -11), (82, -92, -5), (0, -150, -18), (60, -165, -17), (-80, -150, -23), (120, -140, -9),
 (66, -302, 36), (90, -335, 43), (40, -318, 35), (64, -284, 33.2), (58, -262, 24), (50, -238, 7), (42, -212, -6), (38, -190, -14), (10, -290, 20), (-60, -300, 4), (-150, -320, -14), (130, -290, 36), (160, -230, 17), (220, -250, 24), (150, -360, 50), (0, -400, 40), (-200, -100, -30), (-300, -200, -39), (-300, 0, -26), (-200, 100, -8), (0, 120, 11), (150, 100, 20), (300, 0, 26), (300, -150, 22), (0, 300, 28), (-300, 300, 8), (300, 300, 44),
 (0, 600, 58), (-330, 520, 46), (-420, 640, 40), (400, 600, 84), (-600, 0, -42), (-600, -400, -44), (-400, -520, -42), (0, -600, 70), (300, -500, 80), (600, 0, 62), (600, 600, 120), (-700, 500, 20), (-900, -100, -30), (-800, -800, -20)], 'f8')
def _tps(d): return np.where(d > 0, d * d * np.log(np.maximum(d, 1e-9)), 0)
_S = 100.; _P = K[:, :2] / _S; _A = np.zeros((len(K) + 3,) * 2); _A[:len(K), :len(K)] = _tps(np.linalg.norm(_P[:, None] - _P[None], axis=-1)) + np.eye(len(K)) * .02; _A[:len(K), len(K):] = np.c_[np.ones(len(K)), _P]; _A[len(K):, :len(K)] = _A[:len(K), len(K):].T; _w = np.linalg.solve(_A, np.r_[K[:, 2], 0, 0, 0])
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_r = np.random.default_rng(12); _o = [(_r.uniform(0, 6.28, 4), 2 ** i) for i in range(9)]
def fbm(x, y, f, n=6, g=.5, ridge=False):
    s = 0; a = 1.; t = 0
    for (p, k) in _o[:n]:
        c, d = math.cos(p[2]), math.sin(p[2]); u, v = (x * c - y * d) * f * k, (x * d + y * c) * f * k; q = np.sin(u + p[0] + 1.3 * np.sin(v * .7 + p[3])) * np.cos(v * 1.1 + p[1] + .9 * np.sin(u * .6)); q = 1 - 2 * np.abs(q) if ridge else q; s = s + a * q; t += a; a *= g
    return s / t
RIVER = np.array([(-1500, 250), (-1050, 60), (-760, -170), (-560, -330), (-470, -560), (-520, -900), (-700, -1500)], 'f8'); LEVEL = -46.
def dline(x, y, L):
    p = np.stack([np.ravel(x), np.ravel(y)], 1).astype('f8'); d = np.full(len(p), 1e9)
    for a, b in zip(L, L[1:]): e = b - a; w = p - a; t = np.clip((w @ e) / (e @ e), 0, 1)[:, None]; d = np.minimum(d, np.linalg.norm(w - e * t, axis=1))
    return d.reshape(np.shape(x))
def ridges(x, y):
    """The hills round the city, each a crest between two points with its height and width."""
    h = 26 + .012 * y
    for a, b, hh, w in (((-2300, 700), (-1050, 1500), 236, 400), ((-1050, 1500), (-300, 2300), 135, 480), ((-300, 2300), (1000, 2700), 90, 560), ((900, 2500), (2600, 1500), 240, 700), ((-3600, -300), (-2600, -2400), 260, 700), ((-3600, 1900), (-900, 4300), 330, 900), ((-900, 4300), (3500, 4200), 400, 1100), ((-2300, 700), (-3900, 300), 240, 600), ((1500, 200), (1700, -900), 170, 420), ((-1500, -2900), (900, -3000), 260, 700)):
        d = dline(x, y, np.array((a, b), 'f8')); h = h + hh * np.exp(-(d / w) ** 2 * 1.1) * (1 + .22 * fbm(x, y, .0032, 4))
    return h + 34 * fbm(x, y, .006, 6, .55, True) * ss(50, 200, h) 
def height(x, y):
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8'); r = np.hypot(x, y + 60); near = r < 1250; h = np.zeros(x.shape)
    if near.any():
        q = np.stack([x[near], y[near]], 1) / _S; o = np.zeros(len(q))
        for i in range(0, len(q), 60000): c = q[i:i + 60000]; o[i:i + 60000] = _tps(np.linalg.norm(c[:, None] - _P[None], axis=-1)) @ _w[:len(K)] + _w[len(K)] + c @ _w[len(K) + 1:]
        h[near] = o
    k = ss(620, 1150, r); far = ridges(x, y); h = h * (1 - k) + far * k; calm = ss(75, 130, np.maximum(np.abs(x), np.abs(y + 35))); h = h + (1.6 * fbm(x, y, .035, 5) + .35 * fbm(x, y, .21, 3)) * calm
    d = dline(x, y, RIVER); return np.where(d < 130, np.minimum(h, LEVEL + 4 + (h - LEVEL - 4) * ss(70, 130, d)) - 9 * (1 - ss(38, 60, d)), h)
def z(x, y): return float(height(np.array([x]), np.array([y]))[0])
def ground_mat():
    """Grass of early summer: green in the hollows, straw on the crests, earth where it is steep, dark woods far away."""
    s = N('ground'); M_ = s.math; g = s.n('NewGeometry'); p = g.outputs['Position']; nz = s.n('SeparateXYZ', {0: g.outputs['Normal']}).outputs[2]; ns = lambda k, d=6, r=.6: s.n('TexNoise', {'Vector': p, 'Scale': k, 'Detail': d, 'Roughness': r}).outputs[0]; a, b, c_ = ns(.012, 8), ns(.11, 6), ns(1.9, 4); dist = s.n('CameraData').outputs['View Distance']
    f = M_('ADD', M_('MULTIPLY', a, .62), M_('ADD', M_('MULTIPLY', b, .28), M_('MULTIPLY', c_, .10))); c = ramp(s, s.n('MapRange', {0: f, 1: .36, 2: .64}).outputs[0], ['#4b5a2c', '#66703a', '#8b8550', '#a8986a', '#b7a47a']); st = s.n('MapRange', {0: nz, 1: .93, 2: .72}).outputs[0]; c = s.mix(M_('MULTIPLY', st, .7), c, ramp(s, b, ['#7f6a4b', '#a08a68']))
    wood = s.n('MapRange', {0: M_('ADD', ns(.0042, 7, .62), M_('MULTIPLY', M_('SUBTRACT', b, .5), .16)), 1: .50, 2: .535}).outputs[0]; wood = M_('MULTIPLY', wood, s.n('MapRange', {0: dist, 1: 700, 2: 1200}).outputs[0]); c = s.mix(wood, c, ramp(s, c_, ['#1f2a18', '#36432a'])); h = M_('ADD', M_('MULTIPLY', c_, .3), M_('MULTIPLY', M_('MULTIPLY', b, wood), 5)); bp = s.n('Bump', {'Height': h, 'Strength': .8, 'Distance': .8}).outputs[0]
    return s.done(s.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .95, 'Specular IOR Level': .12, 'Normal': bp}).outputs[0])
def water():
    s = N('river'); c = s.n('TexCoord').outputs['Object']; n = lambda k, st, r=0: s.n('NormalMap', {'Color': s.tex(T + '/ripple_n.jpg', s.n('Mapping', {'Vector': c, 'Scale': (k, k * 1.6, k), 'Rotation': (0, 0, r)}).outputs[0], True).outputs[0], 'Strength': st}).outputs[0]; nm = s.n('VectorMath', {0: n(.03, .10), 1: n(.17, .12, .6)}, operation='ADD').outputs[0]; nm = s.n('VectorMath', {0: nm}, operation='NORMALIZE').outputs[0]; f = s.n('Fresnel', {'IOR': 1.333, 'Normal': nm}).outputs[0]
    return s.done(s.n('MixShader', {0: s.math('MULTIPLY_ADD', f, .95, .05), 1: s.n('BsdfDiffuse', {0: lin('#5c5940')}).outputs[0], 2: s.n('BsdfGlossy', {'Roughness': .09, 'Normal': nm}).outputs[0]}).outputs[0])
def build(M):
    col = coll('land'); gm = ground_mat(); m = M3()
    # close by a grid that is finer round the first camera and the complex, far away rings
    ax = np.unique(np.round(np.r_[np.arange(-1200, -420, 26), np.arange(-420, -120, 7), np.arange(-120, 160, 2.5), np.arange(160, 420, 7), np.arange(420, 1201, 26)], 3)); ay = np.unique(np.round(np.r_[np.arange(-1250, -420, 26), np.arange(-420, -345, 6), np.arange(-345, 60, 2.5), np.arange(60, 400, 7), np.arange(400, 1151, 26)], 3)); X, Y = np.meshgrid(ax, ay, indexing='ij'); Z = height(X, Y)
    pit = (X > -34.5) & (X < 50) & (Y > -57) & (Y < 17); Z = np.where(pit, np.minimum(Z, -1.2), Z); fine = (np.abs(X - CAM[0]) < 26) & (Y > CAM[1] - 6) & (Y < CAM[1] + 38); Z = np.where(fine, Z - .25, Z)
    m.grid(np.stack([X, Y, Z], -1), np.stack([X, Y], -1), gm, True); m.make('terrain', col, 180); m = M3(); X, Y = np.meshgrid(np.arange(CAM[0] - 28, CAM[0] + 28.1, .35), np.arange(CAM[1] - 8, CAM[1] + 40.1, .35), indexing='ij'); m.grid(np.stack([X, Y, height(X, Y)], -1), np.stack([X, Y], -1), gm, True); m.make('knoll', col, 180)
    a = np.linspace(0, 2 * np.pi, 1100, endpoint=False); R = np.r_[1140, 1140 * 1.0125 ** np.arange(1, 165)]; A_, R_ = np.meshgrid(a, R, indexing='ij'); X, Y = R_ * np.cos(A_), R_ * np.sin(A_) - 60; Z = ridges(X, Y); d = dline(X, Y, RIVER); Z = np.where(d < 130, np.minimum(Z, LEVEL + 4 + (Z - LEVEL - 4) * ss(70, 130, d)) - 9 * (1 - ss(38, 60, d)), Z); m = M3(); m.grid(np.stack([X, Y, Z], -1)[::-1], np.zeros((1101, len(R), 2)), gm, True, closed_u=True); m.make('ridges', col, 180)
    m = M3(); m.quad((-2200, -1700, LEVEL), (-300, -1700, LEVEL), (-300, 500, LEVEL), (-2200, 500, LEVEL), water()); m.make('river', col)
