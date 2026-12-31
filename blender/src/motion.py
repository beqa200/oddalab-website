"""Between two pictures of the renovation everything moves its own way: boards, slabs, pillows, the visitor. Nothing of it is guessed
from the pictures: the camera's way is known, the depth of every picture is known, and so is the way of every piece (assemble.py).
So the page can show any moment in between without a double image (reel.js). For three moments between two pictures a map says of
what is seen there: how far it moves in all, in shares of the picture's width and height, and in which of the two pictures it can be
seen (0: only in the first, .5: in both, 1: only in the second).
Usage: motion.py <scene.blend> <dir of depth, name.npy> <film.json of parts.py> <out dir> [wide | tall]     (Blender's Python with numba and scipy)"""
import sys, os, json, math, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from numba import njit
from scipy.ndimage import minimum_filter, median_filter, uniform_filter, percentile_filter
SLICES = (1 / 6, .5, 5 / 6); GRID = {'wide': (960, 540), 'tall': (360, 640)}; FAR = 9e4
def camera(f):
    p = np.array(f['pos'], 'f8'); F = np.array(f['look'], 'f8') - p; F /= np.linalg.norm(F); r = np.cross(F, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, F); return np.concatenate([p, F, r, u, [math.tan(math.radians(f['fov'] / 2)), f['w'] / f['h']]])
@njit(fastmath=True, inline='always')
def see(c, x, y, z):
    """A point in the world as the camera c has it: across, down (0..1 inside the picture), and how deep."""
    a, b, d = x - c[0], y - c[1], z - c[2]; w = a * c[3] + b * c[4] + d * c[5]; v = max(w, 1e-4) * c[12]; return .5 + .5 * (a * c[6] + b * c[7] + d * c[8]) / v, .5 - .5 * (a * c[9] + b * c[10] + d * c[11]) / v * c[13], w
@njit(fastmath=True)
def splat(Z, cam, cs, a, b, buf, D):
    """Everything that stands still: the points of one picture, from its depth, laid where the camera cs sees them."""
    H, W = Z.shape; h, w = buf.shape
    for j in range(H):
        for i in range(W):
            z = Z[j, i]
            if z <= 0: continue
            z = min(z, FAR); sx = ((i + .5) / W * 2 - 1) * cam[12]; sy = (1 - (j + .5) / H * 2) / cam[13] * cam[12]; x, y, q = cam[0] + z * (cam[3] + sx * cam[6] + sy * cam[9]), cam[1] + z * (cam[4] + sx * cam[7] + sy * cam[10]), cam[2] + z * (cam[5] + sx * cam[8] + sy * cam[11])
            u, v, d = see(cs, x, y, q)
            if d <= 0 or u < 0 or v < 0 or u >= 1 or v >= 1: continue
            m, n = int(v * h), int(u * w)
            if d < buf[m, n]: ua, va, da = see(a, x, y, q); ub, vb, db = see(b, x, y, q); buf[m, n] = d; D[m, n, 0] = ub - ua; D[m, n, 1] = vb - va; D[m, n, 2] = da; D[m, n, 3] = db
@njit(fastmath=True)
def raster(T, S, A, buf, D):
    """Triangles T over the points S (across, down, depth), each with its movement A."""
    h, w = buf.shape
    for t in range(len(T)):
        i, j, k = T[t]; z0, z1, z2 = S[i, 2], S[j, 2], S[k, 2]
        if min(z0, z1, z2) < .06: continue
        x0, y0, x1, y1, x2, y2 = S[i, 0] * w, S[i, 1] * h, S[j, 0] * w, S[j, 1] * h, S[k, 0] * w, S[k, 1] * h; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        for y in range(max(0, int(math.ceil(min(y0, y1, y2) - .5))), min(h - 1, int(math.floor(max(y0, y1, y2) - .5))) + 1):
            for x in range(max(0, int(math.ceil(min(x0, x1, x2) - .5))), min(w - 1, int(math.floor(max(x0, x1, x2) - .5))) + 1):
                px, py = x + .5, y + .5; b1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; b2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; b0 = 1 - b1 - b2
                if b0 < 0 or b1 < 0 or b2 < 0: continue
                z = 1 / (b0 / z0 + b1 / z1 + b2 / z2)
                if z < buf[y, x]:
                    buf[y, x] = z
                    for q in range(A.shape[1]): D[y, x, q] = z * (b0 * A[i, q] / z0 + b1 * A[j, q] / z1 + b2 * A[k, q] / z2)
@njit(fastmath=True)
def fill(buf, D):
    """Holes take what lies furthest away beside them."""
    h, w = buf.shape
    for _ in range(max(h, w)):
        e = buf.copy(); left = 0
        for y in range(h):
            for x in range(w):
                if e[y, x] < 1e29: continue
                best = -1.; m = n = 0
                for j in range(max(0, y - 1), min(h, y + 2)):
                    for i in range(max(0, x - 1), min(w, x + 2)):
                        if e[j, i] < 1e29 and e[j, i] > best: best = e[j, i]; m, n = j, i
                if best < 0: left += 1
                else: buf[y, x] = best; D[y, x] = D[m, n]
        if not left: return
def project(V, c): a = V - c[:3]; z = a @ c[3:6]; v = np.maximum(z, 1e-4) * c[12]; return np.stack([.5 + .5 * (a @ c[6:9]) / v, .5 - .5 * (a @ c[9:12]) / v * c[13], z], 1)

class Room:
    """The pieces of assemble.py: where each of their corners is at a moment of the renovation."""
    def __init__(s, blend):
        import bpy; bpy.ops.wm.open_mainfile(filepath=blend); import stage, assemble; stage.room(); s.stage, s.a = stage, assemble; s.tri = {}; s.kept = {}
    def tris(s, me):
        if me.name not in s.tri: me.calc_loop_triangles(); t = np.zeros(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); s.tri[me.name] = t.reshape(-1, 3)
        return s.tri[me.name]
    def at(s, f):
        """name: (corners, triangles) of everything that can move."""
        if f['u'] in s.kept: return s.kept[f['u']]
        s.stage.apply(f); B = s.a.S; out = {}
        def put(o, M=None, key=None, V=None):
            if V is None: V = np.zeros(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
            if M is not None: M = np.array(M); V = V @ M[:3, :3].T + M[:3, 3]
            out[key or o.name] = (V.astype('f8'), s.tris(o.data))
        for d in B['D']: put(d.ob, V=d.X)
        for o in B['col'].objects:
            if o.name in ('b_rug', 'b_curtains') and not o.hide_render: put(o)
        for o, *_ in B['things'] + B['tools']:
            if o.hide_render: continue
            if o.type == 'MESH': put(o, o.matrix_world); continue
            for q in o.instance_collection.all_objects:
                if q.type == 'MESH': put(q, o.matrix_world @ q.matrix_world, f'{o.name}/{q.name}')
        s.kept = {k: v for k, v in list(s.kept.items())[-4:]}; s.kept[f['u']] = out; return out

def calm(z):
    """The renderer sees a pane now and then, and mostly what is behind it: where the depth jumps from point to point, the further one counts."""
    m = median_filter(z, 3); wild = uniform_filter((np.abs(z - m) > .12 * m).astype('f8'), 9) > .06; return np.where(wild, percentile_filter(z, 80, 5), m) if wild.any() else z
def pair(i, fr, za, zb, room, grid):
    """fr: the frames at the first picture, at the two moments between, and at the second."""
    C = [camera(f) for f in fr]; w, h = grid; za, zb = (calm(np.where(np.isfinite(z), np.minimum(z, FAR), FAR).astype('f8')) for z in (za, zb)); ra, rb = za.copy(), zb.copy(); mov = []
    P = [room.at(f) if f['state'] == 'build' else None for f in fr]; P = [p or next(q for q in P if q) for p in P]
    for k in P[0]:
        if any(k not in p for p in P): continue
        V = [p[k][0] for p in P]; T = P[0][k][1]; there = np.minimum(V[0][:, 2], V[-1][:, 2]) > -20; go = (np.abs(V[0] - V[-1]).max(1) > 1e-4) & there; t = T[go[T].any(1) & there[T].all(1)]
        if len(t): u, t = np.unique(t, return_inverse=True); mov.append(([v[u] for v in V], t.reshape(-1, 3).astype('i8')))
    for z, n in ((za, 0), (zb, -1)) if mov else ():   # what moves is taken out of the still points
        b = np.full(z.shape, 1e30); e = np.zeros((*z.shape, 1))
        for V, t in mov: raster(t, project(V[n], C[n]), np.zeros((len(V[n]), 1)), b, e)
        b = minimum_filter(b, 3); z[z > b * .99 - .02] = 0
    out = np.zeros((3, 3, h, w), 'f2'); X, Y = (np.arange(w) + .5) / w, ((np.arange(h) + .5) / h)[:, None]
    def seen(z, x, y, d):                                # is a point there in the picture with the depth z, or behind something else?
        H, W = z.shape; j, i = np.floor(y * H).astype(int), np.floor(x * W).astype(int); ok = (i >= 0) & (j >= 0) & (i < W) & (j < H); j, i = j.clip(0, H - 1), i.clip(0, W - 1); return ok & (front[id(z)][j, i] > d - .05 - .02 * d)
    front = {id(z): minimum_filter(z, 3) for z in (ra, rb)}
    for n, t in enumerate(SLICES):
        b = np.full((h, w), 1e30); D = np.zeros((h, w, 4)); splat(za, C[0], C[1 + n], C[0], C[-1], b, D); splat(zb, C[-1], C[1 + n], C[0], C[-1], b, D); fill(b, D)
        for V, tr in mov: p, q = project(V[0], C[0]), project(V[-1], C[-1]); raster(tr, project(V[1 + n], C[1 + n]), np.c_[(q - p)[:, :2], p[:, 2], q[:, 2]], b, D)
        A, B = seen(ra, X - t * D[..., 0], Y - t * D[..., 1], D[..., 2]), seen(rb, X + (1 - t) * D[..., 0], Y + (1 - t) * D[..., 1], D[..., 3]); out[n] = D[..., 0], D[..., 1], np.where(A == B, .5, np.where(A, 0, 1))
    return out
def main(blend, depth, plan, out, *kinds):
    import flight; os.makedirs(out, exist_ok=True); room = None; done = 0
    for s in json.load(open(plan))['sets']:
        k = s['kind']
        if k not in ('wide', 'tall') or (kinds and k not in kinds): continue
        n = s['n']; w, h = (int(x) for x in s['size'].split('x')); F = {}; c = k[0]
        for f in flight.frames(6 * n - 5, k == 'tall', None, w, h)[0]: F.setdefault(int(f['of'][1:]), f)       # in sixths of the step from picture to picture
        for i in range(n - 1):
            o = f'{out}/{c}{i:03d}.npy'; za, zb = (f'{depth}/{c}{j:03d}.npy' for j in (i, i + 1)); fr = [F[6 * i + j] for j in (0, 1, 3, 5, 6)]
            if os.path.exists(o) or not os.path.exists(za) or not os.path.exists(zb) or not any(f['state'] == 'build' for f in fr): continue
            if room is None: room = Room(blend)
            np.save(o + '.tmp.npy', pair(i, fr, np.load(za), np.load(zb), room, GRID[k])); os.rename(o + '.tmp.npy', o); done += 1
            if done % 40 == 0: print(k, i, flush=True)
    print(done, 'pairs')
if __name__ == '__main__': main(*sys.argv[1:])
