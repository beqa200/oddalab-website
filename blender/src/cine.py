"""The camera of the film: opens the scene once, then renders the frames it is given to linear EXR.
Usage: cine.py <scene.blend> <frames.json | a folder to watch> <out dir> [key=value ...]
A frame: {name, pos, look | rot, fov, focus, fstop, sky, skyrot, skygain, sun, az, elev, warm, lamps, state, shift, w, h, spp, only}"""
import sys, os, json, math, time, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
A = os.environ.get('ASSETS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets') + '/hdri/'; blend, frames, out = sys.argv[1:4]; opt = dict(a.split('=') for a in sys.argv[4:]); t0 = time.time(); os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
import stage
if opt.get('room', '1') == '1' and 'apartment' in bpy.data.objects: stage.room()
print(f'open {time.time() - t0:.0f}s', flush=True)
# ---------- sky: one picture for what the camera and the water see, a soft-capped one for light ----------
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); L = t.links.new
def nn(k, **kw):
    x = t.nodes.new('ShaderNode' + k); [setattr(x, a, b) for a, b in kw.items()]; return x
mp = nn('Mapping'); L(nn('TexCoord').outputs['Generated'], mp.inputs[0]); SK = []
for cap in (18, 60):
    e = nn('TexEnvironment'); L(mp.outputs[0], e.inputs[0]); c = nn('VectorMath', operation='MINIMUM'); L(e.outputs[0], c.inputs[0]); c.inputs[1].default_value = (cap,) * 3; g = nn('VectorMath', operation='MULTIPLY'); L(c.outputs[0], g.inputs[0]); hs = nn('HueSaturation'); L(g.outputs[0], hs.inputs['Color']); b = nn('Background'); hz_ = nn('VectorMath', operation='MULTIPLY'); L(hs.outputs[0], hz_.inputs[0]); L(hz_.outputs[0], b.inputs[0]); SK.append((e, g, b, hs, hz_))
lp = nn('LightPath'); ms = nn('MixShader'); mx = nn('Math', operation='MAXIMUM'); L(lp.outputs['Is Camera Ray'], mx.inputs[0]); L(lp.outputs['Is Glossy Ray'], mx.inputs[1]); L(mx.outputs[0], ms.inputs[0]); L(SK[0][2].outputs[0], ms.inputs[1]); L(SK[1][2].outputs[0], ms.inputs[2]); L(ms.outputs[0], nn('OutputWorld').inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
# the evening: low in the sky, and more so towards the sun, the colours burn
gv = nn('TexCoord').outputs['Generated']; dz = nn('SeparateXYZ'); L(gv, dz.inputs[0]); sdv = nn('VectorMath', operation='DOT_PRODUCT'); L(gv, sdv.inputs[0])
def mt(op, a, b=None, c=None, cl=False):
    x = nn('Math', operation=op, use_clamp=cl)
    for i, v in enumerate((a, b, c)):
        if v is not None: L(v, x.inputs[i]) if hasattr(v, 'links') else setattr(x.inputs[i], 'default_value', v)
    return x.outputs[0]
near = mt('POWER', mt('MULTIPLY_ADD', sdv.outputs['Value'], .5, .5, True), 2.0); low = mt('EXPONENT', mt('MULTIPLY', mt('MAXIMUM', dz.outputs[2], 0), -5.5)); amt = mt('MULTIPLY', mt('MULTIPLY', low, mt('MULTIPLY_ADD', near, .8, .2)), 1.0); burn = amt.node.inputs[1]
tm = nn('Mix', data_type='RGBA'); L(amt, tm.inputs[0]); tm.inputs[6].default_value = (1, 1, 1, 1); tm.inputs[7].default_value = (1.22, .60, .26, 1)
for q in SK: L(tm.outputs[2], q[4].inputs[1])
def sky(name, rot, gain, tint, sat):
    for (e, g, b, hs, _), res in zip(SK, ('2k', opt.get('bg', '8k'))):
        p = next((q for q in (f'{A}{name}_{res}.exr', f'{A}{name}_4k.exr', f'{A}{name}_2k.exr') if os.path.exists(q))); im = bpy.data.images.load(p, check_existing=True)
        if e.image != im: e.image = im
        g.inputs[1].default_value = tuple(gain * v for v in tint); hs.inputs['Saturation'].default_value = sat
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
sd = bpy.data.lights.new('sun', 'SUN'); sd.angle = math.radians(.8); so = bpy.data.objects.new('sun', sd); so.visible_glossy = False; sc.collection.objects.link(so)
def sun(k, elev, az, warm):
    e, a = math.radians(elev), math.radians(az); d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sd.energy = k; sdv.inputs[1].default_value = d; sd.color = (1, .74 - .30 * warm, .52 - .40 * warm); so.hide_render = k <= 0
lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.get('group') == 'lamps']; base = {o.name: o.data.energy for o in lamps}; em = [(m, m['lamp']) for m in bpy.data.materials if 'lamp' in m]
def dim(k, kw):
    for o in lamps: o.data.energy = base[o.name] * k * o.get('on', 1.)
    for m, b in em:
        f = kw if m.name.startswith(('rooms', 'shops')) else .12 + .88 * k * m.get('on', 1.)
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': n.inputs['Strength'].default_value = b * f
# ---------- renderer ----------
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_adaptive_sampling = True; c.adaptive_threshold = float(opt.get('noise', .02)); c.adaptive_min_samples = int(opt.get('minspp', 16)); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = opt.get('prefilter', 'ACCURATE'); c.denoising_quality = 'HIGH'
c.max_bounces = 9; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .6; c.sample_clamp_indirect = 5; c.sample_clamp_direct = 0; c.use_light_tree = True; c.light_sampling_threshold = .01
sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(opt.get('threads', os.cpu_count())); c.film_exposure = 1; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
vl = bpy.context.view_layer; vl.use_pass_z = True; vl.use_pass_mist = True; ms_ = w.mist_settings; ms_.start = 5; ms_.depth = 3000; ms_.falloff = 'LINEAR'; st = sc.render.image_settings; st.media_type = 'MULTI_LAYER_IMAGE'; st.file_format = 'OPEN_EXR_MULTILAYER'; st.color_depth = '16'; st.exr_codec = 'DWAA'
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.clip_start = .05; cam.clip_end = 40000; bpy.context.preferences.edit.use_global_undo = False
import numpy as np
from plan import APT, Y0
TREE = {}
def beams(f, p):
    """Where the low sun shines through the air of the room: walks along every line of sight and asks at each step whether the sun is seen from there. Glass and thin cloth do not count."""
    from mathutils.bvhtree import BVHTree
    if f['state'] not in TREE:
        V, F, n = [], [], 0
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.hide_render or not (o.name.startswith((f'floor{APT}', f'floor{APT + 1}', f'L{APT}_frame', 'ap_', 'raw_shell', 'curtains', 'slid_frame'))): continue
            me = o.data; v = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); V += v.reshape(-1, 3).tolist(); skip = {i for i, m in enumerate(me.materials) if m and m.name.split('.')[0] in ('glass', 'sheer')}; F += [[i + n for i in q.vertices] for q in me.polygons if q.material_index not in skip]; n += len(me.vertices)
        TREE[f['state']] = BVHTree.FromPolygons(V, F)
    T_ = TREE[f['state']]; T2 = None
    if f['state'] == 'build': import assemble; T2 = assemble.shade()                    # what flies through the light breaks it
    W, H, N_ = 256, round(256 * f['h'] / f['w']), 30; e, a = math.radians(f['elev']), math.radians(f['az']); s = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); mw = co.matrix_world.to_3x3(); tn = math.tan(math.radians(f['fov'] / 2)); o = Vector(f['pos']); out_ = np.zeros((H, W), 'f4'); r = np.random.default_rng(4); jt = r.random((H, W))
    for y in range(H):
        for x in range(W):
            d = (mw @ Vector((((x + .5) / W * 2 - 1) * tn, (1 - (y + .5) / H * 2) * tn * H / W, -1))).normalized(); z_ = min(T_.ray_cast(o, d, 14.)[3] or 14., 14.); st_ = z_ / N_; j = jt[y, x]; k = 0
            for i in range(N_):
                q = o + d * ((i + j) * st_)
                if q.y > Y0 and T_.ray_cast(q, s, 40.)[3] is None and (T2 is None or T2.ray_cast(q, s, 12.)[3] is None): k += 1
            out_[y, x] = k * st_
    np.save(p, out_)
D = dict(burn=.8, sky='belfast', skyrot=0, skygain=1, skytint=(1, 1, 1), skysat=1, sun=6, az=-51, elev=8, warm=.6, lamps=.8, rooms=1.0, state='full', fov=50, fstop=0, focus=30, w=960, h=540, spp=48)
def shoot(f):
    f = {**D, **f}; p = f'{out}/{f["name"]}.exr'
    if os.path.exists(p) and opt.get('force') != '1': return
    t1 = time.time(); co.location = f['pos']
    if 'rot' in f: co.matrix_world = Matrix(f['rot'])
    else: co.rotation_euler = (Vector(f['look']) - Vector(f['pos'])).to_track_quat('-Z', 'Y').to_euler()
    if f.get('pano'):                                   # everything round one point, for looking around
        cam.type = 'PANO'; q_ = cam if hasattr(cam, 'panorama_type') else cam.cycles; q_.panorama_type = 'EQUIRECTANGULAR'; q_ = cam if hasattr(cam, 'longitude_min') else cam.cycles; q_.longitude_min, q_.longitude_max = f['lon']; q_.latitude_min, q_.latitude_max = f['lat']
    else: cam.type = 'PERSP'; cam.angle = math.radians(f['fov'])
    pass; cam.shift_y = f.get('shift', 0); cam.dof.use_dof = f['fstop'] > 0
    if f['fstop'] > 0: cam.dof.focus_distance = f['focus']; cam.dof.aperture_fstop = f['fstop']; cam.dof.aperture_blades = 0
    if stage.S.get('room'): stage.apply(f)
    sc.render.resolution_x, sc.render.resolution_y = f['w'], f['h']; sc.render.resolution_percentage = int(opt.get('pct', 100)); c.samples = int(opt.get('spp', f['spp'])); sky(f['sky'], f['skyrot'], f['skygain'], f['skytint'], f['skysat']); burn.default_value = f['burn']; sun(f['sun'], f['elev'], f['az'], f['warm']); dim(f['lamps'], f['rooms'])
    tmp = p[:-4] + '.part'; sc.render.filepath = tmp; json.dump(f, open(p[:-4] + '.json', 'w')); c.seed = 7; stage.S.get('shoot', lambda f, p: bpy.ops.render.render(write_still=True))(f, p); q = tmp if os.path.exists(tmp) else tmp + '.exr'; os.replace(q, p); f.get('beams') and beams(f, p[:-4] + '.npy'); print(f'{f["name"]} {time.time() - t1:.0f}s total {time.time() - t0:.0f}s', flush=True)
if os.path.isdir(frames):                               # wait for work
    while not os.path.exists(frames + '/stop'):
        J = sorted(glob.glob(frames + '/*.json'), key=os.path.getmtime)
        if not J: time.sleep(.3); continue
        try: q = json.load(open(J[0])); os.remove(J[0]); [shoot(f) for f in (q if isinstance(q, list) else [q])]
        except Exception as e: print('ERR', repr(e), flush=True)
        print('idle', flush=True)
else:
    for f in json.load(open(frames)): shoot(f)
