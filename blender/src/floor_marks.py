"""Where the floors of the tower lie in the picture of the floor selector.   floor_marks.py <floors.json of the page>
Every floor is one band along the outer edge of its terrace, seen from the camera of stills.py; the page marks it when it is chosen."""
import sys, json, math, numpy as np
from plan import LEVELS, ROOF, CEIL, H, edge, rrect
import stills
def crown(): P, n, _ = rrect(inset=3.6); return P + n * 2.35
def band(f, n):
    """The outline that floor n shows to the camera of frame f: along the edge of its own floor, and back along the edge of the one above."""
    w, h = f['w'], f['h']; F = np.subtract(f['look'], f['pos']); F = F / np.linalg.norm(F); r = np.cross(F, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, F); t = math.tan(math.radians(f['fov'] / 2)); C = np.array(f['pos'])
    def run(E, z):
        d = E - C[:2]; a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); i, j = int(a.argmin()), int(a.argmax()); m = len(E); one = [k % m for k in range(i, i + (j - i) % m + 1)]; two = [k % m for k in range(j, j + (i - j) % m + 1)][::-1]
        k = min((one, two), key=lambda q: np.linalg.norm(d[q], axis=1).mean()); X = np.c_[E[k], np.full(len(k), z)] - C; y = X @ F; return np.c_[(X @ r / y / t + 1) / 2 * w, (1 - X @ u / y / t * w / h) / 2 * h]       # between the two ends that the eye can see, the nearer way round
    k = n - 2; lo = run(edge(0)[0], .2) if n == 1 else run(crown(), ROOF + .1) if n == 12 else run(edge(k)[0], LEVELS[k] + .06); hi = run(edge(0)[0], LEVELS[0] - .30) if n == 1 else run(crown(), ROOF + CEIL) if n == 12 else run(edge(k + 1)[0] if k + 1 < len(LEVELS) else edge(k)[0], LEVELS[k] + H - .30); return lo[::3], hi[::3]
def main(out):
    R = {}
    for kind, name in (('wide', 'floors'), ('tall', 'floors-m')):
        f = next(q for q in stills.pictures() if q['name'] == name); p = lambda P: 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in P); L = []
        for n in range(1, 13): lo, hi = band(f, n); L.append(dict(floor=n, line=p(lo), area=p(np.r_[lo, hi[::-1]]) + 'Z'))
        R[kind] = dict(box=f'0 0 {f["w"]} {f["h"]}', floors=L)
    json.dump(R, open(out, 'w'), separators=(',', ':'))
if __name__ == '__main__': main(sys.argv[1])
