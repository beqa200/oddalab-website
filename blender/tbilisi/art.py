"""Makes the pictures in the home: a woven rug and a cushion in the manner of a Georgian kilim (an own pattern, knot by knot), and,
from renders of the city itself, a small oil painting and four old photographs. Usage: art.py <out dir> <view0> <view1> <view2> <view3>   or   art.py <out dir> more <view0> ... <view3>"""
import sys, os, numpy as np, cv2
out, src = sys.argv[1], sys.argv[2:]; rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f4') / 255
MAD, DEEP, IND, CRE, OCH, OLI, BRO = map(rgb, ('#8c2a20', '#5a1a19', '#232c44', '#d8c6a2', '#b67d33', '#4d5740', '#6b4430'))
def save(n, a, q=93): cv2.imwrite(f'{out}/{n}.jpg', (np.clip(a, 0, 1)[..., ::-1] * 255).astype('u1'), [1, q])
def weave(I, P, k, seed=0):
    """Knots to threads: each knot a little lighter or darker, whole rows dyed in slightly different baths."""
    r = np.random.default_rng(seed); C = P[I] * (1 + r.normal(0, .06, I.shape)[..., None]); bath = np.interp(np.arange(I.shape[0]), np.linspace(0, I.shape[0], 28), r.normal(0, .075, 28)); C = C * (1 + bath[:, None, None]); C = np.repeat(np.repeat(C, k, 0), k, 1); y, x = np.mgrid[:C.shape[0], :C.shape[1]]; th = .80 + .20 * np.abs(np.sin(np.pi * (x + k / 2 * ((y // k) % 2)) / k)) ** .6; th *= .86 + .14 * np.abs(np.sin(np.pi * y / (k / 2))) ** .6; return C * th[..., None]
def rug(W=172, L=252):
    P = np.array([MAD, DEEP, IND, CRE, OCH, OLI, BRO]); y, x = np.mgrid[:L, :W]; X, Y = np.abs(x - (W - 1) / 2).astype(int), y; e = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, L - 1 - y)); I = np.zeros((L, W), int)
    # three stepped medallions with hooks
    for c in (56, 126, 196):
        d = (X // 3) * 3 * .80 + (np.abs(Y - c + .5) // 3) * 3; run = np.where(np.abs(Y - c) * .8 > X, X, Y) ; hook = ((run // 3) % 4 < 2)
        for hi, col in ((40, 3), (37, 2), (31, 4), (28, 1), (21, 3), (18, 2), (11, 0), (7, 3), (3, 2)): I[d < hi] = col
        k = (d >= 40) & (d < 46) & hook; I[k] = 3; k = (d >= 43) & (d < 49) & ((run // 3 + 1) % 4 < 1); I[k] = 3
        k = (d >= 31) & (d < 34) & hook; I[k] = 3; k = (d >= 21) & (d < 25) & hook; I[k] = 4; k = (d >= 11) & (d < 14) & hook; I[k] = 4
    # small stars and combs in the free corners
    for cx, cy, c1, c2 in ((50, 91, 2, 3), (50, 161, 5, 3), (50, 24, 5, 3), (50, 228, 2, 3), (34, 22, 4, 1), (34, 230, 4, 1)):
        d = np.abs(X - cx) + np.abs(Y - cy); q = np.maximum(np.abs(X - cx), np.abs(Y - cy)); f = (e > 24) & (I == 0) | (I == 1) & (e > 24) & (d < 0); I[f & (d < 11)] = c1; I[f & (d < 7)] = c2; I[f & (d < 3)] = c1; I[f & (q < 11) & (q > 8) & ((X - cx + Y - cy) % 4 < 2) & (d < 16)] = c2
    # border: teeth, a wide band of diamonds, a running wave
    b = lambda lo, hi: (e >= lo) & (e < hi); s = np.where(np.minimum(x, W - 1 - x) < np.minimum(y, L - 1 - y), y - L // 2, x - W // 2) + 1000
    I[b(0, 23)] = 2; I[b(0, 2)] = 1; t = np.abs(s % 8 - 4); I[b(2, 6)] = 1; I[b(2, 6) & (t > e - 2)] = 3; m = np.abs(s % 24 - 12); v = np.abs(e - 13.5); d = (m // 2) * 2 + (v // 1) * 1.6; n = (s // 24) % 3; I[b(8, 20)] = 3
    for q, tab in ((11.5, (0, 2, 5)), (7.5, (4, 3, 4)), (4, (1, 0, 2))): k = b(8, 20) & (d < q); I[k] = np.array(tab)[n[k]]
    I[b(6, 8)] = 4; I[b(20, 21)] = 1; w = (s % 8 < 4); I[b(21, 24)] = 3; I[b(21, 24) & ((w & (e < 23)) | (~w & (e > 22)))] = 1; I[b(24, 25)] = 1
    save('rug', weave(I, P, 14, 1), 92)
def cushion(W=66):
    P = np.array([MAD, DEEP, IND, CRE, OCH, OLI, BRO]); y, x = np.mgrid[:W, :W]; X, Y = np.abs(x - W / 2 + .5), np.abs(y - W / 2 + .5); I = np.full((W, W), 3); d = (X // 2) * 2 + (Y // 2) * 2
    for hi, c in ((58, 0), (52, 3), (48, 2), (40, 4), (36, 3), (30, 0), (20, 3), (16, 2), (8, 4), (4, 1)): I[d < hi] = c
    I[(d >= 30) & (d < 34) & ((X // 2) % 4 < 2)] = 0; I[(d >= 20) & (d < 24) & ((X // 2) % 4 < 2)] = 3; e = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, W - 1 - y)); I[e < 2] = 1; save('cushion', weave(I, P, 14, 2))
def paint(a, w, seed=3):
    """Oil on canvas: strokes laid along the shapes, from a broad brush to a fine one."""
    r = np.random.default_rng(seed); h = int(a.shape[0] * w / a.shape[1]); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC); hsv = cv2.cvtColor(a.astype('f4'), cv2.COLOR_RGB2HSV); hsv[..., 1] = np.clip(hsv[..., 1] * 1.45 + .03, 0, 1); hsv[..., 2] = np.clip((hsv[..., 2] - .5) * 1.18 + .52, 0, 1); a = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB); C = np.ones_like(a) * rgb('#9a7a5a'); H = np.zeros((h, w), 'f4')
    for b, dens, op in ((46, 1.6, .92), (24, 1.8, .92), (12, 1.6, .94), (6, 1.1, .95)):
        s = cv2.GaussianBlur(a, (0, 0), b * .32); g = cv2.GaussianBlur(cv2.cvtColor(s.astype('f4'), cv2.COLOR_RGB2GRAY), (0, 0), b * .5); gx, gy = cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1); err = np.abs(s - C).mean(-1); n = int(dens * w * h / (b * b * 1.6)); X, Y = r.integers(0, w, n), r.integers(0, h, n)
        for x, y in zip(X, Y):
            if b < 40 and err[y, x] < .035: continue
            an = np.arctan2(gx[y, x], -gy[y, x]) + r.normal(0, .25) if np.hypot(gx[y, x], gy[y, x]) > .004 else r.normal(.2, .3); l = b * r.uniform(1.0, 2.4); c = np.clip(s[y, x] * (1 + r.normal(0, .05)) + r.normal(0, .018, 3), 0, 1); dx, dy = np.cos(an) * l / 2, np.sin(an) * l / 2; x0, x1, y0, y1 = [int(v) for v in (max(0, x - l), min(w, x + l + 1), max(0, y - l), min(h, y + l + 1))]
            m = np.zeros((y1 - y0, x1 - x0), 'f4'); cv2.line(m, (int(x - dx - x0), int(y - dy - y0)), (int(x + dx - x0), int(y + dy - y0)), 1., max(1, int(b * .55)), cv2.LINE_AA); yy, xx = np.mgrid[y0:y1, x0:x1]; br = .5 + .5 * np.sin((-(xx - x) * np.sin(an) + (yy - y) * np.cos(an)) * 2.4 + r.uniform(0, 6)); k = m * op * (.82 + .18 * br); C[y0:y1, x0:x1] = C[y0:y1, x0:x1] * (1 - k[..., None]) + c * k[..., None]; H[y0:y1, x0:x1] = H[y0:y1, x0:x1] * (1 - m) + br * m * (b ** .3)
    n = cv2.Sobel(cv2.GaussianBlur(H, (0, 0), .8), 5, 1, 1) if False else cv2.GaussianBlur(H, (0, 0), .8); lit = np.clip((n - np.roll(np.roll(n, 2, 0), 2, 1)) * .10, -.12, .14); return C * (1 + lit[..., None])
def old(a, seed):
    r = np.random.default_rng(seed); g = a.mean(-1); lo, hi = np.percentile(g, (1, 99)); g = np.clip((g - lo) / (hi - lo), 0, 1); g = g * g * (3 - 2 * g) * .5 + g * .5; h, w = g.shape; y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; g = g * (1 - .32 * (x * x + y * y) / 2) + cv2.GaussianBlur(r.normal(0, .10, g.shape), (0, 0), 1.0); g = np.clip(g * .84 + .09, 0, 1); return rgb('#2a1c12') * (1 - g[..., None]) + rgb('#efe0c2') * g[..., None]
def crayon(n, lines, fills=(), seed=0, W=900, H=640):
    """A child's drawing. lines: (colour, width, points); fills: (colour, points), scribbled from side to side. Points go from 0 to 1, y down."""
    r = np.random.default_rng(seed); C = np.ones((H, W, 3), 'f4') * rgb('#f1e9d6'); g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype('f4'), (0, 0), 1.3); g = g / g.std()
    def lay(col, m, k): t = np.clip(.62 + .42 * g, 0, 1) * m * k; C[:] = C * (1 - t[..., None]) + rgb(col) * t[..., None]
    def stroke(P, w):
        P = np.array(P, 'f8') * (W, H); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, t[-1], max(8, int(t[-1] / 9))); Q = np.stack([np.interp(q, t, P[:, i]) for i in (0, 1)], 1); Q += cv2.GaussianBlur(r.normal(0, 9, Q.shape), (1, 9), 2.2); m = np.zeros((H, W), 'f4'); cv2.polylines(m, [np.round(Q * 8).astype('i4')], False, 1., round(w * 1.7), cv2.LINE_AA, 3); return m
    for col, P in fills:
        m = np.zeros((H, W), 'f4'); cv2.fillPoly(m, [np.round(np.array(P) * (W, H)).astype('i4')], 1.); y, x = np.mgrid[:H, :W]; a = r.uniform(.5, .9); s = np.sin((x * np.cos(a) + y * np.sin(a)) / 3.6 + 2.2 * np.sin((x * np.sin(a) - y * np.cos(a)) / 70)); lay(col, cv2.GaussianBlur(m, (0, 0), 2) * np.clip(s * .9 + .55, 0, 1), .85)
    for col, w, P in lines: lay(col, stroke(P, w), .95)
    save(n, C)
if src and src[0] == 'drawings':                         # what hangs in the child's room
    ring = lambda x, y, a, b, n=26, t0=0, t1=6.5: [(x + a * np.cos(t), y + b * np.sin(t)) for t in np.linspace(t0, t1, n)]; R, O, G, B, K, Y = '#b23a2a', '#d08a2e', '#5f7a3c', '#3a4a78', '#3a322c', '#e0b030'
    crayon('draw0', [(K, 7, [(.28, .82), (.28, .36), (.62, .36), (.62, .82), (.28, .82)]), (R, 9, [(.24, .37), (.45, .14), (.66, .37), (.24, .37)]), (K, 6, [(.41, .82), (.41, .62), (.50, .62), (.50, .82)]), (B, 6, [(.33, .44), (.40, .44), (.40, .54), (.33, .54), (.33, .44)]), (B, 6, [(.51, .44), (.58, .44), (.58, .54), (.51, .54), (.51, .44)]), (Y, 8, ring(.84, .18, .055, .078))] + [(Y, 6, [(.84 + .075 * np.cos(t), .18 + .105 * np.sin(t)), (.84 + .11 * np.cos(t), .18 + .155 * np.sin(t))]) for t in np.linspace(0, 5.6, 9)] + [(G, 9, [(.02, .84), (.3, .83), (.62, .85), (.98, .83)]), (K, 7, [(.80, .83), (.80, .60)]), (G, 10, ring(.80, .50, .075, .12))], [(R, [(.24, .37), (.45, .14), (.66, .37)]), (G, [(.0, .85), (1, .85), (1, .98), (.0, .98)]), (O, [(.28, .36), (.62, .36), (.62, .82), (.28, .82)])], 1)
    crayon('draw1', [(G, 9, [(.46, .98), (.50, .70), (.49, .46)])] + [(K, 3, [(.49, .36), (.49 + .22 * np.cos(t), .36 + .29 * np.sin(t))]) for t in np.linspace(0, 6.1, 26)] + [(O, 6, ring(.49 + .22 * np.cos(t), .36 + .29 * np.sin(t), .016, .022, 9)) for t in np.linspace(0, 6.1, 26)] + [(B, 5, ring(x, y, .015, .02, 9)) for x, y in ((.80, .2), (.88, .36), (.90, .12), (.78, .42))] + [(G, 8, [(.02, .93), (.5, .95), (.98, .92)])], [(Y, ring(.49, .36, .06, .08)), (G, [(0, .94), (1, .94), (1, 1), (0, 1)])], 2)
    man = lambda x, y, s, c: [(K, 6, ring(x, y - .30 * s, .045 * s, .065 * s)), (c, 9, [(x, y - .23 * s), (x, y)]), (c, 7, [(x - .09 * s, y - .12 * s), (x, y - .18 * s), (x + .09 * s, y - .12 * s)]), (K, 7, [(x - .05 * s, y + .18 * s), (x, y), (x + .05 * s, y + .18 * s)])]
    crayon('draw2', man(.24, .62, 1.25, B) + man(.46, .64, 1.15, R) + man(.66, .74, .72, O) + [(O, 8, ring(.87, .74, .06, .055)), (O, 6, [(.81, .78), (.81, .86)]), (O, 6, [(.92, .78), (.92, .86)]), (O, 6, [(.82, .70), (.79, .62), (.84, .69)]), (G, 9, [(.02, .87), (.5, .88), (.98, .86)]), (Y, 8, ring(.12, .14, .05, .07))], [(G, [(0, .88), (1, .88), (1, 1), (0, 1)])], 3); sys.exit()
if src and src[0] == 'more':                             # for the walls that only someone who walks through by himself sees: two paintings and two photographs, from four pictures of the film
    V = [cv2.imread(p)[..., ::-1].astype('f4') / 255 for p in src[1:]]; cut = lambda a, x0, x1, y0, y1: a[int(y0 * a.shape[0]):int(y1 * a.shape[0]), int(x0 * a.shape[1]):int(x1 * a.shape[1])]
    save('painting2', paint(cut(V[0], .12, .88, .14, .98) ** .66, 1700, 5)); save('painting3', paint(cut(V[1], .30, .78, .02, .98), 1300, 6)); [save(f'photo{i}', old(cv2.resize(cut(V[i - 2], *c), None, fx=.8, fy=.8, interpolation=cv2.INTER_AREA), i)) for i, c in ((4, (.25, .75, .1, .9)), (5, (.2, .8, .15, .85)))]; sys.exit()
I = [cv2.imread(p)[..., ::-1].astype('f4') / 255 for p in src]; rug(); cushion()
if I: a = I[0]; h, w = a.shape[:2]; u = int(w * .66); save('painting', paint(a[int(h * .52) - int(u * .33):int(h * .52) + int(u * .28), :u], 1700)); [save(f'photo{i}', old(cv2.resize(b, None, fx=1.3, fy=1.3, interpolation=cv2.INTER_CUBIC), i)) for i, b in enumerate((I[1], I[3], I[2], I[1][:, 100:460]))]
