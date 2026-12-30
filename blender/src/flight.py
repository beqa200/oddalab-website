"""The camera's one flight: above a sea of evening cloud, down through it, over the river and the quay into the court, up the
facade, over the balcony into the apartment. There the raw room becomes a home before the visitor's eyes, and the evening goes on into night.
Usage: flight.py <out.json> [kind=wide|tall] [n=frames] [size=WxH] [spp=16] """
import sys, json, math, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
# name, when it is reached (picture of 540), position, look at, field of view, distance of what matters, focus, f-stop
K = [
 ('river',   0,   (-172, -236, 44.0),  (16, 6, 46.5),     46, 200, 240, 0),
 ('',        34,  (-150, -222, 38.0),  (12, 5, 42),       48, 130, 220, 0),
 ('dive',    62,  (-112, -200, 23.0),  (6, 2, 31),        52, 60, 200, 0),
 ('',        84,  (-68, -168, 8.0),    (3, 0, 24.5),      56, 60, 160, 0),
 ('quay',    112, (-27, -116, 3.4),    (1, -2, 21),       60, 50, 110, 0),
 ('',        132, (-7, -76, 2.7),      (-3, -4, 17.5),    66, 28, 70,  0),
 ('garden',  150, (3.5, -59, 2.0),     (-8, 0, 15.5),     70, 14, 55,  2.0),
 ('',        165, (10.6, -48, 1.75),   (-12, 0, 15.8),    71, 12, 50,  2.0),
 ('court',   182, (13.6, -39.5, 2.1),  (-13, 0, 17.5),    70, 14, 42,  2.8),
 ('',        198, (17.0, -33.5, 6.0),  (-8, -2, 21.5),    68, 16, 36,  2.8),
 ('rise',    214, (19.8, -28.5, 14.0), (-1.5, -4, 24.5),  65, 16, 28,  2.8),
 ('',        234, (20.6, -23.8, 22.0), (3, -7, 27.2),     62, 13, 20,  2.4),
 ('balcony', 256, (18.6, -17.8, 27.2), (6.5, -8.8, 27.9), 58, 7.5, 11, 1.8),
 ('',        272, (15.2, -15.0, 28.2), (7.4, -7.6, 27.6), 58, 5.5, 8.5, 1.8),
 ('',        286, (11.6, -12.9, 28.2), (7.9, -4.4, 27.5), 62, 4.5, 7,  2.2),
 ('door',    300, (9.3, -10.3, 28.0),  (8.5, -.6, 27.4),  67, 4.0, 7,  2.8),
 ('raw',     322, (8.45, -7.35, 27.86), (9.2, .8, 27.35), 72, 4.5, 6,  4.0),
 ('',        372, (8.2, -6.9, 27.84),  (9.9, .7, 27.35),  72, 4.5, 6,  4.0),
 ('bare',    428, (7.6, -5.6, 27.80),  (11.6, 0, 27.30),  72, 4.8, 6,  4.0),
 ('',        466, (7.05, -4.2, 27.78), (13.3, -2.6, 27.2), 72, 4.8, 6, 3.6),
 ('living',  506, (6.9, -3.1, 27.76),  (13.0, -6.5, 27.2), 71, 4.8, 6, 3.2),
 ('sunset',  539, (8.1, -3.6, 27.72),  (12.4, -11.5, 27.3), 66, 5.0, 7, 2.8),
]
BUILD = (318, 500)                                       # from which picture to which the room is made
LIGHT = dict(sky='belfast', skyrot=-20, az=-15, elev=7, sun=13, warm=.72, skygain=.5, skysat=1.1, burn=1.0, lamps=1.0, rooms=1.4)
from places import NIGHT
TALL = {0: (6, 6, 47), 1: (5, 4, 42), 2: (2, 2, 31), 3: (0, 0, 22), 4: (-1, 0, 18), 5: (-2, 0, 17), 6: (-3, -2, 17.5), 7: (-2, -4, 19), 8: (0, -5, 22.5), 9: (2.5, -6, 25.2), 10: (5, -7.5, 27.4), 21: (12.7, -8.0, 27.3)}      # an upright picture looks straight at the tower
END = K[-1][1]; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def curve(tall=False):
    """The way through all the places, smooth in every way; and at which part of it the camera is at which moment."""
    P = np.array([[*k[2], *(TALL.get(i, k[3]) if tall else k[3])] for i, k in enumerate(K)], 'f8'); pos, look = P[:, :3], P[:, 3:]; d = look - pos; yaw = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); pit = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); rest = np.array([k[4:] for k in K], 'f8'); dep = rest[:, 1]
    c = np.r_[0, np.cumsum(np.sqrt((np.linalg.norm(np.diff(pos, axis=0), axis=1) / np.sqrt(dep[1:] * dep[:-1])) ** 2 + (1.1 * np.diff(yaw)) ** 2 + (1.1 * np.diff(pit)) ** 2))]
    t = np.linspace(0, c[-1], 8000); A = CubicSpline(c, np.c_[pos, yaw, pit], bc_type='natural')(t); lr = rest.copy(); lr[:, [1, 2]] = np.log(lr[:, [1, 2]]); lr[:, 3] = 1 / np.where(lr[:, 3] > 0, lr[:, 3], 40); B = PchipInterpolator(c, lr)(t); B[:, [1, 2]] = np.exp(B[:, [1, 2]])
    sm = lambda a, s: gaussian_filter1d(np.r_[2 * a[0] - a[1200:0:-1], a, 2 * a[-1] - a[-2:-1202:-1]], s)[1200:-1200]; A = np.stack([sm(a, 110) for a in A.T], 1); B = np.stack([gaussian_filter1d(b, 80, mode='nearest') for b in B.T], 1)
    f = np.linspace(0, END, 4000); q = PchipInterpolator([k[1] for k in K], c)(f); q = np.maximum.accumulate(sm(q, 60)); q = (q - q[0]) / (q[-1] - q[0]) * c[-1]     # the speed changes gently
    return f / END, np.stack([np.interp(q, t, a) for a in A.T], 1), np.stack([np.interp(q, t, b) for b in B.T], 1), {k[0]: k[1] / END for k in K if k[0]}
def along(u, *kv):
    """A number that changes along the flight: (name or picture, value), ..."""
    nm = {k[0]: k[1] for k in K if k[0]}; x = [nm.get(k, k) / END for k, _ in kv]; return float(PchipInterpolator(x, [v for _, v in kv])(np.clip(u, x[0], x[-1])))
def frames(n, tall=False, us=None, w=3200, h=1800, spp=16):
    """The pictures to render. From living room to night a picture is rendered in both lights and mixed later: `of` names it, `share` is its part."""
    s, A, B, nm = curve(tall); u = np.linspace(0, 1, n) if us is None else np.asarray(us); a = np.stack([np.interp(u, s, x) for x in A.T], 1); b = np.stack([np.interp(u, s, x) for x in B.T], 1); out = []; into = ss(nm['door'] - .03, nm['raw'], u)
    for i in range(len(u)):
        v = float(u[i]); p, y, q = a[i, :3], a[i, 3], a[i, 4]; f = np.array([math.cos(y) * math.cos(q), math.sin(y) * math.cos(q), math.sin(q)]); st = 1 / b[i, 3]; e = float(into[i]); k3 = float(ss(nm['living'] + .008, .985, v)); b0, b1 = (x / END for x in BUILD); bd = (v - b0) / (b1 - b0); state = 'raw' if bd <= 0 else 'build' if bd < 1 else 'full'; name = f'{"t" if tall else "w"}{i:03d}'; g = lambda *kv: round(along(v, *kv), 4)
        fr = dict(LIGHT, u=round(v, 6), of=name, pos=[round(float(x), 5) for x in p], look=[round(float(x), 5) for x in p + f * 10], fov=round(float(b[i, 0]), 4), focus=round(float(b[i, 2]), 3), fstop=round(float(st), 3) if st < 30 else 0, w=w, h=h, spp=spp, state=state)
        if tall: x = math.radians(TALLV[0] + (TALLV[1] - TALLV[0]) * e - 22 * float(1 - ss(0, nm['garden'], v))); fr['fov'] = round(math.degrees(2 * math.atan(math.tan(x / 2) * w / h)), 4)
        # above the clouds one looks towards the sun; by the time they have closed behind the camera it stands where it lights the front of the house
        fr.update(az=g(('river', 32), (34, 28), (84, -4), ('quay', -15), ('sunset', -15)), elev=g(('river', 5), ('quay', 7), ('sunset', 7)), skyrot=g(('river', -70), (62, -72), ('garden', -96), ('rise', -98), (290, -26), ('raw', -20), ('sunset', -20)), sun=g(('river', 12), ('quay', 19), ('balcony', 17), ('raw', 13), ('sunset', 13)))
        if v < nm['garden']: fr['cloud'] = dict(top=g(('river', 25.5), (34, 25), ('dive', 25), (84, 17), ('quay', 6), ('garden', 2)), cover=g(('river', 1), ('dive', 1), (84, .72), ('quay', .42), ('garden', .1)), thick=g(('river', .14), ('dive', .13), (84, .05), ('quay', .022), ('garden', .0)), deep=g(('river', 22), ('dive', 22), ('quay', 9), ('garden', 9)), scale=190, fine=38, erode=.57, sunlight=g(('river', 2.1), ('dive', 1.7), ('quay', 1.6), ('garden', 1.6)), sky=.45, disc=g(('river', 1.5), ('dive', .8), (84, 0), ('garden', 0)), drift=(v * 420, v * 160, v * 60))
        if e > 0 or v > nm['balcony']: fr['beams'] = 1
        if state == 'build': fr['build'] = round(bd, 6)
        room = dict(wb=(1 - .08 * e, 1, 1 + .18 * e), sat=1.06 - .10 * e, con=1.13 + .05 * e, hz=g(('river', 2700), ('quay', 2500), ('garden', 1900), ('sunset', 1800)))
        day = dict(room, con=round(room['con'] + g(('river', .10), ('quay', .04), ('garden', 0)), 4), sat=round(room['sat'] + g(('river', .12), ('quay', .03), ('garden', 0)), 4), ev=g(('river', -.14), (34, -.12), ('dive', -.02), ('quay', .30), ('garden', .48), ('balcony', .44), ('raw', .74), (345, .72), (400, .45), ('bare', .26), (466, .16), ('living', .18), ('sunset', .18)), dust=round((.0030 * (1 - .6 * float(np.clip(bd, 0, 1)))) * e, 5))
        for sh, night in ((1 - k3, 0), (k3, 1)):
            if sh < .004: continue
            if night: out.append(dict(fr, **NIGHT, name=name + ('' if sh > .996 else '.night'), beams=0, share=round(sh, 4), look_=dict(room, ev=.80, dust=0, wb=(1, 1, 1), con=1.12, sat=1.0)))
            else: out.append(dict(fr, name=name + ('' if sh > .996 else '.' + state), share=round(sh, 4), lamps=round(1.0 + (.4 * float(ss(nm['balcony'], nm['raw'], v)) if state == 'raw' else .4 * float(1 - ss(0, .4, bd)) if state == 'build' else 0), 4), look_=day))
    return out, nm, END
TALLV = (74, 84)                                         # how much an upright picture sees from top to bottom, outside and in the room; it begins narrower, so that the towers are large from the first moment
if __name__ == '__main__':
    o = dict(x.split('=') for x in sys.argv[2:]); tall = o.get('kind', 'wide') == 'tall'; W, H = (int(v) for v in o.get('size', '1080x1920' if tall else '3200x1800').split('x')); fr, nm, tot = frames(int(o.get('n', 540)), tall, None, W, H, int(o.get('spp', 16))); json.dump(fr, open(sys.argv[1], 'w')); json.dump(nm, open(sys.argv[1].replace('.json', '.names.json'), 'w')); print(len(fr), 'renders', {k: round(v, 3) for k, v in nm.items()})
