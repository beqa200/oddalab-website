"""Frames of the raw and the bare living room, taken along the walk that is already rendered. Usage: draft_room.py <gen dir> <out dir>"""
import sys, json
gen, out = sys.argv[1:3]; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
for kind, raw, bare in (('wide', [44, 46, 48, 50, 52, 54, *range(56, 69)], [68, 69, 70]), ('tall', [36, 38, 40, 42, *range(44, 52)], [51, 52])):
    F = json.load(open(f'{gen}/{kind}.json')); R = []
    for s, L in (('raw', raw), ('bare', bare)):
        for i in L: f = dict(F[i]); f.update(name=f'k{s}{i:03d}', state=s, src=i); f['ev'] += .6 * ss(-17.5, -9.8, f['pos'][1]) if s == 'raw' else 0; R.append(f)
    json.dump(R, open(f'{out}/room_{kind}.json', 'w')); print(kind, len(R), R[0]['w'], R[0]['h'])
