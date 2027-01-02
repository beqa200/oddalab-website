"""The panoramas of the free walk: pictures of everything round a place, from 67.5 degrees below the horizon to 67.5 above, at sunset and at night, taken in
many places all over the home (spots.py chooses them). The page puts them on the real shape of the home (walkmesh.py), so that one can walk anywhere.
Each is rendered in upright slices that overlap by a few pixels, so that it fits in memory; stands_pack.py joins them.
parts.py asks for pictures()."""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flight as fl
F = fl.F; Z, LAT, OVER, SLICES = F + 1.60, math.radians(67.5), 32, 4
PLACES = {k: tuple(v) for k, v in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/spots.json')).items()}; OUT = [k for k, (x, y) in PLACES.items() if y < .1]      # OUT: on the balconies, where nothing hides the town
# the light of the film as the camera comes into the room, and as it goes round the home an hour later
DAY = {**dict(zip(fl.LK, fl.ROOM)), 'ev': 1.06}; EVE = {**dict(zip(fl.LK, fl.LATE)), 'ev': 1.12, 'inner': 1.5}
LIGHT = dict(day=(DAY, dict(living=.0, kitchen=.9, hall=1.6, child=1.5, bed=1.1, porch=.35)), evening=(EVE, dict(living=1.5, kitchen=1.1, hall=1.1, child=1.3, bed=1.1, porch=1.)))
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
def looks(l):
    """How the panoramas are developed: as the film is, without darker corners, and all of them the same, because the eye sees several of them at once."""
    L = LIGHT[l][0]; return dict(ev=L['ev'], con=L['con'], sat=L['sat'], hz=L['hz'], airk=L['airk'], dusk=L['dusk'], wb=[L['wr'], 1, L['wb']], vig=0, spread=1 / 6, fine=.8)
# The town behind the windows, seen from in front of them, where no glass and no railing is in the way: half a panorama each, two slices from the one that is named
TOWN = dict(west=((-27.6, 5.0), 0), south=((-14.5, -4.2), 3))
def one(r, l, lon=(-math.pi, math.pi), w=1280, h=480, spp=16, name=None, lat=(-LAT, LAT)):
    L, on = LIGHT[l]; p = (*(PLACES.get(r) or TOWN[r][0]), Z); g = fl.frame(15.)
    return {**g, **dict(name=name or f'{r}-{l}', s=15., pano=1, lon=lon, lat=lat, pos=p, rot=[[*R[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]], fov=90, w=w, h=h, spp=spp, on=on, inner=L['inner'] / L['lamps'],
                    az=L['az'], elev=L['elev'], sun=L['sun'], warm=L['warm'], skygain=L['skygain'], skyrot=L['skyrot'], skysat=L['skysat'], skytint=[L['tr'], L['tg'], L['tb']], burn=L['burn'], lamps=L['lamps'], rooms=L['rooms'],
                    look_=looks(l))}
def pictures(width=8192, spp=24):
    """The slices of every place and light. Those of sunset also say how far away everything is, without the panes of the windows."""
    e, out, a = OVER / width * 2 * math.pi, [], 2 * math.pi / SLICES
    for l in LIGHT:
        for r in (*PLACES, *TOWN):
            for k in range(2 if r in TOWN else SLICES): i = (TOWN[r][1] + k) % SLICES if r in TOWN else k; out.append({**one(r, l, (-math.pi + i * a - e, -math.pi + (i + 1) * a + e), width // SLICES + 2 * OVER, width * 3 // 8, spp, f'{r}-{l}.{k}'), 'far': l == 'day'})
    return out
# what was put right after the panoramas had been made, a box in the room each. Only the part of every panorama where one sees it is rendered again, and stands_pack.py lays it over the old one
MENDED = dict(cabinet=((-16.95, 6.32, F - .01), (-14.30, 7.06, F + .74)))
def part(r, what, width=8192):
    """Where a mended thing is in the panorama of a place: x0, y0, x1, y1 in its pixels."""
    import numpy as np; lo, hi = np.array(MENDED[what]); g = np.stack(np.meshgrid(*(np.linspace(a, b, 24) for a, b in zip(lo, hi)), indexing='ij'), -1).reshape(-1, 3) - (*PLACES[r], Z)
    lon = np.arctan2(g[:, 0], g[:, 1]); mid = math.atan2(*((lo + hi) / 2 - (*PLACES[r], Z))[:2]); lon = mid + (lon - mid + math.pi) % (2 * math.pi) - math.pi; u = (lon / 2 / math.pi + .5) * width; v = (.5 - np.arcsin(g[:, 2] / np.linalg.norm(g, axis=1)) / 2 / LAT) * width * 3 / 8
    return max(int(u.min() - 24) // 8 * 8, 0), max(int(v.min() - 24) // 8 * 8, 0), min(-int(-u.max() - 24) // 8 * 8, width), min(-int(-v.max() - 24) // 8 * 8, width * 3 // 8)
def parts(what, places, width=8192, spp=24):
    out = []
    for l in LIGHT:
        for r in places: x0, y0, x1, y1 = part(r, what, width); q = 2 * math.pi / width; out.append({**one(r, l, (-math.pi + x0 * q, -math.pi + x1 * q), x1 - x0, y1 - y0, spp, f'{r}-{l}.{what}', (LAT - y1 * q, LAT - y0 * q)), 'far': l == 'day'})
    return out
if __name__ == '__main__': print(len(PLACES), 'places,', len(OUT), 'of them outdoors')
