# The page side: scroll rig, markup and hooks

`assets/starter/scroll-rig.js` is about 200 lines with no dependency beyond three.js. Read it before changing it;
the comments explain each guard.

## Markup contract
```html
<section class="scroll3d">                 <!-- tall: the rig sets height = 100vh + timeline seconds × vhPerSecond -->
  <div class="scroll3d__stage">            <!-- position: sticky; top: 0; one viewport tall -->
    <canvas class="scroll3d__canvas" aria-hidden="true"></canvas>
    <article class="scroll3d__panel" data-stop="hero">
      <img class="scroll3d__still" src="hero/stills/hero.jpg" alt="">     <!-- poster / fallback -->
      <div class="scroll3d__copy"> <h1>…</h1> <p>…</p> </div>
    </article>
    …one panel per marker…
  </div>
</section>
```
The canvas is decoration (`aria-hidden`); the meaning lives in the panels as normal HTML. One `<h1>` in the first
panel, `<h2>` in the rest.

## What the rig sets, for CSS to use
| Hook | Where | Meaning |
|---|---|---|
| `.is-ready` | section | first 3D frame has been drawn (fade the canvas in, hide the poster) |
| `.scroll3d--static` | section | no WebGL or load failed: lay panels out as normal blocks with stills |
| `data-stop="name"` | section | the active stop (style the header, switch themes) |
| `--p` | section | overall progress 0..1 (progress bars, parallax) |
| `.is-active`, `.is-past` | panel | this panel's stop is the nearest one / is behind |
| `--near` | panel | 1 at the stop, 0 half-way to its neighbours: drive opacity and slide with it |
| `inert` | inactive panels | keeps keyboard focus and screen readers out of hidden copy |

"Active" is simply the nearest stop, so a panel is on screen from half-way before its stop to half-way after.
To hold a panel longer, add a hold in Blender rather than special-casing code.

## Options
`section`, `canvas`, `base` (folder with `stops.json` + glb), `vhPerSecond` (scroll length), `damping` (follow
tightness; 0 = none), `maxDpr`, `maxPortraitFov`, `environment` (true / a texture / false), `background` (CSS colour
or null for transparent), `exposure`, `dracoPath`, `cameraName`, `setHeight`, `debug`, and callbacks `onReady(api)`,
`onStop(name, index, stop)`, `onProgress(p, frame)`.

Returned `api`: `scene`, `camera`, `renderer`, `gltf`, `stops`, `progress`, `invalidate()`, `scrollToStop(name)`,
`dispose()`. It is `null` when the page fell back to the static layout: always handle that.

## Hooks: things to do on stops and progress
- **Change look by stage** in `onProgress`: ramp `renderer.toneMappingExposure`, `scene.environmentIntensity` or
  `camera.fov` (then `camera.updateProjectionMatrix()`) between two stops' `t` values. Call nothing else: the rig
  renders right after the callback.
- **Load late** in `onStop`: when the stop before the interior becomes active, fetch the interior `.glb`, add it to
  `api.scene`, then `api.invalidate()`.
- **Your own animation outside the timeline** (a pulsing marker, hover highlight): change the scene, then call
  `api.invalidate()`; the rig only draws when asked or when scroll moves.
- **Navigation**: `api.scrollToStop('inside')` for buttons and in-page links.

## Using it in a framework
- It needs the DOM and WebGL, so run it on the client only: in React/Next, inside `useEffect` with a dynamic
  `import('./scroll-rig.js')` (and `'use client'`); in Vue, `onMounted`. Return `api?.dispose()` from the cleanup so
  navigating away frees GPU memory; without it every visit leaks a WebGL context and the browser eventually kills one.
- With a bundler, `npm i three` and drop the import map from the starter. Import only what is used so three.js
  tree-shakes; load the rig lazily when the section is near the viewport if it is not the first thing on the page.
- Serve `.glb` with long cache headers and a hashed filename; serve it compressed (Brotli helps uncompressed glb).
- React Three Fiber works too (`useGLTF`, `useAnimations`, `frameloop="demand"`), but keep the same idea: one clip,
  time set from scroll, no per-frame React state.

## GSAP ScrollTrigger or Lenis instead of the built-in scroll code
The rig reads scroll itself and smooths with exponential damping, which is enough for one section. Reach for
libraries when the page already uses them or needs more:
- **GSAP ScrollTrigger**: pinning mixed with other scroll animations, snapping to stops
  (`snap: stops.map(s => s.t)`), timelines for the DOM. Drive the rig from it by setting `damping: 0`, and in
  `onUpdate` set scroll-linked DOM tweens; or replace `readScroll()` with `self.progress`. GSAP, including
  ScrollTrigger, is free for commercial use under its standard licence since its move to Webflow.
- **Lenis** (smooth wheel scrolling): fine with sticky layouts; set `damping` lower so smoothing isn't applied twice.
- Avoid scroll-jacking (taking over the wheel to force one stop per gesture). It breaks trackpads, keyboards and
  screen readers, and people leave.

## Debugging
- `?debug` shows progress, Blender frame, active stop, draw calls and triangles.
- Camera never moves: see "Traps" in SKILL.md (finished action, negative delta).
- Camera moves but content is early/late: move the marker in Blender to the frame shown in the HUD and re-export.
- Sticky stage scrolls away: an ancestor has `overflow` or `transform` set.
- Jumpy on trackpads: raise `damping` a little (6–10) and check nothing else is animating layout on scroll.
- Blurry on desktop, slow on phones: `maxDpr` (2 desktop; 1.5 on phones for heavy scenes).
