"""One clip into the single pictures that the scroll plays (site/src/scene/scene.js).
Usage: clip_frames.py <clip.mp4> <out dir> [last frame] [q large] [q small]"""
import sys, os, json, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
clip, out = sys.argv[1:3]; end = int(sys.argv[3]) if len(sys.argv) > 3 else 0; ql = int(sys.argv[4]) if len(sys.argv) > 4 else 74; qs = int(sys.argv[5]) if len(sys.argv) > 5 else 66
c = cv2.VideoCapture(clip); F = []
while True:
    ok, f = c.read()
    if not ok or (end and len(F) > end): break
    F.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
for k in 'ls': os.makedirs(f'{out}/{k}', exist_ok=True); [os.remove(f'{out}/{k}/{n}') for n in os.listdir(f'{out}/{k}') if n.endswith('.webp')]
def save(i):
    im = Image.fromarray(F[i]); n = f'f{i:03d}.webp'; im.save(f'{out}/l/{n}', quality=ql, method=4); im.resize((1280, round(1280 * im.height / im.width)), Image.LANCZOS).save(f'{out}/s/{n}', quality=qs, method=4)
with ThreadPoolExecutor(4) as p: list(p.map(save, range(len(F))))
Image.fromarray(F[0]).save(f'{out}/first.jpg', quality=84, optimize=True, progressive=True)
# generated clips do not move evenly: every few pictures there is a larger step. `at` is where each picture lies when the steps are evened out
g = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32) for f in F]; d = np.array([np.abs(a - b).mean() for a, b in zip(g, g[1:])]); m = np.array([d[max(0, i - 4):i + 5].mean() for i in range(len(d))])
at = np.concatenate([[0], np.cumsum(np.clip(d / m, .5, 2))]); at = at / at[-1]
# focus: what an upright screen keeps in its middle along the clip, as a share of the width
json.dump({'at': [round(float(v), 5) for v in at], 'frames': len(F), 'size': [F[0].shape[1], F[0].shape[0]], 'focus': [[0, .5], [.45, .5], [.63, .51], [.79, .54], [.9, .605], [.95, .65], [1, .657]]}, open(f'{out}/scene.json', 'w'))
# flow.webp: how every point moves from one picture to the next and back, so that the page can draw any moment in between without a double image.
# One tile per pair, four small grey pictures in it: forward x, y, back x, y; stored as sign * sqrt(share of the largest step), see scene.js
TW, TH, COLS = 160, 90, 10; G = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (960, 540), interpolation=cv2.INTER_AREA) for f in F]; n = len(F) - 1
def flow(i):
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); T = []
    for a, b in ((G[i], G[i + 1]), (G[i + 1], G[i])):
        v = dis.calc(a, b, None); v = np.dstack([cv2.medianBlur(v[..., k].copy(), 5) for k in (0, 1)]); v = cv2.resize(v, (TW, TH), interpolation=cv2.INTER_AREA); T += [v[..., 0] / 960, v[..., 1] / 540]
    return T
with ThreadPoolExecutor(4) as p: FL = list(p.map(flow, range(n)))
atlas = np.full((((n + COLS - 1) // COLS) * TH * 2, COLS * TW * 2), 128, np.uint8); most = []
for i, T in enumerate(FL):
    s = float(np.clip(np.percentile(np.abs(np.array(T)), 99.7), 1e-4, .08)); most.append(round(s, 5)); y, x = i // COLS * TH * 2, i % COLS * TW * 2
    for k, v in enumerate(T): v = np.clip(v, -s, s); e = np.sign(v) * np.sqrt(np.abs(v) / s); atlas[y + k // 2 * TH:y + k // 2 * TH + TH, x + k % 2 * TW:x + k % 2 * TW + TW] = np.clip(np.round(128 + e * 127), 1, 255)
Image.fromarray(atlas).convert('RGB').save(f'{out}/flow.webp', quality=92, method=4); meta = json.load(open(f'{out}/scene.json')); meta['flow'] = {'tile': [TW, TH], 'columns': COLS, 'most': most}; json.dump(meta, open(f'{out}/scene.json', 'w'))
print('flow', atlas.shape, os.path.getsize(f'{out}/flow.webp') // 1000, 'kB, largest step', max(most))
S = lambda k: sum(os.path.getsize(f'{out}/{k}/{n}') for n in os.listdir(f'{out}/{k}')) / 1e6
print(len(F), 'pictures', F[0].shape, f'large {S("l"):.1f} MB, small {S("s"):.1f} MB')
