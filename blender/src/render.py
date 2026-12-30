"""Renders frames of the scene to linear EXR (colour, and depth without the glass).
Usage: render.py <scene.blend> <frames.json> <out dir> [key=value ...]
frames.json: a list of {name, pos, look | rot, fov, dusk 0..1, lamps, sun, w, h, spp}"""
import sys, os, json, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
A = os.environ.get('ASSETS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets') + '/hdri/'; blend, frames, out = sys.argv[1:4]; opt = dict(a.split('=') for a in sys.argv[4:]); t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; os.makedirs(out, exist_ok=True)
if opt.get('stage'): import stage; getattr(stage, opt['stage'])(); print(f'stage {time.time() - t0:.0f}s', flush=True)
# ---------- sky: the same hills at sunset and at dusk ----------
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); nn = lambda k, **kw: (lambda x: [setattr(x, a, b) for a, b in kw.items()] and x or x)(t.nodes.new('ShaderNode' + k)); L = t.links.new
def env(name, res):
    e = nn('TexEnvironment'); e.image = bpy.data.images.load(f'{A}{name}_{res}.exr'); m = nn('Mapping'); m.inputs['Rotation'].default_value[2] = math.radians(8.5); L(nn('TexCoord').outputs['Generated'], m.inputs[0]); L(m.outputs[0], e.inputs[0]); return e.outputs[0]
def clamp(c, k):
    v = nn('VectorMath', operation='MINIMUM'); L(c, v.inputs[0]); v.inputs[1].default_value = (k, k, k); return v.outputs[0]
def gain(c, g):
    v = nn('VectorMath', operation='MULTIPLY'); L(c, v.inputs[0]); v.inputs[1].default_value = g; return v.outputs[0]
sets = [('kiara_2_sunrise', 30, (1.06, 1.0, .92)), ('kiara_1_dawn', 60, (.26, .27, .27))]; bgs = []; mixf = []
for res in ('2k', opt.get('bg', '8k')):
    a, b = [gain(clamp(env(n, res), k), g) for n, k, g in sets]; m = nn('Mix', data_type='RGBA'); L(a, m.inputs[6]); L(b, m.inputs[7]); mixf.append(m.inputs[0]); g = nn('Background'); L(m.outputs[2], g.inputs[0]); bgs.append(g)
lp = nn('LightPath'); ms = nn('MixShader'); L(lp.outputs['Is Camera Ray'], ms.inputs[0]); L(bgs[0].outputs[0], ms.inputs[1]); L(bgs[1].outputs[0], ms.inputs[2]); L(ms.outputs[0], nn('OutputWorld').inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
sd = bpy.data.lights.new('sun', 'SUN'); sd.angle = math.radians(.9); so = bpy.data.objects.new('sun', sd); so.visible_glossy = False; sc.collection.objects.link(so)
def sun(k, elev, az=-51.1):
    e, a = math.radians(elev), math.radians(az); d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sd.energy = k; w_ = max(0, min(1, (elev - 2) / 12)); sd.color = (1, .52 + .25 * w_, .22 + .33 * w_); so.hide_render = k <= 0
lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.get('group') == 'lamps']; base = {o.name: o.data.energy for o in lamps}; em = [(m, m['lamp']) for m in bpy.data.materials if 'lamp' in m]
def dim(k):
    for o in lamps: o.data.energy = base[o.name] * k
    for m, b in em:
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': n.inputs['Strength'].default_value = b * (.12 + .88 * k)
# ---------- glass from outside: the sky it mirrors is worked out, not sampled, so every pane is free of noise ----------
gl = bpy.data.materials['glass']; w_t, w_L = t, L; t = gl.node_tree; L = t.links.new; go = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); old = go.inputs[0].links[0].from_socket
def m2(op, a, b=None, c=None, clampit=False):
    x = nn('Math', operation=op, use_clamp=clampit)
    for i, v in enumerate((a, b, c)):
        if v is not None: L(v, x.inputs[i]) if hasattr(v, 'links') else setattr(x.inputs[i], 'default_value', v)
    return x.outputs[0]
ge = nn('NewGeometry'); neg = nn('VectorMath', operation='SCALE'); neg.inputs['Scale'].default_value = -1; L(ge.outputs['Incoming'], neg.inputs[0]); rf = nn('VectorMath', operation='REFLECT'); L(neg.outputs[0], rf.inputs[0]); L(ge.outputs['Normal'], rf.inputs[1])
def envr(name):
    e = nn('TexEnvironment'); e.image = bpy.data.images.load(f'{A}{name}_2k.exr', check_existing=True); m = nn('Mapping'); m.inputs['Rotation'].default_value[2] = math.radians(8.5); L(rf.outputs[0], m.inputs[0]); L(m.outputs[0], e.inputs[0]); return e.outputs[0]
a, b = [gain(clamp(envr(n), min(k, 6)), g) for n, k, g in sets]; m = nn('Mix', data_type='RGBA'); L(a, m.inputs[6]); L(b, m.inputs[7]); mixf.append(m.inputs[0]); hs = nn('HueSaturation'); hs.inputs['Saturation'].default_value = .6; L(m.outputs[2], hs.inputs['Color'])
rc = nn('Raycast'); L(ge.outputs['Position'], rc.inputs['Position']); L(rf.outputs[0], rc.inputs['Direction']); rc.inputs['Length'].default_value = 400; dk = nn('Mix', data_type='RGBA'); dk.inputs[6].default_value = (.075, .07, .04, 1); dk.inputs[7].default_value = (.008, .008, .007, 1); mixf.append(dk.inputs[0]); hm = nn('Mix', data_type='RGBA'); L(rc.outputs['Is Hit'], hm.inputs[0]); L(hs.outputs[0], hm.inputs[6]); L(dk.outputs[2], hm.inputs[7])
lw = nn('LayerWeight'); lw.inputs[0].default_value = .5; fr_ = m2('MULTIPLY_ADD', m2('POWER', lw.outputs[1], 5), 1 - .075, .075); rays = nn('LightPath'); seen = m2('ADD', rays.outputs['Is Camera Ray'], rays.outputs['Is Glossy Ray'], clampit=True); f_ = m2('MULTIPLY', fr_, seen)
em_ = nn('Emission'); L(hm.outputs[2], em_.inputs[0]); L(f_, em_.inputs[1]); tr = nn('BsdfTransparent'); cc = nn('Mix', data_type='RGBA'); L(f_, cc.inputs[0]); cc.inputs[6].default_value = (.965, .965, .95, 1); cc.inputs[7].default_value = (0, 0, 0, 1); L(cc.outputs[2], tr.inputs[0]); ad = nn('AddShader'); L(tr.outputs[0], ad.inputs[0]); L(em_.outputs[0], ad.inputs[1])
mx = nn('MixShader'); L(ad.outputs[0], mx.inputs[1]); L(old, mx.inputs[2]); L(mx.outputs[0], go.inputs[0]); gl.cycles.emission_sampling = 'NONE'; inside = mx.inputs[0]; t, L = w_t, w_L
# ---------- renderer ----------
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_adaptive_sampling = True; c.adaptive_threshold = float(opt.get('noise', .035)); c.adaptive_min_samples = 12; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = opt.get('prefilter', 'ACCURATE'); c.denoising_quality = 'HIGH'
c.max_bounces = 10; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = 1.0; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_light_tree = True; c.light_sampling_threshold = .01; c.debug_use_spatial_splits = False
sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(opt.get('threads', 4)); sc.render.film_transparent = False; c.film_exposure = 1; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
vl = bpy.context.view_layer; vl.use_pass_z = True; vl.use_pass_mist = True; ms_ = w.mist_settings; ms_.start = 8; ms_.depth = 392; ms_.falloff = 'LINEAR'; [vl.aovs.add() for _ in range(1)]; vl.aovs[-1].name = 'mirror'; vl.aovs[-1].type = 'VALUE'; [vl.update_render_passes() if hasattr(vl, 'update_render_passes') else None]; st = sc.render.image_settings; st.media_type = 'MULTI_LAYER_IMAGE'; st.file_format = 'OPEN_EXR_MULTILAYER'; st.color_depth = '16'; st.exr_codec = 'DWAA' if opt.get('dwa', '1') == '1' else 'ZIP'
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'HORIZONTAL'; cam.clip_start = .03; cam.clip_end = 40000
bpy.context.preferences.edit.use_global_undo = False
for i, f in enumerate(json.load(open(frames))):
    p = f'{out}/{f["name"]}.exr'
    if os.path.exists(p) and opt.get('force') != '1': continue
    t1 = time.time(); co.location = f['pos']
    if opt.get('stage'): stage.apply(f)
    if 'rot' in f: co.matrix_world = Matrix(f['rot'])
    else: co.rotation_euler = (Vector(f['look']) - Vector(f['pos'])).to_track_quat('-Z', 'Y').to_euler()
    if f.get('pano'):                                                              # everything round one point, for looking around in a room
        cam.type = 'PANO'; (cam if hasattr(cam, 'panorama_type') else cam.cycles).panorama_type = 'EQUIRECTANGULAR'; q_ = cam if hasattr(cam, 'longitude_min') else cam.cycles; q_.longitude_min, q_.longitude_max = f.get('lon', (-math.pi, math.pi))
        q_.latitude_min, q_.latitude_max = f.get('lat', (-math.pi / 2, math.pi / 2))
    elif f.get('ortho'): cam.type = 'ORTHO'; cam.ortho_scale = f['ortho']                     # a plan, seen from under the ceiling
    else: cam.type = 'PERSP'; cam.angle = math.radians(f.get('fov', 58))
    pass; cam.shift_y = f.get('shift', 0); sc.render.resolution_x, sc.render.resolution_y = f.get('w', 1600), f.get('h', 900); sc.render.resolution_percentage = int(opt.get('pct', 100)); c.samples = int(opt.get('spp', f.get('spp', 64)))
    d = f.get('dusk', 0); [setattr(m, 'default_value', d) for m in mixf]; sun(f.get('sun', 8 * (1 - d)), f.get('elev', 11)); dim(f.get('lamps', .5 + .5 * d)); yy = max(0, min(1, (f['pos'][1] + 12.5) / 3)); inside.default_value = yy * yy * (3 - 2 * yy)
    tmp = p[:-4] + '.part'; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); q = tmp if os.path.exists(tmp) else tmp + '.exr'; os.replace(q, p); print(f'{f["name"]} {time.time() - t1:.0f}s total {time.time() - t0:.0f}s', flush=True)
