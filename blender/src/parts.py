"""Splits the render between machines. Usage: parts.py <film.json>  (prints the list of parts for the workflow)
or parts.py <film.json> <part> <frames.json>  (writes the frames of one part)
film.json: {"tag": ..., "sets": [{"kind": "wide" | "tall" | "places" | "stills", "n": frames, "size": "WxH", "spp": 16, "jobs": 10, "only": [from, to]}]}"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(sys.argv[1])); sets = S['sets']
if len(sys.argv) == 2: print('parts=' + json.dumps([f'{s["kind"]}-{i:02d}' for s in sets for i in range(s['jobs'])])); print('tag=' + S['tag'])
else:
    kind, i = sys.argv[2].rsplit('-', 1); s = next(q for q in sets if q['kind'] == kind)
    if kind == 'places': import places; F = places.pictures(s.get('width', 5120), s['spp'])
    elif kind == 'stills': import stills; F = stills.pictures(s['spp'])
    else: import flight; w, h = (int(v) for v in s['size'].split('x')); F = flight.frames(s['n'], kind == 'tall', None, w, h, s['spp'])[0]
    if 'only' in s: F = [f for f in F if 'of' not in f or s['only'][0] <= int(f['of'][1:]) <= s['only'][1]]
    json.dump(F[int(i)::s['jobs']], open(sys.argv[3], 'w')); print(len(F[int(i)::s['jobs']]), 'frames')
