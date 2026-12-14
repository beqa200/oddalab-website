# Performance, loading and fallbacks

A hero is the first thing on the page: it competes with the headline for the visitor's first second. Decide the
budget before modelling, check it on every export, and measure on real hardware.

## Budgets (starting points; tighten for phone-first audiences)
| | Target | Hard limit |
|---|---|---|
| `.glb` download (compressed) | ≤ 3 MB | 5 MB |
| Triangles on screen | ≤ 150k | 300k |
| Draw calls | ≤ 60 | 120 |
| Texture size | 1024–2048 px | 2048 px |
| Frame rate while scrolling | 60 fps laptop, 50+ fps recent phone | 30 fps |

`node scripts/check_glb.mjs scene.glb` reports all of these except frame rate; `scripts/measure_fps.mjs` measures that.

## Making the model lighter (in rough order of payoff)
1. **Delete what the camera never sees**: backs of neighbouring buildings, interiors of floors that are never
   entered, undersides. Scrub the timeline and hide anything that never enters the frame.
2. **Join static meshes that share a material**: draw calls, not triangles, are what usually hurts phones. Keep
   separate only what moves, what is tagged `show_from`/`hide_from`, and what needs its own material.
3. **Instances** for repeated things (windows, balconies, trees) instead of unique copies.
4. **Textures**: 2048 px at most, WebP inside the glb (`--webp`), or KTX2/Basis when GPU memory matters (many large
   textures on phones). Share one atlas across facade pieces where possible.
5. **Compress geometry**: `--draco` (smaller download, a decoder to load) or meshopt via `gltf-transform`.
6. **Bake light** instead of computing it: no shadow maps, no extra lights, unlit materials for baked interiors.
7. Decimate curved or dense meshes; replace distant context with low boxes.

## Rendering cost on the page
- The rig **draws only while scroll is moving** and stops when the section is off screen. Keep it that way: no
  always-on animation loop, no clock-driven effects in the hero unless the budget has room.
- Cap device pixel ratio (`maxDpr`: 2 on desktop, 1.5 on phones for heavy scenes). 3× phones otherwise draw nine
  times the pixels of a 1× screen.
- Post-processing (bloom, depth of field, ambient occlusion) roughly doubles the per-frame cost: desktop only, and
  measure before keeping it.
- Transparent materials are sorted and drawn last; many overlapping glass layers get expensive. Use opaque dark
  glass with reflections for facades.

## Loading order
1. HTML + CSS + the **first still** (`<link rel="preload" as="image">`): the headline and a picture are on screen
   immediately. This is what the page's largest-contentful-paint should be, not the canvas.
2. three.js and the rig as a module (lazy-import them if the section is below the fold).
3. `scene.glb`; on the first drawn frame the section gets `.is-ready` and the canvas fades in over the still. Because
   the still was rendered from the same camera, the swap is nearly invisible.
4. Anything only needed later (interior, high-detail textures) on the stop before it is seen.
Never block the headline or the page's main interaction on the 3D.

## Phones
- Test portrait at 390 px: check framing (see `maxPortraitFov`, or a dedicated phone camera) and that copy stays
  clear of the bottom browser bar.
- Thermal throttling is real: a scene that runs at 60 fps for ten seconds can drop after a minute. Render on demand
  avoids most of it.
- iOS limits WebGL memory tightly; large uncompressed textures crash the tab. Keep total texture pixels modest or
  use KTX2.
- Low-power devices: if the first frames are slow (`renderer.info`, or a quick timing of the first few renders),
  lower `maxDpr` or switch the section to `scroll3d--static`.

## Fallbacks
| Condition | Result | How |
|---|---|---|
| Loading | first still + headline | CSS, before any script |
| No WebGL / glb fails | stacked blocks with stills | rig adds `scroll3d--static` |
| `prefers-reduced-motion` | camera cuts stop to stop | rig (or opt into the static layout yourself) |
| WebGL context lost | redraws when restored | rig listens for it |
| Save-Data / very slow connection | consider static layout | check `navigator.connection?.saveData` before creating the rig |

## Measuring
- `node scripts/measure_fps.mjs <url>` and again with `--mobile`. It names the GPU: if that says SwiftShader or
  llvmpipe (headless, CI, cloud machines), the browser is drawing on the CPU and the result is meaningless.
- Hand-test on a mid-range Android phone and an iPhone, on mobile data once.
- Lighthouse for load metrics; the 3D should not be the largest contentful paint or block interactivity.
- Report what was measured and on which device. "Runs fine" without a device is not a measurement.

## Frame sequence: the pre-rendered alternative
When the model can't meet the budget or must look film-rendered: render the camera path in Blender to frames, and
scrub them on scroll (draw the frame for the current progress onto a 2D canvas).
- 120–300 frames, WebP or AVIF at ~1600 px wide; preload the first frames, load the rest progressively, and show the
  nearest loaded frame. Budget 8–25 MB in total, which is why this is the fallback and not the default.
- A video file only scrubs smoothly if every frame is a keyframe, which makes it as large as the frame sequence;
  seeking ordinary video on scroll stutters, badly on phones.
- Keep `stops.json` and the same panels: only the drawing changes. Offer a smaller set for phones.
- Costs: no real-time interaction afterwards (no orbit, no apartment picking), fixed resolution, every change needs
  a re-render. For a company whose product is real-time 3D, it also undersells the product.
