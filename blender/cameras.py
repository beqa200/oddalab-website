"""The camera path of the scroll tour: where the camera stands and what it looks at, stop by stop.

build_scene.py calls build() while it makes the scene. To change the path afterwards without baking the light again:

    python recamera.py --out ../site/public/hero       (or: blender -b -P recamera.py -- --out ../site/public/hero)

Positions are metres, Z up; the garden side of the building faces -Y. Frames are at 30 fps.
"""
import bpy, math
from mathutils import Vector

F_HERO, F_AROUND, F_FLOORS, F_PLAN, F_ARRIVE, F_INSIDE, F_END = 1, 110, 240, 330, 430, 440, 460
HOLD = {F_AROUND: 135, F_FLOORS: 265, F_PLAN: 350, F_ARRIVE: F_END}   # the camera rests at each stop while text is read
MARKERS = [("hero", F_HERO), ("around", F_AROUND), ("floors", F_FLOORS), ("plan", F_PLAN), ("inside", F_INSIDE)]


def keys(z5, mirror):
    """z5: floor level of the sample storey. mirror: the x the apartment was mirrored at."""
    eye = z5 + 1.62
    body, tower, stack = (-8, -1, 11), (4, -1, 13), (6, 0, 27)
    door = (2 * mirror - 7.4, -7.6, z5 + 1.35)             # the open balcony door, seen from the apartment's front door
    # desktop: text sits on the left, so the subject is framed right of centre
    desk = [
        (F_HERO,   (-55, -52.5, 20),    body,  0.33, -0.02),
        (56,       (-11.4, -70.4, 21),  body,  0.33, -0.02),
        (F_AROUND, (38, -58.8, 22.8),   body,  0.33, -0.02),
        (188,      (56, -5, 27),        tower, 0.26, 0.0),
        (F_FLOORS, (49, 55, 48),        stack, 0.30, -0.12),
        (F_PLAN,   (13.4, 19.5, 36.5),  (13.4, -2.6, z5), None, None),     # square to the plan, apartment right of centre
        (F_ARRIVE, (2 * mirror - 5.6, 3.9, eye), door, 0.12, 0.0),
    ]
    # phone: text sits at the bottom, so the subject is framed in the upper part of a tall screen
    phone = [
        (F_HERO,   (-68, -73, 28),      body,  0.0, 0.30),
        (56,       (-10, -93, 28),      body,  0.0, 0.30),
        (F_AROUND, (50, -72, 29),       tower, 0.0, 0.30),
        (188,      (76, -6, 33),        tower, 0.0, 0.28),
        (F_FLOORS, (62, 70, 54),        stack, 0.0, 0.24),
        (F_PLAN,   (10.0, 12.0, 35.5),  (10.0, 5.6, z5), None, None),      # steeply down: the plan fills the upper screen
        (F_ARRIVE, (2 * mirror - 5.6, 4.2, eye), (2 * mirror - 7.0, -7.6, z5 + 1.3), 0.0, 0.16),
    ]
    return desk, phone


def aim(P, S, sx, sy, vfov, aspect):
    """Where to point a camera at P so that the subject S lands at screen position (sx, sy), each -1..1."""
    P, S = Vector(P), Vector(S); d = S - P; dist = d.length
    az, el = math.atan2(d.y, d.x), math.asin(d.z / dist)
    tv = math.tan(math.radians(vfov) / 2)
    az += math.atan(sx * tv * aspect); el -= math.atan(sy * tv)
    return P + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * dist


def make_camera(sc, name, vfov, aspect, path):
    for old in (name, name + "Target"):                    # replace a camera that is already there
        if old in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[old], do_unlink=True)
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    cd.lens = 12 / math.tan(math.radians(vfov) / 2); cd.clip_start, cd.clip_end = 0.1, 500
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    tgt = bpy.data.objects.new(name + "Target", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, P, S, sx, sy in path:
        T = Vector(S) if sx is None else aim(P, S, sx, sy, vfov, aspect)      # sx None: S is the exact point to look at
        for fr in (f, HOLD.get(f, f)):
            cam.location = P; cam.keyframe_insert("location", frame=fr)
            tgt.location = T; tgt.keyframe_insert("location", frame=fr)
    return cam


def build(sc, z5, mirror, ceiling):
    """Makes HeroCam and PhoneCam. ceiling = (x0, x1, y0, y1, z, lift object name): the storey that comes back down over
    the apartment while the camera steps inside; the build stops if it would pass through a camera."""
    desk, phone = keys(z5, mirror)
    hero = make_camera(sc, "HeroCam", 46.4, 16 / 9, desk)
    make_camera(sc, "PhoneCam", 64.0, 0.5, phone)
    sc.camera = hero
    x0, x1, y0, y1, z, lift = ceiling; lift = bpy.data.objects[lift]; worst = 99.0
    for cam in [o for o in sc.objects if o.type == 'CAMERA']:
        for f in range(F_PLAN, F_END + 1):
            sc.frame_set(f); p = cam.matrix_world.translation
            if x0 < p.x < x1 and y0 < p.y < y1: worst = min(worst, (z + lift.matrix_world.translation.z) - p.z)
    sc.frame_set(F_HERO)
    if worst < 0.35: raise SystemExit("[cameras] the ceiling would pass through the camera: move the lift keys later")
    return worst
