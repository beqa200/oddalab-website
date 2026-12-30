// What three.js adds in front of the film: the flight through the clouds, and the mark of light round one floor.
// The clouds are 72 pictures. The first 48 fill the screen; the rest are see-through, so that the land comes up below them.
// Two neighbours are always joined, each turned to where the eye looks now, so the flight has no steps in it.
import { WebGLRenderer, Scene, OrthographicCamera, Camera, Mesh, PlaneGeometry, BufferGeometry, Float32BufferAttribute, ShaderMaterial, Texture, LinearFilter, NoColorSpace, Vector2, Vector3, DoubleSide } from 'three';
import house from '../film/house.json';

export const CLOUDS = 72, OPAQUE = 48;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const pitch = (i) => -0.075 - 0.525 * ease(0.05, 1, Math.min(1, i / 47));                    // where the eye looks in picture i (site/tools/clouds.mjs)
const FLAT = 'varying vec2 q;void main(){q=uv*2.-1.;gl_Position=vec4(position.xy,0.,1.);}';
const JOIN = `varying vec2 q;uniform sampler2D a,b;uniform vec2 view,lens,turn;uniform float k,has;
vec4 see(sampler2D s,float d){vec3 r=vec3(q.x*view.x,1.,q.y*view.y);float c=cos(d),n=sin(d);vec3 p=vec3(r.x,c*r.y-n*r.z,n*r.y+c*r.z);vec2 u=vec2(p.x,p.z)/p.y/lens*.5+.5;return texture2D(s,vec2(u.x,1.-u.y));}
void main(){vec4 c=see(a,turn.x);if(has>.5)c=mix(c,see(b,turn.y),k);float g=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5;gl_FragColor=vec4(c.rgb+g*.012*c.a,c.a);}`;
const BAND = 'attribute vec3 out_;varying vec2 w;varying float f;uniform vec3 eye;void main(){w=uv;f=dot(normalize(vec3(eye.xy-position.xy,0.)),out_);gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}';
const LIT = `varying vec2 w;varying float f;uniform float shown,far,line;
void main(){float s=smoothstep(0.,.3,f)*far*smoothstep(shown,shown-.12,w.x)*step(.001,shown);float g;
  if(line>.5){float d=abs(w.y-.5)*2.;g=exp(-d*d*260.)+.5*exp(-d*7.)*(1.-d);}else g=.3*pow(1.-w.y,1.7)+.07;
  gl_FragColor=vec4(vec3(1.,.9,.72)*g*s,g*s*.45);}`;

export class Overlay {
  constructor(canvas, base, kind) {
    this.r = new WebGLRenderer({ canvas, alpha: true, antialias: true, depth: false, stencil: false, powerPreference: 'high-performance' }); this.r.setClearColor(0, 0); this.r.autoClear = false;
    this.base = base; this.v = kind === 'tall' ? 0.62 : 0.4; this.F = kind === 'tall' ? 648 / 1152 : 1280 / 720; this.blobs = []; this.pics = new Map(); this.size = new Vector2();
    this.flat = new OrthographicCamera(-1, 1, 1, -1, 0, 1); this.sky = new Scene(); this.air = new ShaderMaterial({ vertexShader: FLAT, fragmentShader: JOIN, transparent: true, premultipliedAlpha: true, depthTest: false, depthWrite: false, uniforms: { a: { value: null }, b: { value: null }, view: { value: new Vector2() }, lens: { value: new Vector2(this.v * this.F, this.v) }, turn: { value: new Vector2() }, k: { value: 0 }, has: { value: 0 } } });
    const all = new Mesh(new PlaneGeometry(2, 2), this.air); all.frustumCulled = false; this.sky.add(all); this.eye = new Camera(); this.eye.matrixAutoUpdate = false; this.floor(3);
  }
  // ---- the pictures: every eighth first, then the ones between ----
  async load(first) {
    const order = [0], put = (i) => { if (!order.includes(i)) order.push(i); }; for (const s of [16, 8, 4, 2, 1]) for (let i = 0; i < CLOUDS; i += s) put(i); put(CLOUDS - 1);
    const get = async (f) => { const r = await fetch(this.base + f); if (!r.ok) throw new Error(f); return r.blob(); }; this.blobs[0] = await get(first); this.onready?.(); order.shift();
    const run = async () => { while (order.length && !this.over) { const i = order.shift(); try { this.blobs[i] = await get(`${String(i).padStart(2, '0')}.avif`); this.onready?.(); } catch { if ((this.fails = (this.fails || 0) + 1) > 8) return; order.push(i); await new Promise((r) => setTimeout(r, 1200)); } } };
    await Promise.all(Array.from({ length: 5 }, run));
  }
  want(i) {
    if (this.pics.has(i) || !this.blobs[i]) return; const p = { i, tex: null }; this.pics.set(i, p);
    createImageBitmap(this.blobs[i], { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' }).then((b) => { p.bmp = b; this.onready?.(); }, () => this.pics.delete(i));
  }
  near(i, d) { while (i >= 0 && i < CLOUDS && !this.pics.get(i)?.tex) i += d; return i >= 0 && i < CLOUDS ? i : -1; }
  // c: which cloud picture, 0 to 71, or null when they are behind us. Returns true while something is still on its way.
  prepare(c) {
    if (c == null) { if (this.pics.size) { for (const p of this.pics.values()) p.free?.(); this.pics.clear(); } return false; }
    const i = Math.floor(c), have = (x, d) => { while (x >= 0 && x < CLOUDS && !this.blobs[x]) x += d; return x; }, list = [have(i, -1), have(i + 1, 1)]; list.push(have(list[1] + 1, 1), have(list[1] + 2, 1), have(list[0] - 1, -1)); const near = list.filter((x) => x >= 0 && x < CLOUDS); near.forEach((x) => this.want(x));
    for (const x of near) { const p = this.pics.get(x); if (p?.bmp) { const bmp = p.bmp, t = new Texture(bmp); Object.assign(t, { colorSpace: NoColorSpace, generateMipmaps: false, minFilter: LinearFilter, magFilter: LinearFilter, flipY: false, premultiplyAlpha: false }); t.needsUpdate = true; this.r.initTexture(t); p.tex = t; p.bmp = null; p.free = () => { t.dispose(); bmp.close(); }; break; } }
    if (this.pics.size > 8) for (const p of [...this.pics.values()].filter((p) => p.tex && !near.includes(p.i)).sort((a, b) => Math.abs(b.i - i) - Math.abs(a.i - i)).slice(0, this.pics.size - 8)) { p.free(); this.pics.delete(p.i); }
    return near.some((x) => !this.pics.get(x)?.tex);
  }
  // ---- one floor of the house: a band from its terrace to the next one, and a line of light along its foot ----
  floor(n) {
    this.marks?.traverse((m) => m.geometry?.dispose()); const E = house.edges, L = house.levels, low = E[Math.max(0, n - 2)], high = E[n === 1 ? 0 : Math.min(4, n - 1)], z0 = n === 1 ? 0.25 : L[n - 1] + 0.52, z1 = n === 5 ? L[5] - 0.2 : L[n] - 0.45; this.low = low; this.z0 = z0;
    const way = (P) => { const s = [0]; for (let i = 1; i < P.length; i++) s.push(s[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); return s.map((v) => v / s.at(-1)); };
    const strip = (A, B, a, b) => { const g = new BufferGeometry(), p = [], u = [], o = [], I = [], sa = way(A), sb = way(B); for (let i = 0; i < A.length; i++) for (const [P, z, s, v] of [[A, a, sa, 0], [B, b, sb, 1]]) { const q = P[Math.max(0, i - 1)], r = P[Math.min(P.length - 1, i + 1)], l = Math.hypot(r[0] - q[0], r[1] - q[1]); p.push(P[i][0], P[i][1], z); u.push(s[i], v); o.push((r[1] - q[1]) / l, -(r[0] - q[0]) / l, 0); if (i && v) { const j = 2 * i; I.push(j - 2, j, j - 1, j - 1, j, j + 1); } } g.setAttribute('position', new Float32BufferAttribute(p, 3)); g.setAttribute('uv', new Float32BufferAttribute(u, 2)); g.setAttribute('out_', new Float32BufferAttribute(o, 3)); g.setIndex(I); return g; };
    const paint = (line) => new ShaderMaterial({ vertexShader: BAND, fragmentShader: LIT, transparent: true, premultipliedAlpha: true, depthTest: false, depthWrite: false, side: DoubleSide, uniforms: { eye: { value: new Vector3() }, shown: { value: 0 }, far: { value: 1 }, line: { value: line } } });
    this.marks = new Scene(); for (const [g, l] of [[strip(low, high.length === low.length ? high : low, z0, z1), 0], [strip(low, low, z0 - 0.75, z0 + 0.75), 1]]) { const m = new Mesh(g, paint(l)); m.frustumCulled = false; this.marks.add(m); }
  }
  setSize(w, h) { this.r.setPixelRatio(1); this.r.setSize(w, h, false); }
  // c as above; mark: how much of the light is there, 0 to 1; view: the camera of the film
  draw(c, mark, view) {
    this.r.clear(); this.r.getSize(this.size); let clouds = false;
    if (c != null) {
      const i = Math.floor(c); let a = this.near(i, -1), b = this.near(i + 1, 1); if (a < 0) { a = b; b = -1; }
      if (a >= 0) {
        const A = this.size.x / this.size.y, U = this.air.uniforms, x = (A >= this.F ? this.v * this.F : this.v * A) * 0.955, now = pitch(c); U.view.value.set(x, x / A);
        U.a.value = this.pics.get(a).tex; U.has.value = b < 0 ? 0 : 1; U.b.value = this.pics.get(b < 0 ? a : b).tex; if (b >= 0) { U.k.value = clamp((c - a) / (b - a)); } U.turn.value.set(now - pitch(a), b < 0 ? 0 : now - pitch(b)); this.r.render(this.sky, this.flat); clouds = true;
      }
    }
    if (mark > 0 && view) {
      const [r0, r1, r2, u0, u1, u2, b0, b1, b2] = view.r, [x, y] = view.t, [lx, ly] = view.lens; this.eye.matrixWorld.set(r0, u0, b0, view.p[0], r1, u1, b1, view.p[1], r2, u2, b2, view.p[2], 0, 0, 0, 1); this.eye.matrixWorldInverse.copy(this.eye.matrixWorld).invert(); this.eye.matrixWorldAutoUpdate = false;
      this.eye.projectionMatrix.set(1 / x, 0, -lx, 0, 0, 1 / y, -ly, 0, 0, 0, -1, -0.08, 0, 0, -1, 0); for (const m of this.marks.children) { const U = m.material.uniforms; U.eye.value.set(...view.p); U.shown.value = mark * 1.14; U.far.value = Math.min(1, mark * 3); } this.r.render(this.marks, this.eye);
    }
    return clouds;
  }
  stop() { this.over = true; this.prepare(null); this.r.dispose(); this.r.forceContextLoss(); }
}
