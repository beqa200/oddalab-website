"""Packs the places a visitor can walk to: joins the two halves of each, develops them, and cuts them into four pieces, so
that the page can show and unpack them bit by bit. Usage: walk_pack.py <exr dir> <out dir> <panes.json> [width=5120]
For every place and light: b0..b3.avif (1280 x 1920 each), s0..s3.avif (1024 x 1536, for phones); for every place
<name>.webp and, for phones, <name>-s.webp, how far away everything is. places.json in the out folder names what is there."""
import sys, os, json, numpy as np, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import places, look, rooms
from encode import depth
PAD = 64; round_ = lambda a: np.concatenate([a[:, -PAD:], a, a[:, :PAD]], 1); rooms.LAT = places.LAT
def one(a):
    n, src, out, panes = a; rooms.GLASS = json.load(open(panes)); r, l = n.rsplit('-', 1); d = f'{out}/{n}'; os.makedirs(d, exist_ok=True)
    A, B = (look.post.read(f'{src}/{n}.{s}.exr') for s in 'ab'); f = json.load(open(f'{src}/{n}.a.json')); w = A[0].shape[1]; W = 2 * (w - places.OVER); m = 2 * w - W; k = np.linspace(0, 1, m, dtype='f4')     # the overlap, straight ahead
    def join(a, b): t = k if a.ndim == 2 else k[:, None]; return np.concatenate([a[:, :-m], a[:, -m:] * (1 - t) + b[:, :m] * t, b[:, m:]], 1)
    rgb, z, mist = [join(np.minimum(np.nan_to_num(a, nan=0, posinf=9e4), 9e4), np.minimum(np.nan_to_num(b, nan=0, posinf=9e4), 9e4)) for a, b in zip(A[:3], B[:3])]; e = PAD / W * 2 * np.pi
    x = look.develop(round_(rgb), round_(z), round_(mist), dict(f, lon=(-np.pi - e, np.pi + e)), None, **places.LOOK[l])[:, PAD:-PAD]; i = (x * 255 + .5).astype('u1'); size = 0
    for t in range(4):
        q = i[:, t * W // 4:(t + 1) * W // 4]
        for s, z_, qu in (('b', (1280, 1920), 56), ('s', (1024, 1536), 56)): im = Image.fromarray(q); (im if im.size == z_ else im.resize(z_, Image.LANCZOS)).save(f'{d}/{s}{t}.avif', quality=qu, speed=6); size += os.path.getsize(f'{d}/{s}{t}.avif')
    near = {}
    if l == 'day':
        z, _ = rooms.through(z, mist, rooms.glass(f['pos'], *z.shape)); y = (1 / np.clip(round_(z), .05, 900)).astype('f4'); y = np.where(y > 1 / 40, y, np.interp(y, [1 / 60, 1 / 40], [1 / 140, 1 / 40]).astype('f4'))      # the city and the sky above it move as one
        for _ in range(2): y = cv2.medianBlur(y, 5)
        y = cv2.morphologyEx(y, cv2.MORPH_OPEN, np.ones((5, 5), 'u1')); y = cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones((13, 13), 'u1'))      # a wire is thinner than the map can hold: it moves along with what is behind it; what shows between the leaves of a plant moves along with the plant
        v = np.clip((y - 1 / 145) * 3400, 0, 255).astype('u1'); m = cv2.medianBlur(v, 31); y = np.where((v < 250) & (m < 250), m / 3400 + 1 / 145, y).astype('f4'); y = 1 / cv2.dilate(y, np.ones((3, 3), 'u1'))         # the soft edge of a leaf belongs to the leaf
        for t, k_ in (('', 2), ('-s', 4)): v, q = depth(y, None, (W + 2 * PAD) // k_, part=.6); near[r + t] = round(q, 6); cv2.imwrite(f'{out}/{r}{t}.webp', v[:, PAD // k_:-PAD // k_, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101])
    return n, size, near
if __name__ == '__main__':
    src, out, panes = sys.argv[1:4]; os.makedirs(out, exist_ok=True); info = dict(plan=places.drawing(), eye=places.Z, floor=places.FLOOR, lat=places.LAT, at=places.PLACES, ways=[w.split('-') for w in places.WAYS], light={}, near={})
    N = [f'{r}-{l}' for l in ('day', 'evening') for r in places.PLACES if all(os.path.exists(f'{src}/{r}-{l}.{s}.exr') for s in 'ab')]
    with ProcessPoolExecutor(4) as ex:
        for n, size, near in ex.map(one, [(n, src, out, panes) for n in N]): info['light'].setdefault(n.rsplit('-', 1)[1], []).append(n.rsplit('-', 1)[0]); info['near'].update(near); print(n, size // 1000, 'kB', flush=True)
    for l in info['light']: rooms.surroundings(out, l, info) if set(info['near']) & {'rail3', 'terrace'} else None
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in info['light'].items()})
