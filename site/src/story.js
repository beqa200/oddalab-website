// The visit, told without words. The model and its camera path come from Blender, and the walk through the rooms
// from src/walk.js; this module adds what the product's interface would show at each moment, as pictures in the
// scene, and moves the two things the scroll changes in the model itself: the apartment rising from its plan, and
// the time of day.
//
//   Floors   a ring climbs the building storey by storey and stops at the chosen one (in the model), and the floor
//            selector follows it (on the glass). Once that floor is open, each home on it wears its state: free,
//            held for someone, sold.
//   Plan     the chosen home is first seen as its plan, white walls on navy. Its walls rise, then what stands in it.
//   Inside   the rooms are walked by daylight. At the window the afternoon turns to dusk as the page moves on, and
//            on the balcony the key is pressed: the home is held for an answer.
//
// The frames named here are the Blender timeline's (blender/build_scene.py and cameras.py): the two upper storeys
// lift from 150 to 232, the camera is over the plan at 330, and the storeys settle back from 372 to 440.
import * as THREE from 'three';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const LIFT = [150, 232], PLAN = 330, SETTLE = [372, 440];
const SLIVER = { walls: 0.012, things: 0.004 };        // how much height is left to a wall, and to a table, while they lie flat: the lines stay above what is in the rooms

export function createStory(tour, walk, section) {
  const q = (s) => section.querySelector(s), all = (s) => [...section.querySelectorAll(s)];
  const ui = { floors: q('.hud-floors'), pins: all('.hud-pin'), light: q('.hud-light'), reserve: q('.hud-reserve'), veil: q('.scroll3d__veil'), cue: q('.cue'), chapters: all('.chapters li'), lightBtn: document.querySelector('.walk__light') };
  const stage = q('.scroll3d__stage');
  const first = tour.stops[0], last = tour.stops[tour.stops.length - 1], frames = (last.frame - first.frame) / last.t;
  const shown = new Map();                                // what was last written to the page, so that nothing is written twice
  const put = (el, key, value) => { if (!el) return; let m = shown.get(el); if (!m) shown.set(el, m = {}); if (m[key] === value) return; m[key] = value; if (key[0] === '-') el.style.setProperty(key, value); else if (key === 'transform' || key === 'opacity') el.style[key] = value; else el.dataset[key] = value; };
  const fade = (el, a) => { put(el, 'opacity', a <= 0.004 ? '0' : a >= 0.996 ? '1' : a.toFixed(3)); put(el, 'shown', a > 0.004 ? 'yes' : 'no'); };

  // ---------------------------------------------------------------- the building, measured: its storeys and what each covers
  const B = measure();
  function measure() {
    const scene = tour.scene, time = tour.mixer.time;
    tour.mixer.setTime(0); scene.updateMatrixWorld(true);                       // with every storey in its place
    const box = (name) => { const o = scene.getObjectByName(name); return o ? new THREE.Box3().setFromObject(o) : null; };
    const apt = box('Apartment'), s6 = box('LiftStorey6'), s7 = box('LiftStorey7Roof'), shell = scene.getObjectByName('BuildingShell'), all = box('BuildingShell');
    tour.mixer.setTime(time);
    if (!apt || !s6 || !s7 || !shell) return null;
    const h = s7.min.y - s6.min.y, top = s6.min.y, n = Math.max(1, Math.ceil((top - all.min.y) / h - 0.05)), levels = [];
    for (let k = 0; k < n; k++) { const y1 = top - (n - 1 - k) * h; levels.push({ y0: Math.max(all.min.y, y1 - h), y1, x0: Infinity, x1: -Infinity, z0: Infinity, z1: -Infinity }); }
    const v = new THREE.Vector3();
    shell.traverse((m) => {
      if (!m.isMesh) return; const p = m.geometry.attributes.position;
      for (let i = 0; i < p.count; i++) {
        v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld);
        const L = levels.find((l) => v.y > l.y0 + 0.5 && v.y < l.y1 - 0.5); if (!L) continue;
        L.x0 = Math.min(L.x0, v.x); L.x1 = Math.max(L.x1, v.x); L.z0 = Math.min(L.z0, v.z); L.z1 = Math.max(L.z1, v.z);
      }
    });
    if (levels.some((l) => !isFinite(l.x0))) return null;
    // the homes on the chosen floor: the furnished one, and two more along the rest of the storey
    const own = levels[n - 1], rest = apt.min.x - own.x0, z = (apt.min.z + apt.max.z) / 2, y = apt.max.y + 0.2;
    const units = [new THREE.Vector3((apt.min.x + apt.max.x) / 2, y, z), new THREE.Vector3(apt.min.x - rest * 0.27, y, z), new THREE.Vector3(apt.min.x - rest * 0.76, y, z)];
    return { levels, chosen: n - 1, count: n + 2, units };
  }

  // the ring round a storey: twelve bars, in the aqua of the model's own lines
  const band = B ? makeBand() : null;
  function makeBand() {
    const group = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0x1fd4c6).multiplyScalar(1.7), transparent: true, opacity: 0, depthWrite: false, toneMapped: false });
    const geo = new THREE.BoxGeometry(1, 1, 1), bars = [];
    for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(geo, mat); m.renderOrder = 3; group.add(m); bars.push(m); }
    group.visible = false; tour.scene.add(group);
    const T = 0.1, G = 0.14;                               // a bar's thickness, and how far the ring stands off the walls
    return {
      mat, group,
      set(x0, x1, y0, y1, z0, z1) {
        x0 -= G; x1 += G; z0 -= G; z1 += G; let i = 0;
        for (const y of [y0, y1]) for (const z of [z0, z1]) { bars[i].position.set((x0 + x1) / 2, y, z); bars[i++].scale.set(x1 - x0 + T, T, T); }
        for (const y of [y0, y1]) for (const x of [x0, x1]) { bars[i].position.set(x, y, (z0 + z1) / 2); bars[i++].scale.set(T, T, z1 - z0 + T); }
        for (const x of [x0, x1]) for (const z of [z0, z1]) { bars[i].position.set(x, (y0 + y1) / 2, z); bars[i++].scale.set(T, y1 - y0, T); }
      },
    };
  }
  if (B && ui.floors) { ui.floors.replaceChildren(...Array.from({ length: B.count }, () => document.createElement('li'))); }
  const bars = ui.floors ? [...ui.floors.children].reverse() : [];           // the list is written from the roof down; bars[k] is storey k from the ground

  // ---------------------------------------------------------------- the light the visitor chooses while walking
  const manual = { on: false, goal: 0, now: 0 };
  ui.lightBtn?.addEventListener('click', () => { manual.goal = manual.goal > 0.5 ? 0 : 1; ui.lightBtn.setAttribute('aria-pressed', String(manual.goal > 0.5)); tour.invalidate(); });

  const v = new THREE.Vector3();
  let W = -1, Bal = -1;                                     // which of the walk's rooms are the window and the balcony

  // Called before every drawing, after the camera has been placed. Returns true while something of its own is still moving.
  function update(dt) {
    const p = tour.progress, F = first.frame + p * frames, g = walk?.guide?.ready ? walk.guide.at : null, walking = walk && walk.state !== 'off';
    if (g && W < 0) { const S = walk.guide.S; W = S.findIndex((s) => s.id === 'room-window'); Bal = S.length - 1; }
    let busy = false;

    // the apartment as a plan, and rising from it
    const flat = ss(LIFT[0], LIFT[0] + 16, F);
    tour.setPlan(flat * (1 - ss(PLAN + 2, PLAN + 28, F)), 1 - flat * (1 - ss(PLAN - 2, PLAN + 30, F)) * (1 - SLIVER.walls), 1 - flat * (1 - ss(PLAN + 10, PLAN + 40, F)) * (1 - SLIVER.things));

    // the time of day: dusk outside; afternoon from the plan on (the change is made while the home is still paper); dusk again at the window
    let day = ss(LIFT[0] + 20, LIFT[0] + 46, F), turning = -1;
    if (g && W > 0 && g.i >= W) { turning = g.i === W && g.f < 0 ? ss(0.1, 0.86, g.h) : 1; day *= 1 - turning; }
    if (walking) {
      if (!manual.on) { manual.on = true; manual.goal = manual.now = day > 0.5 ? 1 : 0; ui.lightBtn?.setAttribute('aria-pressed', String(manual.goal > 0.5)); }
      if (manual.now !== manual.goal) { const step = (dt || 0.016) / 0.9; manual.now = manual.goal > manual.now ? Math.min(manual.goal, manual.now + step) : Math.max(manual.goal, manual.now - step); busy = true; }
      day = manual.now * manual.now * (3 - 2 * manual.now);
    } else manual.on = false;
    tour.setDay(day);
    tour.setRoute(!g || g.i > 0 ? (g ? 0 : 1) : g.f < 0 ? 1 : 1 - ss(0.25, 0.8, g.f));       // the line on the plan leads in through the door, then leaves the floor

    // ---- on the glass
    const cam = tour.view || tour.camera, w = stage.clientWidth, h = stage.clientHeight;
    let out = g ? g.out : 0;
    // After the last room the page itself is asked, not the view that follows it a little behind: however fast the
    // visitor scrolls or jumps, the first words are never over a bright picture.
    if (g && Bal > 0 && !walking) { const last = walk.guide.S[Bal]; if (last.out) out = Math.max(out, Math.min(1, Math.max(0, (scrollY - last.depart) / last.out))); }
    const veil = ss(0.02, 0.4, out);       // the picture is dark by the time the first words reach the screen (styles.css: .explain)
    fade(ui.veil, veil);
    put(section, 'veiled', veil > 0.985 ? 'yes' : 'no');
    fade(ui.cue, 1 - ss(0.003, 0.02, p));
    const k = section.dataset.stop ? tour.stops.findIndex((s) => s.name === section.dataset.stop) : 0;
    ui.chapters.forEach((li, i) => put(li, 'at', i === k ? 'here' : i < k ? 'past' : 'ahead'));
    put(section, 'canWalk', !walking && (F >= SETTLE[1] - 2 || (g && g.i > 0)) && out < 0.12 ? 'yes' : 'no');

    // floors: the ring climbs to the chosen storey, and stays on it while the storeys above lift off
    const floorsOn = B ? ss(102, 112, F) * (1 - ss(294, 316, F)) : 0;
    if (band) {
      band.group.visible = floorsOn > 0.004; band.mat.opacity = floorsOn;
      if (band.group.visible) {
        const at = ss(112, LIFT[0] - 2, F) * B.chosen, i = Math.min(B.chosen - 1, Math.floor(at)), u = at - i, a = B.levels[i], b = B.levels[Math.min(B.chosen, i + 1)], e = u * u * (3 - 2 * u), mix = (m, n) => m + (n - m) * e;
        band.set(mix(a.x0, b.x0), mix(a.x1, b.x1), mix(a.y0, b.y0), mix(a.y1, b.y1), mix(a.z0, b.z0), mix(a.z1, b.z1));
        bars.forEach((li, n) => put(li, 'at', n === Math.round(at) ? 'here' : 'no'));
      }
    }
    fade(ui.floors, floorsOn);

    // the homes on the open floor
    const pinsOn = B ? ss(LIFT[1] - 22, LIFT[1] - 2, F) * (1 - ss(PLAN - 34, PLAN - 16, F)) : 0;
    if (pinsOn > 0.004) { cam.updateWorldMatrix(true, false); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); }
    ui.pins.forEach((pin, n) => {
      let a = pinsOn * ss(0, 1, (pinsOn - n * 0.12) / 0.64);
      if (a > 0.004) { v.copy(B.units[n]).project(cam); if (v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1) a = 0; else put(pin, 'transform', `translate3d(${((v.x * 0.5 + 0.5) * w).toFixed(1)}px, ${((-v.y * 0.5 + 0.5) * h).toFixed(1)}px, 0)`); }
      fade(pin, a);
    });
    put(section, 'chosen', F > LIFT[1] + 8 && F < PLAN - 16 ? 'yes' : 'no');     // the card of the chosen home opens once the floor is open

    // day and night at the window
    const lightOn = !walking && g && g.i === W && g.f < 0 ? ss(0, 0.07, g.h) * (1 - ss(0.94, 1, g.h)) : 0;
    fade(ui.light, lightOn);
    if (lightOn > 0.004) put(ui.light, '--night', (1 - day).toFixed(3));

    // the reservation request on the balcony
    const there = !walking && g && g.i === Bal && g.f < 0, reserveOn = there ? ss(0.04, 0.16, g.h) * (1 - ss(0.0, 0.07, out)) : 0;
    fade(ui.reserve, reserveOn);
    if (reserveOn > 0.004) { const press = ss(0.24, 0.66, g.h); put(ui.reserve, '--press', press.toFixed(3)); put(ui.reserve, 'state', press >= 0.999 ? 'held' : 'free'); }
    put(section, 'inviting', there && g.h > 0.8 && out < 0.12 ? 'yes' : 'no');
    return busy;
  }

  return { update, building: B };
}
