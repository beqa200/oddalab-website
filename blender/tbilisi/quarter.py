"""The four houses round the yard, stepping down the slope to the south-west."""
from base import *
from blocks import *
APT = 8                                                   # the storey that is visited
ZA = H0 + (APT - 1) * H                                   # its floor above the yard
A_ = dict(name='a', nx=7, ny=5, n=11, at=(-12.25, 8.75), z=0., rot=0, wall='terra')
E_ = dict(name='e', nx=7, ny=5, n=8, at=(12.25, 7.25), z=0., rot=0, wall='sand')
B_ = dict(name='b', nx=12, ny=5, n=6, at=(-44, -24.), z=0, rot=math.pi / 2, wall='terra2')
C_ = dict(name='c', nx=12, ny=5, n=9, at=(41.5, -30.), z=0., rot=-math.pi / 2, wall='white')
D_ = dict(name='d', nx=10, ny=4, n=6, at=(-15.5, -84.), z=-6.9, rot=0, wall='sand')
HOUSES = (A_, E_, B_, C_, D_)
PLAN = dict(
    a=(['LBWNBSW', 'BBWNBSW', 'BBWNLSW'], ['WBNBW', 'WLNBW', 'WBNLW'], ['WNWNBWN'] * 3, ['NWBWW'] * 3),
    e=(['SBBWNBW', 'SLBWNLW', 'SBLWNBW'], ['WBWBW', 'WLWBW', 'WBWLW'], ['NWBNWNW'] * 3, ['NWNWN'] * 3),
    b=(['BWSWBBWSWBNW', 'LWSWBLWSWBNW'], ['RNBNR'] * 2, ['WNWNBWNWNBWN'] * 2, ['RNBNR'] * 2),
    c=(['WBBSWNBBWSWB', 'WLBSWNBLWSWB', 'WBBSWNLBWSWB'], ['WBRBW', 'WLRBW', 'WBRLW'], ['BNWBNWWNBWNB'] * 3, ['NWNWN'] * 3),
    d=(['BWNSWBBWNB', 'BWNSWLBWNL'], ['WBSW'] * 2, ['WBWNBBNWBW', 'WLWNBLNWBW'], ['RBBR'] * 2))
ARC = dict(a=('AAADAAA', 'CCCCC', 'CDCCDCC', 'AACCA'), e=('AADAAAA', 'AAACA', 'CCDCCDC', 'CCCCC'), b=('AADAAAADAAAC', 'CAACC', 'CCDCCCCDCCCC', 'CCAAC'), c=('AAADAAAAADAA', 'AADAA', 'CCDCCCCDCCCC', 'CCCAC'), d=('AADAAAADAA', 'AADA', 'AADAAAADAA', 'CAAC'))
def extra(M):
    M['terra2'] = bricks('brick_terra2', ['#8a5237', '#a56a47', '#b98059', '#96603f', '#c69670', '#7c4a33'], '#c0b19c', stain=.3); M['white2'] = plaster('render_white', '#d8cebe', .14); M['stone'] = plaster('plinth', '#8f877b', .3, bump=.8); M['deck'] = wood('deck', tint='#b99572', val=.7)
    for i, c in enumerate(('#c9822e', '#8f2f22', '#5d7a55')): s = N(f'stain{i}'); M[f'stain{i}'] = s.done(s.n('MixShader', {0: .12, 1: s.n('MixShader', {0: .45, 1: s.n('BsdfTransparent', {0: lin(c)}).outputs[0], 2: s.n('BsdfTranslucent', {0: lin(c)}).outputs[0]}).outputs[0], 2: s.n('BsdfGlossy', {'Roughness': .05}).outputs[0]}).outputs[0])
    for i, c in enumerate(('#2e3a30', '#5a2a22', '#26231f')): M[f'sign{i}'] = plain(f'sign{i}', c, .5)
def world(h, p, z=0.):
    """From the middle of a house to the yard."""
    c, s = math.cos(h['rot']), math.sin(h['rot']); return (h['at'][0] + p[0] * c - p[1] * s, h['at'][1] + p[0] * s + p[1] * c, h['z'] + z + (p[2] if len(p) > 2 else 0))
def build(M, only='abcde', home=True):
    extra(M); col = coll('quarter'); out = dict(spots=[], roofs=[], signs=[])
    for h in HOUSES:
        if h['name'] not in only: continue
        n, w = h['name'], M[h['wall']]; S = PLAN[n]; k = len(S[0]); fl = []
        for v in range(k): fl.append(storey(M, f'{n}_floor{v}', [S[q][v] for q in range(4)], W, H, w, seed=v + 10 * ord(n)))
        g, sg = arcade(M, f'{n}_ground', ARC[n], W, H0, w, seed=ord(n)); put(g, (*h['at'], h['z']), h['rot'], 1, col); out['signs'] += [(world(h, p), q * math.pi / 2 + h['rot'], i) for p, q, i in sg]
        for i in range(h['n']):
            v = (i * 2 + 1) % k; z = H0 + i * H; ap = n == 'a' and i == APT - 1 and home
            if ap: c, sp = storey(M, 'a_home', [S[0][1], S[1][1], S[2][1], S[3][1]], W, H, w, seed=77, clear={(0, q) for q in range(5)} | {(3, 2), (3, 3), (3, 4)}, core=False)
            else: c, sp = fl[v]
            put(c, (*h['at'], h['z'] + z), h['rot'], 1, col); out['spots'] += [(*world(h, p, z), p[3] + h['rot'], p[4], i, n, p[5]) for p in sp]
        q = bpy.data.collections.new(f'{n}_foot'); m = M3(); X, Y = h['nx'] * W / 2 + .12, h['ny'] * W / 2 + .12; m.bx((-X, -Y, -10), (X, Y, 0), M['stone']); m.make(f'{n}_foot', q); put(q, (*h['at'], h['z']), h['rot'], 1, col)
        c, pl = roof(M, f'{n}_roof', h['nx'], h['ny'], W, w, ord(n), top=n in 'ace'); put(c, (*h['at'], h['z'] + H0 + h['n'] * H), h['rot'], 1, col); out['roofs'] += [world(h, p, H0 + h['n'] * H) for p in pl]
    return out
