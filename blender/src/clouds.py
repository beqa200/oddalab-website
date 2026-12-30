"""A sea of low evening cloud round the towers, worked out after the render: walks along every line of sight through a field of
billows until it meets what the renderer saw there (its depth), and asks at each step how much sun gets that far.
march(f, z, W, H) returns light and cover, both straight from the scene's own units. A frame names its cloud: cloud=dict(top, cover, ...)."""
import os, math, numpy as np
from numba import njit, prange
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.environ.get('CLOUDS', '/tmp/clouds_noise.npz')
D = dict(top=30., deep=26., cover=1., thick=.075, scale=300., fine=52., erode=.42, drift=(0., 0., 0.), sunlight=9., sky=1.0, far=5200., floor=-3., shade=1.)
def noise():
    """Two blocks of round lumps that repeat without a seam: the billows, and the curls on them."""
    if not os.path.exists(CACHE):
        from scipy.spatial import cKDTree
        r = np.random.default_rng(12)
        def cells(n, k):
            p = r.random((k ** 3, 3)) * .98 / k + np.stack(np.meshgrid(*[np.arange(k) / k] * 3, indexing='ij'), -1).reshape(-1, 3); g = (np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), -1).reshape(-1, 3) + .5) / n
            d = cKDTree(p % 1, boxsize=1).query(g, workers=-1)[0].reshape(n, n, n) * k; return np.clip(1 - d / 1.05, 0, 1)
        def soft(n, k):
            o = np.zeros((n, n, n)); a = 1
            for _ in range(4):
                g = r.random((k,) * 3); x = (np.arange(n) + .5) / n * k - .5; i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); w = lambda q, ax: np.take(q, i % k, ax) * (1 - f).reshape([-1 if j == ax else 1 for j in range(3)]) + np.take(q, (i + 1) % k, ax) * f.reshape([-1 if j == ax else 1 for j in range(3)])
                o += a * w(w(w(g, 0), 1), 2); a *= .5; k *= 2
            o -= o.min(); return o / o.max()
        n = lambda x: ((x - np.percentile(x, .5)) / (np.percentile(x, 99.5) - np.percentile(x, .5))).clip(0, 1).astype('f4')
        A = n(.52 * cells(128, 5) + .27 * cells(128, 11) + .15 * cells(128, 23) + .55 * soft(128, 3)); B = n(.6 * cells(96, 6) + .3 * cells(96, 13) + .15 * cells(96, 27)); np.savez(CACHE, A=A, B=B)
    q = np.load(CACHE); return q['A'], q['B']
@njit(fastmath=True, inline='always')
def tri(T, x, y, z):
    n = T.shape[0]; x = (x - math.floor(x)) * n; y = (y - math.floor(y)) * n; z = (z - math.floor(z)) * n; i = int(x); j = int(y); k = int(z); fx = x - i; fy = y - j; fz = z - k; i %= n; j %= n; k %= n; a = (i + 1) % n; b = (j + 1) % n; c = (k + 1) % n
    return ((T[i, j, k] * (1 - fx) + T[a, j, k] * fx) * (1 - fy) + (T[i, b, k] * (1 - fx) + T[a, b, k] * fx) * fy) * (1 - fz) + ((T[i, j, c] * (1 - fx) + T[a, j, c] * fx) * (1 - fy) + (T[i, b, c] * (1 - fx) + T[a, b, c] * fx) * fy) * fz
@njit(fastmath=True, inline='always')
def dens(A, B, x, y, z, P, fine):
    top, deep, cover, scale, fs, er, dx, dy, dz = P[0], P[1], P[2], P[3], P[4], P[5], P[6], P[7], P[8]
    v = (top - z) / deep
    if v < -.55: return 0.
    n = tri(A, (x + dx) / scale, (y + dy) / scale, (z * 1.25 + dz) / scale); v = min(v, 1.); d = n * 1.0 + v * (.35 + .9 * cover) - (1.02 - .30 * cover)
    if d <= 0: return 0.
    d = min(d * 1.9, 1.)
    if fine:
        e = tri(B, (x + dx * 1.3) / fs, (y + dy * 1.3) / fs, (z + dz) / fs)
        if fine > 1: e = .62 * e + .38 * tri(B, (x + dx * 1.9) / fs * 4.3, (y + dy * 1.9) / fs * 4.3, (z + dz * 1.4) / fs * 4.3)      # close by, wisps
        d = (d - (1 - e) * er * (1 - d * .55)) / (1 - er * .5)
        if d <= 0: return 0.
    return min(d, 1.)
@njit(parallel=True, fastmath=True)
def _march(A, B, o, R, Zm, P, s, sun, up, low, hz, thick, far, floor, jit, shade, air, airn):
    H, W = Zm.shape; out = np.zeros((H, W, 4), np.float32)
    for y in prange(H):
        for x in range(W):
            dx, dy, dz = R[y, x, 0], R[y, x, 1], R[y, x, 2]; L = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= L; dy /= L; dz /= L; end = min(Zm[y, x] * L, far); t = 1.5; hi = P[0] + .55 * P[1]
            if o[2] > hi:
                if dz >= -1e-4: continue
                t = max(t, (hi - o[2]) / dz)
            elif dz > 1e-4: end = min(end, (hi - o[2]) / dz)
            if dz < -1e-4: end = min(end, (floor - o[2]) / dz)
            if end <= t: continue
            mu = dx * s[0] + dy * s[1] + dz * s[2]; hg = lambda g: (1 - g * g) / (1 + g * g - 2 * g * mu) ** 1.5
            p0 = .55 * hg(.72) + .45 * hg(-.18); p1 = .55 * hg(.36) + .45 * hg(-.09); p2 = .55 * hg(.18) + .45 * hg(-.045); T = 1.; r = 0.; g = 0.; b = 0.; dist = 0.; wt = 0.; j = jit[y & 63, x & 63]; first = True; empty = 0
            az = (math.atan2(dy, dx) + math.pi) / (2 * math.pi) * airn; ia = int(az) % airn
            while t < end and T > .008:
                h = max(1.1, t * .011) * (.6 if t < 40 else 1.) * (2.2 if empty > 3 else 1.); q = t + h * j; 
                if q > end: q = end
                X = o[0] + dx * q; Y = o[1] + dy * q; Zz = o[2] + dz * q; d = dens(A, B, X, Y, Zz, P, (2 if q < 160 else 1) if q < 1500 else 0)
                if d > 0.004:
                    empty = 0; tau = 0.; k = 3.5; a = 0.
                    for i in range(6):
                        a += k * .5; e = dens(A, B, X + s[0] * a, Y + s[1] * a, Zz + s[2] * a, P, 1 if i < 2 else 0); tau += e * k; a += k * .5; k *= 1.75
                    tau *= thick; tau *= shade; l0 = math.exp(-tau) * p0 + .55 * math.exp(-tau * .42) * p1 + .32 * math.exp(-tau * .16) * p2; l0 *= 1 - .55 * math.exp(-d * 5.)
                    v = min(max((P[0] - Zz) / P[1], 0.), 1.); sg = d * thick; e = 1 - math.exp(-sg * h); f = 1 - math.exp(-q / hz); m = T * e; amb = .35 + .65 * (1 - v)
                    r += m * ((sun[0] * l0 + up[0] * amb + low[0] * v) * (1 - f) + air[ia, 0] * f); g += m * ((sun[1] * l0 + up[1] * amb + low[1] * v) * (1 - f) + air[ia, 1] * f); b += m * ((sun[2] * l0 + up[2] * amb + low[2] * v) * (1 - f) + air[ia, 2] * f); T *= 1 - e
                else: empty += 1
                t += h
            out[y, x, 0] = r; out[y, x, 1] = g; out[y, x, 2] = b; out[y, x, 3] = 1 - T
    return out
def march(f, z, div=2):
    """Light and cover of the cloud before what was rendered, in full size: worked out at half size, then put together along the edges of what stands in it."""
    import cv2, look; o = {**D, **f['cloud']}; A, B = noise(); H, W = z.shape; w, h = W // div, H // div; z = np.where(np.isfinite(z), z, 1e9).astype('f4'); z = np.minimum(z, 1e6)
    e, a = math.radians(f['elev']), math.radians(f['az']); s = np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); wm = f['warm']; col = np.array((1, .74 - .30 * wm, .52 - .40 * wm)); col = col * (1 - .22) + .22 * np.array((1, .8, .62))
    P = np.array([o['top'], o['deep'], o['cover'], o['scale'], o['fine'], o['erode'], *o['drift']], 'f8'); air = (look.horizon(f) * .9).astype('f8'); u = np.array((.60, .56, .66)) * .55 * o['sky']; lo = np.array((.62, .46, .40)) * .16 * o['sky']; j = np.random.default_rng(5).random((64, 64)); q = f.get('focusless', 0)
    v = np.argsort(np.argsort((cv2.GaussianBlur(np.tile(j, (3, 3)), (0, 0), 1.5)[64:128, 64:128] - j).ravel())).reshape(64, 64) / 4096.      # dots that never clump
    near, far = (cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST) for m in (cv2.erode(z, np.ones((div, div), 'u1')), cv2.dilate(z, np.ones((div, div), 'u1')))); R = look.rays(f, w, h).astype('f8'); run = lambda Z_: _march(A, B, np.array(f['pos'], 'f8'), R, Z_, P, s, col * o['sunlight'], u, lo, 2600., o['thick'], o['far'], o['floor'], v, o['shade'], air, len(air))
    a_ = run(far); edge = (far > near * 1.03 + .5); b_ = a_
    if edge.any(): b_ = run(np.where(edge, near, far))
    up = lambda m: cv2.resize(cv2.GaussianBlur(m, (0, 0), .8), (W, H), interpolation=cv2.INTER_CUBIC); Fz, Nz = (cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST) for m in (far, near)); k = np.clip((np.log(np.maximum(z, .1)) - np.log(np.maximum(Nz, .1))) / np.maximum(np.log(np.maximum(Fz, .1)) - np.log(np.maximum(Nz, .1)), 1e-3), 0, 1)[..., None]; k = np.where(Fz > Nz * 1.03 + .5, 1., 0.)[..., None] * k + np.where(Fz > Nz * 1.03 + .5, 0., 1.)[..., None]
    x = up(b_) * (1 - k) + up(a_) * k; return x[..., :3].clip(0), x[..., 3:].clip(0, 1)
