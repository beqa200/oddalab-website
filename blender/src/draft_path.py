"""The flight of the draft film: over the city to the hillside and down to the pond, where the walk that is already rendered begins. Usage: draft_path.py <gen dir with wide.json and tall.json> <out dir> [step]"""
import sys, json, math, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d as gauss
from path import basis
#    name      position            look              vertical angle: wide, tall
K = [('city',   (230, -1560, 400),  (10, -250, -20),  29, 46),
     ('',       (150, -960, 285),   (4, -130, -6),    30, 48),
     ('hill',   (62, -470, 172),    (0, -40, 2),      31, 50),
     ('',       (8, -230, 92),      (-1, -6, 6),      32, 54),
     ('',       (-24, -128, 42),    (-2, 0, 8),       33.5, 62),
     ('',       (-25, -84, 14),     (-4, 0, 8.6),     34.5, 72),
     ('house',  None,               None,             0, 0)]
def flight(gen, tall, step):
    F0 = json.load(open(f'{gen}/{"tall" if tall else "wide"}.json'))[0]; end = np.array(F0['pos']); M0 = np.array(F0['rot']); asp = F0['h'] / F0['w']; v0 = math.degrees(2 * math.atan(math.tan(math.radians(F0['fov']) / 2) * asp)); f0 = -M0[:3, 2]
    P, L, V = [], [], []
    for n, p, l, vw, vt in K:
        if p is None: p, l, v = end, end + f0 * 58, v0
        else: v = vt if tall else vw; p, l = np.array(p, 'f8'), np.array(l, 'f8')
        P.append(p); L.append(l); V.append(v)
    P, L = np.array(P), np.array(L); D = L - P; dist = np.linalg.norm(D, axis=1); yaw = np.unwrap(np.arctan2(D[:, 1], D[:, 0])); pit = np.arcsin(D[:, 2] / dist); ld = np.log(dist)
    c = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(P, axis=0), axis=1) / np.sqrt(dist[1:] * dist[:-1])) ** 2 + np.diff(yaw) ** 2 + np.diff(pit) ** 2))]; t = np.linspace(0, c[-1], 5000)
    # what is looked at moves smoothly, and so does the way from it to the eye
    A = np.c_[CubicSpline(c, np.c_[L, yaw, pit, ld], bc_type='natural')(t), PchipInterpolator(c, np.array(V, 'f8')[:, None])(t)]; k = 170; A = np.stack([gauss(np.r_[2 * a[0] - a[600:0:-1], a, 2 * a[-1] - a[-2:-602:-1]], k)[600:-600] for a in A.T], 1); Y, T, R = A[:, 3], A[:, 4], np.exp(A[:, 5]); d = np.stack([np.cos(Y) * np.cos(T), np.sin(Y) * np.cos(T), np.sin(T)], 1); Q = A[:, :3] - d * R[:, None]
    w = np.clip((t / t[-1] - .9) / .1, 0, 1)[:, None] ** 2; Q = Q + (end - Q[-1]) * w; A[:, 6] += (v0 - A[-1, 6]) * w[:, 0]                    # it ends exactly where the walk begins
    near = np.maximum(R * .62, 12); s = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(Q, axis=0), axis=1) / near[1:]) ** 2 + (.6 * np.diff(Y) * np.cos(T[1:])) ** 2 + (.6 * np.diff(T)) ** 2))]
    m = s / step; n = int(round(m[-1])) + 1; u = np.interp(np.linspace(0, m[-1], n), m, np.arange(len(t))); at = lambda X: np.interp(u, np.arange(len(t)), X); out = []
    for i in range(n):
        p = np.array([at(Q[:, j])[i] for j in range(3)]); f = np.array([math.cos(at(Y)[i]) * math.cos(at(T)[i]), math.sin(at(Y)[i]) * math.cos(at(T)[i]), math.sin(at(T)[i])]); M = np.eye(4); M[:3, :3] = basis(p, p + f).T; M[:3, 3] = p; v = at(A[:, 6])[i]; hf = math.degrees(2 * math.atan(math.tan(math.radians(v) / 2) / asp))
        fr = dict(name=f'kair{i:03d}', u=float(np.interp(u[i], np.arange(len(t)), s) / s[-1]), pos=p.tolist(), rot=M.tolist(), fov=float(hf), dusk=0., sun=6.6, elev=9., lamps=1.7, ev=-.05 + .3 * float(np.clip((-p[1] - 100) / 900, 0, 1)), wb=[1, 1, 1], air=1, w=720 if tall else 1600, h=1280 if tall else 900); out.append(fr)
    out[-1].update(pos=F0['pos'], rot=F0['rot'], fov=F0['fov'], ev=F0['ev']); names = {n_: float(np.interp(ci, t, s) / s[-1]) for (n_, *_), ci in zip(K, c) if n_}; return out, names
if __name__ == '__main__':
    gen, out = sys.argv[1:3]; step = float(sys.argv[3]) if len(sys.argv) > 3 else .09
    for kind in ('wide', 'tall'):
        F, names = flight(gen, kind == 'tall', step); json.dump(F, open(f'{out}/air_{kind}.json', 'w')); json.dump(names, open(f'{out}/air_{kind}.names.json', 'w')); print(kind, len(F), names); print([(i, round(f['u'], 2), [round(v) for v in f['pos']]) for i, f in enumerate(F)][::4])
