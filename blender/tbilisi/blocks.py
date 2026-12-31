"""The houses of the complex: facing brick, deep balconies with timber posts and iron rails, glazed timber rooms after the old
shushabandi, lattice screens, brick patterns after woven rugs, arcades with shops. A storey is a string of letters, one for
each bay of a side:  W window  N two narrow windows  B balcony  L balcony with a lattice screen  S glazed timber room  R rug of bricks"""
from base import *
DEP = 1.75                                                # how far a balcony stands out

class Side:
    """One side of a house: s runs along it, d stands out of it, z is up."""
    def __init__(s, m, k, X, Y): s.m = m; s.k = k; s.o, s.t = np.array((((-X, -Y), (1, 0)), ((X, -Y), (0, 1)), ((X, Y), (-1, 0)), ((-X, Y), (0, -1)))[k], 'f8'); s.n = np.array((s.t[1], -s.t[0])); s.L = 2 * (Y if k % 2 else X)
    def p(s, a, d, z): q = s.o + s.t * a + s.n * d; return (q[0], q[1], z)
    def cut(s, a, b): return (np.maximum(a, .004), np.minimum(b, s.L - .004)) if s.L else (a, b)   # the ends of two walls must not lie in one plane
    def b(s, a, b, d0, d1, z0, z1, mat): a, b = s.cut(a, b); s.m.bx(s.p(a, d0, z0), s.p(b, d1, z1), mat)
    def many(s, A, mat):
        """rows of a b d0 d1 z0 z1"""
        A = np.asarray(A, 'f8').reshape(-1, 6); lo = s.o + s.t * A[:, :1] + s.n * A[:, 2:3]; hi = s.o + s.t * A[:, 1:2] + s.n * A[:, 3:4]; s.m.bxs(np.c_[lo, A[:, 4], hi, A[:, 5]], mat)
    def seg(s, p, q, w, d0, d1, mat):
        """A straight bar in the plane of the side, from (s, z) to (s, z)."""
        p, q = np.array(p, 'f8'), np.array(q, 'f8'); t = q - p; t /= np.linalg.norm(t); n = np.array((-t[1], t[0])) * w / 2; C = [p + n, p - n, q - n, q + n]; L = np.linalg.norm(q - p); V = [s.p(c[0], d, c[1]) for d in (d0, d1) for c in C]
        s.m.add(V, [(4, 5, 6, 7), (3, 2, 1, 0), (0, 4, 7, 3), (5, 1, 2, 6), (4, 0, 1, 5), (7, 6, 2, 3)], [((0, 0), (w, 0), (w, L), (0, L))] * 4 + [((0, 0), (w, 0), (w, w), (0, w))] * 2, mat)
    def pane(s, a, b, d, z0, z1, mat, u0=0.): s.m.add([s.p(a, d, z0), s.p(b, d, z0), s.p(b, d, z1), s.p(a, d, z1)], [(0, 1, 2, 3)], [((u0 + a, z0), (u0 + b, z0), (u0 + b, z1), (u0 + a, z1))], mat)
    def curve(s, P, w, d0, d1, mat):
        """A curved bar in the plane of the side: P rows of (s, z), w wide."""
        P = np.asarray(P, 'f8'); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2; A_, B_ = P + n, P - n; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        R = np.array([[s.p(*q) for q in ((a[0], d1, a[1]), (b[0], d1, b[1]), (b[0], d0, b[1]), (a[0], d0, a[1]))] for a, b in zip(A_, B_)]); v = np.array([0, w, w + d1 - d0, 2 * w + d1 - d0, 2 * (w + d1 - d0)]); s.m.grid(R, np.array([[(l, x) for x in v] for l in L]), mat, False, closed_v=True)

def window(f, M, a, b, z0, z1, g=-.22, glass=None, fr='dark', split=(.62,), rail=0., sill=True, u0=0.):
    """A window set back in its opening."""
    F = M[fr]; f.pane(a, b, g, z0, z1, glass, u0); w = .06; f.many([(a, a + w, g - .05, g + .04, z0, z1), (b - w, b, g - .05, g + .04, z0, z1), (a, b, g - .05, g + .04, z0, z0 + w), (a, b, g - .05, g + .04, z1 - w, z1)] + [(a + (b - a) * q - .035, a + (b - a) * q + .035, g - .04, g + .03, z0, z1) for q in split], F)
    if sill: f.b(a - .03, b + .03, g, .05, z0 - .06, z0, M['slab'])
    if rail: f.many([(a, b, -.03, .0, z0 + rail - .03, z0 + rail)] + [(x, x + .012, -.022, -.010, z0 + .06, z0 + rail) for x in np.arange(a + .06, b, .105)] + [(a, b, -.03, 0, z0 + .05, z0 + .07)], M['rail'])
def rail(f, M, a, b, d, z0=.0, h=1.08, ends=(True, True), depth=DEP):
    """An iron rail: thin bars, and under the hand rail a band of small crosses, as on the old balconies."""
    F = M['rail']; f.b(a, b, d - .035, d + .03, z0 + h - .035, z0 + h, M['timber']); f.many([(a, b, d - .012, d + .012, z0 + q, z0 + q + .016) for q in (.07, h - .20)] + [(x, x + .012, d - .006, d + .006, z0 + .07, z0 + h - .19) for x in np.arange(a + .05, b, .105)], F); st = .155
    for x in np.arange(a + .04, b - st * .6, st): f.seg((x, z0 + h - .185), (x + st, z0 + h - .035), .011, d - .005, d + .005, F); f.seg((x + st, z0 + h - .185), (x, z0 + h - .035), .011, d - .005, d + .005, F)
    for on, x in zip(ends, (a, b)):
        if not on: continue
        q = x if x == a else x - .012; f.b(q - .02, q + .03, 0, d, z0 + h - .035, z0 + h, M['timber']); f.many([(q, q + .012, y, y + .012, z0 + .07, z0 + h - .035) for y in np.arange(.06, d, .105)] + [(q - .004, q + .016, 0, d, z0 + z, z0 + z + .016) for z in (.07, h - .20)], F)
def lattice(f, M, a, b, d, z0, z1, mat='timber', step=.17):
    """A sliding screen: a frame filled with a diagonal net of laths."""
    F = M[mat]; w = .055; f.many([(a, a + w, d - .03, d + .03, z0, z1), (b - w, b, d - .03, d + .03, z0, z1), (a, b, d - .03, d + .03, z0, z0 + w), (a, b, d - .03, d + .03, z1 - w, z1), (a, b, d - .025, d + .025, (z0 + z1) / 2 - .025, (z0 + z1) / 2 + .025)], F); W_, H_ = b - a, z1 - z0
    for sg, dd in ((1, (-.012, .0)), (-1, (.0, .012))):
        for c in np.arange(-H_, W_, step):
            x0, x1 = max(0, c), min(W_, c + H_)
            if x1 - x0 < .03: continue
            p, q = (x0, x0 - c), (x1, x1 - c); p, q = ((a + p[0], z0 + p[1]), (a + q[0], z0 + q[1])) if sg > 0 else ((b - p[0], z0 + p[1]), (b - q[0], z0 + q[1])); f.seg(p, q, .017, d + dd[0], d + dd[1], F)
def timber(f, M, a, b, h, first, last, dep=DEP):
    """Posts and curved brackets that make a flat arch between them, and a band of fretwork over it."""
    F = M['timber']; d = dep - .10; top = h - .22; f.b(a, b, d - .07, d + .07, top - .13, top, F); f.b(a, b, d - .02, d + .02, top - .40, top - .365, F)
    for x, on in ((a + .06, first), (b - .06, last)):
        if on: f.b(x - .055, x + .055, d - .055, d + .055, 0, top, F); f.b(x - .075, x + .075, d - .075, d + .075, 1.02, 1.12, F); f.b(x - .075, x + .075, d - .075, d + .075, top - .46, top - .40, F)
    for x, sg, on in ((a + .06, 1, first), (b - .06, -1, last)):
        r = .62; t = np.linspace(0, np.pi / 2, 9); f.curve(np.stack([x + sg * (.05 + r * (1 - np.cos(t))), top - .40 - r * (1 - np.sin(t))], 1)[:: sg], .05, d - .025, d + .025, F)
    for x in np.arange(a + .10, b - .12, .235): f.seg((x, top - .37), (x + .117, top - .14), .02, d - .010, d + .010, F); f.seg((x + .117, top - .14), (x + .235, top - .37), .02, d - .010, d + .010, F)
def rug(f, a, b, z0, z1, mat, seed=0, big=True, out=.035):
    """A pattern of bricks that stand out of the wall: diamonds inside diamonds, a border of teeth, as on a woven rug."""
    na = int(round((b - a) / (BR / 2))); nz = int(round((z1 - z0) / CO)); I, J = np.meshgrid(np.arange(na), np.arange(nz), indexing='ij'); c = (na - 1) / 2; P = 23 if big else 15; y = np.abs((J + (P if seed % 2 else 0)) % (2 * P) - P + .5); q = np.abs(I - c) * 1.7 + y; on = ((q % 8) < 2.0) & (q < P + 7) & ((I + J) % 2 == 0)
    tooth = (np.minimum(I, na - 1 - I) < 2 + (J // 2) % 2) & ((I + J) % 2 == 0) if na > 16 else np.zeros_like(on); on = (on | tooth) & (J > 0) & (J < nz - 1); i, j = np.nonzero(on); s = a + i * BR / 2; f.many(np.c_[s + .006, s + BR / 2 - .006, 0 * s, 0 * s + out, z0 + j * CO + .006, z0 + (j + 1) * CO - .004], mat)

def bay(f, M, kind, i, k, w, h, wall, prev, nxt, glass, u0, clear=False, r=None, spots=None, kd=0):
    """One bay of one storey."""
    a, b = i * w, (i + 1) * w; T = -.38; top = h; mid = (a + b) / 2; G_ = M['glass'] if clear else glass; bal = kind in 'BL'; pb, nb = prev in 'BL', nxt in 'BL'
    def hole(x0, x1, z0, z1):                              # the wall round an opening
        for q in ((a, x0, 0, top), (x1, b, 0, top), (x0, x1, z1, top)) + (((x0, x1, 0, z0),) if z0 > .01 else ()): f.b(q[0], q[1], T, 0, q[2], q[3], wall)
        f.b(x0 - .001, x1 + .001, -.02, .012, z1, z1 + .21, wall)
    if kind == 'W': x0, x1 = a + .5, b - .5; hole(x0, x1, .30, 2.85); window(f, M, x0, x1, .30, 2.85, glass=G_, rail=.80, u0=u0, split=(.36,) if i % 2 else (.64,))
    elif kind == 'N':
        f.b(a, a + .375, T, 0, 0, top, wall); f.b(b - .375, b, T, 0, 0, top, wall); f.b(mid - .625, mid + .625, T, 0, 0, top, wall); rug(f, mid - .5, mid + .5, .30, 2.85, wall, i, False)
        for x0, x1 in ((a + .375, mid - .625), (mid + .625, b - .375)): f.b(x0, x1, T, 0, 0, .45, wall); f.b(x0, x1, T, 0, 2.85, top, wall); window(f, M, x0, x1, .45, 2.85, glass=G_, split=(), rail=.65, u0=u0)
    elif kind == 'R': x0, x1 = mid - .375, mid + .375; hole(x0, x1, .75, 2.55); window(f, M, x0, x1, .75, 2.55, glass=G_, split=(), u0=u0); rug(f, a + .125, mid - .5, 0, h, wall, kd, False); rug(f, mid + .5, b - .125, 0, h, wall, kd, False)
    elif kind == 'S':
        f.b(a, a + .25, T, 0, 0, top, wall); f.b(b - .25, b, T, 0, 0, top, wall); a0, b0, D = a + .12, b - .12, 1.25; F = M['timberd']; f.b(a0 - .04, b0 + .04, -.1, D + .05, -.22, .0, M['slab']); n = 5; st = (b0 - a0) / n; z1_ = h - .22
        f.pane(a0, b0, D - .06, .82, z1_, glass, u0); f.b(a0, b0, D - .10, D - .02, .0, .82, F); f.b(a0 - .03, b0 + .03, D - .12, D + .03, .80, .86, F); f.b(a0 - .02, b0 + .02, D - .12, D + .02, z1_ - .10, z1_, F); f.b(a0, b0, D - .09, D - .01, 2.32, 2.38, F)
        f.many([(a0 + j * st - .035, a0 + j * st + .035, D - .11, D, 0, z1_) for j in range(n + 1)] + [(a0, b0, D - .07, D - .02, z - .014, z + .014) for z in (1.32, 1.82, 2.75)] + [(a0 + (j + .5) * st - .012, a0 + (j + .5) * st + .012, D - .07, D - .02, .86, z1_) for j in range(n)] + [(a0 + j * st + .09, a0 + (j + 1) * st - .09, D - .02, D - .002, .12, .70) for j in range(n)], F)
        for x, o in ((a0, 1), (b0, -1)):
            X0, X1 = (x, x + .05) if o > 0 else (x - .05, x); f.many([(X0, X1, 0, D, 0, .82), (X0, X1, 0, D, z1_ - .1, z1_), (X0, X1, 0, D, 2.32, 2.38)] + [(X0, X1, y - .03, y + .03, 0, z1_) for y in (.03, D * .5, D - .03)] + [(X0, X1, 0, D, z - .014, z + .014) for z in (1.32, 1.82)], F); q = x + o * .02; f.m.add([f.p(q, 0, .82), f.p(q, D, .82), f.p(q, D, z1_), f.p(q, 0, z1_)][:: o], [(0, 1, 2, 3)], [((u0 + 3, .82), (u0 + 4.2, .82), (u0 + 4.2, z1_), (u0 + 3, z1_))], glass)
        for j in range(2 * n):                              # a few coloured panes along the top, as the old ones have
            if r.random() < .55: f.pane(a0 + j * st / 2 + .02, a0 + (j + 1) * st / 2 - .02, D - .045, 2.77, z1_ - .11, M['stain%d' % r.integers(3)])
    elif bal:
        x0, x1 = a + (.0 if pb else .32), b - (.0 if nb else .32); f.b(a, x0, T, 0, 0, top, wall) if not pb else None; f.b(x1, b, T, 0, 0, top, wall) if not nb else None; f.b(x0, x1, T, 0, 2.78, top, wall)
        if not clear: window(f, M, x0, x1, .02, 2.78, g=-.30, glass=G_, split=(.5,) if pb or nb else (.34, .67), sill=False, u0=u0)
        e0, e1 = a + (0 if pb else .10), b - (0 if nb else .10); f.b(e0, e1, -.30, DEP, -.20, .0, M['slab']); f.b(e0, e1, DEP - .02, DEP + .03, -.22, .02, M['slab']); f.b(e0 + (.03 if not pb else 0), e1 - (.03 if not nb else 0), -.02, DEP - .06, -.215, -.20, M['soffit']); f.b(e0, e1, .0, DEP - .06, .0, .018, M['deck'])
        timber(f, M, e0, e1, h, True, not nb); rail(f, M, e0 + .05, e1 - .05, DEP - .10, 0, 1.08, (not pb, not nb))
        if kind == 'L': o = r.integers(0, 2); ww = (e1 - e0) * .5; lattice(f, M, *((e0 + .1, e0 + ww) if o else (e1 - ww, e1 - .1)), DEP - .22, .04, h - .64)
        if spots is not None: spots.append((*f.p(mid, DEP * .45, 0), f.k * math.pi / 2, e1 - e0, i))

def storey(M, name, sides, w, h, wall, glass=None, seed=0, clear=(), core=True):
    """One storey, its middle at the origin. sides: four strings, south, east, north, west. Returns its collection and the places for chairs and plants."""
    c = bpy.data.collections.new(name); m = M3(); nx, ny = len(sides[0]), len(sides[1]); X, Y = nx * w / 2, ny * w / 2; r = np.random.default_rng(seed); spots = []; glass = glass or M['rooms']; u0 = seed * 13.7
    for k, st in enumerate(sides):
        f = Side(m, k, X, Y)
        for i, ch in enumerate(st): bay(f, M, ch, i, len(st), w, h, wall, st[i - 1] if i else ' ', st[i + 1] if i + 1 < len(st) else ' ', glass, u0, (k, i) in clear, r, spots, seed)
        u0 += len(st) * w + 9.3
    if core: m.bx((-X + .4, -Y + .4, -.2), (X - .4, Y - .4, .0), M['conc'])
    m.make(name, c); return c, spots
def arcade(M, name, sides, w, h, wall, seed=0, names=()):
    """The ground floor: brick arches with shops behind (A), plain bays with a door and windows (D), closed ones (C)."""
    c = bpy.data.collections.new(name); m = M3(); nx, ny = len(sides[0]), len(sides[1]); X, Y = nx * w / 2, ny * w / 2; u0 = seed * 7.1; T = -.5; signs = []
    for k, st in enumerate(sides):
        f = Side(m, k, X, Y)
        for i, ch in enumerate(st):
            a, b = i * w, (i + 1) * w; mid = (a + b) / 2; x0, x1 = a + .375, b - .375; f.b(a, x0, T, 0, 0, h, wall); f.b(x1, b, T, 0, 0, h, wall); f.b(a, x0, 0, .03, 0, .6, M['stone']); f.b(x1, b, 0, .03, 0, .6, M['stone'])
            if ch in 'AD':
                sp, ri = 2.95, .80; hw = (x1 - x0) / 2; R = (hw * hw + ri * ri) / (2 * ri); t = np.linspace(-1, 1, 25) * math.asin(hw / R); ax_, az = mid + R * np.sin(t), sp + ri - R + R * np.cos(t); zt = h
                P = np.array([[f.p(x, 0, z), f.p(x, 0, zt)] for x, z in zip(ax_, az)]); m.grid(P[::1], np.array([[(x, z), (x, zt)] for x, z in zip(ax_, az)]), wall, False)
                L = np.r_[0, np.cumsum(np.hypot(np.diff(ax_), np.diff(az)))]; m.grid(np.array([[f.p(x, T, z), f.p(x, 0, z)] for x, z in zip(ax_, az)]), np.array([[(0, l), (.5, l)] for l in L]), wall, False)
                q = lambda k_: (mid + (R + k_) * np.sin(t), sp + ri - R + (R + k_) * np.cos(t)); (ix, iz), (ox, oz) = q(0), q(.25); m.grid(np.array([[f.p(p, .022, z), f.p(p2, .022, z2)] for p, z, p2, z2 in zip(ix, iz, ox, oz)]), np.array([[(.0, l), (.25, l)] for l in L]), wall, False); m.grid(np.array([[f.p(p, .0, z), f.p(p, .022, z)] for p, z in zip(ix, iz)]), np.array([[(.0, l), (.02, l)] for l in L]), wall, False); m.grid(np.array([[f.p(p, .022, z), f.p(p, .0, z)] for p, z in zip(ox, oz)]), np.array([[(.0, l), (.02, l)] for l in L]), wall, False)
                g = T + .06; f.pane(x0, x1, g, .0, sp + ri, M['shop'] if ch == 'A' else M['rooms'], u0); F = M['dark'] if (i + seed) % 3 else M['timberd']; f.many([(x0, x0 + .07, g - .05, g + .06, 0, sp + ri), (x1 - .07, x1, g - .05, g + .06, 0, sp + ri), (mid - .5, mid - .43, g - .05, g + .06, 0, sp - .35), (mid + .43, mid + .5, g - .05, g + .06, 0, sp - .35), (x0, x1, g - .05, g + .06, 0, .10), (x0, x1, g - .05, g + .06, 2.52, 2.60)], F)
                if ch == 'A': f.b(x0 + .05, x1 - .05, g + .06, g + .12, 2.62, 3.08, M['sign%d' % ((i + seed) % 3)]); signs.append((f.p(mid, g + .125, 2.85), k, len(signs))); f.b(x0 + .1, x1 - .1, g + .10, g + .13, 3.09, 3.105, M['strip'])
            else: f.b(x0, x1, T, 0, 0, h, wall)
        f.b(0, len(st) * w, -.1, .05, h - .24, h, M['slab']); u0 += len(st) * w + 5
    m.bx((-X + .5, -Y + .5, -.2), (X - .5, Y - .5, .02), M['conc']); m.make(name, c); return c, signs
def bulbs(m, M, a, b, sag, n=None):
    """A string of small lamps from a to b."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8'); n = n or max(3, int(np.linalg.norm(b - a) / .85)); t = np.linspace(0, 1, 4 * n + 1)[:, None]; q = a + (b - a) * t; q[:, 2] -= sag * (4 * t * (1 - t))[:, 0]; m.tube(q, .006, M['rail'], 4)
    for p in q[2::4]: m.lathe(tuple(p - (0, 0, .09)), [(.001, 0), (.028, .02), (.034, .05), (.016, .082), (.001, .086)], M['bulb'], 10)
def roof(M, name, nx, ny, w, wall, seed=0, top=True, H_=1.05):
    """Parapet, a home set back under a timber pergola, plant rooms, planters."""
    c = bpy.data.collections.new(name); m = M3(); X, Y = nx * w / 2, ny * w / 2; r = np.random.default_rng(seed); P = .38
    for lo, hi in (((-X, -Y), (X, -Y + P)), ((-X, Y - P), (X, Y)), ((-X, -Y + P), (-X + P, Y - P)), ((X - P, -Y + P), (X, Y - P))): m.bx((*lo, 0), (*hi, H_), wall); m.bx((lo[0] - .04, lo[1] - .04, H_), (hi[0] + .04, hi[1] + .04, H_ + .06), M['slab'])
    m.bx((-X + P, -Y + P, -.1), (X - P, Y - P, .12), M['gravel']); plants = []
    if top:
        x0, x1, y0, y1 = -X + 3.5, X - 3.5, -Y + 3.6, Y - 2.6; h = 3.2; n = int((x1 - x0) / 3.5); w_ = (x1 - x0) / n
        f = Side(m, 0, 0, 0); f.o = np.array((x0, y0), 'f8')
        for i in range(n): a = i * w_; f.b(a, a + .3, -.3, 0, 0, h, M['white2']); window(f, M, a + .3, a + w_, .1, 2.8, g=-.15, glass=M['rooms'], split=(.5,), sill=False, u0=seed * 5); f.b(a + .3, a + w_, -.3, 0, 2.8, h, M['white2'])
        m.bx((x0, y0 + .3, 0), (x1, y1, h), M['white2']); m.bx((x0 - .2, y0 - .3, h), (x1 + .2, y1 + .2, h + .28), M['slab']); z = 2.75
        for x in np.arange(x0 + .1, x1, w_): m.bx((x - .06, y0 - 2.7, .1), (x + .06, y0 - 2.58, z), M['timber']); m.bx((x - .05, y0 - 3.0, z), (x + .05, y0, z + .16), M['timber'])
        m.bx((x0 - .2, y0 - 2.72, z - .02), (x1 + .2, y0 - 2.6, z), M['timber']); m.bxs([(x0 - .2, y, z + .16, x1 + .2, y + .045, z + .24) for y in np.arange(y0 - 2.95, y0 - .1, .24)], M['timber']); plants = [(x, -Y + 1.0, .12) for x in np.arange(-X + 2, X - 2, 1.15) if r.random() < .75]
        bulbs(m, M, (x0, y0 - 2.5, z - .04), (x1, y0 - 2.5, z - .04), .06, 3 * n); bulbs(m, M, (x0, y0 - 1.1, z - .04), (x1, y0 - 1.1, z - .04), .06, 3 * n)
        for x in np.arange(-X + 1.4, X - 3, 3.2): m.bx((x, -Y + .65, .1), (x + 2.4, -Y + 1.25, .62), M['clay'])
    m.bx((-3, Y - 7, 0), (3, Y - 2.2, 5.6 if top else 3.2), wall); m.bx((-3.1, Y - 7.1, 5.6 if top else 3.2), (3.1, Y - 2.1, 5.85 if top else 3.4), M['slab'])
    zt = 3.48 if top else .12; g_ = M['zinc']                # what a roof is full of: vents with hats, ducts, the units that cool the homes, a hatch, a dish, a mast
    unit = center(model('exterior_aircon_unit', ['exterior_aircon_unit'])); y_ = Y - 1.75 if top else Y - 1.5; xs = np.arange(-X + 1.6, X - 1.4, 1.25)
    for x in xs:
        if -3.8 < x < 3.8 or r.random() < .30: continue
        e = put(unit, (x, y_, zt + .10), r.choice([0, math.pi]) + r.normal(0, .02), 1, c); m.bxs([(x - .42, y_ - .22, zt, x - .34, y_ + .22, zt + .10), (x + .34, y_ - .22, zt, x + .42, y_ + .22, zt + .10)], M['conc']); m.tube([(x + .3, y_ - .1, zt + .3), (x + .3, y_ - .42, zt + .3), (x + .3, y_ - .5, zt + .05), (x + .3, y_ - 1.1, zt + .05)], .022, g_, 6)
    m.tube([(-X + 1.2, y_ - 1.1, zt + .06), (-3.4, y_ - 1.1, zt + .06)], .035, g_, 8); m.tube([(3.4, y_ - 1.1, zt + .06), (X - 1.2, y_ - 1.1, zt + .06)], .035, g_, 8)
    def hat(x, y, z, q=.13, h=.62): m.cyl((x, y, z), q, h, g_, n=18, bev=0); m.lathe((x, y, z + h + .06), [(q * 1.75, 0), (q * 1.75, .02), (.01, q * .9)], g_, 20); [m.bx((x + q * .8 * math.cos(b) - .008, y + q * .8 * math.sin(b) - .008, z + h - .05), (x + q * .8 * math.cos(b) + .008, y + q * .8 * math.sin(b) + .008, z + h + .08), g_) for b in (.4, 2.5, 4.6)]; m.cyl((x, y, z), q * 1.9, .05, M['dark'], n=18, bev=0)
    for _ in range(9): x, y = r.uniform(-X + 1.6, X - 1.6), r.uniform(Y - 5.2, Y - 3.2) if top else r.uniform(-Y + 5.5, Y - 3); (abs(x) > 3.8) and hat(x, y, zt if top else .12, r.uniform(.06, .16), r.uniform(.35, .9))
    door_ = 1.9; m.bxs([(door_ - .5, Y - 7.03, .12, door_ + .5, Y - 6.96, 2.25)], M['dark']); m.bx((door_ - .7, Y - 7.7, 2.45), (door_ + .7, Y - 7.0, 2.52), M['zinc']); zr = 5.85 if top else 3.4; m.cyl((-1.8, Y - 4, zr), .035, 4.2, g_, n=8, bev=0); [m.tube([(-1.8 - l, Y - 4, zr + h_), (-1.8 + l, Y - 4, zr + h_)], .012, g_, 5) for l, h_ in ((.7, 3.9), (.55, 3.55), (.42, 3.2))]; m.lathe((1.6, Y - 4.4, zr + .9), [(.01, -.10), (.22, -.07), (.40, 0), (.41, .005), (.22, -.06), (.01, -.09)], M['slab'], 28, 'y'); m.cyl((1.6, Y - 4.3, zr), .03, .9, g_, n=8, bev=0)
    if not top:                                             # a garden for everybody: a deck of boards, planters, benches, a path of slabs over the gravel
        dx0, dx1, dy0, dy1 = -X + 2.6, -3.9, -Y + 2.0, Y - 4.4; dx1 = max(dx1, dx0 + 5.5)
        for (a0, a1) in ((dx0, dx1), (-dx1, -dx0)):
            m.bxs([(a0, y, .12, a1, y + .135, .235) for y in np.arange(dy0, dy1, .142)], M['timber']); m.bx((a0 - .02, dy0 - .03, .1), (a1 + .02, dy0, .24), M['timberd']); q0 = np.arange(a0 + .2, a1 - 2.4, 3.1)
            for x in q0: m.bx((x, dy0 - .75, .12), (x + 2.5, dy0 - .12, .72), M['conc']); m.bx((x + .06, dy0 - .69, .66), (x + 2.44, dy0 - .18, .73), M['soil'] if 'soil' in M else M['dark']); plants += [(x + .3 + .62 * k, dy0 - .43, .27) for k in range(4)]
            m.bx((a0 + .5, dy1 - .55, .235), (a1 - .5, dy1 - .13, .68), M['timberd'])
            for x in (a0 + .3, (a0 + a1) / 2, a1 - .3): m.bx((x - .05, dy0 + .3, .2), (x + .05, dy0 + .4, 2.7), M['timberd']); m.bx((x - .05, dy1 - 1.0, .2), (x + .05, dy1 - .9, 2.7), M['timberd']); m.bx((x - .04, dy0 + .05, 2.7), (x + .04, dy1 - .6, 2.86), M['timberd'])
            m.bxs([(a0 + .1, y, 2.86, a1 - .1, y + .05, 2.93) for y in np.arange(dy0 + .15, dy1 - .7, .30)], M['timberd'])
            for x in (a0 + .3, (a0 + a1) / 2, a1 - .3): bulbs(m, M, (x, dy0 + .3, 2.62), (x, dy1 - .95, 2.62), .22)
            for y in (dy0 + .2, dy1 - .75): bulbs(m, M, (a0 + .3, y, 2.66), (a1 - .3, y, 2.66), .10)
        m.bxs([(x, dy0 + .2 + .62 * k, .12, x + .58, dy0 + .2 + .62 * k + .58, .165) for x in (-1.2, -.58, .04, .66) for k in range(int((dy1 - dy0 + 1) / .62))], M['slab'])
    m.make(name, c); return c, plants
