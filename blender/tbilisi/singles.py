"""The single pictures of the page's second part: the house with its floors, the kitchen, one room at sunset and at night, the yard at night.
parts.py asks for pictures(); singles.py develop <exr dir> <out dir> makes the jpg files, singles.py floors <floors.json of the page> says where the floors are in the picture of the house."""
import sys, os, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flight as fl, stands
F = fl.F; ALL = dict(living=1., kitchen=1., hall=1., child=1., bed=1., porch=1.)
def shot(name, w, h, pos, look, fov, L, on=ALL, spp=32, **o):
    L = {**(L if isinstance(L, dict) else dict(zip(fl.LK, L))), **{k: o.pop(k) for k in list(o) if k in fl.LK}}; g = fl.frame(15.)
    return {**g, **dict(name=name, s=15., pos=pos, look=look, fov=fov, w=w, h=h, spp=spp, on=on, inner=L['inner'] / L['lamps'], az=L['az'], elev=L['elev'], sun=L['sun'], warm=L['warm'], skygain=L['skygain'], skyrot=L['skyrot'], skysat=L['skysat'],
                    skytint=[L['tr'], L['tg'], L['tb']], burn=L['burn'], lamps=L['lamps'], rooms=L['rooms'], look_={**dict(ev=L['ev'], con=L['con'], sat=L['sat'], hz=L['hz'], airk=L['airk'], dusk=L['dusk'], wb=[L['wr'], 1, L['wb']]), **o})}
HOUSE = (-31., -66., 23.), (-6.5, 0., 22.)
ROOM = (-15.3, 1.55, F + 1.50), (-22.4, 5.2, F + 1.12), 72
YARD = (21., -93., 20.), (-8., 0., 20.)
def pictures(spp=32):
    day = stands.LIGHT['day'][1]; eve = stands.LIGHT['evening']; sun = stands.LIGHT['day'][0]
    return [shot('house', 2000, 1300, *HOUSE, 62, fl.YARD, spp=spp), shot('house-m', 1000, 1250, HOUSE[0], (-4.5, 0., 19.5), 44, fl.YARD, spp=spp),
            shot('kitchen', 1800, 1200, (-20.5, 9.05, F + 1.50), (-14.8, 9.55, F + 1.16), 66, sun, day, spp=spp), shot('room-sunset', 2400, 1230, *ROOM, sun, day, spp=spp), shot('room-night', 2400, 1230, *ROOM, *eve, spp=spp),
            shot('yard-night', 2400, 1110, *YARD, 60, fl.NIGHT, spp=spp), shot('yard-night-m', 1000, 1100, (13., -95., 20.), (-6., 0., 21.), 36, fl.NIGHT, spp=spp)]
SCENES = dict(hill=.3, flight=2.75, yard=5.45, facade=7.5, door=9.45, burst=12.7, rooms=15.9, night=fl.END)      # the picture of the film that stands for each text when the film stands still
def captions(src, out):
    """One picture of the film for every text, for visitors who asked for less motion. <dir of jpg>: where pack.py developed the film."""
    import numpy as np; from PIL import Image
    os.makedirs(out, exist_ok=True)
    for q in json.load(open(HERE + '/film.json'))['sets']:
        k = q['kind'][0]; I = np.array(fl.kept(q['kind'], q['n'])); S = fl.steps(q['n'], k == 't')[I]
        for n, s in SCENES.items(): im = Image.open(f'{src}/{k}{int(I[np.abs(S - s).argmin()]):04d}.jpg').convert('RGB'); im.resize((2000, 1125) if k == 'w' else (900, 1600), Image.LANCZOS).save(f'{out}/{n}{"" if k == "w" else "-m"}.jpg', quality=82, optimize=True, progressive=True)
def develop(src, out):
    import look; from PIL import Image
    L = {f['name']: f for f in pictures()}; os.makedirs(out, exist_ok=True)
    for n in L:
        p = f'{src}/{n}.exr'
        if not os.path.exists(p): continue
        f = json.load(open(p[:-4] + '.json')); rgb, z, mist, _ = look.post.read(p); x = look.develop(rgb, z, mist, f, None, None, **L[n]['look_']); Image.fromarray((x * 255 + .5).astype('u1')).save(f'{out}/{n}.jpg', quality=84, optimize=True, progressive=True); print(n, x.shape[1::-1])
def floors(out):
    """The outline of every storey of the house, along its walls and balconies, in the picture that the floor selector shows: 0 is the ground floor with the shops."""
    import numpy as np, re; src = open(HERE + '/quarter.py').read(); plan = eval(re.search(r"\n    a=(\(.*?\)),\n", src).group(1)); H, H0, W = (float(re.search(r'^H, H0, W, CEIL = ([\d.]+), ([\d.]+), ([\d.]+)', open(HERE + '/base.py').read(), re.M).group(i)) for i in (1, 2, 3)); n = int(re.search(r"A_ = dict\(name='a', nx=7, ny=5, n=(\d+)", src).group(1)); R = {}
    def run(i):
        """From the north-west corner round to the south-east one, as the eye in the yard sees it."""
        v = (i * 2 + 1) % 3; deep = lambda c: 1.80 if c in 'BL' else 1.28 if c == 'S' else .06; L = []; west, south = (plan[3][v], plan[0][v]) if i >= 0 else ('WWWWW', 'WWWWWWW')
        for k, c in enumerate(west): d = deep(c); L += [(-24.5 - d, 17.5 - k * W), (-24.5 - d, 17.5 - (k + 1) * W)]
        for k, c in enumerate(south): d = deep(c); L += [(-24.5 + k * W, -d), (-24.5 + (k + 1) * W, -d)]
        return np.array(L)
    for kind, name in (('wide', 'house'), ('tall', 'house-m')):
        f = next(q for q in pictures() if q['name'] == name); w, h = f['w'], f['h']; C = np.array(f['pos']); D = np.subtract(f['look'], C); D = D / np.linalg.norm(D); r = np.cross(D, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, D); t = math.tan(math.radians(f['fov'] / 2))
        def seen(P, z): X = np.c_[P, np.full(len(P), z)] - C; y = X @ D; return np.c_[(X @ r / y / t + 1) / 2 * w, (1 - X @ u / y / t * w / h) / 2 * h]
        p = lambda P: 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in P); L = []
        for k in range(n + 1): z0, z1 = (0., H0) if k == 0 else (H0 + (k - 1) * H, H0 + k * H); P = run(k - 1); lo, hi = seen(P, z0), seen(P, z1); L.append(dict(floor=k, line=p(lo), area=p(np.r_[lo, hi[::-1]]) + 'Z'))
        R[kind] = dict(box=f'0 0 {w} {h}', floors=L)
    json.dump(R, open(out, 'w'), separators=(',', ':'))
if __name__ == '__main__': sys.path.append(HERE + '/../src'); dict(captions=captions, develop=develop, floors=floors)[sys.argv[1]](*sys.argv[2:])
