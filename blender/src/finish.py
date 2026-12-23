"""Finishes every rendered keyframe with the light its moment needs. Usage: finish.py <exr dir> <frames.json> <out dir> [ext] [every]"""
import sys, os, json, math, cv2, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import read, grade, view
from concurrent.futures import ThreadPoolExecutor
WARM = (.7, .1)                                                                    # indoors: how far the lamps' yellow is taken back, and the colour
def one(f, src, cpu):
    rgb, z, mist, mir = read(f'{src}/{f["name"]}.exr'); return finish(f, rgb, z, mist, cpu, mir=mir), z, mir
def finish(f, rgb, z, mist, cpu, glow=1., mir=None):
    d = f['dusk']; y = f['pos'][1]; t = min(1, max(0, (y + 13) / 5)); wb = [v ** (1 + WARM[0] * t) for v in f['wb']]
    out = min(1, max(0, (-9.2 - y) / 3)); view_ = math.exp(-((f['u'] - .775) / .045) ** 2) * d          # outside; and the moment of looking out from the terrace
    return grade(rgb, z, mist, f['ev'] + .05 + .12 * t, wb, haze=.62 - .1 * d, glow=.05 + .03 * d - .03 * view_, spread=glow, dusk=d, cpu=cpu, sat=1 - WARM[1] * t, skysat=.42 + .1 * d, skytint=(1.13 - .03 * d, 1 - .02 * d, .87 + .03 * d), knee=1e3 if d < .5 else 1.5 - .7 * view_, cool=.65 + .05 * d, rosy=min(1, 1.1 * d), mir=mir, land=d * out * (.95 + .25 * view_))
if __name__ == '__main__':
    src, fr, out = sys.argv[1:4]; ext = sys.argv[4] if len(sys.argv) > 4 else 'jpg'; os.makedirs(out, exist_ok=True); cpu = view('AgX - High Contrast')
    def go(f):
        if not os.path.exists(f'{src}/{f["name"]}.exr'): return
        i, z, m = one(f, src, cpu); cv2.imwrite(f'{out}/{f["name"]}.{ext}', i[..., ::-1], [1, 95] if ext == 'jpg' else [])
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, json.load(open(fr))))
