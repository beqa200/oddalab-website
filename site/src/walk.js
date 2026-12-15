// The walk-through. At the last stop of the tour the visitor takes the camera: a drag turns the head, a click or a
// tap on the floor walks there, the arrow keys walk and turn, every room has a button and a small plan shows where
// you are.
//
// Nothing about the apartment is drawn by hand here. What is in the way is read from the model: every triangle that
// stands between shin and head height is stamped onto a plan of 5 cm cells, and nobody comes nearer to a stamped cell
// than half the width of a person. Routes are found on that plan (A*), kept clear of corners where there is room, and
// then straightened. public/hero/walk.json names the floor, the eye height, the limits of the apartment and one
// viewpoint per room: that file is all that changes for another apartment.
import * as THREE from 'three';

const CELL = 0.05;             // the plan's cell, metres
const BODY = 0.24;             // nothing comes nearer to the middle of the visitor than this
const EASY = 0.45;             // routes keep this far from things where there is room
const BAND = [0.15, 1.85];     // what stands between these heights above the floor is in the way
const TALL = 1.3;              // ... and what also stands above this height is drawn as a wall on the plan
const PACE = 2.3, HASTE = 5.5; // metres per second: to a point on the floor, to a room
const STEP = 2.1, TURN = 1.7;  // the keys: metres and radians per second
const PITCH = 1.0, REST = -0.05;   // how far the head tilts, and where it comes to rest while walking
const VIEW = 92;               // degrees seen from side to side, where the screen is wide enough for it

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (t) => t * t * t * (t * (t * 6 - 15) + 10);
const turnTo = (from, to) => from + Math.atan2(Math.sin(to - from), Math.cos(to - from));   // the same direction, by the short way round
const heading = (dx, dz) => Math.atan2(-dx, -dz);                                           // the camera looks down its own -z

// ---------------------------------------------------------------- the plan: what is in the way, read from the model
function readPlan(tour, cfg) {
  const [x0, x1] = cfg.bounds.x, [z0, z1] = cfg.bounds.z;
  const nx = Math.ceil((x1 - x0) / CELL), nz = Math.ceil((z1 - z0) / CELL), n = nx * nz;
  const solid = new Uint8Array(n), tall = new Uint8Array(n), blind = new Uint8Array(n);   // in the way; a wall on the plan; a wall you cannot see through
  const lo = cfg.floor + BAND[0], hi = cfg.floor + BAND[1], mid = cfg.floor + TALL;
  const cellAt = (x, z) => { const i = Math.floor((x - x0) / CELL), j = Math.floor((z - z0) / CELL); return i >= 0 && j >= 0 && i < nx && j < nz ? j * nx + i : -1; };

  // Objects that the tour shows or hides by stop are taken as they are at the stop where the walk starts.
  const tOf = Object.fromEntries(tour.stops.map((s) => [s.name, s.t])), tIn = tOf[cfg.stop] ?? 1;
  const shown = (o) => {
    for (let p = o; p; p = p.parent) {
      const a = p.userData?.show_from, b = p.userData?.hide_from;
      if ((a !== undefined && tIn < (tOf[a] ?? 0) - 1e-3) || (b !== undefined && tIn >= (tOf[b] ?? 2) - 1e-3)) return false;
    }
    return true;
  };
  // the part of a polygon above (or below) a height
  const cut = (src, m, dst, y, above) => {
    let k = 0;
    for (let i = 0; i < m; i++) {
      const p = i * 3, q = ((i + 1) % m) * 3, py = src[p + 1], qy = src[q + 1], pin = above ? py >= y : py <= y, qin = above ? qy >= y : qy <= y;
      if (pin) { dst[k++] = src[p]; dst[k++] = py; dst[k++] = src[p + 2]; }
      if (pin !== qin) { const f = (y - py) / (qy - py); dst[k++] = src[p] + f * (src[q] - src[p]); dst[k++] = y; dst[k++] = src[p + 2] + f * (src[q + 2] - src[p + 2]); }
    }
    return k / 3;
  };
  // a polygon seen from above, onto the cells: its outline, and its inside unless it is seen edge-on (a wall)
  const stamp = (mask, P, m) => {
    let area = 0, zmin = Infinity, zmax = -Infinity;
    for (let i = 0; i < m; i++) {
      const p = i * 3, q = ((i + 1) % m) * 3, dx = P[q] - P[p], dz = P[q + 2] - P[p + 2], steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (CELL * 0.5)));
      for (let s = 0; s <= steps; s++) { const k = cellAt(P[p] + dx * s / steps, P[p + 2] + dz * s / steps); if (k >= 0) mask[k] = 1; }
      area += P[p] * P[q + 2] - P[q] * P[p + 2]; zmin = Math.min(zmin, P[p + 2]); zmax = Math.max(zmax, P[p + 2]);
    }
    if (Math.abs(area) < CELL * CELL) return;
    for (let j = Math.max(0, Math.floor((zmin - z0) / CELL)), j1 = Math.min(nz - 1, Math.floor((zmax - z0) / CELL)); j <= j1; j++) {
      const zc = z0 + (j + 0.5) * CELL; let a = Infinity, b = -Infinity;
      for (let i = 0; i < m; i++) {
        const p = i * 3, q = ((i + 1) % m) * 3;
        if ((P[p + 2] <= zc) !== (P[q + 2] <= zc)) { const x = P[p] + (zc - P[p + 2]) / (P[q + 2] - P[p + 2]) * (P[q] - P[p]); a = Math.min(a, x); b = Math.max(b, x); }
      }
      for (let i = Math.max(0, Math.floor((a - x0) / CELL)), i1 = Math.min(nx - 1, Math.floor((b - x0) / CELL)); i <= i1; i++) mask[j * nx + i] = 1;
    }
  };

  const meshes = [];                                         // what a click can land on (glass lets it through)
  const zone = new THREE.Box3(new THREE.Vector3(x0, lo, z0), new THREE.Vector3(x1, hi, z1)), box = new THREE.Box3(), v = new THREE.Vector3();
  const A = new Float64Array(30), B = new Float64Array(30);
  tour.scene.updateMatrixWorld(true);
  tour.scene.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || o.userData.walkOnly || !shown(o)) return;
    const g = o.geometry, pos = g.attributes.position; if (!pos) return;
    if (!g.boundingBox) g.computeBoundingBox();
    if (!box.copy(g.boundingBox).applyMatrix4(o.matrixWorld).intersectsBox(zone)) return;
    const clearGlass = o.material?.name === 'Glass' || o.material?.transparent === true;
    if (!clearGlass) meshes.push(o);
    const idx = g.index, count = idx ? idx.count : pos.count;
    for (let i = 0; i + 2 < count; i += 3) {
      let ya = Infinity, yb = -Infinity, xa = Infinity, xb = -Infinity, za = Infinity, zb = -Infinity;
      for (let k = 0; k < 3; k++) {
        v.fromBufferAttribute(pos, idx ? idx.getX(i + k) : i + k).applyMatrix4(o.matrixWorld);
        A[k * 3] = v.x; A[k * 3 + 1] = v.y; A[k * 3 + 2] = v.z;
        ya = Math.min(ya, v.y); yb = Math.max(yb, v.y); xa = Math.min(xa, v.x); xb = Math.max(xb, v.x); za = Math.min(za, v.z); zb = Math.max(zb, v.z);
      }
      if (yb < lo || ya > hi || xb < x0 || xa > x1 || zb < z0 || za > z1) continue;
      let m = cut(A, 3, B, lo, true); m = cut(B, m, A, hi, false); if (!m) continue;
      stamp(solid, A, m);
      m = cut(A, m, B, mid, true); if (m) { stamp(tall, B, m); if (!clearGlass) stamp(blind, B, m); }
    }
  });

  // how far each cell is from the nearest thing in the way (the edge of the plan counts as a wall)
  const clear = new Float32Array(n), D = CELL * Math.SQRT2;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) clear[j * nx + i] = solid[j * nx + i] || !i || !j || i === nx - 1 || j === nz - 1 ? 0 : 1e3;
  for (let j = 1; j < nz - 1; j++) for (let i = 1; i < nx - 1; i++) { const k = j * nx + i; clear[k] = Math.min(clear[k], clear[k - 1] + CELL, clear[k - nx] + CELL, clear[k - nx - 1] + D, clear[k - nx + 1] + D); }
  for (let j = nz - 2; j > 0; j--) for (let i = nx - 2; i > 0; i--) { const k = j * nx + i; clear[k] = Math.min(clear[k], clear[k + 1] + CELL, clear[k + nx] + CELL, clear[k + nx + 1] + D, clear[k + nx - 1] + D); }

  // where a visitor can be: far enough from everything, and reachable from the start on foot
  const open = new Uint8Array(n);
  const nearest = (x, z, reach = 3.5, mask = open) => {
    const ci = clamp(Math.floor((x - x0) / CELL), 0, nx - 1), cj = clamp(Math.floor((z - z0) / CELL), 0, nz - 1), R = Math.ceil(reach / CELL);
    if (mask[cj * nx + ci]) return cj * nx + ci;
    let best = -1, bd = Infinity;
    for (let j = Math.max(1, cj - R), j1 = Math.min(nz - 2, cj + R); j <= j1; j++) for (let i = Math.max(1, ci - R), i1 = Math.min(nx - 2, ci + R); i <= i1; i++) {
      if (!mask[j * nx + i]) continue;
      const d = (i - ci) * (i - ci) + (j - cj) * (j - cj); if (d < bd) { bd = d; best = j * nx + i; }
    }
    return best;
  };
  {
    const roomy = new Uint8Array(n); for (let k = 0; k < n; k++) roomy[k] = clear[k] >= BODY ? 1 : 0;
    const first = cfg.rooms.find((r) => r.id === cfg.start) || cfg.rooms[0], seed = nearest(first.at[0], first.at[1], 2, roomy), todo = seed < 0 ? [] : [seed];
    if (seed >= 0) open[seed] = 1;
    while (todo.length) { const k = todo.pop(); for (const q of [k - 1, k + 1, k - nx, k + nx]) if (roomy[q] && !open[q]) { open[q] = 1; todo.push(q); } }
  }
  const middle = (k) => [x0 + (k % nx + 0.5) * CELL, z0 + (Math.floor(k / nx) + 0.5) * CELL];
  const isOpen = (x, z) => { const k = cellAt(x, z); return k >= 0 && open[k] === 1; };

  // the least clearance along a straight line (0 as soon as it leaves the open cells)
  const along = (ax, az, bx, bz) => {
    const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / (CELL * 0.5))); let least = Infinity;
    for (let s = 0; s <= steps; s++) { const k = cellAt(ax + (bx - ax) * s / steps, az + (bz - az) * s / steps); if (k < 0 || !open[k]) return 0; if (clear[k] < least) least = clear[k]; }
    return least;
  };
  // is there a wall between two points? (furniture does not hide the floor behind it)
  const walled = (ax, az, bx, bz) => {
    const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / (CELL * 0.5)));
    for (let s = 0; s <= steps; s++) { const k = cellAt(ax + (bx - ax) * s / steps, az + (bz - az) * s / steps); if (k < 0 || blind[k]) return true; }
    return false;
  };

  // A* over the open cells. A step near a wall or a table costs more, so a route takes the middle of a doorway.
  const gs = new Float32Array(n), fs = new Float32Array(n), from = new Int32Array(n), seen = new Uint32Array(n), done = new Uint32Array(n), heap = [];
  const DI = [1, -1, 0, 0, 1, 1, -1, -1], DJ = [0, 0, 1, -1, 1, -1, 1, -1];
  let run = 0;
  const push = (k) => { let i = heap.length; heap.push(k); while (i > 0) { const p = (i - 1) >> 1; if (fs[heap[p]] <= fs[k]) break; heap[i] = heap[p]; i = p; } heap[i] = k; };
  const pop = () => {
    const top = heap[0], last = heap.pop();
    if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && fs[heap[c + 1]] < fs[heap[c]]) c++; if (fs[heap[c]] >= fs[last]) break; heap[i] = heap[c]; i = c; } heap[i] = last; }
    return top;
  };
  const cellsBetween = (a, b) => {
    run++; heap.length = 0;
    const bi = b % nx, bj = Math.floor(b / nx);
    const guess = (k) => { const dx = Math.abs(k % nx - bi), dz = Math.abs(Math.floor(k / nx) - bj); return CELL * (Math.max(dx, dz) + (Math.SQRT2 - 1) * Math.min(dx, dz)); };
    gs[a] = 0; fs[a] = guess(a); from[a] = -1; seen[a] = run; push(a);
    while (heap.length) {
      const k = pop(); if (done[k] === run) continue; done[k] = run; if (k === b) break;
      for (let d = 0; d < 8; d++) {
        const di = DI[d], dj = DJ[d] * nx, q = k + di + dj;
        if (!open[q] || done[q] === run) continue;                    // the rim of the plan is never open, so q stays inside it
        if (di && dj && !(open[k + di] && open[k + dj])) continue;    // no squeezing past a corner
        const tight = clear[q] >= EASY ? 0 : (EASY - clear[q]) / (EASY - BODY), g = gs[k] + (di && dj ? D : CELL) * (1 + 4 * tight * tight);
        if (seen[q] !== run || g < gs[q]) { seen[q] = run; gs[q] = g; fs[q] = g + guess(q); from[q] = k; push(q); }
      }
    }
    if (done[b] !== run) return null;
    const cells = []; for (let k = b; k !== -1; k = from[k]) cells.push(k);
    return cells.reverse();
  };

  // A route from one point to another: the cells of the A* path, then straightened wherever the straight line stays
  // as clear of things as the cells it replaces (or as clear as is comfortable), then its corners rounded.
  function route(ax, az, bx, bz) {
    const a = nearest(ax, az), b = nearest(bx, bz); if (a < 0 || b < 0) return null;
    const cells = cellsBetween(a, b); if (!cells) return null;
    const P = cells.map(middle);
    if (cellAt(ax, az) === a) P[0] = [ax, az];
    if (cellAt(bx, bz) === b) P[P.length - 1] = [bx, bz];
    const turns = [P[0]];
    for (let i = 0; i < P.length - 1;) {
      let best = i + 1, least = clear[cells[i]];
      for (let k = i + 1; k < P.length && k - best < 80; k++) {
        least = Math.min(least, clear[cells[k]]);
        if (along(P[i][0], P[i][1], P[k][0], P[k][1]) >= Math.min(EASY, least) - 1e-3) best = k;
      }
      turns.push(P[best]); i = best;
    }
    const pts = [turns[0]];
    for (let i = 1; i < turns.length - 1; i++) {
      const [ux, uz] = turns[i - 1], [vx, vz] = turns[i], [wx, wz] = turns[i + 1];
      const du = Math.hypot(ux - vx, uz - vz), dw = Math.hypot(wx - vx, wz - vz), r = Math.min(0.4, du / 2, dw / 2);
      if (r < 0.03) { pts.push(turns[i]); continue; }
      const sx = vx + (ux - vx) / du * r, sz = vz + (uz - vz) / du * r, ex = vx + (wx - vx) / dw * r, ez = vz + (wz - vz) / dw * r;
      for (let s = 0; s <= 6; s++) { const t = s / 6, k = 1 - t; pts.push([k * k * sx + 2 * k * t * vx + t * t * ex, k * k * sz + 2 * k * t * vz + t * t * ez]); }
    }
    if (turns.length > 1) pts.push(turns[turns.length - 1]);
    const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    return { pts, cum, len: cum[cum.length - 1] };
  }

  // The plan as a picture: walls white, furniture lavender, floor a faint wash. It is drawn the way a visitor at the
  // entrance faces it: the balcony at the top, and what is on your right on the right.
  const picture = document.createElement('canvas'); picture.width = nx; picture.height = nz;
  {
    const floor = new Uint8Array(n), todo = [];                // every cell of floor that is joined to the open ones, up to the walls
    for (let k = 0; k < n; k++) if (open[k]) { floor[k] = 1; todo.push(k); }
    while (todo.length) { const k = todo.pop(); for (const q of [k - 1, k + 1, k - nx, k + nx]) if (clear[q] > 0 && !floor[q]) { floor[q] = 1; todo.push(q); } }
    const g = picture.getContext('2d'), img = g.createImageData(nx, nz), d = img.data;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i, p = ((nz - 1 - j) * nx + (nx - 1 - i)) * 4;
      if (tall[k]) { d[p] = d[p + 1] = d[p + 2] = 255; d[p + 3] = 235; }
      else if (solid[k]) { d[p] = 139; d[p + 1] = 156; d[p + 2] = 247; d[p + 3] = 150; }
      else if (floor[k]) { d[p] = d[p + 1] = d[p + 2] = 255; d[p + 3] = 26; }
    }
    g.putImageData(img, 0, 0);
  }
  return { nx, nz, x0, x1, z0, z1, meshes, picture, isOpen, clearAt: (x, z) => { const k = cellAt(x, z); return k < 0 ? 0 : clear[k]; }, nearest: (x, z, reach) => { const k = nearest(x, z, reach); return k < 0 ? null : middle(k); }, route, walled, solid, tall, open, clear };
}

// ---------------------------------------------------------------- the view from the balcony, all the way round
// The tour looks at the skyline from one side only: it is a picture on a plane in front of the balcony. A visitor
// can turn round, so the plane is repeated on the other three sides (each one the mirror of its neighbour, which
// makes the corners meet) and the sky above it is closed with the colour of the picture's top row.
function closeSky(tour) {
  const made = [], sky = tour.scene.getObjectByName('Skyline'); if (!sky) return made;
  tour.scene.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(sky), W = box.max.x - box.min.x, zP = (box.min.z + box.max.z) / 2, top = box.max.y, H = W;
  const about = (x, z, angle) => new THREE.Matrix4().makeTranslation(x, 0, z).multiply(new THREE.Matrix4().makeRotationY(angle)).multiply(new THREE.Matrix4().makeTranslation(-x, 0, -z));
  const sides = [about(box.max.x, zP, -Math.PI / 2), about(box.min.x, zP, Math.PI / 2), about((box.min.x + box.max.x) / 2, zP - W / 2, Math.PI)];
  const sources = [];
  let skin = null, vTop = 0;
  for (const name of ['Skyline', 'SkylineApron']) tour.scene.getObjectByName(name)?.traverse((o) => {
    if (!o.isMesh) return;
    o.material.side = THREE.DoubleSide; sources.push(o);
    if (name !== 'Skyline') return;
    skin = o.material;
    const pos = o.geometry.attributes.position, uv = o.geometry.attributes.uv, v = new THREE.Vector3(); let hiY = -Infinity, loY = Infinity, vHi = 0, vLo = 0;
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); if (v.y > hiY) { hiY = v.y; vHi = uv.getY(i); } if (v.y < loY) { loY = v.y; vLo = uv.getY(i); } }
    vTop = vHi + (vLo - vHi) * 0.006;                            // just inside the picture's top row
    for (const map of [skin.emissiveMap, skin.map]) if (map) { map.wrapS = map.wrapT = THREE.ClampToEdgeWrapping; map.needsUpdate = true; }
  });
  if (skin) {
    const quad = (p) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Array(4).fill([0.5, vTop]).flat(), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };
    const wall = new THREE.Mesh(quad([box.min.x, top, zP, box.max.x, top, zP, box.max.x, top + H, zP, box.min.x, top + H, zP]), skin);
    const lid = new THREE.Mesh(quad([box.min.x, top + H, zP, box.max.x, top + H, zP, box.max.x, top + H, zP - W, box.min.x, top + H, zP - W]), skin);
    for (const m of [wall, lid]) { m.renderOrder = -1; m.userData.walkOnly = true; m.visible = false; tour.scene.add(m); made.push(m); }
    sources.push(wall);
  }
  for (const src of sources) for (const side of sides) {
    const m = new THREE.Mesh(src.geometry, src.material);
    m.matrixAutoUpdate = false; m.matrix.multiplyMatrices(side, src.matrixWorld); m.renderOrder = src.renderOrder; m.userData.walkOnly = true; m.visible = false;
    tour.scene.add(m); made.push(m);
  }
  return made;
}

// ---------------------------------------------------------------- the walk itself
export async function createWalk(tour, section) {
  const root = document.querySelector('.walk'), part = (sel) => root?.querySelector(sel);
  const ui = {
    root, surface: part('.walk__surface'), start: section.querySelector('button[data-walk]'), exit: part('.walk__exit'), demo: part('.walk__demo'), hint: part('.walk__hint'),
    rooms: root ? [...root.querySelectorAll('.walk__rooms [data-room]')] : [], map: part('.walk__map canvas'), status: part('.walk__status'),
  };
  if (!tour || !ui.root || !ui.surface || !ui.start) return null;
  let cfg;
  try { const res = await fetch('./hero/walk.json'); if (!res.ok) throw new Error(res.status); cfg = await res.json(); } catch (e) { console.warn('[walk] not offered:', e.message); return null; }
  const stop = tour.stops.find((s) => s.name === cfg.stop); if (!stop) return null;

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const eyeY = cfg.floor + cfg.eye;
  const cam = new THREE.PerspectiveCamera(60, tour.camera.aspect, 0.06, 700); cam.rotation.order = 'YXZ';
  const caster = new THREE.Raycaster(), ndc = new THREE.Vector2(), tp = new THREE.Vector3(), tq = new THREE.Quaternion(), wq = new THREE.Quaternion(), we = new THREE.Euler(0, 0, 0, 'YXZ');
  let plan = null, sky = null, rings = null, drawnRoute = null;
  let state = 'off';                                         // off, on, leaving
  let mix = 0, mixGoal = 0;                                   // 0: the tour's camera, 1: the visitor's
  const at = { x: 0, z: 0, yaw: 0, pitch: 0 }, want = { yaw: 0, pitch: 0 }, vel = { f: 0, s: 0 };
  let path = null, shove = 0, room = '', lockY = 0, wide = 60, drawn = '', dip = 0, backTo = true;
  const keys = new Set(), hold = { id: null, x: 0, y: 0, moved: 0, since: 0, turning: false };
  const others = [document.querySelector('.site-header'), document.querySelector('.skip-link'), document.querySelector('main'), document.querySelector('.site-footer')].filter(Boolean);   // out of reach while you walk

  const prepare = () => { plan ??= readPlan(tour, cfg); };
  const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 600));
  idle(() => { if (!plan) prepare(); });                      // ready before the button is pressed, where the browser has a quiet moment

  function fit(aspect) {
    cam.aspect = aspect;
    wide = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(VIEW) / 2) / aspect)), 58, 84);
    sizeMap();
  }
  function sizeMap() {
    if (!ui.map || !plan) return;
    ui.map.style.aspectRatio = `${plan.nx} / ${plan.nz}`;
    const w = Math.round(ui.map.clientWidth * Math.min(devicePixelRatio, 2)), h = Math.round(w * plan.nz / plan.nx);
    if (w && (ui.map.width !== w || ui.map.height !== h)) { ui.map.width = w; ui.map.height = h; drawn = ''; }
  }
  const roomAt = (x, z) => cfg.rooms.find((r) => x >= r.area.x[0] && x < r.area.x[1] && z >= r.area.z[0] && z < r.area.z[1]);
  const facing = (r) => ({ yaw: heading(r.look[0] - r.at[0], r.look[1] - r.at[1]), pitch: r.tilt === undefined ? REST : THREE.MathUtils.degToRad(r.tilt) });

  // The tour draws its own route on the apartment floor (entrance to balcony). A visitor chooses their own, so that
  // line fades as the walk begins and is back when it ends.
  function findRoute() {
    const found = [], box = new THREE.Box3();
    tour.scene.traverse((o) => {
      if (!o.isMesh || o.material?.name !== 'AquaLine') return;
      box.setFromObject(o);
      if (box.min.y < cfg.floor - 0.1 || box.max.y > cfg.floor + 0.2 || box.max.x < cfg.bounds.x[0] || box.min.x > cfg.bounds.x[1] || box.max.z < cfg.bounds.z[0] || box.min.z > cfg.bounds.z[1]) return;
      o.material = o.material.clone(); o.material.transparent = true; found.push(o);
    });
    return found;
  }
  // the two marks on the floor: where the pointer is (a faint ring), and where a walk is going (a brighter one)
  function makeRings() {
    const ring = (inner, outer, opacity) => {
      const m = new THREE.Mesh(new THREE.RingGeometry(inner, outer, 48), new THREE.MeshBasicMaterial({ color: 0x1fd4c6, transparent: true, opacity, depthWrite: false, toneMapped: false }));
      m.rotation.x = -Math.PI / 2; m.visible = false; m.renderOrder = 2; m.userData.walkOnly = true; tour.scene.add(m); return m;
    };
    return { over: ring(0.19, 0.22, 0.55), goal: ring(0.13, 0.19, 0.95) };
  }

  // ---- going somewhere
  function go(x, z, { look = null, speed = PACE, least = 0.45, most = 2.6 } = {}) {
    const r = plan.route(at.x, at.z, x, z); if (!r) return false;
    if (r.len < 0.05 && !look) return false;
    if (reduce.matches) {                                     // reduced motion: you are simply there
      [at.x, at.z] = r.pts[r.pts.length - 1]; path = null;
      if (look) { at.yaw = want.yaw = turnTo(at.yaw, look.yaw); at.pitch = want.pitch = look.pitch; }
    } else {
      path = { ...r, t: 0, time: clamp(r.len / speed, least, most), look, free: false };
      rings.goal.visible = !look; if (!look) { const [gx, gz] = r.pts[r.pts.length - 1]; rings.goal.position.set(gx, cfg.floor + 0.035, gz); }
    }
    rings.over.visible = false;
    tour.invalidate(); return true;
  }
  function goToRoom(id) {
    const r = cfg.rooms.find((x) => x.id === id); if (!r || state !== 'on') return;
    learned();
    go(r.at[0], r.at[1], { look: facing(r), speed: HASTE, least: 0.9, most: 2.8 });
  }
  const spot = (r, s) => { let i = 1; while (i < r.cum.length - 1 && r.cum[i] < s) i++; const a = r.pts[i - 1], b = r.pts[i] || a, d = r.cum[i] - r.cum[i - 1] || 1, f = clamp((s - r.cum[i - 1]) / d, 0, 1); return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };

  // a click or a tap: on the floor you walk there; on a wall, a sofa or the view you walk as near as you can get
  function tap(cx, cy) {
    const r = ui.surface.getBoundingClientRect();
    ndc.set((cx - r.left) / r.width * 2 - 1, -((cy - r.top) / r.height) * 2 + 1);
    cam.updateMatrixWorld(); caster.setFromCamera(ndc, cam);
    const ray = caster.ray, hit = caster.intersectObjects(plan.meshes, false)[0];
    const floorAt = ray.direction.y < -1e-3 ? (cfg.floor - ray.origin.y) / ray.direction.y : Infinity;
    let x, z;
    if (hit && hit.distance < floorAt - 0.02) { const back = Math.max(0, hit.distance - 0.15); x = ray.origin.x + ray.direction.x * back; z = ray.origin.z + ray.direction.z * back; }
    else if (floorAt < 80) { x = ray.origin.x + ray.direction.x * floorAt; z = ray.origin.z + ray.direction.z * floorAt; }
    else { const d = Math.hypot(ray.direction.x, ray.direction.z) || 1; x = at.x + ray.direction.x / d * 2.5; z = at.z + ray.direction.z / d * 2.5; }
    const end = plan.nearest(clamp(x, plan.x0, plan.x1), clamp(z, plan.z0, plan.z1)); if (!end) return;
    learned();
    if (plan.isOpen(x, z)) go(x, z); else go(end[0], end[1]);
  }
  function hover(cx, cy) {
    if (!rings || path) return;
    const r = ui.surface.getBoundingClientRect();
    ndc.set((cx - r.left) / r.width * 2 - 1, -((cy - r.top) / r.height) * 2 + 1);
    cam.updateMatrixWorld(); caster.setFromCamera(ndc, cam);
    const ray = caster.ray, t = ray.direction.y < -1e-3 ? (cfg.floor - ray.origin.y) / ray.direction.y : Infinity;
    const x = ray.origin.x + ray.direction.x * t, z = ray.origin.z + ray.direction.z * t, was = rings.over.visible;
    rings.over.visible = t < 14 && plan.isOpen(x, z) && !plan.walled(at.x, at.z, x, z);
    if (rings.over.visible) rings.over.position.set(x, cfg.floor + 0.03, z);
    if (rings.over.visible || was) tour.invalidate();
  }
  function learned() { ui.hint?.classList.add('is-done'); }

  // ---- every frame (called by the tour's own loop, so there is one loop and one drawing per frame)
  function frame(dt) {
    if (state === 'off') return false;
    let busy = false;
    if (mix !== mixGoal) {
      mix = reduce.matches ? mixGoal : mixGoal > mix ? Math.min(1, mix + dt / 1.15) : Math.max(0, mix - dt / 0.7);
      busy = true;
      if (state === 'leaving' && mix === 0) { finish(); return false; }
    }
    if (state === 'on') {
      // keys and the wheel
      let f = (keys.has('ArrowUp') || keys.has('KeyW') ? 1 : 0) - (keys.has('ArrowDown') || keys.has('KeyS') ? 1 : 0), s = (keys.has('KeyD') ? 1 : 0) - (keys.has('KeyA') ? 1 : 0);
      const turn = (keys.has('ArrowLeft') || keys.has('KeyQ') ? 1 : 0) - (keys.has('ArrowRight') || keys.has('KeyE') ? 1 : 0);
      if (f && s) { f *= Math.SQRT1_2; s *= Math.SQRT1_2; }
      const k = 1 - Math.exp(-10 * dt); vel.f += (f - vel.f) * k; vel.s += (s - vel.s) * k;
      let ahead = vel.f * STEP * dt, side = vel.s * STEP * dt;
      if (shove) { const d = clamp(shove, -5 * dt, 5 * dt); ahead += d; shove = Math.abs(shove - d) < 1e-3 ? 0 : shove - d; }
      if (f || s || turn || shove) { if (path) stopPath(); learned(); }
      if (Math.abs(ahead) + Math.abs(side) > 1e-5) {
        const sin = Math.sin(at.yaw), cos = Math.cos(at.yaw), dx = -sin * ahead + cos * side, dz = -cos * ahead - sin * side;
        if (plan.isOpen(at.x + dx, at.z)) at.x += dx;          // one axis at a time: along a wall you slide
        if (plan.isOpen(at.x, at.z + dz)) at.z += dz;
        busy = true;
      }
      if (turn) { want.yaw += turn * TURN * dt; busy = true; }
      // a walk under way
      if (path) {
        path.t = Math.min(1, path.t + dt / path.time);
        const s1 = smooth(path.t) * path.len; [at.x, at.z] = spot(path, s1);
        if (!path.free) {
          const ease = 1 - Math.exp(-2.2 * dt);
          if (path.look && path.t > 0.5) { want.yaw = turnTo(want.yaw, path.look.yaw); want.pitch += (path.look.pitch - want.pitch) * ease * 2; }
          else {
            const [lx, lz] = spot(path, Math.min(path.len, s1 + 1.2));
            if (Math.hypot(lx - at.x, lz - at.z) > 0.3) want.yaw = turnTo(want.yaw, heading(lx - at.x, lz - at.z));
            want.pitch += (REST - want.pitch) * ease;
          }
        }
        if (path.t >= 1) stopPath();
        busy = true;
      }
    }
    // the head follows the hand closely, and a walk gently
    const quick = 1 - Math.exp(-(hold.turning ? 30 : path && !path.free ? 4.5 : 12) * dt);
    if (Math.abs(want.yaw - at.yaw) + Math.abs(want.pitch - at.pitch) > 2e-4) { at.yaw += (want.yaw - at.yaw) * quick; at.pitch += (want.pitch - at.pitch) * quick; busy = true; }
    else { at.yaw = want.yaw; at.pitch = want.pitch; }
    if (rings?.goal.visible) { rings.goal.material.opacity = 0.95 * (path ? 1 - smooth(clamp((path.t - 0.75) / 0.25, 0, 1)) : 0); if (!path) rings.goal.visible = false; }
    pose(); report();
    return busy;
  }
  function stopPath() { path = null; }
  function pose() {
    cam.position.set(at.x, eyeY, at.z); cam.rotation.set(at.pitch, at.yaw, 0); cam.fov = wide;
    if (mix < 1) {
      const e = smooth(mix), src = tour.camera;
      src.getWorldPosition(tp); src.getWorldQuaternion(tq);
      we.set(at.pitch, at.yaw, 0); wq.setFromEuler(we);
      cam.position.lerpVectors(tp, cam.position, e); cam.quaternion.slerpQuaternions(tq, wq, e); cam.fov = src.fov + (wide - src.fov) * e;
    }
    cam.updateProjectionMatrix();
    for (const o of drawnRoute || []) { o.material.opacity = 1 - smooth(mix); o.visible = mix < 1; }
  }
  function report() {
    const r = roomAt(at.x, at.z)?.id || room;
    if (r !== room) {
      room = r; section.dataset.room = r;
      for (const b of ui.rooms) { if (b.dataset.room === r) { b.setAttribute('aria-current', 'location'); const list = b.closest('ul'); if (list && list.scrollWidth > list.clientWidth) list.scrollLeft = b.offsetLeft - (list.clientWidth - b.offsetWidth) / 2; if (ui.status) ui.status.textContent = b.textContent.trim(); } else b.removeAttribute('aria-current'); }
    }
    const now = `${at.x.toFixed(2)},${at.z.toFixed(2)},${((Math.round(THREE.MathUtils.radToDeg(at.yaw)) % 360) + 360) % 360}`;
    if (now !== drawn) { drawn = now; section.dataset.walkAt = now; drawMap(); }
    section.dataset.walkMoving = path ? 'yes' : 'no';
  }
  function drawMap() {
    const c = ui.map; if (!c || !c.width) return;
    const g = c.getContext('2d'), w = c.width, h = c.height, px = (plan.x1 - at.x) / (plan.x1 - plan.x0) * w, pz = (plan.z1 - at.z) / (plan.z1 - plan.z0) * h, u = w / 148;
    g.clearRect(0, 0, w, h); g.imageSmoothingEnabled = true; g.drawImage(plan.picture, 0, 0, w, h);
    const a = Math.atan2(Math.cos(at.yaw), Math.sin(at.yaw)), half = THREE.MathUtils.degToRad(Math.min(VIEW, 80)) / 2, reach = 30 * u;
    const fan = g.createRadialGradient(px, pz, 0, px, pz, reach); fan.addColorStop(0, 'rgba(31, 212, 198, 0.55)'); fan.addColorStop(1, 'rgba(31, 212, 198, 0)');
    g.fillStyle = fan; g.beginPath(); g.moveTo(px, pz); g.arc(px, pz, reach, a - half, a + half); g.closePath(); g.fill();
    g.fillStyle = '#1FD4C6'; g.strokeStyle = '#FFFFFF'; g.lineWidth = 1.5 * u; g.beginPath(); g.arc(px, pz, 4 * u, 0, Math.PI * 2); g.fill(); g.stroke();
  }

  // ---- in and out
  function enter() {
    if (state !== 'off') return;
    prepare(); sky ??= closeSky(tour); rings ??= makeRings(); drawnRoute ??= findRoute();
    const first = cfg.rooms.find((r) => r.id === cfg.start) || cfg.rooms[0], begin = plan.nearest(first.at[0], first.at[1]) || first.at, look = facing(first);
    at.x = plan.isOpen(first.at[0], first.at[1]) ? first.at[0] : begin[0]; at.z = plan.isOpen(first.at[0], first.at[1]) ? first.at[1] : begin[1];
    at.yaw = want.yaw = look.yaw; at.pitch = want.pitch = look.pitch; path = null; shove = 0; vel.f = vel.s = 0; keys.clear(); room = ''; drawn = '';
    relock();
    tour.hold = stop.t; tour.view = cam; tour.onFrame = frame; tour.onViewResize = fit;
    for (const o of sky) o.visible = true;
    state = 'on'; mixGoal = 1; if (reduce.matches) mix = 1;
    ui.root.hidden = false; void ui.root.offsetWidth; ui.root.classList.add('is-in'); ui.hint?.classList.remove('is-done');
    section.classList.add('is-walking'); section.dataset.mode = 'walk'; document.documentElement.classList.add('walking');
    for (const el of others) el.setAttribute('inert', '');
    fit(tour.camera.aspect);
    ui.surface.focus({ preventScroll: true });
    pose(); report(); tour.invalidate();
  }
  // Leaving: near the entrance the view simply settles back into the tour's. From anywhere else that would mean
  // flying through walls, so the picture dips to the backdrop and comes back at the door.
  function leave({ cut = false, focus = true } = {}) {
    if (state !== 'on') return;
    state = 'leaving'; path = null; keys.clear(); hold.id = null; ui.surface.classList.remove('is-turning');
    ui.root.classList.remove('is-in'); rings.over.visible = rings.goal.visible = false;
    backTo = focus;
    const first = cfg.rooms.find((r) => r.id === cfg.start) || cfg.rooms[0], near = Math.hypot(at.x - first.at[0], at.z - first.at[1]) < 2.2 && !plan.walled(at.x, at.z, first.at[0], first.at[1]);
    if (cut || reduce.matches) { mix = mixGoal = 0; finish(); }
    else if (near) { mixGoal = 0; tour.invalidate(); }
    else { section.classList.add('is-dipping'); clearTimeout(dip); dip = setTimeout(() => { mix = mixGoal = 0; finish(); section.classList.remove('is-dipping'); }, 260); }
  }
  function finish() {
    state = 'off'; mix = mixGoal = 0;
    tour.view = null; tour.hold = null; tour.onFrame = null; tour.onViewResize = null;
    for (const o of sky) o.visible = false;
    for (const o of drawnRoute) { o.material.opacity = 1; o.visible = true; }
    ui.root.hidden = true; ui.root.classList.remove('is-in');
    section.classList.remove('is-walking'); section.dataset.mode = 'tour'; document.documentElement.classList.remove('walking');
    for (const el of others) el.removeAttribute('inert');
    if (backTo) ui.start.focus({ preventScroll: true });
    tour.invalidate();
  }

  // ---- hands
  ui.start.addEventListener('click', enter);
  ui.exit?.addEventListener('click', () => leave());
  ui.demo?.addEventListener('click', () => leave({ cut: true, focus: false }));          // the link then goes to the form
  for (const b of ui.rooms) b.addEventListener('click', () => goToRoom(b.dataset.room));
  ui.surface.addEventListener('pointerdown', (e) => {
    if (state !== 'on' || hold.id !== null || (e.pointerType === 'mouse' && e.button !== 0)) return;
    hold.id = e.pointerId; hold.x = e.clientX; hold.y = e.clientY; hold.moved = 0; hold.since = performance.now(); hold.turning = false;
    ui.surface.setPointerCapture?.(e.pointerId);
  });
  ui.surface.addEventListener('pointermove', (e) => {
    if (state !== 'on') return;
    if (e.pointerId !== hold.id) { if (hold.id === null && e.pointerType === 'mouse') hover(e.clientX, e.clientY); return; }
    const dx = e.clientX - hold.x, dy = e.clientY - hold.y; hold.x = e.clientX; hold.y = e.clientY; hold.moved += Math.abs(dx) + Math.abs(dy);
    if (!hold.turning && hold.moved > (e.pointerType === 'mouse' ? 5 : 10)) { hold.turning = true; ui.surface.classList.add('is-turning'); rings.over.visible = false; if (path) path.free = true; learned(); }
    if (!hold.turning) return;
    const k = 1.5 * THREE.MathUtils.degToRad(cam.fov) / ui.surface.clientHeight;      // the picture follows the hand, and a little more: a full turn is not a long way
    want.yaw += dx * k; want.pitch = clamp(want.pitch + dy * k, -PITCH, PITCH);
    tour.invalidate();
  });
  const release = (e) => {
    if (e.pointerId !== hold.id) return;
    const wasTap = !hold.turning && e.type === 'pointerup' && performance.now() - hold.since < 700;
    hold.id = null; hold.turning = false; ui.surface.classList.remove('is-turning');
    if (wasTap && state === 'on') tap(e.clientX, e.clientY);
  };
  ui.surface.addEventListener('pointerup', release); ui.surface.addEventListener('pointercancel', release);
  ui.surface.addEventListener('pointerleave', () => { if (rings?.over.visible) { rings.over.visible = false; tour.invalidate(); } });
  ui.surface.addEventListener('contextmenu', (e) => e.preventDefault());
  ui.surface.addEventListener('touchmove', (e) => e.preventDefault(), { passive: false });
  // the page stays where it is while you walk: the wheel walks instead of scrolling
  ui.root.addEventListener('wheel', (e) => {
    if (e.ctrlKey) return;
    e.preventDefault(); if (state !== 'on') return;
    shove = clamp(shove - clamp(e.deltaY, -120, 120) / 120 * 0.7, -2.5, 2.5); tour.invalidate();
  }, { passive: false });
  ui.map?.addEventListener('click', (e) => {
    if (state !== 'on' || !plan) return;
    const r = ui.map.getBoundingClientRect(), x = plan.x1 - (e.clientX - r.left) / r.width * (plan.x1 - plan.x0), z = plan.z1 - (e.clientY - r.top) / r.height * (plan.z1 - plan.z0), end = plan.nearest(x, z, 1.5);
    if (end) { learned(); go(end[0], end[1], { speed: HASTE, least: 0.7, most: 2.8 }); }
  });
  const MOVES = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE']), SCROLLS = new Set(['Space', 'PageUp', 'PageDown', 'Home', 'End']);
  addEventListener('keydown', (e) => {
    if (state !== 'on' || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.code === 'Escape') { e.preventDefault(); leave(); }
    else if (MOVES.has(e.code)) { e.preventDefault(); keys.add(e.code); tour.invalidate(); }
    else if (SCROLLS.has(e.code) && !(e.code === 'Space' && e.target.closest?.('button, a'))) e.preventDefault();
  });
  addEventListener('keyup', (e) => keys.delete(e.code));
  addEventListener('blur', () => keys.clear());
  // If the page is moved all the same (the scroll bar, a link), the walk is over. A screen that changes size (a phone
  // turned on its side, an address bar sliding away) moves the page too: then the page is put back at the stop.
  let resized = -1e9;
  const relock = () => { tour.scrollToStop(cfg.stop, 'instant'); lockY = scrollY; };
  addEventListener('resize', () => { if (state === 'on') { resized = performance.now(); relock(); } });
  addEventListener('scroll', () => {
    if (state !== 'on') return;
    if (performance.now() - resized < 600) relock();
    else if (Math.abs(scrollY - lockY) > 12) leave({ cut: true, focus: false });
  }, { passive: true });

  // the walk is on offer: its button comes first at the last stop, and the demo button steps back
  ui.start.hidden = false;
  ui.start.closest('.actions')?.classList.add('has-walk');
  section.dataset.mode = 'tour';
  // for tools/ and ?debug: put the visitor somewhere, looking somewhere (degrees)
  const stand = (x, z, yaw = 0, pitch = 0) => { path = null; at.x = x; at.z = z; at.yaw = want.yaw = THREE.MathUtils.degToRad(yaw); at.pitch = want.pitch = THREE.MathUtils.degToRad(pitch); pose(); report(); tour.invalidate(); };
  const api = { enter, leave, goToRoom, stand, get state() { return state; }, get plan() { prepare(); return plan; }, at, cfg, camera: cam };
  return api;
}
