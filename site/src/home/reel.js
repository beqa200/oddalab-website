// The film: single pictures (public/film, made by blender/src/film_pack.py) that the scroll plays. They are fetched, first a
// few along the whole way, then those ahead of the visitor; only the ones near the screen are kept unpacked.
// On large screens every picture comes twice: small first, so that no line is too slow for the movement, then large, which
// takes its place as soon as it is there; the large ones are fetched only some way ahead, not for a visitor who never gets there. A machine that cannot unpack the large ones in time gets the small ones while it moves.
// Between two pictures both are bent along the way every point goes (flow-*.webp) until they lie on each other, so there is
// no double image however slowly one scrolls. While the room is made every board goes its own way; there a map worked out from the
// scene itself (m/, n/: blender/src/motion.py) says where what is seen comes from, and in which of the two pictures. The big title stands in the sky behind the towers: the first pictures carry in
// their alpha channel where the sky is (see SKY).
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const able = () => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } };

export class Reel {
  constructor(canvas, base, data, kind, wake) {
    this.canvas = canvas; this.base = base; this.kind = kind; this.data = data; this.n = data.frames; this.marks = data.marks; this.wake = wake; this.size = data.size;
    this.go = data.moves; this.maps = []; this.near = new Map(); this.blobs = []; this.small = []; this.open = new Map(); this.rough = new Set(); this.busy = 0; this.at = 0; this.way = 1; this.paused = false; this.stopped = false; this.glass = glass(canvas); this.set = '';
    this.speed = 0; this.cost = 40; this.last = [0, 0];                                  // pictures a second; how long a large one takes to unpack, in ms
    fetch(`${base}flow-${kind}.webp${__VERSION__}`).then((r) => r.blob()).then((b) => createImageBitmap(b, { colorSpaceConversion: 'none' })).then((b) => { this.glass.flow(b, data.flow); wake(); }).catch(() => {});
  }
  // w: large, s: small, also for small windows on simple screens and for slow lines, p: upright
  choose(px, slow) { const set = this.kind === 'tall' ? 'p' : slow || px < 1620 ? 's' : 'w'; if (set !== this.set) { this.set = set; this.blobs = []; this.small = []; for (const b of this.open.values()) b?.close(); this.open = new Map(); this.rough = new Set(); this.glass.clear(); this.load(); } }
  async load() {
    const set = this.set, n = this.n, full = this.blobs, small = this.small, two = set === 'w', go = this.go, asked = [new Set(), new Set(), new Set()], first = [0, 1, 2, 3], few = []; for (let i = 0; i < n; i += 8) few.push(i); few.push(n - 1);
    // the nearest picture not yet asked for, looking further ahead of the visitor than back
    const near = (k, reach) => { for (let d = 0; d < reach; d++) for (const i of [this.at + d * this.way, this.at - (d >> 2) * this.way]) if (i >= 0 && i < n && !asked[k].has(i) && !(k === 0 && full[i])) return [i, k]; return null; };
    const move = (reach) => { if (go) for (let d = 0; d < reach; d++) for (const i of [this.at + d * this.way, this.at - (d >> 2) * this.way]) if (go.most[i - go.from] !== undefined && !asked[2].has(i)) return [i, 2]; return null; };
    const list = (l, k) => { while (l.length) { const i = l.shift(); if (!asked[k].has(i)) return [i, k]; } return null; }, rest = (k) => { for (let i = 0; i < n; i++) if (!asked[k].has(i) && !(k === 0 && full[i])) return [i, k]; return null; };
    const next = two ? () => list(first, 1) || list(few, 0) || near(0, 80) || move(80) || near(1, 36) || near(0, n) || move(n) || near(1, 130) : () => list(first, 1) || list(few, 1) || near(1, 60) || move(60) || near(1, n) || rest(1) || move(n);
    const work = async () => {
      while (this.set === set && !this.stopped) {
        const job = this.paused ? null : next(); if (!job) { if (asked[1].size === n && !this.paused) return; await new Promise((r) => setTimeout(r, 300)); continue; } const [i, k] = job, into = [small, full, this.maps][k], file = `${this.base}${k === 2 ? (this.kind === 'tall' ? 'n' : 'm') : k ? set : 's'}/f${String(i).padStart(3, '0')}.webp${__VERSION__}`; asked[k].add(i);
        for (let t = 0; t < 4 && !into[i]; t++) { try { const r = await fetch(file); if (r.ok) into[i] = await r.blob(); else throw 0; } catch { await new Promise((r) => setTimeout(r, 400 * (t + 1))); } if (this.set !== set) return; }
        if (Math.abs(i - this.at) < 10 || i < 4) this.wake();
      }
    };
    await Promise.all(Array.from({ length: 8 }, work));
  }
  // unpack what lies round the place p, the nearest first, and put away what is far
  around(p, v) {
    const now = performance.now(), dt = now - this.last[1]; if (dt > 0) { const s = dt > 250 ? 0 : Math.abs(p - this.last[0]) / dt * 1000; this.speed += (s - this.speed) * Math.min(1, dt / 120); this.last = [p, now]; }
    const near = 3, far = this.set === 'w' ? 9 : 12, mine = this.open, rough = this.rough, way = this.way = v >= 0 ? 1 : -1, want = [], late = this.cost * this.speed > far * 600; this.at = Math.floor(p);
    const has = (i) => this.blobs[i] || this.small[i], stale = (i, d) => rough.has(i) && mine.get(i) && this.blobs[i] && !late && d <= 2;
    for (let d = 0; d <= far; d++) for (const i of [Math.floor(p) + d * way, Math.floor(p) - d * way]) if (i >= 0 && i < this.n && (d <= near || (i - p) * way > 0) && has(i) && (!mine.has(i) || stale(i, d)) && !want.includes(i)) want.push(i);
    for (const i of want) {
      if (this.busy >= 6) break; this.busy++; const old = mine.get(i), full = this.blobs[i] && !(late && this.small[i] && !old), t = performance.now(); if (old) rough.delete(i); else mine.set(i, null);
      createImageBitmap(full ? this.blobs[i] : this.small[i], { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then((b) => {
        if (mine !== this.open || (old && mine.get(i) !== old)) return b.close(); if (full) this.cost += (performance.now() - t - this.cost) * 0.1; else rough.add(i);
        mine.set(i, b); if (old) { old.close(); this.glass.forget(i); }
      }, () => { if (!old) mine.delete(i); }).finally(() => { this.busy--; this.wake(); });
    }
    const at = this.at, near2 = this.near; for (const i of [at, at + way, at + 2 * way, at - way]) if (this.maps[i] && !near2.has(i)) { near2.set(i, null); createImageBitmap(this.maps[i], { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then((b) => { near2.set(i, b); this.wake(); }, () => near2.delete(i)); }
    for (const [i, b] of near2) if (b && Math.abs(i - p) > 6) { b.close(); near2.delete(i); }
    for (const [i, b] of mine) if (b && Math.abs(i - p) > far + 2) { b.close(); mine.delete(i); rough.delete(i); }
  }
  best(i, side) { for (let j = i; j >= 0 && j < this.n; j += side) if (this.open.get(j)) return j; return -1; }
  // what part of the picture is on the screen, as shares of the picture; lean: how far the pointer moves it, from -1 to 1
  cut([lx, ly]) { const [w, h] = this.size, W = this.canvas.width, H = this.canvas.height, s = Math.max(W / w, H / h) * 1.012, cw = W / (w * s), ch = H / (h * s); return [(1 - cw) / 2 + clamp(lx * 0.006, -(1 - cw) / 2, (1 - cw) / 2), (1 - ch) / 2 + clamp(ly * 0.006, -(1 - ch) / 2, (1 - ch) / 2), cw, ch]; }
  // p: the place among the pictures; title: how much of it is seen. Says whether there was anything to draw
  draw(p, v, lean, title) {
    this.around(p, v); const i = Math.min(Math.floor(p), this.n - 2), f = clamp(p - i), A = this.open.get(i), B = this.open.get(i + 1), cut = this.cut(lean); let ok = false;
    if (A && B) { this.glass.draw(i, A, i + 1, B, f, cut, title, this.near.get(i), this.near.get(i) ? this.go.most[i - this.go.from] : 0); ok = true; } else { const near = f < 0.5 ? this.best(i, -1) : this.best(i + 1, 1), j = near >= 0 ? near : Math.max(this.best(i, -1), this.best(i + 1, 1)); if (j >= 0) { this.glass.draw(j, this.open.get(j), j, this.open.get(j), 0, cut, title); ok = true; } }
    const next = v >= 0 ? i + 2 : i - 1; if (ok) this.glass.ahead(next, this.open.get(next)); return ok;
  }
  stop() { this.stopped = true; for (const b of this.open.values()) b?.close(); this.open = new Map(); this.glass.lose(); }
}

export function glass(c) {
  const g = c.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!g) throw new Error('no WebGL 2');
  const VS = `#version 300 es
  out vec2 q; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); q=vec2(p.x,1.-p.y); gl_Position=vec4(p*2.-1.,0.,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 q; out vec4 o; uniform sampler2D a,b,m,w; uniform vec4 cut,box; uniform vec2 tile,cells,size; uniform float f,most,title,far; uniform highp sampler2D go;
  float part(vec2 p,vec2 k){ vec2 c=clamp(p*size,vec2(.5),size-.5); float v=(texture(m,(tile+k*size+c)/cells).r*255.-128.)/127.; return v*abs(v)*most; }
  // a cell of the map: how far across and down, and where it is seen (0: only in a, .5: in both, 1: only in b)
  vec3 cell(ivec2 c){ uvec3 k=uvec3(texelFetch(go,c,0).rgb*255.+.5); vec2 v=(vec2(k.rg+256u*uvec2(k.b&7u,(k.b>>3)&7u))-1024.)/1023.; return vec3(v*far,float(k.b>>6)*.5); }
  // of the four cells round a point only those count that move like most of it: so the edges of things stay edges
  vec3 pick(vec2 p,int n,ivec2 z){ vec2 q=clamp(p*vec2(z)-.5,vec2(0.),vec2(z)-1.001); ivec2 i=ivec2(q); vec2 r=q-vec2(i); i.y+=n*z.y; vec3 c[4]; c[0]=cell(i); c[1]=cell(i+ivec2(1,0)); c[2]=cell(i+ivec2(0,1)); c[3]=cell(i+ivec2(1,1)); vec4 w=vec4((1.-r.x)*(1.-r.y),r.x*(1.-r.y),(1.-r.x)*r.y,r.x*r.y);
    float best=-1.; vec3 o=c[0]; for(int k=0;k<4;k++){ float g=0.; vec3 s=vec3(0.); for(int j=0;j<4;j++) if(abs(c[j].x-c[k].x)+abs(c[j].y-c[k].y)<.008){ g+=w[j]; s+=w[j]*c[j]; } if(g>best+1e-5){ best=g; o=s/max(g,1e-5); } } return o; }
  vec4 moved(vec2 p){ ivec2 z=textureSize(go,0); z.y/=3; int n=min(2,int(f*3.)); float t=(float(n)*2.+1.)/6.; vec2 q=p; vec3 d; for(int k=0;k<2;k++){ d=pick(q,n,z); q=p-(f-t)*d.xy; } d=pick(q,n,z);
    float w=d.z<.5?f*2.*d.z:f+(1.-f)*(2.*d.z-1.); w*=smoothstep(0.,.1,f); w=1.-(1.-w)*(1.-smoothstep(.9,1.,f)); return mix(texture(a,p-f*d.xy),texture(b,p+(1.-f)*d.xy),w); }
  float grain(vec2 p){ vec3 h=fract(vec3(p.xyx)*.1031); h+=dot(h,h.yzx+33.33); return fract((h.x+h.y)*h.z); }
  void main(){ vec2 p=cut.xy+q*cut.zw; vec4 c; if(far>0.&&f>0.) c=moved(p); else if(f<=0.||most<=0.) c=mix(texture(a,p),texture(b,p),step(.5,f)); else {
      vec2 u=vec2(part(p,vec2(0.,0.)),part(p,vec2(1.,0.))), v=vec2(part(p,vec2(0.,1.)),part(p,vec2(1.,1.)));
      c=mix(texture(a,p-(1.-f)*f*u+f*f*v),texture(b,p+(1.-f)*(1.-f)*u-f*(1.-f)*v),f); }
    if(title>0.){ vec2 t=(q-box.xy)/box.zw; float k=(t.y-.5)*.62; c.rgb*=1.-vec3(.17,.21,.19)*exp(-k*k*4.)*smoothstep(1.2,.82,t.x)*smoothstep(-.2,.18,t.x)*smoothstep(.55,.97,c.a)*title;                 // the sky a little deeper behind the words
      if(t.x>0.&&t.x<1.&&t.y>0.&&t.y<1.){ float sky=smoothstep(.55,.97,c.a); c.rgb=mix(c.rgb,vec3(.992,.965,.918),texture(w,t).r*sky*title); } }
    float n=grain(gl_FragCoord.xy)+grain(gl_FragCoord.xy+91.7)-1.; o=vec4(c.rgb+n*.018*(1.-.6*dot(c.rgb,vec3(.3,.6,.1))),1.); }`;         // a little grain, as on film
  const make = (t, s) => { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); return h; };
  const P = g.createProgram(); g.attachShader(P, make(g.VERTEX_SHADER, VS)); g.attachShader(P, make(g.FRAGMENT_SHADER, FS)); g.linkProgram(P); g.useProgram(P); g.bindVertexArray(g.createVertexArray()); const u = Object.fromEntries(['a', 'b', 'm', 'w', 'cut', 'box', 'tile', 'cells', 'size', 'f', 'most', 'title', 'go', 'far'].map((n) => [n, g.getUniformLocation(P, n)]));
  ['a', 'b', 'm', 'w', 'go'].forEach((n, k) => g.uniform1i(u[n], k));
  const sheet = () => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); return t; };
  g.activeTexture(g.TEXTURE0); const pool = Array.from({ length: 6 }, () => ({ t: sheet(), i: -1, used: 0 })), map = sheet(), words = sheet(), paths = Array.from({ length: 3 }, () => ({ t: sheet(), i: -1, used: 0 })); let way = null, clock = 0, fresh = false, box = null;
  g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL, g.NONE);
  const tex = (i, bitmap) => { let s = pool.find((x) => x.i === i); if (!s) { s = pool.reduce((x, y) => (y.used < x.used ? y : x)); s.i = i; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, s.t); fresh = true; g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, bitmap); }   // RGBA: as RGB the picture is converted first, three times slower on a Mac
    s.used = ++clock; return s.t; };
  const path = (i, bitmap) => { let s = paths.find((x) => x.i === i); g.activeTexture(g.TEXTURE4); if (s) g.bindTexture(g.TEXTURE_2D, s.t); else { s = paths.reduce((x, y) => (y.used < x.used ? y : x)); s.i = i; g.bindTexture(g.TEXTURE_2D, s.t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, bitmap); } s.used = ++clock; };
  return {
    flow(b, meta) { g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, map); g.texImage2D(g.TEXTURE_2D, 0, g.RGB8, g.RGB, g.UNSIGNED_BYTE, b); way = { ...meta, w: b.width, h: b.height }; b.close(); },
    // the title as a picture, and where it stands: left, top, width, height as shares of the screen
    words(pic, at) { box = at; if (!pic) return; g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_2D, words); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, pic); g.uniform4fv(u.box, at); },
    clear() { for (const s of pool) { s.i = -1; s.used = 0; } }, forget(i) { for (const s of pool) if (s.i === i) { s.i = -1; s.used = 0; } },
    lose() { g.getExtension('WEBGL_lose_context')?.loseContext(); },
    ahead(i, bitmap) { if (!fresh && bitmap) tex(i, bitmap); },                           // hands the card the picture that comes next, in a frame that had nothing new to load
    draw(i, A, j, B, f, cut, title, move, far = 0) {
      fresh = false; if (far && f > 0) path(i, move); g.uniform1f(u.far, far); const a = tex(i, A), b = tex(j, B); g.viewport(0, 0, c.width, c.height); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, a); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, b); g.uniform4fv(u.cut, cut); g.uniform1f(u.f, f); g.uniform1f(u.title, box ? title : 0);
      if (way && i !== j) { const [w, h] = way.tile; g.uniform2f(u.size, w, h); g.uniform2f(u.cells, way.w, way.h); g.uniform2f(u.tile, i % way.columns * w * 2, Math.floor(i / way.columns) * h * 2); g.uniform1f(u.most, way.most[i]); } else g.uniform1f(u.most, 0);
      g.drawArrays(g.TRIANGLES, 0, 3);
    },
  };
}
