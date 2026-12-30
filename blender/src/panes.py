"""Writes down every pane of glass round the apartment: four corners each. walk_pack.py looks through them.   panes.py <scene.blend> <panes.json>"""
import sys, json, bpy
from plan import ZA, CEIL
with bpy.data.libraries.load(sys.argv[1]) as (src, dst): dst.objects = [n for n in src.objects if n.endswith('_glass')]
P = [[[round(c, 4) for c in o.data.vertices[v].co] for v in p.vertices] for o in dst.objects for p in o.data.polygons]
P = [p for p in P if len(p) == 4 and ZA - .5 < min(c[2] for c in p) < ZA + 1.5 and all(abs(c[0]) < 20 and abs(c[1]) < 14 for c in p)]
P += [[[a, -8.5, ZA + .03], [b, -8.5, ZA + .03], [b, -8.5, ZA + CEIL - .03], [a, -8.5, ZA + CEIL - .03]] for a, b in ((6.68, 10.5), (-6.68, -2.86))]      # the two doors of the apartment that stand open
json.dump(P, open(sys.argv[2], 'w'), separators=(',', ':')); print(len(P), 'panes', sorted({round(min(c[2] for c in p), 2) for p in P}))
