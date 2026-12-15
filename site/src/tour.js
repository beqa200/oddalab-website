// The scroll tour: loads the 3D scene, applies the light that was baked in Blender, and draws it with a soft glow.
// Loaded on demand so that three.js stays out of the first paint.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createScrollScene } from './scroll-rig.js';
export { createWalk } from './walk.js';                   // the walk-through shares this chunk (it needs three.js too)

const BASE = './hero/';
// Materials that glow, reflect or are lit per vertex: they take no lightmap.
const UNBAKED = new Set(['WallCut', 'Cap', 'Lamp', 'Shade', 'AquaLine', 'AquaRing', 'Frame', 'Glass', 'Plinth', 'Leaves', 'Bark', 'Skyline']);

// Overall exposure of the baked light (lamps, lines and the backdrop are not affected).
const EXPOSURE = 1.1;

const texture = (url) => new Promise((ok, fail) => new THREE.TextureLoader().load(url, ok, undefined, fail));

// What the glass reflects: a dusk sky, deep blue overhead, a warm band at the horizon, dark ground.
function duskSky(renderer) {
  const c = document.createElement('canvas'); c.width = 64; c.height = 256;
  const g = c.getContext('2d'), grad = g.createLinearGradient(0, 0, 0, 256);
  for (const [t, col] of [[0, '#070d24'], [0.30, '#16224f'], [0.44, '#4a4470'], [0.495, '#d99468'], [0.52, '#3a2a3a'], [0.56, '#0d1018'], [1, '#05060a']]) grad.addColorStop(t, col);
  g.fillStyle = grad; g.fillRect(0, 0, 64, 256);
  const tex = new THREE.CanvasTexture(c); tex.mapping = THREE.EquirectangularReflectionMapping; tex.colorSpace = THREE.SRGBColorSpace;
  const pm = new THREE.PMREMGenerator(renderer), env = pm.fromEquirectangular(tex).texture;
  pm.dispose(); tex.dispose();
  return env;
}

export async function startTour(section, { onStop, onProgress } = {}) {
  // Tall screens get the camera that was framed for them (PhoneCam in the .blend).
  const tall = matchMedia('(max-aspect-ratio: 4/5)').matches;
  // Phones and modest machines skip the glow pass. A fast machine that turns out to be slow drops it too (see draw).
  const forced = window.__tourQuality;
  let lite = forced ? forced === 'lite' : tall || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency || 8) < 4;
  let composer = null, bloom = null, pass = null, backdrop = null, api = null;
  const size = new THREE.Vector2(1, 1), view = [];

  // Everything the scene needs besides the model starts loading now, alongside it.
  const assets = (async () => {
    const info = await (await fetch(BASE + 'lightmaps.json')).json();
    const names = Object.keys(info.maps);
    const [bg, ...maps] = await Promise.all([texture('./brand/bg-wave-a.jpg'), ...names.map((n) => texture(BASE + info.maps[n]))]);
    return { info, bg, maps: Object.fromEntries(names.map((n, i) => [n, maps[i]])) };
  })();
  assets.catch(() => {});                                   // reported below, by the await in onSetup

  function fitBackdrop(w, h) {                              // the same crop as CSS background-size: cover
    if (!backdrop) return;
    const img = backdrop.image.width / backdrop.image.height, view = w / h;
    backdrop.repeat.set(view > img ? 1 : view / img, view > img ? img / view : 1);
    backdrop.offset.set((1 - backdrop.repeat.x) / 2, (1 - backdrop.repeat.y) / 2);
  }

  function buildComposer(renderer, scene, camera) {
    const target = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, target);
    pass = new RenderPass(scene, camera); composer.addPass(pass);
    bloom = new UnrealBloomPass(size.clone(), 0.30, 0.7, 0.96);  // strength, radius, threshold: only lamps and the aqua lines pass
    composer.addPass(bloom);
    composer.addPass(new OutputPass());
  }

  let lastDraw = 0, slow = 0, counted = 0;
  api = await createScrollScene({
    section,
    base: BASE,
    vhPerSecond: 48,
    environment: false,
    background: '#060914',                  // replaced by the brand backdrop below; opaque, so the glow pass has something to add to
    antialias: lite,                        // the composer brings its own multisampling
    cameraName: tall ? 'PhoneCam' : 'HeroCam',
    authoredAspect: tall ? 0.5 : null,      // PhoneCam was framed for a 1:2 screen
    maxPortraitFov: 78,
    maxDpr: tall ? 1.5 : 2,
    onStop,
    onProgress(p, frame) {
      const a = Math.min(1, Math.max(0, (frame - 366) / 44)), o = a * a * (3 - 2 * a);
      for (const m of view) m.opacity = o;
      onProgress?.(p, frame);
    },
    async onSetup({ scene, renderer, camera, gltf }) {
      const { info, bg, maps } = await assets;
      section.dataset.camera = camera.name;                 // which authored camera is in use (read by tools/checks.mjs)
      renderer.toneMapping = THREE.NeutralToneMapping;      // keeps the brand aqua and the lamp amber saturated
      scene.environment = duskSky(renderer); scene.environmentIntensity = 0.35;
      backdrop = bg; bg.colorSpace = THREE.SRGBColorSpace; scene.background = bg;
      for (const t of Object.values(maps)) { t.flipY = false; t.channel = 1; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; }

      // The view from the balcony (a skyline on a distant plane) fades in while the camera comes down to the apartment.
      for (const name of ['Skyline', 'SkylineApron']) {
        const o = gltf.scene.getObjectByName(name); if (!o) continue;
        o.traverse((x) => { if (x.isMesh) { x.material = x.material.clone(); x.material.transparent = true; x.material.opacity = 0; x.material.depthWrite = false; x.renderOrder = -1; view.push(x.material); } });
      }

      // Light: the architecture reads it from a lightmap (second UV set), the planting from its vertex colours.
      const cache = new Map();
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        const m = o.material, tag = o.userData.lightmap ?? o.parent?.userData.lightmap, vlit = o.userData.vlit ?? o.parent?.userData.vlit;
        const key = m.uuid + (vlit ? ':v' : ':' + tag);
        if (cache.has(key)) { o.material = cache.get(key); return; }
        let out = m;
        if (vlit) {
          out = new THREE.MeshBasicMaterial({ name: m.name, map: m.map, vertexColors: true, color: m.color.clone().multiplyScalar(info.vertex * EXPOSURE) });
          if (m.map) { out.alphaTest = 0.5; out.alphaToCoverage = true; out.side = THREE.DoubleSide; m.map.anisotropy = 4; }
        } else if (m.name === 'Glass') {
          m.envMap = scene.environment; m.envMapIntensity = 2.4; m.depthWrite = false;
        } else if (tag && maps[tag] && !UNBAKED.has(m.name)) {
          out = m.clone(); out.lightMap = maps[tag]; out.lightMapIntensity = info.intensity * EXPOSURE;
          if (out.map) out.map.anisotropy = 8;
        }
        cache.set(key, out); o.material = out;
      });
      if (!lite) buildComposer(renderer, scene, camera);
    },
    onResize(w, h, dpr) {
      size.set(w, h); fitBackdrop(w, h);
      if (composer) { composer.setPixelRatio(dpr); composer.setSize(w, h); }
    },
    draw(renderer, scene, camera) {
      if (!composer) { renderer.render(scene, camera); return; }
      pass.camera = camera;                                  // the timeline's camera, or the walk-through's
      composer.render();
      // A machine that cannot hold the glow pass at speed loses it: 24 slow frames in a row while the camera moves.
      const now = performance.now(), gap = now - lastDraw; lastDraw = now;
      if (forced || gap > 120) { slow = counted = 0; return; }
      counted++; if (gap > 30) slow++;
      if (counted >= 24) {
        if (slow >= 20) { composer.dispose(); composer = bloom = pass = null; lite = true; renderer.setPixelRatio(Math.min(devicePixelRatio, 1.25)); renderer.setSize(size.x, size.y, false); }
        slow = counted = 0;
      }
    },
  });
  return api;
}
