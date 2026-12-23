"""The rooms to look around in, by day and in the evening. Usage: pano.py <out.json> [width]
Each is rendered in two halves that overlap by a few pixels, a (left) and b (right), so that it fits in memory; rooms.py joins them."""
import sys, json, math
W = int(sys.argv[2]) if len(sys.argv) > 2 else 6144; OVER = 32; SIDE = W // 2 + OVER; E = OVER / W * 2 * math.pi; Z = 9.78
ROOMS = {'living': (8.7, -4.3), 'kitchen': (3.0, -4.45), 'bedroom': (-5.3, -4.9), 'terrace': (6.6, -9.9)}
LIGHT = {'day': dict(dusk=.06, sun=6.4, elev=7.8, lamps=.85, ev=.28, wb=(.92, 1, 1.15)), 'evening': dict(dusk=1.0, sun=0, elev=3, lamps=1.1, ev=.30, wb=(.94, 1, 1.12))}
R = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]                                             # looking along +y, upright
json.dump([dict(name=f'{r}-{l}.{s}', pano=1, lon=lon, u=.775 if r == 'terrace' else .3, pos=[*p, Z], rot=[[*R[i], (*p, Z)[i]] for i in range(3)] + [[0, 0, 0, 1]], fov=90, w=SIDE, h=W // 2, spp=8, **d) for l, d in LIGHT.items() for r, p in ROOMS.items() for s, lon in (('a', (-math.pi, E)), ('b', (-E, math.pi)))], open(sys.argv[1], 'w'))
