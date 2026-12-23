"""The places to stand in when a visitor walks by himself, and the ways between them. Usage: places.py <places.json> <day.json> <evening.json> [width]
Each place is one picture of everything round it, from 67.5 degrees below the horizon to 67.5 above. It is rendered in two
halves that overlap by a few pixels, a (left) and b (right), so that it fits in memory; rooms.py joins and packs them."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
W = int(sys.argv[4]) if len(sys.argv) > 4 else 5120; OVER = 32; SIDE = W // 2 + OVER; E = OVER / W * 2 * math.pi; Z, FLOOR, LAT = 9.78, 8.22, math.radians(67.5)
# two or three steps apart, never nearer than half a metre to a thing; in an order that grows from the living room
PLACES = dict(living=(9.4, -6.3), step=(8.1, -7.4), terrace=(7.9, -9.4), hall=(7.2, -5.0), bar=(4.7, -4.6), kitchen=(2.2, -4.55), door=(-.2, -4.7), beyond=(-2.5, -4.75), bedroom=(-4.7, -5.2),
              window=(-5.4, -7.2), balcony=(-5.3, -9.8), corner=(12.6, -6.3), island=(4.6, -1.9), rail2=(4.2, -9.4), rail3=(1.0, -9.8), rail4=(-2.2, -9.9), lamp=(7.2, -2.5), stove=(2.1, -1.1))
WAYS = '''step-living living-corner step-hall living-hall hall-bar hall-lamp lamp-island bar-island island-stove bar-kitchen kitchen-door door-beyond beyond-bedroom bedroom-window window-balcony
          balcony-rail4 rail4-rail3 rail3-rail2 rail2-terrace terrace-step'''.split()
LIGHT = {'day': dict(dusk=.06, sun=6.4, elev=7.8, lamps=.85, ev=.28, wb=(.92, 1, 1.15)), 'evening': dict(dusk=1.0, sun=0, elev=3, lamps=1.1, ev=.30, wb=(.94, 1, 1.12))}
R = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]                                             # looking along +y, upright
def drawing():
    """The plan for the corner of the screen, in metres, y downwards: the terrace, the floor inside, the walls, the furniture."""
    from plan import edge, rrect, APT
    L, back = -9.7, .3; path = lambda P: 'M' + 'L'.join(f'{x:.2f} {-y:.2f}' for x, y in P); front = lambda P: sorted_run([(x, y) for x, y in P if x > L and y < back])
    def sorted_run(P):                                                             # the outline from the left of the bedroom round to the back of the living room, thinned out
        i = min(range(len(P)), key=lambda i: (round(P[i][0] - L, 1) if P[i][1] < -5 else 99)); P = P[i:] + P[:i]; return [p for j, p in enumerate(P) if j % 4 == 0 or j == len(P) - 1]
    glass, rim = front(rrect(step=.15)[0].tolist()), front(edge(APT)[0].tolist())
    return dict(rim=path([(L, back), *rim]) + 'Z', floor=path([(L, back), *glass]) + 'Z', glass=path(glass), walls=path([(L, glass[0][1]), (L, back), glass[-1]]) + path([(-1.5, -8.4), (-1.5, -5.4)]) + path([(-1.5, -4), (-1.5, back)]) + path([(6, -1.5), (6, back)]),
                things='M.5 2h3.2v1H.5ZM1 6.6a1.35 .75 0 1 1 2.7 0a1.35 .75 0 1 1-2.7 0M8.4 4.1A2.9 2.9 0 0 1 13.5 3.4L12.6 3.9A2 2 0 0 0 9.4 4.3ZM10.3 5a.6 .6 0 1 1 1.2 0a.6 .6 0 1 1-1.2 0M-9.4 2.6h2.1v2h-2.1Z')
if __name__ == '__main__':
    json.dump(dict(plan=drawing(), eye=Z, floor=FLOOR, lat=LAT, at=PLACES, ways=[w.split('-') for w in WAYS]), open(sys.argv[1], 'w'))
    for (l, d), out in zip(LIGHT.items(), sys.argv[2:4]):
        json.dump([dict(name=f'{r}-{l}.{s}', pano=1, lon=lon, lat=(-LAT, LAT), u=.775 if p[1] < -8.6 else .3, pos=[*p, Z], rot=[[*R[i], (*p, Z)[i]] for i in range(3)] + [[0, 0, 0, 1]], fov=90, w=SIDE, h=W * 3 // 8, spp=8, **d)
                   for r, p in PLACES.items() for s, lon in (('a', (-math.pi, E)), ('b', (-E, math.pi)))], open(out, 'w'))
