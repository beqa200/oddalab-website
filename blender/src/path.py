"""One walk, from the pond to the terrace at dusk. Writes the keyframes the film is rendered at.
Usage: path.py <out.json> [wide|tall] [density]
Steps are even in what the eye sees, not in metres: small in a room, long in the garden."""
import sys, json, math, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
#  name       position                look                  fov  depth dusk  sun elev lamps  ev    white balance
K = [
 ('hero',    (-14.0, -57.0, 2.0),  (-6.5, 0.0, 8.4),     58, 45, .00, 6.6, 9.0, 1.7, -.05, (1, 1, 1)),
 ('',        (-3.5, -53.6, 1.85),  (-1.6, 0.0, 8.6),     59, 42, .00, 6.6, 9.0, 1.7, -.05, (1, 1, 1)),
 ('pond',    (6.2, -48.2, 1.75),   (2.4, -4.0, 8.8),     60, 36, .00, 6.6, 8.9, 1.7, -.05, (1, 1, 1)),
 ('',        (12.2, -40.0, 1.75),  (4.6, -7.0, 8.9),     62, 28, .00, 6.6, 8.8, 1.6, -.05, (1, 1, 1)),
 ('floors',  (15.0, -31.0, 2.5),   (6.4, -9.0, 9.1),     64, 20, .00, 6.6, 8.6, 1.5, -.05, (1, 1, 1)),
 ('',        (14.5, -23.4, 5.7),   (6.8, -7.0, 9.8),     65, 13, .01, 6.6, 8.4, 1.4, .00,  (.99, 1, 1.02)),
 ('',        (11.9, -16.8, 9.2),   (8.0, -5.0, 9.9),     67, 8,  .02, 6.6, 8.2, 1.2, .05,  (.97, 1, 1.05)),
 ('',        (9.3, -12.0, 9.95),   (9.6, -3.0, 9.6),     68, 6,  .04, 6.6, 8.0, 1.0, .15,  (.95, 1, 1.09)),
 ('living',  (8.55, -8.6, 9.85),   (10.6, 0.0, 9.45),    69, 5,  .08, 6.4, 7.8, .85, .28,  (.92, 1, 1.15)),
 ('',        (7.95, -6.3, 9.82),   (8.8, 0.0, 9.35),     70, 4.5, .13, 6.0, 7.4, .85, .30,  (.91, 1, 1.17)),
 ('kitchen', (6.6, -4.9, 9.80),    (1.4, -2.2, 9.30),    70, 4.5, .22, 5.4, 6.8, .90, .32,  (.91, 1, 1.17)),
 ('',        (3.6, -4.62, 9.80),   (-4.0, -4.1, 9.30),   70, 4.5, .36, 4.2, 5.8, .95, .32,  (.91, 1, 1.17)),
 ('',        (.4, -4.66, 9.80),    (-8.0, -4.4, 9.20),   70, 4.5, .54, 2.4, 4.6, 1.0, .32,  (.91, 1, 1.17)),
 ('bedroom', (-2.0, -4.75, 9.80),  (-9.6, -4.2, 8.95),   70, 4.2, .70, 1.0, 3.6, 1.0, .32,  (.91, 1, 1.17)),
 ('',        (-3.9, -5.0, 9.80),   (-9.2, -5.6, 8.95),   70, 4,  .82, .3,  3.0, 1.0, .32,  (.92, 1, 1.15)),
 ('',        (-4.75, -5.9, 9.80),  (-7.2, -10.6, 9.15),  70, 4,  .91, .0,  3.0, 1.0, .30,  (.94, 1, 1.12)),
 ('',        (-4.95, -7.7, 9.82),  (-4.3, -17.0, 9.20),  70, 5,  .97, .0,  3.0, 1.2, .28,  (.97, 1, 1.06)),
 ('terrace', (-4.9, -9.75, 9.86),  (-1.2, -30.0, 9.10),  69, 9,  1.0, .0,  3.0, 1.5, .25,  (1, 1, 1)),
 ('',        (-5.3, -12.8, 10.7),  (4.5, -27.0, 9.0),    67, 14, 1.0, .0,  3.0, 1.6, .28,  (1, 1, 1)),
 ('',        (-7.6, -18.2, 11.0),  (8.5, -19.0, 8.2),    65, 17, 1.0, .0,  3.0, 1.6, .30,  (1, 1, 1)),
 ('',        (-11.6, -25.4, 9.9),  (5.0, -11.0, 8.2),    63, 21, 1.0, .0,  3.0, 1.6, .32,  (1, 1, 1)),
 ('',        (-16.0, -34.0, 7.9),  (1.5, -5.0, 8.2),     62, 28, 1.0, .0,  3.0, 1.6, .34,  (1, 1, 1)),
 ('',        (-18.9, -43.2, 6.0),  (-1.0, -3.0, 8.1),    61, 36, 1.0, .0,  3.0, 1.6, .35,  (1, 1, 1)),
 ('end',     (-19.4, -52.0, 5.0),  (-3.8, -2.0, 8.0),    60, 42, 1.0, .0,  3.0, 1.6, .35,  (1, 1, 1)),
]
TALL = {'hero': ((-7.0, -58.5, 2.0), (-.5, 0, 8.6))}
def basis(p, l):
    """Camera axes as rows: right, up, back."""
    f = np.subtract(l, p); f = f / np.linalg.norm(f, axis=-1, keepdims=True); r = np.cross(f, np.array([0, 0, 1.])); r /= np.linalg.norm(r, axis=-1, keepdims=True); u = np.cross(r, f); return np.stack([r, u, -f], -2)
def curve(tall=False):
    P = np.array([(TALL.get(k[0], (k[1], k[2])) if tall else (k[1], k[2])) for k in K], 'f8'); pos, look = P[:, 0], P[:, 1]
    d = look - pos; yaw = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); pit = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); rest = np.array([[*k[3:10], *k[10]] for k in K], 'f8')
    dep = rest[:, 1]; c = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(pos, axis=0), axis=1) / np.sqrt(dep[1:] * dep[:-1])) ** 2 + (1.1 * np.diff(yaw)) ** 2 + (1.1 * np.diff(pit)) ** 2))]   # what the eye sees move, in radians
    sp = CubicSpline(c, np.c_[pos, yaw, pit], bc_type='natural'); pc = PchipInterpolator(c, rest); t = np.linspace(0, c[-1], 6000); A = sp(t); B = pc(t)
    # iron out the last unevenness: walk the finished curve at one speed, and let the head turn slowly
    from scipy.ndimage import gaussian_filter1d as g
    A = np.stack([g(np.r_[2 * a[0] - a[600:0:-1], a, 2 * a[-1] - a[-2:-602:-1]], 95)[600:-600] for a in A.T], 1)
    s = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) / B[1:, 1]) ** 2 + (1.1 * np.diff(A[:, 3]) * np.cos(A[1:, 4])) ** 2 + (1.1 * np.diff(A[:, 4])) ** 2))]
    names = {k[0]: float(np.interp(c[i], t, s)) for i, k in enumerate(K) if k[0]}; return s, A, B, names
def sample(n=None, step=.075, tall=False):
    s, A, B, names = curve(tall)
    # keyframes stand closer where near things slide past each other; a turn alone needs few
    dens = np.interp(A[1:, 1], [-60, -30, -14, -9, -4], [1.45, 1.35, 1.1, .72, .66]); k = np.r_[0, np.cumsum(dens * np.sqrt((np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) / B[1:, 1]) ** 2 + (.5 * np.diff(A[:, 3]) * np.cos(A[1:, 4])) ** 2 + (.5 * np.diff(A[:, 4])) ** 2))]; n = n or int(round(k[-1] / step)) + 1; u = np.interp(np.linspace(0, k[-1], n), k, s); q = lambda X: np.stack([np.interp(u, s, X[:, i]) for i in range(X.shape[1])], 1); a, b = q(A), q(B); out = []
    for i in range(n):
        p, y, t = a[i, :3], a[i, 3], a[i, 4]; f = np.array([math.cos(y) * math.cos(t), math.sin(y) * math.cos(t), math.sin(t)]); R = basis(p, p + f); M = np.eye(4); M[:3, :3] = R.T; M[:3, 3] = p; h = b[i, 0]
        fr = dict(name=f'k{i:03d}', u=float(u[i] / s[-1]), pos=p.tolist(), rot=M.tolist(), fov=float(h), dusk=float(np.clip(b[i, 2], 0, 1)), sun=float(max(0, b[i, 3])), elev=float(b[i, 4]), lamps=float(b[i, 5]), ev=float(b[i, 6]), wb=b[i, 7:10].tolist(), w=1600, h=900)
        if tall: v = math.radians(78); fr.update(w=864, h=1536, fov=math.degrees(2 * math.atan(math.tan(v / 2) * 864 / 1536)))
        out.append(fr)
    return out, {k: v / s[-1] for k, v in names.items()}
if __name__ == '__main__':
    tall = len(sys.argv) > 2 and sys.argv[2] == 'tall'; fr, nm = sample(step=float(sys.argv[3]) if len(sys.argv) > 3 else .075, tall=tall); json.dump(fr, open(sys.argv[1], 'w')); json.dump(nm, open(sys.argv[1].replace('.json', '.names.json'), 'w'))
    P = np.array([f['pos'] for f in fr]); d = np.linalg.norm(np.diff(P, axis=0), axis=1); print(len(fr), 'keyframes', {k: round(v * (len(fr) - 1), 1) for k, v in nm.items()}); print('steps m', d.round(2).tolist())
