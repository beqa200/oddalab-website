"""Puts the hillside and the city round the house, in a file of its own. Usage: draft_valley.py <scene.blend> <valley.blend>"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); import stage; stage.valley(); print(f'valley {time.time() - t0:.0f}s', flush=True); bpy.context.scene.render.engine = 'CYCLES'; bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2], compress=False, check_existing=False); print(f'saved {time.time() - t0:.0f}s')
