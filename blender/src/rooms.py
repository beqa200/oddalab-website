"""Packs the places a visitor can walk to: joins the two halves of each, finishes them, and cuts them into four pieces, so
that the page can show and unpack them bit by bit. Usage: rooms.py <exr dir> <places.json> <out dir> <list.json,...> [q=..] [panes=..] [keep=1] [depth=1]
For every place and light: b0..b3.avif (1280 x 1920 each), s0..s3.avif (1024 x 1536, for phones); for every place
<name>.webp and, for phones, <name>-s.webp, how far away everything is. places.json in the out folder names what is there."""
import sys, os, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
from post import read, view
from encode import depth
import finish, cv2
from PIL import Image
PAD, SKY = 64, (-12, 36)                                                     # what the picture of the surroundings covers, in degrees above the horizon
def glass(c, h, w):
    """1 / the distance to the nearest window pane, and to the one behind it, all round one place; 0 where there is none."""
    H, W = h // 2, w // 2; lat, lon = LAT - (np.arange(H) + .5) / H * 2 * LAT, -np.pi + (np.arange(W) + .5) / W * 2 * np.pi; Q, S = np.zeros((2, H, W), 'f4'); D = np.stack([np.sin(lon)[None] * np.cos(lat)[:, None], np.cos(lon)[None] * np.cos(lat)[:, None], np.sin(lat)[:, None] + 0 * lon[None]], -1).astype('f4')
    for P in GLASS:
        P = np.array(P) - c; u, v = P[1] - P[0], P[3] - P[0]
        if P[0, 2] > 2 or P[2, 2] < -2: continue                                             # another floor
        n = np.cross(u, v); q = (D @ n.astype('f4')) / (P[0] @ n); t = 1 / np.where(q > .02, q, np.inf); X = D * t[..., None] - P[0].astype('f4'); a, b = (X @ u.astype('f4')) / (u @ u), (X @ v.astype('f4')) / (v @ v)
        q = np.where((q > .02) & (a > 0) & (a < 1) & (b > 0) & (b < 1), q, 0).astype('f4'); Q, S = np.maximum(Q, q), np.maximum(S, np.minimum(Q, q))
    return [cv2.resize(x, (w, h), interpolation=cv2.INTER_LINEAR) for x in (Q, S)]
def through(z, mist, Q):
    """Now and then a ray stops at the window pane that it should have gone through, or comes back from it. The haze is then
    taken from the pixels next to it, if a good part of them sees the same, and tells how far the ray would have come. A
    post stands in the same plane as the pane, but nothing next to it sees through."""
    box = lambda a: cv2.boxFilter(a.astype('f4'), -1, (7, 7)); mist = mist.astype('f4'); back = (Q[0] > 0) & (z * Q[0] > .985) & (box(z * Q[0] > 1.03) > .15)
    high = mist > .5 * cv2.dilate(mist, np.ones((7, 7), 'u1')); n = box(high); m = np.where(n > .3, box(mist * high) / np.maximum(n, 1e-3), box(mist * ~high) / np.maximum(1 - n, 1e-3)); mist = np.where(back & (abs(m - mist) > .04), m, mist).astype('f4')
    pane = back & (mist > .012) & ((abs(1 - z * Q[0]) < .012) | (abs(1 - z * Q[1]) < .012)); y = np.where(pane, 1e9, np.minimum(z, 2e4)).astype('f4'); a, b = cv2.erode(y, np.ones((3, 3), 'u1')), cv2.erode(y, np.ones((7, 7), 'u1'))
    z = np.where(pane, np.where(a < 1e9, a, np.where(b < 1e9, b, 8 + 392 * np.minimum(mist / .765, 1))), y).astype('f4')
    return z, np.where(z < 400, np.minimum(mist, .02 + .765 * np.clip((z - 8) / 392, 0, 1)), mist).astype('f4')     # the edge of a tree has the haze of the tree, not of the hill behind it
def surroundings(out, light, info, w=4096):
    """The hills and the sky without the house, all round: put together from the places on the terrace. It fills the gaps
    in the windows, where a curtain or a frame hides the view from both of the places that a visitor walks between."""
    P = [n for n in ('rail3', 'terrace', 'balcony', 'rail2', 'rail4', 'corner') if n in info['light'][light] and n in info['near']]; c = np.array([*info['at'][P[0]], info['eye']]); h = round(w * (SKY[1] - SKY[0]) / 360)
    lat, lon = np.radians(SKY[1] - (np.arange(h) + .5) / h * (SKY[1] - SKY[0]))[:, None], ((np.arange(w) + .5) / w * 2 - 1)[None] * np.pi; D = np.stack([np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat), np.sin(lat) + 0 * lon], -1); C, K = np.zeros((h, w, 3), 'f4'), np.zeros((h, w), 'f4')
    for n in P:
        i = np.hstack([np.array(Image.open(f'{out}/{n}-{light}/b{t}.avif').convert('RGB')) for t in range(4)]); d = cv2.imread(f'{out}/{n}.webp').astype(int); d = (d[..., 2] * 16 + (d[..., 1] >> 4)) / 4095 * info['near'][n]
        X = c + 140 * D - np.array([*info['at'][n], info['eye']]); u = (.5 + np.arctan2(X[..., 0], X[..., 1]) / 2 / np.pi).astype('f4'); v = (.5 - np.arcsin(X[..., 2] / np.linalg.norm(X, axis=-1)) / 2 / LAT).astype('f4')
        far = cv2.erode((d < 1 / 60).astype('f4'), np.ones((3, 3))); f = lambda a: cv2.remap(a, u * a.shape[1] - .5, v * a.shape[0] - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); k = np.where(f(far) > .98, 1 - K, 0).astype('f4'); C += f(i).astype('f4') * k[..., None]; K += k
    S = [(C, K)]                                                                             # what no place sees, thin rails and the house itself, is filled from round about
    while max(S[-1][1].shape) > 1: a, b = S[-1]; z = (max(1, a.shape[1] // 2), max(1, a.shape[0] // 2)); S.append((cv2.resize(a, z, interpolation=cv2.INTER_AREA), cv2.resize(b, z, interpolation=cv2.INTER_AREA)))
    F = S[-1][0] / np.maximum(S[-1][1], 1e-3)[..., None]
    for a, b in S[-2::-1]: k = np.minimum(1, b * 1.0)[..., None]; F = np.where(k > 0, a / np.maximum(b, 1e-3)[..., None], 0) * k + cv2.resize(F, a.shape[1::-1], interpolation=cv2.INTER_LINEAR) * (1 - k)
    Image.fromarray(np.clip(F + .5, 0, 255).astype('u1')).save(f'{out}/outside-{light}.avif', quality=55, speed=5); info['outside'] = dict(at=info['at'][P[0]], v=[round(.5 - np.radians(a) / 2 / LAT, 5) for a in SKY[::-1]]); print('surroundings', light, P, os.path.getsize(f'{out}/outside-{light}.avif') // 1000, 'kB')
if __name__ == '__main__':
    src, places, out, lists = sys.argv[1:5]; o = dict(a.split('=') for a in sys.argv[5:]); q = int(o.get('q', 50)); cpu = view('AgX - High Contrast'); info = json.load(open(places)); info['light'] = {}; info['near'] = {}; LAT = info['lat']; GLASS = json.load(open(o.get('panes', 'gen/panes.json')))
    F = {f['name']: f for l in lists.split(',') for f in json.load(open(l))}; os.makedirs(out, exist_ok=True); old = json.load(open(f'{out}/places.json')) if os.path.exists(f'{out}/places.json') else {}
    def save(a):
        p, i, s = a; i = Image.fromarray(i); (i.resize((1024, 1536), Image.LANCZOS) if s else i).save(p, quality=q + (4 if s else 0), speed=6)
    for n in [k[:-2] for k in F if k.endswith('.a')]:
        E = [f'{src}/{n}.{s}.exr' for s in 'ab']; r, l = n.rsplit('-', 1); d = f'{out}/{n}'
        if not all(map(os.path.exists, E)): continue
        info['light'].setdefault(l, []).append(r)
        if o.get('keep') and os.path.exists(f'{d}/s3.avif') and os.path.getmtime(f'{d}/s3.avif') > max(map(os.path.getmtime, E)) and (l != 'day' or r + '-s' in old.get('near', {})):
            if l == 'day': info['near'].update({k: old['near'][k] for k in (r, r + '-s')})
            continue
        A, B = map(read, E); f = F[n + '.a']; w = A[0].shape[1]; W = 2 * (w - 32); m = 2 * w - W; k = np.linspace(0, 1, m, dtype='f4')   # the overlap, straight ahead
        def join(a, b):
            t = k if a.ndim == 2 else k[:, None]; return np.concatenate([a[:, :-m], a[:, -m:] * (1 - t) + b[:, :m] * t, b[:, m:]], 1)
        rgb, z, mist, mir = [None if a is None else join(np.minimum(a, 9e4), np.minimum(b, 9e4)) for a, b in zip(A, B)]; os.makedirs(d, exist_ok=True); round_ = lambda a: np.concatenate([a[:, -PAD:], a, a[:, :PAD]], 1)
        z, mist = through(z, mist, glass(f['pos'], *z.shape))
        if not o.get('depth'):
         i = finish.finish(f, *[round_(a) for a in (rgb, z, mist)], cpu, glow=.2, mir=None if mir is None else round_(mir))[:, PAD:-PAD]; i = i if W == 5120 else cv2.resize(i, (5120, 1920), interpolation=cv2.INTER_AREA)
         with ThreadPoolExecutor(2) as ex: list(ex.map(save, [(f'{d}/{"s" if s else "b"}{t}.avif', i[:, t * 1280:(t + 1) * 1280], s) for t in range(4) for s in (0, 1)]))
        if l == 'day':
            y = (1 / np.clip(round_(z), .05, 900)).astype('f4')
            y = np.where(y > 1 / 40, y, np.interp(y, [1 / 60, 1 / 40], [1 / 140, 1 / 40]).astype('f4'))      # the hills and the sky above them move as one
            for _ in range(2): y = cv2.medianBlur(y, 5)
            y = cv2.morphologyEx(y, cv2.MORPH_OPEN, np.ones((5, 5), 'u1'))                      # a wire is thinner than the map can hold: it moves along with what is behind it
            y = cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones((13, 13), 'u1'))                   # and what shows between the leaves of a plant moves along with the plant
            v = np.clip((y - 1 / 145) * 3400, 0, 255).astype('u1'); m = cv2.medianBlur(v, 31); y = np.where((v < 250) & (m < 250), m / 3400 + 1 / 145, y).astype('f4')   # trees in the garden are one thing each, not a thousand leaves
            y = 1 / cv2.dilate(y, np.ones((3, 3), 'u1'))                                        # the soft edge of a leaf belongs to the leaf
            for t, k_ in (('', 2), ('-s', 4)):                                       # finely for computers, half as fine for phones
                v, near = depth(y, None if mir is None else round_(mir), (W + 2 * PAD) // k_, part=.6); info['near'][r + t] = round(near, 6); cv2.imwrite(f'{out}/{r}{t}.webp', v[:, PAD // k_:-PAD // k_, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101])
            print(r, 'depth', v.shape, round(1 / near, 2), 'm nearest', *[os.path.getsize(f'{out}/{r}{t}.webp') // 1000 for t in ('', '-s')], 'kB', flush=True)
        print(n, sum(os.path.getsize(f'{d}/b{t}.avif') for t in range(4)) // 1000, 'kB,', sum(os.path.getsize(f'{d}/s{t}.avif') for t in range(4)) // 1000, 'kB for phones', flush=True)
    for l in info['light']: surroundings(out, l, info) if set(info['near']) & {'rail3', 'terrace'} else None
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in info['light'].items()})
