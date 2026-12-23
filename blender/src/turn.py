"""Turns the head towards the garden over the last stretch, so that the house stands on the left and the request form has the right.
Usage: turn.py <frames.json> <degrees> [from u]"""
import sys, json, math, numpy as np
p, deg, a = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else .86; F = json.load(open(p))
for f in F:
    t = min(1, max(0, (f['u'] - a) / (1 - a))); t = t * t * t * (t * (6 * t - 15) + 10); r = math.radians(-deg * t); c, s = math.cos(r), math.sin(r); M = np.array(f['rot']); M[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ M[:3, :3]; f['rot'] = M.tolist()
json.dump(F, open(p, 'w'))
