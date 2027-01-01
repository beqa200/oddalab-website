"""What lies between two pictures of the flight. Everything that stands still is moved exactly as the camera moves: its way is known, and so is the
depth of every picture. The page then draws any moment in between without bent walls or double railings (site/src/home/reel.js, `moved`).
Only while the seeds fly the page works with what it sees in the pictures (flow, pack.py): there hundreds of things go their own way.
Usage: between.py <dir of depth, name.npy> <out dir> [wide=1] [tall=1] [cuts=1]     (Python with numba and scipy)
wide=4 works with every fourth picture; cuts: for how many moments between two pictures there is a map, more of them where the pictures are far apart"""
import sys, os, json, math, glob, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from scipy.ndimage import minimum_filter
from numba import njit
import flight as fl, motion as mo
GRID = {'wide': (480, 270), 'tall': (216, 384)}; ROUND = .034; STEM = (1.02, .0045); FAR = mo.FAR; FLY = (fl.BURST - .02, 13.9)              # the size of the dandelion, in metres; where the seeds fly
SETS = json.load(open(HERE + '/film.json'))['sets']
def head(s):
    """Where the dandelion is (act.py, dandelion). It leans with the wind as long as it is on its stem."""
    H = np.array(fl.at(fl.HEAD, s)[:3], 'f8'); t = float(fl.seconds(s)); g = float(fl.smooth(fl.GUST - .10, fl.LIFT, s)); off = float(fl.smooth(fl.LIFT, fl.LIFT + .1, s))
    return H + (np.array((-.26, .966, -.10)) * (.004 * math.sin(1.7 * t) + .036 * g) * (1 - off) if s < fl.LIFT + .1 else 0)
def stem(s):
    """From the middle of the head to the end of the piece of stem that flies with it (act.py: how it turns in the air)."""
    t = float(fl.seconds(s)); x, y, z = (.30 * math.sin(.8 * t), .30 * math.sin(.66 * t + 1), .3 * t) if s > fl.LIFT else (0, 0, 0); a, b, c, d, e, f = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array(((e * c, e * d * b - f * a, e * d * a + f * b), (f * c, f * d * b + e * a, f * d * a - e * b), (-d, c * b, c * a))) @ np.array((.010, .004, -.067))
def disc(c, H, s, n=20):
    """The dandelion as a round shield that faces the camera, and the piece of stem below it (act.py: how it turns in the air)."""
    a = np.arange(n) / n * 2 * math.pi; d = stem(s); w = np.cross(d, c[3:6]); w *= STEM[1] / np.linalg.norm(w)
    return np.vstack([H[None], H + ROUND * (np.cos(a)[:, None] * c[6:9] + np.sin(a)[:, None] * c[9:12]), H - w, H + w, H + d * STEM[0] + w, H + d * STEM[0] - w])
@njit(fastmath=True)
def lay(Z, cam, cs, a, b, buf, D):
    """motion.py's splat for a camera that comes close: a point that is seen larger than it was covers more than one place, so that nothing shines through a wall."""
    H, W = Z.shape; h, w = buf.shape
    for j in range(H):
        for i in range(W):
            z = min(Z[j, i], FAR); sx = ((i + .5) / W * 2 - 1) * cam[12]; sy = (1 - (j + .5) / H * 2) / cam[13] * cam[12]; x, y, q = cam[0] + z * (cam[3] + sx * cam[6] + sy * cam[9]), cam[1] + z * (cam[4] + sx * cam[7] + sy * cam[10]), cam[2] + z * (cam[5] + sx * cam[8] + sy * cam[11])
            u, v, d = mo.see(cs, x, y, q)
            if d <= .02: continue
            r = min(.5 * z / d * w / W * 1.15, 12.); m0, m1, n0, n1 = v * h - r, v * h + r, u * w - r, u * w + r
            if m1 < 0 or n1 < 0 or m0 >= h or n0 >= w: continue
            if r <= .5: m0 = m1 = v * h; n0 = n1 = u * w
            if m1 < 0 or n1 < 0: continue
            ready = False; ub = vb = ua = va = da = db = 0.
            for m in range(max(0, int(m0)), min(h - 1, int(m1)) + 1):
                for n in range(max(0, int(n0)), min(w - 1, int(n1)) + 1):
                    if d < buf[m, n]:
                        if not ready: ua, va, da = mo.see(a, x, y, q); ub, vb, db = mo.see(b, x, y, q); ready = True
                        buf[m, n] = d; e = D[m, n]; e[0] = u; e[1] = v; e[2] = ua; e[3] = va; e[4] = ub; e[5] = vb; e[6] = da; e[7] = db
RING = np.array([(0, i + 1, (i + 1) % 20 + 1) for i in range(20)] + [(21, 22, 23), (21, 23, 24)], 'i8')
def pair(sa, sb, za, zb, tall, cuts=3):
    w, h = GRID['tall' if tall else 'wide']; M = [(2 * n + 1) / (2 * cuts) for n in range(cuts)]; T = (0, *M, 1); S = [sa + t * (sb - sa) for t in T]; C = [mo.camera(fl.frame(s, tall, w, h)) for s in S]
    za, zb = (mo.calm(np.minimum(z.astype('f8'), FAR)) for z in (za, zb)); ra, rb = za.copy(), zb.copy(); V = [disc(c, head(s), s) for c, s in zip(C, S)] if sb < FLY[0] + .1 else None
    P = V and [mo.project(v, c) for v, c in zip(V, C)]; P = P if P and min(p[:, 2].min() for p in P) > .1 else None
    if P:
        for z, p in ((ra, P[0]), (rb, P[-1])): b = z.copy(); mo.raster(RING, p, np.zeros((25, 1)), b, np.zeros((*z.shape, 1))); z[:] = b
    front = [minimum_filter(z, 3) for z in (ra, rb)]; out = np.zeros((cuts, 3, h, w), 'f4'); X, Y = (np.arange(w) + .5) / w, ((np.arange(h) + .5) / h)[:, None]
    def seen(z, x, y, d): H, W = z.shape; j, i = np.floor(y * H).astype(int), np.floor(x * W).astype(int); ok = (i >= 0) & (j >= 0) & (i < W) & (j < H) & (d > .05); return ok & (z[j.clip(0, H - 1), i.clip(0, W - 1)] > d - .03 - .02 * d)
    for n, t in enumerate(M):
        b = np.full((h, w), 1e30); D = np.zeros((h, w, 8)); lay(za, C[0], C[1 + n], C[0], C[-1], b, D); lay(zb, C[-1], C[1 + n], C[0], C[-1], b, D); mo.fill(b, D)
        if P: mo.raster(RING, P[1 + n], np.c_[P[1 + n][:, :2], P[0][:, :2], P[-1][:, :2], P[0][:, 2], P[-1][:, 2]], b, D)
        A, B = seen(front[0], D[..., 2], D[..., 3], D[..., 6]), seen(front[1], D[..., 4], D[..., 5], D[..., 7])
        # what comes close does not go in a straight line over the picture: seen from both sides it takes the mean, and where the two differ, the picture in which it is further from the rim: the rim is a little darker, and so no seam is seen
        da, db = (D[..., :2] - D[..., 2:4]) / t, (D[..., 4:6] - D[..., :2]) / (1 - t); far = np.abs(da - db).max(-1) * t * (1 - t) > .0012; one = A != B; both = ~one & ~far
        v = np.where(one, np.where(A, 0, 1), np.where(far & (A | B), np.where(rim(D[..., 2:4]) > rim(D[..., 4:6]), 0, 1), .5)); m = np.where((v == .5)[..., None], np.where(both[..., None], (da + db) / 2, np.where(D[..., 6:7] > .05, da, db)), np.where((v == 0)[..., None], da, db)); out[n] = m[..., 0], m[..., 1], v
    return out
def rim(p): return np.minimum(p, 1 - p).min(-1)
def _one(a):
    o, sa, sb, za, zb, tall, cuts = a; m = pair(sa, sb, np.load(za), np.load(zb), tall, cuts); np.save(o + '.t.npy', m.astype('f2')); os.rename(o + '.t.npy', o)
def main(depth, out, *every):
    os.makedirs(out, exist_ok=True); E = {k: int(v) for k, v in (q.split('=') for q in every)}; J = []
    for q in SETS:
        kind, k = q['kind'], q['kind'][0]; e = E.get(kind, 0)
        if not e: continue
        S = fl.steps(q['n'], kind == 'tall'); I = fl.kept(kind, q['n'], e)
        for a, b in zip(I, I[1:]):
            o, za, zb = f'{out}/{k}{a:04d}-{b:04d}.npy', f'{depth}/{k}{a:04d}.npy', f'{depth}/{k}{b:04d}.npy'
            if FLY[0] < S[b] and S[a] < FLY[1] or os.path.exists(o) or not (os.path.exists(za) and os.path.exists(zb)): continue
            J.append((o, float(S[a]), float(S[b]), za, zb, kind == 'tall', E.get('cuts', 1)))
    with ProcessPoolExecutor(4) as ex: print(sum(1 for _ in ex.map(_one, J, chunksize=4)), 'pairs')
def pack(src, k, I, out, least):
    """The maps as pictures, as film_pack.moves has them: 11 bits for how far across, 11 for how far down, 2 for where it is seen. I: the pictures that the page gets. Returns what the page has to know of them."""
    from PIL import Image; os.makedirs(out, exist_ok=True); [os.remove(p) for p in glob.glob(f'{out}/f*.webp')]; size = []; names = [(i, p) for i, (a, b) in enumerate(zip(I, I[1:])) for p in [f'{src}/{k}{a:04d}-{b:04d}.npy'] if os.path.exists(p)]
    if not names: return None
    def one(a):
        i, p = a; M = np.load(p).astype('f4'); s = float(np.clip(np.percentile(np.abs(M[:, :2]), 99.9), least, .6)); q = np.round(1024 + np.clip(M[:, :2] / s, -1, 1) * 1023).astype('u2'); x, y, v = q[:, 0], q[:, 1], np.round(M[:, 2] * 2).astype('u2'); size[:] = [M.shape[3], M.shape[0] * M.shape[2]]
        Image.fromarray(np.stack([x & 255, y & 255, x >> 8 | y >> 8 << 3 | v << 6], -1).astype('u1').reshape(-1, M.shape[3], 3)).save(f'{out}/f{i:03d}.webp', lossless=True, quality=70, method=4); return i, round(s, 5), M.shape[0]
    with ThreadPoolExecutor(4) as ex: L = list(ex.map(one, names))
    most = [0] * (max(i for i, _, _ in L) + 1)
    for i, s, _ in L: most[i] = s
    return {'from': 0, 'most': most, 'size': size, 'cuts': L[0][2]}
if __name__ == '__main__': main(*sys.argv[1:])
