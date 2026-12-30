"""The camera's one flight: over the river, across the quay into the court, up the facade, over the balcony into the apartment.
Usage: flight.py <out.json> [kind=wide|tall] [n=frames] [size=WxH] [spp=16] """
import sys, json, math, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
# name, position, look at, field of view, distance of what matters, focus, f-stop, slowness (more frames, more scroll), lamps, rooms
K = [
 ('river',   (-60, -246, 2.6),    (2, 0, 40),       50, 180, 240, 0, 1.0),
 ('',        (-35, -152, 3.6),    (4, 0, 24.5),     53, 110, 150, 0, 1.0),
 ('quay',    (-21, -106, 3.2),    (1, -2, 20.5),    59, 60,  100, 0, 1.0),
 ('',        (-7, -76, 2.7),      (-3, -4, 17.5),   66, 28,  70,  0, 1.0),
 ('garden',  (3.5, -59, 2.0),     (-8, 0, 15.5),    70, 14,  55,  2.0, 1.0),
 ('',        (10.6, -48, 1.75),   (-12, 0, 15.8),   71, 12,  50,  2.0, 1.1),
 ('court',   (13.6, -39.5, 2.1),  (-13, 0, 17.5),   70, 14,  42,  2.8, 1.2),
 ('',        (17.0, -33.5, 6.0),  (-8, -2, 21.5),   68, 16,  36,  2.8, 1.0),
 ('rise',    (19.8, -28.5, 14.0), (-1.5, -4, 24.5), 65, 16,  28,  2.8, 1.0),
 ('',        (20.6, -23.8, 22.0), (3, -7, 27.2),    62, 13,  20,  2.4, 1.0),
 ('balcony', (18.6, -17.8, 27.2), (6.5, -8.8, 27.9), 58, 7.5, 11, 1.8, 1.3),
 ('',        (15.2, -15.0, 28.2), (7.4, -7.6, 27.6), 58, 5.5, 8.5, 1.8, 1.2),
 ('',        (11.6, -12.9, 28.2), (7.9, -4.4, 27.5), 62, 4.5, 7,  2.2, 1.0),
 ('door',    (9.3, -10.3, 28.0),  (8.3, -.6, 27.4), 67, 4.0, 7,  2.8, 1.0),
 ('raw',     (8.5, -7.3, 27.86),  (9.0, .8, 27.35), 71, 4.5, 6,  4.0, 1.4),
 ('',        (7.9, -5.6, 27.82),  (11.6, .1, 27.3), 72, 4.5, 6,  4.0, 1.0),
 ('bare',    (7.2, -4.2, 27.80),  (13.6, -2.2, 27.25), 72, 4.8, 6, 4.0, 1.3),
 ('',        (6.75, -3.35, 27.78), (13.4, -5.0, 27.2), 72, 4.8, 6, 3.6, 1.4),
 ('living',  (6.9, -3.0, 27.76),  (13.0, -6.8, 27.2), 71, 4.8, 6, 3.2, 1.4),
 ('sunset',  (8.1, -3.6, 27.72),  (12.4, -11.5, 27.3), 66, 5.0, 7, 2.8, 3.0),
]
LIGHT = dict(sky='evening', skyrot=0, az=-15, elev=7, sun=10, warm=.85, skygain=.5, skysat=1.15, burn=1.0, lamps=1.0, rooms=1.4)
from places import NIGHT
TALL = {4: (-2, 0, 17), 5: (-3, -2, 17.5), 6: (-2, -4, 19), 7: (0, -5, 22.5), 8: (2.5, -6, 25.2), 9: (5, -7.5, 27.4), 19: (12.7, -8.0, 27.3)}      # an upright picture looks straight at the tower
def curve(tall=False):
    P = np.array([[*k[1], *(TALL.get(i, k[2]) if tall else k[2])] for i, k in enumerate(K)], 'f8'); pos, look = P[:, :3], P[:, 3:]; d = look - pos; yaw = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); pit = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); rest = np.array([k[3:] for k in K], 'f8'); dep = rest[:, 1]
    c = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(pos, axis=0), axis=1) / np.sqrt(dep[1:] * dep[:-1])) ** 2 + (1.1 * np.diff(yaw)) ** 2 + (1.1 * np.diff(pit)) ** 2))]
    t = np.linspace(0, c[-1], 8000); A = CubicSpline(c, np.c_[pos, yaw, pit], bc_type='natural')(t); lr = rest.copy(); lr[:, [1, 2]] = np.log(lr[:, [1, 2]]); lr[:, 3] = 1 / np.where(lr[:, 3] > 0, lr[:, 3], 40); B = PchipInterpolator(c, lr)(t); B[:, [1, 2]] = np.exp(B[:, [1, 2]])
    sm = lambda a, s: gaussian_filter1d(np.r_[2 * a[0] - a[1200:0:-1], a, 2 * a[-1] - a[-2:-1202:-1]], s)[1200:-1200]; A = np.stack([sm(a, 130) for a in A.T], 1); B = np.stack([gaussian_filter1d(b, 90, mode='nearest') for b in B.T], 1)
    v = np.sqrt((np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) / B[1:, 1]) ** 2 + (1.1 * np.diff(A[:, 3]) * np.cos(A[1:, 4])) ** 2 + (1.1 * np.diff(A[:, 4])) ** 2) * B[1:, 4]; s = np.r_[0, np.cumsum(v)]; names = {k[0]: float(np.interp(c[i], t, s) / s[-1]) for i, k in enumerate(K) if k[0]}; return s / s[-1], A, B, names, s[-1]
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def frames(n, tall=False, us=None, w=2560, h=1440, spp=16):
    """The pictures to render. Where the room changes (raw, finished, furnished) a picture is rendered in both states and mixed later: `of` names it, `share` is its part."""
    s, A, B, nm, total = curve(tall); u = np.linspace(0, 1, n) if us is None else np.asarray(us); a = np.stack([np.interp(u, s, x) for x in A.T], 1); b = np.stack([np.interp(u, s, x) for x in B.T], 1); out = []
    t1, t2, wd = nm['raw'] + .66 * (nm['bare'] - nm['raw']), nm['bare'] + .50 * (nm['living'] - nm['bare']), .024; into = ss(nm['door'] - .035, nm['raw'], u); far = 1 - ss(nm['quay'], nm['garden'], u)
    for i in range(len(u)):
        p, y, q = a[i, :3], a[i, 3], a[i, 4]; f = np.array([math.cos(y) * math.cos(q), math.sin(y) * math.cos(q), math.sin(q)]); st = 1 / b[i, 3]; name = f'{"t" if tall else "w"}{i:03d}'; k1, k2 = float(ss(t1 - wd, t1 + wd, u[i])), float(ss(t2 - wd, t2 + wd, u[i])); k3 = float(ss(nm['living'] + .006, .985, u[i])); share = dict(raw=1 - k1, bare=k1 * (1 - k2), full=k2 * (1 - k3), night=k3)
        fr = dict(LIGHT, u=round(float(u[i]), 6), of=name, pos=[round(float(v), 5) for v in p], look=[round(float(v), 5) for v in p + f * 10], fov=round(float(b[i, 0]), 4), focus=round(float(b[i, 2]), 3), fstop=round(float(st), 3) if st < 30 else 0, w=w, h=h, spp=spp)
        if tall: v = math.radians(TALLV[0] + (TALLV[1] - TALLV[0]) * float(into[i]) - 13 * float(1 - ss(0, nm['garden'], u[i]))); fr['fov'] = round(math.degrees(2 * math.atan(math.tan(v / 2) * w / h)), 4)
        if into[i] > 0 or u[i] > nm['balcony']: fr['beams'] = 1
        for state, sh in share.items():
            if sh < .004: continue
            e = float(into[i]); room = dict(wb=(1 - .10 * e, 1, 1 + .20 * e), sat=1.08 - .14 * e, con=1.12 + .08 * e); lk = dict(room, **dict(raw=dict(ev=.3 + .25 * e, dust=.0028 * e), bare=dict(ev=-.10, dust=.0015), full=dict(ev=.06, dust=.001), night=dict(ev=.75, dust=0, wb=(1, 1, 1), con=1.12))[state]); lk['hz'] = 1800 + 900 * float(far[i]); lk['ev'] = round(lk['ev'] - .12 * float(far[i]), 4)
            if state == 'night': out.append(dict(fr, **NIGHT, name=name + ('' if sh > .996 else '.night'), state='full', beams=0, share=round(sh, 4), look_=lk)); continue
            out.append(dict(fr, name=name + ('' if sh > .996 else '.' + state), state=state, share=round(sh, 4), lamps=round(1.0 + (.4 * float(ss(nm['balcony'], nm['raw'], u[i])) if state == 'raw' else 0), 4), look_=lk))
    return out, nm, total
TALLV = (74, 84)                                         # how much an upright picture sees from top to bottom, outside and in the room; it begins 13 degrees narrower, so that the towers are large from the first moment
if __name__ == '__main__':
    o = dict(x.split('=') for x in sys.argv[2:]); tall = o.get('kind', 'wide') == 'tall'; W, H = (int(v) for v in o.get('size', '1080x1920' if tall else '2560x1440').split('x')); fr, nm, tot = frames(int(o.get('n', 320)), tall, None, W, H, int(o.get('spp', 16))); json.dump(fr, open(sys.argv[1], 'w')); json.dump(nm, open(sys.argv[1].replace('.json', '.names.json'), 'w')); print(len(fr), 'renders, length', round(tot, 2), {k: round(v, 3) for k, v in nm.items()})
