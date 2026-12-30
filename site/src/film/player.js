// The film: one walk from the pond to the terrace, path-traced beforehand and stored as keyframes. Each keyframe
// has its picture, a small depth map and the exact camera it was seen from. For any point between two keyframes the
// graphics chip works out what the camera would see there: it carries the pictures of both neighbours to the new
// viewpoint by their depth, and joins the two. So the walk is continuous at any scroll speed and on any screen, a
// frame costs next to nothing, and no 3D scene is ever loaded or lit in the browser.
// Each neighbour is laid out as a relief, one point for every texel of its depth map, and seen from the new viewpoint.
const RELIEF = `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;
uniform sampler2D d;uniform ivec2 g;uniform vec3 pt,ps;uniform mat3 rt,rs;uniform vec2 tt,ts,l;uniform float m;out vec2 u;out float near;
void main(){
  ivec2 c=ivec2(gl_VertexID%g.x,gl_VertexID/g.x);vec2 s=texelFetch(d,c,0).rg*255.;float w=max((s.x*16.+floor(s.y/16.+.5))/4095.*m,1e-4);
  u=(vec2(c)+.5)/vec2(g);u=mix(u,step(.5,u)*1.12-.06,vec2(equal(c,ivec2(0)))+vec2(equal(c,g-1)));   // the outer points sit a little past the picture's edge
  vec3 p=ps+rs*(vec3((u.x*2.-1.)*ts.x,(1.-u.y*2.)*ts.y,-1.)/w)-pt,v=p*rt;float z=max(-v.z,1e-3);near=1./z;
  gl_Position=vec4(v.xy/tt-l*v.z,-v.z-.04,-v.z);                                              // depth buffer from .02 m to infinity
}`;
const PAINT = `#version 300 es
precision highp float;precision highp sampler2D;
in vec2 u;in float near;uniform sampler2D c;uniform vec2 px;layout(location=0)out vec4 o;layout(location=1)out vec4 e;
void main(){
  vec2 a=dFdx(u),b=dFdy(u);float s=abs(a.x*b.y-a.y*b.x)*px.x*px.y;     // how much the picture is stretched here: 1 is not at all
  vec2 r=min(u,1.-u);s*=step(0.,min(r.x,r.y));                            // past its edge there is nothing to trust
  o=vec4(texture(c,u).rgb,1);float n=clamp(near/8.,0.,1.);float q=sqrt(n)*255.;
  e=vec4(floor(q)/255.,fract(q),clamp(s,0.,1.),1);
}`;
const FULL = `#version 300 es
in vec2 a;out vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0,1);}`;
const JOIN = `#version 300 es
precision highp float;precision highp sampler2D;
in vec2 q;out vec4 o;uniform sampler2D c0,c1,e0,e1,s0,s1,d0,d1;uniform float k;uniform int one;uniform mat3 rt,r0,r1;uniform vec2 tt,t0,t1,l;uniform vec3 pt,p0,p1;uniform float m0,m1;uniform vec4 fr;uniform vec2 fk;
// how much a relief is stretched is measured in blocks of four pixels: this takes the blocks out again
float even(sampler2D e,float z){ivec2 i=ivec2(gl_FragCoord.xy);return(z+texelFetch(e,i+ivec2(1,0),0).z+texelFetch(e,i-ivec2(1,0),0).z+texelFetch(e,i+ivec2(0,1),0).z+texelFetch(e,i-ivec2(0,1),0).z)*.2;}
float nr(vec4 e){float v=(e.x*255.+e.y)/255.;return v*v*8.;}
// Where neither neighbour saw what is behind an edge, the relief is only a stretched skin. There the picture is read
// the other way round: from the place that the ray would meet, into the neighbour, a few steps of guessing its depth.
// If it is the sky that shows there, that is taken as it is: it is so far away that it does not move. Past the border of a
// neighbour its picture is mirrored, and counts only where the other neighbour saw nothing either.
vec4 sky(sampler2D s,sampler2D d,mat3 r,vec2 t,vec3 ray){vec3 v=ray*r;vec2 u=v.xy/(-v.z*t)*.5+.5;u.y=1.-u.y;vec2 m=min(u,1.-u),e=textureLod(d,u,0.).rg;return min(m.x,m.y)<.002||e.r+e.g>.0005?vec4(0):vec4(textureLod(s,u,0.).rgb,1);}
vec4 find(sampler2D s,sampler2D d,mat3 r,vec2 t,vec3 p,float m,vec3 ray,float w){vec2 u,m2;
  for(int i=0;i<4;i++){vec3 v=(pt+ray/w-p)*r;if(v.z>-.05)return vec4(0);u=v.xy/(-v.z*t)*.5+.5;u.y=1.-u.y;m2=clamp(1.-abs(abs(u)-1.),.003,.997);
    vec2 e=textureLod(d,m2,0.).rg*255.;float q=(e.x*16.+floor(e.y/16.+.5))/4095.*m;if(q<1e-4)w=1e-4;else{vec3 g=p+r*(vec3((u.x*2.-1.)*t.x,(1.-u.y*2.)*t.y,-1.)/q)-pt;w=1./max(-(g*rt).z,.05);}}
  vec2 i=min(u,1.-u);return vec4(textureLod(s,m2,0.).rgb,1)*mix(.02,1.,smoothstep(-.02,.0,min(i.x,i.y)));}
void main(){
  vec4 a=texture(c0,q);vec3 col=a.rgb;
  if(one==2)col=mix(col,texture(c1,q).rgb,smoothstep(.3,.7,k));
  // The same place in two states, say bare and furnished: a front (fr: its direction and where it stands, in metres; fk: how
  // soft it is, how much it glows) runs through the room, and what it has passed is seen in the new state.
  if(one==3){vec4 b=texture(c1,q);float w=max(max(nr(texture(e0,q))*a.a,nr(texture(e1,q))*b.a),1e-4);vec3 P=pt+rt*vec3((q*2.-1.-l)*tt,-1.)/w;
    float g=fr.w-dot(fr.xyz,P)+.05*sin(P.x*5.+P.z*3.)*sin(P.y*4.-P.z*7.),h=smoothstep(-fk.x,fk.x,g);col=mix(a.rgb,b.rgb,h*b.a)+vec3(1.,.72,.42)*fk.y*exp(-g*g/(fk.x*fk.x*.35));}
  if(one==0){
    vec4 b=texture(c1,q),x=texture(e0,q),y=texture(e1,q);x.z=even(e0,x.z);y.z=even(e1,y.z);float h=smoothstep(.1,.9,k),na=nr(x),nb=nr(y);
    float ca=smoothstep(.35,.8,x.z)*a.a,cb=smoothstep(.35,.8,y.z)*b.a,n=max(max(na*step(.4,ca),nb*step(.4,cb)),1e-5); // stretched parts stand in only where nothing better is seen
    float ta=smoothstep(.88,.96,na/n),tb=smoothstep(.88,.96,nb/n);                                     // past an edge the nearer thing is there
    float wa=(1.-h+.02)*(ca*ca*mix(.01,1.,ta)+1e-5*a.a)+1e-9,wb=(h+.02)*(cb*cb*mix(.01,1.,tb)+1e-5*b.a)+1e-9;col=(a.rgb*wa+b.rgb*wb)/(wa+wb);float lost=1.-smoothstep(.0,.25,max(ca,cb));
    if(lost>0.){vec3 ray=rt*vec3((q*2.-1.-l)*tt,-1.);float w=max(a.a*b.a>0.?min(na,nb):max(na*a.a,nb*b.a),1e-4);vec4 f0=sky(s0,d0,r0,t0,ray),f1=sky(s1,d1,r1,t1,ray);
      if(f0.a+f1.a<.5){f0=find(s0,d0,r0,t0,p0,m0,ray,w);f1=find(s1,d1,r1,t1,p1,m1,ray,w);}f0*=1.-h+.01;f1*=h+.01;if(f0.a+f1.a>0.)col=mix(col,(f0.rgb+f1.rgb)/(f0.a+f1.a),lost);}
  }
  float gr=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5;o=vec4(col+gr*.012,1);
}`;
const lerp = (a, b, t) => a + (b - a) * t, AHEAD = 36;

export class Film {
  constructor(canvas, base, film, { keep = 8 } = {}) {
    Object.assign(this, { canvas, base, keys: film.keys, fmt: film.fmt, keep, n: film.keys.length, turns: film.turns || [] });
    const gl = this.gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('no webgl2');
    this.blobs = new Array(this.n); this.slots = new Map(); this.free = []; this.loading = new Map(); this.path = spline(film.path || film.keys); this.marks = film.keys.map((k) => k.u); this.setup();
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; });
    canvas.addEventListener('webglcontextrestored', () => { this.lost = false; this.slots.clear(); this.free = []; this.setup(); this.onready?.(); });
  }
  setup() {
    const gl = this.gl, make = (vs, fs, names) => {
      const sh = (t, x) => { const o = gl.createShader(t); gl.shaderSource(o, x); gl.compileShader(o); return o; }, p = gl.createProgram();
      gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('shader: ' + gl.getProgramInfoLog(p));
      const u = { p }; for (const n of names.split(' ')) u[n] = gl.getUniformLocation(p, n); return u;
    };
    this.relief = make(RELIEF, PAINT, 'd g pt ps rt rs tt ts l m c px'); this.join = make(FULL, JOIN, 'a c0 c1 e0 e1 s0 s1 d0 d1 k one rt r0 r1 tt t0 t1 l pt p0 p1 m0 m1 fr fk');
    this.vaoFull = gl.createVertexArray(); gl.bindVertexArray(this.vaoFull); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const l = gl.getAttribLocation(this.join.p, 'a'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
    this.grids = new Map(); this.targets = null; gl.useProgram(this.join.p); ['c0', 'c1', 'e0', 'e1', 's0', 's1', 'd0', 'd1'].forEach((n, i) => gl.uniform1i(this.join[n], i)); gl.useProgram(this.relief.p); gl.uniform1i(this.relief.c, 0); gl.uniform1i(this.relief.d, 1); gl.depthFunc(gl.LEQUAL);
  }
  // The relief's triangles, the same for every keyframe. They run down the picture in narrow lanes, so that the chip
  // meets every point again while it still remembers it. On a slow machine every second point is left out (coarse).
  grid(w, h) {
    const gl = this.gl, e = this.coarse ? 2 : 1, n = Math.ceil((w - 1) / e) * Math.ceil((h - 1) / e) * 6, I = new Uint32Array(n), lane = 14 * e; let k = 0;
    for (let l = 0; l < w - 1; l += lane) for (let y = 0; y < h - 1; y += e) for (let x = l; x < Math.min(l + lane, w - 1); x += e) { const r = Math.min(x + e, w - 1), b = Math.min(y + e, h - 1), p = y * w + x, q = y * w + r, s = b * w + x, t = b * w + r; I[k++] = p; I[k++] = s; I[k++] = q; I[k++] = q; I[k++] = s; I[k++] = t; }
    const g = { vao: gl.createVertexArray(), n: k }; gl.bindVertexArray(g.vao); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); this.grids.set(`${w} ${h} ${e}`, g); return g;
  }
  sizeTargets(w, h) {
    const gl = this.gl; if (this.targets) for (const t of this.targets) { t.tex.forEach((x) => gl.deleteTexture(x)); gl.deleteRenderbuffer(t.z); gl.deleteFramebuffer(t.f); }
    this.targets = [0, 1].map(() => {
      const f = gl.createFramebuffer(), z = gl.createRenderbuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.activeTexture(gl.TEXTURE8);
      const tex = [0, 1].map((i) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST]]) gl.texParameteri(gl.TEXTURE_2D, a, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0); return t; });
      gl.bindRenderbuffer(gl.RENDERBUFFER, z); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, z); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); return { f, z, tex };
    });
    this.tw = w; this.th = h;
  }
  // ---- the camera at any point u of the walk (0..1), and the two keyframes i and j it stands between ----
  at(u) {
    u = Math.min(1, Math.max(0, u)); const { y, m, D, x } = this.path, [a, b] = around(x, u), h = x[b] - x[a], t = (u - x[a]) / h, t2 = t * t, t3 = t2 * t, v = new Array(D);
    for (let d = 0; d < D; d++) v[d] = (2 * t3 - 3 * t2 + 1) * y[a * D + d] + (t3 - 2 * t2 + t) * h * m[a * D + d] + (3 * t2 - 2 * t3) * y[b * D + d] + (t3 - t2) * h * m[b * D + d];
    const K = this.marks, [i, j] = around(K, u); return { p: v.slice(0, 3), r: fromQuat(v.slice(3, 7)), t: v[7], i, j, f: Math.min(1, Math.max(0, (u - K[i]) / (K[j] - K[i]))) };
  }
  // ---- loading: every fourth keyframe of the whole walk first, then the ones between, but those only as far ahead as
  // the visitor may get in the next moments: who reads half of the page downloads half of the film. Until the first step
  // is taken (moved), only the first few and one in sixteen of the rest ----
  async fetchKey(i) {
    if (this.blobs[i]) return this.blobs[i]; if (this.loading.has(i)) return this.loading.get(i);
    const get = async (f) => { const r = await fetch(this.base + f); if (!r.ok) throw new Error(f); return r.blob(); };
    const p = Promise.all([get(`${this.keys[i].n}.${this.fmt}`), get(`${this.keys[i].n}d.webp`)]).then((b) => { this.blobs[i] = b; this.loading.delete(i); this.count = (this.count || 0) + 1; this.onload?.(i); return b; }, (e) => { this.loading.delete(i); throw e; });
    this.loading.set(i, p); return p;
  }
  async loadAll(parallel = 4) {
    const order = [], seen = new Set(); for (const s of [16, 8, 4, 2, 1]) for (let i = 0; i < this.n; i += s) if (!seen.has(i)) { seen.add(i); order.push([s, i]); }
    if (!seen.has(this.n - 1)) order.unshift([16, this.n - 1]);
    const next = () => { let b = -1, bs = Infinity; for (let j = 0; j < order.length; j++) { const [s, i] = order[j], c = Math.abs(i - (this.here || 0)); if (this.moved ? s < 4 && c > AHEAD : s < 16 && c > 10) continue; const v = (s >= 8 ? 0 : 400 / s) + c * (s >= 8 ? .5 : 1) - (c < 6 ? 500 : 0); if (v < bs) { bs = v; b = j; } } return b < 0 ? null : order.splice(b, 1)[0][1]; };
    const wait = (t) => new Promise((r) => setTimeout(r, t)), run = async () => { while (order.length && !this.over) { const i = this.paused ? null : next(); if (i == null) { await wait(200); continue; } try { await this.fetchKey(i); } catch { order.push([1, i]); await wait(1500); if (++this.fails > 12) return; } } };
    this.fails = 0; await Promise.all(Array.from({ length: parallel }, run));
  }
  stop() { this.over = true; this.blobs = []; this.gl.getExtension('WEBGL_lose_context')?.loseContext(); }
  // Throws when the browser cannot read the pictures at all.
  async test(i) { const [a] = await this.fetchKey(i); (await createImageBitmap(a)).close(); }
  // ---- textures: a handful around the visitor; at most one new one goes to the graphics chip in a frame ----
  async want(i) {
    if (i < 0 || i >= this.n || !this.blobs[i] || this.slots.has(i)) return; const s = { i, state: 'decoding', used: performance.now() }; this.slots.set(i, s);
    try { const o = { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }; [s.a, s.b] = await Promise.all([createImageBitmap(this.blobs[i][0]), createImageBitmap(this.blobs[i][1], o)]); s.state = 'decoded'; this.onready?.(); } catch { this.slots.delete(i); }
  }
  upload(s) {
    const gl = this.gl, T = s.tex = this.free.pop() || [0, 1].map((j) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, j ? gl.NEAREST : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, j ? gl.NEAREST : gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b); return t; });
    gl.activeTexture(gl.TEXTURE8); s.dw = s.b.width; s.dh = s.b.height;
    [s.a, s.b].forEach((b, j) => { gl.bindTexture(gl.TEXTURE_2D, T[j]); if (T.w === s.a.width) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); });
    T.w = s.w = s.a.width; s.a = s.b = null; s.state = 'ready';
  }
  prepare(u, dir) {
    const c = this.at(u), h = this.here = c.f < .5 ? c.i : c.j, have = (i, d) => { while (i >= 0 && i < this.n && !this.blobs[i]) i += d; return i; };
    let a = have(c.i, -1), b = have(c.j, 1); const list = [a, b]; let x = a, y = b;
    for (let k = 0; k < 2; k++) { x = have(x - 1, -1); y = have(y + 1, 1); if (dir >= 0) list.push(y, ...(k ? [] : [x])); else list.push(x, ...(k ? [] : [y])); }
    const near = list.filter((i) => i >= 0 && i < this.n); near.forEach((i) => { this.want(i); const s = this.slots.get(i); if (s) s.used = performance.now(); });
    let up = null; for (const i of near) { const s = this.slots.get(i); if (s?.state === 'decoded') { up = s; break; } } if (up) this.upload(up);
    if (this.slots.size > this.keep) for (const s of [...this.slots.values()].filter((s) => s.state === 'ready' && !near.includes(s.i)).sort((p, q) => Math.abs(q.i - h) - Math.abs(p.i - h)).slice(0, this.slots.size - this.keep)) { this.free.push(s.tex); this.slots.delete(s.i); }
    return near.some((i) => this.slots.get(i)?.state !== 'ready');                  // true: something is still on its way
  }
  // Draws the view at u, seen with the page's aspect.
  //   shift  metres right and up the eye stands beside the path
  //   zoom   below 1, a little closer than the pictures were taken, so that their edges stay out of sight
  //   lens   where the picture's middle stands on the screen, -1 to 1 both ways: the view moves over without turning,
  //          as the lens of an architectural camera does
  draw(u, { shift = [0, 0], zoom = 1, lens = [0, 0] } = {}) {
    if (this.lost) return false; const gl = this.gl, c = this.at(u), ready = [...this.slots.values()].filter((s) => s.state === 'ready').map((s) => s.i).sort((p, q) => p - q);
    if (!ready.length) return false; let a = -1, b = -1; for (const i of ready) { if (i <= c.i) a = i; else if (b < 0) b = i; } if (a < 0) { a = b; b = -1; } const one = b < 0 || a === b, K = this.keys;
    const f = one ? 0 : Math.min(1, Math.max(0, (u - K[a].u) / (K[b].u - K[a].u))), W = this.canvas.width, H = this.canvas.height, A = W / H, F = K[a].t[0] / K[a].t[1];
    // While the pictures between are still loading, the two that are there may be rooms apart: then each is shown from where it was taken, and one dissolves into the other.
    const turn = one ? null : this.turns.find((t) => K[a].u <= t.u0 + 1e-6 && K[b].u >= t.u1 - 1e-6), apart = !turn && (one ? Math.abs(c.i + c.f - a) : b - a) > 5, fit = (t) => { const x = A >= F ? t : t * A / F; return [x * zoom, x / A * zoom]; }, eye = (o) => ({ p: [0, 1, 2].map((d) => o.p[d] + o.r[d] * shift[0] + o.r[3 + d] * shift[1]), r: o.r, t: fit(typeof o.t === 'number' ? o.t : o.t[0]) }), E = [a, b].map((i) => eye(apart && i >= 0 ? K[i] : c));
    if (this.tw !== W || this.th !== H) this.sizeTargets(W, H);
    const R = this.relief, J = this.join; gl.viewport(0, 0, W, H); gl.useProgram(R.p); gl.enable(gl.DEPTH_TEST); gl.uniform2fv(R.l, lens);
    [a, b].slice(0, one ? 1 : 2).forEach((i, j) => {
      const k = K[i], s = this.slots.get(i), T = this.targets[j], v = E[j], G = this.grids.get(`${s.dw} ${s.dh} ${this.coarse ? 2 : 1}`) || this.grid(s.dw, s.dh);
      gl.bindFramebuffer(gl.FRAMEBUFFER, T.f); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.bindVertexArray(G.vao); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, s.tex[0]); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, s.tex[1]);
      gl.uniform3fv(R.pt, v.p); gl.uniformMatrix3fv(R.rt, false, v.r); gl.uniform2fv(R.tt, v.t); gl.uniform2i(R.g, s.dw, s.dh); gl.uniform3fv(R.ps, k.p); gl.uniformMatrix3fv(R.rs, false, k.r); gl.uniform2fv(R.ts, k.t); gl.uniform1f(R.m, k.m); gl.uniform2f(R.px, W * v.t[0] / k.t[0], H * v.t[1] / k.t[1]); gl.drawElements(gl.TRIANGLES, G.n, gl.UNSIGNED_INT, 0);
    });
    const v = E[f > .5 ? 1 : 0]; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.DEPTH_TEST); gl.useProgram(J.p); gl.uniform1f(J.k, f); gl.uniform1i(J.one, one ? 1 : turn ? 3 : apart ? 2 : 0); if (turn) { const h = Math.min(1, Math.max(0, (u - turn.u0) / (turn.u1 - turn.u0))); gl.uniform4f(J.fr, ...turn.n, turn.from + (turn.to - turn.from) * h); gl.uniform2f(J.fk, turn.soft, turn.glow * Math.min(1, h * 6, (1 - h) * 6)); } gl.bindVertexArray(this.vaoFull); gl.uniform2fv(J.l, lens);
    gl.uniformMatrix3fv(J.rt, false, v.r); gl.uniform2fv(J.tt, v.t); gl.uniform3fv(J.pt, v.p); [a, one ? a : b].forEach((i, j) => { gl.uniformMatrix3fv(J['r' + j], false, K[i].r); gl.uniform2fv(J['t' + j], K[i].t); gl.uniform3fv(J['p' + j], K[i].p); gl.uniform1f(J['m' + j], K[i].m); });
    const S0 = this.slots.get(a).tex, S1 = this.slots.get(one ? a : b).tex; [this.targets[0].tex[0], this.targets[1].tex[0], this.targets[0].tex[1], this.targets[1].tex[1], S0[0], S1[0], S0[1], S1[1]].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); }); gl.drawArrays(gl.TRIANGLES, 0, 3); this.view = { ...v, lens, apart }; return true;
  }
  // Where a point of the building is on the screen now: x and y from 0 to 1, or null behind the camera.
  project(P) { const v = this.view; if (!v) return null; const d = [0, 1, 2].map((i) => P[i] - v.p[i]), dot = (o) => d[0] * v.r[o] + d[1] * v.r[o + 1] + d[2] * v.r[o + 2], z = -dot(6); return z < .05 ? null : [.5 + dot(0) / z / v.t[0] / 2 + v.lens[0] / 2, .5 - dot(3) / z / v.t[1] / 2 - v.lens[1] / 2, z]; }
}
// Which two of the rising numbers x the number u lies between.
function around(x, u) { let i = 0, j = x.length - 1; while (j - i > 1) { const c = (i + j) >> 1; if (x[c] <= u) i = c; else j = c; } return [i, j]; }
// A smooth curve through the cameras K: place, direction and angle of view, over uneven steps of u.
function spline(K) {
  const n = K.length, D = 8, y = new Float64Array(n * D), Q = K.map((k) => toQuat(k.r)), x = K.map((k) => k.u), m = new Float64Array(n * D);
  for (let i = 1; i < n; i++) if (dot4(Q[i], Q[i - 1]) < 0) Q[i] = Q[i].map((v) => -v);
  K.forEach((k, i) => y.set([...k.p, ...Q[i], k.t[0]], i * D));
  for (let i = 0; i < n; i++) for (let d = 0; d < D; d++) {
    const a = Math.max(i - 1, 0), b = Math.min(i + 1, n - 1), Y = (j) => y[j * D + d];
    if (a === i || b === i) m[i * D + d] = (Y(b) - Y(a)) / (x[b] - x[a]);
    else { const h0 = x[i] - x[a], h1 = x[b] - x[i]; m[i * D + d] = ((Y(i) - Y(a)) / h0 * h1 + (Y(b) - Y(i)) / h1 * h0) / (h0 + h1); }
  }
  return { x, y, m, D };
}
// a camera's axes (right, up, back; one after another) to a quaternion and back
const dot4 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
function toQuat(r) {
  const [a, d, g, b, e, h, c, f, i] = r, t = a + e + i;                              // columns: right, up, back
  if (t > 0) { const s = .5 / Math.sqrt(t + 1); return [(h - f) * s, (c - g) * s, (d - b) * s, .25 / s]; }
  if (a > e && a > i) { const s = 2 * Math.sqrt(1 + a - e - i); return [.25 * s, (b + d) / s, (c + g) / s, (h - f) / s]; }
  if (e > i) { const s = 2 * Math.sqrt(1 + e - a - i); return [(b + d) / s, .25 * s, (f + h) / s, (c - g) / s]; }
  const s = 2 * Math.sqrt(1 + i - a - e); return [(c + g) / s, (f + h) / s, .25 * s, (d - b) / s];
}
function fromQuat(q) { const l = 1 / Math.hypot(...q), [x, y, z, w] = q.map((v) => v * l); return [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]; }
