"""Makes the pictures in the home: sixteen landscape photographs in black and white, cut from the skies of Poly Haven (CC0), and four calm abstract paintings,
brush stroke by brush stroke. Usage: art.py <out dir>   needs $ASSETS/hdri with the skies named below (.exr, or the .jpg that Poly Haven calls tonemapped); the pictures are kept in art/, so nobody else has to run it"""
import sys, os, numpy as np, cv2
out = sys.argv[1]; HD = os.environ['ASSETS'] + '/hdri/'; rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f4') / 255
def save(n, a, q=92): cv2.imwrite(f'{out}/{n}.jpg', (np.clip(a, 0, 1)[..., ::-1] * 255 + .5).astype('u1'), [1, q])
def sky(n):
    if os.path.exists(HD + n + '.jpg'): return (cv2.imread(HD + n + '.jpg')[..., ::-1] / np.float32(255)) ** 2.2
    import OpenEXR
    with OpenEXR.File(HD + n + '.exr') as x: ch = x.parts[0].channels; c = list(ch); return np.ascontiguousarray(np.asarray(ch[c[0]].pixels, 'f4')[..., :3] if len(c) == 1 else np.stack([np.asarray(ch[k].pixels, 'f4') for k in 'RGB'], -1))
def photo(n, src, az, el, fov, key=.30, con=1.25, n_=1300, red=(.55, .40, .05)):
    """A view out of the round picture, as a lens sees it, printed on warm paper. az, el: degrees in the picture, from its left edge and over the horizon."""
    i = sky(src); H, W = i.shape[:2]; t = np.tan(np.radians(fov / 2)); x, y = np.meshgrid(np.linspace(-t, t, n_), np.linspace(t, -t, n_)); e = np.radians(el); z_ = np.sin(e) + y * np.cos(e); f = np.cos(e) - y * np.sin(e); u = (np.degrees(np.arctan2(x, f)) + az) % 360 / 360 * W; v = (90 - np.degrees(np.arctan2(z_, np.hypot(x, f)))) / 180 * H
    c = cv2.remap(i, u.astype('f4'), v.astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP); l = np.maximum(c @ np.array(red, 'f4'), 1e-4); l = l * key / np.exp(np.log(l).mean()); l = l / (1 + l * .7) * 1.05; l = np.clip(l, 0, 1) ** (1 / 2.2); l = np.clip((l - .5) * con + .47, .02, .97); l = l * .94 + .03; r = np.random.default_rng(len(n)); l = l + cv2.GaussianBlur(r.normal(0, .05, l.shape).astype('f4'), (0, 0), .9) * .6
    save(n, l[..., None] * np.array((1., .985, .955), 'f4'))
def noise(h, w, f, seed, oct_=5):
    r = np.random.default_rng(seed); s = np.zeros((h, w), 'f4'); a = 1.; k = max(h, w)
    for o in range(oct_): g = r.normal(0, 1, (int(f * h / k) + 3, int(f * w / k) + 3)).astype('f4'); s += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); f *= 2; a *= .5
    return s / s.std()
def painting(n, w, h, ground, shapes, seed):
    """Broad fields of paint on raw canvas. A field: colour, second tone, centre, half axes, turn, how square, how dry the brush was."""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype('f4'); u, v = x / h, y / h; C = np.ones((h, w, 3), 'f4') * rgb(ground); C *= 1 + .03 * noise(h, w, 9, seed)[..., None]; thick = np.zeros((h, w), 'f4')
    for k, (a, b, cx, cy, rx, ry, rot, p, dry) in enumerate(shapes):
        co, si = np.cos(rot), np.sin(rot); wx, wy = .035 * noise(h, w, 4, seed + 10 * k, 4), .035 * noise(h, w, 4, seed + 10 * k + 1, 4); px, py = (u - cx + wx) * co + (v - cy + wy) * si, -(u - cx + wx) * si + (v - cy + wy) * co; d = 1 - (np.abs(px / rx) ** p + np.abs(py / ry) ** p) ** (1 / p)
        # the brush runs along the field: long streaks
        st = cv2.resize(r.normal(0, 1, (h // 5, 24)).astype('f4'), (w, h), interpolation=cv2.INTER_CUBIC); st = cv2.GaussianBlur(st, (0, 0), 1.2); M_ = cv2.getRotationMatrix2D((w / 2, h / 2), -np.degrees(rot), 1.5); st = cv2.warpAffine(st, M_, (w, h), borderMode=cv2.BORDER_REFLECT); st = st / st.std(); fine = noise(h, w, 260, seed + k, 2)
        m = np.clip(d * min(rx, ry) * h / 3.5 + .5 + 1.2 * fine * .3, 0, 1); m = m * np.clip(1.25 - dry * np.clip(st * .6 + .5 * fine + 1.1 - 3.5 * d, 0, 2), 0, 1); t = np.clip(.5 + .22 * st + .35 * noise(h, w, 3, seed + 7 * k + 3, 3), 0, 1)[..., None]; col = rgb(a) * (1 - t) + rgb(b) * t; C = C * (1 - m[..., None]) + col * m[..., None]; thick = thick * (1 - m) + (st * .5 + .3 * fine) * m
    gx = cv2.Sobel(thick.astype('f4'), cv2.CV_32F, 0, 1, ksize=3); C = C * (1 - .035 * np.clip(gx, -2, 2))[..., None]; c_ = .5 + .5 * np.sin(x * 1.9) * np.sin(y * 1.9); save(n, C * (.965 + .05 * c_)[..., None])
if __name__ == '__main__':
    if len(sys.argv) < 3: photo('photo0', 'flamingo_pan_8k', 254, 4, 30, .26, 1.3); photo('photo1', 'kiara_9_dusk_8k', 312, 3, 38, .22, 1.35); photo('photo2', 'kiara_2_sunrise_8k', 128, 6, 44, .30, 1.3); photo('photo3', 'belfast_8k', 130, 9, 46, .30, 1.35); photo('photo4', 'flamingo_pan_8k', 75, 5, 30, .30, 1.3); photo('photo5', 'kiara_1_dawn_8k', 322, 9, 48, .32, 1.35)
    if len(sys.argv) < 3 or sys.argv[2] == 'more':
        for n, a in enumerate([('misty_pines', 118, 7, 46, .36, 1.3), ('lakeside_sunrise', 228, 7, 32, .30, 1.3), ('simons_town_rocks', 290, 3, 36, .24, 1.35), ('snowy_forest_path_01', 138, 7, 44, .36, 1.3), ('spruit_sunrise', 116, 5, 30, .30, 1.35), ('blaubeuren_hillside', 228, 7, 32, .30, 1.35), ('table_mountain_1', 249, 3, 30, .30, 1.35), ('alps_field', 206, 9, 46, .20, 1.3), ('snow_field', 45, 4, 34, .34, 1.45), ('gamrig', 166, 7, 40, .28, 1.3)]): photo(f'photo{n + 6}', *a)
    painting('painting4', 1500, 1255, '#e6dfd2', [('#8d9482', '#a0a795', .36, .62, .26, .30, .1, 2.6, .22), ('#d9c6a8', '#e2d3b9', .82, .46, .34, .30, -.08, 3., .25), ('#a66f4a', '#b6825d', .70, .80, .30, .09, -.04, 3., .35), ('#36332e', '#48443e', .98, .26, .07, .09, .2, 2., .2)], 37)
    painting('painting', 2100, 1272, '#e4dccd', [('#c9b79c', '#d6c8b0', .55, .72, .62, .30, -.06, 3., .25), ('#8a6a4e', '#a07e5e', 1.12, .44, .30, .34, .10, 2.4, .2), ('#3a3631', '#4d4740', .40, .36, .17, .25, -.12, 2.6, .25), ('#b9835c', '#c79670', 1.36, .78, .14, .16, .3, 2., .2), ('#efe9de', '#e6dfd1', .74, .30, .24, .035, -.05, 3., .6)], 4)
    painting('painting2', 1900, 1282, '#e7e1d5', [('#a9ac97', '#b9bba7', .50, .40, .40, .30, .08, 2.6, .22), ('#d3c4aa', '#dfd3bd', 1.02, .66, .44, .24, -.05, 3., .25), ('#5a5f52', '#6c7163', 1.10, .30, .15, .17, .2, 2.2, .2), ('#2f2d29', '#43403a', .34, .78, .25, .045, .04, 3., .5)], 11)
    painting('painting3', 1200, 1342, '#e9e2d6', [('#c8a98a', '#d5bb9e', .46, .34, .26, .22, .05, 2.2, .2), ('#70594a', '#846b59', .50, .70, .28, .16, -.07, 2.8, .25), ('#e0d4bf', '#d8cab3', .30, .52, .16, .06, .1, 3., .4)], 23)
