"""Turns linear EXR frames into pictures: haze by distance, glow, exposure, AgX, a light grade.
Usage: post.py <in dir or files> <out dir> [ev=0] [look=...] [q=92] [w=0]"""
import sys, os, glob, json, numpy as np, cv2
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import PyOpenColorIO as OCIO
CFG = os.environ.get('OCIO') or next(iter(glob.glob(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/.venv/lib/python*/site-packages/bpy/*/datafiles/colormanagement/config.ocio')), '')   # Blender's own colour set
def view(look='AgX - Medium High Contrast'):
    c = OCIO.Config.CreateFromFile(CFG); t = OCIO.LookTransform(src='Linear Rec.709', dst='AgX Base sRGB', looks=look) if 0 else None
    d = OCIO.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX'); v = OCIO.LegacyViewingPipeline(); v.setDisplayViewTransform(d); v.setLooksOverride(look); v.setLooksOverrideEnabled(bool(look)); return v.getProcessor(c).getDefaultCPUProcessor()
def read(p):
    import OpenEXR
    ch = {}
    with OpenEXR.File(p) as f:
        for part in f.parts:
            for k, v in part.channels.items(): ch[k] = v.pixels
    rgb = next(v for k, v in ch.items() if k.endswith('Combined') or k in ('RGB', 'RGBA')); get = lambda q: next((np.asarray(v, 'f4').reshape(rgb.shape[:2]) for k, v in ch.items() if any(s in k for s in q)), None); return np.asarray(rgb, 'f4')[..., :3].copy(), get(('Depth', '.Z')), get(('Mist',)), get(('mirror',))
def grade(rgb, z, mist=None, ev=0., wb=(1, 1, 1), haze=1., glow=.05, dusk=0., cpu=None, look='AgX - Medium High Contrast', sat=1.0, grain=0, skysat=1.0, skytint=(1, 1, 1), knee=0., cool=0., land=0., spread=1., rosy=0., mir=None):
    H, W = rgb.shape[:2]; rgb = rgb * np.array(wb, 'f4')
    if mist is not None:
        sky = np.clip((mist - .995) / .005, 0, 1)[..., None] if z is None else cv2.GaussianBlur((z > 1e4).astype('f4'), (0, 0), .7)[..., None]
        dry = sky; sky = sky if mir is None else np.maximum(sky, cv2.GaussianBlur((mir > 850).astype('f4'), (0, 0), .7)[..., None])   # the sky, and the sky seen in the water
        if skysat != 1: l = rgb @ np.array([.2126, .7152, .0722], 'f4'); rgb = rgb + sky * ((l[..., None] + (rgb - l[..., None]) * skysat) * np.array(skytint, 'f4') - rgb)
        if knee:                                        # the brightest part of the sky keeps its colour instead of burning out
            l = (rgb @ np.array([.2126, .7152, .0722], 'f4'))[..., None]; k = 1 / (1 + l / knee); b = 1 - k; rgb = rgb * (1 - sky) + sky * rgb * k * (1 + b * np.array([.34, -.02, -.42], 'f4'))
        sky = dry
        if land: l = cv2.GaussianBlur(rgb @ np.array([.2126, .7152, .0722], 'f4'), (0, 0), W / 400)[..., None]; rgb = rgb * (1 + (2 ** land - 1) * (1 - sky) * np.exp(-l / .16))   # opens up what lies in the dark, not what is lit
        if haze:                                        # air: far things take the colour of the low sun
            f = (1 - np.exp(-mist * 392 / 900 * haze))[..., None] * (1 - sky); air = np.array([.62, .55, .47], 'f4') * (1 - dusk) + np.array([.15, .115, .13], 'f4') * dusk; rgb = rgb * (1 - f) + air * f
    if glow:
        s = cv2.resize(np.minimum(rgb, 12), (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = sum(cv2.GaussianBlur(np.maximum(s - .9, 0), (0, 0), W / 4 * k * spread) * a for k, a in ((.006, .5), (.02, .3), (.06, .2))); rgb = rgb + glow * cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * 3
    x = np.ascontiguousarray((rgb * 2 ** ev).astype('f4')); (cpu or view(look)).applyRGB(x); x = x.clip(0, 1)
    if sat != 1: l = x @ np.array([.2126, .7152, .0722], 'f4'); x = l[..., None] + (x - l[..., None]) * sat
    if cool: x[..., 2] -= cool * np.maximum(x[..., 2] - np.maximum(x[..., 0], x[..., 1] * .97), 0); x[..., 1] -= cool * .35 * np.maximum(x[..., 1] - x[..., 0], 0) * (x[..., 2] > x[..., 0]); x[..., 1] += cool * .6 * np.maximum(np.minimum(x[..., 0], x[..., 2]) - x[..., 1], 0)   # blues and violets go towards stone grey
    if rosy: r, g, b = x[..., 0], x[..., 1], x[..., 2]; p = rosy * np.maximum(b - g + .55 * np.maximum(r - g, 0), 0) * np.clip((r - g) * 40, 0, 1); x[..., 1] += .38 * p; x[..., 2] -= .62 * p   # pinks go towards sand and apricot
    if grain: x = x + np.random.default_rng(1).normal(0, grain, (H, W, 1)).astype('f4')
    return (x.clip(0, 1) * 255 + .5).astype('uint8')
if __name__ == '__main__':
    src, out = sys.argv[1:3]; o = dict(a.split('=', 1) for a in sys.argv[3:]); F = sorted(glob.glob(src + '/*.exr')) if os.path.isdir(src) else src.split(','); os.makedirs(out, exist_ok=True); cpu = view(o.get('look', 'AgX - Medium High Contrast')); fl = lambda k, d: float(o.get(k, d)); vec = lambda k: [float(v) for v in o.get(k, '1,1,1').split(',')]
    for p in F:
        rgb, z, mist, _ = read(p); i = grade(rgb, z, mist, fl('ev', 0), vec('wb'), fl('haze', 1), fl('glow', .05), fl('dusk', 0), cpu, sat=fl('sat', 1), skysat=fl('skysat', 1), skytint=vec('skytint')); n = f'{out}/{os.path.basename(p)[:-4]}.jpg'
        if int(o.get('w', 0)): i = cv2.resize(i, (int(o['w']), int(i.shape[0] * int(o['w']) / i.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imwrite(n, i[..., ::-1], [1, int(o.get('q', 92))]); print(n, 'mean', i.mean().round(1))
