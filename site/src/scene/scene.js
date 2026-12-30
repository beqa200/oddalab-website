// One scene of the film, played by the scroll. The clip lies in site/public/scene as single pictures: f000.webp, f001.webp, ...
// All of them are fetched, every eighth first, and only those near the place on the screen are kept unpacked.
const $ = (s) => document.querySelector(s), clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const base = new URL('scene/', document.baseURI).href;
// p: an upright cut for phones, l: large, s: for small windows on simple screens
const kind = () => (S.vw / S.vh < 0.6 ? 'p' : Math.max(S.vw, S.vh * 16 / 9) * Math.min(devicePixelRatio || 1, 2) < 1700 ? 's' : 'l');
const stage = $('.reel__stage'), section = $('.reel'), canvas = $('.reel__film'), screen = glass(canvas), first = $('.reel__first'), shade = $('.reel__shade');
const SCREENS = 4.6, FILM = [0.12, 4.1];                                         // how long the scene is, and where on it the clip runs, in screens
const SAY = [['.say--title', -1, -0.5, 0.3, 0.75], ['.say--two', 1.55, 1.95, 2.6, 2.95], ['.say--three', 3.55, 4.05, 99, 100]].map(([s, ...t]) => ({ el: $(s), t }));
const S = { y: scrollY, v: 0, vw: 1, vh: 1, n: 0, set: '' }; let raf = 0, last = 0, info = null, blobs = [], open = new Map(), busy = 0;

function measure() { S.vw = stage.clientWidth; S.vh = stage.clientHeight; const k = Math.min(devicePixelRatio || 1, 2), w = Math.min(Math.round(S.vw * k), 2880); canvas.width = w; canvas.height = Math.round(w * S.vh / S.vw); section.style.height = `${Math.round((SCREENS + 1) * S.vh)}px`; if (info && kind() !== S.set) pictures(); wake(); }
const wake = () => { if (!raf) raf = requestAnimationFrame(frame); };
const file = (i, set) => `${base}${set}/f${String(i).padStart(3, '0')}.webp`;

async function load() {
  info = await (await fetch(`${base}scene.json`)).json(); S.n = info.frames; fetch(`${base}flow.webp`).then((r) => r.blob()).then(createImageBitmap).then((b) => { screen.flow(b, info.flow); wake(); }).catch(() => {}); return pictures();
}
async function pictures() {
  const set = S.set = kind(), into = blobs = []; for (const b of open.values()) b?.close(); open = new Map(); screen.clear(); const order = [], seen = new Set(); for (const step of [8, 4, 2, 1]) for (let i = 0; i < S.n; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); }
  let next = 0; const work = async () => { while (next < order.length && S.set === set) { const i = order[next++]; for (let k = 0; k < 3 && !into[i]; k++) { try { const r = await fetch(file(i, set)); if (r.ok) into[i] = await r.blob(); } catch { await new Promise((r) => setTimeout(r, 400 * (k + 1))); } } wake(); } };
  await Promise.all(Array.from({ length: 6 }, work));
}
// unpack what lies around the place p, the nearest first, and put away what is far
function around(p) {
  const near = 3, far = S.set === 'l' ? 8 : 11, mine = open, way = S.v >= 0 ? 1 : -1, want = []; for (let d = 0; d <= far; d++) for (const i of [Math.floor(p) + d * way, Math.floor(p) - d * way]) if (i >= 0 && i < S.n && (d <= near || (i - p) * way > 0) && blobs[i] && !open.has(i) && !want.includes(i)) want.push(i);
  for (const i of want) { if (busy >= 6) break; busy++; open.set(i, null); createImageBitmap(blobs[i], { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then((b) => { if (mine === open) open.set(i, b); else b.close(); wake(); }, () => mine.delete(i)).finally(() => { busy--; wake(); }); }
  for (const [i, b] of open) if (b && Math.abs(i - p) > far + 2) { b.close(); open.delete(i); }
}
function best(i, side) { for (let d = 0; d < S.n; d++) { const j = i + d * side; if (j < 0 || j >= S.n) break; if (open.get(j)) return j; } return -1; }
function middle(t) { const F = info.focus; let i = 0; while (i < F.length - 2 && F[i + 1][0] < t) i++; return F[i][1] + (F[i + 1][1] - F[i][1]) * clamp((t - F[i][0]) / (F[i + 1][0] - F[i][0])); }
// what part of the picture is on the screen, as shares of the picture: offset and size
function cut(t) { const [w, h] = info.size, W = canvas.width, H = canvas.height, s = Math.max(W / w, H / h), cw = W / (w * s), ch = H / (h * s); return [clamp(middle(t) - cw / 2, 0, 1 - cw), (1 - ch) / 2, cw, ch]; }

// which part of the whole picture the files i and j hold: left edges and width
const held = (i, j) => (S.set === 'p' ? [info.crop.at[i], info.crop.at[j], info.crop.width] : [0, 0, 1]);

// the pictures do not lie evenly along the clip (see clip_frames.py)
function place(q) { const A = info.at; let i = 0, j = S.n - 1; while (j - i > 1) { const m = (i + j) >> 1; if (A[m] <= q) i = m; else j = m; } return i + clamp((q - A[i]) / (A[j] - A[i])); }

function frame(now) {
  raf = 0; const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now; const w = 9, d = S.y - scrollY, e = Math.exp(-w * dt), k = (S.v + w * d) * dt; S.y = scrollY + (d + k) * e; S.v = (S.v - w * k) * e; let calm = Math.abs(S.y - scrollY) < 0.1 && Math.abs(S.v) < 1; if (calm) { S.y = scrollY; S.v = 0; }
  const t = S.y / S.vh;
  for (const { el, t: [a, b, c, z] } of SAY) { const o = smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (z - c))); if (el.o !== o) { el.o = o; el.style.opacity = o.toFixed(3); el.style.visibility = o > 0.004 ? 'visible' : 'hidden'; el.style.transform = `translate3d(0,${((1 - smooth((t - a) / (b - a))) * 34 - smooth((t - c) / (z - c)) * 60).toFixed(1)}px,0)`; } }
  shade.style.opacity = Math.max(SAY[1].el.o || 0, SAY[2].el.o || 0).toFixed(3);
  if (S.n) {
    const q = clamp((t - FILM[0]) / (FILM[1] - FILM[0])), p = place(q); around(p); const i = Math.min(Math.floor(p), S.n - 2), A = open.get(i), B = open.get(i + 1), f = p - i;
    const one = f < 0.5 ? best(i, -1) : best(i + 1, 1), any = one >= 0 ? one : Math.max(best(i, -1), best(i + 1, 1)), ok = A && B ? screen.draw(i, A, i + 1, B, clamp(f), cut(q), held(i, i + 1)) : any >= 0 && screen.draw(any, open.get(any), any, open.get(any), 0, cut(q), held(any, any));
    const next = S.v >= 0 ? i + 2 : i - 1; if (ok) screen.ahead(next, open.get(next));
    if (ok && !canvas.on) { canvas.on = true; canvas.classList.add('is-on'); }
  }
  if (!calm) wake(); window.__scene = { t, open: [...open].filter(([, b]) => b).length, blobs: blobs.filter(Boolean).length, n: S.n, set: S.set };
}
// Draws a moment between two pictures. Both are bent along the way every point goes (flow.webp) until they lie on each other, then mixed:
// no double image, however slowly one scrolls. Without WebGL 2 the nearer picture is shown.
function glass(c) {
  const g = c.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  if (!g) { const x = c.getContext('2d', { alpha: false }); return { flow() {}, clear() {}, ahead() {}, draw(i, A, j, B, f, [u, v, w, h], [l, r, k]) { const b = f < 0.5 ? A : B; x.drawImage(b, clamp((u - (f < 0.5 ? l : r)) / k, 0, 1 - w / k) * b.width, v * b.height, w / k * b.width, h * b.height, 0, 0, c.width, c.height); return true; } }; }
  const VS = `#version 300 es
  out vec2 q; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); q=vec2(p.x,1.-p.y); gl_Position=vec4(p*2.-1.,0.,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 q; out vec4 o; uniform sampler2D a,b,m; uniform vec4 cut; uniform vec3 tile,held; uniform vec2 cells,size; uniform float f,most;
  float part(vec2 p,vec2 k){ vec2 c=clamp(p*size,vec2(.5),size-.5); float v=(texture(m,(tile.xy+k*size+c)/cells).r*255.-128.)/127.; return v*abs(v)*most; }
  vec3 A(vec2 p){ return texture(a,clamp(vec2((p.x-held.x)/held.z,p.y),0.,1.)).rgb; } vec3 B(vec2 p){ return texture(b,clamp(vec2((p.x-held.y)/held.z,p.y),0.,1.)).rgb; }
  float grain(vec2 p){ vec3 h=fract(vec3(p.xyx)*.1031); h+=dot(h,h.yzx+33.33); return fract((h.x+h.y)*h.z); }
  vec3 film(vec3 c){ float n=grain(gl_FragCoord.xy)+grain(gl_FragCoord.xy+91.7)-1.; return c+n*.028*(1.-.6*dot(c,vec3(.3,.6,.1))); }                // a little grain, as on film: hides that the clip is softer than the screen
  void main(){ vec2 p=cut.xy+q*cut.zw; if(f<=0.||most<=0.){ o=vec4(film(mix(A(p),B(p),step(.5,f))),1.); return; }
    vec2 u=vec2(part(p,vec2(0.,0.)),part(p,vec2(1.,0.))), v=vec2(part(p,vec2(0.,1.)),part(p,vec2(1.,1.)));
    o=vec4(film(mix(A(p-(1.-f)*f*u+f*f*v),B(p+(1.-f)*(1.-f)*u-f*(1.-f)*v),f)),1.); }`;
  const make = (t, s) => { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(h)); return h; };
  const P = g.createProgram(); g.attachShader(P, make(g.VERTEX_SHADER, VS)); g.attachShader(P, make(g.FRAGMENT_SHADER, FS)); g.linkProgram(P); g.useProgram(P); g.bindVertexArray(g.createVertexArray()); const U = (n) => g.getUniformLocation(P, n), u = Object.fromEntries(['a', 'b', 'm', 'cut', 'tile', 'held', 'cells', 'size', 'f', 'most'].map((n) => [n, U(n)]));
  const sheet = () => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); return t; };
  const pool = Array.from({ length: 6 }, () => ({ t: sheet(), i: -1, used: 0 })), map = sheet(); let way = null, clock = 0, fresh = false; g.activeTexture(g.TEXTURE0);
  const tex = (i, bitmap) => { let s = pool.find((x) => x.i === i); if (!s) { s = pool.reduce((x, y) => (y.used < x.used ? y : x)); s.i = i; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, s.t); fresh = true; g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, bitmap); }   // RGBA: as RGB the picture is converted first, three times slower on a Mac
    s.used = ++clock; return s.t; };
  c.addEventListener('webglcontextlost', () => { c.classList.remove('is-on'); });
  return {
    flow(b, meta) { g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, map); g.texImage2D(g.TEXTURE_2D, 0, g.RGB8, g.RGB, g.UNSIGNED_BYTE, b); way = { ...meta, w: b.width, h: b.height }; b.close(); },
    clear() { for (const s of pool) { s.i = -1; s.used = 0; } },
    // hands the card the picture that comes next, in a frame that had nothing new to load
    ahead(i, bitmap) { if (!fresh && bitmap) tex(i, bitmap); },
    draw(i, A, j, B, f, cut, held) {
      fresh = false;
      const a = tex(i, A), b = tex(j, B); g.viewport(0, 0, c.width, c.height); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, a); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, b); g.uniform1i(u.a, 0); g.uniform1i(u.b, 1); g.uniform1i(u.m, 2); g.uniform4fv(u.cut, cut); g.uniform3fv(u.held, held); g.uniform1f(u.f, f);
      if (way && i !== j) { const [w, h] = way.tile; g.uniform2f(u.size, w, h); g.uniform2f(u.cells, way.w, way.h); g.uniform3f(u.tile, i % way.columns * w * 2, Math.floor(i / way.columns) * h * 2, 0); g.uniform1f(u.most, way.most[i]); } else g.uniform1f(u.most, 0);
      g.drawArrays(g.TRIANGLES, 0, 3); return true;
    },
  };
}

addEventListener('scroll', wake, { passive: true }); addEventListener('resize', measure); measure(); load();
