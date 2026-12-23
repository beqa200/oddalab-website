// Looking around by yourself: four places in the apartment, each a picture of everything round one point, by day and in
// the evening. Drag, arrow keys or a finger turn the head; a mark on the floor walks to the next room; the switch
// changes the light and keeps the view. Like the film, it is one picture and one triangle, so it runs anywhere.
import { t, onLangChange } from '../i18n.js';

const EYE = 9.78, FLOOR = 8.22, D = Math.PI / 180;
const ROOMS = {
  living: { at: [8.7, -4.3], yaw: 14, to: ['kitchen', 'terrace'] },
  kitchen: { at: [3.0, -4.45], yaw: -18, to: ['living', 'bedroom'] },
  bedroom: { at: [-5.3, -4.9], yaw: -82, to: ['kitchen'] },
  terrace: { at: [6.6, -9.9], yaw: 168, to: ['living'] },
};
const VS = 'attribute vec2 a;varying vec2 q;void main(){q=a;gl_Position=vec4(a,0,1);}';
const FS = `precision highp float;varying vec2 q;uniform sampler2D A,B;uniform vec2 t;uniform vec2 h;uniform float k,za,zb;
vec3 see(sampler2D s,float z){vec3 f=vec3(q*t*z,1.);float cp=cos(h.y),sp=sin(h.y);vec3 g=vec3(f.x,f.z*cp-f.y*sp,f.z*sp+f.y*cp);float c=cos(h.x),n=sin(h.x);vec3 d=normalize(vec3(g.x*c+g.y*n,-g.x*n+g.y*c,g.z));
  return texture2D(s,vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/3.14159265)).rgb;}
void main(){vec3 c=see(A,za);if(k>0.)c=mix(c,see(B,zb),k);gl_FragColor=vec4(c,1);}`;

export function createLook(base, { onopen, onclose } = {}) {
  const el = document.createElement('div'); el.className = 'look'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
  el.innerHTML = `<canvas tabindex="0"></canvas><div class="look__spots"></div>
    <button class="look__close" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
    <div class="look__bar"><div class="look__rooms">${Object.keys(ROOMS).map((r) => `<button type="button" data-room="${r}" aria-pressed="false"></button>`).join('')}</div>
    <button class="look__light" type="button" aria-pressed="false"><i></i><span></span></button></div><p class="look__hint" aria-hidden="true"></p><p class="sr-only" role="status"></p>`;
  document.body.append(el);
  const canvas = el.querySelector('canvas'), spots = el.querySelector('.look__spots'), hint = el.querySelector('.look__hint'), said = el.querySelector('[role="status"]'), light = el.querySelector('.look__light');
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), V = { room: 'living', evening: false, yaw: 0, pitch: -0.05, vy: 0, vp: 0, idle: true }; let gl = null, U, raf = 0, last = 0, shift = null, back = null, busy = false; const tex = new Map();

  function start() {
    gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false }); if (!gl) return false; const p = gl.createProgram();
    for (const [k, s] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); } gl.linkProgram(p); gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const a = gl.getAttribLocation(p, 'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    U = Object.fromEntries(['A', 'B', 't', 'h', 'k', 'za', 'zb'].map((n) => [n, gl.getUniformLocation(p, n)])); gl.uniform1i(U.A, 0); gl.uniform1i(U.B, 1); return true;
  }
  const name = (r = V.room, e = V.evening) => `${r}-${e ? 'evening' : 'day'}`;
  // the files are kept as they came; of the unpacked pictures, which are large, only the last three
  const files = new Map(), fetched = (n) => { if (!files.has(n)) files.set(n, fetch(`${base}look/${n}.avif`).then((r) => { if (!r.ok) throw new Error(n); return r.blob(); }).catch((e) => { files.delete(n); throw e; })); return files.get(n); };
  async function load(n) {
    if (tex.has(n)) { const x = tex.get(n); tex.delete(n); tex.set(n, x); return x; }
    const small = gl.getParameter(gl.MAX_TEXTURE_SIZE) < 6144 || !matchMedia('(pointer: fine)').matches, b = await createImageBitmap(await fetched(n), small ? { resizeWidth: 4096, resizeHeight: 2048, resizeQuality: 'high' } : {}), x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x);
    for (const [a, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, v);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, b); b.close(); tex.set(n, x); if (tex.size > 3) { const old = [...tex.keys()].find((k) => k !== name() && k !== n); gl.deleteTexture(tex.get(old)); tex.delete(old); } return x;
  }
  const wrap = (a) => a - Math.round(a / (2 * Math.PI)) * 2 * Math.PI, ease = (x) => x * x * (3 - 2 * x);
  function frame(now) {
    raf = 0; if (el.hidden) return; const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now;
    if (V.idle && !calm.matches) V.vy += (0.035 - V.vy) * Math.min(1, dt * 1.5); else if (!drag) { const f = Math.exp(-4.2 * dt); V.vy *= f; V.vp *= f; }
    V.yaw = wrap(V.yaw + V.vy * dt); V.pitch = Math.min(1.1, Math.max(-1.05, V.pitch + V.vp * dt));
    let k = 0, za = 1, zb = 1; if (shift) { const s = Math.min(1, (now - shift.t0) / shift.ms); k = ease(shift.walk ? Math.max(0, s * 1.5 - 0.5) : s); if (shift.walk) { V.yaw = wrap(shift.y0 + wrap(shift.y1 - shift.y0) * ease(Math.min(1, s * 1.7))); V.pitch = shift.p0 + (-0.06 - shift.p0) * ease(s); za = 1 - 0.42 * ease(s) * s; zb = 1.16 - 0.16 * ease(s); } if (s === 1) { shift.done(); shift = null; k = 0; za = zb = 1; } }
    const w = canvas.clientWidth, h = canvas.clientHeight, r = Math.min(devicePixelRatio || 1, 2, 1920 / Math.max(w, h)), W = Math.round(w * r), H = Math.round(h * r); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    const ty = Math.tan((w > h ? 33 : 40) * D), tx = ty * w / h; V.tx = tx; V.ty = ty; gl.viewport(0, 0, W, H); gl.uniform2f(U.t, tx, ty); gl.uniform2f(U.h, V.yaw, V.pitch); gl.uniform1f(U.k, k); gl.uniform1f(U.za, za); gl.uniform1f(U.zb, zb);
    if (V.tex) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, shift?.tex || V.tex); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, V.tex); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    for (const b of spots.children) {
      const [x, y] = ROOMS[b.dataset.to].at, dx = x - ROOMS[V.room].at[0], dy = y - ROOMS[V.room].at[1], far = Math.hypot(dx, dy), a = wrap(Math.atan2(dx, dy) - V.yaw), cp = Math.cos(V.pitch), sp = Math.sin(V.pitch), X = far * Math.sin(a), Y = far * Math.cos(a), Z = FLOOR - EYE, f = Y * cp + Z * sp, u = Z * cp - Y * sp;
      const on = f > 0.2 && Math.abs(X / f / tx) < 1.1 && !shift; b.style.opacity = on ? 1 : 0; b.style.pointerEvents = on ? '' : 'none'; if (on) b.style.transform = `translate3d(${((0.5 + X / f / tx / 2) * w).toFixed(1)}px,${((0.5 - u / f / ty / 2) * h).toFixed(1)}px,0) translate(-50%,-50%)`;
    }
    if (shift || drag || V.idle && !calm.matches || Math.abs(V.vy) + Math.abs(V.vp) > 0.002 || held.size) wake();
  }
  const wake = () => { if (!raf) { raf = requestAnimationFrame(frame); } };

  function words() {
    el.setAttribute('aria-label', t('look.name')); canvas.setAttribute('aria-label', t('look.how')); canvas.setAttribute('role', 'img'); el.querySelector('.look__close').setAttribute('aria-label', t('look.close')); hint.textContent = t('look.hint');
    for (const b of el.querySelectorAll('[data-room]')) b.textContent = t(`look.${b.dataset.room}`); light.querySelector('span').textContent = t(V.evening ? 'look.evening' : 'look.day'); for (const b of spots.children) b.lastElementChild.textContent = t(`look.${b.dataset.to}`);
  }
  onLangChange(words);
  function arrive() {
    for (const b of el.querySelectorAll('[data-room]')) b.setAttribute('aria-pressed', String(b.dataset.room === V.room)); light.setAttribute('aria-pressed', String(V.evening));
    spots.replaceChildren(...ROOMS[V.room].to.map((r) => { const b = document.createElement('button'); b.type = 'button'; b.dataset.to = r; b.className = 'look__spot'; b.innerHTML = '<i></i><span></span>'; b.addEventListener('click', () => walk(r)); return b; })); words(); said.textContent = t(`look.${V.room}`); wake();
    for (const n of [name(V.room, !V.evening), ...ROOMS[V.room].to.map((r) => name(r))]) fetched(n).catch(() => {});   // what may be asked for next is fetched while you look
  }
  async function change(room, evening, step) {
    if (busy || room === V.room && evening === V.evening && V.tex) return; busy = true; el.classList.add('is-busy');
    try {
      const next = await load(name(room, evening)); await new Promise((done) => {
        const [x, y] = ROOMS[room].at, [x0, y0] = ROOMS[V.room].at, end = () => { V.room = room; V.evening = evening; V.tex = next; done(); }; if (!V.tex) return end();
        V.vy = V.vp = 0; shift = { tex: next, t0: performance.now(), ms: calm.matches ? 200 : step ? 1300 : 900, walk: step && !calm.matches, y0: V.yaw, y1: Math.atan2(x - x0, y - y0), p0: V.pitch, done: end }; wake();
      });
    } catch { /* the picture did not arrive: stay where you are */ } busy = false; el.classList.remove('is-busy'); arrive();
  }
  const walk = (r) => { V.idle = false; const near = ROOMS[V.room].to.includes(r); return change(r, V.evening, near).then(() => { if (!near) V.yaw = ROOMS[r].yaw * D; wake(); }); };

  // ---- the hand ----
  let drag = null; const held = new Set(), touch = () => { V.idle = false; hint.classList.add('is-gone'); };
  canvas.addEventListener('pointerdown', (e) => { if (shift) return; touch(); drag = { x: e.clientX, y: e.clientY, t: performance.now() }; V.vy = V.vp = 0; canvas.setPointerCapture(e.pointerId); el.classList.add('is-turning'); wake(); });
  canvas.addEventListener('pointermove', (e) => { if (!drag) return; const now = performance.now(), dt = Math.max(4, now - drag.t) / 1000, s = 2 * V.ty / canvas.clientHeight, a = -(e.clientX - drag.x) * s, b = (e.clientY - drag.y) * s; V.yaw = wrap(V.yaw + a); V.pitch += b; V.vy = V.vy * 0.6 + a / dt * 0.4; V.vp = V.vp * 0.6 + b / dt * 0.4; drag = { x: e.clientX, y: e.clientY, t: now }; });
  const drop = () => { if (drag && performance.now() - drag.t > 80) V.vy = V.vp = 0; drag = null; el.classList.remove('is-turning'); wake(); }; canvas.addEventListener('pointerup', drop); canvas.addEventListener('pointercancel', drop);
  el.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') return close(); const k = { ArrowLeft: [-0.9, 0], ArrowRight: [0.9, 0], ArrowUp: [0, 0.6], ArrowDown: [0, -0.6] }[e.key]; if (k && !shift) { e.preventDefault(); touch(); V.vy = k[0] || V.vy; V.vp = k[1] || V.vp; wake(); }
  });
  for (const b of el.querySelectorAll('[data-room]')) b.addEventListener('click', () => walk(b.dataset.room)); light.addEventListener('click', () => { V.idle = false; change(V.room, !V.evening, false); }); el.querySelector('.look__close').addEventListener('click', () => close());

  function open(room = 'living', evening = false) {
    if (!gl && !start()) return false; back = document.activeElement; V.room = room; V.evening = evening; V.yaw = ROOMS[room].yaw * D; V.pitch = -0.05; V.idle = true; V.tex = null; hint.classList.remove('is-gone'); el.hidden = false; void el.offsetWidth; el.classList.add('is-in');
    for (const x of document.body.children) if (x !== el && x.tagName !== 'SCRIPT') x.inert = true; document.documentElement.classList.add('is-looking'); onopen?.(); canvas.focus({ preventScroll: true }); change(room, evening, false); return true;
  }
  function close() { el.classList.remove('is-in'); for (const x of document.body.children) x.inert = false; document.documentElement.classList.remove('is-looking'); onclose?.(); back?.focus({ preventScroll: true }); setTimeout(() => { el.hidden = true; }, 420); }
  addEventListener('resize', wake); return { open, close, V, load };
}
