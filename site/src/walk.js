// The walk through the apartment, in two ways.
//
// The page leads: from the last stop of the tour on, scrolling walks the visitor from room to room, and each section
// of the site is read in one of them. public/hero/walk.json lists the viewpoint of every section ("visit").
//
// The visitor leads: at the last stop, and in every room, a button hands over the camera. A drag turns the head, a
// click or a tap on the floor walks there, the arrow keys walk and turn, every room has a button and a small plan
// shows where you are.
//
// Nothing about the apartment is drawn by hand here. What is in the way is read from the model: every triangle that
// stands between shin and head height is stamped onto a plan of 5 cm cells, and nobody comes nearer to a stamped cell
// than half the width of a person. Routes are found on that plan (A*), kept clear of corners where there is room, and
// then straightened. walk.json names the floor, the eye height, the limits of the apartment, one viewpoint per room
// and one per section: that file is all that changes for another apartment.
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
const SWEEP = 0.14;            // radians the view drifts across while a section of the site is read in a room
const SHIFT = 0.15;            // there the view is turned towards the side the words leave free, by this share of the screen's width

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (t) => t * t * t * (t * (t * 6 - 15) + 10);
const ease = (t) => t * t * (3 - 2 * t);
// How the page's walk is paced. A step costs the same scroll whether it moves the feet or turns the head: one
// radian of turning costs as much as SWING metres of walking, so a turn is never rushed by a short way.
const GRAIN = 0.05, SWING = 3.0;       // metres between two samples of a walk; metres one radian is worth
const LONGEST = 15;                    // no walk gets more of the page than this much effort would: beyond it, it is simply brisker
const PER = 11;                        // how much of the page one unit of effort gets, in hundredths of a screen
// Along one walk the pace rises over the first RAMP of the way, is even in the middle and falls over the last RAMP.
const RAMP = 0.22, TOP = 1 / (1 - RAMP), rise = (u) => u * u * u * (1 - u / 2);
const glide = (f) => (f < RAMP ? TOP * RAMP * rise(f / RAMP) : f > 1 - RAMP ? 1 - TOP * RAMP * rise((1 - f) / RAMP) : TOP * (f - RAMP / 2));
// The view follows the page like a weight on a spring that does not swing: it sets off gently and comes to rest
// gently, whether the page moved by a wheel's steps, a finger or the scroll bar. Seconds to mostly catch up:
const FOLLOW = 0.34;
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
    root, surface: part('.walk__surface'), starts: [...section.querySelectorAll('button[data-walk]')], exit: part('.walk__exit'), demo: part('.walk__demo'), hint: part('.walk__hint'),
    rooms: root ? [...root.querySelectorAll('.walk__rooms [data-room]')] : [], map: part('.walk__map canvas'), status: part('.walk__status'),
    stage: section.querySelector('.scroll3d__stage'), scenes: section.querySelector('.scenes'), ahead: section.querySelector('.tour-room'),
  };
  if (!tour || !ui.root || !ui.surface || !ui.starts.length) return null;
  let cfg;
  try { const res = await fetch('./hero/walk.json'); if (!res.ok) throw new Error(res.status); cfg = await res.json(); } catch (e) { console.warn('[walk] not offered:', e.message); return null; }
  const stop = tour.stops.find((s) => s.name === cfg.stop); if (!stop) return null;

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const eyeY = cfg.floor + cfg.eye;
  const cam = new THREE.PerspectiveCamera(60, tour.camera.aspect, 0.06, 700); cam.rotation.order = 'YXZ';
  const caster = new THREE.Raycaster(), ndc = new THREE.Vector2(), we = new THREE.Euler(0, 0, 0, 'YXZ');
  const gp = new THREE.Vector3(), gq = new THREE.Quaternion(), tp = new THREE.Vector3(), tq = new THREE.Quaternion();
  let plan = null, sky = null, rings = null, drawnRoute = null;
  let state = 'off';                                         // off (the page leads), on (the visitor leads), leaving
  let mix = 0, mixGoal = 0;                                   // 0: where the page has brought the view, 1: the visitor's own
  const at = { x: 0, z: 0, yaw: 0, pitch: 0 }, want = { yaw: 0, pitch: 0 }, vel = { f: 0, s: 0 };
  let path = null, shove = 0, room = '', wide = 60, drawn = '', dip = 0, backTo = true, from = null;
  const lock = { y: 0, el: null, top: 0 };                    // where the page is kept while the visitor walks
  const keys = new Set(), hold = { id: null, x: 0, y: 0, moved: 0, since: 0, turning: false };
  const others = [document.querySelector('.site-header'), document.querySelector('.skip-link'), document.querySelector('main'), document.querySelector('.site-footer')].filter(Boolean);   // out of reach while you walk
  const first = cfg.rooms.find((r) => r.id === cfg.start) || cfg.rooms[0];

  const prepare = () => { plan ??= readPlan(tour, cfg); };

  function fit(aspect) {
    cam.aspect = aspect;
    wide = clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(VIEW) / 2) / aspect)), 58, 84);
    sizeMap(); size(); layout();
  }
  function sizeMap() {
    if (!ui.map || !plan) return;
    ui.map.style.aspectRatio = `${plan.nx} / ${plan.nz}`;
    const w = Math.round(ui.map.clientWidth * Math.min(devicePixelRatio, 2)), h = Math.round(w * plan.nz / plan.nx);
    if (w && (ui.map.width !== w || ui.map.height !== h)) { ui.map.width = w; ui.map.height = h; drawn = ''; }
  }
  const roomAt = (x, z) => cfg.rooms.find((r) => x >= r.area.x[0] && x < r.area.x[1] && z >= r.area.z[0] && z < r.area.z[1]);
  const facing = (r) => ({ yaw: heading(r.look[0] - r.at[0], r.look[1] - r.at[1]), pitch: r.tilt === undefined ? REST : THREE.MathUtils.degToRad(r.tilt) });
  const spot = (r, s) => { let i = 1; while (i < r.cum.length - 1 && r.cum[i] < s) i++; const a = r.pts[i - 1], b = r.pts[i] || a, d = r.cum[i] - r.cum[i - 1] || 1, f = clamp((s - r.cum[i - 1]) / d, 0, 1); return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };

  // ---------------------------------------------------------------- the page leads: from the last stop on, scrolling walks through the rooms
  // Every section of the site that walk.json lists under "visit" has a viewpoint. While a section is on screen the
  // view rests there (and drifts a little); in the space between two sections it walks from one viewpoint to the
  // next, along a route found on the plan, looking where it goes and turning to the next view as it arrives.
  const guide = { ready: false, S: [], legs: [], y: -1, now: { x: first.at[0], z: first.at[1], yaw: 0, pitch: 0, shift: 0, mix: 0 }, viewing: false, away: -1, scene: null, at: { i: 0, f: -1, h: 0, out: 0 } };
  const tWake = tour.stops[tour.stops.indexOf(stop) - 1]?.t ?? 0;    // the plan is read once the tour has passed the stop before the rooms

  function buildGuide() {
    prepare(); sky ??= closeSky(tour);
    const station = (v, el) => {
      const p = plan.isOpen(v.at[0], v.at[1]) ? v.at : plan.nearest(v.at[0], v.at[1]) || v.at, f = facing(v);
      return { id: el ? el.id : cfg.stop, el, panel: el?.querySelector('.scene__panel') || el, label: el?.querySelector('.scene__room') || null, side: el?.dataset.side === 'left' ? 1 : el?.dataset.side === 'right' ? -1 : 0,
        x: p[0], z: p[1], yaw: f.yaw, yawIn: f.yaw, yawOut: f.yaw, pitch: f.pitch, shift: 0, arrive: 0, depart: 0, look: v.look, gaze: v.gaze, way: v.way };
    };
    const S = [station(first, null)];
    for (const v of cfg.visit || []) { const el = document.getElementById(v.scene); if (el && section.contains(el)) S.push(station(v, el)); }
    S.sort((a, b) => (!a.el ? -1 : !b.el ? 1 : a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));   // the order of the page is the order of the walk
    // while a section is read the view drifts across by SWEEP, in the direction the walk turns next
    for (let i = 1; i < S.length; i++) {
      const turn = i + 1 < S.length ? turnTo(S[i].yaw, S[i + 1].yaw) - S[i].yaw : S[i].yaw - turnTo(S[i].yaw, S[i - 1].yaw), dir = turn < 0 ? -1 : 1;
      S[i].yawIn = S[i].yaw - dir * SWEEP / 2; S[i].yawOut = S[i].yaw + dir * SWEEP / 2;
    }
    const legs = []; for (let i = 0; i + 1 < S.length; i++) legs.push(track(S[i], S[i + 1]));
    guide.S = S; guide.legs = legs; guide.ready = true;
    size(); layout();
  }
  // How much of the page each room gets: its walk (a longer walk, or a wider turn, gets more), then its stay (data-stay,
  // in screens: how long the view rests there), then whatever happens after it before the page moves on (data-out).
  function size() {
    if (!guide.ready) return;
    const S = guide.S, vh = ui.stage.clientHeight || innerHeight, tail = tour.scrollOf(1) - tour.scrollOf(stop.t + 0.012);   // the first walk begins on the timeline's own track
    const after = section.nextElementSibling, was = after ? after.getBoundingClientRect().top : 0;
    for (let i = 1; i < S.length; i++) {
      const s = S[i]; s.leg = Math.min(guide.legs[i - 1].effort, LONGEST) * PER / 100 * vh; s.stay = (+s.el.dataset.stay || 0.2) * vh; s.out = (+s.el.dataset.out || 0) * vh;
      s.el.style.height = `${Math.round((i === 1 ? Math.max(0, s.leg - tail) : s.leg) + s.stay + s.out)}px`;
    }
    // A visitor who is already past the rooms (they went straight to the explanation while the model was loading)
    // stays where they are. Some browsers hold the page in place when what is above it grows; others do not.
    if (after) { const moved = after.getBoundingClientRect().top - was; if (Math.abs(moved) > 1 && was < vh) scrollBy({ top: moved, behavior: 'instant' }); }
  }
  // One leg of the walk: where the visitor is and which way they look, in steps of equal effort (see SWING).
  // The feet take the route found on the plan, with its corners rounded as far as the furniture allows. The head
  // has three ways to turn. On a short way the view simply swings from one room's to the next. On a long one it
  // looks well ahead along the route and settles on the next view as it arrives. And where walk.json says
  // "gaze": "view", the eyes go to what the next view looks at and stay on it, whichever way the feet go: out of
  // the bedroom and on to the balcony that is one turn across the living room, walking backwards, instead of two
  // turns right round.
  function track(a, b) {
    const d = Math.hypot(b.x - a.x, b.z - a.z), r = plan.route(a.x, a.z, b.x, b.z) || { pts: [[a.x, a.z], [b.x, b.z]], cum: [0, d], len: d };
    const n = Math.max(2, Math.ceil(Math.max(r.len, 1e-3) / GRAIN) + 1);
    let X = new Float32Array(n), Z = new Float32Array(n);
    for (let k = 0; k < n; k++) [X[k], Z[k]] = spot(r, k / (n - 1) * r.len);
    for (const R of [12, 8, 5]) {                               // rounder corners: the widest averaging that keeps clear of everything
      const x = new Float32Array(n), z = new Float32Array(n); let ok = true;
      for (let k = 0; k < n && ok; k++) {
        const w = Math.min(R, k, n - 1 - k); let sx = 0, sz = 0;
        for (let j = -w; j <= w; j++) { sx += X[k + j]; sz += Z[k + j]; }
        x[k] = sx / (2 * w + 1); z[k] = sz / (2 * w + 1);
        ok = plan.isOpen(x[k], z[k]) && plan.clearAt(x[k], z[k]) >= Math.min(0.32, plan.clearAt(X[k], Z[k])) - 1e-3;
      }
      if (ok) { X = x; Z = z; break; }
    }
    const S = new Float32Array(n); for (let k = 1; k < n; k++) S[k] = S[k - 1] + Math.hypot(X[k] - X[k - 1], Z[k] - Z[k - 1]);
    const len = Math.max(S[n - 1], 1e-3);
    // the head: straight from one view to the next, or along the route
    const swing = new Float32Array(n), along = new Float32Array(n), P = new Float32Array(n), Pswing = new Float32Array(n);
    const direct = turnTo(a.yawOut, b.yawIn);
    for (let k = 0; k < n; k++) { const e = ease(S[k] / len); swing[k] = a.yawOut + (direct - a.yawOut) * e; Pswing[k] = a.pitch + (b.pitch - a.pitch) * e; }
    const a0 = Math.min(1.6, len * 0.35), b0 = Math.min(2.6, len * 0.5), far = Math.round(1.8 / GRAIN);
    let h = a.yawOut, end = null;
    for (let k = 0; k < n; k++) {
      const j = Math.min(n - 1, k + far), dx = X[j] - X[k], dz = Z[j] - Z[k];
      if (Math.hypot(dx, dz) > 0.3) h = turnTo(h, heading(dx, dz));
      const wa = 1 - ease(clamp(S[k] / a0, 0, 1)), wb = ease(clamp((S[k] - (len - b0)) / b0, 0, 1));
      let y = h + (a.yawOut - h) * wa;
      if (wb > 0) { end ??= turnTo(y, b.yawIn); y += (end - y) * wb; }
      along[k] = y; P[k] = a.pitch * wa + b.pitch * wb + REST * (1 - wa - wb);
    }
    end ??= turnTo(along[n - 1], b.yawIn);
    const smooth = (A) => {                                    // no sudden turns of the head
      for (let pass = 0, R = 12; pass < 2; pass++) { const src = A.slice(); for (let k = 0; k < n; k++) { let sum = 0; for (let j = -R; j <= R; j++) sum += src[clamp(k + j, 0, n - 1)]; A[k] = sum / (2 * R + 1); } }
    };
    smooth(along);
    for (let k = 0, d0 = a.yawOut - along[0], d1 = end - along[n - 1]; k < n; k++) along[k] += d0 * (1 - k / (n - 1)) + d1 * k / (n - 1);
    let Y = along, T = P, stop = end;
    if (len < 2.6) { Y = swing; T = Pswing; stop = direct; }
    else if (b.gaze === 'view' && b.look) {
      const eyes = new Float32Array(n), a1 = Math.min(2.4, len * 0.4), b1 = Math.min(1.6, len * 0.3); let g = a.yawOut, to = null;
      // by the short way round, unless walk.json says "way": "long" (when the short way would sweep across a wall close by)
      if (b.way === 'long') { const near = turnTo(a.yawOut, heading(b.look[0] - X[0], b.look[1] - Z[0])); g = near + (near > a.yawOut ? -2 : 2) * Math.PI; }
      for (let k = 0; k < n; k++) {
        const dx = b.look[0] - X[k], dz = b.look[1] - Z[k]; if (Math.hypot(dx, dz) > 0.6) g = turnTo(g, heading(dx, dz));
        const wa = 1 - ease(clamp(S[k] / a1, 0, 1)), wb = ease(clamp((S[k] - (len - b1)) / b1, 0, 1));
        let y = g + (a.yawOut - g) * wa;
        if (wb > 0) { to ??= turnTo(y, b.yawIn); y += (to - y) * wb; }
        eyes[k] = y; Pswing[k] = b.pitch + (a.pitch - b.pitch) * wa;
      }
      to ??= turnTo(eyes[n - 1], b.yawIn); const y0 = eyes[0], y1 = eyes[n - 1];
      smooth(eyes);
      for (let k = 0, d0 = y0 - eyes[0], d1 = y1 - eyes[n - 1]; k < n; k++) eyes[k] += d0 * (1 - k / (n - 1)) + d1 * k / (n - 1);
      Y = eyes; T = Pswing; stop = to;
    }
    const round = stop - b.yawIn; b.yaw += round; b.yawIn += round; b.yawOut += round;       // the same view, counted in whole turns from where this leg came
    // the same again in steps of equal effort, so that neither the feet nor the head are ever hurried
    const E = new Float32Array(n); for (let k = 1; k < n; k++) E[k] = E[k - 1] + Math.hypot(S[k] - S[k - 1], SWING * (Y[k] - Y[k - 1]), SWING * (T[k] - T[k - 1]));
    const effort = Math.max(E[n - 1], 1e-3), m = Math.max(2, Math.ceil(effort / GRAIN) + 1), out = { len, effort, n: m, X: new Float32Array(m), Z: new Float32Array(m), Y: new Float32Array(m), P: new Float32Array(m) };
    for (let q = 0, i = 0; q < m; q++) {
      const e = q / (m - 1) * effort; while (i < n - 2 && E[i + 1] < e) i++;
      const u = clamp((e - E[i]) / (E[i + 1] - E[i] || 1), 0, 1), mix = (A) => A[i] + (A[i + 1] - A[i]) * u;
      out.X[q] = mix(X); out.Z[q] = mix(Z); out.Y[q] = mix(Y); out.P[q] = mix(T);
    }
    return out;
  }
  // where each room's stay begins and ends, in page scroll: the walk to it takes the first part of its stretch of the page
  function layout() {
    if (!guide.ready) return;
    const S = guide.S, vh = ui.stage.clientHeight || innerHeight;
    S[0].depart = tour.scrollOf(stop.t + 0.012);
    for (let i = 1; i < S.length; i++) {
      const s = S[i], bottom = s.el.getBoundingClientRect().bottom + scrollY - vh;      // the page is here when the room's stretch ends at the foot of the screen
      s.depart = bottom - s.out; s.arrive = Math.max(s.depart - s.stay, S[i - 1].depart + 0.2 * vh);
    }
    guide.span = vh; guide.y = -1;
  }
  // Where the page's walk is when the page is at y: fills g, and returns which stay it is in or which leg it is on.
  function poseAt(y, g) {
    const S = guide.S, calm = reduce.matches;
    let i = 0; while (i + 1 < S.length && y >= S[i + 1].arrive) i++;        // the last viewpoint reached
    let f = i + 1 < S.length && y > S[i].depart ? (y - S[i].depart) / (S[i + 1].arrive - S[i].depart) : -1;
    if (calm && f >= 0) { if (f >= 0.5) i++; f = -1; }                       // reduced motion: from one view to the next, no walking
    if (f >= 0) {                                                           // on the way to the next
      const leg = guide.legs[i], q = glide(f) * (leg.n - 1), k = Math.min(leg.n - 2, Math.floor(q)), u = q - k;
      g.x = leg.X[k] + (leg.X[k + 1] - leg.X[k]) * u; g.z = leg.Z[k] + (leg.Z[k + 1] - leg.Z[k]) * u; g.yaw = leg.Y[k] + (leg.Y[k + 1] - leg.Y[k]) * u; g.pitch = leg.P[k] + (leg.P[k + 1] - leg.P[k]) * u;
      g.shift = S[i].shift + (S[i + 1].shift - S[i].shift) * ease(f);
      g.mix = i === 0 ? ease(clamp(f / 0.5, 0, 1)) : 1;
    } else {                                                                // at a viewpoint, while its section is read
      const s = S[i], h = calm || i === 0 ? 0.5 : clamp((y - s.arrive) / (s.depart - s.arrive), 0, 1);
      // the view drifts across while the section is read; it sets off and stops as gently as a walk does
      g.x = s.x; g.z = s.z; g.yaw = s.yawIn + (s.yawOut - s.yawIn) * ease(h); g.pitch = s.pitch; g.shift = s.shift; g.mix = i === 0 ? 0 : 1;
    }
    return { i, f };
  }
  function guideAt(y) {
    const S = guide.S, g = guide.now, { i, f } = poseAt(y, g);
    // for the page (src/story.js): the room last reached, how far the walk to the next one is (-1 while the view
    // rests), how far through its stay the view is, and how far the page has moved on after the last room
    const s = S[i], last = S[S.length - 1];
    guide.at.i = i; guide.at.f = f; guide.at.h = i === 0 ? 0 : clamp((y - s.arrive) / Math.max(1, s.depart - s.arrive), 0, 1); guide.at.out = last.out ? clamp((y - last.depart) / last.out, 0, 1) : 0;
    const away = i > 0 ? 1 : clamp((y - S[0].depart) / (0.26 * guide.span), 0, 1), scene = f < 0 && i > 0 ? S[i].id : '';
    if (away !== guide.away) { guide.away = away; section.style.setProperty('--away', away.toFixed(3)); section.classList.toggle('in-rooms', away >= 1); }
    if (scene !== guide.scene) { guide.scene = scene; section.dataset.scene = scene; }
    const where = `${g.x.toFixed(2)},${g.z.toFixed(2)},${((Math.round(THREE.MathUtils.radToDeg(g.yaw)) % 360) + 360) % 360}`;
    if (where !== section.dataset.guideAt) section.dataset.guideAt = where;
  }
  // The view follows the page a little behind it, as the tour's camera does. Returns true while it is catching up.
  function follow(dt) {
    if (!guide.ready) { if (state === 'off' && tour.progress < tWake) return false; buildGuide(); }
    const y = state === 'off' ? scrollY : lock.y;
    if (guide.y < 0 || reduce.matches) { guide.y = y; guide.v = 0; }
    else {
      const w = 2 / FOLLOW, x = w * dt, e = 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x), c = guide.y - y, t = (guide.v + w * c) * dt;
      guide.v = (guide.v - w * t) * e; guide.y = y + (c + t) * e;
      if (Math.abs(guide.y - y) < 0.3 && Math.abs(guide.v) < 3) { guide.y = y; guide.v = 0; }
    }
    guideAt(guide.y);
    return guide.y !== y;
  }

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

  // ---------------------------------------------------------------- the visitor leads: going somewhere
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

  // ---------------------------------------------------------------- every frame (called by the tour's own loop: one loop, one drawing per frame)
  function frame(dt) {
    let busy = follow(dt);
    if (mix !== mixGoal) {
      mix = reduce.matches ? mixGoal : mixGoal > mix ? Math.min(1, mix + dt / 1.15) : Math.max(0, mix - dt / 0.7);
      busy = true;
      if (state === 'leaving' && mix === 0) finish();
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
          const soft = 1 - Math.exp(-2.2 * dt);
          if (path.look && path.t > 0.5) { want.yaw = turnTo(want.yaw, path.look.yaw); want.pitch += (path.look.pitch - want.pitch) * soft * 2; }
          else {
            const [lx, lz] = spot(path, Math.min(path.len, s1 + 1.2));
            if (Math.hypot(lx - at.x, lz - at.z) > 0.3) want.yaw = turnTo(want.yaw, heading(lx - at.x, lz - at.z));
            want.pitch += (REST - want.pitch) * soft;
          }
        }
        if (path.t >= 1) stopPath();
        busy = true;
      }
    }
    if (state !== 'off') {
      // the head follows the hand closely, and a walk gently
      const quick = 1 - Math.exp(-(hold.turning ? 30 : path && !path.free ? 4.5 : 12) * dt);
      if (Math.abs(want.yaw - at.yaw) + Math.abs(want.pitch - at.pitch) > 2e-4) { at.yaw += (want.yaw - at.yaw) * quick; at.pitch += (want.pitch - at.pitch) * quick; busy = true; }
      else { at.yaw = want.yaw; at.pitch = want.pitch; }
      if (rings?.goal.visible) { rings.goal.material.opacity = 0.95 * (path ? 1 - smooth(clamp((path.t - 0.75) / 0.25, 0, 1)) : 0); if (!path) rings.goal.visible = false; }
    }
    // whose camera draws: the tour's own until the page walks on from the last stop, this one from there on
    const viewing = state !== 'off' || (guide.ready && guide.now.mix > 0);
    if (viewing !== guide.viewing) { guide.viewing = viewing; tour.view = viewing ? cam : null; for (const o of sky || []) o.visible = viewing; }
    if (viewing) pose();
    if (state !== 'off') report();
    return busy;
  }
  function stopPath() { path = null; }
  // The picture is the tour's own at the stop, the page's from there on (guide.now), and the visitor's once they
  // take over (at). Each hands over to the next smoothly.
  function pose() {
    const g = guide.now;
    gp.set(g.x, eyeY, g.z); we.set(g.pitch, g.yaw, 0); gq.setFromEuler(we);
    let fov = wide, shift = g.shift;
    if (g.mix < 1) {
      const e = smooth(g.mix), src = tour.camera;
      src.getWorldPosition(tp); src.getWorldQuaternion(tq);
      gp.lerpVectors(tp, gp, e); gq.slerpQuaternions(tq, gq, e); fov = src.fov + (wide - src.fov) * e; shift *= e;
    }
    if (mix > 0) {
      const e = smooth(mix);
      tp.set(at.x, eyeY, at.z); we.set(at.pitch, at.yaw, 0); tq.setFromEuler(we);
      gp.lerp(tp, e); gq.slerp(tq, e); fov += (wide - fov) * e; shift *= 1 - e;
    }
    cam.position.copy(gp); cam.quaternion.copy(gq); cam.fov = fov;
    // the view is turned towards the side of the screen that the words leave free: the picture slides, the lens does not swing
    if (Math.abs(shift) > 1e-4) cam.setViewOffset(1000 * cam.aspect, 1000, -shift * 1000 * cam.aspect, 0, 1000 * cam.aspect, 1000); else if (cam.view) cam.clearViewOffset();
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

  // ---------------------------------------------------------------- taking the camera, and giving it back
  // At the last stop of the tour the walk starts at the front door. In a room it starts where the page has brought
  // the visitor, looking the same way. The page stays where it is until the walk is over.
  function enter(e) {
    if (state !== 'off') return;
    if (!guide.ready) buildGuide();
    rings ??= makeRings(); drawnRoute ??= findRoute();
    from = e?.currentTarget || ui.starts[0];
    let g = guide.now;
    if (g.mix < 1) {                                          // at the stop: from the door, as the tour's camera has it
      tour.scrollToStop(cfg.stop, 'instant'); guide.y = -1; follow(0); g = guide.now;
      const begin = plan.isOpen(first.at[0], first.at[1]) ? first.at : plan.nearest(first.at[0], first.at[1]) || first.at, look = facing(first);
      at.x = begin[0]; at.z = begin[1]; at.yaw = want.yaw = look.yaw; at.pitch = want.pitch = look.pitch; lock.el = null;
    } else {
      const here = plan.isOpen(g.x, g.z) ? [g.x, g.z] : plan.nearest(g.x, g.z) || [g.x, g.z];
      at.x = here[0]; at.z = here[1]; at.yaw = want.yaw = g.yaw; at.pitch = want.pitch = g.pitch;
      lock.el = from.closest('.scene') || guide.S.find((s) => s.id === guide.scene)?.el || guide.S[guide.S.length - 1].el;
    }
    lock.y = scrollY; lock.top = lock.el ? lock.el.getBoundingClientRect().top : 0;
    path = null; shove = 0; vel.f = vel.s = 0; keys.clear(); room = ''; drawn = '';
    tour.hold = g.mix < 1 ? stop.t : null;
    state = 'on'; mixGoal = 1; if (reduce.matches) mix = 1;
    ui.root.hidden = false; void ui.root.offsetWidth; ui.root.classList.add('is-in'); ui.hint?.classList.remove('is-done');
    section.classList.add('is-walking'); section.dataset.mode = 'walk'; document.documentElement.classList.add('walking');
    for (const el of others) el.setAttribute('inert', '');
    sizeMap();
    ui.surface.focus({ preventScroll: true });
    tour.invalidate();
  }
  // Leaving: near where the walk began, the view simply settles back. From anywhere else that would mean flying
  // through walls, so the picture dips to the backdrop and comes back where the page is.
  function leave({ cut = false, focus = true } = {}) {
    if (state !== 'on') return;
    state = 'leaving'; path = null; keys.clear(); hold.id = null; ui.surface.classList.remove('is-turning');
    ui.root.classList.remove('is-in'); rings.over.visible = rings.goal.visible = false;
    backTo = focus;
    const g = guide.now, hx = g.mix < 1 ? first.at[0] : g.x, hz = g.mix < 1 ? first.at[1] : g.z, near = Math.hypot(at.x - hx, at.z - hz) < 2.2 && !plan.walled(at.x, at.z, hx, hz);
    if (cut || reduce.matches) { mix = mixGoal = 0; finish(); }
    else if (near) { mixGoal = 0; tour.invalidate(); }
    else { section.classList.add('is-dipping'); clearTimeout(dip); dip = setTimeout(() => { mix = mixGoal = 0; finish(); section.classList.remove('is-dipping'); }, 260); }
  }
  function finish() {
    state = 'off'; mix = mixGoal = 0;
    tour.hold = null; guide.y = -1;
    for (const o of drawnRoute) { o.material.opacity = 1; o.visible = true; }
    ui.root.hidden = true; ui.root.classList.remove('is-in');
    section.classList.remove('is-walking'); section.dataset.mode = 'tour'; document.documentElement.classList.remove('walking');
    for (const el of others) el.removeAttribute('inert');
    if (backTo) from?.focus({ preventScroll: true });
    tour.invalidate();
  }

  // ---------------------------------------------------------------- hands
  for (const b of ui.starts) b.addEventListener('click', enter);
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
  // turned on its side, an address bar sliding away) moves the page too: then the page is put back where it was.
  let resized = -1e9;
  const relock = () => { if (lock.el) scrollBy({ top: lock.el.getBoundingClientRect().top - lock.top, behavior: 'instant' }); else tour.scrollToStop(cfg.stop, 'instant'); lock.y = scrollY; };
  addEventListener('resize', () => { if (state === 'on') { resized = performance.now(); relock(); } });
  addEventListener('scroll', () => {
    if (state !== 'on') return;
    if (performance.now() - resized < 600) relock();
    else if (Math.abs(scrollY - lock.y) > 12) leave({ cut: true, focus: false });
  }, { passive: true });

  // The page leads from now on: this module is asked before every drawing, and learns of every change of size.
  tour.onFrame = frame; tour.onViewResize = fit;
  fit(tour.camera.aspect);
  if (ui.scenes && 'ResizeObserver' in window) new ResizeObserver(() => { layout(); tour.invalidate(); }).observe(ui.scenes);   // words that change length (a language, a font arriving) move the sections
  const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 600));
  idle(() => { if (!guide.ready) { buildGuide(); tour.invalidate(); } });     // the plan is read before the rooms are reached, where the browser has a quiet moment

  // the walk is on offer: at the last stop its button comes first and the demo button steps back, and every room has one
  for (const b of ui.starts) { b.hidden = false; b.closest('.actions')?.classList.add('has-walk'); }
  section.dataset.mode = 'tour';
  tour.invalidate();
  // for tools/ and ?debug: put the visitor somewhere, looking somewhere (degrees)
  const stand = (x, z, yaw = 0, pitch = 0) => { path = null; at.x = x; at.z = z; at.yaw = want.yaw = THREE.MathUtils.degToRad(yaw); at.pitch = want.pitch = THREE.MathUtils.degToRad(pitch); tour.invalidate(); };
  const api = { enter, leave, goToRoom, stand, get state() { return state; }, get plan() { prepare(); return plan; }, get guide() { if (!guide.ready) buildGuide(); return guide; }, poseAt(y) { if (!guide.ready) buildGuide(); const g = {}; poseAt(y, g); return g; }, rebuild() { buildGuide(); tour.invalidate(); }, at, cfg, camera: cam };
  return api;
}
