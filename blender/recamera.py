"""Changes the camera path of the finished scene without baking the light again.

Edit cameras.py, then:   python recamera.py --out ../site/public/hero
                   or:   blender -b -P recamera.py -- --out ../site/public/hero

Opens oddalab_hero.blend (written by build_scene.py), replaces both cameras from cameras.py, saves, and exports
scene.glb + stops.json again. The lightmaps are untouched: they do not depend on the camera.
"""
import bpy, os, sys, runpy, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cameras
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(HERE, "..", "site", "public", "hero"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "oddalab_hero.blend"))
sc = bpy.context.scene; d = json.loads(sc["oddalab"])
gap = cameras.build(sc, d["z5"], d["mirror"], d["ceiling"])
print(f"[recamera] smallest gap between a camera and the descending storey above it: {gap:.2f} m", flush=True)
bpy.ops.wm.save_mainfile()
runpy.run_path(os.path.join(HERE, "..", "tools", "skill", "scripts", "export_scroll_scene.py"), init_globals={"ARGS": ["--out", OUT]})
