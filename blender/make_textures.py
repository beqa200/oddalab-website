"""Tiling material textures for the OddaLab hero scene, generated so the project needs no texture library.

    python3 make_textures.py        (needs numpy and Pillow; writes into ./tex)

Every tile repeats without a seam: the noise is built in frequency space, which is periodic by construction.
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7); random.seed(7)


def noise(n, beta, stretch=(1.0, 1.0)):
    """Periodic fractal noise in 0..1. beta: higher = smoother. stretch: >1 lengthens features along that axis."""
    fy = np.fft.fftfreq(n)[:, None] * stretch[0]; fx = np.fft.rfftfreq(n)[None, :] * stretch[1]
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1
    spec = (rng.normal(size=f.shape) + 1j * rng.normal(size=f.shape)) / f ** beta; spec[0, 0] = 0
    a = np.fft.irfft2(spec, s=(n, n)); a -= a.min(); return a / a.max()


def save(name, a, q=88):
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), quality=q, optimize=True)


N = 512
# 1. stone / plaster: near white, tinted per material. Soft clouding plus a fine grain.
g = 0.86 + 0.10 * (noise(N, 2.3) - 0.5) + 0.07 * (noise(N, 0.9) - 0.5)
save("stone.jpg", np.dstack([g, g * 0.995, g * 0.985]))

# 2. wood: eight boards across the tile, grain running along U, butt joints at random places
rows = 8; h = N // rows; wood = np.zeros((N, N, 3))
grain = noise(N, 1.6, (1.0, 14.0)); fine = noise(N, 0.7, (1.0, 6.0))
for r in range(rows):
    tone = rng.uniform(0.88, 1.0); warm = rng.uniform(0.0, 0.04)
    seg = np.roll(grain[r * h:(r + 1) * h], rng.integers(0, N), axis=1) * 0.22 + fine[r * h:(r + 1) * h] * 0.10
    v = tone * (0.72 + seg)
    joints = sorted(rng.choice(N, 2, replace=False))
    board = np.dstack([v * (1 + warm), v, v * (1 - warm * 1.5)])
    for j in joints:      # each side of a joint is a different board: shift the tone a little
        board[:, j:] *= rng.uniform(0.96, 1.03)
        board[:, j:j + 2] *= 0.55
    board[:2] *= 0.6
    wood[r * h:(r + 1) * h] = board
save("wood.jpg", wood / wood.mean() * 0.80)

# 3. paving: 1.2 x 0.6 m slabs in a running bond (the tile is 2.4 m square), fine joints
pv = np.zeros((N, N)); rh, pw = N // 4, N // 2
for r in range(4):
    off = (pw // 2) * (r % 2)
    for c in range(2):
        x0 = (c * pw + off) % N; t = rng.uniform(0.84, 0.98)
        for x in range(pw): pv[r * rh:(r + 1) * rh, (x0 + x) % N] = t
        for d in range(2): pv[r * rh:(r + 1) * rh, (x0 + d) % N] = 0.5
    pv[r * rh:r * rh + 2] = 0.5
pv = pv * (0.9 + 0.2 * (noise(N, 1.2) - 0.5)) + 0.06 * (noise(N, 2.4) - 0.5)
save("paving.jpg", np.dstack([pv, pv, pv * 0.99]))

# 4. lawn
a, b, c = noise(N, 2.2), noise(N, 0.8), noise(N, 0.4, (3.0, 1.0))
lum = 0.55 + 0.35 * (a - 0.5) + 0.35 * (b - 0.5) + 0.25 * (c - 0.5)
save("grass.jpg", np.dstack([lum * 0.36, lum * 0.56, lum * 0.20]))


# 5. leaves: an opaque foliage tile, and an alpha sheet of four leaf clusters for the planting cards
def leaf(d, x, y, L, ang, col, W=None):
    W = W or L * 0.42; pts = []
    for k in range(13):
        t = k / 12; w = math.sin(math.pi * t) ** 0.8 * W / 2
        pts.append((t * L, w))
    pts += [(px, -py) for px, py in reversed(pts)]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts], fill=col)


def green(light=1.0):
    h = random.random(); k = random.uniform(0.55, 1.0) * light
    return (int((40 + 55 * h) * k), int((92 + 70 * h) * k), int((34 + 30 * h) * k), 255)


S = 4                                                        # draw large, scale down for clean edges
hedge = Image.new("RGBA", (N * S, N * S), (22, 46, 22, 255)); d = ImageDraw.Draw(hedge)
for i in range(2600):
    x, y, L, ang = random.uniform(0, N * S), random.uniform(0, N * S), random.uniform(34, 64) * S / 2, random.uniform(0, 6.283)
    col = green(0.45 + 0.55 * i / 2600)                      # darker leaves first: depth
    for ox in (-N * S, 0, N * S):
        for oy in (-N * S, 0, N * S): leaf(d, x + ox, y + oy, L, ang, col)
hedge.resize((N, N), Image.LANCZOS).convert("RGB").save(os.path.join(OUT, "hedge.jpg"), quality=86, optimize=True)

C = N // 2 * S; sheet = Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))
def cell(i): return ((i % 2) * C, (i // 2) * C)
for i, kind in enumerate(("clump", "clump", "trail", "bloom")):
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx = cy = C / 2
    if kind == "clump":
        for k in range(150 if i == 0 else 95):
            r = C * 0.34 * random.random() ** 0.7; a = random.uniform(0, 6.283)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            leaf(d, x, y, random.uniform(0.09, 0.15) * C, random.uniform(0, 6.283), green(0.5 + 0.5 * k / 150))
    elif kind == "trail":                                    # strands hanging from the top edge of the card
        for sx in range(9):
            x = C * (0.14 + 0.09 * sx) + random.uniform(-8, 8) * S; y = C * 0.06; n = random.randint(9, 15)
            for k in range(n):
                y += C * 0.058; x += random.uniform(-5, 5) * S
                for side in (-1, 1): leaf(d, x, y, random.uniform(0.06, 0.09) * C, math.pi / 2 + side * random.uniform(0.5, 1.1), green(0.6 + 0.4 * random.random()))
    else:                                                    # lavender: green base, violet spikes
        for k in range(60):
            x = cx + random.uniform(-0.3, 0.3) * C; leaf(d, x, C * 0.92, random.uniform(0.25, 0.5) * C, -math.pi / 2 + random.uniform(-0.5, 0.5), green(0.7), W=C * 0.02)
        for k in range(26):
            x = cx + random.uniform(-0.32, 0.32) * C; top = random.uniform(0.12, 0.4) * C; lean = random.uniform(-0.25, 0.25)
            for j in range(9):
                t = j / 8; v = random.uniform(0.75, 1.0)
                d.ellipse([x + lean * t * 60 * S - 5 * S, top + t * 0.2 * C - 5 * S, x + lean * t * 60 * S + 5 * S, top + t * 0.2 * C + 5 * S], fill=(int(150 * v), int(120 * v), int(235 * v), 255))
    sheet.paste(im, cell(i))
sheet = sheet.resize((N, N), Image.LANCZOS)
arr = np.asarray(sheet).astype(np.float32) / 255; al = arr[..., 3:4]
# colour under transparent pixels: spread the leaf colour outwards so mip levels do not pick up a dark fringe
rgb = arr[..., :3] * al; w = al.copy()
for _ in range(24):
    blur = lambda z: np.asarray(Image.fromarray((np.clip(z, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    rb = np.dstack([blur(rgb[..., k]) for k in range(3)]); wb = blur(w[..., 0])[..., None]
    fill = rb / np.maximum(wb, 1e-3); m = (w < 0.5)
    rgb = np.where(m, fill * np.minimum(wb * 4, 1), rgb); w = np.where(m, np.minimum(wb * 4, 1), w)
out = np.dstack([np.where(al > 0.5, arr[..., :3], rgb / np.maximum(w, 1e-3)), (al[..., 0] > 0.45).astype(np.float32)])
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "leaves.png"), optimize=True)

# 6. the view from the balcony: dusk sky, a far ridge, two layers of city with lit windows
W_, H_ = 2048, 512; yy = np.linspace(0, 1, H_)[:, None]; hz = 0.70                       # horizon at 70 % from the top
stops = [(0.0, (0.008, 0.016, 0.07)), (0.38, (0.03, 0.05, 0.17)), (0.56, (0.13, 0.11, 0.27)), (0.645, (0.50, 0.25, 0.24)), (hz, (1.0, 0.56, 0.27)), (1.0, (1.0, 0.56, 0.27))]
sky = np.zeros((H_, W_, 3))
for k in range(3): sky[..., k] = np.interp(yy[:, 0], [s[0] for s in stops], [s[1][k] for s in stops])[:, None]
sky += 0.05 * (np.tile(noise(512, 2.6), (1, 4))[:H_, :W_, None] - 0.5) * np.clip(1 - np.abs(yy - 0.55) * 3, 0, 1)[..., None]
img = Image.fromarray((np.clip(sky, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
ridge = noise(2048, 2.4)[0]
for x in range(W_): d.line([(x, H_ * hz - 4 - 26 * ridge[x]), (x, H_)], fill=(58, 44, 74))
for depth, (col, lit) in enumerate([((34, 34, 62), 0.10), ((16, 19, 38), 0.16)]):
    x = -20
    while x < W_:
        w = random.randint(18, 46); hgt = random.randint(10, 44) * (1 + depth * 0.5) * (1.7 if random.random() < 0.1 else 1)
        top = H_ * hz + 22 * depth - hgt
        d.rectangle([x, top, x + w, H_], fill=col)
        for wy in range(int(top) + 4, int(H_ * hz) + 30 * depth + 40, 6):
            for wx in range(x + 3, x + w - 3, 5):
                if random.random() < lit: d.rectangle([wx, wy, wx + 1, wy + 2], fill=random.choice([(255, 196, 120), (255, 214, 160), (190, 220, 255)]))
        x += w + random.randint(-6, 24)
img = img.filter(ImageFilter.GaussianBlur(2.2))
haze = np.asarray(img).astype(np.float32) / 255; band = np.clip(1 - np.abs(yy - (hz + 0.02)) * 5, 0, 1)[..., None] * 0.35     # air between here and there
img = Image.fromarray((np.clip(haze * (1 - band) + np.array([0.80, 0.52, 0.42]) * band, 0, 1) * 255).astype(np.uint8))
img.save(os.path.join(OUT, "skyline.jpg"), quality=86, optimize=True)
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(os.path.join(OUT, f)))
