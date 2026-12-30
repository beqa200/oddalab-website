"""Builds the complex, its court and the city round it, and saves it. Usage: build_complex.py <out.blend> [parts: b(uildings) c(ourt) t(own) i(nterior)]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from lib import *; import building, complex as cx
out = sys.argv[1]; parts = sys.argv[2] if len(sys.argv) > 2 else 'bcti'; t0 = time.time(); say = lambda *a: print(f'[{time.time() - t0:.0f}s]', *a, flush=True)
M = building.materials()
M['boucle'] = cloth('boucle', '#e6dccb', 'boucle', .95, 1., .014, .4, deep=.42); M['linen'] = cloth('linen', '#c9b99f'); M['olive'] = cloth('olive_cloth', '#6a6843'); M['rust'] = cloth('rust_cloth', '#87573f'); M['ivory'] = cloth('ivory_cloth', '#ece4d6', sheen=.15); M['mocha'] = cloth('mocha_cloth', '#7a6350', 'boucle', .4, .6, .004)
if 'b' in parts: cx.build(M); say('buildings')
if 'c' in parts:
    import court; tr = court.build(M); say('court')
if 't' in parts:
    import city; city.build(M, tr); say('town')
if 'i' in parts:
    import interior; interior.build(M); say('interior')
bpy.context.scene.render.engine = 'CYCLES'; bpy.ops.wm.save_as_mainfile(filepath=out, compress=False, check_existing=False); say('saved', os.path.getsize(out) // 1000000, 'MB')
