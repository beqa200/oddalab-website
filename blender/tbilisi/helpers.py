"""Who can help on the way. Between two places there are corners that neither of them sees: what lies beyond a door one passes, say. Often a third
place sees them, and the page then takes them from its picture (site/src/walk/visit.js). This finds, for every way and both directions, the one place or two
that see most of what the two ends do not; what lies ahead counts for more, because that is where one looks.
Usage: helpers.py <dir with the distances, <place>.npz>   prints what is hidden on every way, in thousandths of all directions, and who helps"""
import sys, os, math, numpy as np, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
import stands; AHEAD, BESIDE = 55, .25; W, H = 360, 135; N = 960, 360; LAT = stands.LAT
def cloud(a):
    """Everything a place sees, as points."""
    p, r = a; z = cv2.resize(np.load(f'{p}/{r}.npz')['z'].astype('f4'), N, interpolation=cv2.INTER_NEAREST); lon = ((np.arange(N[0]) + .5) / N[0] - .5) * 2 * math.pi; lat = (.5 - (np.arange(N[1]) + .5) / N[1]) * 2 * LAT
    lon, lat = np.meshgrid(lon, lat); k = z < 60; z = z[k]; lon = lon[k]; lat = lat[k]; x, y = stands.PLACES[r]; return r, np.stack([x + z * np.cos(lat) * np.sin(lon), y + z * np.cos(lat) * np.cos(lon), z * np.sin(lat)], 1).astype('f4')
def way(a):
    w, C = a; A, B = (np.array(stands.PLACES[n]) for n in w); area = np.cos((.5 - (np.arange(H) + .5) / H) * 2 * LAT)[:, None] * np.ones(W); hidden, G = 0, []
    to = math.degrees(math.atan2(*(B - A))); off = np.abs(((np.arange(W) + .5) / W * 360 - 180 - to + 180) % 360 - 180); area = area * np.where(off < AHEAD, 1, BESIDE)
    for f in (.2, .4, .6, .8):
        P = A + (B - A) * f; Z = {}
        for r, X in C.items():
            d = X - np.array([*P, 0], 'f4'); q = np.linalg.norm(d, axis=1); i = ((np.arctan2(d[:, 0], d[:, 1]) / 2 / math.pi + .5) * W).astype(int) % W; j = ((.5 - np.arcsin(d[:, 2] / np.maximum(q, 1e-3)) / 2 / LAT) * H).astype(int); k = (j >= 0) & (j < H) & (q > .15); z = np.full(W * H, 1e4, 'f4'); np.minimum.at(z, j[k] * W + i[k], q[k]); Z[r] = z.reshape(H, W)
        top = np.min(list(Z.values()), 0); near = cv2.erode(np.pad(top, ((1, 1), (1, 1)), mode='wrap'), np.ones((3, 3)))[1:-1, 1:-1]; top = np.where(top > near * 1.25, near, top)      # what shines through the gaps of a wall does not count
        seen = {r: cv2.dilate((z < top * 1.08 + .03).astype('u1'), np.ones((3, 3), 'u1')) > 0 for r, z in Z.items()}; open_ = (top < 1e3) & ~seen[w[0]] & ~seen[w[1]]; hidden += area[open_].sum()
        G.append((open_, {r: m for r, m in seen.items() if r not in w}))
    n = 4 * area.sum() / 1000; L = []
    for _ in range(2):                                                            # the best one, and the one that adds most to it
        v, r = max((sum(area[o & m[r]].sum() for o, m in G) / n, r) for r in G[0][1]); L.append((v, r)); G = [(o & ~m[r], m) for o, m in G]
    return w, hidden / n, L
def find(src, least=.4, more=.5):
    with ProcessPoolExecutor(4) as ex:
        C = dict(ex.map(cloud, [(src, r) for r in stands.PLACES if os.path.exists(f'{src}/{r}.npz')])); near = lambda w: {r: c for r, c in C.items() if min(math.dist(stands.PLACES[r], stands.PLACES[q]) for q in w) < 7}
        out = {}
        for w, h, L in ex.map(way, [(q, near(q)) for w in stands.WAYS for q in (w.split('-'), w.split('-')[::-1]) if all(r in C for r in q)]): print('-'.join(w).ljust(20), f'{h:5.1f}', *[f'{r} {v:.1f}' for v, r in L], flush=True); H = [r for (v, r), k in zip(L, (least, more)) if v >= k]; H and out.update({'-'.join(w): H})
    return out
if __name__ == '__main__': print(find(sys.argv[1]))
