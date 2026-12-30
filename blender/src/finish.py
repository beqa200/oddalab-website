"""Finishes every rendered keyframe with the light its moment needs. Usage: finish.py <exr dir> <frames.json> <out dir> [ext] [every]"""
import sys, os, json, math, cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import read, grade, view
from concurrent.futures import ThreadPoolExecutor
WARM = (.7, .1)                                                                    # indoors: how far the lamps' yellow is taken back, and the colour
def one(f, src, cpu):
    rgb, z, mist, mir = read(f'{src}/{f["name"]}.exr'); return finish(f, rgb, z, mist, cpu, mir=mir), z, mir
def air(f, rgb, z, cpu, glow=1., mir=None):
    """The land from the air: haze without an end, thicker in the valley."""
    H, W = z.shape; M = np.array(f['rot']); k = math.tan(math.radians(f['fov']) / 2); X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); up = M[2, 0] * X * k + M[2, 1] * Y * k * H / W - M[2, 2]; zz = np.clip(z, 0, 9000); hz = M[2, 3] + up * zz; L = zz * np.sqrt(1 + (X * k) ** 2 + (Y * k * H / W) ** 2)
    low = np.clip(-(hz + M[2, 3]) / 2 / 60 + .9, .35, 1.6); far = min(1, max(0, (np.linalg.norm(M[:3, 3]) - 60) / 200)); mist = L / 392 * (1 + (low - 1) * far)
    return grade(rgb, z, mist.astype('f4'), f['ev'] + .05, f['wb'], haze=.62 - .2 * far, mir=mir, glow=.05, spread=glow, cpu=cpu, skysat=.42, skytint=(1.13, 1, .87), knee=1e3, cool=.65)
def finish(f, rgb, z, mist, cpu, glow=1., mir=None):
    if f.get('air'): return air(f, rgb, z, cpu, glow, mir)
    d = f['dusk']; y = f['pos'][1]; t = min(1, max(0, (y + 13) / 5)); wb = [v ** (1 + WARM[0] * t) for v in f['wb']]
    out = min(1, max(0, (-9.2 - y) / 3)); view_ = math.exp(-((f['u'] - .775) / .045) ** 2) * d          # outside; and the moment of looking out from the terrace
    return grade(rgb, z, mist, f['ev'] + .05 + .12 * t, wb, haze=.62 - .1 * d, glow=.05 + .03 * d - .03 * view_, spread=glow, dusk=d, cpu=cpu, sat=1 - WARM[1] * t, skysat=.42 + .1 * d, skytint=(1.13 - .03 * d, 1 - .02 * d, .87 + .03 * d), knee=1e3 if d < .5 else 1.5 - .7 * view_, cool=.65 + .05 * d, rosy=min(1, 1.1 * d), mir=mir, land=d * out * (.95 + .25 * view_))
if __name__ == '__main__':
    src, fr, out = sys.argv[1:4]; ext = sys.argv[4] if len(sys.argv) > 4 else 'jpg'; os.makedirs(out, exist_ok=True); cpu = view('AgX - High Contrast')
    def go(f):
        if not os.path.exists(f'{src}/{f["name"]}.exr'): return
        i, z, m = one(f, src, cpu); cv2.imwrite(f'{out}/{f["name"]}.{ext}', i[..., ::-1], [1, 95] if ext == 'jpg' else [])
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, json.load(open(fr))))
