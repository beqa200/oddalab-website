"""Builds the scene and saves it. Usage: build.py <out.blend> [parts: q(uarter) l(and) y(ard) t(own) h(ome) d(andelion) w(hat only those see who walk by themselves)]. Without parts: what the file named in now.json says ("build"), or all that the film shows."""
import time; t0 = time.time()
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from base import *
HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]; parts = sys.argv[2] if len(sys.argv) > 2 else json.load(open(f"{HERE}/{json.load(open(HERE + '/now.json'))['what']}")).get('build', 'qlythd'); say = lambda *a: print(f'[{time.time() - t0:.0f}s]', *a, flush=True)
M = materials(); info = {}
if 'q' in parts: import quarter; info = quarter.build(M); say('quarter')
if 'l' in parts: import land; land.build(M); say('land')
if 'y' in parts: import yard; yard.build(M, info); say('yard')
if 't' in parts: import city; city.OPEN = 'w' not in parts; city.build(M); say('city')
if 'h' in parts: import home; home.build(M); say('home')
if 'w' in parts: import more; more.build(M); say('more')
if 'd' in parts: import meadow; meadow.build(M); say('meadow')
bpy.context.scene.render.engine = 'CYCLES'; bpy.ops.wm.save_as_mainfile(filepath=out, compress=False, check_existing=False); say('saved', os.path.getsize(out) // 1000000, 'MB')
