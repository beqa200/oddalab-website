---
name: scroll-3d-building
description: Build a scroll-driven 3D section for a website where the camera travels around and into a 3D building as the visitor scrolls and content panels appear at each stage (three.js + a Blender camera timeline). Covers authoring the camera path and stops in Blender, exporting one .glb plus a stops file, a ready scroll rig that scrubs the timeline and syncs HTML content, entering the building, performance budgets, phone layout, reduced-motion and no-WebGL fallbacks, and testing. Use this whenever someone wants a 3D hero, scrollytelling with a 3D model, a camera that moves on scroll, a "fly around then go inside" building intro, a scroll-linked three.js or WebGL scene, or asks how to sync page content with a 3D camera, even if they don't say "scroll-driven". Also use it to debug such a section (camera frozen or jumpy, content out of sync, slow on phones).
---

# Scroll-driven 3D building section

The visitor scrolls; a camera travels around a building and then inside it; a new piece of content appears at each
stage. This skill gives one way to build that which stays easy to change: **the Blender timeline is the scroll.**

- The camera, and anything else that moves (a door opening, a roof lifting, floors separating), is animated on one
  Blender timeline and exported as a single animation clip inside one `.glb`.
- Each **timeline marker** is a content **stop** (`hero`, `around`, `inside`…). Marker names become
  `data-stop="…"` on the HTML panels.
- On the page, scroll position maps linearly to timeline time. A small rig (`assets/starter/scroll-rig.js`) scrubs
  the clip, shows the panel of the nearest stop, and renders only while something moves.

Why this shape: the person shaping the shot works in Blender where they can see it, pacing is changed by moving
keyframes and markers instead of editing numbers in code, and the page code never needs to know the path.

## Choose the approach first

| Situation | Use |
|---|---|
| The site sells real-time 3D, or the model is light enough (see budgets) | **Real-time three.js** (this skill's default). It proves the product and stays sharp on any screen. |
| The model can't be made light enough, or needs film-quality lighting | **Pre-rendered frames** scrubbed on scroll (`references/performance.md` § Frame sequence). Heavier to download, not interactive. |
| Interior is much heavier than the exterior | Real-time exterior, then **load the interior late** and cross over to it (`references/going-inside.md`). |
| Someone proposes AI-generated video for the building | Read `references/ai-video.md` first: fine for mood clips, wrong for the building itself. |

## Workflow

Work in this order; each step has a check before the next.

### 1. Write the stop table with the person
Before touching Blender, agree a table: stop name, what the camera shows, the content that appears, roughly how long
the visitor should scroll to get there. Three to six stops is the comfortable range; more than that and the section
feels endless. Example for "building, around it, inside":

| Stop | Camera | Content | Timeline |
|---|---|---|---|
| `hero` | three-quarter view, whole building | H1 + one line | frame 1 |
| `around` | has orbited to the far side | what we do | frame 100, hold to 130 |
| `approach` | low, facing the entrance | how it works | frame 180 |
| `door` | at the doorway, door open | a proof point | frame 240 |
| `inside` | standing in a room | call to action | frame 300 |

### 2. Author the timeline in Blender
Read `references/blender-timeline.md`. In short: camera on a *Track To* target, keyframes at the stops, short holds
where text must be read, markers named in lower-case, optional `show_from` / `hide_from` custom properties on objects
that should appear or disappear at a stop. Blender can be driven through a Blender MCP connection or headless
(`blender -b file.blend -P script.py`).

To see the whole pipeline working before any real model exists, export the built-in demo:
```bash
blender -b -P scripts/export_scroll_scene.py -- --demo --stills --out site/public/hero
```

### 3. Export
```bash
blender -b building.blend -P scripts/export_scroll_scene.py -- --out site/public/hero --stills
```
Writes `scene.glb` (one clip, camera included, animation sampled so constraints are baked in), `stops.json`
(markers as 0..1 positions, timeline length, camera FOV and aspect) and, with `--stills`, a JPEG per stop used as the
loading poster and the no-3D fallback. The script first validates the scene and stops with a clear message when the
camera, its animation or the markers are missing. `--draco` and `--webp` shrink the file; `--no-export` only validates.

### 4. Check the budget
```bash
node scripts/check_glb.mjs site/public/hero/scene.glb
```
Prints size, triangles, draw calls, textures, the clip and the stop tags, and fails over budget (defaults: 5 MB,
150k triangles, 120 draw calls, 2048 px textures; change with `--max-…`). Fix the model before writing page code:
no amount of code makes a 40 MB hero load fast. Details and remedies: `references/performance.md`.

### 5. Put it on the page
Copy `assets/starter/` (`scroll-rig.js`, the markup pattern in `index.html`, `styles.css`, `main.js`) and adapt it;
`references/web-rig.md` explains the markup contract, the options, framework integration (React/Next/Vue) and the
GSAP/Lenis alternative. The essentials:

```html
<section class="scroll3d">
  <div class="scroll3d__stage">                    <!-- sticky, one viewport tall -->
    <canvas class="scroll3d__canvas" aria-hidden="true"></canvas>
    <article class="scroll3d__panel" data-stop="hero"> … real text … </article>
    <article class="scroll3d__panel" data-stop="around"> … </article>
  </div>
</section>
```
```js
const hero = await createScrollScene({ section, base: './hero/', vhPerSecond: 60 });
```
The rig sets the section's height from the timeline length, so scroll distance always matches the animation.
Open the page with `?debug` to see progress, the current Blender frame and the active stop while scrolling: that is
how you find which frame a marker should move to.

### 6. Go inside
Entering the building is where these sections usually break (clipping through walls, a black or washed-out
interior, a heavy interior blocking the first paint). Read `references/going-inside.md` before building that part.

### 7. Make it hold up
- **Phones**: check a 390 px wide portrait screen. The rig widens the vertical field of view to keep the authored
  horizontal framing; if the building still doesn't fit, add a second camera for phones (`cameraName`).
- **Reduced motion**: with `prefers-reduced-motion`, the rig cuts from stop to stop instead of travelling. Keep it.
- **No WebGL / load failure**: the section gets the class `scroll3d--static` and becomes normal stacked blocks with
  the stills. Test it once (`chrome --disable-3d-apis`).
- **Content is real HTML** inside the panels, not text drawn in the canvas: search engines, screen readers and
  translation all depend on it. Inactive panels are made `inert` so focus never lands on hidden links.

### 8. Test on a real GPU
```bash
node scripts/measure_fps.mjs http://localhost:5173/            # desktop
node scripts/measure_fps.mjs http://localhost:5173/ --mobile   # phone-sized viewport, 3x pixels
```
It scrolls the section at constant speed in real Chrome and reports average fps and slow frames, and names the GPU.
Headless or cloud browsers usually draw in software (SwiftShader, llvmpipe): those numbers mean nothing, and the
script says so. Then try it by hand on at least one mid-range Android phone and one iPhone.

## Done means

- The stop table matches what the page does: every marker has a panel, every panel a marker.
- `check_glb.mjs` passes; first still is preloaded and visible before the 3D arrives.
- Scrolling down and back up gives the same picture at the same place (no drift, no frozen camera).
- 50+ fps on a laptop GPU and a recent phone, measured, with the device named.
- Portrait phone, reduced motion and no-WebGL each checked once.
- The person has been told what was measured and on what, and what wasn't tested.

## Traps that cost hours (each one was hit building this)

- **Camera freezes after the first movement.** A three.js action that reaches either end of its clip "finishes" and
  pauses itself; any later scrub is ignored. Never let time reach the clip's end or go below zero, and re-enable the
  actions before each scrub (the rig does both). A negative frame delta causes the same thing: the timestamp
  `requestAnimationFrame` passes can be *earlier* than a `performance.now()` taken moments before.
- **Everything renders black.** `gltf.scene` is a `Group`; `environment` and `background` only work on a real
  `THREE.Scene`. Wrap it.
- **Framing differs from Blender.** glTF stores a vertical FOV. Export the camera's FOV and render aspect
  (`stops.json` has both) and keep the horizontal view on narrow screens.
- **Things Blender animates that the file can't carry**: lens/FOV changes, depth of field, visibility keyframes,
  material and geometry-nodes animation. Move the camera instead of zooming; use `show_from`/`hide_from`; bake the rest.
- **`position: sticky` silently stops working** when any ancestor has `overflow: hidden/auto` or a transform. Check
  ancestors before debugging the 3D.
- **Canvas flickers on phones while scrolling.** The browser bar changes the viewport height; resizing the canvas on
  every change re-allocates buffers. Size the stage with `100lvh` and ignore small height-only changes (the rig does).
- **Deep links and state restored on load** must run after the scene is built, or they act on nothing.

## Files

- `scripts/export_scroll_scene.py` — Blender: validate, export `scene.glb` + `stops.json`, render stills, build a demo.
- `scripts/check_glb.mjs` — budget and sanity check of the exported file (Node, no dependencies).
- `scripts/measure_fps.mjs` — smoothness test in real Chrome (needs `playwright`).
- `assets/starter/` — working page: `scroll-rig.js` (the rig), `index.html`, `styles.css`, `main.js`.
- `references/blender-timeline.md` — authoring the camera, stops, moving parts, what exports and what doesn't.
- `references/web-rig.md` — markup contract, options, CSS hooks, frameworks, GSAP/Lenis, debugging.
- `references/going-inside.md` — door path, cutaways, late-loaded interiors, lighting change, scale.
- `references/performance.md` — budgets, compression, loading order, phones, fallbacks, frame-sequence alternative.
- `references/ai-video.md` — where AI-generated video fits and where it doesn't.
