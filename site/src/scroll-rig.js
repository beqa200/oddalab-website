// Scroll rig: scrubs a Blender timeline (camera + any animated objects, exported as one glTF clip) with page scroll,
// and tells the page which content "stop" (timeline marker) the camera is at.
//
//   const hero = await createScrollScene({ section: document.querySelector('.scroll3d'), base: './hero/' });
//
// Markup it expects (see index.html):  section.scroll3d > .scroll3d__stage > canvas + [data-stop="<marker name>"] panels,
// and optionally a .scroll3d__track after the stage: then the timeline plays over the height of that track, and whatever
// follows it in the section scrolls over the stage, which stays in place to the end of the section.
// Files it loads from `base`: stops.json and the .glb it names (both written by scripts/export_scroll_scene.py).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

export async function createScrollScene({
  section,                       // the tall element whose scroll distance drives the timeline
  canvas = section.querySelector('canvas'),
  track = section.querySelector('.scroll3d__track'),   // when present: the timeline plays over its height, not the whole section's
  base = './hero/',              // folder with stops.json + the .glb
  vhPerSecond = 60,              // scroll distance per second of Blender timeline, in viewport heights x 100
  damping = 7,                   // stiffness of the spring the camera follows the scroll on: higher = tighter; 0 = no smoothing
  maxDpr = 2,                    // device-pixel-ratio cap (use 1.5 on phones if the scene is heavy)
  maxPortraitFov = 80,           // on narrow screens the vertical FOV widens up to this, to keep the building in frame
  environment = true,            // neutral image-based light; pass a THREE.Texture to use your own, false for none
  background = null,             // CSS colour for the 3D background; null = transparent canvas (page shows through)
  exposure = 1,
  // Draco is left out on purpose: its decoder is over a megabyte. The model is packed with meshopt instead
  // (gltf-transform meshopt), whose decoder is a few kilobytes and is always registered below.
  antialias = null,              // null: on unless the screen is dense. Pass false when `draw` does its own (a composer)
  draw = null,                   // draw(renderer, scene, camera): replaces the plain render call (post-processing)
  onResize = null,               // onResize(width, height, pixelRatio): keep a composer the size of the canvas
  cameraName = null,             // pick a camera by name when the file has several (e.g. a separate phone camera)
  authoredAspect: aspectOverride = null, // the aspect that camera was framed for, when it is not the Blender render aspect
  setHeight = true,              // let the rig size the section from the timeline length
  debug = new URLSearchParams(location.search).has('debug'),
  onSetup,                       // onSetup(api): runs once before the first frame is drawn, and is awaited (lights, lightmaps)
  onReady, onStop, onProgress,   // onStop(name, index, stop)   onProgress(p 0..1, frame)
} = {}) {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const fail = (why) => { section.classList.add('scroll3d--static'); console.warn('[scroll3d] static fallback:', why); return null; };

  // ---- renderer (falls back to the static layout when WebGL is missing)
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: antialias ?? Math.min(devicePixelRatio, maxDpr) < 2, alpha: background === null, powerPreference: 'high-performance' });
  } catch (e) { return fail(e.message); }
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;


  // ---- data
  let stopsFile, gltf;
  try {
    stopsFile = await (await fetch(base + 'stops.json')).json();
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    // The model is named in stops.json, relative to `base`. A full URL or an absolute path works too,
    // for a model that is hosted somewhere else (a CDN, an asset store).
    gltf = await loader.loadAsync(new URL(stopsFile.glb, new URL(base, document.baseURI)).href);
  } catch (e) { renderer.dispose(); return fail(e.message); }
  const stops = stopsFile.stops;
  const scene = new THREE.Scene();          // a real Scene (gltf.scene is a Group: it can't carry an environment or background)
  scene.add(gltf.scene);
  const camera = (cameraName && gltf.cameras.find((c) => c.name === cameraName || c.parent?.name === cameraName)) || gltf.cameras[0];
  if (!camera) { renderer.dispose(); return fail('the .glb has no camera'); }
  const authoredFov = camera.fov, authoredAspect = aspectOverride || stopsFile.camera?.aspect || 16 / 9;

  if (background !== null) scene.background = new THREE.Color(background);
  if (environment) {
    if (environment === true) { const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose(); }
    else scene.environment = environment;
  }

  // ---- one clock for every clip. LoopOnce + never quite reaching the end keeps the actions scrubbable both ways.
  const mixer = new THREE.AnimationMixer(gltf.scene);
  const actions = [];
  let duration = 0;
  for (const clip of gltf.animations) {
    const a = mixer.clipAction(clip); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; a.play();
    actions.push(a); duration = Math.max(duration, clip.duration);
  }
  duration = Math.max(duration, stopsFile.duration || 0);

  // ---- objects tagged in Blender with custom properties show_from / hide_from = "<marker name>"
  const tOf = Object.fromEntries(stops.map((s) => [s.name, s.t]));
  const gated = [];
  scene.traverse((o) => {
    const a = o.userData.show_from, b = o.userData.hide_from;
    if (a !== undefined || b !== undefined) gated.push({ o, from: a !== undefined ? tOf[a] ?? 0 : -1, to: b !== undefined ? tOf[b] ?? 2 : 2 });
  });

  // ---- layout
  const panels = [...section.querySelectorAll('[data-stop]')].map((el) => ({ el, i: stops.findIndex((s) => s.name === el.dataset.stop) })).filter((p) => p.i >= 0);
  if (setHeight) { if (track) track.style.height = `${duration * vhPerSecond}vh`; else section.style.height = `${100 + duration * vhPerSecond}vh`; }
  const span = (r) => (track ? track.offsetHeight : r.height - innerHeight);       // the scroll distance of the whole timeline, px
  let lastW = 0, lastH = 0;
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    // phones change the viewport height while the address bar slides: ignore small height-only changes
    if (w === lastW && Math.abs(h - lastH) < 130 && matchMedia('(pointer: coarse)').matches && lastH) return;
    lastW = w; lastH = h;
    renderer.setPixelRatio(Math.min(devicePixelRatio, maxDpr));
    renderer.setSize(w, h, false);
    const aspect = w / h;
    camera.aspect = aspect;
    // narrower than the authored frame: keep the authored horizontal view (widen vertically), up to a limit
    const hfov = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(authoredFov) / 2) * authoredAspect);
    camera.fov = aspect >= authoredAspect ? authoredFov : Math.min(maxPortraitFov, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / aspect)));
    camera.updateProjectionMatrix();
    onResize?.(w, h, renderer.getPixelRatio());
    api?.onViewResize?.(aspect);
    invalidate();
  }

  // ---- scroll -> progress
  let target = 0, current = -1, speed = 0, activeStop = -1, visible = true, raf = 0, last = 0, ready = false, disposed = false;
  function readScroll() {
    const r = section.getBoundingClientRect(), total = span(r);
    target = total > 0 ? clamp(-r.top / total) : 0;
  }
  const nearest = (p) => { let k = 0; for (let i = 1; i < stops.length; i++) if (Math.abs(stops[i].t - p) < Math.abs(stops[k].t - p)) k = i; return k; };

  let hud = null;
  if (debug) { hud = document.createElement('div'); hud.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:9999;font:12px/1.4 ui-monospace,monospace;background:#000c;color:#fff;padding:6px 8px;border-radius:4px;pointer-events:none'; document.body.append(hud); }

  function apply(p, dt = 0) {
    p = clamp(p);
    // an action that ever reaches either end is "finished" and pauses itself, which would freeze the camera for good
    for (const a of actions) { a.paused = false; a.enabled = true; }
    mixer.setTime(Math.min(p * duration, duration - 1e-3));
    for (const g of gated) g.o.visible = p >= g.from - 1e-3 && p < g.to - 1e-3;
    const k = nearest(p);
    section.style.setProperty('--p', p.toFixed(4));
    for (const { el, i } of panels) {
      // --near: 1 at the stop, 0 half-way to its neighbours; use it for fades and slides in CSS
      const prev = i > 0 ? stops[i - 1].t : stops[i].t - 1, next = i < stops.length - 1 ? stops[i + 1].t : stops[i].t + 1;
      const half = p < stops[i].t ? (stops[i].t - prev) / 2 : (next - stops[i].t) / 2;
      el.style.setProperty('--near', clamp(1 - Math.abs(p - stops[i].t) / half).toFixed(3));
      el.classList.toggle('is-active', i === k);
      el.classList.toggle('is-past', i < k);
      if (i !== k) el.setAttribute('inert', ''); else el.removeAttribute('inert');
    }
    if (k !== activeStop) { activeStop = k; section.dataset.stop = stops[k].name; onStop?.(stops[k].name, k, stops[k]); }
    const frame = stopsFile.frame_start + p * (stopsFile.frame_end - stopsFile.frame_start);
    onProgress?.(p, frame);
    if (hud) hud.textContent = `p ${p.toFixed(3)}  frame ${frame.toFixed(0)}  stop ${stops[k].name}  ${renderer.info.render.calls} calls  ${renderer.info.render.triangles.toLocaleString()} tris`;
    // the page moves a camera of its own here (the walk through the rooms): after the timeline has been set, so that it
    // can start from where the timeline's camera is now, and before the drawing
    const busy = api.onFrame ? api.onFrame(dt) === true : false;
    const eye = api.view || camera;                                 // that camera wins while it is set
    if (draw) draw(renderer, scene, eye); else renderer.render(scene, eye);
    if (!ready) { ready = true; section.classList.add('is-ready'); onReady?.(api); }
    return busy;
  }

  function frame(now) {
    raf = 0;
    if (disposed || !visible) return;
    // rAF's timestamp can be earlier than a performance.now() taken in the same frame: never let dt go negative
    const dt = last ? clamp((now - last) / 1000, 0.001, 0.1) : 1 / 60; last = now;
    readScroll();
    let goal = api.hold ?? target;
    if (reduce.matches) goal = stops[nearest(goal)].t;              // reduced motion: cut from stop to stop, no travelling
    // The camera follows the scroll like a weight on a spring that does not swing (critically damped): it sets off
    // gently and comes to rest gently, so a wheel's steps do not show. `damping` is how stiff the spring is.
    let next = goal;
    if (current < 0 || damping <= 0 || reduce.matches) speed = 0;
    else {
      const w = damping * 0.84, x = w * dt, e = 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x), c = current - goal, t = (speed + w * c) * dt;
      speed = (speed - w * t) * e; next = goal + (c + t) * e;
    }
    const settled = Math.abs(goal - next) < 0.0004 && Math.abs(speed) < 0.004;
    if (settled) speed = 0;
    current = clamp(settled ? goal : next);
    const busy = apply(current, dt);
    if (!settled || busy) raf = requestAnimationFrame(frame);      // render only while something is moving
  }
  function invalidate() { if (!raf && !disposed) { last = 0; raf = requestAnimationFrame(frame); } }

  const ro = new ResizeObserver(resize); ro.observe(canvas);
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) invalidate(); }, { rootMargin: '10% 0px' });
  io.observe(section);
  addEventListener('scroll', invalidate, { passive: true });
  reduce.addEventListener?.('change', invalidate);
  canvas.addEventListener('webglcontextlost', (e) => e.preventDefault());
  canvas.addEventListener('webglcontextrestored', () => { current = -1; invalidate(); });

  const api = {
    scene, camera, renderer, gltf, stops, mixer,
    get progress() { return current; },
    invalidate,                                                     // call after you change the scene yourself
    view: null,                                                     // set to a camera to draw from it instead of the timeline's camera
    onViewResize: null,                                             // onViewResize(aspect): keep that camera's projection right
    onFrame: null,                                                  // onFrame(seconds): runs before each drawing, once the timeline is set; return true to be drawn again next frame
    hold: null,                                                     // set to a progress (0..1) to keep the timeline there, whatever the scroll says
    scrollOf(t) { const r = section.getBoundingClientRect(); return scrollY + r.top + t * span(r); },   // where the page is when the timeline is at t
    scrollToStop(name, behavior = 'smooth') {
      const s = stops.find((x) => x.name === name); if (!s) return;
      scrollTo({ top: api.scrollOf(s.t), behavior: reduce.matches && behavior === 'smooth' ? 'auto' : behavior });
    },
    dispose() {
      disposed = true; cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); removeEventListener('scroll', invalidate);
      scene.traverse((o) => { o.geometry?.dispose(); for (const m of [].concat(o.material || [])) { for (const v of Object.values(m)) v?.isTexture && v.dispose(); m.dispose(); } });
      scene.environment?.dispose?.(); renderer.dispose(); hud?.remove();
    },
  };
  await onSetup?.(api);
  resize(); invalidate();
  return api;
}
