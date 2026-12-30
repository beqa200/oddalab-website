"""Packs the finished keyframes for the page: colour as AVIF or WebP, depth as a small lossless WebP, and the camera of each.
Usage: encode.py <exr dir> <frames.json> <out dir> [q=..] [dw=..] [fmt=avif|webp] [w=..] [panes=..] [keep=1]
With keep=1 a picture that is there and newer than its render is left as it is; only the depth is worked out again."""
import sys, os, json, math, io, cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import finish
from post import view, read
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
BITS = 12; PX = .5                                                                 # depth is stored to half a pixel of movement between two keyframes
def panes(G, f, h, w):
    """1/z of the glass of the house wherever it is looked into from outside, 0 elsewhere."""
    M = np.array(f['rot']); R, c = M[:3, :3], M[:3, 3]; k = w / 2 / math.tan(math.radians(f['fov']) / 2); Q = np.zeros((h, w), 'f4'); mid = np.array([0, 3., 0])
    for P in G:
        P = np.array(P); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n); s = (c - P[0]) @ n
        if s * ((mid - P[0]) @ n) > 0 or abs(s) < 1: continue                            # seen from inside
        V = (P - c) @ R
        if (V[:, 2] > -.5).any(): continue
        x = np.c_[w / 2 + k * V[:, 0] / -V[:, 2], h / 2 - k * V[:, 1] / -V[:, 2]]; a, b = np.floor(x.min(0)).astype(int), np.ceil(x.max(0)).astype(int) + 1; a = np.maximum(a, 0); b = np.minimum(b, [w, h])
        if (b <= a).any(): continue
        m = np.zeros((b[1] - a[1], b[0] - a[0]), 'u1'); cv2.fillConvexPoly(m, np.round(np.clip(x - a, -9e3, 9e3)).astype('i4'), 1); m = cv2.dilate(m, np.ones((3, 3), 'u1'))
        m_ = R.T @ n; d = (P[0] - c) @ n; X, Y = np.meshgrid((np.arange(a[0], b[0]) + .5 - w / 2) / k, (h / 2 - np.arange(a[1], b[1]) - .5) / k); q = (m_[0] * X + m_[1] * Y - m_[2]) / d   # 1/z is even across a plane
        v = Q[a[1]:b[1], a[0]:b[0]]; np.copyto(v, np.maximum(v, q), where=m > 0)
    return Q
def depth(z, mir, dw, step=0, thin=0, pane=None, glue=0, fill=0, part=.75, far=1):
    """Planar depth of what is seen; in the water, of what is mirrored. Stored as 1/z, which is even across flat walls.
    From the air everything is measured in units of `far` metres, so that the city keeps its depth and only what lies beyond it counts as sky."""
    if mir is not None: h, w = z.shape; z = np.where(mir > 0, z + mir * z / np.maximum(z, 1) * 1.0, z)
    z = np.clip(z / far, .05, 900); k = z.shape[1] // dw; h, w = z.shape[0] // k, z.shape[1] // k
    q = (1 / z[:h * k, :w * k]).astype('f4')
    if pane is not None: p = pane[:h * k, :w * k]; a = (p > q) if mir is None else (p > q) & (mir[:h * k, :w * k] <= 0); q = np.where(a, np.minimum(p, q + glue * np.clip((1 / np.maximum(p, 1e-4) - 9) / 9, 0, 1)), q)   # from afar a room moves along with its window, which keeps the frames in front of it straight
    if fill:   # the gaps between the leaves of a tree move along with the tree
        for e in (5, 11, 19): c = cv2.morphologyEx(q, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (e, e))); q = np.where((c - q < fill) & (c < 1 / 14) & (q < .72 * c), c, q)
    if thin:   # a railing or a wire, thinner than the map can hold and hardly nearer than what is behind it, moves along with that instead of tearing it
        for e in (5, 9, 13): o = cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((e, e), 'u1')); q = np.where((q - o < thin) & (o > 1 / 500), o, q)
    far = q < 1 / 500; b = lambda a: a.reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k); s = np.sort(b(q), -1)
    d = s[..., min(int(k * k * part), k * k - 1)]                                          # the nearer part wins, so thin things keep their depth
    near = cv2.dilate(q.astype('f4'), np.ones((3, 3), 'u1')); d = np.where(b(far).any(-1), b(near).max(-1), d); d[b(far).all(-1) & (d < 1 / 500)] = 0   # nothing of an edge may stay behind on the sky
    q = d
    m = float(q.max()); L = min(2 ** BITS - 1, math.ceil(m / step)) if step else 2 ** BITS - 1; v = np.round(q / m * L).astype('u2'); m *= (2 ** BITS - 1) / L   # no finer than the eye could tell on the way to the next keyframe
    return np.stack([v >> (BITS - 8) if BITS == 8 else v >> 4, (v & 15) * 16, np.zeros_like(v)], -1).astype('uint8'), m
def main():
    src, fr, out = sys.argv[1:4]; o = dict(a.split('=') for a in sys.argv[4:]); q, dw, fmt, W = int(o.get('q', 62)), int(o.get('dw', 400)), o.get('fmt', 'avif'), int(o.get('w', 0)); os.makedirs(out, exist_ok=True); cpu = view('AgX - High Contrast'); F = json.load(open(fr)); H = [f for f in F if os.path.exists(f'{src}/{f["name"]}.exr')]; P = np.array([f['pos'] for f in H]); far = np.linalg.norm(np.diff(P, axis=0), axis=1); far = dict(zip([f['name'] for f in H], np.maximum(np.r_[far[:1], far], np.r_[far, far[-1:]])))
    G = json.load(open(o['panes'])) if 'panes' in o else None
    def cam(f): M = np.array(f['rot']); t = math.tan(math.radians(f['fov']) / 2); return dict(u=round(f['u'], 6), p=[round(float(v), 4) for v in M[:3, 3]], r=[round(float(v), 6) for v in M[:3, :3].T.ravel()], t=[round(t, 5), round(t * f['h'] / f['w'], 5)])
    def go(f):
        p = f'{src}/{f["name"]}.exr'
        if f['name'] not in far: return None                                           # not rendered yet
        n = f['name'][1:]; pic = f'{out}/{n}.{fmt}'; rgb, z, mist, m = read(p); s = min(14, max(1, f['pos'][2] / 30)) if f.get('air') else 1; move = max(far[f['name']] / s, .1) * f['w'] / 2 / math.tan(math.radians(f['fov']) / 2)   # pixels that a thing 1 m away moves at most until the next keyframe
        d, mx = depth(z, m, dw, PX / move, float(o.get('thin', 24)) / move, panes(G, f, *z.shape) * s if G else None, float(o.get('glue', 60)) / move, float(o.get('fill', 90)) / move, float(o.get('part', .75)), s); mx /= s
        if not ('keep' in o and os.path.exists(pic) and os.path.getmtime(pic) > os.path.getmtime(p)):
            i = finish(f, rgb, z, mist, cpu, mir=m); i = i if W in (0, i.shape[1]) else cv2.resize(i, (W, round(i.shape[0] * W / i.shape[1])), interpolation=cv2.INTER_AREA)
            Image.fromarray(i).save(pic, quality=q, **(dict(speed=4) if fmt == 'avif' else dict(method=6)))
        Image.fromarray(d).save(f'{out}/{n}d.webp', lossless=True, quality=100, method=6)
        return dict(n=n, **cam(f), m=round(mx, 6), c=os.path.getsize(f'{out}/{n}.{fmt}'), d=os.path.getsize(f'{out}/{n}d.webp'))
    with ThreadPoolExecutor(int(o.get('j', 4))) as ex: R = [r for r in ex.map(go, F) if r]
    json.dump(dict(fmt=fmt, bits=BITS, keys=R, **(dict(path=[cam(f) for f in F]) if len(R) < len(F) else {})), open(f'{out}/film.json', 'w'), separators=(',', ':')); print(len(R), 'keyframes, colour', sum(r['c'] for r in R) // 1000, 'kB, depth', sum(r['d'] for r in R) // 1000, 'kB')
if __name__ == '__main__': main()
