"""Paints the leaf of a vine: veins, mottled green, a dry rim. Usage: leafart.py   writes art/vine_d.jpg (colour) and art/vine_h.jpg (relief)
The picture covers x from -0.75 to 0.75 and y from -0.25 to 1.25 of the leaf, whose foot is at 0,0 and whose tip is at 0,1."""
import os, math, numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as G
H = os.path.dirname(os.path.abspath(__file__)); n = 768; x, y = np.meshgrid((np.arange(n) + .5) / n * 1.5 - .75, 1.25 - (np.arange(n) + .5) / n * 1.5); r = np.random.default_rng(5); foot = np.array((0., .10)); dx, dy = x - foot[0], y - foot[1]
def noise(s, k=0): q = np.random.default_rng(k).normal(0, 1, (n, n)); q = G(q, s, mode='wrap'); return q / q.std()
vein = np.zeros((n, n)); fine = np.zeros((n, n))
for a, l in ((0, 1.), (52, .82), (-52, .82), (104, .60), (-104, .60)):
    t = math.radians(a); d = np.array((math.sin(t), math.cos(t))); u = dx * d[0] + dy * d[1]; v = dx * d[1] - dy * d[0]; v = v + .012 * np.sin(u * 9 + a); on = (u > 0) & (u < l); w = .0085 * (1 - u / l * .75) + .0015; vein = np.maximum(vein, np.exp(-(v / w) ** 2) * on)
    # side veins leave it every few millimetres, bent towards the tip; each belongs to the lobe it lies in
    ang = np.abs((np.degrees(np.arctan2(dx, dy)) - a + 180) % 360 - 180); mine = np.clip((30 - ang) / 5, 0, 1); p = (u - np.abs(v) * .95 + .10 * v * v) / .082 + (.5 if a > 0 else 0) + .25 * (v > 0); f = np.abs((p + .5) % 1 - .5) * .082; w2 = .0032 * np.clip(1 - np.abs(v) / .32, .25, 1); fine = np.maximum(fine, np.exp(-(f / w2) ** 2) * (u > .02) * (u < l * 1.05) * mine)
net = np.abs(noise(5, 1)) < .13; net = G(net.astype('f8'), .8) * .5; big, mid, sm = noise(60, 2), noise(18, 3), noise(3, 4); g0, g1, g2 = (np.array(c) / 255. for c in ((58, 84, 30), (104, 132, 48), (158, 170, 84))); k = np.clip(.5 + .22 * big + .13 * mid + .05 * sm, 0, 1)[..., None]; c = g0 * (1 - k) + g1 * k; c = c * (1 - .42 * vein[..., None]) + np.array((186, 196, 118)) / 255. * .42 * vein[..., None] * 1.6; m = (.42 * fine)[..., None]; c = c * (1 - m) + g2 * m; c = c * (1 - .10 * net[..., None])
R = np.hypot(x, y - .36); rim = np.clip((R + .035 * mid - .50) / .14, 0, 1)[..., None] ** 1.5; c = c * (1 - .55 * rim) + np.array((150, 120, 52)) / 255. * .55 * rim; sp = np.clip((noise(7, 9) - 2.5) * 2, 0, 1)[..., None]; c = c * (1 - .6 * sp) + np.array((92, 62, 34)) / 255. * .6 * sp
h = .55 + .10 * mid * .5 - .30 * G(vein, 3) - .20 * G(fine, 1.6) + .22 * np.clip(1 - G(fine, 6) * 3, 0, 1) * .5 - .05 * net + .02 * sm
Image.fromarray((np.clip(c, 0, 1) * 255).astype('u1')).save(H + '/art/vine_d.jpg', quality=90); Image.fromarray((np.clip(h, 0, 1) * 255).astype('u1')).save(H + '/art/vine_h.jpg', quality=92)
