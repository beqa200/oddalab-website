"""Turns the raw baked light (float arrays written by build_scene.py) into the lm-*.webp files the page loads.

    python3 pack_lightmaps.py <folder with .npy> <output folder> <gain>

The bake is noisy: Cycles in the bpy module has no denoiser. Each map is therefore smoothed here with an edge-avoiding
filter that is guided by where every texel is in the world and which way it faces, so light is only averaged between
texels that lie close together on the same surface. Direct light (lamp pools, shadows) is smoothed over a few centimetres,
bounced light over much more. The result is spread into the empty texels around every island so that smaller mip levels
stay clean, multiplied by the gain and stored as sRGB. lightmaps.json tells the page how to scale it back.
"""
import sys, os, json, math, time
import numpy as np
from PIL import Image

src, out, gain = sys.argv[1], sys.argv[2], float(sys.argv[3])
K = np.array([1, 4, 6, 4, 1], dtype=np.float32) / 16
# smoothing radius in metres for (direct, bounced) light, per map: tight indoors, wider on the facades and the ground
RADIUS = {"apt": (0.07, 0.55), "rooms": (0.22, 1.0), "shell": (0.20, 1.2), "ground": (0.22, 1.6)}


def blur(x):
    x = sum(np.roll(x, d - 2, axis=0) * K[d] for d in range(5))
    return sum(np.roll(x, d - 2, axis=1) * K[d] for d in range(5))


def smooth(img, pos, nor, valid, sigma, iters=5):
    """A-trous wavelet filter with world-space weights: distance, distance from the texel's plane, and facing."""
    cur = img.astype(np.float32)
    for it in range(iters):
        step = 1 << it; acc = np.zeros_like(cur); wsum = np.zeros(cur.shape[:2], np.float32)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                sh = (dy * step, dx * step)
                d = np.roll(pos, sh, axis=(0, 1)) - pos
                w = np.exp(-(d * d).sum(-1) / (2 * sigma * sigma) - np.square((d * nor).sum(-1)) / (2 * 0.03 ** 2))
                w *= np.clip((np.roll(nor, sh, axis=(0, 1)) * nor).sum(-1), 0, 1) ** 8 * np.roll(valid, sh, axis=(0, 1)) * (K[dy + 2] * K[dx + 2])
                acc += np.roll(cur, sh, axis=(0, 1)) * w[..., None]; wsum += w
        cur = np.where((wsum > 1e-6)[..., None], acc / np.maximum(wsum, 1e-6)[..., None], cur)
    return cur


maps = {}
for name in sorted({f.split(".")[0] for f in os.listdir(src) if f.endswith(".direct.npy")}):
    t = time.time(); load = lambda tag: np.load(os.path.join(src, f"{name}.{tag}.npy"))
    direct, indirect, normal, position = load("direct"), load("indirect"), load("normal"), load("position")
    valid = ((direct[..., 3] > 0) & (position[..., 3] > 0)).astype(np.float32)
    nor = normal[..., :3] * 2 - 1; nor /= np.maximum(np.linalg.norm(nor, axis=-1, keepdims=True), 1e-6); pos = position[..., :3]
    rd, ri = RADIUS.get(name, (0.2, 1.0))
    rgb = smooth(np.clip(direct[..., :3], 0, 24), pos, nor, valid, rd, 4) + smooth(np.clip(indirect[..., :3], 0, 8), pos, nor, valid, ri, 6)
    lit = rgb[valid > 0]; w = valid
    print(f"[lightmaps] {name:7s} {rgb.shape[0]} px  covered {w.mean():.0%}  median {np.median(lit):.3f}  p90 {np.percentile(lit, 90):.3f}  p99 {np.percentile(lit, 99):.3f}  p99.9 {np.percentile(lit, 99.9):.3f}  filtered in {time.time() - t:.0f} s", flush=True)
    rgb = rgb * w[..., None]
    for _ in range(12):                                   # spread outwards into the empty texels
        num = np.dstack([blur(rgb[..., c] * w) for c in range(3)]); den = blur(w)
        fill = num / np.maximum(den, 1e-4)[..., None]
        rgb = np.where((w > 0)[..., None], rgb, fill); w = np.maximum(w, (den > 1e-4).astype(np.float32))
    x = np.clip(rgb * gain, 0, 1); srgb = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    fname = f"lm-{name}.webp"
    Image.fromarray((srgb[::-1] * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, fname), quality=90, method=6)
    maps[name] = fname
    print(f"[lightmaps] wrote {fname}  {os.path.getsize(os.path.join(out, fname)) // 1024} kB", flush=True)
json.dump({"intensity": round(math.pi / gain, 4), "vertex": round(1 / gain, 4), "maps": maps}, open(os.path.join(out, "lightmaps.json"), "w"), indent=1)
