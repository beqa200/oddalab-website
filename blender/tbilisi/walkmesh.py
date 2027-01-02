"""The home as plain triangles, for the page where the visitor walks by themselves: everything inside the walls and on the balconies, as it stands in the scene.
Usage: walkmesh.py <scene.blend> <out.npz>     then walkmesh_pack.py makes it small. Window panes are left out: one looks through them."""
import sys, numpy as np, bpy
blend, out = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=blend)
LO, HI = np.array((-26.3, -2.15, 28.45)), np.array((-3.90, 11.20, 32.05)); SKIP = ('glass', 'jet')
KIND = dict(opal=1, sheer=2)                             # the balls of the lamps, and curtains one sees through: the page draws these in a way of their own
dg = bpy.context.evaluated_depsgraph_get(); P, T, O, K, names, n, seen = [], [], [], [], [], 0, {}
for i in dg.object_instances:
    o = i.object
    if o.type != 'MESH' or o.hide_render: continue
    M = np.array(i.matrix_world); c = M[:3, 3]
    if np.any(c < LO - 60) or np.any(c > HI + 60): continue
    B = np.array(o.bound_box) @ M[:3, :3].T + c
    if np.any(B.min(0) > HI) or np.any(B.max(0) < LO): continue
    k = o.data.name_full if hasattr(o.data, 'name_full') else o.data.name
    if k not in seen:
        me = o.data; me.calc_loop_triangles(); v = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); t = np.zeros(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); m = np.zeros(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', m)
        bad = [j for j, x in enumerate(me.materials) if x and x.name.split('.')[0] in SKIP]; ok = ~np.isin(m, bad); g = np.array([KIND.get(x.name.split('.')[0].split('_')[0], 0) if x else 0 for x in me.materials] or [0]); seen[k] = (v.reshape(-1, 3).astype('f8'), t.reshape(-1, 3)[ok], g[np.clip(m, 0, len(g) - 1)][ok])
    v, t, g = seen[k]
    if not len(t): continue
    w = v @ M[:3, :3].T + c; q = w[t]; keep = np.all(q.min(1) < HI, 1) & np.all(q.max(1) > LO, 1)
    if not keep.any(): continue
    K.append(g[keep]); t = t[keep]; u, t = np.unique(t, return_inverse=True); P.append(w[u].astype('f4')); T.append(t.reshape(-1, 3) + n); O.append(np.full(len(t.reshape(-1, 3)), len(names))); names.append(o.name); n += len(u)
P, T, O = np.concatenate(P), np.concatenate(T).astype('i4'), np.concatenate(O).astype('i4'); np.savez(out, P=P, T=T, O=O, K=np.concatenate(K).astype('u1'), names=np.array(names)); print('things', len(names), 'points', len(P), 'triangles', len(T))
c = np.bincount(O); [print(c[j], names[j]) for j in np.argsort(-c)[:14]]
