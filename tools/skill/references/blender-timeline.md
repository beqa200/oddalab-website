# Authoring the scroll timeline in Blender

The whole scroll experience is one Blender timeline. Whoever shapes it should be able to scrub the timeline and see
exactly what the visitor will see while scrolling.

## Scene basics
- Work in **metres at real scale** (a door is ~2.1 m, a storey ~3 m, eye height ~1.6 m). Interiors look wrong fast
  when the scale is off, and near/far clipping values assume real sizes.
- Put the building near the origin. Very large coordinates cost depth precision and cause flickering surfaces.
- Set the render resolution to the aspect you design for (1920×1080). The export records it so the page can keep the
  same framing.
- Set the frame rate once (30 fps) and don't change it later: stops are stored as fractions of the frame range.

## Camera
- One active camera. Give it a **Track To** constraint aimed at an empty (`CamTarget`) and animate *both* the camera
  position and the target. This gives smooth, predictable aiming with few keyframes, and the export samples the
  result so the constraint is baked into the file.
- Pick the lens for the tightest space the camera enters and keep it for the whole path: 24–28 mm (full-frame) reads
  well inside rooms and still looks natural outside. **Lens changes are not exported** (glTF has no FOV animation):
  dolly instead of zooming, or change FOV in page code (`references/web-rig.md` § Hooks).
- Clip start 0.1 m, clip end just beyond the farthest thing visible. A tiny clip start with a huge clip end wastes
  depth precision.
- Keep the camera level (no roll) unless the shot needs it. Rolling on scroll makes people queasy.

## Keyframes, stops and pacing
- Put a keyframe pair at every stop. Add a **hold** (the same pose a few frames later) wherever text has to be
  read: scroll keeps moving but the picture rests, which is what makes the content feel attached to the stop.
- Scroll maps **linearly** to frames, so the frames between two stops *are* the scroll distance between them. With
  the default `vhPerSecond: 60` at 30 fps, 50 frames ≈ one viewport height of scrolling. A full orbit needs more
  frames than a short push-in.
- Use Bezier interpolation with gentle ease in and out of each stop. Avoid fast camera moves: a visitor can scroll
  a whole stop in a fraction of a second, and smoothing can only do so much.
- Add a **timeline marker** at each stop (hover the timeline, `M`, then rename with `F2`). Names: lower-case letters,
  digits, `-`, `_` (`hero`, `around`, `inside`). The first marker belongs on the first frame.
- Set the scene frame range to exactly the first and last stop (plus a final hold if the last panel needs it).

## Things that move with the scroll
Anything keyed on the same timeline is exported in the same clip and scrubbed with the camera, in sync and reversible:
a door swinging open as the camera reaches it, a roof lifting off, floors separating into an exploded view, a lift
rising. Key object **location / rotation / scale** (those export); parent a door leaf to a hinge empty and rotate
the empty.

## Showing and hiding things at a stop
glTF can't animate visibility, so tag objects instead. Add a custom property (Object properties > Custom Properties):

| Property | Value | Effect on the page |
|---|---|---|
| `show_from` | a marker name | hidden until scroll reaches that stop |
| `hide_from` | a marker name | hidden from that stop on |

Typical uses: hide the neighbourhood and trees once the camera is inside (fewer things to draw, nothing poking
through walls); show furniture only from the stop before entering; hide a facade panel the camera passes through.
Tag a parent empty to switch a whole group.

## Materials and light that survive export
- Use **Principled BSDF** with image textures or plain values. Procedural textures, most node setups and anything
  renderer-specific don't export: bake them to images first.
- Prefer **baked lighting** for interiors (bake diffuse light to a lightmap or into the base colour): it looks far
  better than real-time lights and costs nothing at run time. Outside, a neutral environment light plus the baked
  ambient occlusion is usually enough.
- Lamps are not exported unless `--lights` is passed; Blender and three.js disagree about light units, so lit-in-code
  or baked is more predictable.
- Apply scale (`Ctrl+A`) on objects with non-uniform scale and check normals face outward: single-sided walls seen
  from inside vanish.

## What does not export (and what to do)
| In Blender | In the file | Do instead |
|---|---|---|
| Lens / FOV keyframes | ignored | move the camera; or change FOV in code |
| Depth of field | ignored | leave it out, or a light post effect on desktop only |
| Hide/show keyframes | ignored | `show_from` / `hide_from` |
| Material or shader animation | ignored | swap in code on a stop, or bake |
| Geometry Nodes / modifiers animated over time | frozen at export frame | bake to keyed transforms or separate objects |
| Modifiers on meshes with shape keys | not applied | apply by hand first |
| Curves the camera follows | fine: sampled | nothing (the export samples every frame) |

## Export and stills
`scripts/export_scroll_scene.py` does the export with the right options: one clip for the whole scene (Scene mode,
not split per object), animation sampled every frame and slid to start at 0 s, cameras and custom properties
included, modifiers applied, Y-up. Run with `--no-export` to validate only. `--stills` renders one JPEG per marker
with the scene's own render settings (set a fast engine and a modest sample count first); they double as the
loading poster and the no-3D fallback, and because they come from the same camera they line up with the 3D exactly.

Through a Blender MCP connection, run it inside the open Blender instead:
```python
import runpy
runpy.run_path("/path/to/export_scroll_scene.py", init_globals={"ARGS": ["--out", "/path/site/public/hero", "--stills"]})
```
