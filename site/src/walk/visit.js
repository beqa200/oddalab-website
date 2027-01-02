// Walking through the apartment by yourself, wherever you like: the arrow keys (or W and S) walk and turn, A and D step
// sideways, a drag looks around, a click on the floor leads there, and on a phone there is a round pad for the thumb.
// What one may stand on comes from floor.js, what one sees from stage.js, which puts it together out of panoramas taken all
// over the home (public/flight/places, made by blender/tbilisi/stands.py). This file moves the visitor, and sees to it
// that the panoramas round him are there before he needs them.
import { t, onLangChange } from '../i18n.js';
import { unpack } from '../home/reel.js';
import { createStage } from './stage.js';
import { createFloor } from './floor.js';

const D = Math.PI / 180, TAU = Math.PI * 2, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), wrap = (a) => a - Math.round(a / TAU) * TAU, pause = (ms) => new Promise((r) => setTimeout(r, ms));
// the rooms with a button: where one comes to stand, and the way one looks there, in degrees from north to the right
const ROOMS = { living: { at: [-19.35, 4.35], yaw: -88 }, kitchen: { at: [-17.6, 7.95], yaw: 48 }, child: { at: [-12.05, 6.1], yaw: -172 }, bedroom: { at: [-7.6, 4.05], yaw: -112 }, terrace: { at: [-20.75, -0.72], yaw: -137 } };
// which room a point lies in; the first that fits
const AREAS = [['terrace', -30, -5, 0, 0.1], ['living', -24.4, 0.1, -14.02, 7.05], ['kitchen', -24.4, 7.05, -13.3, 11.1], ['child', -14.02, 0.1, -10.57, 7.05], ['bedroom', -10.57, 0.1, -4, 5.13], ['hall', -13.4, 5.13, -4, 9]];
const roomAt = (x, y) => AREAS.find(([, a, b, c, d]) => x >= a && x < c && y >= b && y < d)?.[0] || 'hall';
// the light on thin curtains, by day and in the evening: where the sun is, and what colour the cloth takes
const CLOTH = [{ sun: [-0.82, -0.57, 0], tone: [0.93, 0.85, 0.74] }, { sun: [-0.5, 0.87, 0], tone: [0.52, 0.42, 0.33] }];
const WALK = 1.5, RUN = 2.6, TURN = 1.7;                                               // metres and radians in a second

export async function createVisit(base, { onopen, onclose } = {}) {
  const dir = `${base}places/`, json = (f) => fetch(`${dir}${f}${__FILM__}`).then((r) => { if (!r.ok) throw new Error(f); return r.json(); }), [info, ground] = await Promise.all([json('places.json'), json('floor.json')]), floor = await createFloor(ground);
  const small = !matchMedia('(pointer: fine)').matches || Math.min(screen.width, screen.height) < 700, calm = matchMedia('(prefers-reduced-motion: reduce)'), eyes = info.eye;
  // ASK: how many panoramas are asked for every spot (and a few more when one stands still, which shows more of what stands behind something); KEEP: how many stay unpacked. [name of the file, width and height of one of its four parts]
  const ASK = small ? 3 : 4, KEEP = small ? 7 : 10, [PIC, TW, TH] = small ? ['s', 1024, 1536] : ['b', 1280, 1920], [BIG, BW, BH] = small ? ['b', 1280, 1920] : ['l', 2048, 3072], BIGS = small ? 1 : 2, fine = small ? '-s' : '';
  const names = Object.keys(info.at).filter((n) => info.light.day?.includes(n)), evenings = names.length && names.every((n) => info.light.evening?.includes(n)), lean = navigator.connection?.saveData;

  const el = document.createElement('div'); el.className = 'look'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
  const arrow = (k, r) => `<button type="button" tabindex="-1" data-go="${k}"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path transform="rotate(${r} 12 12)" d="M6 14.5L12 8.5l6 6"/></svg></button>`;
  el.innerHTML = `<canvas tabindex="0"></canvas>
    <button class="look__close" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
    <p class="look__hint" aria-hidden="true"></p>
    <div class="look__pad" role="group">${arrow('up', 0)}${arrow('right', 90)}${arrow('down', 180)}${arrow('left', 270)}<i></i></div>
    <div class="look__bar"><div class="look__rooms">${Object.keys(ROOMS).map((r) => `<button type="button" data-room="${r}" aria-pressed="false"></button>`).join('')}</div>
    <button class="look__light" type="button" aria-pressed="false"${evenings ? '' : ' hidden'}><i></i><span></span></button></div>
    <svg class="look__plan" viewBox="-25.3 -11.9 22.2 14.6" aria-hidden="true"><path class="rim" d="${info.plan.rim}"/><path class="floor" d="${info.plan.floor}"/><path class="things" d="${info.plan.things}"/><path class="glass" d="${info.plan.glass}"/><path class="walls" d="${info.plan.walls}"/><g><path class="cone" d="M0 0L-2.5 -3.4A4.2 4.2 0 0 1 2.5 -3.4Z"/><circle r=".5"/></g></svg><p class="sr-only" role="status"></p>`;
  document.body.append(el);
  const $ = (s) => el.querySelector(s), canvas = $('canvas'), hint = $('.look__hint'), said = $('[role="status"]'), light = $('.look__light'), pad = $('.look__pad'), knob = pad.querySelector('i'), plan = $('.look__plan'), me = plan.querySelector('g');
  const V = { eye: [...ROOMS.living.at, eyes], vel: [0, 0], yaw: 0, pitch: -0.05, vy: 0, vp: 0, evening: false, path: null, face: null, still: 0, bob: 0, room: null, over: null, ring: [0, 0, 0], pad: [0, 0], scale: 1, peak: 1, tx: 1, ty: 1 };
  const stage = await createStage(canvas, `${dir}home.mesh${__FILM__}`, info, { slots: small ? 6 : 8, smooth: !small || devicePixelRatio < 3 }), { gl } = stage;

  // ---- the panoramas: files are kept as they came; unpacked ones, which are large, only for the places nearby ----
  const files = new Map(), get = (p, priority = 'auto') => { if (!files.has(p)) files.set(p, fetch(dir + p + __FILM__, { priority }).then((r) => { if (!r.ok) throw new Error(p); return r.blob(); }).catch((e) => { files.delete(p); throw e; })); return files.get(p); };
  const key = (n, e = V.evening) => `${n}/${e ? 1 : 0}`, parts = (n, e, k = PIC) => [0, 1, 2, 3].map((i) => `${n}-${e ? 'evening' : 'day'}/${k}${i}.avif`), maps = new Map(), pics = new Map(), queue = []; let strips = true;
  // pictures go to the graphics card in strips, a little in every frame, so that no frame has to wait for a large one
  function send(tex, x, b, still, then) { queue.push({ tex, x, b, y: 0, still, then }); wake(); }
  function feed(rows) { const q = queue[0]; if (!q) return; if (!q.still()) { q.b.close(); queue.shift(); return; } const n = strips ? Math.min(rows, q.b.height - q.y) : q.b.height; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, q.tex); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, q.y); gl.texSubImage2D(gl.TEXTURE_2D, 0, q.x, q.y, q.b.width, n, gl.RGBA, gl.UNSIGNED_BYTE, q.b); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); q.y += n; if (q.y >= q.b.height) { q.b.close(); queue.shift(); q.then(); } }
  async function probe() { try { const d = new ImageData(1, 2); d.data.set([255, 0, 0, 255, 0, 0, 255, 255]); const b = await createImageBitmap(d, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), x = stage.texture(1, 1, gl.NEAREST), f = gl.createFramebuffer(), q = new Uint8Array(4); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, q); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); stage.drop(x); return q[2] > 200 && q[0] < 50 && !gl.getError(); } catch { return false; } }
  strips = await probe();
  function map(n) { if (!maps.has(n)) { const m = { tex: null }; maps.set(n, m); m.load = get(`${n}${fine}.webp`).then(unpack).then((b) => { m.tex = stage.texture(b.width, b.height, gl.NEAREST); stage.put(m.tex, 0, 0, b); b.close(); wake(); }).catch((e) => { maps.delete(n); throw e; }); m.load.catch(() => {}); } return maps.get(n).load; }
  function load(n, e = V.evening) {
    const id = key(n, e); let p = pics.get(id); if (p) { pics.delete(id); pics.set(id, p); return p.load; } p = { id, n, e, done: 0, tex: null, at: [...info.at[n], eyes], near: info.near[n + fine], ev: info.ev?.[e ? 'evening' : 'day']?.[n] || 0 }; pics.set(id, p); let ok, no; const all = new Promise((a, b) => { ok = a; no = b; }); p.no = no; const here = () => pics.get(id) === p;
    parts(n, e).forEach((f, i) => get(f).then(unpack).then((b) => { if (!here()) return b.close(); p.tex ??= stage.texture(TW * 4, TH); send(p.tex, i * TW, b, here, () => { if (++p.done === 4) ok(); }); }).catch((x) => { if (here()) pics.delete(id); no(x); }));
    p.load = Promise.all([all, map(n)]); p.load.then(() => { p.map = maps.get(n)?.tex; p.ready = true; wake(); }, () => {}); const held = new Set([...cast.map((c) => c.pic), ...outs, ...want.map((m) => pics.get(key(m))), ...[...coming].map((k) => pics.get(k))]);      // coming: what a change of place waits for
    for (const [old, q] of pics) { if (pics.size <= KEEP) break; if (old !== id && !held.has(q)) { stage.drop(q.tex); pics.delete(old); q.no(new Error('gone')); } } return p.load;
  }
  // the sharp pictures of the places next to where one stands still; their textures are used again and again
  const bigs = []; const large = (n, e) => !lean && (small || info.large.includes(`${n}-${e ? 'evening' : 'day'}`)) && gl.getParameter(gl.MAX_TEXTURE_SIZE) >= BW * 4;
  function sharpen(n, e = V.evening) {
    const id = key(n, e); let b = bigs.find((x) => x.id === id); if (b || !large(n, e)) return b; if (bigs.length < BIGS) bigs.push(b = { tex: null }); else b = bigs.find((x) => !want.slice(0, BIGS).includes(x.n) || x.e !== e); if (!b || b.id && cast.some((c) => c.big === b && c.on > 0)) { if (b) b.leave = true; return null; }
    Object.assign(b, { id, n, e, done: 0, ready: false, leave: false }); const here = () => b.id === id;
    parts(n, e, BIG).forEach((f, i) => get(f).then((x) => (here() ? unpack(x) : null)).then((x) => { if (!x) return; if (!here()) return x.close(); b.tex ??= stage.texture(BW * 4, BH); send(b.tex, i * BW, x, here, () => { if (++b.done === 4) b.ready = true; }); }).catch(() => { if (here()) b.id = null; })); return b;
  }

  // the town behind the windows: half a panorama from in front of the west windows, and half a one from in front of the south windows, without glass and railings. Both stay as long as the light does
  let town = null; const [TPIC, UW, UH] = small || lean || gl.getParameter(gl.MAX_TEXTURE_SIZE) < 4096 ? ['b', 1280, 1920] : ['l', 2048, 3072];
  async function views(e) {
    if (!info.town || town?.e === e) return town; const mine = { e, of: Object.entries(info.town).map(([n, [x, y, from]]) => ({ n, at: [x, y, eyes], near: info.near[n + fine], from, tex: null })) };
    await Promise.all(mine.of.map((p) => Promise.all([map(p.n), ...[0, 1].map((i) => get(`${p.n}-${e ? 'evening' : 'day'}/${TPIC}${i}.avif`).then(unpack).then((b) => new Promise((ok) => { p.tex ??= stage.texture(UW * 2, UH); send(p.tex, i * UW, b, () => true, ok); })))]).then(() => { p.map = maps.get(p.n).tex; }))); return mine;
  }
  const settle = (t) => { if (t === town) return; town?.of.forEach((p) => stage.drop(p.tex)); town = t; wake(); };

  // ---- which of them are asked ----
  let want = [], cast = [], coming = new Set(), seenFrom = [1e9, 0], order = [], outs = [null, null, 0];
  // the nearest ones that the eye can see count first, those ahead a little before those behind; one that is asked already stays a little longer
  function rank() {
    const [x, y] = [V.eye[0] + V.vel[0] * 0.45, V.eye[1] + V.vel[1] * 0.45], s = Math.sin(V.yaw), c = Math.cos(V.yaw); if (Math.hypot(x - seenFrom[0], y - seenFrom[1]) > 0.08 || !order.length) { seenFrom = [x, y]; for (const n of names) { const a = info.at[n]; far[n] = Math.hypot(a[0] - x, a[1] - y) + (floor.sees([x, y], a) ? 0 : 2.2); } }
    const cost = (n) => { const a = info.at[n], u = a[0] - x, w = a[1] - y, d = Math.hypot(u, w) || 1e-3; return far[n] * (1 - 0.2 * Math.min(1, d) * (u * s + w * c) / d) - (want.includes(n) ? 0.22 : 0); }; order = [...names].sort((a, b) => cost(a) - cost(b)); return order;
  }
  // one that lies further on, where one looks: it sees what the lamp or the chair before one hides from all the near ones
  function beyond(near) { const [x, y] = V.eye, s = Math.sin(V.yaw), c = Math.cos(V.yaw); let best = null, least = 2.1; for (const n of order) { if (near.includes(n)) continue; const a = info.at[n], u = a[0] - x, w = a[1] - y, f = u * s + w * c, b = Math.abs(u * c - w * s); if (f < 1.3 || f > 5.5 || b > 0.7 * f || far[n] > Math.hypot(u, w) + 1.5) continue; const q = Math.abs(f - 2.7) + b * 0.9 - (want.includes(n) ? 0.35 : 0); if (q < least) { least = q; best = n; } } return best; }
  const far = {}, ready = (n, e = V.evening) => pics.get(key(n, e))?.ready;
  function choose(dt) {
    rank(); const on = beyond(order.slice(0, ASK - 1)), near = [...new Set([...order.slice(0, ASK), ...(on ? [on] : []), ...order.slice(ASK, KEEP - 3)])]; let asked = 0; for (const n of near) { const p = pics.get(key(n)); if (!p && asked < 2 && busy() < 3) { load(n); asked++; } else if (p) load(n); }
    const rest = V.still > 0.25, now = order.filter((n) => ready(n)), next = [...now.slice(0, ASK - 1), ...(rest ? now.slice(ASK - 1, ASK + (small ? 0 : 1)).filter((n) => far[n] < 2.6) : [])], on2 = on && ready(on) && !next.includes(on) ? on : now.find((n) => !next.includes(n)); want = on2 ? [...next, on2] : next; if (!want.length) return;
    // a place comes in slowly and goes out slowly, so that nothing jumps where two of them differ a little
    const first = !cast.length, step = dt / 0.3; if (rest && !V.fade) want.slice(0, BIGS).forEach((n) => sharpen(n));
    for (const n of want) { const p = pics.get(key(n)), b = bigs.find((x) => x.id === p.id && x.ready && !x.leave); for (const q of b ? [b, null] : [null]) if ((q || !b) && !cast.some((c) => c.pic === p && c.big === q) && cast.length < stage.N) cast.push({ pic: p, big: q, on: first ? 1 : 0, tex: q ? q.tex : p.tex, map: p.map, at: p.at, near: p.near }); }
    for (const c of cast) { const b = bigs.find((x) => x.id === c.pic.id && x.ready && !x.leave), on = want.includes(c.pic.n) && c.pic.e === V.evening && (c.big ? c.big === b : !(b && cast.some((d) => d.big === b && d.on > 0.99))); c.up = on; c.on = clamp(c.on + (on ? step : -step)); } cast = cast.filter((c) => c.on > 0 || c.up);
    if (cast.length >= stage.N && want.some((n) => !cast.some((c) => c.pic.n === n))) { const last = cast.filter((c) => !c.up).sort((a, b) => a.on - b.on)[0]; if (last) cast.splice(cast.indexOf(last), 1); }
    // the town behind the windows: from the nearest place outdoors
    const open = (info.out || names).filter((n) => ready(n)).sort((a, b) => far[a] - far[b]), o = pics.get(key(open[0] || want[0])); if (!outs[0] || !outs[0].tex || outs[0].e !== V.evening || !pics.has(outs[0].id)) outs = [o, o, 0]; else if (outs[1] !== outs[0]) { outs[2] = Math.min(1, outs[2] + step); if (outs[2] === 1) outs = [outs[1], outs[1], 0]; } else if (o !== outs[0]) outs = [outs[0], o, 0];
  }
  // the eye gets used to the light of a room as one comes into it
  function adapt(dt) { const U = info.used?.[V.evening ? 'evening' : 'day']; if (!U) return; const to = [0, 0, 0, 0]; let sum = 0; for (const n of order) { if (!U[n]) continue; const w = Math.exp(-((far[n] / 1.3) ** 2)) + 1e-6; sum += w; for (let i = 0; i < 4; i++) to[i] += U[n][i] * w; } const k = V.used ? 1 - Math.exp(-dt * 2.4) : 1; V.used ??= [1, 1, 1, 0]; V.far = 0; for (let i = 0; i < 4; i++) { const d = to[i] / sum - V.used[i]; V.used[i] += d * k; V.far = Math.max(V.far, Math.abs(d)); } }
  const busy = () => [...pics.values()].filter((p) => !p.ready).length;
  // everything round the visitor comes over the line beforehand, the nearest first, while nothing else has to
  let fetching = false; async function ahead() { if (fetching || lean) return; fetching = true; const mine = V.evening; for (const n of [...order]) { if (el.hidden || V.evening !== mine) break; if (small && far[n] > 7) continue; await pause(60); while (busy()) await pause(150); await Promise.all([...parts(n, mine), `${n}${fine}.webp`].map((f) => get(f, 'low').catch(() => {}))); } fetching = false; if (V.evening !== mine && !el.hidden) ahead(); }

  // ---- one frame ----
  let raf = 0, last = 0, drag = null, sum = 0, count = 0, before = 0, settled = false; const held = new Set(), wake = () => { if (!raf) raf = requestAnimationFrame(frame); }, has = (...k) => (k.some((x) => held.has(x)) ? 1 : 0);
  function move(dt) {
    const go = has('up') - has('down') - V.pad[1], side = has('east') - has('west'), turn = has('right') - has('left') + V.pad[0]; if ((go || side || turn) && !V.fade) { V.path = V.face = V.goal = null; } const top = has('run') ? RUN : WALK, s = Math.sin(V.yaw), c = Math.cos(V.yaw); let u = 0, w = 0;
    if (turn) V.vy += (turn * TURN - V.vy) * Math.min(1, dt * 9); else if (!drag) { const f = Math.exp(-7 * dt); V.vy *= f; V.vp *= f; }
    if (V.path) {
      // along the way: always towards a point a little further on, so that corners become curves
      const P = V.path, [x, y] = V.eye; while (P.length > 2 && Math.hypot(P[1][0] - x, P[1][1] - y) < 0.35) P.shift(); let left = Math.hypot(P[1][0] - x, P[1][1] - y), goal = P[1]; for (let i = 2; i < P.length; i++) left += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); if (P.length > 2) { const d = Math.hypot(P[1][0] - x, P[1][1] - y), l = Math.hypot(P[2][0] - P[1][0], P[2][1] - P[1][1]) || 1, k = clamp((0.75 - d) / l), q = [P[1][0] + (P[2][0] - P[1][0]) * k, P[1][1] + (P[2][1] - P[1][1]) * k]; if (k && floor.open([x, y], q)) goal = q; }
      const d = Math.hypot(goal[0] - x, goal[1] - y) || 1e-3, v = Math.min(1.45 + 0.17 * Math.max(0, left - 2), 3.1, Math.sqrt(2 * 2.2 * Math.max(0, left - 0.01)) * 0.9); u = (goal[0] - x) / d * v; w = (goal[1] - y) / d * v; if (V.guided && !drag) V.face = left < 1.6 && V.last !== null ? V.last : left > 0.5 ? Math.atan2(u, w) : V.face; if (left < 0.03) { V.path = V.goal = null; if (V.last !== null) V.face = V.last; u = w = 0; }
    } else if (!V.fade) { const l = Math.max(1, Math.hypot(go, side)), f = go < 0 ? 0.8 : 1; u = (s * go * f + c * side * 0.85) / l * top; w = (c * go * f - s * side * 0.85) / l * top; }
    const k = 1 - Math.exp(-dt * (u || w ? 8 : 11)); V.vel[0] += (u - V.vel[0]) * k; V.vel[1] += (w - V.vel[1]) * k; let v = Math.hypot(...V.vel); if (v < 0.004 && !u && !w) { V.vel = [0, 0]; v = 0; }
    if (v) { const [x, y] = V.eye, q = floor.step([x, y], V.vel[0] * dt, V.vel[1] * dt), m = Math.hypot(q[0] - x, q[1] - y) / dt; V.eye[0] = q[0]; V.eye[1] = q[1]; if (m < v * 0.98) V.vel = [(q[0] - x) / dt, (q[1] - y) / dt]; if (V.path && m < 0.02 && (V.stuck = (V.stuck || 0) + dt) > 0.6) { V.path = V.goal = null; V.stuck = 0; } v = m; V.bob += m * dt; }
    V.speed = v; V.eye[2] = eyes + (Math.cos(V.bob * Math.PI / 0.72) - 1) * (calm.matches ? 0 : 0.008) * Math.min(1, v);
    if (V.face !== null && !drag) { const q = V.path ? 4 : 3.4, x = wrap(V.yaw - V.face), e = Math.exp(-q * dt), n = (V.vy + q * x) * dt; V.yaw = wrap(V.face + (x + n) * e); V.vy = (V.vy - q * n) * e; V.pitch += (-0.05 - V.pitch) * Math.min(1, dt * 1.8); if (!V.path && Math.abs(x) < 0.002 && Math.abs(V.vy) < 0.004) { V.face = null; V.vy = 0; } } else V.yaw = wrap(V.yaw + V.vy * dt);
    return v || turn || V.face !== null || V.path || Math.abs(V.vy) + Math.abs(V.vp) > 0.002;
  }
  function size() { const w = canvas.clientWidth, h = canvas.clientHeight, r = Math.min(devicePixelRatio || 1, small ? 2.2 : 2, (small ? 1700 : 2560) / Math.max(w, h)) * V.scale, W = Math.round(w * r), H = Math.round(h * r); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; } V.ty = Math.tan((w > h ? 27.5 : 38) * D); V.tx = V.ty * w / h; }
  function frame(now) {
    raf = 0; const gone = now - last, dt = Math.min(0.05, gone / 1000 || 0.016); last = now; if (el.hidden && !V.held) { while (queue.length) feed(1e9); return; }
    const moving = move(dt); V.still = moving || drag?.on ? 0 : V.still + dt; if (queue.length) { let n = V.still > 0.1 ? 4 : 1; while (n-- && queue.length) feed(Math.ceil(1.1e6 / queue[0].b.width)); }
    size(); const most = info.lat - Math.atan(V.ty) - 0.01; V.pitch = clamp(V.pitch + V.vp * dt, -most, most); choose(dt); adapt(dt); V.peak += ((V.still > 0.15 ? 3 : 1) - V.peak) * Math.min(1, dt * 5);
    if (V.hover && V.still > 0.05 && !drag) { V.over = point(...V.hover)?.floor || null; canvas.classList.toggle('is-way', !!V.over); V.hover = null; } const o = V.goal || (V.still > 0.05 || V.path ? V.over : null), a = V.ring; if (o) { a[0] = o[0]; a[1] = o[1]; } a[2] += ((o ? 0.75 : 0) - a[2]) * Math.min(1, dt * 10); if (a[2] < 0.01) a[2] = 0;
    draw(now); me.setAttribute('transform', `translate(${V.eye[0].toFixed(2)} ${(-V.eye[1]).toFixed(2)}) rotate(${(V.yaw / D).toFixed(1)})`); place(roomAt(V.eye[0], V.eye[1])); if (moving) watch(gone);
    if (moving || V.fade || drag?.on || queue.length || V.still < 0.9 || cast.some((c) => c.on < 1 || !c.up) || outs[1] !== outs[0] || V.far > 0.004 || (a[2] > 0 && a[2] < 0.74) || V.hover || busy()) wake();
  }
  function draw(now = performance.now()) {
    if (!cast.length || !outs[0]?.tex) return; const to = cast.reduce((s, c) => s + c.pic.ev * c.on, 0) / (cast.reduce((s, c) => s + c.on, 0) || 1), g = (p) => 2 ** ((to - p.ev) / 2.2); for (const c of cast) c.g = g(c.pic); const [a, b, k] = outs, view = { eye: V.eye, yaw: V.yaw, pitch: V.pitch, tx: V.tx, ty: V.ty };
    stage.draw(view, [...cast].sort((x, y) => y.on - x.on), [{ ...a, g: g(a) }, { ...b, g: g(b) }, k], { ring: V.ring, peak: V.peak, crisp: V.still > 0.15, used: V.used, town: town?.e === V.evening ? { of: town.of, on: clamp((V.eye[1] + 0.15) / 0.5), g: g({ ev: 0 }) } : null, cloth: CLOTH[V.evening ? 1 : 0], dbg: V.dbg || 0 }); if (V.fade) { const k = clamp((now - V.fade) / (calm.matches ? 260 : 900)); stage.over(1 - k * k * (3 - 2 * k)); if (k === 1) { V.fade = 0; if (V.wish) { const w = V.wish; V.wish = null; jump(...w); } } }
  }
  // If the machine cannot keep up, the picture gives way before the movement does, but only when that helps: a screen that is drawn 30 times a second looks slow too
  function watch(gap) { if (settled || gap > 200) return; sum += gap; if (++count < 40) return; const mean = sum / count; sum = count = 0; if (before && mean > before * 0.85) { V.scale = Math.min(1, V.scale / 0.8); settled = true; return; } before = 0; if (mean > 25 && V.scale > 0.55) { before = mean; V.scale *= 0.8; } }

  // ---- where to ----
  // what lies under a point of the screen: how far, where, and where one could stand there
  function point(x, y) {
    const a = x / canvas.clientWidth * 2 - 1, b = 1 - y / canvas.clientHeight * 2, s = stage.pick(a, b, { eye: V.eye, yaw: V.yaw, pitch: V.pitch, tx: V.tx, ty: V.ty }), u = a * V.tx, v = b * V.ty, cp = Math.cos(V.pitch), sp = Math.sin(V.pitch), cy = Math.cos(V.yaw), sy = Math.sin(V.yaw), f = cp - v * sp, z = sp + v * cp, l = Math.hypot(u, f, z), r = [(u * cy + f * sy) / l, (-u * sy + f * cy) / l, z / l], d = s ?? 30, X = V.eye.map((q, i) => q + r[i] * d), low = s !== null && X[2] < info.floor + 0.06;
    return { s, X, r, floor: low ? floor.near(X[0], X[1], 0.45) : null };
  }
  // where a click leads: to that spot of the floor, beside the thing that was clicked, or as far as one can go that way
  function lead(x, y) { const p = point(x, y); if (p.floor) return p.floor; const near = p.s !== null && floor.near(p.X[0], p.X[1], 1.3); if (near) return near; const l = Math.hypot(p.r[0], p.r[1]) || 1; let q = [V.eye[0], V.eye[1]]; for (let d = 0; d < Math.min(p.s ?? 9, 9); d += 0.1) { const n = [V.eye[0] + p.r[0] / l * d, V.eye[1] + p.r[1] / l * d]; if (floor.at(...n) < 0) break; q = n; } return Math.hypot(q[0] - V.eye[0], q[1] - V.eye[1]) > 0.3 ? q : null; }
  function walk(to, { face = null, guided = true } = {}) {
    if (!to) return false; touch(); if (calm.matches) { jump(to, V.evening, face); return true; } if (V.fade) return false; const P = floor.way([V.eye[0], V.eye[1]], to); if (!P) return false; const d = Math.hypot(P.at(-1)[0] - V.eye[0], P.at(-1)[1] - V.eye[1]); if (d < 0.05) { if (face !== null) { V.face = face; wake(); } return true; }
    V.path = P; V.goal = P.at(-1); V.last = face; V.stuck = 0; V.face = null; V.guided = guided && (P.length > 2 || face !== null || Math.abs(wrap(Math.atan2(P[1][0] - P[0][0], P[1][1] - P[0][1]) - V.yaw)) > 0.5); V.still = 0; for (const n of names.filter((n) => Math.hypot(info.at[n][0] - V.goal[0], info.at[n][1] - V.goal[1]) < 2)) parts(n, V.evening).forEach((f) => get(f, 'low').catch(() => {})); wake(); return true;
  }
  // somewhere else, or another light, at once: the picture of before fades away over the new one
  async function jump(to, evening, face = null) {
    const e = [...to, eyes], at = V.eye, was = V.evening; let sky = town; if (V.coming || V.fade) { V.wish = [to, evening, face]; return; } V.coming = true; try { const away = Object.fromEntries(names.map((n) => [n, Math.hypot(info.at[n][0] - to[0], info.at[n][1] - to[1]) + (floor.sees(to, info.at[n]) ? 0 : 2.2)])), near = [...names].sort((a, b) => away[a] - away[b]); const L = near.slice(0, ASK), o = [...(info.out || [])].sort((a, b) => near.indexOf(a) - near.indexOf(b))[0]; if (o && !L.includes(o)) L.push(o); coming = new Set(L.map((n) => key(n, evening))); [sky] = await Promise.all([views(evening), ...L.map((n) => load(n, evening))]); } catch { V.coming = false; return; } finally { coming = new Set(); }
    V.coming = false; if (V.wish || el.hidden) { const w = V.wish; V.wish = null; if (w && !el.hidden) jump(...w); return; } draw();      // in the meantime the visitor has thought of another place: then there at once
    stage.hold(); V.fade = performance.now(); V.path = V.goal = null; V.vel = [0, 0]; if (to[0] !== at[0] || to[1] !== at[1]) V.eye = e; V.evening = evening; settle(sky); V.used = undefined; if (face !== null) V.yaw = face; cast = []; want = []; outs = [null, null, 0]; order = []; seenFrom = [1e9, 0]; if (was !== evening) { words(); ahead(); } wake();
  }

  // ---- words, and where one is ----
  function words() {
    el.setAttribute('aria-label', t('look.name')); canvas.setAttribute('aria-label', t('look.how')); canvas.setAttribute('role', 'img'); $('.look__close').setAttribute('aria-label', t('look.close')); pad.setAttribute('aria-label', t('look.pad')); for (const b of pad.querySelectorAll('button')) b.setAttribute('aria-label', t(`look.${b.dataset.go}`)); hint.textContent = t(matchMedia('(pointer: fine)').matches ? 'look.hint' : 'look.tap');
    for (const b of el.querySelectorAll('[data-room]')) b.textContent = t(`look.${b.dataset.room}`); light.querySelector('span').textContent = t(V.evening ? 'look.evening' : 'look.day'); light.setAttribute('aria-pressed', String(V.evening));
  }
  onLangChange(words);
  function place(r) { if (r === V.room) return; V.room = r; for (const b of el.querySelectorAll('[data-room]')) b.setAttribute('aria-pressed', String(b.dataset.room === r)); said.textContent = t(`look.${r}`); }      // in the hall no button is lit

  // ---- the hand ----
  const touch = () => hint.classList.add('is-gone');
  canvas.addEventListener('pointerdown', (e) => { if (e.button || drag) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), t0: performance.now(), far: 0 }; V.vy = V.vp = 0; canvas.setPointerCapture(e.pointerId); canvas.focus({ preventScroll: true }); wake(); });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) { if (e.pointerType === 'mouse') { V.hover = [e.clientX, e.clientY]; wake(); } return; } if (e.pointerId !== drag.id) return;
    drag.far = Math.max(drag.far, Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0)); if (drag.far < 5) return; if (!drag.on) { drag.on = true; V.face = null; V.guided = false; el.classList.add('is-turning'); touch(); }
    const now = performance.now(), dt = Math.max(4, now - drag.t) / 1000, s = 2 * V.ty / canvas.clientHeight, a = -(e.clientX - drag.x) * s, b = (e.clientY - drag.y) * s; V.yaw = wrap(V.yaw + a); V.pitch += b; V.vy = V.vy * 0.6 + a / dt * 0.4; V.vp = V.vp * 0.6 + b / dt * 0.4; Object.assign(drag, { x: e.clientX, y: e.clientY, t: now }); wake();
  });
  const drop = (e) => { if (!drag || e.pointerId !== drag.id) return; const d = drag; drag = null; el.classList.remove('is-turning'); if (d.on) { if (performance.now() - d.t > 80) V.vy = V.vp = 0; } else if (e.type === 'pointerup' && performance.now() - d.t0 < 600) { const q = lead(e.clientX, e.clientY); if (q) walk(q); } wake(); };
  canvas.addEventListener('pointerup', drop); canvas.addEventListener('pointercancel', drop); canvas.addEventListener('pointerleave', () => { V.over = V.hover = null; wake(); });
  const KEYS = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', KeyA: 'west', KeyD: 'east', KeyW: 'up', KeyS: 'down', KeyQ: 'left', KeyE: 'right', ShiftLeft: 'run', ShiftRight: 'run' };
  const show = () => { for (const b of pad.querySelectorAll('button')) b.classList.toggle('is-on', held.has(b.dataset.go)); };
  el.addEventListener('keydown', (e) => { if (e.key === 'Escape') return close(); const k = KEYS[e.key] || KEYS[e.code]; if (!k || e.metaKey || e.ctrlKey || e.altKey) return; e.preventDefault(); if (held.has(k)) return; held.add(k); show(); if (k !== 'run') touch(); wake(); });
  addEventListener('keyup', (e) => { const k = KEYS[e.key] || KEYS[e.code]; if (k && held.delete(k)) { show(); wake(); } if (e.key === 'Meta') { held.clear(); show(); } }); addEventListener('blur', () => { held.clear(); show(); });
  // the wheel walks here as it does on the page: on, or back, for as long as it turns
  let turn = 0; el.addEventListener('wheel', (e) => { if (e.ctrlKey) return; e.preventDefault(); if (Math.abs(e.deltaY) < 3) return; const k = e.deltaY > 0 ? 'up' : 'down'; held.delete(k === 'up' ? 'down' : 'up'); held.add(k); clearTimeout(turn); turn = setTimeout(() => { held.delete('up'); held.delete('down'); }, 160); touch(); wake(); }, { passive: false });
  // the pad: pushed up or down one walks, to the sides one turns, the further the faster. Its four arrows light up with the keys
  const push = (e) => { const r = pad.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / R, y = (e.clientY - r.top - R) / R; const l = Math.hypot(x, y) || 1, k = clamp((l - 0.12) / 0.55) / l; x *= k; y *= k; if (Math.abs(x) < 0.3 * Math.abs(y)) x = 0; if (Math.abs(y) < 0.3 * Math.abs(x)) y = 0; V.pad = [x, y]; knob.style.transform = `translate(${(x * R * 0.42).toFixed(1)}px,${(y * R * 0.42).toFixed(1)}px)`; touch(); wake(); };
  const free = () => { V.pad = [0, 0]; knob.style.transform = ''; pad.classList.remove('is-held'); wake(); };
  pad.addEventListener('pointerdown', (e) => { if (e.button) return; e.preventDefault(); pad.setPointerCapture(e.pointerId); pad.classList.add('is-held'); push(e); canvas.focus({ preventScroll: true }); }); pad.addEventListener('pointermove', (e) => { if (pad.hasPointerCapture(e.pointerId)) push(e); }); for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) pad.addEventListener(k, free); pad.addEventListener('contextmenu', (e) => e.preventDefault());
  pad.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b || e.detail) return; held.add(b.dataset.go); wake(); setTimeout(() => held.delete(b.dataset.go), 350); });      // pressed by a screen reader: one step
  for (const b of el.querySelectorAll('[data-room]')) b.addEventListener('click', () => { const r = ROOMS[b.dataset.room]; walk(r.at, { face: r.yaw * D }); });
  plan.addEventListener('click', (e) => { const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(plan.getScreenCTM().inverse()), n = floor.near(q.x, -q.y, 2); if (n) walk(n); });
  $('.look__close').addEventListener('click', () => close());
  light.addEventListener('click', () => jump([V.eye[0], V.eye[1]], !V.evening));

  let from = null;
  async function start(room = 'living', evening = false) {
    const r = ROOMS[room] || ROOMS.living; Object.assign(V, { evening: evening && evenings, yaw: r.yaw * D, pitch: -0.05, vy: 0, vp: 0, eye: [...r.at, eyes], vel: [0, 0], path: null, goal: null, face: null, still: 0, fade: 0, room: null, over: null, hover: null, pad: [0, 0] }); cast = []; want = []; outs = [null, null, 0]; order = []; seenFrom = [1e9, 0]; rank();
    const [sky] = await Promise.all([views(V.evening), ...order.slice(0, 2).map((n) => load(n))]); settle(sky); from = document.activeElement;
    words(); hint.classList.remove('is-gone'); el.hidden = false; void el.offsetWidth; el.classList.add('is-in'); for (const x of document.body.children) if (x !== el && x.tagName !== 'SCRIPT') x.inert = true; document.documentElement.classList.add('is-looking'); onopen?.(); canvas.focus({ preventScroll: true }); if (!history.state?.visit) history.pushState({ visit: true }, ''); last = performance.now(); wake(); ahead();
  }
  // the cross, Escape and the back button of the browser all lead back to the same place on the page
  const close = () => (history.state?.visit ? history.back() : shut()); addEventListener('popstate', () => { if (!el.hidden && !history.state?.visit) shut(); });
  function shut() { held.clear(); show(); V.path = V.goal = null; V.vel = [0, 0]; el.classList.remove('is-in'); for (const x of document.body.children) x.inert = false; document.documentElement.classList.remove('is-looking'); onclose?.(); from?.focus({ preventScroll: true }); setTimeout(() => { el.hidden = true; }, 420); }
  addEventListener('resize', wake);
  // for checks: stand at any point and look any way, with all that belongs to it there
  async function stand(x, y, yaw = V.yaw, pitch = -0.05, { evening = V.evening, without = [] } = {}) { V.evening = evening; V.eye = [x, y, eyes]; V.vel = [0, 0]; V.path = V.goal = null; V.yaw = yaw; V.pitch = pitch; order = []; seenFrom = [1e9, 0]; cast = []; want = []; outs = [null, null, 0]; rank(); order = order.filter((n) => !without.includes(n)); const L = order.slice(0, ASK); coming = new Set(L.map((n) => key(n))); const [sky] = await Promise.all([views(evening), ...L.map((n) => load(n))]); coming = new Set(); settle(sky); wake(); }
  return { start, close, walk, jump, stand, wake, V, info, floor, stage, draw, point, lead, get cast() { return cast; }, get want() { return want; }, get queue() { return queue; }, bigs, pics, busy, ROOMS, roomAt };
}
