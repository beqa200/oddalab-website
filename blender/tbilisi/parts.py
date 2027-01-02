"""Splits the film between machines. Usage: parts.py   (prints the list of parts for the workflow)   or   parts.py <part> <dir>   (writes what one machine renders, in stages: <stage>.json)
film.json: {"tag": ..., "jobs": machines, "order": ["wide 0/4", "tall 0/2", ...], "sets": [{"kind": "wide" | "tall", "n": pictures, "size": "WxH", "spp": 16}]}
The order: which share of the pictures comes when. "wide 0/4" is every fourth picture, so after the first stages the whole way can be seen already.
"wide rest" is what the list "rest" names, spread over all machines: what a run that ended too early left over, or what has to be done again.
A set can also be a few single pictures to look at: {"kind": "still" | "stilltall", "steps": [0, 5.2], "size": ..., "spp": ...}, then without shares.
now.json says which of the two is rendered: film.json, or walk.json, the places to walk to (stands.py) and the single pictures of the page (singles.py): {"tag", "jobs", "build": parts of the
scene, "width": of a place all round, "spp", "single": samples for the single pictures, "stage": pictures of a stage, "rest": only these pictures, "mended": {thing of stands.MENDED: places that see it}}"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); S = json.load(open(f"{HERE}/{json.load(open(HERE + '/now.json'))['what']}")); sets = {s['kind']: s for s in S.get('sets', [])}
if len(sys.argv) == 1: print('parts=' + json.dumps([f'{i:02d}' for i in range(S['jobs'])])); print('tag=' + S['tag'])
elif 'width' in S:
    import stands, singles; i = int(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True); P = stands.pictures(S['width'], S['spp']); day = [f for f in P if '-day' in f['name']]; L = (day + singles.pictures(S['single']) + [f for f in P if f not in day]); L = ([f for f in L if f['name'] in S['rest']] if 'rest' in S else L) + [f for w, R in S.get('mended', {}).items() for f in stands.parts(w, R, S['width'], S['spp'])]; L = L[i::S['jobs']]; n = S['stage']
    for k in range(0, len(L), n): json.dump(L[k:k + n], open(f'{sys.argv[2]}/{k // n:02d}-walk.json', 'w')); print(*(f['name'] for f in L[k:k + n]))
else:
    import flight; i = int(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True); A = {}
    for kind, s in sets.items():
        w, h = (int(v) for v in s['size'].split('x')); tall = 'tall' in kind
        A[kind] = [dict(name=f'{"y" if tall else "x"}{round(q * 100):04d}', **flight.frame(q, tall, w, h, s['spp'])) for q in s['steps']] if 'steps' in s else [F for L in [flight.frames(s['n'], tall, w, h, s['spp'])] for F in ([L[i] for i in flight.kept(kind, s['n'])] if s.get('kept') else L)]
    for k, o in enumerate(S['order']):
        kind, _, share = o.partition(' ')
        if share == 'rest': L = [F for F in A[kind] if F['name'] in S['rest']][i::S['jobs']]; json.dump(L, open(f'{sys.argv[2]}/{k:02d}-{kind}.json', 'w')); print(o, len(L), 'pictures'); continue
        a, b = (int(v) for v in (share or '0/1').split('/')); L = [] if 'rest' in S else A[kind][a::b][i::S['jobs']]; json.dump(L, open(f'{sys.argv[2]}/{k:02d}-{kind}.json', 'w')); print(o, len(L), 'pictures')
