"""Adds pictures half-way between the first ones of a film, where the walk passes close by the reeds.   between.py <frames.json> <how many>"""
import sys, json, numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation as R, Slerp
p, n = sys.argv[1], int(sys.argv[2]); F = json.load(open(p)); assert not any(f['name'][-1] == 'b' for f in F)
u = [f['u'] for f in F]; pos = CubicSpline(u, [f['pos'] for f in F]); rot = Slerp(u, R.from_matrix([np.array(f['rot'])[:3, :3] for f in F])); out = []
for i, f in enumerate(F):
    out.append(f)
    if i < n:
        g, t = F[i + 1], (u[i] + u[i + 1]) / 2; M = np.eye(4); M[:3, :3] = rot(t).as_matrix(); M[:3, 3] = pos(t); m = lambda k: ((np.array(f[k]) + np.array(g[k])) / 2).tolist()
        out.append({**f, 'name': f['name'] + 'b', 'u': t, 'pos': pos(t).tolist(), 'rot': M.tolist(), **{k: m(k) for k in ('fov', 'dusk', 'sun', 'elev', 'lamps', 'ev', 'wb')}})
json.dump(out, open(p, 'w'))
