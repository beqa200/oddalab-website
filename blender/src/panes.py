"""Writes down every pane of glass in the house: four corners each. encode.py uses them.   panes.py <scene.blend> <panes.json>"""
import sys, json, bpy
with bpy.data.libraries.load(sys.argv[1]) as (src, dst): dst.objects = [n for n in src.objects if n.endswith('_glass')]
P = [[[round(c, 4) for c in o.data.vertices[v].co] for v in p.vertices] for o in dst.objects for p in o.data.polygons]
P += [[[a, -8.5, 8.25], [b, -8.5, 8.25], [b, -8.5, 11.29], [a, -8.5, 11.29]] for a, b in ((6.68, 10.5), (-6.68, -2.86))]      # the two doors of apartment 301 that stand open
json.dump(P, open(sys.argv[2], 'w'), separators=(',', ':'))
