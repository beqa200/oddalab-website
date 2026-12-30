"""Two tileable 3D noises for the clouds. Usage: cloud_noise.py <out dir>"""
import sys, numpy as np
from scipy.spatial import cKDTree
r = np.random.default_rng(4); out = sys.argv[1]
def worley(n, cells):
    P = r.random((cells ** 3, 3)); g = np.stack(np.meshgrid(*[np.arange(cells)] * 3, indexing='ij'), -1).reshape(-1, 3); P = (g + P) / cells; T = cKDTree(P, boxsize=1.0); x = (np.arange(n) + .5) / n; q = np.stack(np.meshgrid(x, x, x, indexing='ij'), -1).reshape(-1, 3); d = T.query(q, workers=2)[0].reshape(n, n, n); return np.clip(1 - d * cells / 1.05, 0, 1)
def perlin(n, c):
    a = r.normal(size=(c, c, c, 3)); a /= np.linalg.norm(a, axis=-1, keepdims=True); x = np.arange(n) / n * c; i = x.astype(int); f = x - i; w = f ** 3 * (f * (6 * f - 15) + 10); o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = a[np.ix_((i + dx) % c, (i + dy) % c, (i + dz) % c)]; d = g[..., 0] * (f - dx)[:, None, None] + g[..., 1] * (f - dy)[None, :, None] + g[..., 2] * (f - dz)[None, None, :]; o = o + d * (w if dx else 1 - w)[:, None, None] * (w if dy else 1 - w)[None, :, None] * (w if dz else 1 - w)[None, None, :]
    return o
n = 128; p = sum(perlin(n, 4 * 2 ** k) * .55 ** k for k in range(5)); p = (p - p.min()) / (p.max() - p.min()); w = [worley(n, c) for c in (4, 8, 16, 32)]; f0 = w[0] * .625 + w[1] * .25 + w[2] * .125; f1 = w[1] * .625 + w[2] * .25 + w[3] * .125
pw = np.clip((p - (1 - f0) * .0 - 0) * 1.0, 0, 1); pw = f0 + p * (1 - f0) * .75; pw = (pw - pw.min()) / (pw.max() - pw.min())
np.stack([pw, f1, p, w[3]], -1).transpose(2, 1, 0, 3).__mul__(255).astype('u1').tofile(out + '/noise128.bin'); print(pw.mean(), pw.std(), f1.mean(), f1.std())
