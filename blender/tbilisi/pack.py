"""The rendered flight over Tbilisi into the pictures that the scroll plays (site/src/flight/). Uses the tools of ../src/film_pack.py.
Usage: pack.py develop <dir of exr> <dir of jpg>      grades every picture, and says where in the first ones the letters of the title can be seen
       pack.py press <dir of jpg>                     presses what is there already, while the others are still being rendered
       pack.py encode <dir of jpg> <out dir> [wide=4,tall=2] [dir of between.py]   writes w/ and p/ (large, wide and upright), s/ and q/ (small, in large files), m/ and n/ (exact steps), flow-*.webp, first-*.jpg, front-*.webp and film.json"""
import sys, os, glob, json, re, shutil, cv2, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../src']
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
SMALL = dict(wide=('s', (1280, 720), 70), tall=('q', (612, 1088), 70)); LARGE = dict(wide=('w', (2560, 1440), 80), tall=('p', (1080, 1920), 78))      # folder, size, quality. The small ones are all there before the page opens; the large ones come where one is
def webp(n, d): return f'{d}/{os.path.basename(n)[:-4]}.webp'
def press(src, kind, N):
    """Every picture is pressed only once, whichever of them the page gets."""
    c, C = f'{src}/small', f'{src}/large'; [os.makedirs(p, exist_ok=True) for p in (c, C)]; (_, small, qs), (_, large, ql) = SMALL[kind], LARGE[kind]
    def one(n):
        todo = [(z, v, p, cap) for z, v, p, cap in ((small, qs, webp(n, c), .10), (large, ql, webp(n, C), .125)) if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(n)]
        if not todo: return
        im = Image.open(n).convert('RGB'); s = f'{src}/sky/{os.path.basename(n)[:-4]}.png'
        if os.path.exists(s): im.putalpha(Image.open(s).point(lambda v: 128 + v // 2))              # never below one half, so that no browser loses the colour under it
        for z, v, p, cap in todo:
            x = im if im.size == z else im.resize(z, Image.LANCZOS)
            for v in (v, v - 10, v - 20):
                x.save(p + '.tmp', 'WEBP', quality=v, method=4, exact=True, alpha_quality=90)
                if os.path.getsize(p + '.tmp') <= z[0] * z[1] * cap: break              # leaves everywhere: nobody sees the difference, and the line does
            os.rename(p + '.tmp', p)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, N))
def encode(src, out, every='wide=1,tall=1', maps=''):
    """every: wide=4 takes every fourth picture, for a first look while the others are still being rendered. maps: the folder of between.py, made with the same steps."""
    import flight; import film_pack as fp; os.makedirs(out, exist_ok=True); info = json.load(open(f'{out}/film.json')) if os.path.exists(f'{out}/film.json') else {}; E = {k: int(v) for k, v in (q.split('=') for q in every.split(','))}
    for q in SETS:
        kind, k = q['kind'], q['kind'][0]; e = E.get(kind, 0); I = flight.kept(kind, q['n'], e) if e else []; N = [f'{src}/{k}{i:04d}.jpg' for i in I]; lost = [n for n in N if not os.path.exists(n)]
        if not N or lost: print('not packed:', kind, len(lost), 'of', len(N), 'are missing', lost[:3]); continue      # one kind can be packed without the other
        (d, small, _), (D, large, _) = SMALL[kind], LARGE[kind]; c, C = f'{src}/small', f'{src}/large'; os.makedirs(f'{out}/{D}', exist_ok=True); [os.remove(p) for p in glob.glob(f'{out}/{D}/f*.webp')]
        press(src, kind, N)
        for i, n in enumerate(N): shutil.copyfile(webp(n, C), f'{out}/{D}/f{i:03d}.webp')
        z = (1920, 1080) if kind == 'wide' else (900, 1600); Image.open(N[0]).convert('RGB').resize(z, Image.LANCZOS).save(f'{out}/first-{kind}.jpg', quality=84, optimize=True, progressive=True)
        a = Image.open(f'{src}/sky/{os.path.basename(N[0])[:-4]}.png').resize(z, Image.LANCZOS).point(lambda v: 255 - v); m = Image.new('RGBA', z, (0, 0, 0, 0)); m.putalpha(a); m.save(f'{out}/front-{kind}.webp', quality=50, method=6, alpha_quality=85)
        fl = fp.flow(N, f'{out}/flow-{kind}.webp', *((160, 90, 24) if kind == 'wide' else (90, 160, 24))); fl['bytes'] = os.path.getsize(f'{out}/flow-{kind}.webp'); steps = flight.steps(q['n'], kind == 'tall'); mb = lambda g: round(sum(os.path.getsize(p) for p in glob.glob(g)) / 1e6, 1)
        g = 'm' if kind == 'wide' else 'n'
        import between; t = f'{src}/maps-{g}'; go = between.pack(maps, k, I, t, .4 if e > 1 else .2) if maps else None
        if go: go['packs'] = fp.bundle(sorted(glob.glob(f'{t}/f*.webp')), f'{out}/{g}'); print('exact steps', sum(v > 0 for v in go['most']), 'of', len(N) - 1, mb(f'{t}/f*.webp'), 'MB')
        info[kind] = dict(frames=len(N), small=dict(dir=d, size=list(small), packs=fp.bundle({i: webp(n, c) for i, n in enumerate(N)}, f'{out}/{d}')), moves=go, size=list(large), marks={}, steps=[round(float(steps[i]), 3) for i in I], flow=fl)
        print(kind, len(N), 'pictures, small', mb(f'{out}/{d}/*.bin'), 'MB, large', mb(f'{out}/{D}/f*.webp'), 'MB, largest step', max(fl['most']), 'flow', fl['bytes'] // 1000, 'kB')
    info['end'] = flight.END; info['caps'] = {k: list(v) for k, v in flight.CAPS.items()}; json.dump(info, open(f'{out}/film.json', 'w'), separators=(',', ':'))
if __name__ == '__main__': dict(develop=develop, encode=encode, press=lambda src: [press(src, k, sorted(glob.glob(f'{src}/{k[0]}[0-9]*.jpg'))) for k in SMALL])[sys.argv[1]](*sys.argv[2:])
