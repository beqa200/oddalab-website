"""Splits the film between machines. Usage: parts.py   (prints the list of parts for the workflow)   or   parts.py <part> <dir>   (writes what one machine renders, in stages: <stage>.json)
film.json: {"tag": ..., "jobs": machines, "order": ["wide 0/4", "tall 0/2", ...], "sets": [{"kind": "wide" | "tall", "n": pictures, "size": "WxH", "spp": 16}]}
The order: which share of the pictures comes when. "wide 0/4" is every fourth picture, so after the first stages the whole way can be seen already.
A set can also be a few single pictures to look at: {"kind": "still" | "stilltall", "steps": [0, 5.2], "size": ..., "spp": ...}, then without shares."""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); S = json.load(open(HERE + '/film.json')); sets = {s['kind']: s for s in S['sets']}
if len(sys.argv) == 1: print('parts=' + json.dumps([f'{i:02d}' for i in range(S['jobs'])])); print('tag=' + S['tag'])
else:
    import flight; i = int(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True); A = {}
    for kind, s in sets.items():
        w, h = (int(v) for v in s['size'].split('x')); tall = 'tall' in kind
        A[kind] = [dict(name=f'{"y" if tall else "x"}{round(q * 100):04d}', **flight.frame(q, tall, w, h, s['spp'])) for q in s['steps']] if 'steps' in s else flight.frames(s['n'], tall, w, h, s['spp'])
    for k, o in enumerate(S['order']):
        kind, _, share = o.partition(' '); a, b = (int(v) for v in (share or '0/1').split('/')); L = A[kind][a::b][i::S['jobs']]; json.dump(L, open(f'{sys.argv[2]}/{k:02d}-{kind}.json', 'w')); print(o, len(L), 'pictures')
