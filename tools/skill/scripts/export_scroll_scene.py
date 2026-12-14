"""Export a Blender scene for a scroll-driven three.js hero: scene.glb + stops.json.

One Blender timeline is the whole scroll: the camera (and anything else that is animated: doors, roofs lifting,
floors separating) is exported as ONE animation clip, and every timeline marker becomes a content "stop".

Run headless:
    blender -b building.blend -P export_scroll_scene.py -- --out web/public/hero
    blender -b -P export_scroll_scene.py -- --demo --out /tmp/hero        # builds a small demo scene first
Or from a Blender MCP / the Python console:
    import runpy; runpy.run_path("export_scroll_scene.py", init_globals={"ARGS": ["--out", "/path/hero"]})

Options:  --out DIR   --name scene   --draco   --webp   --lights   --selected   --no-export (validate only)
          --stills [--stills-width 1600]   also render a JPEG at every marker (poster + no-WebGL fallback),
                                           with the scene's own render engine and settings
Exit code 1 when a blocking problem is found (no camera, no markers, camera not animated).
"""
import bpy, sys, os, json, math, re, argparse


def parse_args():
    argv = globals().get("ARGS")
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="hero")
    p.add_argument("--name", default="scene")
    p.add_argument("--draco", action="store_true", help="Draco-compress meshes (the page then needs DRACOLoader)")
    p.add_argument("--webp", action="store_true", help="store textures as WebP")
    p.add_argument("--lights", action="store_true", help="export lamps (off by default: bake or light in code)")
    p.add_argument("--selected", action="store_true", help="export selected objects only (the camera is added)")
    p.add_argument("--no-export", action="store_true")
    p.add_argument("--stills", action="store_true", help="render a JPEG still at every marker into <out>/stills/")
    p.add_argument("--stills-width", type=int, default=1600)
    p.add_argument("--demo", action="store_true", help="replace the scene with a small demo building first")
    return p.parse_args(argv)


# ----------------------------------------------------------------------------- demo scene
def build_demo():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, 300, 30
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080

    def mat(name, rgb, emit=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = 0.7
        if emit:
            b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
        return m

    def box(name, size, loc, m, **props):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(m)
        for k, v in props.items(): o[k] = v
        return o

    concrete, glass, wood, warm, green, grey = (mat("Concrete", (0.72, 0.70, 0.66)), mat("Glass", (0.10, 0.14, 0.18)),
        mat("Wood", (0.45, 0.30, 0.18)), mat("Lamp", (1.0, 0.75, 0.45), 6.0), mat("Ground", (0.36, 0.42, 0.33)), mat("Context", (0.80, 0.80, 0.80)))
    box("Ground", (160, 160, 0.2), (0, 0, -0.1), green)
    # ground-floor room, 14 x 14 x 4 m, with a 2 m door gap in the front wall (-Y)
    box("Floor", (14, 14, 0.2), (0, 0, 0.1), wood)
    box("WallBack", (14, 0.3, 4), (0, 6.85, 2), concrete)
    box("WallLeft", (0.3, 14, 4), (-6.85, 0, 2), concrete)
    box("WallRight", (0.3, 14, 4), (6.85, 0, 2), concrete)
    box("WallFrontL", (6, 0.3, 4), (-4, -6.85, 2), concrete)
    box("WallFrontR", (6, 0.3, 4), (4, -6.85, 2), concrete)
    box("Lintel", (2, 0.3, 1.6), (0, -6.85, 3.2), concrete)
    box("Tower", (14, 14, 28), (0, 0, 18), glass)
    for i in range(1, 8):
        box(f"Slab{i}", (14.6, 14.6, 0.35), (0, 0, 4 + i * 3.5), concrete)
    # things that only matter inside: shown from the "approach" stop on
    box("Table", (2.4, 1.2, 0.75), (0, 3, 0.58), wood, show_from="approach")
    box("Lamp", (0.4, 0.4, 0.4), (0, 3, 3.4), warm, show_from="approach")
    # neighbours: hidden once the camera is inside
    for i, (x, y, h) in enumerate([(-40, 30, 14), (38, 36, 20), (-46, -10, 10), (44, -6, 16)]):
        box(f"Context{i}", (16, 16, h), (x, y, h / 2), grey, hide_from="inside")
    # a door that opens between "approach" and "door": hinge empty + leaf
    hinge = bpy.data.objects.new("DoorHinge", None); sc.collection.objects.link(hinge); hinge.location = (-1, -6.85, 0)
    leaf = box("DoorLeaf", (2, 0.08, 2.4), (1, 0, 1.2), wood); leaf.parent = hinge
    hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert("rotation_euler", frame=180)
    hinge.rotation_euler = (0, 0, math.radians(-100)); hinge.keyframe_insert("rotation_euler", frame=235)
    # camera on a Track To target; both animated
    cam_data = bpy.data.cameras.new("HeroCam"); cam_data.lens = 28; cam_data.sensor_fit = 'VERTICAL'; cam_data.sensor_height = 24
    cam = bpy.data.objects.new("HeroCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
    tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, pos, look in [(1, (46, -52, 26), (0, 0, 14)), (60, (0, -70, 22), (0, 0, 14)), (100, (-46, -50, 16), (0, 0, 13)),
                         (130, (-46, -50, 16), (0, 0, 13)), (180, (0, -32, 5), (0, 0, 4)), (240, (0, -9, 1.7), (0, 2, 1.6)),
                         (300, (0, -1, 1.7), (0, 6, 1.6))]:
        cam.location = pos; cam.keyframe_insert("location", frame=f)
        tgt.location = look; tgt.keyframe_insert("location", frame=f)
    for name, f in [("hero", 1), ("around", 100), ("approach", 180), ("door", 240), ("inside", 300)]:
        sc.timeline_markers.new(name, frame=f)
    # light for the stills only (lamps are not exported unless --lights)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3; sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.83, 0.9, 1)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12


def render_stills(out, markers, width):
    sc = bpy.context.scene; r = sc.render
    keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.frame_current)
    aspect = r.resolution_x / r.resolution_y
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width / aspect), 100
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 85
    try:
        for m in markers:
            sc.frame_set(m.frame); r.filepath = os.path.join(out, "stills", m.name + ".jpg")
            bpy.ops.render.render(write_still=True)
        print(f"[scroll-scene] rendered {len(markers)} stills at {width}x{r.resolution_y} into {os.path.join(out, 'stills')}")
    except Exception as e:
        print(f"[scroll-scene] WARNING: stills not rendered ({e}). Render them from the Blender window instead.")
    finally:
        r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = keep[:4]; sc.frame_set(keep[4])


# ----------------------------------------------------------------------------- checks
def is_animated(obj):
    o = obj
    while o:
        if o.animation_data and (o.animation_data.action or o.animation_data.nla_tracks or o.animation_data.drivers):
            return True
        for c in o.constraints:
            t = getattr(c, "target", None)
            if t and is_animated(t): return True
        o = o.parent
    return False


def triangles(depsgraph, objs):
    n = 0
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(depsgraph); me = ev.to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons); ev.to_mesh_clear()
    return n


def main():
    a = parse_args()
    if a.demo: build_demo()
    sc = bpy.context.scene
    problems, warnings = [], []
    cam = sc.camera
    if cam is None or cam.type != 'CAMERA':
        problems.append("The scene has no active camera. Set one (Scene properties > Camera).")
    elif not is_animated(cam):
        problems.append(f"Camera '{cam.name}' is not animated: key its position along the timeline (or its Track To target).")
    markers = sorted(sc.timeline_markers, key=lambda m: m.frame)
    if len(markers) < 2:
        problems.append("Add timeline markers (M in the timeline), one per content stop, e.g. hero, around, inside.")
    names = [m.name for m in markers]
    for n in names:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", n):
            warnings.append(f"Marker '{n}': use lower-case letters, digits, - and _ (it becomes data-stop=\"{n}\" in the HTML).")
    if len(set(names)) != len(names): problems.append("Two markers share a name.")
    for m in markers:
        if not sc.frame_start <= m.frame <= sc.frame_end:
            warnings.append(f"Marker '{m.name}' (frame {m.frame}) is outside the frame range {sc.frame_start}-{sc.frame_end}.")
    if markers and markers[0].frame != sc.frame_start:
        warnings.append(f"The first marker is at frame {markers[0].frame}, the range starts at {sc.frame_start}: the hero stop should sit on the first frame.")
    if cam and cam.type == 'CAMERA':
        d = cam.data
        if d.animation_data and d.animation_data.action:
            warnings.append("The camera's lens/FOV is animated: glTF does not carry that. Move the camera instead (dolly), or change FOV in code.")
        if d.type != 'PERSP': warnings.append("The camera is not perspective.")
        if d.dof.use_dof: warnings.append("Depth of field is on in Blender; it is not exported (add it as a post effect only if the budget allows).")
    objs = [o for o in (bpy.context.selected_objects if a.selected else sc.objects) if o.visible_get() or a.selected]
    dg = bpy.context.evaluated_depsgraph_get()
    tris = triangles(dg, objs)
    meshes = [o for o in objs if o.type == 'MESH']
    mats = {s.material.name for o in meshes for s in o.material_slots if s.material}
    stop_names = set(names)
    for o in objs:
        for key in ("show_from", "hide_from"):
            if key in o.keys() and str(o[key]) not in stop_names:
                warnings.append(f"Object '{o.name}': {key}=\"{o[key]}\" is not a marker name.")
    big = [(i.name, i.size[0], i.size[1]) for i in bpy.data.images if i.size[0] > 2048 or i.size[1] > 2048]
    for n, w, h in big: warnings.append(f"Texture '{n}' is {w}x{h}: 2048 is plenty for a hero; larger ones cost download and GPU memory.")
    print(f"\n[scroll-scene] camera: {cam.name if cam else '-'}   frames {sc.frame_start}-{sc.frame_end} @ {sc.render.fps} fps")
    print(f"[scroll-scene] stops: {', '.join(f'{m.name}@{m.frame}' for m in markers) or '-'}")
    print(f"[scroll-scene] {len(meshes)} mesh objects, {tris:,} triangles, {len(mats)} materials")
    if tris > 300_000: warnings.append(f"{tris:,} triangles: aim for under ~150k (300k at most) for a hero that must run on phones. Decimate or split far/near.")
    if len(meshes) > 150: warnings.append(f"{len(meshes)} mesh objects: each one with its own material is a draw call. Join static meshes that share a material.")
    for w in warnings: print("[scroll-scene] WARNING:", w)
    for p in problems: print("[scroll-scene] PROBLEM:", p)
    if problems:
        if globals().get("ARGS") is None: sys.exit(1)
        raise RuntimeError("; ".join(problems))
    if a.no_export: return

    os.makedirs(a.out, exist_ok=True)
    glb = os.path.join(a.out, a.name + ".glb")
    if a.selected and cam: cam.select_set(True)
    kw = dict(filepath=glb, export_format='GLB', export_yup=True, export_apply=True, export_cameras=True, export_extras=True,
              export_lights=a.lights, use_selection=a.selected, use_visible=not a.selected,
              export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False,
              export_frame_range=True, export_anim_slide_to_zero=True, export_force_sampling=True, export_bake_animation=True,
              export_optimize_animation_size=True, export_draco_mesh_compression_enable=a.draco)
    if a.webp: kw["export_image_format"] = 'WEBP'
    valid = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
    dropped = [k for k in kw if k not in valid]
    for k in dropped: print(f"[scroll-scene] note: this Blender has no exporter option '{k}', skipped"); kw.pop(k)
    bpy.ops.export_scene.gltf(**kw)

    span = max(1, sc.frame_end - sc.frame_start)
    d = cam.data
    aspect = sc.render.resolution_x / sc.render.resolution_y
    yfov = 2 * math.atan(math.tan(d.angle / 2) / aspect) if (d.sensor_fit == 'HORIZONTAL' or (d.sensor_fit == 'AUTO' and aspect >= 1)) else d.angle
    stops = {"version": 1, "glb": os.path.basename(glb), "fps": sc.render.fps, "frame_start": sc.frame_start, "frame_end": sc.frame_end,
             "duration": span / sc.render.fps, "camera": {"name": cam.name, "yfov_deg": round(math.degrees(yfov), 3), "aspect": round(aspect, 4)},
             "stops": [{"name": m.name, "frame": m.frame, "t": round((min(max(m.frame, sc.frame_start), sc.frame_end) - sc.frame_start) / span, 5)} for m in markers]}
    with open(os.path.join(a.out, "stops.json"), "w") as f: json.dump(stops, f, indent=1)
    print(f"[scroll-scene] wrote {glb} ({os.path.getsize(glb) / 1e6:.2f} MB) and stops.json ({len(markers)} stops, {stops['duration']:.2f} s)")
    if a.stills: render_stills(a.out, markers, a.stills_width)


main()
