// The film: pictures (public/flight, made by blender/tbilisi/pack.py) that the scroll plays. Where the browser can (tape.js) the movement is a video, as large as the sharp pictures; what follows here is
// about the browsers that cannot, and about what comes after the movement.
// There are two of each. The small ones are for the movement: they lie together in a few large files (s/ wide, q/ upright), which
// are fetched before the page opens, so that nothing has to be waited for while one scrolls. The sharp ones (w/, p/) are for the eye that stops: they follow
// one by one, the nearest first, and take the place of a small one where the film rests or goes slowly, never in the middle of a quick movement.
// Unpacking is done by helpers beside the page (workers), and only what lies round the visitor is kept unpacked.
// Between two pictures both are bent along the way every point goes (flow-*.webp) until they lie on each other, so there is
// no double image however slowly one scrolls. That way is guessed from the pictures; where there is one, a map worked out from the
// scene itself (m/, n/: blender/tbilisi/between.py) takes its place: it says exactly where what is seen comes from, and in which of the two pictures, so that near walls and railings stay straight. The big title stands in the sky behind the towers: the first pictures carry in
// their alpha channel where the sky is (see SKY).
import { Tape } from './tape.js';
const DONE = { width: 0, close() {} }, FILM = { width: 0, close() {} };               // stand for a sharp picture, and for one of the video, that is on the graphics card
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), pause = (ms) => new Promise((r) => setTimeout(r, ms)), HOW = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
export const able = () => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } };

// ---- unpacking a picture beside the page; on the page itself only where a browser cannot do it elsewhere ----
const helpers = []; let turn = 0; const waiting = new Map(), HANDS = clamp((navigator.hardwareConcurrency || 4) - 2, 2, 6);
export function unpack(blob) {
  if (!helpers.length) { try { const src = URL.createObjectURL(new Blob([`onmessage=async({data:[n,b]})=>{let p=null;try{p=await createImageBitmap(b,${JSON.stringify(HOW)})}catch{}postMessage([n,p],p?[p]:[])}`], { type: 'text/javascript' })); for (let i = 0; i < HANDS; i++) { const w = new Worker(src); w.jobs = new Set(); w.onmessage = ({ data: [n, p] }) => { w.jobs.delete(n); const [yes, b] = waiting.get(n) || []; waiting.delete(n); yes?.(p || createImageBitmap(b, HOW)); }; w.onerror = () => { w.dead = true; for (const n of w.jobs) { const [yes, b] = waiting.get(n) || []; waiting.delete(n); yes?.(createImageBitmap(b, HOW)); } }; helpers.push(w); } } catch { helpers.push({ dead: true }); } }
  const w = helpers.filter((x) => !x.dead).sort((x, y) => x.jobs.size - y.jobs.size)[0]; if (!w) return createImageBitmap(blob, HOW);
  return new Promise((yes) => { const n = turn++; waiting.set(n, [yes, blob]); w.jobs.add(n); w.postMessage([n, blob]); });
}

// ---- the large files stay in the browser: a second visit does not wait for the line ----
const store = (async () => { try { const c = await caches.open('oddalab-film'); for (const k of await c.keys()) if (!k.url.endsWith(__FILM__)) c.delete(k); return c; } catch { return null; } })();

export class Reel {
  constructor(canvas, base, data, kind, wake) {
    this.canvas = canvas; this.base = base; this.kind = kind; this.data = data; this.n = data.frames; this.marks = data.marks; this.wake = wake; this.size = data.size; this.go = data.moves; this.glass = glass(canvas); this.two = false; this.at = 0; this.way = 1; this.paused = false; this.stopped = false;
    this.small = []; this.full = []; this.maps = []; this.open = new Map(); this.fine = new Map(); this.near = new Map(); this.seen = new Map(); this.busy = [0, 0, 0];     // packed: small, sharp, maps; unpacked: small, sharp, maps; which kind was on the screen last
    this.speed = 0; this.lag = 30; this.cost = 60; this.last = [0, 0]; this.got = 0; this.all = 1; this.net = 0; this.line = 0; this.tape = null; this.parts = [];                                 // pictures a second; how long a small and a sharp one take to unpack, in ms; bytes that are there, and all that the page waits for; how many of them came over the line, and how many a second
  }
  // the sharp ones only where they can be seen
  choose(px) { this.px = px; const two = this.data.sharp !== false && px > this.data.small.size[0] * 1.02; if (!two && this.two) this.sharp(false); this.two = two; this.ready ??= this.load(); }
  sharp(on) { if (!on) { for (const b of this.fine.values()) b?.close(); this.fine = new Map(); } }
  get done() { return Math.min(1, this.got / this.all); }
  // everything the movement needs, then the maps, then the sharp pictures. Resolves when the page can open
  async load() {
    const { small, flow, tape, sky } = this.data, tall = this.kind === 'tall', files = (dir, packs) => packs.map((list, k) => ({ url: `${this.base}${dir}/${String(k).padStart(2, '0')}.bin${__FILM__}`, list, bytes: list.reduce((n, [, b]) => n + b, 0) })), START = 3, EACH = 480000, t = performance.now();
    const maps = this.go ? files(tall ? 'n' : 'm', this.go.packs) : [], far = (p) => Math.min(...p.list.map(([i]) => Math.abs(i - this.at))), work = (list, into, raw) => Promise.all(Array.from({ length: 4 }, async () => { while (list.length && !this.stopped) await this.parcel(list.shift(), into, raw); }));
    // the video: the large one where the screen shows it and the line brings it in time, otherwise the smaller one; the single pictures only where there is no video
    let spec = null; for (const s of this.px > 2100 || !tape?.[1] ? tape || [] : tape.slice(1)) { const how = await Tape.able(s); if (how === 'card' || (how && s === tape.at(-1))) { spec = s; break; } } const sorts = (film) => { const rest = film.slice(1); if (this.at > 8) rest.sort((a, b) => far(a) - far(b)); return [film[0], ...rest]; };
    const letters = sky && fetch(`${this.base}${sky.dir}/00.bin${__FILM__}`, { cache: 'force-cache' }).then((r) => r.arrayBuffer()).then(async (b) => { let o = 0; for (const [i, n] of sky.list) { const p = await unpack(new Blob([b.slice(o, o + n)], { type: 'image/webp' })); o += n; if (!this.stopped) this.glass.sky(i, p, sky); p.close(); } this.got += sky.bytes; this.wake(); }).catch(() => {});
    const paths = fetch(`${this.base}flow-${this.kind}.webp${__FILM__}`, { cache: 'force-cache' }).then((r) => r.blob()).then(unpack).then((b) => { if (!this.stopped) this.glass.flow(b, flow); this.got += flow.bytes; this.wake(); }).catch(() => {}), fixed = flow.bytes + (sky?.bytes || 0), sum = (film) => film.reduce((n, p) => n + p.bytes, fixed);
    if (spec) {
      const other = spec === tape[0] && tape[1] ? tape[1] : null; let film = sorts(files(spec.dir, spec.packs)); this.all = sum(film);
      if (other && !await this.quick(film[0])) { spec = other; film = sorts(files(spec.dir, spec.packs)); this.parts = []; this.all = sum(film); }
      this.spec = spec; this.glass.tape(...spec.size, tall ? 15 : 19); this.tape = new Tape(spec, this.n, { chunk: (i) => this.parts[i], keep: (i, f) => this.glass.keep(i, f, this.at, this.way), has: (i) => this.glass.onTape(i), wake: this.wake, fail: () => this.untape(sorts(files(small.dir, small.packs)), work) });
      let all = false; const rest = work([...film], this.parts, true).then(() => { all = true; }), t1 = performance.now(); await Promise.all([paths, letters]);
      // the page opens when what is still on its way will be there before even a quick visitor gets to it
      while (!all && !this.stopped) { await pause(80); const s = (performance.now() - t1) / 1000, v = this.net / Math.max(s, 0.5), near = [0, 1, 2, 3].every((g) => this.tape?.there(Math.min(this.n - 1, Math.floor(this.at / 8) * 8 + g * 8 + 7))); this.line = v; if (near && film[0].got && s > 1.5 && (this.all - this.got) / v < 9) break; }
      rest.then(() => this.follow(maps, work)); return this;
    }
    const film = sorts(files(small.dir, small.packs)); this.all = sum(film) + (this.two ? START * EACH : 0);
    await Promise.all([paths, letters, work(film, this.small), ...(this.two ? Array.from({ length: START }, (_, k) => this.fetchFull(Math.min(this.at + k, this.n - 1)).then(() => { this.got += EACH; })) : [])]);
    this.line = this.net / (performance.now() - t) * 1000; this.follow(maps, work); return this;
  }
  // does the line bring the large video? The first two megabytes of it tell
  async quick(pack) { if (await (await store)?.match(pack.url)) return true; const stop = new AbortController(); try { const r = await fetch(pack.url, { cache: 'force-cache', signal: stop.signal }), reader = r.body.getReader(); let have = 0, t = 0; for (;;) { const { done, value } = await reader.read(); if (done) return true; if (!t) { t = performance.now(); continue; } have += value.length; const s = (performance.now() - t) / 1000; if (have > 2e6 || s > 2.5) { stop.abort(); return have / Math.max(s, 0.001) > 2.6e6; } } } catch { return true; } }
  // the video does not play here after all: the single pictures take its place
  untape(film, work) { this.tape = null; this.parts = []; work(film, this.small); this.wake(); }
  async follow(maps, work) {
    await work(maps, this.maps); const asked = new Set(), REACH = this.net > 5e6 && this.line < 8e5 ? 12 : 150;      // measured: what browsers say about a line is often wrong, and on a slow one only the sharp pictures close by are fetched
    const next = () => { for (let d = 0; d < REACH; d++) for (const i of [this.at + d * this.way, this.at - (d >> 2) * this.way]) if (i >= 0 && i < this.n && !asked.has(i) && !this.full[i]) return i; return -1; };
    await Promise.all(Array.from({ length: 5 }, async () => { while (!this.stopped) { const i = this.paused || !this.two ? -1 : next(); if (i < 0) { await pause(400); continue; } asked.add(i); await this.fetchFull(i); if (!this.full[i]) asked.delete(i); } }));
  }
  async fetchFull(i) {
    for (let t = 0; t < 4 && !this.full[i] && !this.stopped; t++) { try { const r = await fetch(`${this.base}${this.kind === 'tall' ? 'p' : 'w'}/f${String(i).padStart(3, '0')}.webp${__FILM__}`, { cache: 'force-cache' }); if (!r.ok) throw 0; this.full[i] = await r.blob(); } catch { await pause(500 * (t + 1)); } }
    if (Math.abs(i - this.at) < 6) this.wake();
  }
  // one of the large files: its pictures are there one after the other, while it still arrives
  async parcel(pack, into, raw = false) {
    const { url, list, bytes } = pack;
    for (let t = 0; t < 8 && !this.stopped; t++) {
      let mine = 0; try {
        const keep = await store, had = await keep?.match(url), r = had || await fetch(url, { cache: 'force-cache' }); if (!r.ok) throw 0; const reader = r.body.getReader(), parts = []; let have = 0, k = 0;
        const take = (n) => { const out = []; while (n) { const p = parts[0]; if (p.length <= n) { out.push(p); n -= p.length; parts.shift(); } else { out.push(p.subarray(0, n)); parts[0] = p.subarray(n); n = 0; } } if (!raw) return new Blob(out, { type: 'image/webp' }); const a = new Uint8Array(out.reduce((n, p) => n + p.length, 0)); let o = 0; for (const p of out) { a.set(p, o); o += p.length; } return a; };
        for (;;) { const { done, value } = await reader.read(); if (done) break; parts.push(value); have += value.length; mine += value.length; this.got += value.length; if (!had) this.net += value.length; while (k < list.length && have >= list[k][1]) { const [i, n] = list[k++]; into[i] ||= take(n); have -= n; if (Math.abs(i - this.at) < 10) this.wake(); } }
        if (k < list.length) throw 0; pack.got = true; if (keep && !had) this.ready?.then(() => pause(3000)).then(() => keep.put(url, new Response(new Blob(list.map(([i]) => into[i]))))).catch(() => {}); return;
      } catch { this.got -= mine; await pause(Math.min(6000, 500 * 2 ** t)); }
    }
    this.got += bytes;                                                              // it did not come: the others go on without it
  }
  // before the page opens: the first pictures are unpacked and handed to the graphics card, and everything has been drawn once
  async warm() {
    const from = Math.round(this.at), want = [...Array(9).keys()].map((k) => from + k).filter((i) => i < this.n && (this.tape ? this.parts[i] : this.small[i])), t = performance.now(), fine = () => this.tape || [from, from + 1, from + 2].every((i) => !this.two || !this.full[i] || this.fine.get(i));
    while (!this.stopped && performance.now() - t < 5000 && !(want.every((i) => this.low(i)) && fine())) { this.around(from, 1); await pause(30); }
    if (!this.stopped) { await this.glass.probe(); for (const i of [from, from + 1, from + 2]) if (this.fine.get(i)) while (!this.feed(i, 450)); this.glass.prime(want.map((i) => [i, this.low(i)]).filter(([, b]) => b), this.go?.size); } this.wake();
  }
  // the picture i as the movement needs it, if it is unpacked
  low(i) { return this.tape ? (this.glass.onTape(i) ? FILM : null) : this.open.get(i); }
  // unpack what lies round the place p, the nearest first, and put away what is far
  around(p, v) {
    const now = performance.now(), dt = now - this.last[1]; if (dt > 0) { const far = Math.abs(p - this.last[0]), s = far / dt * 1000; this.speed = dt > 250 || far > 40 ? 0 : this.speed + (s - this.speed) * Math.min(1, dt / 90); this.last = [p, now]; }
    const way = this.way = v >= 0 ? 1 : -1, at = this.at = clamp(Math.floor(p), 0, this.n - 1), AHEAD = this.kind === 'tall' ? 18 : 26, BACK = 8, inside = (i) => i >= 0 && i < this.n;
    // in quick movement it starts with those that will still be ahead when they are ready, and leaves some out if the machine cannot do them all
    const every = clamp(Math.ceil(this.speed * this.lag / (HANDS * 800)), 1, 5), lead = this.speed < 6 ? 0 : clamp(Math.round(this.speed * this.lag / 1000), 0, AHEAD - 10);
    const fetchTo = (map, k, i, blob, room) => { if (map.has(i) || !blob || this.busy[k] >= room) return; map.set(i, null); this.busy[k]++; const t = performance.now(); unpack(blob).then((b) => { if (this.stopped || !map.has(i)) return b.close(); const ms = performance.now() - t; if (k === 1) this.cost += (ms - this.cost) * 0.15; else if (!k) this.lag += (ms - this.lag) * 0.1; map.set(i, b); }, () => map.delete(i)).finally(() => { this.busy[k]--; this.wake(); }); };
    if (this.tape) this.tape.aim(p, way, this.speed); else {
    if (!lead) for (const i of [at, at + 1]) if (inside(i)) fetchTo(this.open, 0, i, this.small[i], HANDS);
    for (let k = 0; k <= AHEAD; k++) { const d = k + lead <= AHEAD ? k + lead : AHEAD - k; for (const i of [at + (way > 0 ? d : 1 - d), ...(!lead && d && d <= BACK ? [at - (way > 0 ? d : -1 - d)] : [])]) if (inside(i) && (every === 1 || i % every === 0)) fetchTo(this.open, 0, i, this.small[i], HANDS); } }
    if (this.two) {
      // at rest the picture on the screen gets sharp, and those round it; in slow movement only those that are not seen yet
      const r = Math.round(p), calm = this.speed < 3, slow = this.speed < 12 && this.cost * this.speed < 1500, F = calm ? [r, at, at + 1, r + way, r + 2 * way, r - way, r + 3 * way] : slow ? [2, 3, 4, 5].map((d) => (way > 0 ? at + d : at + 1 - d)) : [];
      for (const i of F) if (inside(i)) { if (!this.fine.has(i) && this.glass.ready(i)) this.fine.set(i, DONE); fetchTo(this.fine, 1, i, this.full[i], 3); }
      this.next = F.find((i) => this.fine.get(i) && !this.glass.ready(i)) ?? -1;
    } else this.next = -1;
    for (let d = -1; d < 6; d++) { const i = at + d * way; if (this.maps[i]) fetchTo(this.near, 2, i, this.maps[i], 3); }
    for (const [map, a, b] of [[this.open, AHEAD + 4, BACK + 6], [this.fine, 6, 3], [this.near, 8, 4]]) for (const [i, m] of map) { const d = (i - p) * way; if (m && (d > a || d < -b)) { m.close(); map.delete(i); } }
  }
  // a sharp picture goes to the graphics card in strips, one in each frame: whole, it would hold up the movement. What is there needs no memory here any more
  feed(i, rows) { const b = this.fine.get(i), { done, gone } = this.glass.feed(i, b, rows); if (gone !== undefined && this.fine.get(gone) === DONE) this.fine.delete(gone); if (done) { b.close(); this.fine.set(i, DONE); } return done; }
  best(i, side) { for (let j = i; j >= 0 && j < this.n; j += side) if (this.low(j)) return j; return -1; }
  // the sharp one where there is one, but no change of a picture that is on the screen while it moves
  pic(i) { const s = this.low(i), f = this.fine.get(i) === DONE && this.glass.ready(i) ? DONE : null; return f && !(s && this.speed >= 3 && this.seen.get(i) === 0) ? f : s || f; }
  // what part of the picture is on the screen, as shares of the picture; lean: how far the pointer moves it, from -1 to 1
  cut([lx, ly]) { const [w, h] = this.size, W = this.canvas.width, H = this.canvas.height, s = Math.max(W / w, H / h) * 1.012, cw = W / (w * s), ch = H / (h * s); return [(1 - cw) / 2 + clamp(lx * 0.006, -(1 - cw) / 2, (1 - cw) / 2), (1 - ch) / 2 + clamp(ly * 0.006, -(1 - ch) / 2, (1 - ch) / 2), cw, ch]; }
  // p: the place among the pictures; title: how much of it is seen. Says whether there was anything to draw
  draw(p, v, lean, title) {
    this.around(p, v); const i = Math.min(Math.floor(p), this.n - 2), f = clamp(p - i), A = this.pic(i), B = this.pic(i + 1), cut = this.cut(lean), way = this.way; let ok = false;
    if (A && B) { const m = this.near.get(i); this.glass.draw(i, A, i + 1, B, f, cut, title, m, m ? this.go.most[i - this.go.from] : 0, this.go?.cuts); this.seen = new Map([[i, +(A === this.fine.get(i))], [i + 1, +(B === this.fine.get(i + 1))]]); ok = true; } else { const near = f < 0.5 ? this.best(i, -1) : this.best(i + 1, 1), j = near >= 0 ? near : Math.max(this.best(i, -1), this.best(i + 1, 1)); if (j >= 0) { const b = this.pic(j); this.glass.draw(j, b, j, b, 0, cut, title); this.seen = new Map([[j, +(b === this.fine.get(j))]]); ok = true; } }
    const first = way > 0 ? i + 2 : i - 1; if (ok) this.glass.ahead([first, first + way].map((j) => [j, this.pic(j)]), [i + way, i + 2 * way].map((j) => [j, this.near.get(j)]));
    const rests = this.speed < 1; if (this.next >= 0 && (rests || !this.glass.fresh)) this.feed(this.next, Math.ceil(this.size[1] / (rests ? 4 : 7))); this.feeding = this.next >= 0 || this.speed >= 1; return ok;      // it goes on drawing until the speed is down too: what is unpacked next depends on it
  }
  stop() { this.stopped = true; for (const m of [this.open, this.fine, this.near]) for (const b of m.values()) b?.close(); this.tape?.stop(); this.tape = null; this.parts = []; this.open = new Map(); this.fine = new Map(); this.near = new Map(); this.glass.lose(); }
}

export function glass(c) {
  const g = c.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!g) throw new Error('no WebGL 2');
  const VS = `#version 300 es
  out vec2 q; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); q=vec2(p.x,1.-p.y); gl_Position=vec4(p*2.-1.,0.,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 q; out vec4 o; uniform sampler2D a,b,m,w; uniform highp sampler2DArray ky; uniform vec2 kl; uniform vec4 cut,box; uniform vec2 tile,cells,size; uniform float f,most,title,far,cuts; uniform highp sampler2D go;
  // a picture, and where in it the sky is, which the letters stand in
  vec4 A(vec2 p){ return vec4(texture(a,p).rgb,title>0.&&kl.x>=0.?texture(ky,vec3(p,kl.x)).r:0.); }
  vec4 B(vec2 p){ return vec4(texture(b,p).rgb,title>0.&&kl.y>=0.?texture(ky,vec3(p,kl.y)).r:0.); }
  float part(vec2 p,vec2 k){ vec2 c=clamp(p*size,vec2(.5),size-.5); float v=(texture(m,(tile+k*size+c)/cells).r*255.-128.)/127.; return v*abs(v)*most; }
  // a cell of the map: how far across and down, and where it is seen (0: only in a, .5: in both, 1: only in b)
  vec3 cell(ivec2 c){ uvec3 k=uvec3(texelFetch(go,c,0).rgb*255.+.5); vec2 v=(vec2(k.rg+256u*uvec2(k.b&7u,(k.b>>3)&7u))-1024.)/1023.; return vec3(v*far,float(k.b>>6)*.5); }
  // of the four cells round a point only those count that move like most of it: so the edges of things stay edges. e: how the others move, when there are two things here; s: how much of the point is the first
  vec3 pick(vec2 p,int n,ivec2 z,bool both,out vec3 e,out float s){ vec2 q=clamp(p*vec2(z)-.5,vec2(0.),vec2(z)-1.001); ivec2 i=ivec2(q); vec2 r=q-vec2(i); i.y+=n*z.y; vec3 c[4]; c[0]=cell(i); c[1]=cell(i+ivec2(1,0)); c[2]=cell(i+ivec2(0,1)); c[3]=cell(i+ivec2(1,1)); vec4 w=vec4((1.-r.x)*(1.-r.y),r.x*(1.-r.y),(1.-r.x)*r.y,r.x*r.y);
    float best=-1.,next=0.; vec3 o=c[0],h=c[0]; for(int k=0;k<4;k++){ float g=0.; vec3 v=vec3(0.); for(int j=0;j<4;j++) if(abs(c[j].x-c[k].x)+abs(c[j].y-c[k].y)<.008){ g+=w[j]; v+=w[j]*c[j]; } if(g>best+1e-5){ best=g; o=v/max(g,1e-5); h=c[k]; } } e=o; s=1.; if(!both||best>.999) return o;
    for(int k=0;k<4;k++) if(abs(c[k].x-h.x)+abs(c[k].y-h.y)>=.008){ float g=0.; vec3 v=vec3(0.); for(int j=0;j<4;j++) if(abs(c[j].x-c[k].x)+abs(c[j].y-c[k].y)<.008&&abs(c[j].x-h.x)+abs(c[j].y-h.y)>=.008){ g+=w[j]; v+=w[j]*c[j]; } if(g>next){ next=g; e=v/g; } } s=best/(best+next); return o; }
  // a picture counts less towards its rim, where it is a little darker: no seam where the other one goes on alone
  float rim(vec2 q){ q=min(q,1.-q); return clamp(min(q.x,q.y)*14.,.001,1.); }
  // the colour of a point that moves like d, out of both pictures
  vec4 both(vec2 p,vec3 d){ float w=d.z<.5?f*2.*d.z:f+(1.-f)*(2.*d.z-1.); w*=smoothstep(0.,.1,f); w=1.-(1.-w)*(1.-smoothstep(.9,1.,f)); vec2 x=p-f*d.xy,y=p+(1.-f)*d.xy;
    w=w*rim(y)/((1.-w)*rim(x)+w*rim(y)); return mix(A(x),B(y),w); }
  vec4 moved(vec2 p){ ivec2 z=textureSize(go,0); int parts=int(cuts); z.y/=parts; int n=min(parts-1,int(f*cuts)); float t=(float(n)*2.+1.)/(cuts*2.); vec2 q=p; vec3 d,e; float s; for(int k=0;k<2;k++){ d=pick(q,n,z,false,e,s); q=p-(f-t)*d.xy; } d=pick(q,n,z,true,e,s);
    vec4 o=both(p,d); if(s<1.) o=mix(both(p,e),o,s); return o; }
  float grain(vec2 p){ vec3 h=fract(vec3(p.xyx)*.1031); h+=dot(h,h.yzx+33.33); return fract((h.x+h.y)*h.z); }
  void main(){ vec2 p=cut.xy+q*cut.zw; vec4 c; if(far>0.&&f>0.) c=moved(p); else if(f<=0.||most<=0.) c=mix(A(p),B(p),step(.5,f)); else {
      vec2 u=vec2(part(p,vec2(0.,0.)),part(p,vec2(1.,0.))), v=vec2(part(p,vec2(0.,1.)),part(p,vec2(1.,1.)));
      c=mix(A(p-(1.-f)*f*u+f*f*v),B(p+(1.-f)*(1.-f)*u-f*(1.-f)*v),f); }
    if(title>0.){ vec2 t=(q-box.xy)/box.zw; float k=(t.y-.5)*.62; c.rgb*=1.-vec3(.17,.21,.19)*exp(-k*k*4.)*smoothstep(1.2,.82,t.x)*smoothstep(-.2,.18,t.x)*smoothstep(.10,.94,c.a)*title;                 // the sky a little deeper behind the words
      if(t.x>0.&&t.x<1.&&t.y>0.&&t.y<1.){ float sky=smoothstep(.10,.94,c.a); c.rgb=mix(c.rgb,vec3(.992,.965,.918),texture(w,t).r*sky*title); } }
    float n=grain(gl_FragCoord.xy)+grain(gl_FragCoord.xy+91.7)-1.; o=vec4(c.rgb+n*.018*(1.-.6*dot(c.rgb,vec3(.3,.6,.1))),1.); }`;         // a little grain, as on film
  const make = (t, s) => { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); return h; };
  const P = g.createProgram(); g.attachShader(P, make(g.VERTEX_SHADER, VS)); g.attachShader(P, make(g.FRAGMENT_SHADER, FS)); g.linkProgram(P); g.useProgram(P); g.bindVertexArray(g.createVertexArray()); const u = Object.fromEntries(['a', 'b', 'm', 'w', 'cut', 'box', 'tile', 'cells', 'size', 'f', 'most', 'title', 'go', 'far', 'cuts', 'ky', 'kl'].map((n) => [n, g.getUniformLocation(P, n)]));
  ['a', 'b', 'm', 'w', 'go', 'ky'].forEach((n, k) => g.uniform1i(u[n], k));
  const sheet = () => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); return t; };
  g.activeTexture(g.TEXTURE0); const pools = [], map = sheet(), words = sheet(); let way = null, clock = 0, fresh = false, box = null, air = null, film = null;
  g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL, g.NONE);
  // Places for pictures on the card, made once for each size and then only filled again: making them anew for every picture is what a card stumbles over.
  const held = (w, h, unit, n) => { let p = pools.find((x) => x.w === w && x.h === h && x.unit === unit); if (!p) { g.activeTexture(g.TEXTURE0 + unit); p = { w, h, unit, L: Array.from({ length: n }, () => ({ t: sheet(), i: -1, used: 0 })) }; for (const s of p.L) { g.bindTexture(g.TEXTURE_2D, s.t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, w, h); } pools.push(p); } return p.L; };
  const fill = (L, i, b, unit) => { g.activeTexture(g.TEXTURE0 + unit); let s = L.find((x) => x.i === i); if (s) g.bindTexture(g.TEXTURE_2D, s.t); else { s = L.reduce((x, y) => (y.used < x.used ? y : x)); s.i = i; fresh = true; g.bindTexture(g.TEXTURE_2D, s.t); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, g.RGBA, g.UNSIGNED_BYTE, b); }      // RGBA: as RGB the picture is converted first, three times slower on a Mac
    s.used = ++clock; return s.t; };
  const sharp = [], slot = (i) => sharp.find((x) => x.i === i), PLACES = 6; let strips = true;
  const tex = (i, b) => { if (b === FILM) return (film.L.find((s) => s.i === i) || film.L[0]).t; if (b === DONE) { const s = slot(i); s.used = ++clock; return s.t; } return fill(held(b.width, b.height, 0, 7), i, b, 0); }, path = (i, b) => fill(held(b.width, b.height, 4, 4), i, b, 4), has = (i, b, unit) => pools.some((p) => p.unit === unit && p.w === b.width && p.h === b.height && p.L.some((s) => s.i === i));
  return {
    // the places for the pictures of the video, and putting one there: in the place of the one that is furthest from where the film is
    tape(w, h, n) { g.activeTexture(g.TEXTURE0); film = { w, h, L: Array.from({ length: n }, () => { const t = sheet(); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, w, h); return { t, i: -1 }; }) }; },
    onTape(i) { return !!film && film.L.some((s) => s.i === i); },
    keep(i, f, at, dir) { const far = (s) => { if (s.i < 0) return 1e6; const d = (s.i - at) * dir; return d >= 0 ? d : -d * 2.2 + 1; }; let s = film.L[0]; for (const x of film.L) if (far(x) > far(s)) s = x; s.i = i; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, s.t); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, g.RGBA, g.UNSIGNED_BYTE, f); },
    // where the sky is in the first pictures
    sky(i, b, meta) { g.activeTexture(g.TEXTURE5); if (!air) { air = { t: g.createTexture(), n: meta.list.length, on: new Set() }; g.bindTexture(g.TEXTURE_2D_ARRAY, air.t); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D_ARRAY, k, v); g.texStorage3D(g.TEXTURE_2D_ARRAY, 1, g.R8, b.width, b.height, air.n); } g.bindTexture(g.TEXTURE_2D_ARRAY, air.t); g.texSubImage3D(g.TEXTURE_2D_ARRAY, 0, 0, 0, i, b.width, b.height, 1, g.RED, g.UNSIGNED_BYTE, b); air.on.add(i); },
    flow(b, meta) { g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, map); g.texImage2D(g.TEXTURE_2D, 0, g.RGB8, g.RGB, g.UNSIGNED_BYTE, b); way = { ...meta, w: b.width, h: b.height }; b.close(); },
    // the title as a picture, and where it stands: left, top, width, height as shares of the screen
    words(pic, at) { box = at; if (!pic) return; g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_2D, words); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, pic); g.uniform4fv(u.box, at); },
    lose() { g.getExtension('WEBGL_lose_context')?.loseContext(); },
    get fresh() { return fresh; }, ready(i) { const s = slot(i); return !!s && s.rows === s.h; },
    // some more rows of a sharp picture; says when all are there, and which picture had to go for it
    feed(i, b, rows) {
      let s = slot(i), gone; g.activeTexture(g.TEXTURE0); if (!s) { if (!sharp.length) for (let k = 0; k < PLACES; k++) { const t = sheet(); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, b.width, b.height); sharp.push({ t, i: -1, used: 0, h: b.height, rows: 0 }); } s = sharp.reduce((x, y) => (y.used < x.used ? y : x)); gone = s.i; s.i = i; s.rows = 0; }
      const n = strips ? Math.min(rows, s.h - s.rows) : s.h; if (n > 0) { g.bindTexture(g.TEXTURE_2D, s.t); g.pixelStorei(g.UNPACK_SKIP_ROWS, s.rows); g.texSubImage2D(g.TEXTURE_2D, 0, 0, s.rows, b.width, n, g.RGBA, g.UNSIGNED_BYTE, b); g.pixelStorei(g.UNPACK_SKIP_ROWS, 0); s.rows += n; } s.used = ++clock; return { done: s.rows === s.h, gone };
    },
    // does this browser take strips of a picture? If not, they go whole
    async probe() { try { const d = new ImageData(1, 2); d.data.set([255, 0, 0, 255, 0, 0, 255, 255]); const b = await createImageBitmap(d, HOW), t = g.createTexture(), f = g.createFramebuffer(), q = new Uint8Array(4); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, 1, 1); g.pixelStorei(g.UNPACK_SKIP_ROWS, 1); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, b); g.pixelStorei(g.UNPACK_SKIP_ROWS, 0); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, q); g.bindFramebuffer(g.FRAMEBUFFER, null); g.deleteFramebuffer(f); g.deleteTexture(t); strips = q[2] > 200 && q[0] < 50 && !g.getError(); } catch { strips = false; } return strips; },
    // hands the card one picture or map of those that come next, in a frame that had nothing new to load
    ahead(P, M) { for (const [L, unit, put] of [[P, 0, tex], [M, 4, path]]) for (const [i, b] of L) if (!fresh && b && b !== DONE && b !== FILM && !has(i, b, unit)) put(i, b); },
    // everything once before the page opens: all places made and filled, both ways of drawing used
    prime(S, map) { const one = S.filter(([, b]) => b !== FILM).slice(0, 7); one.forEach(([, b], k) => tex(-2 - k, b)); const [p, q] = S, c = [0, 0, 1, 1], go = (...x) => this.draw(p[0], p[1], q[0], q[1], 0.5, c, 1, ...x); if (q) { go(); if (map) { const L = held(...map, 4, 4); g.activeTexture(g.TEXTURE4); g.bindTexture(g.TEXTURE_2D, L[0].t); go(null, 0.01); } } for (const x of pools) for (const s of x.L) { s.i = -1; s.used = 0; } },
    draw(i, A, j, B, f, cut, title, move, far = 0, cuts = 3) {
      fresh = false; if (far && f > 0 && move) path(i, move); g.uniform1f(u.far, far); g.uniform1f(u.cuts, cuts); const a = tex(i, A), b = tex(j, B); g.viewport(0, 0, c.width, c.height); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, a); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, b); g.uniform4fv(u.cut, cut); g.uniform1f(u.f, f); g.uniform1f(u.title, box ? title : 0); if (air) g.uniform2f(u.kl, air.on.has(i) ? i : -1, air.on.has(j) ? j : -1); else g.uniform2f(u.kl, -1, -1);
      if (way && i !== j) { const [w, h] = way.tile; g.uniform2f(u.size, w, h); g.uniform2f(u.cells, way.w, way.h); g.uniform2f(u.tile, i % way.columns * w * 2, Math.floor(i / way.columns) * h * 2); g.uniform1f(u.most, way.most[i]); } else g.uniform1f(u.most, 0);
      g.drawArrays(g.TRIANGLES, 0, 3);
    },
  };
}
