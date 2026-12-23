"""Joins the halves of the rooms, finishes them and packs them for the page. Usage: rooms.py <exr dir> <pano.json> <out dir> [q=..]"""
import sys, os, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import read, view
import finish
from PIL import Image
if __name__ == '__main__':
    src, fr, out = sys.argv[1:4]; q = int(dict(a.split('=') for a in sys.argv[4:]).get('q', 50)); cpu = view('AgX - High Contrast'); os.makedirs(out, exist_ok=True); F = {f['name']: f for f in json.load(open(fr))}
    for n in sorted({k[:-2] for k in F}):
        if not all(os.path.exists(f'{src}/{n}.{s}.exr') for s in 'ab'): continue
        A, B = [read(f'{src}/{n}.{s}.exr') for s in 'ab']; f = F[n + '.a']; h, w = A[0].shape[:2]; o = 2 * w - 2 * h; k = np.linspace(0, 1, o, dtype='f4')   # the overlap
        def join(a, b): r = k if a.ndim == 2 else k[:, None]; return np.concatenate([a[:, :-o], a[:, -o:] * (1 - r) + b[:, :o] * r, b[:, o:]], 1)
        rgb, z, mist, mir = [None if a is None else join(np.minimum(a, 9e4), np.minimum(b, 9e4)) for a, b in zip(A, B)]; i = finish.finish(f, rgb, z, mist, cpu, glow=.2, mir=mir); Image.fromarray(i).save(f'{out}/{n}.avif', quality=q, speed=5); print(n, i.shape, os.path.getsize(f'{out}/{n}.avif') // 1000, 'kB', flush=True)
