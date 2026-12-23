"""Tileable textures made here: travertine, limewash, water ripples, linen, boucle. Usage: python textures.py <out dir>"""
import sys, numpy as np, cv2
out = sys.argv[1]; N = 2048; rng = np.random.default_rng(7)
fy = np.fft.fftfreq(N)[:, None] * N; fx = np.fft.rfftfreq(N)[None] * N

def noise(sx, sy, p=1.0, seed=0, lo=0.0):
    """Tileable noise. sx, sy: cut-off in cycles per tile along x and y."""
    w = np.fft.rfft2(np.random.default_rng(seed).standard_normal((N, N)))
    r = np.sqrt((fx / sx) ** 2 + (fy / sy) ** 2)
    s = np.exp(-r ** 2) * (1 / (r + .08) ** p) * (np.sqrt(fx ** 2 + fy ** 2) > lo)
    a = np.fft.irfft2(w * s, (N, N)); a -= a.mean(); return a / a.std()

def warp(a, dx, dy):
    y, x = np.mgrid[0:N, 0:N].astype('f4')
    return cv2.remap(np.tile(a.astype('f4'), (1, 1)), (x + dx.astype('f4')) % N, (y + dy.astype('f4')) % N, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

def ramp(t, stops):
    t = t.clip(0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [int(s[1][i:i + 2], 16) / 255 for s in stops]) for i in (0, 2, 4)], -1)

def normal(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5

def save(name, a, q=95):
    a = (a.clip(0, 1) * 255 + .5).astype('uint8')
    if a.ndim == 3: a = a[..., ::-1]
    cv2.imwrite(f'{out}/{name}.jpg', a, [1, q])

def travertine(name, stops, seed, pits=1.0, fine_=1.0):
    big = noise(3, 5, 1.2, seed); wob = noise(4, 3, 1.4, seed + 1)
    bands = warp(noise(1.6, 46, .7, seed + 2), 0 * big, wob * 10); fine = warp(noise(10, 260, .4, seed + 3), 0 * big, wob * 10)
    t = .54 + .125 * bands + .10 * big + .045 * fine
    col = ramp(t, stops)
    p = warp(noise(46 * fine_, 150 * fine_, .3, seed + 4), 0 * big, wob * 10) + .55 * bands + .35 * noise(6, 8, 1, seed + 5)
    pit = np.clip((p - 2.05 - .3 * (fine_ > 1)) * 3.0, 0, 1) * pits; q = np.clip((noise(190, 330, .1, seed + 6) + .4 * bands - 2.35) * 3, 0, 1) * pits
    pit = np.maximum(pit, q * .8); pit = cv2.GaussianBlur(pit, (0, 0), .8)
    col = col * (1 - pit[..., None] * np.array([.34, .42, .50])) * (1 + .012 * noise(700, 700, 0, seed + 7)[..., None])
    save(name + '_d', col); save(name + '_n', normal(-pit * 1.0 + .02 * fine, 1.7)); save(name + '_r', .46 + .05 * big * .5 + .35 * pit)

travertine('travertine', [(0, 'a98f6d'), (.28, 'c6ae8a'), (.5, 'd8c5a4'), (.72, 'e4d6bb'), (1, 'efe6d3')], 11)
travertine('travertine_fine', [(0, 'b7a184'), (.28, 'cdb999'), (.5, 'dccbae'), (.72, 'e7dac3'), (1, 'f0e8d8')], 83, .55, 1.9)
travertine('silver_travertine', [(0, '6d6155'), (.3, '8f8172'), (.52, 'aa9c8a'), (.75, 'c3b7a4'), (1, 'd9cfbd')], 31, .8)

big, mid = noise(4, 4, 1.6, 51), noise(22, 22, 1.0, 52); br = warp(noise(60, 60, .6, 53), big * 40, mid * 30); fine = noise(520, 520, .1, 54)
t = .5 + .11 * big + .07 * mid + .05 * br
save('limewash_d', ramp(t, [(0, 'cdbfa9'), (.5, 'ddd2bf'), (1, 'ebe3d5')])); save('limewash_n', normal(.25 * br + .10 * fine, .35)); save('limewash_r', .82 + .04 * br)

rip = noise(16, 16, .7, 61, 2) + .35 * noise(60, 60, .8, 62, 8); save('ripple_n', normal(cv2.GaussianBlur(rip, (0, 0), 3), 1.4))

# boucle: rounded loops on a jittered grid; linen: a plain weave with slubs
y, x = np.mgrid[0:N, 0:N].astype('f4'); h = np.zeros((N, N), 'f4'); g = 90; c = N / g
for l in range(3):
    jx, jy = rng.random((g, g)), rng.random((g, g)); rr = .55 + .35 * rng.random((g, g))
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            iy, ix = ((y / c).astype(int) + oy) % g, ((x / c).astype(int) + ox) % g
            cy, cx = (y / c).astype(int) + oy + jy[iy, ix], (x / c).astype(int) + ox + jx[iy, ix]
            d = np.hypot(y / c - cy, x / c - cx) / rr[iy, ix]; h = np.maximum(h, np.sqrt(np.clip(1 - d ** 2, 0, 1)) * (.7 + .3 * jy[iy, ix]))
h = h + .12 * noise(400, 400, .2, 71); save('boucle_h', h / h.max()); save('boucle_n', normal(cv2.GaussianBlur(h, (0, 0), 1.2), 2.6)); save('boucle_d', np.repeat((.72 + .28 * h)[..., None], 3, -1)); save('boucle_r', .95 + 0 * h)
k = 2 * np.pi * 128 / N; sl, sl2 = noise(5, 300, .3, 72), noise(300, 5, .3, 73)
w = np.maximum(np.abs(np.sin(k * x)) * (np.sin(k * y) * np.sin(k * x) > 0) + 0, np.abs(np.sin(k * y)) * (np.sin(k * y) * np.sin(k * x) <= 0)) * (1 + .16 * sl + .16 * sl2)
save('linen_h', w / w.max()); save('linen_n', normal(cv2.GaussianBlur(w.astype('f4'), (0, 0), 1), 1.2)); save('linen_d', np.repeat((.80 + .10 * w + .035 * sl + .035 * sl2)[..., None], 3, -1)); save('linen_r', .9 + 0 * w)

# a painting for the living room: a doorway in seven lines over warm earth
S = 1200; yy, xx = np.mgrid[0:int(S * 1.25), 0:S].astype('f4') / S; tn = cv2.resize(br.astype('f4'), (S, int(S * 1.25))) * .035; bg = np.array([226, 214, 194], 'f4') / 255; im = np.ones((*xx.shape, 3), 'f4') * bg
def lay(mask, c, k=.94):
    global im; m = np.clip(mask * 160 + tn * 6, 0, 1)[..., None] * k; im = im * (1 - m) + np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], 'f4') / 255 * m
wob_ = cv2.resize(big.astype('f4'), (S, int(S * 1.25))) * .006
lay(np.minimum(yy - .80 - wob_, 2), '8a5638'); lay(.23 - np.hypot(xx - .66, yy - .42) + wob_, 'b5784f'); arch = lambda cx, w, top: np.minimum(w - np.abs(xx - cx), np.where(yy < top + w, w - np.hypot(xx - cx, yy - top - w), 1)) + wob_
lay(arch(.36, .23, .34), '55573d')
for i in range(7): a = arch(.36, .20 - i * .022, .38 + i * .03); lay(.0022 - np.abs(a - .001), 'e6d8bd', .8)
im = im * (1 + tn[..., None] * .8); cv2.imwrite(out + '/art1.jpg', (im[..., ::-1].clip(0, 1) * 255).astype('uint8'), [1, 94])

S = 1200; H_ = int(S * .72); yy, xx = np.mgrid[0:H_, 0:S].astype('f4') / S; tn = cv2.resize(br.astype('f4'), (S, H_)) * .035; wob_ = cv2.resize(big.astype('f4'), (S, H_)) * .006; im = np.ones((*xx.shape, 3), 'f4') * np.array([221, 207, 184], 'f4') / 255
lay(yy - .47 - .05 * np.sin(xx * 5 + 1) - wob_, '6f5a45'); lay(yy - .56 - .04 * np.sin(xx * 4 + 2.6) + wob_, '3f4532'); lay(.115 - np.hypot(xx - .70, yy - .27) + wob_, 'c08a58')
im = im * (1 + tn[..., None] * .8); cv2.imwrite(out + '/art2.jpg', (im[..., ::-1].clip(0, 1) * 255).astype('uint8'), [1, 94])
