"""Where the panoramas of the free walk are taken: so many, and so spread over the floor, that wherever one stands one of them is close by and sees the same things.
Usage: spots.py <floor.json of walkmesh_pack.py> [how far the nearest may be, in metres] [most]     writes spots.json beside this file"""
import sys, os, json, base64, zlib, numpy as np; from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(sys.argv[1])); FAR = float(sys.argv[2]) if len(sys.argv) > 2 else 1.1; MOST = int(sys.argv[3]) if len(sys.argv) > 3 else 60
W, H, G = J['w'], J['h'], J['g']; LO = np.array((J['x'], J['y'])); bits = lambda s: np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(s)), 'u1').reshape(H, -1), axis=1)[:, :W].T.astype(bool); free, wall = bits(J['free']), bits(J['wall'])
room = nd.distance_transform_edt(free) * G; k = 4; C = np.argwhere(free); C = C[(C[:, 0] % k == 0) & (C[:, 1] % k == 0)]; P = LO + (C + .5) * G; ok = np.flatnonzero(room[C[:, 0], C[:, 1]] > .10); print(len(P), 'spots of the floor,', len(ok), 'where a camera can stand')
def cost(p, Q):
    """From p to each of Q: how far, and a good deal more where a wall is between them."""
    d = np.linalg.norm(Q - p, axis=1); n = 60; t = np.linspace(0, 1, n)[:, None]; i = ((p + (Q[None] - p) * t[..., None] - LO) / G).astype(int); i[..., 0] = i[..., 0].clip(0, W - 1); i[..., 1] = i[..., 1].clip(0, H - 1); return d + 1.6 * (wall[i[..., 0], i[..., 1]].any(0))
D = np.stack([cost(P[i], P) for i in ok]); S = [int(np.argmin(D.sum(1)))]; lost = []
while len(S) < MOST:
    b = D[S].min(0); b[lost] = 0; w = int(b.argmax())
    if b[w] <= FAR: break
    near = np.flatnonzero(D[:, w] < .75 * FAR); near = near if len(near) else np.array([int(D[:, w].argmin())]); n = int(near[(np.minimum(D[near], b) ** 2).sum(1).argmin()]); lost.append(w) if n in S else S.append(n)      # a corner that no camera gets nearer to
for _ in range(12):                                         # each moves to the middle of what it serves
    who = D[S].argmin(0); T = [int(np.flatnonzero((D[:, who == j] ** 2).sum(1) == (D[:, who == j] ** 2).sum(1).min())[0]) if (who == j).any() else S[j] for j in range(len(S))]
    if T == S: break
    S = T
b = D[S].min(0); X = P[ok[S]]; order = np.lexsort((X[:, 0].round(0), X[:, 1].round(0))); X = X[order]; print(len(X), 'places; the nearest is', round(float(b.mean()), 2), 'm away on average, at most', round(float(b.max()), 2))
json.dump({f'p{i:02d}': [round(float(x), 3), round(float(y), 3)] for i, (x, y) in enumerate(X)}, open(HERE + '/spots.json', 'w'), separators=(',', ':'))
import cv2; im = np.where(free, 210, 40).astype('u1'); im[wall] = 110; im = cv2.cvtColor(np.flipud(im.T).copy(), cv2.COLOR_GRAY2BGR); im = cv2.resize(im, None, fx=2, fy=2, interpolation=0)
for i, (x, y) in enumerate(X): c = (int((x - LO[0]) / G * 2), int((H - (y - LO[1]) / G) * 2)); cv2.circle(im, c, 5, (30, 60, 200), -1); cv2.putText(im, str(i), (c[0] + 6, c[1] - 4), 0, .42, (0, 0, 160), 1)
cv2.imwrite(os.path.dirname(os.path.abspath(sys.argv[1])) + '/spots.png', im)
