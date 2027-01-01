"""The rendered flight into the pictures that the scroll plays (site/src/home/reel.js).
Usage: film_pack.py develop <dir of exr> <dir of png> <film.json of parts.py> [look.py options]     grades every picture; where the room changes, mixes the two states
       film_pack.py encode <dir of png> <out dir> <film.json of parts.py> [dir of motion.py]   writes w/ and p/ (large, wide and upright), s/ and q/ (small, bundled), m/ and n/ (moves, bundled), flow-*.webp, film.json
       film_pack.py stills <dir of exr> <out dir>                           the single pictures of the second part into still/"""
import sys, os, glob, json, re, math, cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
cv2.setNumThreads(1); SKY = .08; STILLS = ('river', 'quay', 'court', 'rise', 'balcony', 'raw', 'bare', 'living')
def dusk(day, night, z, mist, f, p):
    """Evening into night, p from 0 to 1: the light goes evenly, but every window of the town comes on at its own moment."""
    import look; H, W = mist.shape; e = p * p * (3 - 2 * p); y = night.max(-1).astype('f4'); house = cv2.erode((np.clip(mist, 0, 1) < .8).astype('u1'), np.ones((3, 3), 'u1')) * (5 + 3000 * mist > 30)
    lit = np.clip((y - cv2.GaussianBlur(y, (0, 0), W / 150) - .05) / .12, 0, 1) * house; n, L, _, C = cv2.connectedComponentsWithStats((lit > .25).astype('u1'))      # every lit window is one patch
    R = look.rays(f, W, H); i = C[:, ::-1].round().astype(int); r = R[i[:, 0].clip(0, H - 1), i[:, 1].clip(0, W - 1)]; r = r / np.linalg.norm(r, axis=-1, keepdims=True); az, el = np.arctan2(r[:, 1], r[:, 0]), np.arcsin(r[:, 2]); h = np.arccos(np.cos(az * 170 + 2.3 * np.sin(el * 310) + el * 90)) / math.pi      # its moment follows from the direction it is seen in, so it stays the same while the camera moves
    on = np.clip((p * 1.2 - h * .95) / .16, 0, 1); on[0] = 0; w = cv2.dilate((L > 0).astype('f4'), np.ones((3, 3), 'u1')); k = (1 - w)[..., None]; q = lambda x: cv2.GaussianBlur(x.astype('f4'), (0, 0), W / 260); g = q(k)[..., None]
    dark = np.where(w[..., None] > 0, np.minimum(night, q(night * k) / np.maximum(g, 1e-3)), night); t = cv2.GaussianBlur(cv2.dilate(np.where(L > 0, on[L], 0).astype('f4'), np.ones((3, 3), 'u1')), (0, 0), W / 2400)      # the town with its lamps out, and the light that each window adds
    return day * (1 - e) + dark * e + (night - dark) * (t * (.55 + .45 * e))[..., None]
def sun(x, f, free):
    """A camera shows the low sun as light that runs into the sky, the film curve makes a flat grey plate of it: here it gets its light back.
    x: the developed picture, 0 to 1; free: where the sky is seen."""
    import look; H, W = free.shape; e, a = math.radians(f['elev']), math.radians(f['az']); R = look.rays(f, W, H); w = np.degrees(np.arccos(np.clip(R @ np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) / np.linalg.norm(R, axis=-1), -1, 1))).astype('f4')
    if w.min() > 14: return x
    v = .22 + .78 * cv2.GaussianBlur(free.astype('f4'), (0, 0), W / 260); g = (.8 * np.exp(-(w / 1.1) ** 1.3) + .34 * np.exp(-w / 3.4)) * v; x = 1 - (1 - np.clip(x, 0, 1)) * (1 - g[..., None] * np.array((1, .84, .55), 'f4')); d = (np.clip((.9 - w) / .42, 0, 1) ** 1.5 * free)[..., None]; return (x * (1 - d) + d * np.array((1, .965, .88), 'f4')).astype('f4')
def _one(a):
    of, F, src, out, o = a; import look; F.sort(key=lambda f: f['sun'] == 0); I = []
    for f in F:
        p = f'{src}/{f["name"]}.exr'; rgb, z, mist, _ = look.post.read(p); n = p[:-4] + '.npy'; b = np.load(n) if f.get('beams') and os.path.exists(n) else None; I.append(look.develop(rgb, z, mist, f, b, **{**f['look_'], **o}).astype('f4'))
    x = dusk(I[0], I[1], z, mist, F[0], F[1]['share']) if len(F) == 2 else I[0]
    if F[0]['u'] < SKY:                                  # where the sky is, smooth at the edges of the roofs and of the clouds: the title of the page stands in it
        m = np.clip((np.clip(mist, 0, 1) - .5) / .47, 0, 1); far = np.where(np.isfinite(z), z, 1e9); m = np.where(cv2.erode(far.astype('f4'), np.ones((3, 3), 'u1')) > 1e4, 1, m); m[cv2.dilate(far.astype('f4'), np.ones((3, 3), 'u1')) < 9e3] = 0; m = m * (1 - np.clip(F[0].get('_cover', 0 * m), 0, 1)); os.makedirs(f'{out}/sky', exist_ok=True); cv2.imwrite(f'{out}/sky/{of}.png', (m * 255 + .5).astype('u1'))
        if F[0].get('cloud'): x = sun(x, F[0], m)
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
def depth(src, out):
    """The depth of every picture on its own, coarser, for motion.py."""
    import post; os.makedirs(out, exist_ok=True)
    def one(p):
        f = json.load(open(p)); o = f'{out}/{f["of"]}.npy'
        if 'night' in f['name'] or os.path.exists(o) or not os.path.exists(p[:-5] + '.exr'): return
        z = post.read(p[:-5] + '.exr')[1]; s = 4 if z.shape[1] > 2000 else 3; np.save(o, z[s // 2::s, s // 2::s].astype('f4'))
    with ThreadPoolExecutor(4) as p: list(p.map(one, sorted(glob.glob(f'{src}/[wt][0-9]*.json'))))
def moves(src, key, out):
    """The maps of motion.py as pictures: 11 bits for how far across, 11 for how far down, 2 for where it is seen. The low 8 bits stand alone: they pack best. Three moments, one under the other."""
    N = sorted(glob.glob(f'{src}/{key}[0-9]*.npy')); os.makedirs(out, exist_ok=True); [os.remove(x) for x in glob.glob(f'{out}/f*.webp')]
    if not N: return None
    I = [int(os.path.basename(p)[1:-4]) for p in N]; assert I == list(range(I[0], I[-1] + 1)), 'a map is missing'
    def one(p):
        M = np.load(p).astype('f4'); s = float(np.clip(np.percentile(np.abs(M[:, :2]), 99.9), .15, .6)); q = np.round(1024 + np.clip(M[:, :2] / s, -1, 1) * 1023).astype('u2'); x, y, v = q[:, 0], q[:, 1], np.round(M[:, 2] * 2).astype('u2')
        Image.fromarray(np.stack([x & 255, y & 255, x >> 8 | y >> 8 << 3 | v << 6], -1).astype('u1').reshape(-1, M.shape[3], 3)).save(f'{out}/f{int(os.path.basename(p)[1:-4]):03d}.webp', lossless=True, quality=70, method=4); return round(s, 5)
    with ThreadPoolExecutor(4) as p: L = list(p.map(one, N)); return {'from': I[0], 'most': L, 'size': Image.open(f'{out}/f{I[0]:03d}.webp').size}
SMALL = {'s': (1600, 900), 'q': (720, 1280)}                                  # the pictures of the movement, wide and upright: they are loaded before the page opens
def shrink(src, out, plan):
    """The single pictures in the sizes of the page. Can run while others are still being developed: what is there and newer than its source is kept."""
    done = {}
    for s in json.load(open(plan))['sets']:
        if s['kind'] not in ('wide', 'tall'): continue
        w, h = (int(v) for v in s['size'].split('x')); sets = [(f'{out}/w', (w, h), 82), (f'{src}/small/s', SMALL['s'], 75)] if s['kind'] == 'wide' else [(f'{out}/p', (min(w, 1080), min(w, 1080) * h // w), 80), (f'{src}/small/q', SMALL['q'], 74)]; N = sorted(glob.glob(f'{src}/{s["kind"][0]}[0-9]*.png')); done[s['kind']] = N, sets
        for d, _, _ in sets: os.makedirs(d, exist_ok=True); [os.remove(x) for x in glob.glob(f'{d}/f*.webp') if not os.path.exists(f'{src}/{s["kind"][0]}{os.path.basename(x)[1:-5]}.png')]
        def one(n):
            todo = [(z, q, p) for d, z, q in sets for p in [f'{d}/f{os.path.basename(n)[1:-4]}.webp'] if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(n)]
            if not todo: return
            im = Image.open(n).convert('RGB'); q_ = f'{src}/sky/{os.path.basename(n)}'; sky = Image.open(q_) if os.path.exists(q_) else None
            if sky: im.putalpha(sky.point(lambda v: 128 + v // 2))              # never below one half, so that no browser loses the colour under it
            for z, q, p in todo:
                x = im if im.size == z else im.resize(z, Image.LANCZOS); x.save(p + '.tmp', 'WEBP', quality=q, method=4, exact=True, alpha_quality=90)
                if os.path.getsize(p + '.tmp') > z[0] * z[1] * .125: x.save(p + '.tmp', 'WEBP', quality=q - 8, method=4, exact=True, alpha_quality=90)      # leaves everywhere: nobody sees the difference, and the line does
                os.rename(p + '.tmp', p)
        with ThreadPoolExecutor(4) as p: list(p.map(one, N))
    return done
def bundle(names, out, each=48):
    """Many small files in a few large ones: a line that is far from the server fetches them several times faster. The first one holds
    every eighth picture, so that the whole way can be gone early; the others hold the rest in their order. What is in them: lists of [picture, bytes]."""
    os.makedirs(out, exist_ok=True); [os.remove(x) for x in glob.glob(f'{out}/*.bin') + glob.glob(f'{out}/f*.webp')]; I = names if isinstance(names, dict) else {int(os.path.basename(p)[1:-5]): p for p in names}; first = [i for i in I if i % 8 == 0]; rest = [i for i in I if i % 8]; lists = []
    for k, part in enumerate([first] + [rest[j:j + each] for j in range(0, len(rest), each)]):
        B = [open(I[i], 'rb').read() for i in part]; open(f'{out}/{k:02d}.bin', 'wb').write(b''.join(B)); lists.append([[i, len(b)] for i, b in zip(part, B)])
    return lists
def encode(src, out, plan, mot=''):
    import flight; S = json.load(open(plan))['sets']; os.makedirs(out, exist_ok=True); info = json.load(open(f'{out}/film.json')) if os.path.exists(f'{out}/film.json') else {}; done = shrink(src, out, plan)
    for kind, key in (('wide', 'w'), ('tall', 't')):
        s = next((q for q in S if q['kind'] == kind), None); N, sets = done.get(kind, ([], []))
        if not N: continue                                                     # one kind can be packed without the other
        assert len(N) == s['n'], (kind, len(N), s['n']); marks = {k: round(v, 5) for k, v in flight.curve(kind == 'tall')[3].items()}; w, h = (int(v) for v in s['size'].split('x'))
        im = Image.open(N[0]).convert('RGB'); im.resize((1920, 1080) if kind == 'wide' else (900, 1600), Image.LANCZOS).save(f'{out}/first-{kind}.jpg', quality=84, optimize=True, progressive=True)
        os.makedirs(f'{out}/still', exist_ok=True); z0 = (1920, 1080) if kind == 'wide' else (900, 1600)
        a = Image.open(f'{src}/sky/{os.path.basename(N[0])}').resize(z0, Image.LANCZOS).point(lambda v: 255 - v); k = Image.new('RGBA', z0, (0, 0, 0, 0)); k.putalpha(a); k.save(f'{out}/front-{kind}.webp', quality=50, method=6, alpha_quality=85)
        for n in STILLS: Image.open(N[round((0 if n == 'river' else marks[n]) * (len(N) - 1))]).convert('RGB').resize((2000, 1125) if kind == 'wide' else (900, 1600), Image.LANCZOS).save(f'{out}/still/{n}{"" if kind == "wide" else "-m"}.jpg', quality=80, optimize=True, progressive=True)
        c, g = ('s', 'm') if kind == 'wide' else ('q', 'n'); go = moves(mot, key, f'{src}/small/{g}') if mot else None; small = bundle(sorted(glob.glob(f'{src}/small/{c}/f*.webp')), f'{out}/{c}')
        if go: go['packs'] = bundle(sorted(glob.glob(f'{src}/small/{g}/f*.webp')), f'{out}/{g}')
        info[kind] = dict(frames=len(N), small=dict(dir=c, size=SMALL[c], packs=small), moves=go, size=[w, h], marks=marks, flow=flow(N, f'{out}/flow-{kind}.webp', *((160, 90, 20) if kind == 'wide' else (90, 160, 20)))); info[kind]['flow']['bytes'] = os.path.getsize(f'{out}/flow-{kind}.webp'); mb = lambda d: sum(os.path.getsize(x) for x in glob.glob(f'{d}/*.webp')) / 1e6
        print(kind, len(N), 'pictures', {os.path.basename(d): round(mb(d), 1) for d, _, _ in sets}, 'MB, largest step', max(info[kind]['flow']['most']), 'flow', os.path.getsize(f'{out}/flow-{kind}.webp') // 1000, 'kB')
    json.dump(info, open(f'{out}/film.json', 'w'), separators=(',', ':'))
def stills(src, out):
    """The single pictures of the second part (stills.py)."""
    import look, stills as S; os.makedirs(f'{out}/still', exist_ok=True)
    for f in S.pictures():
        p = f'{src}/{f["name"]}.exr'
        if not os.path.exists(p): print('missing', f['name']); continue
        f = dict(json.load(open(p[:-4] + '.json')), look_=f['look_']); rgb, z, mist, _ = look.post.read(p); q = f'{out}/still/{f["name"]}.jpg'; x = look.develop(rgb, z, mist, f, None, **f['look_'])
        x = x + (np.random.default_rng(3).random(x.shape[:2] + (1,), 'f4') - .5) / 255; Image.fromarray((x.clip(0, 1) * 255 + .5).astype('u1')).save(q, quality=82, optimize=True, progressive=True); print(f['name'], x.shape[1::-1], os.path.getsize(q) // 1000, 'kB')
if __name__ == '__main__': dict(develop=develop, depth=depth, shrink=shrink, encode=encode, stills=stills)[sys.argv[1]](*sys.argv[2:])
