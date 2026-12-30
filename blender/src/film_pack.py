"""The rendered flight into the pictures that the scroll plays (site/src/home/reel.js).
Usage: film_pack.py develop <dir of exr> <dir of png> <film.json of parts.py> [look.py options]     grades every picture; where the room changes, mixes the two states
       film_pack.py encode <dir of png> <out dir> <film.json of parts.py>   writes w/ and s/ (large and small, wide), p/ (upright), flow-*.webp, film.json
       film_pack.py stills <dir of exr> <out dir>                           the single pictures of the second part into still/"""
import sys, os, glob, json, re, cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
cv2.setNumThreads(1); SKY = .08; STILLS = ('river', 'quay', 'court', 'rise', 'balcony', 'raw', 'bare', 'living')
def sweep(z, f, p, new):
    """Where the room has already changed, 0 to 1 for every point: the change runs through the room from the wall towards the windows, p says how far it is."""
    import look; H, W = z.shape; X = np.array(f['pos']) + look.rays(f, W, H) * np.minimum(np.nan_to_num(z, nan=60, posinf=60), 60)[..., None]
    s = np.hypot(X[..., 0] - 5.5, X[..., 1] - .6) if new == 'bare' else .45 * (X[..., 0] - 6) + .95 * (.5 - X[..., 1]); s = s + .16 * np.sin(X[..., 2] * 2.1 + X[..., 0] * .7)
    s = np.clip(cv2.GaussianBlur(cv2.medianBlur(s.astype('f4'), 5), (0, 0), W / 900), -2, 13); e = -2.2 + p * 17; return np.clip((e - s) / 1.7, 0, 1)
def _one(a):
    of, F, src, out, o = a; import look; x = 0; F.sort(key=lambda f: ('raw', 'bare', 'full').index(f['state']) + (f['sun'] == 0)); I = []
    for f in F:
        p = f'{src}/{f["name"]}.exr'; rgb, z, mist, _ = look.post.read(p); n = p[:-4] + '.npy'; b = np.load(n) if f.get('beams') and os.path.exists(n) else None; I.append(look.develop(rgb, z, mist, f, b, **{**f['look_'], **o}).astype('f4'))
    if len(F) == 2 and F[0]['state'] != F[1]['state']:
        m = sweep(z, F[1], F[1]['share'], F[1]['state']); m = m * m * (3 - 2 * m); edge = (4 * m * (1 - m))[..., None]; x = I[0] * (1 - m[..., None]) + I[1] * m[..., None]; x = x + edge * .10 * np.array([1, .72, .42], 'f4') * (.25 + x)      # a breath of light goes with it
    else: x = sum(i * f['share'] for i, f in zip(I, F)) / sum(f['share'] for f in F)
    if F[0]['u'] < SKY:                                  # where the sky is, smooth at the edges of the roofs: the title of the page stands in it
        m = np.clip((np.clip(mist, 0, 1) - .5) / .47, 0, 1); far = np.where(np.isfinite(z), z, 1e9); m = np.where(cv2.erode(far.astype('f4'), np.ones((3, 3), 'u1')) > 1e4, 1, m); m[cv2.dilate(far.astype('f4'), np.ones((3, 3), 'u1')) < 9e3] = 0; os.makedirs(f'{out}/sky', exist_ok=True); cv2.imwrite(f'{out}/sky/{of}.png', (m * 255 + .5).astype('u1'))
    x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; cv2.imwrite(f'{out}/{of}.png', (x[..., ::-1].clip(0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); return of     # the noise of one step keeps the sky from showing bands
def looks(plan):
    """How each picture is developed, as flight.py has it now: the grade can change without a new render."""
    import flight; return {f['name']: f['look_'] for q in json.load(open(plan))['sets'] if q['kind'] in ('wide', 'tall') for f in flight.frames(q['n'], q['kind'] == 'tall')[0]}
def develop(src, out, plan, *opt):
    o = {k: (tuple(float(t) for t in x.split(',')) if ',' in x else float(x)) for k, x in (a.split('=') for a in opt)}; os.makedirs(out, exist_ok=True); G = {}; L = looks(plan)
    for p in glob.glob(src + '/*.json'):
        f = json.load(open(p)); f['look_'] = L.get(f['name'], f['look_'])
        if 'of' in f and re.match(r'[wt]\d+$', f['of']) and os.path.exists(p[:-5] + '.exr'): G.setdefault(f['of'], []).append(f)
    J = [(k, v, src, out, o) for k, v in sorted(G.items()) if abs(sum(f['share'] for f in v) - 1) < .02 or print('incomplete', k)]
    J = [j for j in J if not os.path.exists(f'{out}/{j[0]}.png') or os.path.getmtime(f'{out}/{j[0]}.png') < max(os.path.getmtime(f'{src}/{f["name"]}.exr') for f in j[1])]
    with ProcessPoolExecutor(4) as ex: n = len(list(ex.map(_one, J, chunksize=2)))
    print(n, 'pictures')
def flow(names, out, tw, th, cols):
    """How every point moves from one picture to the next and back: the page draws any moment in between without a double image.
    One tile per pair, four small grey pictures in it: forward x, y, back x, y; stored as sign * sqrt(share of the largest step)."""
    W, H = tw * 6, th * 6; g = lambda f: cv2.resize(cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2GRAY), (W, H), interpolation=cv2.INTER_AREA)
    with ThreadPoolExecutor(4) as p: G = list(p.map(g, names))
    def pair(i):
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); T = []
        for a, b in ((G[i], G[i + 1]), (G[i + 1], G[i])):
            v = dis.calc(a, b, None); v = np.dstack([cv2.medianBlur(v[..., k].copy(), 5) for k in (0, 1)]); v = cv2.resize(v, (tw, th), interpolation=cv2.INTER_AREA); T += [v[..., 0] / W, v[..., 1] / H]
        return T
    with ThreadPoolExecutor(4) as p: F = list(p.map(pair, range(len(G) - 1)))
    A = np.full((((len(F) + cols - 1) // cols) * th * 2, cols * tw * 2), 128, 'u1'); most = []
    for i, T in enumerate(F):
        s = float(np.clip(np.percentile(np.abs(np.array(T)), 99.8), 1e-4, .12)); most.append(round(s, 5)); y, x = i // cols * th * 2, i % cols * tw * 2
        for k, v in enumerate(T): v = np.clip(v, -s, s); e = np.sign(v) * np.sqrt(np.abs(v) / s); A[y + k // 2 * th:y + k // 2 * th + th, x + k % 2 * tw:x + k % 2 * tw + tw] = np.clip(np.round(128 + e * 127), 1, 255)
    Image.fromarray(A).convert('RGB').save(out, quality=94, method=4); return dict(tile=[tw, th], columns=cols, most=most)
def encode(src, out, plan):
    import flight; S = json.load(open(plan))['sets']; os.makedirs(out, exist_ok=True); info = json.load(open(f'{out}/film.json')) if os.path.exists(f'{out}/film.json') else {}      # one kind can be packed without the other
    for kind, key in (('wide', 'w'), ('tall', 't')):
        s = next((q for q in S if q['kind'] == kind), None); N = sorted(glob.glob(f'{src}/{key}[0-9]*.png'))
        if not s or not N: continue
        assert len(N) == s['n'], (kind, len(N), s['n']); marks = {k: round(v, 5) for k, v in flight.curve(kind == 'tall')[3].items()}; w, h = (int(v) for v in s['size'].split('x')); sets = [('w', (w, h), 80), ('s', (1600, 900), 78)] if kind == 'wide' else [('p', (min(w, 1080), min(w, 1080) * h // w), 78)]
        for d, _, _ in sets: os.makedirs(f'{out}/{d}', exist_ok=True); [os.remove(x) for x in glob.glob(f'{out}/{d}/f*.webp')]
        def one(i):
            im = Image.open(N[i]).convert('RGB')
            q_ = f'{src}/sky/{os.path.basename(N[i])}'; sky = Image.open(q_) if os.path.exists(q_) else None
            if sky: im.putalpha(sky.point(lambda v: 128 + v // 2))              # never below one half, so that no browser loses the colour under it
            for d, z, q in sets: (im if im.size == z else im.resize(z, Image.LANCZOS)).save(f'{out}/{d}/f{i:03d}.webp', quality=q, method=4, exact=True, alpha_quality=90)
        with ThreadPoolExecutor(4) as p: list(p.map(one, range(len(N))))
        im = Image.open(N[0]).convert('RGB'); im.resize((1920, 1080) if kind == 'wide' else (900, 1600), Image.LANCZOS).save(f'{out}/first-{kind}.jpg', quality=84, optimize=True, progressive=True)
        os.makedirs(f'{out}/still', exist_ok=True); z0 = (1920, 1080) if kind == 'wide' else (900, 1600)
        a = Image.open(f'{src}/sky/{os.path.basename(N[0])}').resize(z0, Image.LANCZOS).point(lambda v: 255 - v); k = Image.new('RGBA', z0, (0, 0, 0, 0)); k.putalpha(a); k.save(f'{out}/front-{kind}.webp', quality=50, method=6, alpha_quality=85)
        for n in STILLS: Image.open(N[round((0 if n == 'river' else marks[n]) * (len(N) - 1))]).convert('RGB').resize((2000, 1125) if kind == 'wide' else (900, 1600), Image.LANCZOS).save(f'{out}/still/{n}{"" if kind == "wide" else "-m"}.jpg', quality=80, optimize=True, progressive=True)
        info[kind] = dict(frames=len(N), size=[w, h], marks=marks, flow=flow(N, f'{out}/flow-{kind}.webp', *((160, 90, 20) if kind == 'wide' else (90, 160, 20)))); mb = lambda d: sum(os.path.getsize(x) for x in glob.glob(f'{out}/{d}/*.webp')) / 1e6
        print(kind, len(N), 'pictures', {d: round(mb(d), 1) for d, _, _ in sets}, 'MB, largest step', max(info[kind]['flow']['most']), 'flow', os.path.getsize(f'{out}/flow-{kind}.webp') // 1000, 'kB')
    json.dump(info, open(f'{out}/film.json', 'w'), separators=(',', ':'))
def stills(src, out):
    """The single pictures of the second part (stills.py)."""
    import look, stills as S; os.makedirs(f'{out}/still', exist_ok=True)
    for f in S.pictures():
        p = f'{src}/{f["name"]}.exr'
        if not os.path.exists(p): print('missing', f['name']); continue
        f = dict(json.load(open(p[:-4] + '.json')), look_=f['look_']); rgb, z, mist, _ = look.post.read(p); q = f'{out}/still/{f["name"]}.jpg'; x = look.develop(rgb, z, mist, f, None, **f['look_'])
        x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; Image.fromarray((x.clip(0, 1) * 255 + .5).astype('u1')).save(q, quality=82, optimize=True, progressive=True); print(f['name'], x.shape[1::-1], os.path.getsize(q) // 1000, 'kB')
if __name__ == '__main__': dict(develop=develop, encode=encode, stills=stills)[sys.argv[1]](*sys.argv[2:])
