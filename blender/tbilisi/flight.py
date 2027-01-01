"""The film: where the camera is, where it looks, what the light is and what the dandelion does, for every place on the way.
The way is measured in steps (about a screen of scrolling each). No Blender in here: render, packing and page all read it.
Usage: flight.py                 prints the way
       frames(n, tall, w, h, spp) -> the list of pictures for shoot.py"""
import os, json, math, numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
F = 28.82; EYE = (66., -302., 37.112); D0 = (-20.32, 3.45, F + 1.52)      # floor of the home; the eye on the hill; where the dandelion bursts
# step, place, what is looked at, angle of view across, height of the horizon in the picture (lens shift)
K = [
 (0.0,  EYE,                      (-14, 0, 33.4),        46),
 (1.05, (65.998, -301.99, 37.112), (-14, 0, 33.4),      46),
 (1.45, (65.86, -301.45, 37.44),  (-14, 0, 34.0),        47),
 (1.8,  (64.4, -295., 40.0),      (-12, 0, 30.),         50),
 (2.2,  (58., -272., 45.5),       (-10, 0, 24.),         54),
 (2.8,  (47., -226., 46.),        (-9, 0, 18.),          57),
 (3.4,  (34., -166., 37.),        (-9, 0, 14.),          60),
 (3.9,  (20., -112., 23.),        (-12, -8, 9.),         62),
 (4.35, (6.5, -77., 11.),         (-13.5, -14, 5.),      63),
 (4.8,  (-6.5, -56., 4.4),        (-12.8, -26, 2.4),     63),
 (5.2,  (-11.9, -45.8, 2.05),     (-12.3, -24, 1.75),    62),
 (5.6,  (-12.25, -38.5, 1.66),    (-12.3, -20, 1.75),    62),
 (6.2,  (-12.25, -28.0, 1.66),    (-12.6, -8, 3.0),      62),
 (6.6,  (-12.6, -20.5, 2.6),      (-14.5, 0, 9.5),       62),
 (7.1,  (-14.6, -12.6, 8.2),      (-17.4, 0, 14.5),      62),
 (7.6,  (-17.2, -9.2, 16.2),      (-19.2, 0, 20.0),      62),
 (8.1,  (-19.2, -7.3, 24.2),      (-20.4, 0, 26.6),      62),
 (8.6,  (-20.2, -5.4, 29.6),      (-20.9, 1., 30.35),    61),
 (9.2,  (-20.35, -3.6, 30.50),    (-20.8, 3., 30.40),    60),
 (9.7,  (-20.36, -1.55, 30.46),   (-20.5, 3.4, 30.38),   60),
 (10.2, (-20.32, .30, 30.42),     (-20.40, 3.5, 30.34),  60),
 (10.7, (-19.72, 1.75, 30.42),    D0,                    60),
 (11.1, (-19.18, 3.05, 30.42),    D0,                    60),
 (11.5, (-19.10, 4.02, 30.41),    D0,                    59),
 (11.95, (-19.80, 3.78, 30.39),   (-20.66, 3.27, 30.33), 58),
 (12.4, (-19.86, 3.74, 30.39),    (-20.70, 3.22, 30.34), 58),
 (12.95, (-19.74, 3.86, 30.40),   (-20.72, 3.24, 30.34), 59),
 (13.45, (-19.14, 4.52, 30.41),   (-21.0, 4.65, 30.36),  61),
 (13.9, (-18.80, 5.15, 30.42),    (-19.7, 7.6, 30.38),   64),
 (14.35, (-18.25, 6.15, 30.42),   (-17.6, 9.4, 30.32),   66),
 (14.9, (-17.45, 7.42, 30.42),    (-15.2, 9.3, 30.24),   67),
 (15.4, (-16.2, 7.86, 30.42),     (-12.8, 8.35, 30.30),  66),
 (15.9, (-14.6, 7.90, 30.42),     (-9.0, 7.90, 30.36),   66),
 (16.3, (-13.45, 7.92, 30.42),    (-11.3, 6.2, 30.32),   67),
 (16.7, (-12.55, 7.93, 30.42),    (-11.75, 4.6, 30.30),  67),
 (17.05, (-11.2, 7.98, 30.42),    (-8.0, 7.45, 30.34),    66),
 (17.5, (-9.35, 7.98, 30.42),     (-7.2, 6.95, 30.34),    66),
 (17.9, (-8.30, 7.50, 30.42),     (-7.80, 4.6, 30.32),    66),
 (18.35, (-7.95, 5.85, 30.42),    (-8.2, 1.6, 30.30),     66),
 (18.85, (-7.94, 4.0, 30.42),     (-9.1, 1.4, 30.24),     66),
 (19.3, (-7.96, 2.05, 30.42),     (-9.0, -1.4, 30.32),    64),
 (19.75, (-7.98, -.35, 30.44),    (-9.8, -4.6, 30.36),    62),
 (20.15, (-7.95, -2.8, 30.9),     (-13.0, -6.6, 30.6),    61),
 (20.7, (-6.8, -12.0, 33.2),      (-17.0, -8.4, 31.9),    60),
 (21.3, (-3.0, -30.0, 35.2),      (-14.5, -10., 32.0),    59),
 (22.0, (3.6, -56., 34.0),        (-9.5, -10., 28.0),     58),
 (22.8, (11.0, -86., 29.0),       (-7.0, 0., 25.4),       57),
 (23.4, (13.6, -97., 27.4),       (-6.4, 0., 25.2),       57)]
END = K[-1][0]; N_ = 100
# the light: step, then az elev sun warm skygain skyrot sat tint r g b, burn, lamps outside, lamps inside, windows, and the development: ev con sat haze-length air dusk white balance r b
LK = ('az', 'elev', 'sun', 'warm', 'skygain', 'skyrot', 'skysat', 'tr', 'tg', 'tb', 'burn', 'lamps', 'inner', 'rooms', 'ev', 'con', 'sat', 'hz', 'airk', 'dusk', 'wr', 'wb')
# az elev sun warm skygain skyrot skysat tr tg tb burn lamps inner rooms ev con sat hz airk dusk wr wb          (skyrot = -40 - az by day: the bright part of the sky stands where the sun is)
HILL = (225, 29, 7.4, -.20, .95, -265, 1.0, 1, 1, 1, .10, .2, .5, .16, .44, 1.18, 1.03, 8200, .66, 0., 1.0, 1.0); YARD = (236, 36, 7.4, -.22, 1.15, -276, 1.0, 1, 1, 1, .10, .2, .5, .18, .52, 1.14, 1.03, 8600, .64, 0., 1.0, 1.0); VINE = (238, 37, 7.4, -.22, 1.35, -278, 1.0, 1, 1, 1, .10, .35, .5, .22, 1.15, 1.12, 1.03, 8600, .64, 0., 1.0, 1.0)
DOOR = (212, 20, 7.2, -.20, 1.1, -252, 1.0, 1, 1, 1, .14, .35, .6, .30, .66, 1.12, 1.02, 9000, .60, .1, .985, 1.02); ROOM = (201, 11.5, 7.0, -.26, 1.35, -241, 1.0, 1, 1, 1, .20, .35, .5, .35, .98, 1.10, 1.0, 9500, .55, .2, .955, 1.06)
DUSK = (199, 2.5, 0, .5, .46, -240, 1.0, .86, .86, 1.0, .55, .9, 1.0, .9, .86, 1.14, 1.0, 10000, .45, .35, .96, 1.07); LATE = (199, 1, 0, .5, .26, -240, 1.05, .60, .74, 1.08, .35, 1.2, 1.0, 1.0, .92, 1.14, 1.00, 10000, .42, .35, .95, 1.09); NIGHT = (199, 1, 0, .5, .34, -240, 1.1, .54, .70, 1.06, .35, 2.0, 1.6, 1.1, 1.25, 1.18, 1.05, 10000, .42, .25, .95, 1.08)
L = [(0, HILL), (3.6, HILL), (4.8, YARD), (5.3, VINE), (5.95, VINE), (6.4, YARD), (7.2, YARD), (9.6, DOOR), (10.8, ROOM), (13.4, ROOM), (14.7, DUSK), (16.0, LATE), (19.4, LATE), (20.6, NIGHT), (END, NIGHT)]
ON = dict(living=(13.35, .3), kitchen=(13.6, .25), hall=(14.95, .25), child=(15.75, .25), bed=(17.3, .25))      # when the lamps of a room come on, and how long that takes
GUST, LIFT, BURST = .62, .86, 11.62                        # the gust comes over the hill; the head leaves its stem; the head opens
CAPS = dict(hill=(0, 1.0), flight=(1.9, 3.3), yard=(4.7, 6.1), facade=(6.9, 8.2), door=(8.9, 10.0), burst=(11.5, 13.1), rooms=(15.0, 17.4), night=(21.6, END))
S = np.linspace(0, END, int(round(END * N_)) + 1)
def soft(y, sig=.16):
    return gaussian_filter1d(y, sig * N_, axis=0, mode='nearest')
def _path():
    s = np.array([k[0] for k in K]); P = np.array([k[1] for k in K], 'f8'); A = np.array([k[2] for k in K], 'f8') - P; yaw = np.unwrap(np.arctan2(A[:, 1], A[:, 0])); pit = np.arctan2(A[:, 2], np.hypot(A[:, 0], A[:, 1])); fov = np.array([k[3] for k in K], 'f8')
    q = PchipInterpolator(s, np.c_[P, yaw, pit, fov])(S); k = np.clip((S - .5) / .8, 0, 1)[:, None]; near = np.interp(S, (8.2, 9.4, 20.0, 21.2), (0, 1, 1, 0))[:, None]
    wide, fine = soft(q, .22), soft(q, .13); r = wide * (1 - near) + fine * near; return r      # wide curves outside, closer to the keys inside
PATH = _path()
def dirs(q):
    c = np.cos(q[..., 4]); f = np.stack([c * np.cos(q[..., 3]), c * np.sin(q[..., 3]), np.sin(q[..., 4])], -1); r = np.stack([np.sin(q[..., 3]), -np.cos(q[..., 3]), 0 * c], -1); return f, r, np.cross(r, f)
def at(A, s): i = np.clip(np.asarray(s, 'f8') * N_, 0, len(S) - 1); a = np.floor(i).astype(int); b = np.minimum(a + 1, len(S) - 1); t = (i - a)[..., None]; return A[a] * (1 - t) + A[b] * t
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def seconds(s):
    """The clock of the wind. It runs on with the way."""
    return np.asarray(s, 'f8') * 2.2
def _head():
    """The way of the dandelion. It flies before the camera, but not nailed to it: when the camera turns it stays behind a little, and the air lifts and drops it."""
    q = PATH.copy(); lag = np.empty_like(q); lag[0] = q[0]; k = 1 - math.exp(-1 / (.13 * N_))
    for i in range(1, len(q)): lag[i] = lag[i - 1] + (q[i] - lag[i - 1]) * k
    q2 = q.copy(); q2[:, 3:5] = lag[:, 3:5]; f, r, u = dirs(q2); t = seconds(S)
    #         step   ahead  right   up
    O = np.array([(0, .400, -.105, .012), (LIFT, .400, -.105, .012), (1.05, .43, -.095, .035), (1.35, .47, -.05, .052), (1.8, .52, .015, .030), (2.6, .60, -.030, -.010), (3.6, .62, .040, -.030), (4.6, .62, -.05, -.005), (5.6, .64, .045, .010), (6.4, .66, -.02, -.02), (7.4, .66, .055, .035), (8.4, .70, -.01, .00), (9.2, .82, -.05, -.03), (9.8, 1.15, .0, .0), (END, 1.15, 0, 0)])
    o = soft(PchipInterpolator(O[:, 0], O[:, 1:])(S), .10); w = smooth(LIFT, LIFT + .7, S); o[:, 1] += w * (.022 * np.sin(1.1 * t) + .012 * np.sin(2.3 * t + 1)); o[:, 2] += w * (.018 * np.sin(1.45 * t + 2) + .009 * np.sin(3.1 * t)); o[:, 0] += w * .02 * np.sin(.9 * t + .5)
    H = q[:, :3] + f * o[:, :1] + r * o[:, 1:2] + u * o[:, 2:]
    f0, r0, u0 = dirs(PATH[0]); H0 = PATH[0, :3] + f0 * .400 - r0 * .105 + u0 * .012; k = smooth(LIFT, LIFT + .26, S)[:, None]; H = H0 * (1 - k) + H * k            # until it leaves, it stands on its stem
    # inside it goes on by itself, slows and hangs in the room while the camera comes round it
    B = np.array([(9.75, 0), (10.1, .36), (10.5, .72), (11.0, .95), (11.4, 1.)]); i = int(9.75 * N_); a = H[i]; way = np.array([a, (-20.46, .9, F + 1.64), (-20.42, 2.4, F + 1.66), D0]); c = PchipInterpolator((0, .30, .66, 1), way)(PchipInterpolator(B[:, 0], B[:, 1])(np.clip(S, 9.75, 11.4))); c = soft(c, .10); hang = smooth(10.6, 11.4, S)[:, None] * np.stack([.018 * np.sin(1.2 * t), .02 * np.sin(.9 * t + 1), .022 * np.sin(1.5 * t + 2)], 1); k = smooth(9.55, 9.95, S)[:, None]; H = H * (1 - k) + (c + hang) * k
    return H
HEAD = _head()
def light(s):
    x = np.array([l[0] for l in L]); Y = np.array([l[1] for l in L], 'f8'); y = [np.interp(s, x, Y[:, i]) for i in range(len(LK))]; j = np.searchsorted(x, s, 'right') - 1; j = min(j, len(x) - 2); t = smooth(x[j], x[j + 1], s); y = Y[j] * (1 - t) + Y[j + 1] * t; return dict(zip(LK, y.tolist()))
def frame(s, tall=False, w=1280, h=720, spp=16):
    q = at(PATH, s).copy()
    if tall: q[3] += math.radians(6.0) * (1 - float(smooth(.9, 1.6, s)))        # on a phone the picture is narrow: at first it looks more at the dandelion
    f, r, u = dirs(q); l = light(s); R3 = lambda v: [round(float(a), 5) for a in v]; fov = q[5]
    if tall: fov = math.degrees(2 * math.atan(math.tan(math.radians(q[5] / 2)) * .66))
    return dict(s=round(float(s), 5), sky='kloppenheim_06_puresky', pos=R3(q[:3]), look=R3(q[:3] + f), fov=round(float(fov), 3), w=w, h=h, spp=spp, fstop=0, az=l['az'], elev=l['elev'], sun=max(0, round(l['sun'], 3)), warm=l['warm'], skygain=l['skygain'], skyrot=l['skyrot'], skysat=l['skysat'], skytint=[l['tr'], l['tg'], l['tb']], burn=l['burn'], lamps=l['lamps'], rooms=l['rooms'],
                on={k: round(float(smooth(a, a + b, s)), 4) for k, (a, b) in ON.items()}, inner=l['inner'] / l['lamps'], look_=dict(ev=l['ev'], con=l['con'], sat=l['sat'], hz=l['hz'], airk=l['airk'], dusk=l['dusk'], wb=[l['wr'], 1, l['wb']]))
def steps(n, tall=False):
    """The place of each of n pictures on the way: closer together where the seeds fly, and where the camera turns fast, more so on the narrow picture of a phone."""
    turn = np.abs(np.degrees(np.gradient(np.unwrap(PATH[:, 3]), S))); d = 1 + .9 * smooth(11.3, 11.7, S) * (1 - smooth(13.0, 13.8, S)) + (1. if tall else .55) * soft(smooth(55, 125, turn), .12); c = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2)]; return np.interp(np.linspace(0, c[-1], n), c, S)
def kept(kind, n, every=1):
    """Which of the n rendered pictures the page gets. keep.json names them where the camera moves so calmly that nobody would miss the others; every=4 is for a first look."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keep.json'); K = json.load(open(p)) if os.path.exists(p) else {}
    return K.get(kind) or list(range(n)) if every == 1 else list(range(0, n, every))
def frames(n, tall=False, w=1280, h=720, spp=16):
    return [dict(name=f'{"t" if tall else "w"}{i:04d}', **frame(s, tall, w, h, spp)) for i, s in enumerate(steps(n, tall))]
if __name__ == '__main__':
    v = np.linalg.norm(np.diff(PATH[:, :3], axis=0), axis=1) * N_; y = np.degrees(np.abs(np.diff(PATH[:, 3]))) * N_; f, r, u = dirs(PATH); d = HEAD - PATH[:, :3]
    for s in np.arange(0, END, .5): i = int(s * N_); a = d[i]; print(f'{s:5.1f}  pos {np.round(PATH[i, :3], 2)}  yaw {math.degrees(PATH[i, 3]):7.1f} pitch {math.degrees(PATH[i, 4]):5.1f}  {v[i]:6.1f} m/step {y[i]:5.0f} deg/step   head: ahead {a @ f[i]:.2f} across {a @ r[i] / (a @ f[i]) / math.tan(math.radians(PATH[i, 5] / 2)):+.2f} up {a @ u[i] / (a @ f[i]) / math.tan(math.radians(PATH[i, 5] / 2)) * 16 / 9:+.2f}')
