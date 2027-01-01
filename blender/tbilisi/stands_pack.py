"""Packs the places a visitor can walk to (stands.py). Usage:
       stands_pack.py develop <dir of exr> <dir of jpg>      joins the slices of every place and develops them; joins how far away everything is
       stands_pack.py pack <dir of jpg> <out dir>            what the page gets: for every place and light l0..l3.avif (2048 x 3072 each, for the place one stands at), b0..b3 (1280 x 1920, for
                                                             walking, and for standing on a phone) and s0..s3 (1024 x 1536, for walking on a phone), for every place <name>.webp and <name>-s.webp, how far away
                                                             everything is, outside-<light>.avif, the town without the house, and places.json, which names what is there."""
import sys, os, glob, json, math, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
import stands; from stands import LAT, OVER, SLICES
cv2.setNumThreads(2); PAD = 64; wrapped = lambda a, n=PAD: np.concatenate([a[:, -n:], a, a[:, :n]], 1)
def join(L, over):
    """Slices that overlap by 2 * over pixels, all the way round."""
    k = np.linspace(0, 1, 2 * over, dtype='f4')[None, :, None]; L = [a if a.ndim == 3 else a[..., None] for a in L]; out = []
    for i, a in enumerate(L): b = L[(i + 1) % len(L)]; out += [a[:, 2 * over:-2 * over], a[:, -2 * over:] * (1 - k) + b[:, :2 * over] * k]
    return np.roll(np.concatenate(out, 1), over, 1).squeeze()                     # the first slice began where its overlap ends
def far(p):
    import OpenEXR
    with OpenEXR.File(p) as f: return next(np.asarray(c.pixels, 'f4').reshape(c.pixels.shape[:2]) for part in f.parts for k, c in part.channels.items() if 'Depth' in k)
def develop(src, out):
    import look; os.makedirs(out, exist_ok=True)
    for p in sorted(glob.glob(f'{src}/*.0.exr')) + sorted(glob.glob(f'{src}/outside-*.exr')):
        n = os.path.basename(p).split('.')[0]; r, l = n.rsplit('-', 1); P = [f'{src}/{n}.{i}.exr' for i in range(SLICES)] if r != 'outside' else [p]
        if not all(map(os.path.exists, P)): print(n, 'is not complete'); continue
        A = [look.post.read(q) for q in P]; f = json.load(open(P[0][:-4] + '.json')); f['look_'] = {**f['look_'], **(stands.looks(r, l) if r != 'outside' else {})}; rgb, z, mist = ([np.minimum(np.nan_to_num(a[i], nan=0, posinf=9e4), 9e4) for a in A] for i in range(3))
        if r == 'outside': x = look.develop(rgb[0], z[0], mist[0], f, None, None, **f['look_'])
        else: rgb, z, mist = (wrapped(join(a, OVER)) for a in (rgb, z, mist)); e = PAD / (rgb.shape[1] - 2 * PAD) * 2 * math.pi; x = look.develop(rgb, z, mist, dict(f, lon=(-math.pi - e, math.pi + e), lat=(-LAT, LAT)), None, None, **f['look_'])[:, PAD:-PAD]
        x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; cv2.imwrite(f'{out}/{n}.jpg', (x[..., ::-1].clip(0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        if os.path.exists(P[0][:-4] + '.far'): D = [np.minimum(far(q[:-4] + '.far'), 9e3) for q in P]; o = OVER * D[0].shape[0] // rgb.shape[0]; np.savez_compressed(f"{out}/{r}.npz", z=np.concatenate([a[:, o:-o] for a in D], 1).astype("f2"))
        print(n, x.shape[1::-1], flush=True)
TILES = (('l', (2048, 3072), 68), ('b', (1280, 1920), 66), ('s', (1024, 1536), 62))
def tiles(a):
    p, out = a; n = os.path.basename(p)[:-4]; im = Image.open(p).convert('RGB'); W = im.width; d = f'{out}/{n}'; os.makedirs(d, exist_ok=True); size = {}
    for k, z, q in TILES:
        if W < z[0] * 4: continue
        x = im if W == z[0] * 4 else im.resize((z[0] * 4, z[1]), Image.LANCZOS)
        for t in range(4):
            f = f'{d}/{k}{t}.avif'                                                   # what is newer than its picture can stay, so that the places can be packed as they come
            if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(p): x.crop((t * z[0], 0, (t + 1) * z[0], z[1])).save(f, quality=q, speed=6, subsampling='4:2:0')
            size[k] = size.get(k, 0) + os.path.getsize(f)
    return n, size
def distances(a):
    from encode import depth
    p, out = a; r = os.path.basename(p)[:-4]; z = np.load(p)['z'].astype('f4'); W = z.shape[1]; near = {}; y = (1 / np.clip(wrapped(z), .05, 900)).astype('f4'); y = np.where(y > 1 / 40, y, np.interp(y, [1 / 60, 1 / 40], [1 / 140, 1 / 40]).astype('f4'))      # the town and the sky above it move as one
    c = np.maximum(*[cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones(k, 'u1')) for k in ((5, 5), (13, 1))]); y = np.where(c > .8 * cv2.dilate(y, np.ones((29, 29), 'u1')), c, y)      # a cord, seen in dots, becomes whole, and so do the small holes between leaves. But a gap between two things stays a gap: between the stalks in a vase, or a lamp and the frame of a door
    v = np.clip((y - 1 / 145) * 3400, 0, 255).astype('u1'); m = cv2.medianBlur(v, 31); y = np.where((v < 250) & (m < 250), m / 3400 + 1 / 145, y).astype('f4'); y = 1 / cv2.dilate(y, np.ones((3, 3), 'u1'))      # the soft edge of a leaf belongs to the leaf
    for t, k in (('', 2), ('-s', 4)): v, q = depth(y, None, (W + 2 * PAD) // k, part=.6); near[r + t] = round(q, 6); cv2.imwrite(f'{out}/{r}{t}.webp', v[:, PAD // k:-PAD // k, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101])
    return near
def pack(src, out):
    os.makedirs(out, exist_ok=True); info = dict(plan=stands.drawing(), eye=stands.Z, floor=stands.F, lat=LAT, at=stands.PLACES, ways=[w.split('-') for w in stands.WAYS], light={}, near={}, large=[]); J = [f'{src}/{r}-{l}.jpg' for l in stands.LIGHT for r in stands.PLACES if os.path.exists(f'{src}/{r}-{l}.jpg')]
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(distances, [(f'{src}/{r}.npz', out) for r in stands.PLACES if os.path.exists(f'{src}/{r}.npz')]): info['near'].update(q)
        for n, size in ex.map(tiles, [(p, out) for p in J]): r, l = n.rsplit('-', 1); info['light'].setdefault(l, []).append(r); 'l' in size and info['large'].append(n); print(n, {k: v // 1000 for k, v in size.items()}, 'kB', flush=True)
    for l in info['light']:
        if os.path.exists(f'{src}/outside-{l}.jpg'): Image.open(f'{src}/outside-{l}.jpg').save(f'{out}/outside-{l}.avif', quality=58, speed=5); info['outside'] = dict(at=stands.OUTSIDE, v=[round(.5 - math.radians(a) / 2 / LAT, 5) for a in stands.BAND[::-1]])
    info['ev'] = {l: {r: v for r, v in stands.EV[l].items() if v} for l in stands.LIGHT}      # how much lighter or darker than the rest a place is developed: on the way, the page evens it out
    import helpers; info['help'] = helpers.find(src)                               # who sees what the two ends of a way do not
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in info['light'].items()}, sum(os.path.getsize(p) for p in glob.glob(f'{out}/**/*.*', recursive=True)) // 1000000, 'MB')
def maps(src, out):
    """Only the distances again, and what goes with them."""
    info = json.load(open(f'{out}/places.json'))
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(distances, [(f'{src}/{r}.npz', out) for r in stands.PLACES if os.path.exists(f'{src}/{r}.npz')]): info['near'].update(q)
    json.dump(info, open(f'{out}/places.json', 'w'), separators=(',', ':'))
if __name__ == '__main__': dict(develop=develop, pack=pack, maps=maps)[sys.argv[1]](*sys.argv[2:])
