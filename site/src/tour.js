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

// Inside the apartment the polished surfaces reflect the room itself: the lamps, the windows, the dusk outside.
// The room is photographed once, from its middle, into a cube map. A reflection is then looked up where its ray
// meets the walls of the room (a box), so the window's light lies on the floor in front of the window and not
// just anywhere. The baked light already holds all the soft light, so the cube map adds reflections only, and
// less of them where the baked light says a place is shut in (under a table, behind a sofa).
// Each finish: roughness (lower is glossier) and how strongly it reflects.
const FINISH = { OakFloor: [0.3, 1.3], Tile: [0.2, 1.4], Oak: [0.42, 0.9], OakTurned: [0.42, 0.9], Counter: [0.18, 1.3], Lacquer: [0.38, 0.8], Ceramic: [0.3, 0.9], Night: [0.25, 1], White: [0.3, 0.9], FurnitureDark: [0.24, 1], Frame: [0.3, 1], Art: [0.12, 0.8], WallInterior: [0.85, 0.6], Fabric: [1, 0.4], Linen: [1, 0.4], Accent: [1, 0.4], Rug: [1, 0.3], Curtain: [1, 0.4] };
const CHUNK = THREE.ShaderChunk, TO_WORLD = 'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', SOFT = 'iblIrradiance += getIBLIrradiance( geometryNormal );', BAKED = 'irradiance += lightMapIrradiance;', SHINE = 'radiance += iblRadiance;';
const canReflectRoom = CHUNK.envmap_physical_pars_fragment.includes(TO_WORLD) && [SOFT, BAKED, SHINE].every((line) => CHUNK.lights_fragment_maps.includes(line));
function roomProbe(renderer, scene, room) {
  const target = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const eye = new THREE.CubeCamera(0.05, 400, target); eye.position.fromArray(room.eye); scene.add(eye);
  return { target, eye, min: new THREE.Vector3().fromArray(room.min), max: new THREE.Vector3().fromArray(room.max), at: eye.position, take() { eye.update(renderer, scene); target.texture.needsPMREMUpdate = true; } };
}
function reflectRoom(material, probe) {
  const [rough, shine] = FINISH[material.name] || [material.roughness, 0.6];
  material.roughness = rough; material.envMap = probe.target.texture; material.envMapIntensity = shine;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { roomMin: { value: probe.min }, roomMax: { value: probe.max }, roomEye: { value: probe.at } });
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRoomPos;').replace('#include <project_vertex>', '#include <project_vertex>\nvRoomPos = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vRoomPos; uniform vec3 roomMin; uniform vec3 roomMax; uniform vec3 roomEye; float roomShut = 1.0;
        vec3 roomReflect( vec3 dir ) {                       // from this place along dir to the wall of the room, as the probe saw it
          if ( any( lessThan( vRoomPos, roomMin - 0.08 ) ) || any( greaterThan( vRoomPos, roomMax + 0.08 ) ) ) return dir;
          vec3 d = mix( dir, vec3( 1e-4 ), lessThan( abs( dir ), vec3( 1e-4 ) ) ), far = ( mix( roomMin, roomMax, step( 0.0, d ) ) - vRoomPos ) / d;
          return vRoomPos + d * max( 0.0, min( min( far.x, far.y ), far.z ) ) - roomEye;
        }`)
      .replace('#include <envmap_physical_pars_fragment>', CHUNK.envmap_physical_pars_fragment.replace(TO_WORLD, TO_WORLD + ' reflectVec = roomReflect( reflectVec );'))
      .replace('#include <lights_fragment_maps>', CHUNK.lights_fragment_maps.replace(SOFT, '').replace(BAKED, BAKED + ' roomShut = clamp( dot( lightMapTexel.rgb, vec3( 0.7 ) ), 0.0, 1.0 );').replace(SHINE, 'radiance += iblRadiance * roomShut;'));
  };
  material.customProgramCacheKey = () => 'room';
}

export async function startTour(section, { onStop, onProgress } = {}) {
  // Tall screens get the camera that was framed for them (PhoneCam in the .blend).
  const tall = matchMedia('(max-aspect-ratio: 4/5)').matches;
  // Phones and modest machines skip the glow pass. A fast machine that turns out to be slow drops it too (see draw).
  const forced = window.__tourQuality;
  let lite = forced ? forced === 'lite' : tall || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency || 8) < 4;
  let composer = null, bloom = null, pass = null, backdrop = null, api = null, probe = null;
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
      const sharp = Math.min(16, renderer.capabilities.getMaxAnisotropy());      // floors and walls seen at a low angle stay crisp
      for (const t of Object.values(maps)) { t.flipY = false; t.channel = 1; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(4, sharp); }
      if (info.room && canReflectRoom) probe = roomProbe(renderer, scene, info.room);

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
          if (out.map) out.map.anisotropy = sharp;
          if (probe && tag === info.room.map) reflectRoom(out, probe);
        }
        cache.set(key, out); o.material = out;
      });
      if (probe) { for (const m of view) m.opacity = 1; probe.take(); for (const m of view) m.opacity = 0; }      // with the view outside the windows in place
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
