"""Splits the film between machines. Usage: parts.py   (prints the list of parts for the workflow)   or   parts.py <part> <frames.json>   (writes the pictures of one part)
film.json: {"tag": ..., "sets": [{"kind": "wide" | "tall", "n": pictures, "size": "WxH", "spp": 16, "jobs": 10}]}"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); S = json.load(open(HERE + '/film.json')); sets = S['sets']
if len(sys.argv) == 1: print('parts=' + json.dumps([f'{s["kind"]}-{i:02d}' for s in sets for i in range(s['jobs'])])); print('tag=' + S['tag'])
else:
    import flight; kind, i = sys.argv[1].rsplit('-', 1); s = next(q for q in sets if q['kind'] == kind); w, h = (int(v) for v in s['size'].split('x')); L = flight.frames(s['n'], kind == 'tall', w, h, s['spp'])[int(i)::s['jobs']]; json.dump(L, open(sys.argv[2], 'w')); print(len(L), 'pictures')
