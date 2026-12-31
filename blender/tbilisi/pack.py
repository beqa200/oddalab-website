"""The rendered flight over Tbilisi into the pictures that the scroll plays (site/src/flight/). Uses the tools of ../src/film_pack.py.
Usage: pack.py develop <dir of exr> <dir of png>      grades every picture, and says where in the first ones the letters of the title can be seen
       pack.py encode <dir of png> <out dir>          writes s/ (wide) and q/ (upright) in large files, flow-*.webp, first-*.jpg, front-*.webp and film.json"""
import sys, os, glob, json, re, cv2, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
cv2.setNumThreads(1); TITLE = 1.7                                             # up to this place on the way the title can be seen
SETS = json.load(open(HERE + '/film.json'))['sets']
def looks():
    """How each picture is developed, as flight.py has it now: the grade can change without a new render."""
    import flight; return {f['name']: f for q in SETS if 'n' in q for f in flight.frames(q['n'], q['kind'] == 'tall')}
def _one(a):
    p, out, L = a; import look; f = json.load(open(p[:-4] + '.json')); f['look_'] = L['look_'] if L else f['look_']; n = f['name']; rgb, z, mist, _ = look.post.read(p); fly = look.flown(p, f); x = look.develop(rgb, z, mist, f, None, fly, **f['look_']).astype('f4')
    if f['s'] < TITLE:
        # the letters stand between the hills and the town; the fluff of the dandelion before them lets a part of them through
        m = np.clip(np.clip(mist, 0, 1) / .5, 0, 1); town = (z > 3) & (z < 1400); m[cv2.dilate(town.astype('u1'), np.ones((3, 3), 'u1')) > 0] = 0; m[~np.isfinite(z) | (z > 1400)] = 1;
        if fly is not None: x0, y0, x1, y1 = f['flybox']; m[y0:y1, x0:x1] *= 1 - np.clip(fly[..., 3], 0, 1)
        cv2.imwrite(f'{out}/sky/{n}.png', (m * 255 + .5).astype('u1'))
    x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; cv2.imwrite(f'{out}/{n}.jpg', (x[..., ::-1].clip(0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); return n
def develop(src, out):
    os.makedirs(f'{out}/sky', exist_ok=True); L = looks(); J = [(p, out, L.get(n)) for p in sorted(glob.glob(src + '/[wtxy][0-9]*.exr')) for n in [os.path.basename(p)[:-4]] if not os.path.exists(f'{out}/{n}.jpg') or os.path.getmtime(f'{out}/{n}.jpg') < os.path.getmtime(p)]
    with ProcessPoolExecutor(4) as ex: print(len(list(ex.map(_one, J, chunksize=2))), 'pictures')
def encode(src, out):
    import flight; import film_pack as fp; os.makedirs(out, exist_ok=True); info = json.load(open(f'{out}/film.json')) if os.path.exists(f'{out}/film.json') else {}
    for q in SETS:
        kind, k = q['kind'], q['kind'][0]; N = sorted(glob.glob(f'{src}/{k}[0-9]*.png')); w, h = (int(v) for v in q['size'].split('x')); d, c = ('s', 'q')[kind == 'tall'], f'{src}/small/{k}'; os.makedirs(c, exist_ok=True)
        if len(N) != q['n']: print('not packed:', kind, len(N), 'of', q['n']); continue      # one kind can be packed without the other
        def one(n):
            i = int(os.path.basename(n)[1:-4]); p = f'{c}/f{i:03d}.webp'
            if os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(n): return
            im = Image.open(n).convert('RGB'); s = f'{src}/sky/{os.path.basename(n)}'
            if os.path.exists(s): im.putalpha(Image.open(s).point(lambda v: 128 + v // 2))              # never below one half, so that no browser loses the colour under it
            im.save(p + '.tmp', 'WEBP', quality=72, method=4, exact=True, alpha_quality=90)
            if os.path.getsize(p + '.tmp') > w * h * .10: im.save(p + '.tmp', 'WEBP', quality=62, method=4, exact=True, alpha_quality=90)
            os.rename(p + '.tmp', p)
        with ThreadPoolExecutor(4) as ex: list(ex.map(one, N))
        z = (1920, 1080) if kind == 'wide' else (900, 1600); Image.open(N[0]).convert('RGB').resize(z, Image.LANCZOS).save(f'{out}/first-{kind}.jpg', quality=84, optimize=True, progressive=True)
        a = Image.open(f'{src}/sky/{os.path.basename(N[0])}').resize(z, Image.LANCZOS).point(lambda v: 255 - v); m = Image.new('RGBA', z, (0, 0, 0, 0)); m.putalpha(a); m.save(f'{out}/front-{kind}.webp', quality=50, method=6, alpha_quality=85)
        fl = fp.flow(N, f'{out}/flow-{kind}.webp', *((160, 90, 24) if kind == 'wide' else (90, 160, 24))); fl['bytes'] = os.path.getsize(f'{out}/flow-{kind}.webp')
        info[kind] = dict(frames=len(N), small=dict(dir=d, size=[w, h], packs=fp.bundle(sorted(glob.glob(f'{c}/f*.webp')), f'{out}/{d}')), moves=None, size=[w, h], marks={}, steps=[round(float(s), 3) for s in flight.steps(q['n'], kind == 'tall')], flow=fl)
        print(kind, len(N), 'pictures', round(sum(os.path.getsize(p) for p in glob.glob(f'{c}/f*.webp')) / 1e6, 1), 'MB, largest step', max(fl['most']), 'flow', fl['bytes'] // 1000, 'kB')
    info['end'] = flight.END; info['caps'] = {k: list(v) for k, v in flight.CAPS.items()}; json.dump(info, open(f'{out}/film.json', 'w'), separators=(',', ':'))
if __name__ == '__main__': dict(develop=develop, encode=encode)[sys.argv[1]](*sys.argv[2:])
