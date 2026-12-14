"""OddaLab hero scene: a stepped residential building at dusk, one furnished apartment, and the scroll timeline.

Everything is generated from this script, so the scene can be rebuilt or edited without a hand-made .blend:

    python3 make_textures.py                                   (once: writes ./tex)
    python build_scene.py --out ../site/public/hero            (with the `bpy` module installed)
    blender -b -P build_scene.py -- --out ../site/public/hero  (with a normal Blender)

    --lm 1024 --spp 16     a quick draft bake, about five minutes on four cores
                           (default: --lm 2048 --spp 64, about forty minutes: the apartment and the facades
                           get 2048 px lightmaps, the rooms behind glass and the ground half that)
    --no-bake              geometry, cameras and export only, to check shapes and timing. The model comes out
                           unlit, and oddalab_hero.blend is overwritten: bake again before publishing.

What it does:
  1. builds the geometry, grouped so that each group is one mesh (few draw calls);
  2. places lamps and bakes the lighting with Cycles: four lightmaps for the architecture,
     and per-vertex light for the planting (trees are thousands of small leaf cards);
  3. saves oddalab_hero.blend, exports scene.glb + stops.json with the scroll-3d-building exporter,
     and writes lm-*.webp + lightmaps.json, which src/tour.js applies in the browser.

The camera path is in cameras.py. After changing it, recamera.py exports again without baking.
Then, in ../site:  npm run pack-model  (compresses scene.glb)  and  node tools/stills.mjs  (retakes the posters).

Units are metres, Z up. The building's long axis is X, the garden side faces -Y.
Timeline: 30 fps, one marker per content stop: hero, around, floors, plan, inside.
"""
import bpy, bmesh, math, random, sys, os, runpy, time, json, subprocess
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cameras
from cameras import F_HERO, F_INSIDE, F_END, MARKERS
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
opt = lambda name, default: argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(opt("--out", os.path.join(HERE, "..", "site", "public", "hero")))
LM, SPP, GAIN = int(opt("--lm", 2048)), int(opt("--spp", 64)), float(opt("--gain", 0.5))
BAKE, EXPORT = "--no-bake" not in argv, "--no-export" not in argv
T0 = time.time()
log = lambda *a: print(f"[build {time.time() - T0:6.1f}s]", *a, flush=True)

random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.unit_settings.system = 'METRIC'

# ------------------------------------------------------------------ dimensions
H, BASE, SLAB, NF = 3.2, 0.6, 0.35, 8          # storey height, podium height, slab thickness, storeys
WH = H - SLAB                                   # clear wall height
X_R, Y_F, Y_B, BALC = 16.0, -6.5, 6.5, 1.8      # right end, front line, back line, balcony depth
XL = [-20, -20, -20, -16, -12, -8, -4, 0]       # left edge of each storey: terraces step up to the tower
SAMPLE = 5                                      # the storey with the furnished apartment
LIFT_A, LIFT_B = 14.0, 21.0                     # how far storey 6 and storey 7 + roof rise in the exploded view
RD = 4.6                                        # depth of the rooms modelled behind the windows


def zf(i):
    return BASE + i * H


# ------------------------------------------------------------------ materials
IMG = {}


def image(name):
    if name not in IMG: IMG[name] = bpy.data.images.load(os.path.join(HERE, "tex", name))
    return IMG[name]


def mat(name, rgb, rough=0.85, tex=None, tile=1.0, turn=False, emit=None, strength=0.0, metallic=0.0, alpha=1.0, double=False, vlit=False):
    """A glTF-friendly material. tex: a tiling image multiplied by rgb; tile: metres per repeat; turn: grain along Y."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(tex)
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        nt.links.new(t.outputs["Color"], mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        if vlit:                                       # planting: leaf colour x light baked per vertex
            ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
            nt.links.new(ca.outputs["Color"], mix.inputs[7]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        else:
            mix.inputs[7].default_value = (*rgb, 1)
    elif vlit:
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = (*rgb, 1); nt.links.new(ca.outputs["Color"], mix.inputs[7]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
        b.inputs["Specular IOR Level"].default_value = 0.0        # glowing surfaces should not pick up reflections
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    m.use_backface_culling = not double
    m["tile"], m["turn"], m["tex"] = tile, turn, bool(tex)
    lm = nt.nodes.new("ShaderNodeTexImage"); lm.name = "LM"; nt.nodes.active = lm      # where the light is baked to
    return m


AQUA, WARM, INT = (0.0137, 0.658, 0.565), (1.0, 0.66, 0.38), (1.0, 0.80, 0.60)   # brand aqua #1FD4C6, an outdoor lamp amber, warm white indoors (linear RGB)
M = dict(
    # outside
    stone=mat("Stone", (0.80, 0.66, 0.50), 0.9, "stone.jpg", 3.0),
    soffit=mat("Soffit", (0.60, 0.38, 0.21), 0.6, "wood.jpg", 2.0),
    terrace=mat("Terrace", (0.58, 0.53, 0.46), 0.85, "paving.jpg", 2.4),
    base=mat("Base", (0.13, 0.12, 0.12), 0.8, "stone.jpg", 3.0),
    frame=mat("Frame", (0.030, 0.027, 0.025), 0.45),
    glass=mat("Glass", (0.045, 0.06, 0.08), 0.06, metallic=0.9, alpha=0.30, double=True),
    cap=mat("Cap", (0, 0, 0), 0.9, emit=(0.30, 0.31, 0.34), strength=1.0),
    # rooms behind the windows
    room_wall=mat("RoomWall", (0.78, 0.74, 0.68), 0.9),
    room_floor=mat("RoomFloor", (0.40, 0.27, 0.16), 0.6, "wood.jpg", 2.0),
    curtain=mat("Curtain", (0.80, 0.77, 0.70), 1.0, double=True),
    prop=mat("RoomFurniture", (0.12, 0.11, 0.11), 0.8),
    # site
    paving=mat("Paving", (0.56, 0.50, 0.43), 0.85, "paving.jpg", 2.4),
    kerb=mat("Kerb", (0.70, 0.62, 0.52), 0.85, "stone.jpg", 2.0),
    lawn=mat("Lawn", (1, 1, 1), 1.0, "grass.jpg", 5.0),
    soil=mat("Soil", (0.045, 0.035, 0.028), 1.0),
    hedge=mat("Hedge", (0.85, 0.95, 0.80), 1.0, "hedge.jpg", 1.3),
    plinth=mat("Plinth", (0.020, 0.022, 0.030), 0.5),
    leaves=mat("Leaves", (1, 1, 1), 1.0, "leaves.png", double=True, vlit=True),
    bark=mat("Bark", (0.16, 0.12, 0.09), 1.0, vlit=True),
    # light
    lamp=mat("Lamp", (0, 0, 0), 0.4, emit=(1.0, 0.72, 0.42), strength=3.2),
    shade=mat("Shade", (0, 0, 0), 0.6, emit=(1.0, 0.82, 0.60), strength=1.12, double=True),
    aqua=mat("AquaLine", (0, 0, 0), 0.5, emit=AQUA, strength=1.5),
    ring=mat("AquaRing", (0, 0, 0), 0.5, emit=AQUA, strength=0.7),
    # the furnished apartment
    wall_int=mat("WallInterior", (0.84, 0.83, 0.80), 0.9, "stone.jpg", 2.5),
    cut=mat("WallCut", (0, 0, 0), 0.9, emit=(0.86, 0.86, 0.84), strength=1.0),
    oak_floor=mat("OakFloor", (0.78, 0.60, 0.40), 0.5, "wood.jpg", 1.5),
    tile=mat("Tile", (0.62, 0.62, 0.62), 0.5, "paving.jpg", 1.2),
    plan_floor=mat("PlanFloor", (0.46, 0.46, 0.50), 0.9),
    dark=mat("FurnitureDark", (0.035, 0.035, 0.04), 0.45),
    fabric=mat("Fabric", (0.34, 0.35, 0.38), 1.0, "stone.jpg", 0.4),
    linen=mat("Linen", (0.80, 0.77, 0.72), 1.0, "stone.jpg", 0.5),
    oak=mat("Oak", (0.58, 0.40, 0.24), 0.55, "wood.jpg", 1.0),
    white=mat("White", (0.86, 0.86, 0.85), 0.35),
    rug=mat("Rug", (0.30, 0.33, 0.52), 1.0, "stone.jpg", 0.6),
    art=mat("Art", (0.20, 0.42, 0.62), 0.8),
)
NO_LIGHTMAP = ("Cap", "WallCut", "Lamp", "Shade", "AquaLine", "AquaRing", "Frame", "Glass", "Plinth", "Leaves", "Bark", "Skyline")


# ------------------------------------------------------------------ geometry batches (one mesh per group)
class Batch:
    """Collects boxes, quads and cards into one mesh: one draw call per material instead of one per object.
    lm: name of the lightmap this mesh is baked into. vlit: light is baked per vertex instead (planting)."""
    FACES = {"z": (3, 2, 1, 0), "Z": (4, 5, 6, 7), "y": (0, 1, 5, 4), "Y": (2, 3, 7, 6), "x": (3, 0, 4, 7), "X": (1, 2, 6, 5)}

    def __init__(self, name, lm=None, vlit=False):
        self.name, self.lm, self.vlit, self.bm, self.mats = name, lm, vlit, bmesh.new(), []
        self.uv = self.bm.loops.layers.uv.new("UV0"); self.fixed = self.bm.faces.layers.int.new("fixed_uv")

    def _mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def box(self, m, x0, y0, z0, x1, y1, z1, top=None, bottom=None, skip=""):
        """skip: faces to leave out, e.g. "z" = underside, "Z" = top. top/bottom: another material for that face."""
        (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
        v = [self.bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        out = []
        for k, idx in self.FACES.items():
            if k in skip: continue
            f = self.bm.faces.new([v[i] for i in idx]); out.append(f)
            f.material_index = self._mi(top if (k == "Z" and top) else bottom if (k == "z" and bottom) else m)
        return out

    def cbox(self, m, cx, cy, w, d, z0, h, **kw):
        return self.box(m, cx - w / 2, cy - d / 2, z0, cx + w / 2, cy + d / 2, z0 + h, **kw)

    def rbox(self, m, x0, y0, z0, x1, y1, z1, r=0.03, skip="z"):
        """A box with rounded edges, for upholstery."""
        faces = self.box(m, x0, y0, z0, x1, y1, z1, skip=skip)
        geom = list({e for f in faces for e in f.edges if len([g for g in e.link_faces if g in faces]) == 2})
        res = bmesh.ops.bevel(self.bm, geom=geom, offset=min(r, 0.45 * min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))), segments=2, profile=0.5, affect='EDGES')
        mi = self._mi(m)
        for f in res["faces"]: f.material_index = mi; f.smooth = True

    def inbox(self, mw, mf, mc, x0, y0, z0, x1, y1, z1, open_=""):
        """A room seen from inside: faces point inwards. open_: sides left out (the window side)."""
        v = [self.bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for k, idx in self.FACES.items():
            if k in open_: continue
            f = self.bm.faces.new([v[i] for i in reversed(idx)]); f.material_index = self._mi(mf if k == "z" else mc if k == "Z" else mw)

    def quad(self, m, pts, uvs=None, smooth=False):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts]); f.material_index = self._mi(m); f.smooth = smooth
        if uvs:
            f[self.fixed] = 1
            for l, c in zip(f.loops, uvs): l[self.uv].uv = c
        return f

    def ell(self, m, cx, cy, rx, ry, z0, z1, seg=40, side=None):
        """An elliptical island: a top face and a rim."""
        ring = [(cx + rx * math.cos(2 * math.pi * k / seg), cy + ry * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
        self.quad(m, [(x, y, z1) for x, y in ring])
        if z1 > z0:
            for k in range(seg):
                (ax, ay), (bx, by) = ring[k], ring[(k + 1) % seg]
                self.quad(side or m, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], smooth=True)

    def tube(self, m, p, q, r0, r1, seg=7):
        p, q = Vector(p), Vector(q); d = q - p
        mx = Matrix.Translation((p + q) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        res = bmesh.ops.create_cone(self.bm, cap_ends=False, segments=seg, radius1=r0, radius2=r1, depth=d.length, matrix=mx)
        mi = self._mi(m)
        for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = mi; f.smooth = True

    def card(self, m, c, size, n, cell, upright=False, hang=False):
        """A leaf card: a square facing n, textured with one of the four cells of leaves.png."""
        n = Vector(n).normalized(); c = Vector(c)
        if upright or hang:
            u = Vector((-n.y, n.x, 0)); u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0)); w = Vector((0, 0, 1))
        else:
            a = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
            u = n.cross(a).normalized(); w = n.cross(u)
            t = random.uniform(0, 6.283); u, w = u * math.cos(t) + w * math.sin(t), w * math.cos(t) - u * math.sin(t)
        h = size / 2
        if hang: c = c - w * h                           # the card hangs from c
        if upright: c = c + w * h                        # the card stands on c
        u0, v0 = (cell % 2) * 0.5, 0.5 - (cell // 2) * 0.5
        self.quad(m, [c - u * h - w * h, c + u * h - w * h, c + u * h + w * h, c - u * h + w * h],
                  [(u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 0.5), (u0, v0 + 0.5)])

    def finish(self, parent=None, **props):
        bm = self.bm
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.normal_update()
        for f in bm.faces:                               # world-space box projection: textures tile at real size
            if f[self.fixed]: continue
            m = self.mats[f.material_index]; s = 1.0 / m["tile"]; n = f.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for l in f.loops:
                p = l.vert.co
                a, b = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
                l[self.uv].uv = (b * s, a * s) if m["turn"] else (a * s, b * s)
        bm.faces.layers.int.remove(self.fixed)
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(self.name, me); sc.collection.objects.link(o)
        if parent: o.parent = parent
        if self.lm: o["lightmap"] = self.lm
        if self.vlit:
            o["vlit"] = 1
            ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca
            ca.data.foreach_set("color", np.ones(len(me.vertices) * 4, dtype=np.float32))
        for k, v in props.items(): o[k] = v
        return o


class Mirrored:
    """A batch seen in a mirror at x = c: lets the apartment be laid out once and flipped."""
    SWAP = str.maketrans("xX", "Xx")

    def __init__(self, b, c): self.b, self.c = b, c
    def X(self, x): return 2 * self.c - x
    def box(self, m, x0, y0, z0, x1, y1, z1, skip="", **kw): return self.b.box(m, self.X(x0), y0, z0, self.X(x1), y1, z1, skip=skip.translate(self.SWAP), **kw)
    def cbox(self, m, cx, cy, w, d, z0, h, **kw): return self.b.cbox(m, self.X(cx), cy, w, d, z0, h, **kw)
    def rbox(self, m, x0, y0, z0, x1, y1, z1, **kw): return self.b.rbox(m, self.X(x0), y0, z0, self.X(x1), y1, z1, **kw)
    def quad(self, m, pts, **kw): return self.b.quad(m, [(self.X(p[0]), p[1], p[2]) for p in reversed(pts)], **kw)
    def tube(self, m, p, q, r0, r1, **kw): return self.b.tube(m, (self.X(p[0]), p[1], p[2]), (self.X(q[0]), q[1], q[2]), r0, r1, **kw)


# every moving group gets the same set of meshes
class Group:
    def __init__(self, tag):
        self.shell, self.rooms = Batch(tag + "Shell", lm="shell"), Batch(tag + "Rooms", lm="rooms")
        self.glass, self.detail, self.glow = Batch(tag + "Glass"), Batch(tag + "Detail"), Batch(tag + "Glow")
        self.green = Batch(tag + "Planting", vlit=True)

    def finish(self, parent=None):
        return [b.finish(parent=parent) for b in (self.shell, self.rooms, self.glass, self.detail, self.glow, self.green) if len(b.bm.faces)]


G0, G6, G7 = Group("Building"), Group("Storey6"), Group("Storey7")
ground, apt = Batch("Ground", lm="ground"), Batch("Apartment", lm="apt")
apt_lid = Batch("ApartmentCeiling", lm="apt")
LIGHTS = []                                           # (kind, location, watts, colour, radius, aim) for the bake


def group(i):
    """Which group a storey (and the slab it stands on) belongs to."""
    return G0 if i <= SAMPLE else G6 if i == SAMPLE + 1 else G7


def lamp(loc, watts, colour=WARM, radius=0.25, spot=None, down=True):
    LIGHTS.append((loc, watts, colour, radius, spot, down))


# ------------------------------------------------------------------ planting
def rand_dir(up=0.0):
    while True:
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if 0.1 < v.length < 1: break
    v.normalize(); v.z = abs(v.z) * (1 - up) + up * (0.3 + abs(v.z)); return v.normalized()


def canopy(b, c, r, squash=0.8):
    for _ in range(int(16 + 30 * r * r)):                    # many small cards rather than a few large ones
        d = rand_dir(0.25); rad = r * random.uniform(0.35, 1.0)
        p = Vector(c) + Vector((d.x * rad, d.y * rad, d.z * rad * squash))
        nn = (d + 0.5 * rand_dir()).normalized()
        b.card(M["leaves"], p, random.uniform(0.9, 1.5), nn, random.choice((0, 0, 1)))


def tree(g, x, y, z, h=5.0, uplight=True):
    b = g.green; top = h * 0.52
    b.tube(M["bark"], (x, y, z), (x + random.uniform(-0.15, 0.15), y + random.uniform(-0.15, 0.15), z + top), 0.11 + h * 0.012, 0.07 + h * 0.006)
    blobs = []
    for k in range(random.randint(3, 4)):
        a = random.uniform(0, 6.283); reach = h * random.uniform(0.12, 0.24)
        q = (x + reach * math.cos(a), y + reach * math.sin(a), z + h * random.uniform(0.62, 0.86))
        b.tube(M["bark"], (x, y, z + top * random.uniform(0.75, 1.0)), q, 0.06, 0.025, seg=5); blobs.append(q)
    blobs.append((x, y, z + h * 0.9))
    for q in blobs: canopy(b, q, h * random.uniform(0.20, 0.27))
    if uplight:
        a = random.uniform(0, 6.283)
        for a in (a, a + 2.4):                               # two uplights in the planting under each tree
            lamp((x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), z + 0.15), 420 + 70 * h, (1.0, 0.76, 0.48), 0.08, spot=1.9, down=False)
            g.glow.cbox(M["lamp"], x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), 0.14, 0.14, z, 0.05, skip="z")


def shrub(g, x, y, z, r=0.5, kind=None):
    b = g.green; kind = kind or ("bloom" if random.random() < 0.22 else "leaf")
    if kind == "bloom":
        for _ in range(5):
            a = random.uniform(0, 6.283)
            b.card(M["leaves"], (x + random.uniform(-0.3, 0.3) * r, y + random.uniform(-0.3, 0.3) * r, z - 0.03), r * random.uniform(1.3, 1.8), (math.cos(a), math.sin(a), 0), 3, upright=True)
    else:
        for _ in range(7):
            d = rand_dir(0.5)
            b.card(M["leaves"], (x + d.x * r * 0.5, y + d.y * r * 0.5, z + r * (0.35 + 0.5 * d.z)), r * random.uniform(1.1, 1.5), d, random.choice((0, 1)))


def trailing(g, x, y, z, n_out, w=0.8):
    g.green.card(M["leaves"], (x, y, z), w * random.uniform(0.9, 1.5), n_out, 2, hang=True)


# ------------------------------------------------------------------ rooms behind the glass
CUT = False            # True while the sample storey is built: its walls get a flat "section cut" top, seen when the lid lifts
ROOM_LIGHT = {"warm": (420, (1.0, 0.62, 0.30)), "soft": (190, (1.0, 0.68, 0.38)), "cool": (300, (1.0, 0.82, 0.62)), "lobby": (1100, (1.0, 0.72, 0.44)), "off": None}


def room_state():
    r = random.random()
    return "warm" if r < 0.44 else "soft" if r < 0.68 else "cool" if r < 0.82 else "off"


def curtain(b, x0, x1, y, z0, z1):
    n = max(4, int((x1 - x0) / 0.09))
    pts = [(x0 + (x1 - x0) * k / n, y + (0.04 if k % 2 else -0.04)) for k in range(n + 1)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        b.quad(M["curtain"], [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], smooth=True)


def room(g, x0, x1, y0, y1, z, open_, state=None, props=True):
    """A lit box behind a window: floor, walls, ceiling, a lamp, and a few pieces of furniture as silhouettes."""
    state = state or room_state(); b = g.rooms
    b.inbox(M["room_wall"], M["room_floor"], M["room_wall"], x0, y0, z, x1, y1, z + WH, open_)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if ROOM_LIGHT[state]:
        w, col = ROOM_LIGHT[state]
        lamp((cx + random.uniform(-0.5, 0.5), cy + random.uniform(-0.4, 0.4), z + WH - 0.5), w * random.uniform(0.8, 1.2), col, 0.3)
    if not props or state == "lobby": return state
    deep = y1 - 0.32 if "y" in open_ else y0 + 0.32               # along the wall opposite the window
    if random.random() < 0.8:                                    # a sofa against a side wall
        side = random.choice((-1, 1)); sx = cx + side * ((x1 - x0) / 2 - 0.5)
        b.cbox(M["prop"], sx, cy, 0.9, 2.0, z, 0.42, skip="z"); b.cbox(M["prop"], sx + side * 0.36, cy, 0.18, 2.0, z + 0.42, 0.40, skip="z")
        b.cbox(M["curtain"], sx - side * 1.3, cy, 0.6, 1.0, z, 0.36, skip="z")
    if random.random() < 0.65:                                   # a sideboard with a table lamp
        b.cbox(M["prop"], cx, deep, 1.7, 0.42, z, 0.72, skip="z")
        if state != "off":
            lx = cx + random.uniform(-0.5, 0.5); g.glow.tube(M["shade"], (lx, deep, z + 0.84), (lx, deep, z + 1.08), 0.11, 0.08, seg=8)
    return state


def frame_box(g, *a):
    g.detail.box(M["frame"], *a, skip="" if CUT else "zZ")


def bay_front(g, a, w, z, state=None, rooms=True):
    """One 4 m bay of the garden front: a stone pier, floor-to-ceiling glazing, and the room behind it."""
    sk, top = ("z" if CUT else "zZ"), (M["cut"] if CUT else None)
    g.shell.box(M["stone"], a - 0.22, Y_F - 0.32, z, a + 0.22, Y_F, z + WH, skip=sk, top=top)
    x0, x1, y = a + 0.22, a + w - 0.22, Y_F - 0.10
    g.glass.quad(M["glass"], [(x0, y, z + 0.05), (x1, y, z + 0.05), (x1, y, z + WH - 0.10), (x0, y, z + WH - 0.10)])
    frame_box(g, x0, y - 0.06, z + WH - 0.10, x1, y + 0.06, z + WH); frame_box(g, x0, y - 0.06, z, x1, y + 0.06, z + 0.05)
    for k in (1, 2):
        xm = x0 + (x1 - x0) * k / 3; frame_box(g, xm - 0.025, y - 0.06, z + 0.05, xm + 0.025, y + 0.06, z + WH - 0.10)
    if not rooms: return
    st = room(g, a + 0.1, a + w - 0.1, Y_F - 0.02, Y_F + RD, z, "y", state)
    if st != "lobby" and random.random() < 0.6:
        for side in random.choice(((0,), (1,), (0, 1))):
            c0 = x0 + 0.05 if side == 0 else x1 - 0.05 - random.uniform(0.6, 1.1)
            curtain(g.rooms, c0, c0 + random.uniform(0.6, 1.1) if side == 0 else x1 - 0.05, Y_F + 0.22, z + 0.02, z + WH - 0.04)


def bay_back(g, a, w, z, rooms=True):
    """One bay of the street side: a wall with a wide window."""
    sk, top = ("z" if CUT else "zZ"), (M["cut"] if CUT else None)
    c, y0, y1 = a + w / 2, Y_B - 0.3, Y_B
    g.shell.box(M["stone"], a, y0, z, c - 1.3, y1, z + WH, skip=sk + "x", top=top); g.shell.box(M["stone"], c + 1.3, y0, z, a + w, y1, z + WH, skip=sk + "X", top=top)
    g.shell.box(M["stone"], c - 1.3, y0, z, c + 1.3, y1, z + 0.9, skip="zxX"); g.shell.box(M["stone"], c - 1.3, y0, z + 2.55, c + 1.3, y1, z + WH, skip=("" if CUT else "Z") + "xX", top=top)
    y = Y_B - 0.14
    g.glass.quad(M["glass"], [(c + 1.3, y, z + 0.9), (c - 1.3, y, z + 0.9), (c - 1.3, y, z + 2.55), (c + 1.3, y, z + 2.55)])
    for xa, xb, za, zb in [(c - 1.3, c + 1.3, 0.9, 0.95), (c - 1.3, c + 1.3, 2.5, 2.55), (c - 0.025, c + 0.025, 0.95, 2.5), (c - 1.3, c - 1.25, 0.95, 2.5), (c + 1.25, c + 1.3, 0.95, 2.5)]:
        g.detail.box(M["frame"], xa, y - 0.05, z + za, xb, y + 0.05, z + zb)
    if rooms: room(g, a + 0.1, a + w - 0.1, Y_B - RD, Y_B - 0.28, z, "Y")


def end_east(g, z, slot=True):
    """The gable: stone, with a glazed slot behind timber fins at the end of the corridor."""
    sk, top = ("z" if CUT else "zZ"), (M["cut"] if CUT else None)
    x0, x1 = X_R - 0.3, X_R
    if not slot:
        g.shell.box(M["stone"], X_R - 0.12, Y_F, z, X_R, Y_B, z + WH, skip=sk, top=top); return
    g.shell.box(M["stone"], x0, Y_F, z, x1, -1.3, z + WH, skip=sk); g.shell.box(M["stone"], x0, 1.3, z, x1, Y_B, z + WH, skip=sk)
    x = X_R - 0.14
    g.glass.quad(M["glass"], [(x, -1.3, z + 0.05), (x, 1.3, z + 0.05), (x, 1.3, z + WH - 0.1), (x, -1.3, z + WH - 0.1)])
    frame_box(g, x - 0.05, -1.3, z + WH - 0.1, x + 0.05, 1.3, z + WH); frame_box(g, x - 0.05, -1.3, z, x + 0.05, 1.3, z + 0.05)
    for k in range(6):
        y = -1.1 + k * 0.44; g.shell.box(M["soffit"], X_R - 0.04, y - 0.03, z, X_R + 0.22, y + 0.03, z + WH, skip="zZx")
    room(g, X_R - 4.3, X_R - 0.28, -1.3, 1.3, z, "X", random.choice(("soft", "warm", "soft", "cool")), props=False)


def end_west(g, xl, z, terrace, rooms=True):
    """Towards the next phase: a blank party wall low down, a glazed lounge door onto each roof terrace above."""
    sk, top = ("z" if CUT else "zZ"), (M["cut"] if CUT else None)
    if not terrace:
        g.shell.box(M["stone"], xl, Y_F, z, xl + 0.3, Y_B, z + WH, skip=sk + "X"); return
    g.shell.box(M["stone"], xl, Y_F, z, xl + 0.3, -1.6, z + WH, skip=sk, top=top); g.shell.box(M["stone"], xl, 1.6, z, xl + 0.3, Y_B, z + WH, skip=sk, top=top)
    g.shell.box(M["stone"], xl, -1.6, z + 2.5, xl + 0.3, 1.6, z + WH, skip=("" if CUT else "Z") + "yY", top=top)
    x = xl + 0.14
    g.glass.quad(M["glass"], [(x, 1.6, z + 0.05), (x, -1.6, z + 0.05), (x, -1.6, z + 2.45), (x, 1.6, z + 2.45)])
    frame_box(g, x - 0.05, -1.6, z + 2.45, x + 0.05, 1.6, z + 2.5); frame_box(g, x - 0.05, -0.03, z, x + 0.05, 0.03, z + 2.45)
    if rooms: room(g, xl + 0.28, xl + 4.4, -1.6, 1.6, z, "x", random.choice(("warm", "soft")), props=False)


def disc(x, y, z, r, down=False, seg=10):
    pts = [(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)]
    return pts[::-1] if down else pts


def downlight(g, x, y, z, watts=190):
    lamp((x, y, z - 0.06), watts, WARM, 0.05, spot=2.3)
    g.glow.quad(M["lamp"], disc(x, y, z - 0.004, 0.06, down=True))


def balcony(g, x0, x1, z, covered_from, glass_only=False):
    """The balcony edge, bay by bay: a planted stone trough or a glass balustrade, and a downlight in the soffit."""
    yb = Y_F - BALC; n = max(1, round((x1 - x0) / 4)); w = (x1 - x0) / n
    for k in range(n):
        a = x0 + k * w
        if not glass_only and random.random() < 0.6:
            g.shell.box(M["stone"], a + 0.04, yb, z, a + w - 0.04, yb + 0.56, z + 0.80, skip="z")
            g.shell.box(M["hedge"], a + 0.14, yb + 0.09, z + 0.80, a + w - 0.14, yb + 0.47, z + 0.98, skip="z")
            for _ in range(int(w * 2.0)): shrub(g, random.uniform(a + 0.35, a + w - 0.35), yb + 0.28, z + 0.94, random.uniform(0.30, 0.48))
            for _ in range(random.randint(0, 3)): trailing(g, random.uniform(a + 0.5, a + w - 0.5), yb - 0.03, z + 0.9, (0, -1, 0))
        else:
            g.glass.quad(M["glass"], [(a + 0.05, yb + 0.06, z + 0.02), (a + w - 0.05, yb + 0.06, z + 0.02), (a + w - 0.05, yb + 0.06, z + 1.05), (a + 0.05, yb + 0.06, z + 1.05)])
            g.detail.box(M["frame"], a + 0.03, yb + 0.03, z + 1.05, a + w - 0.03, yb + 0.09, z + 1.09)
            for xx in (a + 0.05, a + w - 0.05): g.detail.box(M["frame"], xx - 0.02, yb + 0.04, z, xx + 0.02, yb + 0.08, z + 1.05, skip="zZ")
        if a + w / 2 > covered_from: downlight(g, a + w / 2, Y_F - BALC * 0.5, z + WH)
    g.shell.box(M["stone"], X_R + 0.1, yb, z, X_R + 0.3, Y_F, z + 1.0, skip="z")             # end screen


def slab(g, i):
    """The floor plate a storey stands on: only the parts that can be seen (balcony, eaves, terrace)."""
    z, xa, xl = zf(i), XL[i - 1] - 0.3, XL[i]
    g.shell.box(M["stone"], xa, Y_F - BALC, z - SLAB, X_R + 0.3, Y_F + 0.12, z, top=M["terrace"], bottom=M["soffit"])
    g.shell.box(M["stone"], xa, Y_B - 0.3, z - SLAB, X_R + 0.3, Y_B + 0.3, z)
    g.shell.box(M["stone"], X_R - 0.3, Y_F + 0.12, z - SLAB, X_R + 0.3, Y_B - 0.3, z, skip="yY")
    g.shell.box(M["stone"], xa, Y_F + 0.12, z - SLAB, xl + 0.3, Y_B - 0.3, z, skip="yY", top=M["terrace"] if xl > XL[i - 1] else None)


def terrace(g, i):
    """The roof terrace on a step: planted troughs along the edges, a tree in a round planter, somewhere to sit."""
    z, x0, x1 = zf(i), XL[i - 1] - 0.3, XL[i]
    g.shell.box(M["stone"], x0, Y_F + 0.2, z, x0 + 0.6, Y_B + 0.3, z + 0.8, skip="z")
    g.shell.box(M["hedge"], x0 + 0.1, Y_F + 0.3, z + 0.8, x0 + 0.5, Y_B + 0.2, z + 1.0, skip="z")
    g.shell.box(M["stone"], x0 + 0.6, Y_B, z, x1, Y_B + 0.3, z + 1.0, skip="zx")
    for _ in range(18): shrub(g, x0 + 0.3, random.uniform(Y_F + 0.6, Y_B), z + 0.95, random.uniform(0.32, 0.5))
    for _ in range(4): trailing(g, x0 - 0.03, random.uniform(Y_F + 1, Y_B - 0.5), z + 0.9, (-1, 0, 0))
    cx, cy = x0 + 2.3, 3.4
    g.shell.ell(M["stone"], cx, cy, 1.0, 1.0, z, z + 0.5, seg=20); g.shell.ell(M["soil"], cx, cy, 0.85, 0.85, z + 0.51, z + 0.51, seg=20)
    tree(g, cx, cy, z + 0.5, 3.8)
    for _ in range(6): shrub(g, cx + random.uniform(-0.6, 0.6), cy + random.uniform(-0.6, 0.6), z + 0.5, 0.4)
    sx, sy = (x0 + x1) / 2 + 0.4, -3.4                                                           # an outdoor sofa and a low table
    g.rooms.cbox(M["curtain"], sx, sy - 0.9, 2.0, 0.85, z, 0.4, skip="z"); g.rooms.cbox(M["curtain"], sx, sy - 1.25, 2.0, 0.18, z + 0.4, 0.36, skip="z")
    g.rooms.cbox(M["prop"], sx, sy + 0.3, 1.0, 0.6, z, 0.3, skip="z")
    g.detail.cbox(M["frame"], x1 - 0.6, Y_F + 0.8, 0.08, 0.08, z, 0.6); g.glow.cbox(M["lamp"], x1 - 0.6, Y_F + 0.8, 0.1, 0.1, z + 0.6, 0.1)
    lamp((x1 - 0.6, Y_F + 0.8, z + 0.78), 26, WARM, 0.06); lamp((sx, sy, z + 2.4), 30, WARM, 0.2)


# ------------------------------------------------------------------ site: plinth, paving, garden islands
PX0, PX1, PY0, PY1 = -37.0, 23.0, -30.0, 13.0
plinth = Batch("Plinth"); plinth.box(M["plinth"], PX0, PY0, -1.6, PX1, PY1, -0.01, skip="Z")
ground.quad(M["paving"], [(PX0, PY0, 0), (PX1, PY0, 0), (PX1, PY1, 0), (PX0, PY1, 0)])
ground.box(M["base"], XL[0] - 0.6, Y_F - BALC - 0.5, 0, X_R + 0.6, Y_B + 0.6, BASE, skip="z")
ground.quad(M["kerb"], [(5.6, PY0 + 0.6, 0.012), (10.4, PY0 + 0.6, 0.012), (10.4, Y_F - BALC - 1.6, 0.012), (5.6, Y_F - BALC - 1.6, 0.012)])    # the approach to the door
for k in range(3):                                                                                                                 # entrance steps
    ground.box(M["base"], 5.2, Y_F - BALC - 0.5 - (3 - k) * 0.36, 0, 10.8, Y_F - BALC - 0.5, BASE * (k + 1) / 4, skip="zY")


def bollard(x, y):
    G0.detail.cbox(M["frame"], x, y, 0.09, 0.09, 0, 0.7, skip="z"); G0.glow.cbox(M["lamp"], x, y, 0.11, 0.11, 0.7, 0.1)
    lamp((x, y, 0.95), 34, WARM, 0.05)


def island(cx, cy, rx, ry, trees, raised=False, n_shrubs=34):
    hk = 0.46 if raised else 0.16
    ground.ell(M["kerb"], cx, cy, rx, ry, 0, hk)
    ground.ell(M["soil"] if raised else M["lawn"], cx, cy, rx - 0.3, ry - 0.3, hk + 0.01, hk + 0.01)
    if not raised:                                                    # a planted bed inside the lawn
        ground.ell(M["soil"], cx - rx * 0.12, cy + ry * 0.1, rx * 0.55, ry * 0.5, hk + 0.03, hk + 0.03, seg=28)
    for tx, ty, th in trees: tree(G0, tx, ty, hk, th * 1.5)
    for _ in range(n_shrubs):
        a, r = random.uniform(0, 6.283), math.sqrt(random.random()) * (0.85 if raised else 0.5)
        shrub(G0, cx - (0 if raised else rx * 0.12) + rx * r * math.cos(a), cy + (0 if raised else ry * 0.1) + ry * r * math.sin(a), hk, random.uniform(0.4, 0.8))


island(-28.5, -19.5, 6.0, 7.5, [(-30.3, -22.4, 6.2), (-26.6, -16.6, 5.2)])
island(-14.5, -21.5, 6.0, 5.0, [(-16.6, -22.4, 5.6), (-11.9, -20.3, 4.8)])
island(-2.2, -17.0, 4.4, 5.4, [(-2.2, -17.0, 6.8)], raised=True, n_shrubs=46)
island(16.8, -19.5, 4.8, 7.5, [(15.6, -23.2, 5.6), (18.0, -16.2, 5.0)])
for x in (3.9, 12.1): island(x, -12.3, 1.3, 1.3, [], raised=True, n_shrubs=9)
for x0, x1 in ((-19.5, 4.6), (11.4, 16.2)):                          # lavender along the podium
    ground.box(M["soil"], x0, Y_F - BALC - 1.5, 0, x1, Y_F - BALC - 0.6, 0.12, skip="z")
    for _ in range(int((x1 - x0) * 2.4)): shrub(G0, random.uniform(x0 + 0.3, x1 - 0.3), Y_F - BALC - 1.05 + random.uniform(-0.25, 0.25), 0.12, random.uniform(0.4, 0.6), random.choice(("bloom", "bloom", "leaf")))
for x in (5.2, 10.8):
    for y in (-28, -24, -20, -16): bollard(x, y)
for x0, x1 in ((PX0 + 1.2, 4.2), (11.8, PX1 - 1.2)):                 # a planted border along the front edge, open at the approach
    ground.box(M["kerb"], x0, PY0 + 0.9, 0, x1, PY0 + 2.3, 0.30, skip="z", top=M["soil"])
    for _ in range(int((x1 - x0) * 3.2)): shrub(G0, random.uniform(x0 + 0.3, x1 - 0.3), PY0 + 1.6 + random.uniform(-0.4, 0.4), 0.30, random.uniform(0.45, 0.75), random.choice(("leaf", "leaf", "bloom")))
for y0, y1 in ((PY0 + 2.3, -11.5),):                                 # and down the east side
    ground.box(M["kerb"], PX1 - 2.3, y0, 0, PX1 - 0.9, y1, 0.30, skip="z", top=M["soil"])
    for _ in range(int((y1 - y0) * 3.0)): shrub(G0, PX1 - 1.6 + random.uniform(-0.4, 0.4), random.uniform(y0 + 0.3, y1 - 0.3), 0.30, random.uniform(0.45, 0.75), random.choice(("leaf", "leaf", "bloom")))
for x, y, w, d in [(-21.6, -20.0, 0.55, 2.4), (-8.4, -21.0, 0.55, 2.2), (2.6, -18.6, 0.55, 2.2), (11.0, -22.0, 0.55, 2.2)]:   # stone benches by the lawns
    ground.cbox(M["kerb"], x, y, w, d, 0, 0.44, skip="z"); lamp((x, y, 0.2), 10, WARM, 0.3)
for x, y in [(-21.5, -13.5), (-8.2, -16.5), (-7.8, -25.5), (9.5, -11.2), (-35, -11.5), (21.6, -11.0), (-21.2, -27.2), (3.4, -24.5)]: bollard(x, y)
for x in (-18, -10, -2, 6, 14):                                      # wall washers along the street side
    lamp((x, Y_B + 1.5, 0.12), 900, (1.0, 0.72, 0.44), 0.08, spot=1.25, down=False); G0.glow.cbox(M["lamp"], x, Y_B + 1.5, 0.16, 0.16, 0, 0.05, skip="z")
for y in (-4.5, 4.5): lamp((X_R + 1.6, y, 0.12), 700, (1.0, 0.72, 0.44), 0.08, spot=1.25, down=False); G0.glow.cbox(M["lamp"], X_R + 1.6, y, 0.16, 0.16, 0, 0.05, skip="z")
ground.box(M["hedge"], PX0 + 1.5, 11.3, 0, PX1 - 1.5, 12.2, 1.15, skip="z")                      # street side: a hedge and a row of trees
for x in (-30, -22, -14, -6, 2, 10, 18): tree(G0, x + random.uniform(-1, 1), 9.6, 0.0, random.uniform(6.0, 7.5), uplight=x % 16 == 2)

# ------------------------------------------------------------------ the building
for i in range(NF):
    g, z, xl = group(i), zf(i), XL[i]
    CUT = i == SAMPLE
    if i > 0: slab(g, i)
    n = round((X_R - xl) / 4)
    for k in range(n):
        a = xl + 4 * k
        if i == SAMPLE and a >= 4: continue                           # the furnished apartment has its own front
        bay_front(g, a, 4, z, "lobby" if i == 0 and 4 <= a < 12 else None, rooms=i != SAMPLE)
    for k in range(n): bay_back(g, xl + 4 * k, 4, z, rooms=i != SAMPLE)
    g.shell.box(M["stone"], (4 if CUT else X_R) - 0.22, Y_F - 0.32, z, (4 if CUT else X_R) + (0.06 if CUT else 0.0), Y_F, z + WH, skip="z" if CUT else "zZ", top=M["cut"] if CUT else None)
    end_east(g, z, slot=i != SAMPLE)
    end_west(g, xl, z, terrace=i >= 3, rooms=i != SAMPLE)
    if i > 0:
        if i == SAMPLE: balcony(g, xl, 4, z, xl); balcony(g, 4, X_R, z, xl, glass_only=True)
        else: balcony(g, xl, X_R, z, xl)
        if xl > XL[i - 1]: balcony(g, XL[i - 1] - 0.3, xl, z, 99); terrace(g, i)
CUT = False
# the ground floor has no balcony above the door: light the lobby front
for x in (6, 8, 10): downlight(G0, x, Y_F - BALC * 0.5, zf(1) - SLAB, 150)
G0.rooms.cbox(M["prop"], 8, Y_F + 3.2, 3.0, 0.7, BASE, 1.05, skip="z")                             # reception desk

# the cap of storey 6, seen while storey 7 hangs above it
zc7 = zf(SAMPLE + 2) - SLAB - 0.01
G6.glow.quad(M["cap"], [(XL[SAMPLE + 1], Y_F, zc7), (X_R, Y_F, zc7), (X_R, Y_B, zc7), (XL[SAMPLE + 1], Y_B, zc7)])

# roof of the tower: a deck, a pavilion, a garden
zr = zf(NF); R = G7
R.shell.box(M["stone"], XL[NF - 1] - 0.3, Y_F - BALC, zr - SLAB, X_R + 0.3, Y_B + 0.3, zr, top=M["terrace"], bottom=M["soffit"])
for x0, y0, x1, y1 in [(-0.3, Y_F - BALC, 16.3, Y_F - BALC + 0.2), (-0.3, Y_B + 0.1, 16.3, Y_B + 0.3), (-0.3, Y_F - BALC, -0.1, Y_B + 0.3), (16.1, Y_F - BALC, 16.3, Y_B + 0.3)]:
    R.shell.box(M["stone"], x0, y0, zr, x1, y1, zr + 1.0, skip="z")
R.shell.box(M["stone"], 11, 1.5, zr, 15.5, 6, zr + 2.7, skip="zZ"); R.shell.box(M["stone"], 10.5, 0.2, zr + 2.7, 15.9, 6.3, zr + 2.9, bottom=M["soffit"])
R.glass.quad(M["glass"], [(11.3, 1.44, zr + 0.1), (15.2, 1.44, zr + 0.1), (15.2, 1.44, zr + 2.5), (11.3, 1.44, zr + 2.5)])
R.rooms.inbox(M["room_wall"], M["room_floor"], M["room_wall"], 11.2, 1.52, zr + 0.02, 15.3, 5.8, zr + 2.68, "y")
lamp((13.2, 3.6, zr + 2.2), 110, INT, 0.3); downlight(R, 13.2, 0.9, zr + 2.7, 120)
R.shell.ell(M["stone"], 4.6, -1.0, 4.2, 5.4, zr, zr + 0.45, seg=36); R.shell.ell(M["lawn"], 4.6, -1.0, 3.9, 5.1, zr + 0.46, zr + 0.46, seg=36)
for x, y, h in [(3.0, 1.8, 4.0), (6.2, -3.4, 4.4), (3.4, -4.6, 3.4)]: tree(R, x, y, zr + 0.46, h)
for _ in range(26):
    a, r = random.uniform(0, 6.283), math.sqrt(random.random()) * 0.85
    shrub(R, 4.6 + 3.9 * r * math.cos(a), -1.0 + 5.1 * r * math.sin(a), zr + 0.46, random.uniform(0.4, 0.7))
R.rooms.cbox(M["curtain"], 12.6, -3.6, 2.4, 0.9, zr, 0.4, skip="z"); R.rooms.cbox(M["curtain"], 12.6, -4.0, 2.4, 0.18, zr + 0.4, 0.36, skip="z")
R.rooms.cbox(M["prop"], 12.6, -2.3, 1.2, 0.6, zr, 0.3, skip="z")
lamp((12.6, -2.6, zr + 2.2), 40, WARM, 0.2)

# ------------------------------------------------------------------ the wing that is not built yet: aqua frame
wire = Batch("WireWing")
WX = [-32, -28, -24, -20]; WY = [Y_F, 0, Y_B]; T = 0.11


def member(b, p, q, t=T, m=None):
    b.box(m or M["aqua"], min(p[0], q[0]) - t / 2, min(p[1], q[1]) - t / 2, min(p[2], q[2]) - t / 2, max(p[0], q[0]) + t / 2, max(p[1], q[1]) + t / 2, max(p[2], q[2]) + t / 2)


for x in WX[:-1]:
    for y in WY: member(wire, (x, y, 0), (x, y, zf(5) - SLAB))
for lv in range(6):
    z = zf(lv) - (SLAB if lv else 0) if lv else BASE
    for y in WY: member(wire, (WX[0], y, z), (WX[-1], y, z))
    for x in WX[:-1]: member(wire, (x, WY[0], z), (x, WY[-1], z))
    if lv:
        yb = Y_F - BALC
        member(wire, (WX[0], yb, z), (WX[-1], yb, z), 0.08); member(wire, (WX[0], yb, z + 1.0), (WX[-1], yb, z + 1.0), 0.06)
        for x in WX[:-1]: member(wire, (x, yb, z), (x, Y_F, z), 0.08); member(wire, (x, yb, z), (x, yb, z + 1.0), 0.06)
    if lv < 5:
        for k in range(3):                                    # window outlines on the front
            a, z0 = WX[k] + 0.5, zf(lv) + 0.1
            for p, q in [((a, Y_F, z0), (a + 3.0, Y_F, z0)), ((a, Y_F, z0 + 2.6), (a + 3.0, Y_F, z0 + 2.6)), ((a, Y_F, z0), (a, Y_F, z0 + 2.6)), ((a + 3.0, Y_F, z0), (a + 3.0, Y_F, z0 + 2.6)), ((a + 1.0, Y_F, z0), (a + 1.0, Y_F, z0 + 2.6)), ((a + 2.0, Y_F, z0), (a + 2.0, Y_F, z0 + 2.6))]:
                member(wire, p, q, 0.05)
ground.box(M["base"], WX[0] - 0.3, Y_F - BALC - 0.3, 0.0, WX[-1], Y_B + 0.3, 0.06, skip="z")       # the footprint, cast and waiting
for x in (-30, -26, -22):
    for y in (-4, 3): lamp((x, y, 1.2), 26, AQUA, 0.4)


def ring(b, m, cx, cy, rx, ry, z, w=0.3, seg=160):
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        p = lambda a, d: (cx + (rx + d) * math.cos(a), cy + (ry + d) * math.sin(a), z)
        b.quad(m, [p(a0, 0), p(a0, w), p(a1, w), p(a1, 0)])


rings = Batch("Rings")
ring(rings, M["aqua"], -7, -8.5, 41, 30, -1.58, 0.16); ring(rings, M["ring"], -7, -8.5, 46, 35, -1.58, 0.10)

# ------------------------------------------------------------------ storey 5: the plan, and one furnished apartment
z5 = zf(SAMPLE); F = z5 + 0.03                               # finished floor level
AX0, AX1, AY1 = 4.0, 16.0, 4.5                               # the apartment: x 4..16, y -6.5..4.5 (corridor behind)
MIRROR = (X_R - 0.25 + AX0 + 0.06) / 2                       # maps the party wall face onto the end wall face
s = Mirrored(apt, MIRROR)           # the apartment is laid out with the hall on the west, then mirrored: hall on the east
sg, sd, sw = Mirrored(G0.glass, MIRROR), Mirrored(G0.detail, MIRROR), Mirrored(G0.glow, MIRROR)
nb = G0.rooms                       # the neighbouring apartments and the corridor: walls and floors only
xl5 = XL[SAMPLE]


def q_up(b, m, x0, x1, y0, y1, z): b.quad(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
def q_down(b, m, x0, x1, y0, y1, z): b.quad(m, [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)])


def wall(x0, y0, x1, y1, t=0.12, z0=0.0, z1=WH, b=None):
    b = b or s; m = M["room_wall"] if b is nb else M["wall_int"]
    if abs(x1 - x0) > abs(y1 - y0): b.box(m, x0, y0 - t / 2, z5 + z0, x1, y0 + t / 2, z5 + z1, top=M["cut"], skip="z")
    else: b.box(m, x0 - t / 2, y0, z5 + z0, x0 + t / 2, y1, z5 + z1, top=M["cut"], skip="z")


def furn(m, cx, cy, w, d, h, z=0.0, soft=0.0):
    if soft: s.rbox(m, cx - w / 2, cy - d / 2, F + z, cx + w / 2, cy + d / 2, F + z + h, r=soft)
    else: s.cbox(m, cx, cy, w, d, F + z, h, skip="z")


def plant(x, y, z, r, tall=1.0):
    furn(M["white"], x, y, 0.42, 0.42, 0.45, z)
    for k in range(int(3 * tall)): shrub(G0, s.X(x) + random.uniform(-0.1, 0.1), y + random.uniform(-0.1, 0.1), F + z + 0.42 + k * r * 0.7, r, "leaf")


# the inner leaf of the outside walls, and the front of the apartment: a 5 m sliding door and a bedroom window
apt.box(M["wall_int"], X_R - 0.25, Y_F, z5, X_R - 0.12, AY1, z5 + WH, top=M["cut"], skip="zX")
for x0, x1, a, c in [(4, 5, 0, WH), (10, 12.2, 0, WH), (14.8, 15.81, 0, WH), (5, 10, 2.5, WH), (12.2, 14.8, 2.5, WH), (12.2, 14.8, 0, 0.9)]:
    s.box(M["wall_int"], x0, Y_F, z5 + a, x1, Y_F + 0.25, z5 + c, top=M["cut"] if c == WH else None, skip="z" if a == 0 else "")
for x in (5.0, 6.67, 8.33, 10.0): sd.box(M["frame"], x - 0.035, Y_F + 0.06, z5, x + 0.035, Y_F + 0.18, z5 + 2.5)
sd.box(M["frame"], 5, Y_F + 0.06, z5 + 2.44, 10, Y_F + 0.18, z5 + 2.5)
for x0, x1 in ((5.035, 6.635), (8.365, 9.965)):               # the middle leaf of the door stands open
    sg.quad(M["glass"], [(x0, Y_F + 0.12, z5 + 0.02), (x1, Y_F + 0.12, z5 + 0.02), (x1, Y_F + 0.12, z5 + 2.44), (x0, Y_F + 0.12, z5 + 2.44)])
for a, c in [(0.9, 0.96), (2.44, 2.5)]: sd.box(M["frame"], 12.2, Y_F + 0.06, z5 + a, 14.8, Y_F + 0.18, z5 + c)
sd.box(M["frame"], 13.46, Y_F + 0.06, z5 + 0.9, 13.54, Y_F + 0.18, z5 + 2.5)
sg.quad(M["glass"], [(12.2, Y_F + 0.12, z5 + 0.96), (14.8, Y_F + 0.12, z5 + 0.96), (14.8, Y_F + 0.12, z5 + 2.44), (12.2, Y_F + 0.12, z5 + 2.44)])
curtain(apt, s.X(4.95), s.X(4.2), Y_F + 0.36, F, z5 + WH - 0.05); curtain(apt, s.X(10.85), s.X(10.05), Y_F + 0.36, F, z5 + WH - 0.05)
# floors
q_up(apt, M["oak_floor"], AX0 + 0.06, X_R - 0.25, Y_F + 0.25, AY1, F)
q_up(s, M["tile"], 11.06, X_R - 0.25, 2.06, AY1 - 0.06, F + 0.012)
q_up(nb, M["plan_floor"], xl5 + 0.3, AX0 - 0.06, Y_F, AY1, F - 0.01)
q_up(nb, M["plan_floor"], xl5 + 0.3, X_R - 0.12, AY1, Y_B - 0.3, F - 0.01)
# partitions (door openings are left full height, like a plan model)
wall(AX0, Y_F, AX0, AY1, b=apt)                                                                              # party wall
wall(xl5 + 0.3, AY1, AX0, AY1, b=nb); wall(AX0 + 0.06, AY1, 4.9, AY1); wall(6.3, AY1, X_R - 0.25, AY1)       # corridor wall, apartment door 1.4 m wide
wall(11, Y_F + 0.25, 11, -3.3); wall(11, -2.3, 11, 0.0); wall(11, 1.0, 11, 2.7); wall(11, 3.6, 11, AY1)
wall(11, -1.5, X_R - 0.25, -1.5); wall(11, 2.0, X_R - 0.25, 2.0)
s.box(M["oak"], 4.86, AY1, z5, 4.92, AY1 + 1.3, z5 + 2.1, skip="z")                                          # the apartment door, standing open
wall(-2, Y_F, -2, AY1, b=nb)
for x0 in (-8, -2):
    wall(x0 + 3.4, Y_F, x0 + 3.4, -1.2, b=nb); wall(x0 + 3.4, -0.2, x0 + 3.4, 1.6, b=nb)
    wall(x0 + 0.3 if x0 == -8 else x0, 1.6, x0 + 4.2, 1.6, b=nb); wall(x0 + 4.2, 1.6, x0 + 4.2, 3.4, b=nb)
for x, y in ((-5.2, -3.0), (-5.6, 3.0), (0.8, -3.0), (0.6, 3.0)): lamp((x, y, z5 + WH - 0.5), 70, INT, 0.3)
for x in (-5, 3, 11): lamp((x, 5.3, z5 + WH - 0.4), 40, INT, 0.2)
# living room
furn(M["rug"], 7.2, -3.6, 3.4, 2.7, 0.02)
furn(M["dark"], 4.4, -3.6, 0.45, 2.4, 0.42); s.box(M["dark"], 4.07, -4.4, F + 0.85, 4.12, -2.8, F + 1.75)       # console + screen
furn(M["fabric"], 9.3, -3.6, 1.0, 2.6, 0.42, soft=0.06); furn(M["fabric"], 9.72, -3.6, 0.24, 2.6, 0.82, soft=0.06)  # sofa
furn(M["fabric"], 9.3, -2.36, 1.0, 0.22, 0.62, soft=0.05); furn(M["fabric"], 9.3, -4.84, 1.0, 0.22, 0.62, soft=0.05)
for cy in (-4.2, -3.6, -3.0): furn(M["linen"], 9.2, cy, 0.7, 0.54, 0.14, 0.42, soft=0.05)
for cy in (-4.45, -2.75): furn(M["rug"], 9.5, cy, 0.16, 0.42, 0.40, 0.56, soft=0.06)                            # cushions
furn(M["oak"], 7.1, -3.6, 0.7, 1.2, 0.05, 0.3); furn(M["dark"], 7.1, -3.6, 0.5, 1.0, 0.3)                      # coffee table
furn(M["white"], 7.1, -3.3, 0.22, 0.3, 0.03, 0.35); furn(M["art"], 7.0, -3.9, 0.16, 0.16, 0.14, 0.35)
furn(M["linen"], 6.2, -1.9, 0.8, 0.8, 0.4, soft=0.07); furn(M["linen"], 6.2, -1.56, 0.8, 0.14, 0.75, soft=0.05)  # armchair
sd.box(M["frame"], 10.48, -5.72, F, 10.52, -5.68, F + 1.5); sw.tube(M["shade"], (10.5, -5.7, F + 1.5), (10.5, -5.7, F + 1.78), 0.15, 0.11, seg=14)  # floor lamp
lamp((s.X(10.5), -5.7, F + 1.66), 60, INT, 0.16)
plant(10.45, -1.95, 0.0, 0.5, 1.4)
for y0, y1 in ((-5.9, -4.5), (-2.0, -0.4)):                                                                    # two pictures on the bedroom wall
    s.box(M["dark"], 10.90, y0, F + 1.0, 10.94, y1, F + 1.9, skip="X"); s.box(M["art"], 10.885, y0 + 0.12, F + 1.12, 10.90, y1 - 0.12, F + 1.78, skip="X")
# dining
furn(M["oak"], 8.6, 0.0, 2.1, 1.0, 0.06, 0.7)
for dx in (-0.9, 0.9):
    for dy in (-0.38, 0.38): furn(M["dark"], 8.6 + dx, dy, 0.07, 0.07, 0.7)
for dx in (-0.6, 0, 0.6):
    for dy, sgn in ((-0.75, -1), (0.75, 1)):
        furn(M["linen"], 8.6 + dx, dy, 0.44, 0.44, 0.45, soft=0.04); furn(M["linen"], 8.6 + dx, dy + sgn * 0.2, 0.44, 0.06, 0.42, 0.45, soft=0.025)
for dx in (-0.5, 0.5):                                                                                         # two pendants over the table
    sw.tube(M["shade"], (8.6 + dx, 0, F + 1.56), (8.6 + dx, 0, F + 1.80), 0.085, 0.045, seg=12); sd.box(M["frame"], 8.6 + dx - 0.008, -0.008, F + 1.80, 8.6 + dx + 0.008, 0.008, z5 + WH)
    lamp((s.X(8.6 + dx), 0, F + 1.5), 40, INT, 0.1)
# kitchen along the corridor wall, and an island
furn(M["dark"], 8.6, 4.1, 3.4, 0.62, 0.88); furn(M["white"], 8.6, 4.09, 3.4, 0.66, 0.04, 0.88)
furn(M["white"], 8.6, 4.24, 3.4, 0.36, 0.7, 1.5); furn(M["dark"], 10.62, 4.08, 0.66, 0.68, 2.2)
furn(M["dark"], 8.0, 4.09, 0.6, 0.5, 0.012, 0.92)                                                             # hob
furn(M["white"], 8.6, 2.3, 2.4, 0.9, 0.88); furn(M["oak"], 8.6, 2.3, 2.5, 1.0, 0.05, 0.88)
for dx in (-0.7, 0, 0.7): furn(M["dark"], 8.6 + dx, 1.55, 0.36, 0.36, 0.05, 0.62, soft=0.02); furn(M["dark"], 8.6 + dx, 1.55, 0.05, 0.05, 0.62)
sw.box(M["shade"], 7.6, 2.28, z5 + WH - 0.82, 9.6, 2.32, z5 + WH - 0.79)                                        # light bar over the island
for x in (7.7, 9.5): sd.box(M["frame"], x - 0.008, 2.292, z5 + WH - 0.78, x + 0.008, 2.308, z5 + WH)
for x in (8.0, 9.2): lamp((s.X(x), 2.3, z5 + WH - 0.9), 36, INT, 0.12)
furn(M["dark"], 4.3, 2.6, 0.36, 1.5, 0.85)                                                                    # hall cabinet
# bedroom one
furn(M["oak"], 14.6, -4.1, 2.2, 1.9, 0.25); furn(M["linen"], 14.6, -4.1, 2.1, 1.8, 0.22, 0.25, soft=0.06); furn(M["fabric"], 14.1, -4.1, 1.1, 1.84, 0.06, 0.46, soft=0.03)
furn(M["dark"], 15.68, -4.1, 0.1, 2.1, 1.05); furn(M["white"], 15.3, -4.55, 0.4, 0.6, 0.13, 0.47, soft=0.05); furn(M["white"], 15.3, -3.65, 0.4, 0.6, 0.13, 0.47, soft=0.05)
for cy in (-5.35, -2.85):
    furn(M["oak"], 15.45, cy, 0.45, 0.45, 0.5); sw.tube(M["shade"], (15.45, cy, F + 0.56), (15.45, cy, F + 0.76), 0.09, 0.065, seg=12); lamp((s.X(15.45), cy, F + 0.9), 12, INT, 0.1)
furn(M["dark"], 12.7, -1.86, 3.0, 0.58, 2.3); furn(M["rug"], 12.6, -4.1, 1.6, 2.4, 0.02)
# bedroom two
furn(M["oak"], 14.7, 0.3, 2.1, 1.5, 0.25); furn(M["linen"], 14.7, 0.3, 2.0, 1.4, 0.22, 0.25, soft=0.06); furn(M["fabric"], 14.2, 0.3, 1.0, 1.44, 0.06, 0.46, soft=0.03)
furn(M["dark"], 15.68, 0.3, 0.1, 1.6, 1.0); furn(M["white"], 15.3, 0.3, 0.4, 0.7, 0.13, 0.47, soft=0.05)
furn(M["oak"], 12.2, -1.1, 1.4, 0.6, 0.05, 0.72); furn(M["dark"], 12.2, -1.1, 1.3, 0.5, 0.72); furn(M["linen"], 12.2, -0.45, 0.45, 0.45, 0.45, soft=0.04)
furn(M["dark"], 13.4, 1.66, 2.6, 0.56, 2.3)
# bathroom
furn(M["white"], 14.8, 3.8, 1.8, 0.85, 0.55, soft=0.08); furn(M["white"], 12.3, 4.1, 1.3, 0.5, 0.85); s.box(M["dark"], 11.75, 4.36, F + 1.1, 12.85, 4.40, F + 1.9, skip="Y")
furn(M["white"], 15.3, 2.5, 0.42, 0.6, 0.42, soft=0.06)
# balcony: a small table, two chairs, plants
furn(M["oak"], 8.9, -7.4, 0.6, 0.6, 0.05, 0.5); furn(M["dark"], 8.9, -7.4, 0.08, 0.08, 0.5)
for dx in (-0.85, 0.85): furn(M["linen"], 8.9 + dx, -7.4, 0.55, 0.55, 0.4, soft=0.05); furn(M["linen"], 8.9 + dx * 1.28, -7.4, 0.08, 0.55, 0.4, 0.4, soft=0.03)
for x, r in ((4.7, 0.5), (11.4, 0.42), (15.3, 0.5)): plant(x, -7.55, 0.0, r, 1.0)
# the route through the plan: door, living room, balcony
RZ = F + 0.035
for x0, y0, x1, y1 in [(5.55, -5.9, 5.65, 4.9), (5.55, -6.0, 7.55, -5.9), (7.45, -7.3, 7.55, -5.9)]:
    q_up(sw, M["aqua"], x0, x1, y0, y1, RZ)
sw.quad(M["aqua"], [(7.5 + 0.26 * math.cos(a), -7.4 + 0.26 * math.sin(a), RZ + 0.005) for a in (2 * math.pi * k / 20 for k in range(20))])
# ceilings travel with storey 6: the apartment's has downlights
zc = zf(SAMPLE + 1) - SLAB; lid, lw = Mirrored(apt_lid, MIRROR), Mirrored(G6.glow, MIRROR)
q_down(apt_lid, M["wall_int"], AX0 - 0.06, X_R - 0.12, Y_F, AY1 + 0.06, zc - 0.002)
q_down(G6.rooms, M["room_wall"], xl5, AX0 - 0.06, Y_F, AY1 + 0.06, zc - 0.002); q_down(G6.rooms, M["room_wall"], xl5, X_R - 0.12, AY1 + 0.06, Y_B, zc - 0.002)
for x, y in [(6.2, -4.6), (8.4, -4.6), (6.2, -2.4), (8.4, -2.4), (6.0, 2.6), (5.0, 0.2), (13.4, -4.1), (13.4, 0.3), (13.4, 3.3), (5.2, 3.6)]:
    G6.glow.quad(M["lamp"], disc(s.X(x), y, zc - 0.006, 0.055, down=True)); lamp((s.X(x), y, zc - 0.07), 110, INT, 0.05, spot=2.5)

# ------------------------------------------------------------------ objects, and the parts that move
def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.location = loc; return o


e_a, e_b = empty("LiftStorey6"), empty("LiftStorey7Roof")
G0.finish(); G6.finish(parent=e_a); G7.finish(parent=e_b)
ground.finish(); apt.finish(); apt_lid.finish(parent=e_a); plinth.finish(); wire.finish(); rings.finish()
for o in sc.objects:                                         # meshes that carry no texture do not need texture coordinates
    if o.type == 'MESH' and not any(m.get("tex") for m in o.data.materials): o.data.uv_layers.remove(o.data.uv_layers[0])
log("geometry:", sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'), "faces in", sum(1 for o in sc.objects if o.type == 'MESH'), "meshes;", len(LIGHTS), "lamps")

# the view from the balcony: a dusk skyline, shown once the visitor is at the apartment
sm = bpy.data.materials.new("Skyline"); sm.use_nodes = True
nt = sm.node_tree; bs = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = image("skyline.jpg")
bs.inputs["Base Color"].default_value = (0, 0, 0, 1); bs.inputs["Roughness"].default_value = 1
nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 1.0
x0, x1, y, z0, z1 = -70.0, 90.0, -80.0, 4.0, 44.0
me = bpy.data.meshes.new("Skyline"); me.from_pydata([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="UVMap")
for li, c in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = c
me.materials.append(sm)
so = bpy.data.objects.new("Skyline", me); sc.collection.objects.link(so); so["show_from"] = "plan"
am = bpy.data.meshes.new("SkylineApron"); am.from_pydata([(x1, y, -30.0), (x0, y, -30.0), (x0, y, z0), (x1, y, z0)], [], [(0, 1, 2, 3)])
am.materials.append(M["plinth"])
ao = bpy.data.objects.new("SkylineApron", am); sc.collection.objects.link(ao); ao["show_from"] = "plan"

# ------------------------------------------------------------------ timeline (the camera path itself is in cameras.py)
sc.frame_start, sc.frame_end = F_HERO, F_END
for name, f in MARKERS: sc.timeline_markers.new(name, frame=f)

# storeys 6 and 7 lift for the exploded view, and settle back while the camera steps inside
for e, dz in ((e_a, LIFT_A), (e_b, LIFT_B)):
    for f, z in [(150, 0), (232, dz), (372, dz), (F_INSIDE, 0)]:
        e.location = (0, 0, z); e.keyframe_insert("location", frame=f)

# what recamera.py needs to key the cameras again later; the last entry is the ceiling that comes down over the apartment
sc["oddalab"] = json.dumps({"z5": z5, "mirror": MIRROR, "ceiling": [XL[SAMPLE] - 0.3, X_R + 0.3, Y_F - BALC, Y_B + 0.3, zf(SAMPLE + 1) - SLAB, e_a.name]})
gap = cameras.build(sc, z5, MIRROR, json.loads(sc["oddalab"])["ceiling"])
log(f"smallest gap between a camera and the descending storey above it: {gap:.2f} m")

# ------------------------------------------------------------------ light: a dusk sky, and every lamp placed above
lc = bpy.data.collections.new("BakeLights"); sc.collection.children.link(lc)
for loc, watts, col, radius, spot, down in LIGHTS:
    L = bpy.data.lights.new("Lamp", 'SPOT' if spot else 'POINT'); L.energy, L.color, L.shadow_soft_size = watts, col, radius
    if spot: L.spot_size, L.spot_blend = spot, 0.7
    o = bpy.data.objects.new("Lamp", L); o.location = loc; lc.objects.link(o)
    if spot and not down: o.rotation_euler = (math.pi, 0, 0)
sun = bpy.data.objects.new("LastLight", bpy.data.lights.new("LastLight", 'SUN')); lc.objects.link(sun)
sun.data.energy, sun.data.color, sun.data.angle = 2.6, (0.90, 0.91, 1.0), math.radians(40)
sun.rotation_euler = (math.radians(58), 0, math.radians(-38))
fill = bpy.data.objects.new("SkyFill", bpy.data.lights.new("SkyFill", 'SUN')); lc.objects.link(fill)      # the other half of the sky: lifts the street side and the gable
fill.data.energy, fill.data.color, fill.data.angle = 1.1, (0.86, 0.89, 1.0), math.radians(60)
fill.rotation_euler = (math.radians(-52), 0, math.radians(-32))
w = bpy.data.worlds.new("Dusk"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.085, 0.11, 0.19, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.7


LM_FULL = LM


def bake():
    """Lightmaps for the architecture (one per atlas, shared by the meshes that name it), vertex light for the planting."""
    tmp = os.path.join(HERE, ".bake"); os.makedirs(tmp, exist_ok=True)
    sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.device, cy.samples, cy.use_denoising, cy.use_adaptive_sampling = 'CPU', SPP, False, False
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 4, 3, 0, 0, 6
    cy.sample_clamp_indirect, cy.caustics_reflective, cy.caustics_refractive = 3.0, False, False
    meshes = [o for o in sc.objects if o.type == 'MESH']
    for o in meshes:                                       # glass would block the lamps; glowing parts are stand-ins for them
        o.hide_render = o.name.endswith(("Glass", "Glow")) or o.name in ("WireWing", "Rings", "Skyline", "SkylineApron")
    for m in (M["cut"], M["cap"]): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    atlases = {}
    for o in meshes:
        if o.get("lightmap"): atlases.setdefault(o["lightmap"], []).append(o)
    for name, objs in sorted(atlases.items()):
        t = time.time(); LM = LM_FULL if name in ("apt", "shell") else max(512, LM_FULL // 2)
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True); o.data.uv_layers.active = o.data.uv_layers.new(name="LM")
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=3.0 / LM, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new("lm_" + name, LM, LM, alpha=True, float_buffer=True)
        for m in {m for o in objs for m in o.data.materials}:
            m.node_tree.nodes["LM"].image = img; m.node_tree.nodes.active = m.node_tree.nodes["LM"]
        sc.render.bake.target = 'IMAGE_TEXTURES'; px = np.zeros(LM * LM * 4, dtype=np.float32); mg = max(2, LM // 512)
        for tag, kw, n in (("direct", dict(type='DIFFUSE', pass_filter={'DIRECT'}), SPP * 2), ("indirect", dict(type='DIFFUSE', pass_filter={'INDIRECT'}), SPP),
                           ("normal", dict(type='NORMAL', normal_space='OBJECT'), 1), ("position", dict(type='POSITION'), 1)):
            cy.samples = n
            bpy.ops.object.bake(margin=mg, use_clear=True, **kw)
            img.pixels.foreach_get(px); np.save(os.path.join(tmp, f"{name}.{tag}.npy"), px.reshape(LM, LM, 4))
        cy.samples = SPP
        for m in {m for o in objs for m in o.data.materials}: m.node_tree.nodes["LM"].image = None
        bpy.data.images.remove(img)
        log(f"baked lightmap '{name}': {len(objs)} meshes, {sum(len(o.data.polygons) for o in objs)} faces, {time.time() - t:.0f} s")
    # Planting: light per vertex. Cycles cannot sample exactly at the corner of a free-standing card (the ray starts on
    # the card's own edge and is lost), so every card gets a small square of a scratch image, the light is baked into
    # that, and the texels next to each corner are read back. Leaves are evenly half transparent for this bake: a card's
    # corners are where its leaf picture is empty, and half-open cards let light into the crown as real leaves do.
    t = time.time(); green = [o for o in meshes if o.get("vlit")]
    count = sum(len(o.data.polygons) for o in green); side = math.ceil(math.sqrt(count)); RES = 1024 if side * 6 <= 1024 else 2048; S = RES // side
    img = bpy.data.images.new("lm_planting", RES, RES, alpha=True, float_buffer=True); k = 0
    bpy.ops.object.select_all(action='DESELECT')
    for o in green:
        me = o.data; uv = me.uv_layers.new(name="LM"); me.uv_layers.active = uv; o.select_set(True)
        for poly in me.polygons:
            ox, oy = (k % side) * S, (k // side) * S; k += 1
            for j, li in enumerate(poly.loop_indices):
                uv.data[li].uv = ((ox + (S - 1 if j % 4 in (1, 2) else 1)) / RES, (oy + (S - 1 if j % 4 in (2, 3) else 1)) / RES)
    bpy.context.view_layer.objects.active = green[0]
    for m in (M["leaves"], M["bark"]): m.node_tree.nodes["LM"].image = img; m.node_tree.nodes.active = m.node_tree.nodes["LM"]
    LEAF = 0.5; lb = M["leaves"].node_tree; lbsdf = lb.nodes["Principled BSDF"]
    link = lbsdf.inputs["Alpha"].links[0]; src = link.from_socket; lb.links.remove(link); lbsdf.inputs["Alpha"].default_value = LEAF
    sc.render.bake.target = 'IMAGE_TEXTURES'; cy.samples = 48; px = np.zeros(RES * RES * 4, dtype=np.float32); sides = []

    def per_vertex(me, im):
        """The light at every vertex: the mean of the 2 x 2 texels just inside each face corner, averaged over the faces that meet there."""
        n = len(me.loops); uvs = np.zeros(n * 2, dtype=np.float32); me.uv_layers["LM"].data.foreach_get("uv", uvs)
        at = np.rint(uvs.reshape(-1, 2) * RES).astype(np.int64); cell = (at // S) * S
        x, y = (cell + np.where(at - cell > S / 2, S - 3, 1)).T
        corner = (im[y, x] + im[y, x + 1] + im[y + 1, x] + im[y + 1, x + 1]) / 4
        vi = np.zeros(n, dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        acc = np.zeros((len(me.vertices), 3)); cnt = np.zeros(len(me.vertices)); np.add.at(acc, vi, corner); np.add.at(cnt, vi, 1)
        return acc / np.maximum(cnt, 1)[:, None]

    for flip in (False, True):                             # a leaf is lit from above and, by the garden lamps, from below
        if flip:
            for o in green: o.data.flip_normals()
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True)
        img.pixels.foreach_get(px); im = px.reshape(RES, RES, 4)[..., :3]
        sides.append([per_vertex(o.data, im) for o in green])
        if flip:
            for o in green: o.data.flip_normals()
    lb.links.new(src, lbsdf.inputs["Alpha"]); cy.samples = SPP
    for m in (M["leaves"], M["bark"]): m.node_tree.nodes["LM"].image = None
    bpy.data.images.remove(img)
    for o, front, back in zip(green, *sides):
        me = o.data; leaf = np.zeros(len(me.vertices), dtype=bool)
        for poly in me.polygons:
            if me.materials[poly.material_index].name == "Leaves": leaf[list(poly.vertices)] = True
        light = np.where(leaf[:, None], (front + back) * (1.15 / LEAF), front)
        c = np.ones((len(me.vertices), 4), dtype=np.float32); c[:, :3] = np.clip(light * GAIN, 0, 1)
        me.color_attributes["Col"].data.foreach_set("color", c.ravel()); me.uv_layers.remove(me.uv_layers["LM"])
        me.uv_layers.active = me.uv_layers[0]
        log(f"  {o.name}: planting light median {np.median(light):.3f}, p90 {np.percentile(light, 90):.3f}")
    log(f"baked vertex light for {len(green)} planting meshes ({count} faces, {RES} px scratch image), {time.time() - t:.0f} s")
    for o in meshes: o.hide_render = False
    for m in (M["cut"], M["cap"]): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
    subprocess.run(["python3", os.path.join(HERE, "pack_lightmaps.py"), tmp, OUT, str(GAIN)], check=True)


os.makedirs(OUT, exist_ok=True)
if BAKE: bake()
for o in lc.objects: o.hide_viewport = True                 # lamps stay in the .blend, and out of the export
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "oddalab_hero.blend"))
if EXPORT:
    runpy.run_path(os.path.join(HERE, "..", "tools", "skill", "scripts", "export_scroll_scene.py"), init_globals={"ARGS": ["--out", OUT]})
log("done")
