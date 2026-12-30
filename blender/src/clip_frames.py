"""One clip into the single pictures that the scroll plays (site/src/scene/scene.js).
Usage: clip_frames.py <dir with 000.png ... from enlarge.py> <out dir> <still it starts from> <still it ends on> [q large] [q small] [q phone]
The clip was generated between two stills, and the stills are crisper than the clip. They are laid exactly over its first and last picture and
added in front and behind, so that the scene stands perfectly sharp where the visitor rests."""
import sys, os, json, glob, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
src, out, a0, a1 = sys.argv[1:5]; ql, qs, qp = (int(v) for v in (sys.argv[5:8] if len(sys.argv) > 7 else (76, 74, 76)))
REST = (.03, .05)                                                               # how much of the scroll the change between still and clip takes, front and end
L, SM, P = (2560, 1440), (1600, 900), (900, 1440)                               # large, small, and an upright cut for phones that follows `focus`
rgb = lambda f: cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); names = sorted(glob.glob(f'{src}/[0-9]*.png')); grey = lambda f, w, h: cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (w, h), interpolation=cv2.INTER_AREA)
with ThreadPoolExecutor(4) as p: F = list(p.map(lambda n: cv2.resize(rgb(n), L, interpolation=cv2.INTER_AREA), names))

def lay(still, f):                                                              # still over picture f: place, then the colours of f
    k = cv2.resize(rgb(still), L, interpolation=cv2.INTER_LANCZOS4); s = (960, 540); a, b = grey(f, *s), grey(k, *s); _, M = cv2.findTransformECC(a.astype('f4'), b.astype('f4'), np.eye(3, dtype='f4'), cv2.MOTION_HOMOGRAPHY, (3, 200, 1e-6), None, 5)
    z = np.diag([L[0] / 960, L[1] / 540, 1]); M = z @ M @ np.linalg.inv(z); how = cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP; k = cv2.warpPerspective(k, M, L, flags=how, borderMode=cv2.BORDER_REPLICATE)
    v = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(a, grey(k, *s), None); v = cv2.resize(cv2.GaussianBlur(v, (0, 0), 6), L) * (L[0] / 960); y, x = np.mgrid[0:L[1], 0:L[0]].astype('f4'); k = cv2.remap(k, x + v[..., 0], y + v[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    d = cv2.resize(cv2.GaussianBlur(cv2.resize(f, s, interpolation=cv2.INTER_AREA).astype('f4') - cv2.resize(k, s, interpolation=cv2.INTER_AREA).astype('f4'), (0, 0), 14), L); return np.clip(k + d + .5, 0, 255).astype('u1')
F = [lay(a0, F[0])] + F + [lay(a1, F[-1])]; n = len(F)

# generated clips do not move evenly: every few pictures there is a larger step. `at` is where each picture lies when the steps are evened out
g = [grey(f, 320, 180).astype(np.float32) for f in F[1:-1]]; d = np.array([np.abs(a - b).mean() for a, b in zip(g, g[1:])]); m = np.array([d[max(0, i - 4):i + 5].mean() for i in range(len(d))])
at = np.concatenate([[0], np.cumsum(np.clip(d / m, .5, 2))]); at = np.concatenate([[0], REST[0] + at / at[-1] * (1 - sum(REST)), [1]])
# focus: what an upright screen keeps in its middle along the clip, as a share of the width
focus = np.array([[0, .5], [.45, .5], [.63, .51], [.79, .54], [.9, .605], [.95, .65], [1, .657]]); focus[:, 0] = REST[0] + focus[:, 0] * (1 - sum(REST)); pw = P[0] / L[0]
crop = [round(float(np.clip(np.interp(v, focus[:, 0], focus[:, 1]) - pw / 2, 0, 1 - pw)) * L[0]) for v in at]

for k in 'lsp': os.makedirs(f'{out}/{k}', exist_ok=True); [os.remove(f'{out}/{k}/{x}') for x in os.listdir(f'{out}/{k}') if x.endswith('.webp')]
def save(i):
    im = Image.fromarray(F[i]); x = f'f{i:03d}.webp'; still = 6 if i in (0, n - 1) else 0; im.save(f'{out}/l/{x}', quality=ql + still, method=4); im.resize(SM, Image.LANCZOS).save(f'{out}/s/{x}', quality=qs + still, method=4); im.crop((crop[i], 0, crop[i] + P[0], P[1])).save(f'{out}/p/{x}', quality=qp + still, method=4)
with ThreadPoolExecutor(4) as p: list(p.map(save, range(n)))
im = Image.fromarray(F[0]); im.resize((1920, 1080), Image.LANCZOS).save(f'{out}/first.jpg', quality=82, optimize=True, progressive=True); im.crop((crop[0], 0, crop[0] + P[0], P[1])).save(f'{out}/first-phone.jpg', quality=78, optimize=True, progressive=True)

# flow.webp: how every point moves from one picture to the next and back, so that the page can draw any moment in between without a double image.
# One tile per pair, four small grey pictures in it: forward x, y, back x, y; stored as sign * sqrt(share of the largest step), see scene.js
TW, TH, COLS = 160, 90, 10; G = [grey(f, 960, 540) for f in F]
def flow(i):
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); T = []
    for a, b in ((G[i], G[i + 1]), (G[i + 1], G[i])):
        v = dis.calc(a, b, None); v = np.dstack([cv2.medianBlur(v[..., k].copy(), 5) for k in (0, 1)]); v = cv2.resize(v, (TW, TH), interpolation=cv2.INTER_AREA); T += [v[..., 0] / 960, v[..., 1] / 540]
    return T
with ThreadPoolExecutor(4) as p: FL = list(p.map(flow, range(n - 1)))
atlas = np.full((((n - 1 + COLS - 1) // COLS) * TH * 2, COLS * TW * 2), 128, np.uint8); most = []
for i, T in enumerate(FL):
    s = float(np.clip(np.percentile(np.abs(np.array(T)), 99.7), 1e-4, .08)); most.append(round(s, 5)); y, x = i // COLS * TH * 2, i % COLS * TW * 2
    for k, v in enumerate(T): v = np.clip(v, -s, s); e = np.sign(v) * np.sqrt(np.abs(v) / s); atlas[y + k // 2 * TH:y + k // 2 * TH + TH, x + k % 2 * TW:x + k % 2 * TW + TW] = np.clip(np.round(128 + e * 127), 1, 255)
Image.fromarray(atlas).convert('RGB').save(f'{out}/flow.webp', quality=92, method=4)
json.dump({'at': [round(float(v), 5) for v in at], 'frames': n, 'size': L, 'focus': [[round(float(a), 4), float(b)] for a, b in focus], 'crop': {'width': pw, 'at': [round(c / L[0], 5) for c in crop]}, 'flow': {'tile': [TW, TH], 'columns': COLS, 'most': most}}, open(f'{out}/scene.json', 'w'))
S = lambda k: sum(os.path.getsize(f'{out}/{k}/{x}') for x in os.listdir(f'{out}/{k}')) / 1e6; kb = lambda x: os.path.getsize(f'{out}/{x}') // 1000
print(n, 'pictures', f'large {S("l"):.1f} MB, small {S("s"):.1f} MB, phone {S("p"):.1f} MB', 'flow', kb('flow.webp'), 'kB, first', kb('first.jpg'), 'and', kb('first-phone.jpg'), 'kB, largest step', max(most))
