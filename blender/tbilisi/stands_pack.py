"""Packs the places a visitor can walk to (stands.py). Usage:
       stands_pack.py develop <dir of exr> <dir of jpg>      joins the slices of every place and develops them; joins how far away everything is
       stands_pack.py pack <dir of jpg> <out dir>            what the page gets: for every place and light l0..l3.avif (2048 x 3072 each, for the place one stands at), b0..b3 (1280 x 1920, for
                                                             walking, and for standing on a phone) and s0..s3 (1024 x 1536, for walking on a phone), for every place <name>.webp and <name>-s.webp, how far away
                                                             everything is, home.mesh and floor.json, the shape of the home and where one can stand, and places.json, which names what is there."""
import sys, os, glob, json, math, shutil, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
import stands; from stands import LAT, OVER, SLICES
cv2.setNumThreads(2); PAD = 64; wrapped = lambda a, n=PAD: np.concatenate([a[:, -n:], a, a[:, :n]], 1)
def join(L, over, ring=True):
    """Slices that overlap by 2 * over pixels, all the way round or not."""
    k = np.linspace(0, 1, 2 * over, dtype='f4')[None, :, None]; L = [a if a.ndim == 3 else a[..., None] for a in L]; out = []
    if not ring: a, b = L; return np.concatenate((a[:, over:-2 * over], a[:, -2 * over:] * (1 - k) + b[:, :2 * over] * k, b[:, 2 * over:-over]), 1).squeeze()
    for i, a in enumerate(L): b = L[(i + 1) % len(L)]; out += [a[:, 2 * over:-2 * over], a[:, -2 * over:] * (1 - k) + b[:, :2 * over] * k]
    return np.roll(np.concatenate(out, 1), over, 1).squeeze()                     # the first slice began where its overlap ends
def lay(a, b, x, y, soft):
    """b over a, from x, y on, with a soft edge (not where the picture ends)."""
    h, w = b.shape[:2]; r = lambda n, lo, hi: np.minimum(np.minimum((np.arange(n) + .5) / soft if lo else 1e9, (n - np.arange(n) - .5) / soft if hi else 1e9), 1) * np.ones(n); k = np.minimum.outer(r(h, y > 0, y + h < a.shape[0]), r(w, x > 0, x + w < a.shape[1])).astype('f4')
    if a.ndim == 3: k = k[..., None]
    a[y:y + h, x:x + w] = a[y:y + h, x:x + w] * (1 - k) + b * k
def far(p):
    import OpenEXR
    with OpenEXR.File(p) as f: return next(np.asarray(c.pixels, 'f4').reshape(c.pixels.shape[:2]) for part in f.parts for k, c in part.channels.items() if 'Depth' in k)
def grown(a):
    import look; src, out, p = a; clean = lambda a: np.minimum(np.nan_to_num(a, nan=0, posinf=9e4), 9e4)
    n = os.path.basename(p).split('.')[0]; r, l = n.rsplit('-', 1); half = r in stands.TOWN; P = [f'{src}/{n}.{i}.exr' for i in range(2 if half else SLICES)]
    if not half and r not in stands.PLACES: return
    if not all(map(os.path.exists, P)): return print(n, 'is not complete')
    if os.path.exists(f'{out}/{n}.jpg') and os.path.getmtime(f'{out}/{n}.jpg') > max(map(os.path.getmtime, glob.glob(f'{src}/{n}.*.exr'))): return   # nothing new for this place
    A = [look.post.read(q) for q in P]; f = json.load(open(P[0][:-4] + '.json')); f['look_'] = {**f['look_'], **stands.looks(l)}; I = [join([clean(a[i]) for a in A], OVER, not half) for i in range(3)]; W = I[0].shape[1] * (2 if half else 1)
    M = [(w, f'{src}/{n}.{w}.exr') for w in stands.MENDED if os.path.exists(f'{src}/{n}.{w}.exr')]
    for w, q in M: x, y = stands.part(r, w, W)[:2]; [lay(a, clean(b), x, y, 16) for a, b in zip(I, look.post.read(q))]
    if half: lo = (stands.TOWN[r][1] / SLICES * 2 - 1) * math.pi; lon, pad = (lo, lo + math.pi), 0
    else: e = PAD / W * 2 * math.pi; lon, pad = (-math.pi - e, math.pi + e), PAD; I = [wrapped(a) for a in I]
    x = look.develop(*I, dict(f, lon=lon, lat=(-LAT, LAT)), None, None, **f['look_']); x = x[:, pad:x.shape[1] - pad]
    x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; cv2.imwrite(f'{out}/{n}.jpg', (x[..., ::-1].clip(0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    if os.path.exists(P[0][:-4] + '.far'):
        D = [np.minimum(far(q[:-4] + '.far'), 9e3) for q in P]; k = D[0].shape[0] / I[0].shape[0]; o = int(OVER * k); z = np.concatenate([a[:, o:-o] for a in D], 1)
        for w, q in M: x, y = (int(v * k) for v in stands.part(r, w, W)[:2]); b = far(q[:-4] + '.far'); z[y:y + b.shape[0], x:x + b.shape[1]] = b
        np.savez_compressed(f"{out}/{r}.npz", z=z.astype("f2"))
    print(n, W, *(w for w, _ in M), flush=True)
def develop(src, out):
    os.makedirs(out, exist_ok=True)
    with ProcessPoolExecutor(2) as ex: list(ex.map(grown, [(src, out, p) for p in sorted(glob.glob(f'{src}/*.0.exr'))]))
AIM = dict(day=.46, evening=0)                                                       # how bright a room should look, 0 to 1, when the eye has got used to it
def used(a):
    """What the eye does in a room that is darker and warmer than the ones beside it: [red, green, blue, how much the dark and the middle are lifted]."""
    p, l = a; x = cv2.imread(p, cv2.IMREAD_REDUCED_COLOR_8)[..., ::-1].astype('f4') / 255; h = x.shape[0]; x = x[h // 6:]; y = x @ np.float32([.2126, .7152, .0722]); m = (y > .12) & (y < .85); c = np.median(x[m], 0); y = float(y.mean()); g = (c.mean() / c) ** .12; g /= g @ np.float32([.2126, .7152, .0722])
    return [round(float(v), 3) for v in (*g, np.clip((AIM[l] / y - 1) / (1 - y), 0, .6))] if AIM[l] and os.path.basename(p)[:-4].rsplit('-', 1)[0] not in (*stands.OUT, *stands.TOWN) else [1, 1, 1, 0]
TILES = (('l', (2048, 3072), 68), ('b', (1280, 1920), 66), ('s', (1024, 1536), 62))
def tiles(a):
    p, out = a; n = os.path.basename(p)[:-4]; im = Image.open(p).convert('RGB'); m = 2 if n.rsplit('-', 1)[0] in stands.TOWN else 4; W = im.width * 4 // m; d = f'{out}/{n}'; os.makedirs(d, exist_ok=True); size = {}
    for k, z, q in TILES:
        if W < z[0] * 4: continue
        x = im if W == z[0] * 4 else im.resize((z[0] * m, z[1]), Image.LANCZOS)
        for t in range(m):
            f = f'{d}/{k}{t}.avif'                                                   # what is newer than its picture can stay, so that the places can be packed as they come
            if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(p): x.crop((t * z[0], 0, (t + 1) * z[0], z[1])).save(f + '.part', 'AVIF', quality=q, speed=6, subsampling='4:2:0'), os.replace(f + '.part', f)   # never half a file under the real name
            size[k] = size.get(k, 0) + os.path.getsize(f)
    return n, size
def distances(a):
    from encode import depth
    p, out = a; r = os.path.basename(p)[:-4]; z = np.load(p)['z'].astype('f4'); W = z.shape[1]; near = {}; pad = 0 if r in stands.TOWN else PAD; y = (1 / np.clip(wrapped(z) if pad else z, .05, 900)).astype('f4'); y = np.where(y > 1 / 40, y, np.interp(y, [1 / 60, 1 / 40], [1 / 140, 1 / 40]).astype('f4'))      # the town and the sky above it move as one
    c = np.maximum(*[cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones(k, 'u1')) for k in ((5, 5), (13, 1))]); y = np.where(c > .8 * cv2.dilate(y, np.ones((29, 29), 'u1')), c, y)      # a cord, seen in dots, becomes whole, and so do the small holes between leaves. But a gap between two things stays a gap: between the stalks in a vase, or a lamp and the frame of a door
    v = np.clip((y - 1 / 145) * 3400, 0, 255).astype('u1'); m = cv2.medianBlur(v, 31); y = np.where((v < 250) & (m < 250), m / 3400 + 1 / 145, y).astype('f4'); y = 1 / cv2.dilate(y, np.ones((3, 3), 'u1'))      # the soft edge of a leaf belongs to the leaf
    for t, k in (('', 2), ('-s', 4)): v, q = depth(y, None, (W + 2 * pad) // k, part=.85); near[r + t] = round(q, 6); cv2.imwrite(f'{out}/{r}{t}.webp', v[:, pad // k:v.shape[1] - pad // k, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101])
    return near
def pack(src, out, shape=''):
    """shape: the folder with home.mesh and floor.json (walkmesh_pack.py)."""
    os.makedirs(out, exist_ok=True); ALL = (*stands.PLACES, *stands.TOWN); there = lambda l: [r for r in ALL if os.path.exists(f'{src}/{r}-{l}.jpg')]; info = dict(plan=stands.drawing(), eye=stands.Z, floor=stands.F, lat=LAT, at=stands.PLACES, out=stands.OUT, town={r: [*p, k / SLICES] for r, (p, k) in stands.TOWN.items()}, light={}, near={}, large=[], used={}); J = [f'{src}/{r}-{l}.jpg' for l in stands.LIGHT for r in there(l)]
    for d in glob.glob(f'{out}/*-*/'):
        if os.path.basename(d[:-1]).rsplit('-', 1)[0] not in ALL: shutil.rmtree(d)
    for f in glob.glob(f'{out}/*.webp') + glob.glob(f'{out}/outside-*.avif'):
        if os.path.basename(f)[:-5].removesuffix('-s') not in ALL: os.remove(f)
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(distances, [(f'{src}/{r}.npz', out) for r in (*stands.PLACES, *stands.TOWN) if os.path.exists(f'{src}/{r}.npz')]): info['near'].update(q)
        for p, q in zip(J, ex.map(used, [(p, p[:-4].rsplit('-', 1)[1]) for p in J])): r, l = os.path.basename(p)[:-4].rsplit('-', 1); info['used'].setdefault(l, {})[r] = q
        for n, size in ex.map(tiles, [(p, out) for p in J]): r, l = n.rsplit('-', 1); r in stands.PLACES and (info['light'].setdefault(l, []).append(r), 'l' in size and info['large'].append(n)); print(n, {k: v // 1000 for k, v in size.items()}, 'kB', flush=True)
    if shape: [shutil.copyfile(f'{shape}/{f}', f'{out}/{f}') for f in ('home.mesh', 'floor.json')]
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in info['light'].items()}, sum(os.path.getsize(p) for p in glob.glob(f'{out}/**/*.*', recursive=True)) // 1000000, 'MB')
def maps(src, out):
    """Only the distances again, and what goes with them."""
    info = json.load(open(f'{out}/places.json'))
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(distances, [(f'{src}/{r}.npz', out) for r in (*stands.PLACES, *stands.TOWN) if os.path.exists(f'{src}/{r}.npz')]): info['near'].update(q)
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':'))
if __name__ == '__main__': dict(develop=develop, pack=pack, maps=maps)[sys.argv[1]](*sys.argv[2:])
