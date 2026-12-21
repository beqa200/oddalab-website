// The scroll tour: loads the 3D scene, applies the light that was baked in Blender, and draws it with a soft glow.
// Loaded on demand so that three.js stays out of the first paint.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createScrollScene } from './scroll-rig.js';
export { createWalk } from './walk.js';                   // the walk-through shares this chunk (it needs three.js too)
export { createStory } from './story.js';                 // and so does what the page shows in the picture as it scrolls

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
// What the page changes while it scrolls (src/story.js): the time of day, and how far the apartment has risen from
// its plan. The apartment has two baked lights, a clear afternoon and the dusk, and every surface mixes them by
// `day`. As a plan it lies flat: its walls and everything in it are drawn at floor height, in the colours of the
// brand's plan drawing (white walls on navy, `paper`), and they rise from there (`walls`, then `things`).
const TEXEL = 'vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );';
const canMixDay = CHUNK.lights_fragment_maps.includes(TEXEL);
const PAPER = new THREE.Color('#080d26'), FAINT = new THREE.Color('#141d4d'), LINE = new THREE.Color('#f2f5ff');     // the sheet, what stands in the rooms, the walls
const WALLS = new Set(['WallInterior', 'WallCut']), FLOORS = new Set(['OakFloor', 'Tile']);
const LIFT = 0.008;                    // metres: what stands in the rooms lies this far above the floor while flat, so that it is drawn over it
function makeStage() {
  return { day: { value: 0 }, paper: { value: 0 }, walls: { value: 1 }, things: { value: 1 }, still: { value: 1 }, none: { value: 0 }, floor: { value: 0 },
    min: { value: new THREE.Vector3() }, max: { value: new THREE.Vector3() }, dayMap: { value: null }, dayGain: { value: 2 }, sky: { value: null } };
}
// One patch for every material of the apartment, and for the few things that stand in it but belong to the whole
// building (lamps, planting): `whole` when every vertex is the apartment's, otherwise the vertex is asked whether it
// is inside the apartment's box; `lit` when it reads the apartment's lightmap; `probe` when it reflects the room;
// `fixed` for the ceiling, which is lifted away with the storey above and never lies flat.
function dress(material, stage, { whole = false, lit = false, probe = null, fixed = false } = {}) {
  if (probe) { const [rough, shine] = FINISH[material.name] || [material.roughness, 0.6]; material.roughness = rough; material.envMap = probe.target.texture; material.envMapIntensity = shine; }
  const mixDay = lit && canMixDay;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { stageRise: fixed ? stage.still : WALLS.has(material.name) ? stage.walls : stage.things, stageFloor: stage.floor, stageMin: stage.min, stageMax: stage.max,
      stagePaper: fixed ? stage.none : stage.paper, stageInk: { value: material.name === 'WallCut' ? LINE : FLOORS.has(material.name) ? PAPER : FAINT },
      stageLift: { value: WALLS.has(material.name) || FLOORS.has(material.name) || fixed ? 0 : LIFT } });
    if (mixDay) Object.assign(shader.uniforms, { stageDay: stage.day, stageDayMap: stage.dayMap, stageDayGain: stage.dayGain });
    if (probe) Object.assign(shader.uniforms, { roomMin: { value: probe.min }, roomMax: { value: probe.max }, roomEye: { value: probe.at } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float stageRise; uniform float stageLift; uniform float stageFloor; uniform vec3 stageMin; uniform vec3 stageMax; varying float vStaged; varying vec3 vRoomPos;')
      .replace('#include <project_vertex>', `vec4 stagePos = modelMatrix * vec4( transformed, 1.0 );
        vStaged = ${whole ? '1.0' : 'float( all( greaterThanEqual( stagePos.xyz, stageMin ) ) && all( lessThanEqual( stagePos.xyz, stageMax ) ) )'};
        stagePos.y = mix( stagePos.y, stageFloor + ( stagePos.y - stageFloor ) * stageRise + stageLift * ( 1.0 - stageRise ), vStaged );
        vRoomPos = stagePos.xyz;
        vec4 mvPosition = viewMatrix * stagePos;
        gl_Position = projectionMatrix * mvPosition;`);
    let maps = CHUNK.lights_fragment_maps;
    // by day a room the daylight does not reach (the bathroom, a bedroom with its door shut) keeps its lamps
    if (mixDay) maps = maps.replace(TEXEL, `vec4 stageDusk = texture2D( lightMap, vLightMapUv ); vec4 stageNoon = texture2D( stageDayMap, vLightMapUv ) * stageDayGain;
      stageNoon.rgb += stageDusk.rgb * 0.85 * ( 1.0 - smoothstep( 0.0, 0.07, dot( stageNoon.rgb, vec3( 0.333 ) ) ) );
      vec4 lightMapTexel = mix( stageDusk, stageNoon, stageDay );`);
    if (probe) maps = maps.replace(SOFT, '').replace(BAKED, BAKED + ' roomShut = clamp( dot( lightMapTexel.rgb, vec3( 0.7 ) ), 0.0, 1.0 );').replace(SHINE, 'radiance += iblRadiance * roomShut;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float stagePaper; uniform vec3 stageInk; varying float vStaged; varying vec3 vRoomPos;
        ${mixDay ? 'uniform float stageDay; uniform sampler2D stageDayMap; uniform float stageDayGain;' : ''}
        ${probe ? `uniform vec3 roomMin; uniform vec3 roomMax; uniform vec3 roomEye; float roomShut = 1.0;
        vec3 roomReflect( vec3 dir ) {                       // from this place along dir to the wall of the room, as the probe saw it
          if ( any( lessThan( vRoomPos, roomMin - 0.08 ) ) || any( greaterThan( vRoomPos, roomMax + 0.08 ) ) ) return dir;
          vec3 d = mix( dir, vec3( 1e-4 ), lessThan( abs( dir ), vec3( 1e-4 ) ) ), far = ( mix( roomMin, roomMax, step( 0.0, d ) ) - vRoomPos ) / d;
          return vRoomPos + d * max( 0.0, min( min( far.x, far.y ), far.z ) ) - roomEye;
        }` : ''}`)
      .replace('#include <lights_fragment_maps>', maps)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = mix( gl_FragColor.rgb, stageInk, stagePaper * vStaged );');
    if (probe) shader.fragmentShader = shader.fragmentShader.replace('#include <envmap_physical_pars_fragment>', CHUNK.envmap_physical_pars_fragment.replace(TO_WORLD, TO_WORLD + ' reflectVec = roomReflect( reflectVec );'));
  };
  material.customProgramCacheKey = () => `stage:${+whole}${+mixDay}${+!!probe}`;
}

export async function startTour(section, { onStop, onProgress } = {}) {
  // Tall screens get the camera that was framed for them (PhoneCam in the .blend).
  const tall = matchMedia('(max-aspect-ratio: 4/5)').matches;
  // Phones and modest machines skip the glow pass. A fast machine that turns out to be slow drops it too (see draw).
  const forced = window.__tourQuality;
  let lite = forced ? forced === 'lite' : tall || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency || 8) < 4;
  let composer = null, bloom = null, pass = null, backdrop = null, api = null, probe = null;
  const stage = makeStage(), light = { day: -1, stale: false, taken: 0, set: [], open: 0, apron: null, frame: 1 };       // light.set: what else follows the time of day (see setDay)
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

  let lastDraw = 0, slow = 0, counted = 0, later = null, canDay = false;
  const route = [];                      // the route drawn on the plan: it leads to the door, and is gone once the visitor is inside (src/story.js)
  // The time of day: 0 is the dusk the building is seen in, 1 the afternoon. Until the second light has arrived it stays dusk.
  function setDay(d) {
    d = Math.min(1, Math.max(0, d)); const was = light.day; light.day = d;
    const shown = canDay ? d : 0; if (Math.abs(shown - stage.day.value) < 1e-4 && was >= 0) return;
    stage.day.value = shown; for (const f of light.set) f(shown);
    if (bloom) bloom.strength = 0.30 - 0.1 * shown;
    light.stale = true;
  }
  // On a tall screen the building was framed with a headline below it. There is none now, so the picture sits lower,
  // by a tenth of the screen, until the camera goes down to the plan.
  function lower() {
    const c = api?.camera; if (!tall || !c) return;
    const a = Math.min(1, Math.max(0, (light.frame - 296) / 40)), k = 0.1 * (1 - a * a * (3 - 2 * a));
    if (k > 1e-4) c.setViewOffset(1000 * c.aspect, 1000, 0, -k * 1000, 1000 * c.aspect, 1000); else if (c.view) c.clearViewOffset();
  }
  api = await createScrollScene({
    section,
    base: BASE,
    vhPerSecond: 34,                        // the five chapters take a little over five screens; the rooms take about as much again (src/walk.js)
    environment: false,
    background: '#060914',                  // replaced by the brand backdrop below; opaque, so the glow pass has something to add to
    antialias: lite,                        // the composer brings its own multisampling
    cameraName: tall ? 'PhoneCam' : 'HeroCam',
    authoredAspect: tall ? 0.5 : null,      // PhoneCam was framed for a 1:2 screen
    maxPortraitFov: 78,
    maxDpr: tall ? 1.5 : 2,
    onStop,
    onProgress(p, frame) {
      const a = Math.min(1, Math.max(0, (frame - 374) / 46)), o = a * a * (3 - 2 * a);
      for (const m of view) m.opacity = o;
      const b = Math.min(1, Math.max(0, (frame - 390) / 40)), open = b * b * (3 - 2 * b);     // how far down among the rooms the camera is
      if (open !== light.open) { light.open = open; light.apron?.(stage.day.value); }
      light.frame = frame; lower();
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
        o.traverse((x) => {
          if (!x.isMesh) return;
          const m = x.material = x.material.clone(); m.transparent = true; m.opacity = 0; m.depthWrite = false; x.renderOrder = -1; view.push(m);
          if (name === 'Skyline') {                           // by day the same city, drawn in daylight (loaded after the first frame, see later())
            m.onBeforeCompile = (shader) => {
              Object.assign(shader.uniforms, { stageDay: stage.day, stageSky: stage.sky });
              shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform float stageDay; uniform sampler2D stageSky;')
                .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n#ifdef USE_EMISSIVEMAP\ntotalEmissiveRadiance = mix( totalEmissiveRadiance, texture2D( stageSky, vEmissiveMapUv ).rgb * 1.25, stageDay );\n#endif');
            };
            stage.sky.value = m.emissiveMap;                  // until the day picture is here, the dusk one stands in
          } else { const dusk = m.color.clone(), haze = new THREE.Color('#9fb2cc'); m.emissive = new THREE.Color(0);
            // the ground below the skyline is haze by day, but only once the camera is down among the rooms: from above it would be a pale slab on the dark
            light.apron = (d) => { const k = d * light.open; m.color.lerpColors(dusk, haze, k); m.emissive.copy(haze).multiplyScalar(0.55 * k); }; light.set.push(light.apron);
          }
        });
      }
      // the apartment: its box (what stands inside it lies flat with it while it is a plan), and its floor
      const apt = gltf.scene.getObjectByName('Apartment');
      if (apt) { scene.updateMatrixWorld(true); const box = new THREE.Box3().setFromObject(apt); stage.min.value.copy(box.min).addScalar(-0.02); stage.max.value.copy(box.max).addScalar(0.02); stage.floor.value = info.room ? info.room.min[1] : box.min.y; }
      const inApartment = (o) => { for (let x = o; x; x = x.parent) if (x === apt) return true; return false; };

      // Light: the architecture reads it from a lightmap (second UV set), the planting from its vertex colours.
      const cache = new Map();
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        const m = o.material, tag = o.userData.lightmap ?? o.parent?.userData.lightmap, vlit = o.userData.vlit ?? o.parent?.userData.vlit;
        const whole = inApartment(o), fixed = o.name === 'ApartmentCeiling' || o.parent?.name === 'ApartmentCeiling';
        const key = m.uuid + (vlit ? ':v' : ':' + tag) + (whole ? ':a' : fixed ? ':c' : '');
        if (cache.has(key)) { o.material = cache.get(key); return; }
        let out = m;
        if (vlit) {
          out = new THREE.MeshBasicMaterial({ name: m.name, map: m.map, vertexColors: true, color: m.color.clone().multiplyScalar(info.vertex * EXPOSURE) });
          if (m.map) { out.alphaTest = 0.5; out.alphaToCoverage = true; out.side = THREE.DoubleSide; m.map.anisotropy = 4; }
          if (apt) dress(out, stage);                         // the plants in the apartment lie flat with it
          const dusk = out.color.clone(); light.set.push((d) => out.color.copy(dusk).multiplyScalar(1 + 1.5 * d));
        } else if (m.name === 'Glass') {
          m.envMap = scene.environment; m.envMapIntensity = 2.4; m.depthWrite = false;
        } else if (tag && maps[tag] && !UNBAKED.has(m.name)) {
          out = m.clone(); out.lightMap = maps[tag]; out.lightMapIntensity = info.intensity * EXPOSURE;
          if (out.map) out.map.anisotropy = sharp;
          const room = tag === info.room?.map;
          if (room) dress(out, stage, { whole, fixed, lit: !!info.day, probe });
          else { const dusk = out.lightMapIntensity; light.set.push((d) => { out.lightMapIntensity = dusk * (1 + 1.7 * d); }); }      // outside there is one baked light: by day it is simply stronger
        } else if (whole) {
          out = m.clone(); dress(out, stage, { whole });      // the white tops of the cut walls: the lines of the plan
        } else if (apt && (m.name === 'Lamp' || m.name === 'Shade')) {
          dress(m, stage);                                    // the apartment's lamps lie flat with it; every lamp is dimmer by day
          const dusk = m.emissiveIntensity; light.set.push((d) => { m.emissiveIntensity = dusk * (1 - 0.9 * d); });
        }
        cache.set(key, out); o.material = out;
      });
      gltf.scene.traverse((o) => { if (o.isMesh && o.material.name === 'AquaLine' && !route.includes(o.material)) { o.material.transparent = true; route.push(o.material); } });
      if (probe) { for (const m of view) m.opacity = 1; probe.take(); for (const m of view) m.opacity = 0; }      // with the view outside the windows in place
      if (!lite) buildComposer(renderer, scene, camera);
      later = async () => {                                   // the second light is not needed for the first chapters: it loads once the tour is on screen
        if (!info.day) return;
        const [dayMap, sky] = await Promise.all([texture(BASE + info.day.map), texture(BASE + 'skyline-day.jpg').catch(() => null)]);
        dayMap.flipY = false; dayMap.colorSpace = THREE.SRGBColorSpace; dayMap.anisotropy = Math.min(4, sharp);
        stage.dayMap.value = dayMap; stage.dayGain.value = info.day.gain; canDay = true;
        if (sky) { const dusk = stage.sky.value; sky.flipY = dusk.flipY; sky.colorSpace = THREE.SRGBColorSpace; sky.wrapS = sky.wrapT = THREE.ClampToEdgeWrapping; stage.sky.value = sky; }
        const want = light.day; light.day = -1; setDay(want < 0 ? 0 : want); api?.invalidate();
      };
      stage.dayMap.value = maps[info.room?.map] || Object.values(maps)[0];     // a sampler needs a texture from the first frame on
    },
    onResize(w, h, dpr) {
      size.set(w, h); fitBackdrop(w, h);
      if (composer) { composer.setPixelRatio(dpr); composer.setSize(w, h); }
    },
    draw(renderer, scene, camera) {
      // the room's reflections are taken again while the light changes, a few times a second at most
      if (light.stale && probe && performance.now() - light.taken > (lite ? 220 : 70)) { const o = view.map((m) => m.opacity); for (const m of view) m.opacity = 1; probe.take(); view.forEach((m, i) => { m.opacity = o[i]; }); light.stale = false; light.taken = performance.now(); }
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
  if (api) {
    api.stage = stage; api.setDay = setDay; api.lite = () => lite; lower();
    api.setRoute = (k) => { for (const m of route) { if (m.opacity !== k) { m.opacity = k; m.visible = k > 0.004; } } };
    api.setPlan = (paper, walls, things) => { stage.paper.value = paper; stage.walls.value = walls; stage.things.value = things; };
    setDay(0); later?.().catch((e) => console.warn('[tour] the day light did not load:', e));
  }
  return api;
}
