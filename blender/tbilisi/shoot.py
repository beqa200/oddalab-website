"""Opens the scene and renders the pictures it is given. Usage: shoot.py <scene.blend> <shots.json> <out dir> [key=value ...]
It takes over the sky, sun, lamps and render settings of ../src/cine.py and adds what this scene needs; pictures of the film (they say where they are: 's')
get their movement from act.py."""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'src')]
if not any(a.startswith('room=') for a in sys.argv): sys.argv.append('room=0')
import stage
def move(f):
    if 's' not in f: return
    import act
    if not act.ST: act.setup()
    act.apply(f)
def distances(f, p):
    """How far away everything is, at five eighths of the size and without the panes of the windows: one clean ray for every point."""
    import bpy; sc = bpy.context.scene; r, c = sc.render, sc.cycles; path = r.filepath; Q = ('samples', 1), ('use_adaptive_sampling', False), ('use_denoising', False), ('filter_width', .01), ('max_bounces', 0); old = [(k, getattr(c, k)) for k, _ in Q]; was = []
    for m in bpy.data.materials:
        if m.name.split('.')[0] in ('glass', 'tumbler', 'jet'): t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); was.append((t, o, o.inputs[0].links[0].from_socket)); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], o.inputs[0])
    for k, v in Q: setattr(c, k, v)
    r.resolution_x, r.resolution_y = f['w'] * 5 // 8, f['h'] * 5 // 8; r.filepath = p[:-4] + '.part2'; bpy.ops.render.render(write_still=True); q = r.filepath; os.replace(q if os.path.exists(q) else q + '.exr', p[:-4] + '.far')
    for k, v in old: setattr(c, k, v)
    for t, o, b in was: t.links.new(b, o.inputs[0])
    r.filepath = path
def passes(f, p):
    """The dandelion and its seeds are rendered on their own, with many samples and without the denoiser, which would smear hairs this fine. Everything
    else is a holdout in that pass: it covers what is behind it and costs next to nothing. The room gets its own clean picture. look.py lays one over the other."""
    import bpy; go = lambda: bpy.ops.render.render(write_still=True); fly = None
    if f.get('pano'): go(); return f.get('far') and distances(f, p)
    if 's' in f: import act; fly = act.flying(f)
    if not fly: return go()
    O, (x0, y0, x1, y1), far = fly; cam = bpy.context.scene.camera.data; end = cam.clip_end; bounce = 'max_bounces', 'diffuse_bounces', 'glossy_bounces', 'transmission_bounces'; sc = bpy.context.scene; r, c = sc.render, sc.cycles; path = r.filepath; keep = c.samples, c.adaptive_threshold, c.adaptive_min_samples, c.use_denoising, *(getattr(c, k) for k in bounce)
    for o in O: o.hide_render = True
    go(); rest = [o for o in bpy.data.objects if o not in O and not o.name.startswith(act.OWN) and not o.is_holdout and o.type != 'LIGHT']
    for o in O: o.hide_render = False
    for o in rest: o.is_holdout = True
    r.film_transparent = True; r.use_border = r.use_crop_to_border = True; W, H = f['w'], f['h']; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + .5) / W, (x1 + .5) / W, (H - y1 + .5) / H, (H - y0 + .5) / H
    c.samples = f.get('fly', 128); c.adaptive_threshold = .006; c.adaptive_min_samples = 64; c.use_denoising = False; cam.clip_end = far      # what is behind the last seed need not even be looked for
    for k, v in zip(bounce, (3, 2, 1, 2)): setattr(c, k, v)
    r.filepath = p[:-4] + '.part2'; go()
    q = r.filepath; os.replace(q if os.path.exists(q) else q + '.exr', p[:-4] + '.fly'); f['flybox'] = [x0, y0, x1, y1]; json.dump(f, open(p[:-4] + '.json', 'w'))
    for o in rest: o.is_holdout = False
    r.film_transparent = r.use_border = r.use_crop_to_border = False; r.filepath = path; c.samples, c.adaptive_threshold, c.adaptive_min_samples, c.use_denoising = keep[:4]; cam.clip_end = end
    for k, v in zip(bounce, keep[4:]): setattr(c, k, v)
stage.S['room'] = True; stage.S['shoot'] = passes; stage.apply = move
exec(compile(open(os.path.join(HERE, '..', 'src', 'cine.py')).read(), 'cine.py', 'exec'))
