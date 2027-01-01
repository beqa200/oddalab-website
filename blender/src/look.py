"""The look of the film: air by distance, the glow of the low sun, exposure, AgX, a warm grade. Usage: look.py <exr ...> [out=dir] [ev=0 haze=1 ...]"""
import sys, os, glob, json, math, numpy as np, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post
CPU = {}
D = dict(dust=.045, ev=.3, haze=1., hz=1800., top=150., air=(1.0, .62, .36), airk=.9, glow=.10, spread=1., wb=(1, 1, 1), con=1.12, sat=1.08, warmhi=.05, coolsh=.03, vig=.16, look='AgX - Medium High Contrast', ca=0, lift=0.0, sharp=.45, maxhaze=.92, dusk=.75, fine=0)
AIR = {}
def horizon(f):
    """The colour of the sky just over the horizon, all the way round, as the camera of frame f has it: far things fade into it."""
    k = tuple(str(f.get(q)) for q in ('sky', 'skyrot', 'skygain', 'skytint', 'skysat', 'burn', 'az', 'elev'))
    if k not in AIR:
        import OpenEXR
        with OpenEXR.File(os.environ.get('ASSETS', '') + f'/hdri/{f["sky"]}_2k.exr') as x: ch = x.parts[0].channels; n = list(ch); i = np.asarray(ch[n[0]].pixels, 'f4')[..., :3] if len(n) == 1 else np.stack([np.asarray(ch[c].pixels, 'f4') for c in 'RGB'], -1)
        h, w = i.shape[:2]; el = np.array([7, 10, 13, 16]); rows = np.minimum(np.stack([i[int((90 - e) / 180 * h)] for e in el]), 6).mean(0); az = np.radians(np.arange(720) / 2 - 180); u = ((.5 - (az + math.radians(f['skyrot'])) / (2 * np.pi)) % 1 * w).astype(int) % w; c = rows[u] * np.array(f['skytint'], 'f4') * f['skygain']
        l = (c @ np.array([.2126, .7152, .0722], 'f4'))[:, None]; c = l + (c - l) * f['skysat']; e, a = math.radians(f['elev']), math.radians(f['az']); near = np.clip(.5 + .5 * np.cos(az - a) * math.cos(e), 0, 1) ** 2; am = (math.exp(-5.5 * .09) * (.2 + .8 * near) * f['burn'])[:, None]; c = c * (1 + am * (np.array([1.22, .60, .26]) - 1))
        q = np.r_[c, c, c]; AIR[k] = cv2.GaussianBlur(q.astype('f4'), (1, 0) if 0 else (1, 121), 24)[720:1440]
    return AIR[k]
def rays(f, W, H):
    if f.get('pano'):                                    # everything round one point
        lon, lat = [np.linspace(q[0] + (q[1] - q[0]) / n / 2, q[1] - (q[1] - q[0]) / n / 2, n) for q, n in ((f['lon'], W), (f['lat'][::-1], H))]; return np.stack([np.sin(lon)[None] * np.cos(lat)[:, None], np.cos(lon)[None] * np.cos(lat)[:, None], np.sin(lat)[:, None] + 0 * lon[None]], -1)
    F = np.subtract(f['look'], f['pos']) if 'rot' not in f else -np.array(f['rot'])[:3, 2]; F = F / np.linalg.norm(F); r = np.cross(F, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, F); t = math.tan(math.radians(f['fov'] / 2)); x = (np.arange(W) + .5) / W * 2 - 1; y = (1 - (np.arange(H) + .5) / H * 2) * H / W + 2 * f.get('shift', 0)
    return F + (x[None, :, None] * r + y[:, None, None] * u) * t
def follow(p, g, r=2, s=.15):
    """Out of focus the depth is grainy. Where the picture g itself shows an edge, p is averaged over what looks alike, so that it has the same clean
    edge; where it shows none (dark leaves before a dark hill), p is right as it is and stays."""
    p, g = p.astype('f4'), g.astype('f4'); k = np.ones((5, 5), 'u1'); w = np.clip((cv2.dilate(g, k) - cv2.erode(g, k) - .15) / .25, 0, 1); w = w * w * (3 - 2 * w); H, W = p.shape; P, G = (cv2.copyMakeBorder(a, r, r, r, r, cv2.BORDER_REPLICATE) for a in (p, g)); n = d = 0
    for y in range(2 * r + 1):
        for x in range(2 * r + 1): q = ((G[y:y + H, x:x + W] - g) / s) ** 2; q = 1 / (1 + q * q); n = n + q * P[y:y + H, x:x + W]; d = d + q
    return p * (1 - w) + n / d * w
def develop(rgb, z, mist=None, frame=None, beam=None, over=None, **o):
    o = {**D, **o}; H, W = rgb.shape[:2]; rgb = np.nan_to_num(rgb, nan=0, posinf=60) * np.array(o['wb'], 'f4')
    if o['haze'] and mist is not None:                   # air: a layer of haze over the town, seen through more of it the farther and the lower one looks
        q = np.minimum(z, 3005).astype('f4')                 # behind glass the averaged distance is noisy, the plain one has holes: the farther of its neighbours caps the first
        for _ in range(3): q = np.where(q < .01, cv2.dilate(q, np.ones((3, 3), 'u1')), q)
        d = cv2.GaussianBlur(np.minimum(5 + 3000 * np.clip(mist, 0, 1), cv2.dilate(q, np.ones((5, 5), 'u1'))), (0, 0), .9); D_ = rays(frame, W, H) if frame else None
        if frame: el = np.maximum(D_[..., 2] / np.linalg.norm(D_, axis=-1), .012); d = np.minimum(d, o['top'] / el); az = np.degrees(np.arctan2(D_[..., 1], D_[..., 0])); air = horizon(frame)[((az + 180) * 2).astype(int) % 720] * o['airk']
        else: air = np.array(o['air'], 'f4') * .55
        f = ((1 - np.exp(-np.maximum(d - 25, 0) / o['hz'] * o['haze'])) * o['maxhaze']).astype('f4')
        if frame and frame.get('fstop'): f = follow(f, np.log1p(4 * (rgb @ np.array([.2126, .7152, .0722], 'f4'))))      # the haze follows the edges of the picture
        f = f[..., None]; rgb = rgb * (1 - f) + air * f
    if frame and frame.get('cloud'):                     # low cloud between the camera and what stands behind it (clouds.py), and the sun itself
        import clouds
        D_ = rays(frame, W, H); D_ = D_ / np.linalg.norm(D_, axis=-1, keepdims=True); e, a = math.radians(frame['elev']), math.radians(frame['az']); mu = D_ @ np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)), 'f4'); w = np.degrees(np.arccos(np.clip(mu, -1, 1))).astype('f4'); free = (z > 9e3).astype('f4')
        k = frame['cloud'].get('disc', 1.); rgb = rgb + (k * (free * 60 * np.clip((.62 - w) / .12, 0, 1) + (.25 + .75 * free) * (2.6 * np.exp(-w / 1.3) + .85 * np.exp(-w / 5) + .28 * np.exp(-w / 14))))[..., None] * np.array((1, .56, .24), 'f4')
        c, k = clouds.march(frame, z); rgb = rgb * (1 - k) + c; frame['_cover'] = k[..., 0]
    if beam is not None and o['dust']: b = cv2.GaussianBlur(cv2.medianBlur(beam.astype('f4'), 3), (0, 0), 1.3); b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)[..., None]; rgb = rgb + o['dust'] * b * np.array([1.0, .60, .30], 'f4')      # sunbeams in the dust of the room
    if over is not None:                                 # what flies before the camera has a pass of its own, with its cover
        x0, y0, x1, y1 = frame['flybox']; q = rgb[y0:y1, x0:x1]; rgb[y0:y1, x0:x1] = q * (1 - np.clip(over[..., 3:], 0, 1)) + np.minimum(over[..., :3], 12) * np.array(o['wb'], 'f4')
    if o['glow']:
        s = cv2.resize(np.minimum(rgb, 14), (max(1, W // 4), max(1, H // 4)), interpolation=cv2.INTER_AREA); hi = np.maximum(s - 1.1, 0); g = sum(cv2.GaussianBlur(hi, (0, 0), W / 4 * k * o['spread']) * a * np.array(c, 'f4') for k, a, c in ((.004, .5, (1, .9, .8)), (.018, .32, (1, .82, .62)), (.07, .22, (1, .72, .48)))); rgb = rgb + o['glow'] * 3 * cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    x = np.ascontiguousarray((rgb * 2 ** o['ev']).astype('f4')); k = o['look']; CPU.setdefault(k, post.view(k)).applyRGB(x); x = x.clip(0, 1)
    l = x @ np.array([.2126, .7152, .0722], 'f4'); l = l[..., None]
    if o['con'] != 1: y = l + 1e-4; q = .42 * (y / .42) ** o['con']; q = np.where(y > .42, 1 - (1 - .42) * ((1 - y).clip(0) / (1 - .42)) ** o['con'], q); x = x * (q / y); l = q
    x = l + (x - l) * o['sat']; hi = np.clip((l - .45) / .5, 0, 1); lo = np.clip((.45 - l) / .45, 0, 1); x = x + hi * o['warmhi'] * np.array([.9, .25, -.9], 'f4') + lo * (1 - np.abs(lo * 2 - 1)) * o['coolsh'] * np.array([-.6, .1, .8], 'f4') + o['lift']
    if o['dusk']:                                        # no light blue: what is bluer than red turns to the pale rose grey of dusk, a little darker
        w = np.clip(np.maximum((x[..., 2:] - x[..., :1]) / .10, (np.minimum(x[..., 1:2], x[..., 2:]) - x[..., :1] + .02) / .05), 0, 1); w = w * w * (3 - 2 * w) * o['dusk']; l = (x @ np.array([.2126, .7152, .0722], 'f4'))[..., None]; x = x * (1 - w) + (l * np.array([1.035, .965, .985], 'f4') * .97 + (x - l) * .12) * w
    if o['sharp']:                                       # the last touch of a lens: fine edges a little crisper, without a halo
        l = (x @ np.array([.2126, .7152, .0722], 'f4')).astype('f4'); d = l - cv2.GaussianBlur(l, (0, 0), o['fine'] or max(.7, W / 3600)); x = x + (o['sharp'] * np.clip(d, -.09, .09))[..., None]
    if o['vig']: yy, xx = np.mgrid[0:H, 0:W]; m = max(W, H); r = (((xx - W / 2) / m) ** 2 + ((yy - H / 2) / m) ** 2) * 4; x = x * (1 - o['vig'] * r[..., None])
    return x.clip(0, 1).astype('f4')
def flown(p, fr):
    """The pass of what flies, for the picture p, if it has one."""
    n = p[:-4] + '.fly'
    if not (fr and fr.get('flybox') and os.path.exists(n)): return None
    import OpenEXR
    with OpenEXR.File(n) as f: return next(np.asarray(c.pixels, 'f4') for part in f.parts for k, c in part.channels.items() if k.endswith('Combined') or k in ('RGB', 'RGBA'))
def picture(p, out=None, q=93, **o):
    rgb, z, mist, _ = post.read(p); j = p[:-4] + '.json'; n = p[:-4] + '.npy'; fr = json.load(open(j)) if os.path.exists(j) else None; x = develop(rgb, z, mist, fr, np.load(n) if os.path.exists(n) and fr and fr.get('beams') else None, flown(p, fr), **{**((fr or {}).get('look_') or {}), **o}); i = (x * 255 + .5).astype('uint8')
    if out: cv2.imwrite(out, i[..., ::-1], [1, q])
    return i
if __name__ == '__main__':
    F = [a for a in sys.argv[1:] if '=' not in a]; o = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); od = o.pop('out', None); v = {k: (x if k == 'look' else tuple(float(t) for t in x.split(',')) if ',' in x else float(x)) for k, x in o.items()}
    for p in F: n = f'{od or os.path.dirname(p)}/{os.path.basename(p)[:-4]}.jpg'; i = picture(p, n, **v); print(n, i.mean().round(1))
