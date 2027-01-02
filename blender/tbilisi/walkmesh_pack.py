"""Makes the home small enough for the page: fewer triangles, without those that nobody can see who walks there, and the floor one can stand on.
Usage: walkmesh_pack.py <home.npz> <out dir> [error in mm] [name]     writes <name>.mesh (packed with meshoptimizer) and floor.json"""
import sys, json, math, base64, zlib, numpy as np, meshoptimizer as mo, trimesh
from scipy import ndimage as nd
F, EYE, BODY = 28.82, 1.60, .25                            # the floor; the eye over it; half the width of a person
src, out = sys.argv[1:3]; err = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else .0025; name = sys.argv[4] if len(sys.argv) > 4 else 'home'
z = np.load(src, allow_pickle=True); P, T = z['P'].astype('f4'), z['T']; LO, HI = np.array((-24.75, -2.15)), np.array((-3.90, 11.20)); G = .04
def spread(t, step):
    """Points all over the triangles, one for every step x step of their surface."""
    a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]; A = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; n = np.maximum(1, np.ceil(A / step ** 2)).astype(int); i = np.repeat(np.arange(len(t)), n); r = np.random.default_rng(1); u, v = r.random(len(i)), r.random(len(i)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; return a[i] + (b - a)[i] * u[:, None] + (c - a)[i] * v[:, None], i
# ---------- where one can stand ----------
shape = np.ceil((HI - LO) / G).astype(int); q = P[T]; zlo, zhi = q[..., 2].min(1), q[..., 2].max(1); body = T[(zhi > F + .07) & (zlo < F + 1.80)]; s, _ = spread(body, .025); s = s[(s[:, 2] > F + .07) & (s[:, 2] < F + 1.80)]; ij = np.floor((s[:, :2] - LO) / G).astype(int); ok = np.all((ij >= 0) & (ij < shape), 1); ij = ij[ok]; busy = np.zeros(shape, int); np.add.at(busy, (ij[:, 0], ij[:, 1]), 1); busy = busy > 0
fl = T[(zlo > F - .06) & (zhi < F + .07)]; s, _ = spread(fl, .02); ij = np.floor((s[:, :2] - LO) / G).astype(int); ok = np.all((ij >= 0) & (ij < shape), 1); ij = ij[ok]; floor = np.zeros(shape, bool); floor[ij[:, 0], ij[:, 1]] = True; floor = nd.binary_closing(floor, iterations=3)
h = T[(zhi > F + 1.50) & (zlo < F + 1.66)]; s, _ = spread(h, .025); s = s[(s[:, 2] > F + 1.50) & (s[:, 2] < F + 1.66)]; ij = np.floor((s[:, :2] - LO) / G).astype(int); ok = np.all((ij >= 0) & (ij < shape), 1); ij = ij[ok]; wall = np.zeros(shape, bool); wall[ij[:, 0], ij[:, 1]] = True      # what stands in the way of the eye
far = nd.distance_transform_edt(~busy & floor) * G; lab, n = nd.label(far > BODY); at = tuple(np.floor((np.array((-19.35, 4.35)) - LO) / G).astype(int)); free = lab == lab[at]; print('floor to walk on', round(free.sum() * G * G, 1), 'm2')
def floors():
    bits = lambda a: base64.b64encode(zlib.compress(np.packbits(a.T, axis=1).tobytes(), 9)).decode(); json.dump(dict(x=float(LO[0]), y=float(LO[1]), g=G, w=int(shape[0]), h=int(shape[1]), free=bits(free), wall=bits(wall)), open(f'{out}/floor.json', 'w'))      # the floor as rows of bits, and what stands in the way of the eye
    import cv2; cv2.imwrite(f'{out}/floor.png', np.flipud((free.T * 200 + (busy.T & ~free.T) * 60 + (wall.T & ~free.T) * 60).astype('u1')))
floors()
if name == '-': sys.exit()                                 # only the floor
# ---------- fewer triangles ----------
def fewer(T, **k): dst = np.zeros(T.size, 'u4'); k = mo.simplify(dst, T.astype('u4').ravel(), P, target_index_count=3000, target_error=err, options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE); return dst[:k].reshape(-1, 3).astype('i8')
# the balls of the lamps become true balls: where they are goes to the page, which shows each of them as some panorama saw it. flag: which ball a point belongs to, from 1 on. Of a curtain one sees through, which comes last and is laid over everything else, it says which way the cloth faces there: 256 to 1279 for -90 to 90 degrees from the south
K = z['K'] if 'K' in z else np.zeros(len(T), 'u1'); BALLS, balls = [], []; L = T[K == 1]
if len(L):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; w, L_ = np.unique(np.round(P[L].reshape(-1, 3), 4), axis=0, return_inverse=True); L_ = L_.reshape(-1, 3); _, c = connected_components(coo_matrix((np.ones(len(L_) * 2), (np.r_[L_[:, 0], L_[:, 1]], np.r_[L_[:, 1], L_[:, 2]])), (len(w),) * 2), directed=False)
    for i in range(c.max() + 1):
        q = w[c == i].astype('f8'); s = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]; r = math.sqrt(max(s[3] + s[:3] @ s[:3], 0)); off = np.abs(np.linalg.norm(q - s[:3], axis=1) - r).max()
        if len(q) > 30 and off < .004 and .03 < r < .4: BALLS.append([*map(float, s[:3]), r])
        else: print('not a ball', len(q), q.mean(0).round(2), round(off, 4)); balls.append(i)
    odd = np.isin(c[L_[:, 0]], balls)
rest = np.r_[T[K == 0], L[odd] if len(L) else L]; S = fewer(rest); sheer = fewer(T[K == 2]) if (K == 2).any() else S[:0]; flag = np.zeros(len(P), 'u2'); t = T[K == 2]; c = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]).astype('f8'); c *= np.where(c[:, 1:2] < 0, -1, 1); q = np.zeros((len(P), 3)); [np.add.at(q, t[:, i], c) for i in range(3)]; flag[t.ravel()] = np.round((np.arctan2(q[:, 0], np.maximum(q[:, 1], 1e-9)) / np.pi + .5).clip(0, 1) * 1023 + 256)[t.ravel()]
for j, (x, y, h_, r) in enumerate(BALLS): b = trimesh.creation.icosphere(3, r); S = np.r_[S, b.faces + len(P)]; P = np.r_[P, (b.vertices + (x, y, h_)).astype('f4')]; flag = np.r_[flag, np.full(len(b.vertices), j + 1, 'u2')]
print('simpler', len(T), '->', len(S), 'balls', len(BALLS), [[round(v, 2) for v in b] for b in BALLS])
# ---------- only what can be seen from somewhere ----------
m = trimesh.Trimesh(P, S, process=False); from trimesh.ray.ray_pyembree import RayMeshIntersector; R = RayMeshIntersector(m); g = np.argwhere(free); step = max(1, int(round(.32 / G))); g = g[(g[:, 0] % step == 0) & (g[:, 1] % step == 0)]; E = np.c_[LO + (g + .5) * G, np.full(len(g), F + EYE)]; print('eyes', len(E)); seen = np.zeros(len(S), bool); W, H = 900, 380; r = np.random.default_rng(2)
for e in E:
    lon = (np.arange(W) + r.random()) / W * 2 * np.pi; sl = (np.arange(H) + r.random()) / H * 2 - 1; lat = np.arcsin(sl * .97); d = np.stack([np.outer(np.sin(lon), np.cos(lat)).ravel(), np.outer(np.cos(lon), np.cos(lat)).ravel(), np.repeat(np.sin(lat)[None], W, 0).ravel()], 1); i = R.intersects_first(np.repeat(e[None], len(d), 0), d); seen[i[i >= 0]] = True
v = np.zeros(len(P), bool); v[S[seen].ravel()] = True; keep = seen | (v[S].sum(1) >= 2); S = S[keep]; print('seen', seen.sum(), 'kept', len(S), 'and of thin cloth', len(sheer)); n0 = len(S); S = np.r_[S, sheer]
# ---------- packed ----------
u, S = np.unique(S, return_inverse=True); Q = P[u]; S = S.reshape(-1, 3).astype('u4'); lo = Q.min(0); size = float((Q.max(0) - lo).max()); I = np.zeros(S.size, 'u4')
for a, b in ((0, n0 * 3), (n0 * 3, S.size)): i = np.zeros(b - a, 'u4'); b > a and mo.optimize_vertex_cache(i, S.ravel()[a:b].copy(), vertex_count=len(Q)); I[a:b] = i
re = np.zeros(len(Q), 'u4'); k = mo.optimize_vertex_fetch_remap(re, I, vertex_count=len(Q)); J = re[I]; V = np.zeros((len(Q), 4), 'u2'); V[re, :3] = np.round((Q - lo) / size * 65535).astype('u2'); V[re, 3] = flag[u]
ib, vb = mo.encode_index_buffer(J, index_count=len(J), vertex_count=len(V)), mo.encode_vertex_buffer(V, vertex_count=len(V), vertex_size=8); ib, vb = bytes(ib), bytes(vb); h = json.dumps(dict(v=len(V), i=len(J), thin=int(S.size - n0 * 3), lo=[round(float(x), 5) for x in lo], size=size, vb=len(vb), ib=len(ib), balls=[[round(v, 4) for v in b] for b in BALLS])).encode(); h += b' ' * (-len(h) % 4)
open(f'{out}/{name}.mesh', 'wb').write(len(h).to_bytes(4, 'little') + h + vb + ib); print('points', len(V), 'triangles', len(J) // 3, 'file', (len(vb) + len(ib)) // 1000, 'kB')
