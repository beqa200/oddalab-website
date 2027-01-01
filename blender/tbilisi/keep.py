"""Which pictures of the flight the page can do without. Every second one is drawn from its two neighbours, as the page draws it
(site/src/home/reel.js, `moved`, only with harder edges), and laid over the real one: where nobody would see the difference it is left out, and the page opens sooner.
Usage: keep.py <dir of jpg> <dir of depth> <file for what was measured> [limit=25]     writes keep.json for the wide film, which flight.kept reads"""
import sys, os, json, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
from concurrent.futures import ProcessPoolExecutor
import flight as fl, between as bw
def pick(M, X, Y):
    """The map at any place, mixed only from those of its four points that move the same way."""
    h, w = M.shape[1:]; qx, qy = np.clip(X * w - .5, 0, w - 1.001), np.clip(Y * h - .5, 0, h - 1.001); i, j = qx.astype(int), qy.astype(int); rx, ry = qx - i, qy - j
    c = np.stack([M[:, j, i], M[:, j, i + 1], M[:, j + 1, i], M[:, j + 1, i + 1]]); W = np.stack([(1 - rx) * (1 - ry), rx * (1 - ry), (1 - rx) * ry, rx * ry]); best = np.full(X.shape, -1.); o = c[0].copy()
    for k in range(4): near = np.abs(c[:, 0] - c[k, 0]) + np.abs(c[:, 1] - c[k, 1]) < .008; g = (W * near).sum(0); t = g > best + 1e-5; best = np.where(t, g, best); o = np.where(t[None], (W[:, None] * near[:, None] * c).sum(0) / np.maximum(g, 1e-5), o)
    return o
def draw(m, A, B, f):
    """The moment f between the pictures A and B."""
    H, W = A.shape[:2]; X, Y = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); c = len(m); n = min(c - 1, int(f * c)); t = (n * 2 + 1) / (2 * c); qx, qy = X, Y
    for _ in range(2): d = pick(m[n], qx, qy); qx, qy = X - (f - t) * d[0], Y - (f - t) * d[1]
    d = pick(m[n], qx, qy); v = d[2]; w = np.where(v < .5, f * 2 * v, f + (1 - f) * (2 * v - 1)) * np.clip(f / .1, 0, 1); w = (1 - (1 - w) * (1 - np.clip((f - .9) / .1, 0, 1)))[..., None]
    at = lambda I, x, y: cv2.remap(I, (x * W - .5).astype('f4'), (y * H - .5).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return at(A, X - f * d[0], Y - f * d[1]) * (1 - w) + at(B, X + (1 - f) * d[0], Y + (1 - f) * d[1]) * w
def _one(a):
    i, S, P, Z = a; cv2.setNumThreads(1); L = [cv2.resize(cv2.imread(P % j), (960, 540), interpolation=cv2.INTER_AREA).astype('f4') for j in (i - 1, i, i + 1)]; d = draw(bw.pair(S[0], S[2], np.load(Z % (i - 1)), np.load(Z % (i + 1)), False, 1), L[0], L[2], (S[1] - S[0]) / (S[2] - S[0]))
    return i, round(float(np.percentile(cv2.blur(np.abs(d - L[1]).mean(-1), (9, 9)), 99.5)), 1)              # how far off the worst half of a hundredth of the picture is, in steps of 255
def main(src, depth, seen, limit='limit=25'):
    n = next(q['n'] for q in bw.SETS if q['kind'] == 'wide'); S = [float(s) for s in fl.steps(n)]; P, Z = src + '/w%04d.jpg', depth + '/w%04d.npy'; R = json.load(open(seen)) if os.path.exists(seen) else {}; there = lambda i: os.path.exists(P % i) and os.path.exists(Z % i)
    J = [(i, S[i - 1:i + 2], P, Z) for i in range(1, n - 1, 2) if str(i) not in R and not (S[i + 1] > bw.FLY[0] and S[i - 1] < bw.FLY[1]) and all(map(there, (i - 1, i, i + 1)))]      # while the seeds fly every picture stays
    with ProcessPoolExecutor(4) as ex: R.update({str(i): v for i, v in ex.map(_one, J, chunksize=2)})
    json.dump(R, open(seen, 'w')); K = [i for i in range(n) if R.get(str(i), 99) > float(limit.split('=')[1])]; json.dump({'wide': K}, open(HERE + '/keep.json', 'w')); print('measured', len(J), 'new of', len(R), ', the page gets', len(K), 'of', n)
if __name__ == '__main__': main(*sys.argv[1:])
