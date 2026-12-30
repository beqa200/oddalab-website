"""Joins the draft film: the flight, the walk that is already there, and the living room in its three states.
Usage: draft_film.py <wide|tall> <film dir of the site> <draft dir with air/ and room/ packed by encode.py> <frames of the room>
The keyframes of the walk stay where they are and are only pointed at. The path of the eye is written down apart from the
keyframes, so that it can go on slowly while a front runs through the room and changes its state."""
import sys, json, numpy as np
kind, film, draft, rooms = sys.argv[1:5]; tall = kind == 'tall'
W = json.load(open(f'{film}/{kind}/film.json'))['keys']; A = json.load(open(f'{draft}/air/film.json'))['keys']; R = {k['n']: k for k in json.load(open(f'{draft}/room/film.json'))['keys']}; F = json.load(open(rooms))
src = {f['name'][1:]: f['src'] for f in F}; state = {f['name'][1:]: f['state'] for f in F}
raw = sorted((n for n in src if state[n] == 'raw' and n in R), key=src.get); bare = sorted((n for n in src if state[n] == 'bare' and n in R), key=src.get)
i0, r1, b0, b1 = src[raw[0]], src[raw[-1]], src[bare[0]], src[bare[-1]]; assert r1 == b0; end = 55 if tall else 75
d = lambda a, b: float(np.linalg.norm(np.array(a['p']) - b['p']))
# one step of the walk is one step of the film; the flight is measured so that its last steps are as long as the first ones of the walk
S = lambda k: W[k]['u']; one = S(4) / 4
T1, T2 = [(9 if tall else 11) * one] * 2; slow = .3                                    # how long the two fronts take, and how many keyframes the eye moves on meanwhile
K, P = [], []                                                                          # keyframes, and the path of the eye
def pose(x):                                                                           # the camera of the walk between its keyframes
    a = min(int(x), len(W) - 2); f = x - a; k, l = W[a], W[a + 1]; r = np.array(k['r']) * (1 - f) + np.array(l['r']) * f; m = r.reshape(3, 3); m[2] /= np.linalg.norm(m[2]); m[0] -= m[2] * (m[0] @ m[2]); m[0] /= np.linalg.norm(m[0]); m[1] = np.cross(m[2], m[0])
    return dict(p=[round(float(v), 4) for v in np.array(k['p']) * (1 - f) + np.array(l['p']) * f], r=[round(float(v), 6) for v in m.ravel()], t=[k['t'][0] * (1 - f) + l['t'][0] * f, k['t'][1] * (1 - f) + l['t'][1] * f])
last = d(A[-1], W[0]) / (d(W[0], W[4]) / 4) * one; a1 = A[-1]['u']; g = last / (1 - a1)   # u of the flight times g
off = g
for k in A: K.append({**k, 'n': f'air/{k["n"]}', 'u': k['u'] * g}); P.append(dict(p=k['p'], r=k['r'], t=k['t'], u=k['u'] * g))
u = lambda x: off + float(np.interp(x, range(len(W)), [w['u'] for w in W]))
for i in range(0, i0): K.append({**W[i], 'n': f'../../{kind}/{W[i]["n"]}', 'u': u(i)}); P.append({**pose(i), 'u': u(i)})
for n in raw: K.append({**R[n], 'n': f'room/{n}', 'u': u(src[n])})
for i in range(i0, r1): P.append({**pose(i), 'u': u(i)})
K[-1]['u'] = t0 = u(r1 - slow / 2); shift = T1 - (u(r1 + slow / 2) - t0)
for f in (0, .5, 1): P.append({**pose(r1 - slow / 2 + slow * f), 'u': t0 + T1 * f})
for n in bare: K.append({**R[n], 'n': f'room/{n}', 'u': u(src[n]) + shift})
K[-len(bare)]['u'] = t0 + T1
for i in range(b0 + 1, b1): P.append({**pose(i), 'u': u(i) + shift})
K[-1]['u'] = t2 = u(b1 - slow / 2) + shift; shift2 = shift + T2 - (u(b1 + slow / 2) - u(b1 - slow / 2))
for f in (0, .5, 1): P.append({**pose(b1 - slow / 2 + slow * f), 'u': t2 + T2 * f})
for i in range(b1, end + 1):
    K.append({**W[i], 'n': f'../../{kind}/{W[i]["n"]}', 'u': t2 + T2 if i == b1 else u(i) + shift2})
    if i > b1: P.append({**pose(i), 'u': u(i) + shift2})
z = K[-1]['u']; mark = dict(pond=u(0), house=u(18 if tall else 24), floors=u(24 if tall else 34), balcony=u(33 if tall else 43), raw=u((38 if tall else 48)), w1=t0, w2=t0 + T1, f1=t2, f2=t2 + T2)
for k in K + P: k['u'] = round(k['u'] / z, 6)
assert all(b['u'] > a['u'] for a, b in zip(K, K[1:])), [k['u'] for k in K]; assert all(b['u'] > a['u'] for a, b in zip(P, P[1:]))
m = {k: round(v / z, 5) for k, v in mark.items()}
turns = [dict(u0=K[len(A) + i0 + len(raw) - 1]['u'], u1=K[len(A) + i0 + len(raw)]['u'], n=[1, 0, 0], **{'from': 3.6, 'to': 17.6}, soft=.35, glow=.12),
         dict(u0=K[len(A) + i0 + len(raw) + len(bare) - 1]['u'], u1=K[len(A) + i0 + len(raw) + len(bare)]['u'], n=[0, 0, 1], **{'from': 7.8, 'to': 11.9}, soft=.22, glow=.12)]
json.dump(dict(fmt='avif', bits=12, keys=K, path=P, turns=turns, marks=m), open(f'{draft}/film.json', 'w'), separators=(',', ':')); print(kind, len(K), 'keyframes', m, turns, sum(k['c'] + k['d'] for k in K) // 1000, 'kB')
