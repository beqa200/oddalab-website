"""The evening sky of the film: Poly Haven's flamingo_pan with its trees and lake taken out, so that only the sky is left. Writes evening_8k.exr and evening_2k.exr."""
import os, json, numpy as np, cv2, OpenEXR, urllib.request
A = os.environ.get('ASSETS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets') + '/hdri/'; src = A + 'flamingo_pan_8k.exr'; os.makedirs(A, exist_ok=True)
if not os.path.exists(src):
    rd = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'scene-asset-fetcher/1.0'}), timeout=300).read(); open(src, 'wb').write(rd(json.loads(rd('https://api.polyhaven.com/files/flamingo_pan'))['hdri']['8k']['exr']['url']))
with OpenEXR.File(src) as f: ch = f.parts[0].channels; k = list(ch); i = np.asarray(ch[k[0]].pixels, 'f4')[..., :3] if len(k) == 1 else np.stack([np.asarray(ch[c].pixels, 'f4') for c in 'RGB'], -1)
h, w = i.shape[:2]; s = 4; q = cv2.resize(i, (w // s, h // s), interpolation=cv2.INTER_AREA); H, W = q.shape[:2]; hz = H // 2; l = q @ np.array([.2126, .7152, .0722], 'f4')
y0 = int(H * .36); el = lambda e: int((90 - e) / 180 * H); wrapg = lambda v, k: cv2.GaussianBlur(np.r_[v, v, v][None].astype('f4'), (0, 0), k)[0, W:2 * W]
ref = wrapg(np.median(l[el(26):el(17)], 0), 14)[None]; low = wrapg(np.percentile(l[el(9):el(2)], 82, axis=0), 14)[None]; t = np.clip((np.arange(H) - el(22)) / (el(5) - el(22)), 0, 1)[:, None]; ref = np.minimum(ref * (1 - t) + low * t, 3)
green = q[..., 1] / np.maximum(.5 * (q[..., 0] + q[..., 2]), 1e-4); m = ((l < ref * .72) | ((green > 1.10) & (l < ref * .95))).astype('u1'); m[:y0] = 0; m[hz - 3:] = 1                                     # trees are darker or greener than the sky behind them
m = cv2.dilate(m, np.ones((5, 5), 'u1')); lab = cv2.connectedComponents(m)[1]; m = (lab == lab[hz + 2, 0]).astype('u1'); m = cv2.dilate(m, np.ones((3, 3), 'u1'))      # and they stand on the ground: a cloud does not
def fill(x, keep):
    """Fills the holes from what lies round them, coarse to fine."""
    if min(x.shape[:2]) < 4: return np.where(keep[..., None] > 0, x, (x * keep[..., None]).sum((0, 1)) / max(keep.sum(), 1e-6))
    n = (max(1, x.shape[1] // 2), max(1, x.shape[0] // 2)); k2 = cv2.resize(keep, n, interpolation=cv2.INTER_AREA); x2 = cv2.resize(x * keep[..., None], n, interpolation=cv2.INTER_AREA) / np.maximum(k2, 1e-4)[..., None]; y = fill(x2, (k2 > .02).astype('f4')); y = cv2.resize(y, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR); return x * keep[..., None] + y * (1 - keep[..., None])
top = q[:hz + 40]; keep = 1 - m[:hz + 40].astype('f4'); pad = 400; wrap = lambda a: np.concatenate([a[:, -pad:], a, a[:, :pad]], 1); y = fill(np.log(np.maximum(wrap(top), 1e-4)), wrap(keep)); y = np.exp(y)[:, pad:-pad]
soft = cv2.GaussianBlur(m[:hz + 40].astype('f4'), (0, 0), 1.6); full = np.concatenate([y, np.repeat(y[-1:], H - hz - 40, 0)], 0).astype('f4'); a = np.ones((H, W), 'f4'); a[:hz + 40] = np.maximum(soft, m[:hz + 40]); down = np.clip(1 - (np.arange(H) - hz) / (H * .12), .25, 1)[:, None, None]; full = np.where(np.arange(H)[:, None, None] > hz, full * down, full)
U = cv2.resize(full, (w, h), interpolation=cv2.INTER_CUBIC); B = np.clip(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR), 0, 1)[..., None]; o = (i * (1 - B) + U * B).astype('f4')
def save(p, x): OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': x.astype('f2')}).write(p)
save(A + 'evening_8k.exr', o); save(A + 'evening_2k.exr', cv2.resize(o, (2048, 1024), interpolation=cv2.INTER_AREA)); print('sky ready')
if os.environ.get('SHOW'): cv2.imwrite(os.environ['SHOW'][:-4] + '_m.png', m[int(H * .3):int(H * .53)] * 255); b = cv2.resize(o, (4096, 2048), interpolation=cv2.INTER_AREA)[int(2048 * .30):int(2048 * .53)]; t = (np.clip(1 - np.exp(-b * 1.1), 0, 1) ** (1 / 2.2) * 255).astype('u1')[..., ::-1]; cv2.imwrite(os.environ['SHOW'], np.vstack([t[:, :2048], t[:, 2048:]]))
