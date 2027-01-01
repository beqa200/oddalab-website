"""The places to stand in when a visitor walks through the home by himself, and the ways between them.
Each place is one picture of everything round it, from 67.5 degrees below the horizon to 67.5 above, at sunset and at night. It is rendered in
upright slices that overlap by a few pixels, so that it fits in memory; stands_pack.py joins them.
parts.py asks for pictures(); stands.py writes what the page needs to know."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flight as fl
F = fl.F; Z, LAT, OVER, SLICES = F + 1.60, math.radians(67.5), 32, 4
# two or three steps apart, never nearer than half a metre to a thing; in an order that grows from the living room
PLACES = dict(living=(-19.35, 4.35), sill=(-19.75, 1.15), terrace=(-20.75, -.72), rail=(-22.55, -.72), chairs=(-21.75, 1.30), sofa=(-20.45, 5.15), arch=(-17.75, 6.05), table=(-17.50, 1.02), side=(-15.10, 2.60), dining=(-16.05, 5.05),
              kitchen=(-17.60, 7.95), stove=(-18.05, 9.45), breakfast=(-20.75, 8.45), **{'pass': (-14.60, 7.90)}, hall=(-12.25, 7.88), front=(-10.10, 7.90), corner=(-7.95, 7.80), nursery=(-12.05, 6.10), child=(-11.80, 3.75),
              way=(-7.95, 5.95), bedroom=(-7.60, 4.05), chest=(-5.75, 3.55), window=(-7.72, 1.45), balcony=(-7.95, -.72))
WAYS = '''living-sill sill-terrace terrace-rail sill-chairs chairs-living living-sofa living-arch living-dining sill-table table-side side-dining dining-arch sofa-arch arch-kitchen kitchen-stove kitchen-breakfast stove-breakfast kitchen-pass pass-hall
          hall-front front-corner hall-nursery nursery-child corner-way way-bedroom bedroom-chest bedroom-window chest-window window-balcony'''.split()
# the light of the film as the camera comes into the room, and as it goes round the home an hour later
DAY = {**dict(zip(fl.LK, fl.ROOM)), 'ev': 1.02}; EVE = {**dict(zip(fl.LK, fl.LATE)), 'ev': 1.12, 'inner': 1.5}
LIGHT = dict(day=(DAY, dict(living=.0, kitchen=.9, hall=1.6, child=1.5, bed=1.1, porch=.35)), evening=(EVE, dict(living=1.5, kitchen=1.1, hall=1.1, child=1.3, bed=1.1, porch=1.)))
EV = dict(day=dict(hall=.35, front=.35, corner=.35, nursery=.12, child=.12, way=.45, bedroom=.2, chest=.2, window=.1), evening=dict(terrace=.25, rail=.25, balcony=.25, hall=-.15, front=-.15, corner=-.15, nursery=-.3, child=-.3, bedroom=-.15, chest=-.15, window=-.1))      # a little lighter or darker than the rest, where the eye would get used to it
OUTSIDE = (-26.4, -2.3)                                                            # before the corner of the house, where nothing hides the town: for what no place behind a window sees of it
BAND = (-12, 36)                                                                   # the part of the view that is kept of it, in degrees above the horizon
R = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]                                             # looking along +y, upright
def drawing():
    """The plan for the corner of the screen, in metres, y downwards: balconies, floor, walls with their doors, windows, furniture."""
    box = lambda x0, y0, x1, y1: f'M{x0:.2f} {-y0:.2f}H{x1:.2f}V{-y1:.2f}H{x0:.2f}Z'; line = lambda *P: 'M' + 'L'.join(f'{x:.2f} {-y:.2f}' for x, y in P); ring = lambda x, y, r: f'M{x - r:.2f} {-y:.2f}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0'
    W, E, S = -24.30, -4.10, .20; top, mid, hall, bed = 11.0, 7.05, 8.80, 5.13
    return dict(rim=box(-24.3, -1.75, -17.6, S) + box(-10.4, -1.75, -7.05, S), floor=f'M{W} {-S}H{E}V{-bed}H-6.3V{-hall}H-13.3V{-top}H{W}Z',
                walls=line((W, 1.1), (W, S), (-23.98, S)) + line((-17.62, S), (-16.8, S)) + line((-14.3, S), (-13.4, S)) + line((-12.7, S), (-11.4, S)) + line((-10.7, S), (-9.98, S)) + line((-7.12, S), (E, S), (E, bed), (-7.25, bed)) + line((-8.65, bed), (-10.57, bed)) + line((W, 3.6), (W, 4.6)) + line((W, 7.1), (W, 7.3)) + line((W, 10.2), (W, top), (-13.3, top), (-13.3, 8.6))
                    + line((W, mid), (-18.45, mid)) + line((-17.05, mid), (-12.85, mid)) + line((-11.65, mid), (-8.65, mid), (-8.65, bed)) + line((-7.25, bed), (-7.25, mid), (-6.3, mid), (-6.3, hall), (-9.95, hall)) + line((-10.95, hall), (-13.3, hall)) + line((-14.02, S), (-14.02, mid)) + line((-10.57, S), (-10.57, mid)),
                glass=line((-16.8, S), (-14.3, S)) + line((-12.7, S), (-11.4, S)) + line((W, 1.1), (W, 3.6)) + line((W, 4.6), (W, 7.1)) + line((W, 7.3), (W, 10.2)),
                things=box(-23.5, 5.6, -20.8, 6.6) + ring(-21.95, 4.05, .55) + box(-23.4, 2.0, -22.7, 2.7) + box(-20.8, 1.7, -20.15, 2.4) + box(-20.45, 6.3, -19.0, 6.9) + box(-19.1, 2.55, -16.0, 3.55) + box(-16.4, 6.3, -14.85, 6.9) + box(-20.85, 10.25, -13.4, 10.9) + box(-16.95, 8.98, -14.55, 9.66) + ring(-22.35, 9.05, .54) + box(-13.9, 2.55, -12.95, 4.65) + box(-10.98, 3.0, -10.66, 5.0) + box(-13.2, .5, -11.2, 1.08) + box(-10.45, 1.95, -8.3, 3.95) + box(-4.7, 2.05, -4.2, 3.75))
def looks(r, l):
    """How a place is developed: as the film is, without darker corners."""
    L = LIGHT[l][0]; return dict(ev=L['ev'] + EV[l].get(r, 0), con=L['con'], sat=L['sat'], hz=L['hz'], airk=L['airk'], dusk=L['dusk'], wb=[L['wr'], 1, L['wb']], vig=0, spread=1 / 6, fine=.8)
def one(r, l, lon=(-math.pi, math.pi), w=1280, h=480, spp=16, name=None):
    L, on = LIGHT[l]; p = (*PLACES[r], Z); g = fl.frame(15.)
    return {**g, **dict(name=name or f'{r}-{l}', s=15., pano=1, lon=lon, lat=(-LAT, LAT), pos=p, rot=[[*R[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]], fov=90, w=w, h=h, spp=spp, on=on, inner=L['inner'] / L['lamps'],
                    az=L['az'], elev=L['elev'], sun=L['sun'], warm=L['warm'], skygain=L['skygain'], skyrot=L['skyrot'], skysat=L['skysat'], skytint=[L['tr'], L['tg'], L['tb']], burn=L['burn'], lamps=L['lamps'], rooms=L['rooms'],
                    look_=looks(r, l))}
def pictures(width=8192, spp=24, only=None):
    """The slices of every place and light. Those of sunset also say how far away everything is, without the panes of the windows."""
    e, out = OVER / width * 2 * math.pi, []
    for l in LIGHT:
        for r in PLACES:
            if only and f'{r}-{l}' not in only: continue
            for i in range(SLICES): a = 2 * math.pi / SLICES; out.append({**one(r, l, (-math.pi + i * a - e, -math.pi + (i + 1) * a + e), width // SLICES + 2 * OVER, width * 3 // 8, spp, f'{r}-{l}.{i}'), 'far': l == 'day'})
    if not only: out += [outside(l, spp=spp) for l in LIGHT]
    return out
def outside(l, w=4096, spp=16):
    PLACES['outside'] = OUTSIDE; f = one('outside', l, w=w, h=round(w * (BAND[1] - BAND[0]) / 360), spp=spp); del PLACES['outside']; return {**f, 'lat': tuple(math.radians(v) for v in BAND)}
if __name__ == '__main__':
    d = lambda a, b: math.dist(PLACES[a], PLACES[b])
    for w in WAYS: a, b = w.split('-'); print(f'{w:20s} {d(a, b):.2f} m')
    print(len(PLACES), 'places', len(WAYS), 'ways', {r for r in PLACES} - {q for w in WAYS for q in w.split('-')})
