"""Soft things, made by letting cloth fall: pillows blown up from two sheets, cushions, bed linen, throws, a towel on a hook.
Usage: cloth.py [names]   writes cloth/<name>.npz (vertices, faces, uv). The scene reads them, so this runs only when a shape changes."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'src')]
import bpy, numpy as np
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def mesh(name, V, F, UV=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def grid(w, d, n, k, z=0., r=None, rough=0.):
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-d / 2, d / 2, k), indexing='ij'); V = np.stack([x, y, np.full(x.shape, z)], -1).reshape(-1, 3)
    if rough: V[:, 2] += rough * (np.sin(V[:, 0] * 9 + r.uniform(0, 6)) * np.sin(V[:, 1] * 7 + r.uniform(0, 6)) + .5 * np.sin(V[:, 0] * 21 + V[:, 1] * 13 + r.uniform(0, 6)))
    F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]; return V, np.array(F), np.stack([(x + w / 2), (y + d / 2)], -1).reshape(-1, 2)
def solid(lo, hi, bev=.03, fric=12.):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); lo, hi = np.array(lo, 'f8'), np.array(hi, 'f8')
    for v in bm.verts: v.co = (np.array(v.co) + .5) * (hi - lo) + lo
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=4, profile=.5, affect='EDGES'); me = bpy.data.meshes.new('solid'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('solid', me); bpy.context.scene.collection.objects.link(o); hold(o, fric); return o
def hold(o, fric=12.): o.modifiers.new('c', 'COLLISION'); c = o.collision; c.thickness_outer = .006; c.cloth_friction = fric; c.damping = .5
def drop(o, frames=90, mass=.25, bend=.4, stretch=15, press=0., shrink=0., pin=None, self_=True, air=1., grav=1., q=8, keep=None):
    """Lets the cloth go and returns where its points come to rest."""
    sc = bpy.context.scene; m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = q; s.mass = mass; s.air_damping = air; s.tension_stiffness = s.compression_stiffness = stretch; s.shear_stiffness = stretch * .4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 8; s.bending_damping = .6; s.shrink_min = shrink; s.effector_weights.gravity = grav
    if press: s.use_pressure = True; s.uniform_pressure_force = press
    if pin is not None: g = o.vertex_groups.new(name='pin'); g.add([int(i) for i in pin], 1., 'REPLACE'); s.vertex_group_mass = 'pin'
    c = m.collision_settings; c.use_self_collision = self_; c.self_distance_min = .004; c.distance_min = .005; c.collision_quality = 3; sc.frame_start, sc.frame_end = 1, frames; m.point_cache.frame_start, m.point_cache.frame_end = 1, frames; out = None
    for f in range(1, frames + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; v = np.empty(len(e.vertices) * 3, 'f4'); e.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def save(name, V, F, UV, note=''):
    os.makedirs(HERE + '/cloth', exist_ok=True); np.savez_compressed(f'{HERE}/cloth/{name}.npz', v=np.asarray(V, 'f4'), f=np.asarray(F, 'i4'), uv=np.asarray(UV, 'f4')); lo, hi = V.min(0), V.max(0); print(name, len(V), 'points', np.round(hi - lo, 3), note, flush=True)
def bag(w, d, n, k, h=.0):
    """Two sheets with a common edge."""
    V, F, U = grid(w, d, n, k); i = np.arange(n * k).reshape(n, k); rim = np.zeros((n, k), bool); rim[[0, -1]] = True; rim[:, [0, -1]] = True; V2 = V.copy(); e = np.minimum(np.minimum(V[:, 0] + w / 2, w / 2 - V[:, 0]), np.minimum(V[:, 1] + d / 2, d / 2 - V[:, 1])); lift = h * np.clip(e / max(h, 1e-6), 0, 1) ** .5 if h else np.minimum(e * .15, .01); V[:, 2] += lift; V2[:, 2] -= lift; new = np.full(n * k, -1); new[rim.ravel()] = np.arange(n * k)[rim.ravel()]; q = np.where(~rim.ravel())[0]; new[q] = n * k + np.arange(len(q)); F2 = new[F][:, ::-1]; return np.r_[V, V2[q]], np.r_[F, F2], np.r_[U, U[q]]
def pillow(name, s=.52, press=9., seed=0, n=46, dent=False):
    scene(); r = np.random.default_rng(seed); V, F, U = bag(s, s * r.uniform(.96, 1.0), n, n); V[:, 2] += .003 * np.sin(V[:, 0] * 31 + seed) * np.sin(V[:, 1] * 27 + seed * 2); o = mesh(name, V, F); v = drop(o, 46, .22, .9, 22, press, -.02, grav=0.)
    save(name, v - (v.max(0) + v.min(0)) / 2, F, U)
def cushion(name, w, d, h, press=14., seed=0):
    """A sofa cushion: a box of cloth that is a little too large for what fills it."""
    import bmesh
    scene(); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = (v.co.x * w, v.co.y * d, v.co.z * h)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.018, segments=2, profile=.5, affect='EDGES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .016; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.array([v.co[:] for v in e.vertices]); F = [tuple(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o); r = np.random.default_rng(seed)
    V[:, 2] += .004 * np.sin(V[:, 0] * 14 + seed) * np.sin(V[:, 1] * 11 + seed); o = mesh(name, V, F); v = drop(o, 40, .3, 1.2, 26, press, -.035, grav=.25, self_=False, pin=np.where(V[:, 2] < -h / 2 + .012)[0]); save(name, v - (0, 0, v[:, 2].min()), F, np.zeros((len(v), 2)))
def bed():
    """The mattress is 2.02 by 1.80, its top at 0; x runs from the head to the foot. A blanket over it, turned back at the pillows, and a throw across the foot."""
    r = np.random.default_rng(5); scene(); solid((-1.03, -.90, -.34), (1.03, .90, 0), .07, 6); solid((-3, -3, -.9), (3, 3, -.55), .01); V, F, U = grid(1.62, 2.62, 70, 112, .06, r, .012); V[:, 0] += .30; o = mesh('blanket', V, F); v = drop(o, 60, .45, 2.2, 16, air=1.5, q=5); save('bed_blanket', v, F, U)
    scene(); b = mesh('b', v, F); s = b.modifiers.new('s', 'SOLIDIFY'); s.thickness = .02; hold(b, 20); V, F, U = grid(.62, 2.3, 36, 130, .10, r, .014); a = .10; V[:, :2] = V[:, :2] @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); V[:, 0] += .66; o = mesh('throw', V, F); v = drop(o, 60, .5, 1.2, 16, air=1.5, q=5); save('bed_throw', v, F, U)
def throw():
    """A throw over the arm of the sofa. The arm: 0.2 wide, its top at 0; the seat lies 0.14 lower on the +x side."""
    r = np.random.default_rng(7); scene(); solid((-.11, -.47, -.5), (.10, .46, 0), .06, 14); solid((.10, -.45, -.5), (1.2, .30, -.14), .05, 14); solid((-.10, .24, -.5), (1.2, .5, .22), .05, 14); solid((-3, -3, -.9), (3, 3, -.60), .01); V, F, U = grid(1.05, .62, 90, 54, .05, r, .010); a = .22; V[:, :2] = V[:, :2] @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); V[:, 0] += .13; V[:, 1] += -.10; o = mesh('throw', V, F); v = drop(o, 60, .4, .7, 14, air=1.5, q=5); save('sofa_throw', v, F, U)
def hang(name, w, h, pins, seed=0, squeeze=.45, n=46, k=64):
    """A towel or a scarf that hangs from a hook, or by its upper edge pushed together."""
    r = np.random.default_rng(seed); scene(); V, F, U = grid(w, h, n, k); V = np.stack([V[:, 0], .004 * np.sin(V[:, 0] * 40 + seed) + 0 * V[:, 0], V[:, 1] - h / 2], 1); top = V[:, 2] > -.001; u = V[:, 0] / w; V[:, 1] += .02 * np.sin(u * 2 * np.pi * pins) * np.clip(1 + V[:, 2] / h, 0, 1); V[:, 0] *= np.interp(V[:, 2], (-h, 0), (1, squeeze)); solid((-1, .055, -2), (1, .12, .3), .01, 5); o = mesh(name, V, F); v = drop(o, 50, .3, .35, 12, pin=np.where(top)[0], air=2.); save(name, v, F, U)
def apron(name='coat', seed=3):
    """A heavy linen coat, seen only as a long soft shape on its hook: a wide sheet folded round the hook."""
    hang(name, .95, 1.02, 3, seed, .22, 60, 62)
JOBS = dict(pillow_a=lambda: pillow('pillow_a', .52, 3.6, 1), pillow_b=lambda: pillow('pillow_b', .50, 3.0, 2), pillow_c=lambda: pillow('pillow_c', .56, 4.4, 3), bedpillow=lambda: pillow('bedpillow', .66, 2.6, 4, 52), seat=lambda: cushion('seat', .79, .78, .185, 5, 1), back=lambda: cushion('back', .79, .50, .19, 6, 2), bed=bed, throw=throw, towel=lambda: hang('towel', .46, .62, 2, 1, .5), towel2=lambda: hang('towel2', .40, .55, 2, 5, .16), coat=apron)
if __name__ == '__main__':
    for k in (sys.argv[1:] or JOBS): JOBS[k]()
