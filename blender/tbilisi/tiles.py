"""The floor of the kitchen: cement tiles in the manner of the old entrance halls of the city. An own pattern. Usage: tiles.py <out.jpg>"""
import sys, numpy as np, cv2
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f4') / 255
CRE, MAD, IND, OCH, BLK = map(rgb, ('#d9cbb0', '#8a3f2c', '#3a4152', '#bb8c4c', '#2c2824')); N = 384; r = np.random.default_rng(5)
y, x = np.mgrid[:N, :N] / (N - 1.) * 2 - 1; a, b = np.abs(x), np.abs(y); C = np.ones((N, N, 3), 'f4') * CRE
def lay(k, c): C[k] = c
lay((a + b) > 1.32, IND); lay((a + b) > 1.62, OCH); lay((a + b) > 1.84, BLK)                       # the corners: four of them make a star
d = np.hypot(x, y); t = np.arctan2(y, x); p = .50 + .20 * np.cos(4 * t); lay(d < p + .07, BLK); lay(d < p + .035, MAD); q = .34 + .13 * np.cos(4 * t + np.pi); lay(d < q, CRE); lay(d < .19, OCH); lay(d < .09, BLK)
lay((np.minimum(a, b) < .035) & (np.maximum(a, b) > .76), MAD)
S = []
for j in range(4):
    R = []
    for i in range(4):
        T = C * (1 + r.normal(0, .035)) + r.normal(0, .008, 3); w = cv2.resize(r.random((7, 7)).astype('f4'), (N, N), interpolation=cv2.INTER_CUBIC); T = T * (.93 + .14 * w[..., None]) + r.normal(0, .010, (N, N, 1)); T[a > .988] = (.42, .38, .33); T[b > .988] = (.42, .38, .33); R.append(np.rot90(T, int(r.integers(4))))
    S.append(np.concatenate(R, 1))
A = cv2.GaussianBlur(np.concatenate(S, 0).astype('f4'), (0, 0), .8); cv2.imwrite(sys.argv[1], (A[..., ::-1].clip(0, 1) * 255).astype('u1'), [1, 90])
