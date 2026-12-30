"""The places to stand in when a visitor walks by himself, and the ways between them.
Each place is one picture of everything round it, from 67.5 degrees below the horizon to 67.5 above. It is rendered in two
halves that overlap by a few pixels, a (left) and b (right), so that it fits in memory; walk_pack.py joins and packs them.
parts.py asks for pictures(); places.py <places.json> writes what the page needs to know."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan import ZA
OVER = 32; Z, FLOOR, LAT = ZA + 1.58, ZA + .02, math.radians(67.5)
# two or three steps apart, never nearer than half a metre to a thing; in an order that grows from the living room
PLACES = dict(living=(9.4, -6.3), step=(8.1, -7.4), terrace=(7.9, -9.4), hall=(7.2, -5.0), bar=(4.7, -4.6), kitchen=(2.2, -4.55), door=(-.2, -4.7), beyond=(-2.5, -4.75), bedroom=(-4.7, -5.2),
              window=(-5.4, -7.2), balcony=(-5.3, -9.8), corner=(12.6, -6.3), island=(4.6, -1.9), rail2=(4.2, -9.4), rail3=(1.0, -9.8), rail4=(-2.2, -9.9), lamp=(7.2, -2.5), stove=(2.1, -1.1))
WAYS = '''step-living living-corner step-hall living-hall hall-bar hall-lamp lamp-island bar-island island-stove bar-kitchen kitchen-door door-beyond beyond-bedroom bedroom-window window-balcony
          balcony-rail4 rail4-rail3 rail3-rail2 rail2-terrace terrace-step'''.split()
# the light of the film, and the same evening an hour later
NIGHT = dict(skygain=.055, skysat=.7, skytint=(.66, .74, .95), burn=.6, sun=0, lamps=1.0, rooms=1.2)
LOOK = {'day': dict(ev=.36, dust=0, vig=0, hz=1800, wb=(.90, 1, 1.2), sat=.94, con=1.16, dusk=1.0), 'evening': dict(ev=.80, dust=0, vig=0, hz=1800)}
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
def pictures(width=5120, spp=16, only=None):
    import flight
    side, e, out = width // 2 + OVER, OVER / width * 2 * math.pi, []
    for l in ('day', 'evening'):
        for r, p in PLACES.items():
            if only and r not in only: continue
            for s, lon in (('a', (-math.pi, e)), ('b', (-e, math.pi))):
                out.append({**flight.LIGHT, **(NIGHT if l == 'evening' else {}), **dict(name=f'{r}-{l}.{s}', pano=1, lon=lon, lat=(-LAT, LAT), pos=[*p, Z], rot=[[*R[i], (*p, Z)[i]] for i in range(3)] + [[0, 0, 0, 1]], fov=90, fstop=0, state='full', w=side, h=width * 3 // 8, spp=spp, look_=LOOK[l])})
    return out
if __name__ == '__main__': json.dump(dict(plan=drawing(), eye=Z, floor=FLOOR, lat=LAT, at=PLACES, ways=[w.split('-') for w in WAYS]), open(sys.argv[1], 'w'))
