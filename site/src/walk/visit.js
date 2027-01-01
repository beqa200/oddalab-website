// Walking through the apartment by yourself. There are places to stand in, two or three steps apart, and ways between them
// (public/flight/places/places.json, made by blender/tbilisi/stands.py). Each place has a picture of everything round it and a
// map of how far away that is. Standing still, the picture is shown as it is, and a larger, sharper one takes its place. On the way from one place to the next, the
// view from exactly where the eye is gets worked out from both pictures, so walking is one movement and not a row of
// pictures. Click or tap on the floor, or hold the arrow up, to walk; drag, or the arrows left and right, to look around.
import { t, onLangChange } from '../i18n.js';

const D = Math.PI / 180, TAU = Math.PI * 2;
// the rooms with a button: where one comes to stand, and the way one looks there, in degrees from north to the right
const ROOMS = { living: { at: 'living', yaw: -88 }, kitchen: { at: 'kitchen', yaw: 48 }, child: { at: 'nursery', yaw: -172 }, bedroom: { at: 'bedroom', yaw: -112 }, terrace: { at: 'terrace', yaw: -137 } };
const ROOM = { sill: 'living', chairs: 'living', sofa: 'living', arch: 'living', table: 'living', side: 'living', dining: 'living', stove: 'kitchen', breakfast: 'kitchen', pass: 'kitchen', front: 'hall', corner: 'hall', nursery: 'child', way: 'bedroom', chest: 'bedroom', window: 'bedroom', rail: 'terrace', balcony: 'terrace' };
const VS = '#version 300 es\nin vec2 a;out vec2 q;void main(){q=a;gl_Position=vec4(a,0,1);}';
const FS = `#version 300 es
precision highp float;precision highp sampler2D;in vec2 q;out vec4 o;
uniform sampler2D c0,c1,d0,d1,e0,e1,far,c2,d2,e2,c3,d3,e3;uniform vec3 p0,p1,p2,p3,P,M[8],po;uniform vec2 t,ov;uniform mat3 R;uniform vec4 g;uniform float k,m0,m1,m2,m3,lat,fl,sh;uniform int mode,more;
vec2 at(vec3 d){return vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/(2.*lat));}
float inv(sampler2D s,float m,vec2 u){vec2 e=textureLod(s,u,0.).rg*255.;return(floor(e.x+.5)*16.+floor(e.y/16.+.5))/4095.*m;}
// 1, or .6 beside the outline of a thing, where the picture may already show what is behind it
float rim(sampler2D d,float m,vec2 u,float w){vec2 e=2.5/vec2(textureSize(d,0));return min(min(inv(d,m,u+vec2(e.x,0)),inv(d,m,u-vec2(e.x,0))),min(inv(d,m,u+vec2(0,e.y)),inv(d,m,u-vec2(0,e.y))))<.85*w?.6:1.;}
// whether from one place one looks straight past the point x (from there), to something well behind it: then nothing can be there
bool past(sampler2D d,float m,vec3 x){float l=length(x);vec2 u=at(x/l),e=1.5/vec2(textureSize(d,0));return max(inv(d,m,u),max(max(inv(d,m,u+vec2(e.x,0)),inv(d,m,u-vec2(e.x,0))),max(inv(d,m,u+vec2(0,e.y)),inv(d,m,u-vec2(0,e.y)))))<.8/l;}
// What a ray from the eye meets, read out of the picture taken at a. Seen from there, the ray is an arc across the picture:
// follow it from near to far until it runs into something. Where it only slips behind the edge of a nearer thing, go on;
// if nothing better comes, take what is beside that edge and trust it little (alpha). e is a rough map of the nearest
// thing in each neighbourhood, to pass quickly through what is empty without missing anything thin. f: 1 where the eye can be seen
// from a; 0 where a wall may stand between them, so that the ray has to come out from behind it first.
vec4 hit(sampler2D c,sampler2D d,sampler2D e,float m,vec3 a,vec3 r,float f,out float s){
  vec3 v=P-a;float L=length(v);vec2 u=at(r);
  if(L<.004){s=1./max(inv(d,m,u),1e-4);return vec4(textureLod(c,u,0.).rgb,1);}
  v/=L;float ct=dot(v,r),st=length(cross(v,r));
  if(st<.02){float w=inv(d,m,u);s=w<.0167?120.:max(1./w-L*ct,.1);return vec4(textureLod(c,u,0.).rgb,1);}
  float a1=atan(L*st,L*ct+.35),n=floor(clamp(a1/.036,6.,64.)),dx=a1/n,T=acos(clamp(ct,-1.,1.)),k1=1./(L*st),was=a1;vec2 fu=u;s=50.;vec3 w=(v-ct*r)/st;
  #define DIR(x) (cos(x)*r+sin(x)*w)
  #define NEAR(x) (sin(x)*k1)
  float cd=cos(dx),sd=sin(dx),ch=cos(dx*.5),sh=sin(dx*.5),cm=cos(a1+dx*.5),sm=sin(a1+dx*.5);      // the middle of each step, turned on from the one before
  for(float i=1.;i<=n;i++){
    float x0=was,x=a1*(1.-i/n),c0=cm*cd+sm*sd,s0=sm*cd-cm*sd;was=x;cm=c0;sm=s0;if((s0*ch-c0*sh)*k1>inv(e,m,at(c0*r+s0*w))){f=1.;continue;}    // nothing near this part of the arc comes as close as the ray
    float y0=x0;for(float j=1.;j<=6.;j++){float y1=mix(x0,x,j/6.),b=step(NEAR(y1),inv(d,m,at(DIR(y1))));
      if(b*f>.5){float lo=y0,hi=y1;for(int z=0;z<4;z++){float y=(lo+hi)*.5;if(NEAR(y)<=inv(d,m,at(DIR(y))))hi=y;else lo=y;}
        vec2 ul=at(DIR(lo)),uh=at(DIR(hi));float wl=inv(d,m,ul),wh=inv(d,m,uh);
        if(abs(wl-wh)<.12*max(wl,wh)+.003){s=wh<.0167?120.:wh<.05?cos(hi)/wh-L*ct:L*sin(T-hi)/sin(hi);return vec4(textureLod(c,uh,0.).rgb,rim(d,m,uh,wh));}   // far away the angle says little, so the map says it; the hills count as equally far from everywhere
        lo=min(lo+.012,a1);fu=wl<wh?at(DIR(lo)):uh;}
      f=1.-b;y0=y1;}}
  s=1./max(inv(d,m,fu),1e-4);return vec4(textureLod(c,fu,0.).rgb,.003);}
// Standing still, the picture is read with a curve through four points each way (Catmull and Rom) instead of a straight line between two: crisper where a large screen shows it larger than it is
vec3 fine(sampler2D s,vec2 u){vec2 z=vec2(textureSize(s,0)),p=u*z,c=floor(p-.5)+.5,f=p-c,w0=f*(f*(1.-.5*f)-.5),w1=1.+f*f*(1.5*f-2.5),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(.5*f-.5),w=w1+w2,a=(c-1.)/z,b=(c+w2/w)/z,e=(c+2.)/z;
  #define T(x,y) textureLod(s,vec2(x,y),0.).rgb
  return max((T(a.x,a.y)*w0.x+T(b.x,a.y)*w.x+T(e.x,a.y)*w3.x)*w0.y+(T(a.x,b.y)*w0.x+T(b.x,b.y)*w.x+T(e.x,b.y)*w3.x)*w.y+(T(a.x,e.y)*w0.x+T(b.x,e.y)*w.x+T(e.x,e.y)*w3.x)*w3.y,0.);}
void main(){
  float px=abs(dFdy(q.y))*t.y;vec3 r=normalize(R*vec3(q.x*t.x,1.,q.y*t.y));vec3 col;float s=0.;
  if(mode==1){float s0,s1;vec4 a=hit(c0,d0,e0,m0,p0,r,1.,s0),b=hit(c1,d1,e1,m1,p1,r,1.,s1);a.rgb*=g.x;b.rgb*=g.y;                 // g: every place is developed a little lighter or darker; on the way all are brought to the same
    bool x0=a.a>.5&&s0<40.&&past(d1,m1,P+r*s0-p1),x1=b.a>.5&&s1<40.&&past(d0,m0,P+r*s1-p0);if(x0)a.a=.01;if(x1)b.a=.01;      // what one place sees through cannot be there
    float n=min(a.a>.5?s0:1e4,b.a>.5?s1:1e4),l0=length(P+r*s0-p0),l1=length(P+r*s1-p1);if(n>9e3)n=max(s0,s1);
    float h=clamp(k,.001,.999),wa=(1.-h)*mix(.02,1.,smoothstep(.8,.93,n/s0))/(1.+l0*l0),wb=h*mix(.02,1.,smoothstep(.8,.93,n/s1))/(1.+l1*l1);
    if(abs(s0-s1)<.1*n){if(a.a<.9)wa*=.04;if(b.a<.9)wb*=.04;}                         // both see it: the one that looks at it straight, not along its edge
    if(a.a<.5&&b.a>.5)wa=0.;if(b.a<.5&&a.a>.5)wb=0.;                              // what one place really sees always goes before what the other can only guess
    if(max(a.a,b.a)<.5){float f=max(s0,s1);wa*=smoothstep(.4,.9,s0/f)+1e-3;wb*=smoothstep(.4,.9,s1/f)+1e-3;}       // seen from neither place: what lies further back is likelier
    col=(a.rgb*wa+b.rgb*wb)/max(wa+wb,1e-20);s=n;
    bool none=max(a.a,b.a)<.5;
    if(none||min(a.a,b.a)<.5&&s>1.2){float z;vec4 c=vec4(0);if(more>0){c=hit(c2,d2,e2,m2,p2,r,0.,z);c.rgb*=g.z;}if(more>1&&none&&c.a<.5){c=hit(c3,d3,e3,m3,p3,r,0.,z);c.rgb*=g.w;}      // perhaps a third place sees it: what lies beyond a door one passes, or what stands before the thing that only one of the two sees
      vec3 X=P+r*z;if(c.a>.5&&(none||z<.9*s&&!(a.a>.5?past(d0,m0,X-p0):past(d1,m1,X-p1)))){col=c.rgb;s=z;}
      else if(none&&max(s0,s1)>60.&&ov.y>0.){vec2 u=at(normalize(P+r*140.-po));u.y=clamp((u.y-ov.x)/(ov.y-ov.x),.004,.996);col=textureLod(far,u,0.).rgb;}}}   // and behind a window it is the hills
  else{vec2 u=at(r);col=mode==2&&k>=1.?fine(c1,u):fine(c0,u);if(mode==2&&k>0.&&k<1.)col=mix(col,fine(c1,u),k);if(sh>0.)s=1./max(inv(d0,m0,u),1e-4);}
  // rings on the floor where one can go; as soft as a pixel is large there, which is long and narrow where one looks along the floor
  if(sh>0.){vec3 X=P+r*s;if(r.z<-.01&&abs(X.z-fl)<.05+.012*s){s=(fl-P.z)/r.z;X=P+r*s;float g=0.,a=px*s,l=s/max(P.z-fl,.1);vec2 h=r.xy/max(length(r.xy),1e-3);for(int i=0;i<8;i++){if(M[i].z<=0.)continue;vec2 b=X.xy-M[i].xy;float d=length(b),c=dot(b,h)/max(d,1e-3),e=.8*a*sqrt(1.+c*c*(l*l-1.));g=max(g,M[i].z*(smoothstep(e,-e,abs(d-.27)-max(.012,.45*e))+.16*smoothstep(e,-e,d-.27)+.75*smoothstep(e,-e,d-.05)));}col=mix(col,vec3(.96,.93,.89),g*sh);}}
  float gr=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5;o=vec4(col+gr*.01,1);}`;

export async function createVisit(base, { onopen, onclose } = {}) {
  const dir = `${base}places/`, info = await (await fetch(`${dir}places.json${__FILM__}`)).json(), has = (n, e) => !!info.light[e ? 'evening' : 'day']?.includes(n);
  const names = Object.keys(info.at).filter((n) => has(n, false)), ways = Object.fromEntries(names.map((n) => [n, []])), pos = (n) => [...info.at[n], info.eye], gap = (a, b) => Math.hypot(info.at[a][0] - info.at[b][0], info.at[a][1] - info.at[b][1]);
  for (const [a, b] of info.ways) if (ways[a] && ways[b]) { ways[a].push(b); ways[b].push(a); }
  const help = (a, b) => (info.help?.[`${a}-${b}`] || info.help?.[`${b}-${a}`] || []).slice(0, small ? 1 : 2);      // the places that see what the two ends of a way do not
  const evenings = Object.values(ROOMS).every((r) => has(r.at, true)), small = !matchMedia('(pointer: fine)').matches || Math.min(screen.width, screen.height) < 700, [TW, TH] = small ? [1024, 1536] : [1280, 1920], KEEP = small ? 6 : 9, fine = small ? '-s' : '';
  const [BIG, BW, BH] = small ? ['b', 1280, 1920] : ['l', 2048, 3072];                 // the sharp picture of the place one stands at

  const el = document.createElement('div'); el.className = 'look'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
  el.innerHTML = `<canvas tabindex="0"></canvas>
    <button class="look__close" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
    <p class="look__hint" aria-hidden="true"></p>
    <button class="look__go" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20V5M5.5 11.5L12 5l6.5 6.5"/></svg></button>
    <div class="look__bar"><div class="look__rooms">${Object.keys(ROOMS).map((r) => `<button type="button" data-room="${r}" aria-pressed="false"></button>`).join('')}</div>
    <button class="look__light" type="button" aria-pressed="false"${evenings ? '' : ' hidden'}><i></i><span></span></button></div>
    <svg class="look__plan" viewBox="-25.3 -11.9 22.2 14.6" aria-hidden="true"><path class="rim" d="${info.plan.rim}"/><path class="floor" d="${info.plan.floor}"/><path class="things" d="${info.plan.things}"/><path class="glass" d="${info.plan.glass}"/><path class="walls" d="${info.plan.walls}"/><g><path class="cone" d="M0 0L-2.5 -3.4A4.2 4.2 0 0 1 2.5 -3.4Z"/><circle r=".5"/></g></svg><p class="sr-only" role="status"></p>`;
  document.body.append(el);
  const canvas = el.querySelector('canvas'), hint = el.querySelector('.look__hint'), said = el.querySelector('[role="status"]'), light = el.querySelector('.look__light'), go = el.querySelector('.look__go'), plan = el.querySelector('.look__plan'), me = plan.querySelector('g'), calm = matchMedia('(prefers-reduced-motion: reduce)');
  const V = { at: 'living', evening: false, yaw: 0, pitch: -0.05, vy: 0, vp: 0, eye: [0, 0, info.eye], ve: [0, 0], way: ['living'], s: 0, v: 0, face: null, sh: 0, scale: 1, room: null };

  // ---- drawing ----
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, powerPreference: 'high-performance' }); if (!gl) throw new Error('no webgl2');
  const prog = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(prog, o); }
  gl.linkProgram(prog); if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('shader: ' + gl.getProgramInfoLog(prog)); gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(gl.getAttribLocation(prog, 'a'), 2, gl.FLOAT, false, 0, 0);
  const U = Object.fromEntries(['c0', 'c1', 'd0', 'd1', 'e0', 'e1', 'far', 'c2', 'd2', 'e2', 'c3', 'd3', 'e3', 'p0', 'p1', 'p2', 'p3', 'm2', 'm3', 'more', 'g', 'po', 'P', 'M', 't', 'ov', 'R', 'k', 'm0', 'm1', 'lat', 'fl', 'sh', 'mode'].map((n) => [n, gl.getUniformLocation(prog, n)])); ['c0', 'c1', 'd0', 'd1', 'e0', 'e1'].forEach((n, i) => gl.uniform1i(U[n], i)); gl.uniform1i(U.far, 7); ['c2', 'd2', 'e2', 'c3', 'd3', 'e3'].forEach((n, i) => gl.uniform1i(U[n], 8 + i)); gl.uniform1f(U.lat, info.lat); gl.uniform1f(U.fl, info.floor);
  const texture = (w, h, f, wrap = gl.REPEAT) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h); for (const [a, v] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f]]) gl.texParameteri(gl.TEXTURE_2D, a, v); return x; };

  // ---- the pictures: files are kept as they came; unpacked ones, which are large, only for the places nearby ----
  const files = new Map(), get = (p, priority = 'auto') => { if (!files.has(p)) files.set(p, fetch(dir + p + __FILM__, { priority }).then((r) => { if (!r.ok) throw new Error(p); return r.blob(); }).catch((e) => { files.delete(p); throw e; })); return files.get(p); };
  const parts = (n, e) => [0, 1, 2, 3].map((i) => `${n}-${e ? 'evening' : 'day'}/${small ? 's' : 'b'}${i}.avif`), pics = new Map(), maps = new Map(), queue = [];
  const key = (n, e = V.evening) => `${n}/${e ? 1 : 0}`, pic = (n, e = V.evening) => pics.get(key(n, e)), ready = (n, e = V.evening) => pic(n, e)?.done === 4 && maps.get(n)?.tex;
  function map(n) {
    if (maps.has(n)) return maps.get(n).load; const m = { near: info.near[n + fine] }; maps.set(n, m);
    return m.load = get(`${n}${fine}.webp`).then((b) => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then((b) => {
      const c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true }); c.drawImage(b, 0, 0); m.w = b.width; m.h = b.height; const d = c.getImageData(0, 0, b.width, b.height).data; m.d = new Uint16Array(b.width * b.height); for (let i = 0; i < m.d.length; i++) m.d[i] = d[i * 4] * 16 + (d[i * 4 + 1] >> 4);
      m.tex = texture(b.width, b.height, gl.NEAREST); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); m.rough = rough(m); wake();
    }).catch((e) => { maps.delete(n); throw e; });
  }
  function rough({ d, w, h }) {
    const W = 160, H = 60, k = w / W, a = new Uint16Array(W * H), out = new Uint8Array(W * H * 4); for (let y = 0; y < h; y++) for (let x = 0, o = y * w, r = Math.floor(y / k) * W; x < w; x++) { const i = r + Math.floor(x / k); if (d[o + x] > a[i]) a[i] = d[o + x]; }
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = 0; for (let j = Math.max(0, y - 1); j <= Math.min(H - 1, y + 1); j++) for (let i = -1; i < 2; i++) v = Math.max(v, a[j * W + (x + i + W) % W]); v = Math.min(4095, v + 1); out.set([v >> 4, (v & 15) << 4, 0, 255], (y * W + x) * 4); }
    const t = texture(W, H, gl.NEAREST); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, out); return t;
  }
  function load(n, e = V.evening) {
    const id = key(n, e); if (pics.has(id)) { const p = pics.get(id); pics.delete(id); pics.set(id, p); return p.load; }
    const p = { done: 0, tex: null, n }; pics.set(id, p); let ok; const all = new Promise((r) => { ok = r; });
    for (const [i, f] of parts(n, e).entries()) get(f).then((b) => createImageBitmap(b)).then((b) => { queue.push(() => { if (pics.get(id) !== p) return b.close(); p.tex ??= texture(TW * 4, TH, gl.LINEAR); gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, p.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, i * TW, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); if (++p.done === 4) ok(); }); wake(); }).catch((x) => { if (pics.get(id) === p) pics.delete(id); p.fail?.(x); });
    p.load = Promise.all([Promise.race([all, new Promise((_, no) => { p.fail = no; })]), map(n)]); p.load.catch(() => {});
    const L = leg().i, using = new Set([...V.way.slice(L, L + 3), ...(moving() ? help(V.way[L], V.way[L + 1]) : [])].map((x) => key(x)).concat(id, fade && key(V.at, !V.evening))); for (const [old, q] of pics) { if (pics.size <= KEEP) break; if (!using.has(old)) { if (q.tex) gl.deleteTexture(q.tex); pics.delete(old); } }
    return p.load;
  }
  // the sharp picture: only for the place one stands at, in one texture that is used again and again. It fades in over the other one;
  // when one walks away it stays for the way out of this place, so that nothing jumps
  const sharp = { id: null, tex: null, done: 0, k: 0 }, large = (n, e) => (small || info.large.includes(`${n}-${e ? 'evening' : 'day'}`)) && gl.getParameter(gl.MAX_TEXTURE_SIZE) >= BW * 4 && !navigator.connection?.saveData, bigs = (n, e) => [0, 1, 2, 3].map((i) => `${n}-${e ? 'evening' : 'day'}/${BIG}${i}.avif`);
  function sharpen(n = V.at, e = V.evening) {
    const id = key(n, e); if (sharp.id === id || !large(n, e)) return; Object.assign(sharp, { id, done: 0, k: 0 });
    bigs(n, e).forEach((f, i) => get(f).then((b) => (sharp.id === id ? createImageBitmap(b) : null)).then((b) => { if (!b) return; queue.push(() => { if (sharp.id !== id) return b.close(); sharp.tex ??= texture(BW * 4, BH, gl.LINEAR); gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, sharp.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, i * BW, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); sharp.done++; }); wake(); }).catch(() => { if (sharp.id === id) sharp.id = null; }));
  }
  const isSharp = (id) => sharp.id === id && sharp.done === 4, best = (p, id) => (p && isSharp(id) && sharp.k === 1 ? { ...p, tex: sharp.tex } : p);
  // the hills and the sky without the house, for the gaps in the windows that no place nearby can see into
  const hills = [null, null];
  function outside(e = V.evening) { const i = e ? 1 : 0; if (hills[i] || !info.outside || !info.light[e ? 'evening' : 'day']) return; hills[i] = {}; get(`outside-${e ? 'evening' : 'day'}.avif`, 'low').then((b) => createImageBitmap(b)).then((b) => { queue.push(() => { const x = texture(b.width, b.height, gl.LINEAR); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); hills[i].tex = x; }); wake(); }).catch(() => { hills[i] = null; }); }
  // while you stand and look: unpack the places you may go to next, the ones ahead first, and fetch the files of the others
  function ahead() {
    const near = ways[V.at].map((n) => ({ n, a: Math.cos(bearing(V.at, n) - V.yaw) })).sort((a, b) => b.a - a.a), slow = navigator.connection?.saveData || /2g/.test(navigator.connection?.effectiveType || '');
    near.forEach(({ n }, i) => { if (i < (slow ? 1 : small ? 2 : 3)) { load(n); if (!i && !slow) help(V.at, n).forEach((h) => load(h)); } else if (!slow) { parts(n, V.evening).forEach((f) => get(f, 'low').catch(() => {})); get(`${n}${fine}.webp`, 'low').catch(() => {}); } });
  }

  // ---- the way ----
  const wrap = (a) => a - Math.round(a / TAU) * TAU, bearing = (a, b) => Math.atan2(info.at[b][0] - info.at[a][0], info.at[b][1] - info.at[a][1]);
  function route(a, b) {
    const far = new Map([[a, 0]]), from = new Map(), open = new Set([a]); while (open.size) { const n = [...open].reduce((x, y) => (far.get(y) < far.get(x) ? y : x)); if (n === b) break; open.delete(n); for (const m of ways[n]) { const d = far.get(n) + gap(n, m); if (d < (far.get(m) ?? Infinity)) { far.set(m, d); from.set(m, n); open.add(m); } } }
    if (!far.has(b)) return null; const w = [b]; while (w[0] !== a) w.unshift(from.get(w[0])); return w;
  }
  function leg() { let i = 0, s = V.s; while (i < V.way.length - 2 && s >= gap(V.way[i], V.way[i + 1])) { s -= gap(V.way[i], V.way[i + 1]); i++; } const L = V.way.length > 1 ? gap(V.way[i], V.way[i + 1]) : 1; return { i, s, L, f: V.way.length > 1 ? Math.min(1, s / L) : 0 }; }
  const length = () => V.way.slice(1).reduce((a, n, i) => a + gap(V.way[i], n), 0), moving = () => V.way.length > 1;
  // the way as far as its pictures are there; the walk slows down before the end of it and goes on as soon as there is more
  function open() { const now = leg().i; let d = 0; for (let i = 0; i < V.way.length - 1; i++) { if (i >= now && !ready(V.way[i + 1])) return d; d += gap(V.way[i], V.way[i + 1]); } return d; }   // those already passed may have been put away again
  // the pictures of the next places on the way; asked for again if the walk had to stop because one did not come
  function further() { const { i } = leg(); [...V.way.slice(i + 1, i + 4), ...V.way.slice(i, i + 2).flatMap((n, j) => (V.way[i + j + 1] ? help(n, V.way[i + j + 1]) : []))].forEach((n) => { load(n).catch(() => {}); map(n).catch(() => {}); }); }
  function walk(to, { face = null, guided = false } = {}) {
    if (fade || !ways[to]) return; if (calm.matches) return jump(to, V.evening, face); touch(); let w;
    if (moving()) { const { i, s, L } = leg(), a = V.way[i], b = V.way[i + 1], on = route(b, to), back = route(a, to), len = (r) => r.slice(1).reduce((x, n, j) => x + gap(r[j], n), 0); if (!on) return; if (len(on) + L - s <= len(back) + s + 0.4) { w = [a, ...on]; V.s = s; } else { w = [b, ...back]; V.s = L - s; V.v = 0; } } else { if (to === V.at) { if (face !== null) V.face = face; return wake(); } w = route(V.at, to); if (!w) return; V.s = 0; V.v = 0; }
    if (large(to, V.evening)) bigs(to, V.evening).forEach((f) => get(f, 'low').catch(() => {}));
    V.way = w; V.guided = guided || w.length > 2 || Math.abs(wrap(bearing(w[0], w[1]) - V.yaw)) > 0.8; V.face = null; V.last = face; V.leg = w[0]; V.asked = performance.now(); further(); wake();
  }
  let fade = null; const held = new Set();
  function jump(to, evening, face) { const from = key(V.at); return load(to, evening).then(() => { if (fade) return; fade = { from, to: key(to, evening), t0: performance.now(), ms: calm.matches ? 260 : 1100, done() { V.at = to; V.evening = evening; V.way = [to]; V.s = 0; V.eye = pos(to); if (face !== null && face !== undefined) V.yaw = face; arrive(); } }; wake(); }).catch(() => {}); }
  // the next place in the direction one is looking, or, for walking backwards, behind
  function onward(n, back = false, came = null) { const y = V.yaw + (back ? Math.PI : 0); let best = null, c = Math.cos(58 * D); for (const m of ways[n]) { const a = Math.cos(wrap(bearing(n, m) - y)); if (m !== came && a > c) { c = a; best = m; } } return best; }

  // ---- one frame ----
  let raf = 0, last = 0, slow = 0; const wake = () => { if (!raf) raf = requestAnimationFrame(frame); };
  function frame(now) {
    raf = 0; if (V.held) { while (queue.length) queue.shift()(); return; } if (el.hidden) { while (queue.length) queue.shift()(); return; } const gone = now - last, dt = Math.min(0.05, gone / 1000 || 0.016); last = now; if (queue.length) queue.shift()();
    const turning = (held.has('left') ? -1 : 0) + (held.has('right') ? 1 : 0), step = (held.has('up') ? 1 : 0) - (held.has('down') ? 1 : 0);
    if (turning) { V.vy += (turning * 1.15 - V.vy) * Math.min(1, dt * 7); V.face = null; V.guided = false; } else if (!drag) { const f = Math.exp(-4.6 * dt); V.vy *= f; V.vp *= f; }
    if (step && !fade) { if (!moving()) { const n = onward(V.at, step < 0); if (n) { walk(n); V.guided = false; } } else if (Math.cos(bearing(V.way[leg().i], V.way[leg().i + 1]) - V.yaw) * step < -0.35) { walk(V.way[leg().i]); V.guided = false; } else if (length() - V.s < 1.3 && !drag) { const a = V.way.at(-1), n = onward(a, step < 0, V.way.at(-2)); if (n) { V.way.push(n); load(n); } } }
    if (moving()) {
      if (V.leg !== V.way[leg().i] || V.v < 0.02 && now - V.asked > 2000) { V.leg = V.way[leg().i]; V.asked = now; further(); }
      const total = length(), end = open(), top = Math.min(2.5, 1.25 + 0.16 * (total - V.s)), a = 2.4, want = Math.min(top, Math.sqrt(2 * a * 0.8 * Math.max(0, end - V.s))); V.v += Math.max(-a * 2 * dt, Math.min(a * dt, want - V.v)); V.s = Math.max(V.s, Math.min(end, V.s + V.v * dt));
      const { i, f } = leg(), A = info.at[V.way[i]], B = info.at[V.way[i + 1]], w = 9, e = Math.exp(-w * dt); for (const d of [0, 1]) { const g = A[d] + (B[d] - A[d]) * f, x = V.eye[d] - g, k = (V.ve[d] + w * x) * dt; V.eye[d] = g + (x + k) * e; V.ve[d] = (V.ve[d] - w * k) * e; }
      V.bob = (V.bob || 0) + V.v * dt; V.eye[2] = info.eye + Math.cos(V.bob * Math.PI / 0.72) * 0.009 * Math.min(1, V.v) - 0.009 * Math.min(1, V.v);
      const left = total - V.s; if (V.guided && !drag) { const near = V.last !== null && left < 2; V.face = near ? V.last : i < V.way.length - 1 && left > 0.5 ? Math.atan2(B[0] - A[0], B[1] - A[1]) : V.face; }
      if (left < 0.004 && Math.hypot(V.eye[0] - B[0], V.eye[1] - B[1]) < 0.004) { V.at = V.way.at(-1); V.way = [V.at]; V.s = V.v = 0; V.ve = [0, 0]; V.eye = pos(V.at); if (V.guided && V.last !== null) V.face = V.last; arrive(); }
      place(V.way[Math.min(V.way.length - 1, i + (f > 0.5 ? 1 : 0))]);
    }
    if (V.face !== null && !drag) { const w = 3.2, x = wrap(V.yaw - V.face), e = Math.exp(-w * dt), k = (V.vy + w * x) * dt; V.yaw = wrap(V.face + (x + k) * e); V.vy = (V.vy - w * k) * e; V.pitch += (-0.05 - V.pitch) * Math.min(1, dt * 1.6); if (!moving() && Math.abs(x) < 0.002 && Math.abs(V.vy) < 0.004) { V.face = null; V.vy = 0; } } else V.yaw = wrap(V.yaw + V.vy * dt);
    const w = canvas.clientWidth, h = canvas.clientHeight, ty = Math.tan((w > h ? 27.5 : 38) * D), tx = ty * w / h, most = info.lat - Math.atan(ty) - 0.01; V.pitch = Math.min(most, Math.max(-most, V.pitch + V.vp * dt)); V.tx = tx; V.ty = ty;
    const busy = moving() && V.v > 0.02; if (busy) { slow = slow * 0.9 + Math.min(gone, 60) * 0.1; if (slow > 24 && V.scale > 0.5) { V.scale *= 0.8; slow = 14; V.slow = (V.slow || 0) + 1; } }
    const r = Math.min(devicePixelRatio || 1, 2, (busy ? 1600 : 2560) / Math.max(w, h)) * (busy ? V.scale : 1), W = Math.round(w * r), H = Math.round(h * r); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    V.sh += ((moving() || fade ? 0 : 1) - V.sh) * Math.min(1, dt * 6); if (V.sh > 0.99) V.sh = 1; if (V.sh < 0.01) V.sh = 0; if (!moving() && !fade && isSharp(key(V.at)) && sharp.k < 1) sharp.k = Math.min(1, sharp.k + dt * 3.5);
    me.setAttribute('transform', `translate(${V.eye[0].toFixed(2)} ${(-V.eye[1]).toFixed(2)}) rotate(${(V.yaw / D).toFixed(1)})`);
    draw(now); if (moving() || fade || drag || turning || step || queue.length || V.face !== null || V.sh > 0 && V.sh < 1 || isSharp(key(V.at)) && sharp.k < 1 || Math.abs(V.vy) + Math.abs(V.vp) > 0.002) wake();
  }
  function draw(now) {
    let a, b, k = 0, mode = 0; if (fade) { k = Math.min(1, (now - fade.t0) / fade.ms); a = best(pics.get(fade.from), fade.from); b = pics.get(fade.to); mode = 2; if (k === 1) { const f = fade; fade = null; a = b; mode = 0; k = 0; f.done(); } k = k * k * (3 - 2 * k); } else if (moving()) { const l = leg(); a = best(pic(V.way[l.i]), key(V.way[l.i])); b = best(pic(V.way[l.i + 1]), key(V.way[l.i + 1])); mode = 1; k = Math.min(1, Math.max(0, (l.f - 0.08) / 0.84)); k = k * k * (3 - 2 * k); if (b?.done !== 4 || !maps.get(b.n)?.tex) { b = a; k = 0; } } else { a = pic(V.at); if (sharp.k && isSharp(key(V.at)) && a) { b = { ...a, tex: sharp.tex }; k = sharp.k; mode = 2; } }
    if (!a?.tex || a.done !== 4) return; b ??= a; const cy = Math.cos(V.yaw), sy = Math.sin(V.yaw), cp = Math.cos(V.pitch), sp = Math.sin(V.pitch), A = maps.get(a.n), B = maps.get(b.n); if (!A?.tex) return;
    [a.tex, b.tex, A.tex, B.tex, A.rough, B.rough].forEach((x, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); }); const H = hills[V.evening ? 1 : 0]?.tex; if (H) { gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, H); gl.uniform3fv(U.po, [...info.outside.at, info.eye]); } gl.uniform2f(U.ov, ...(H ? info.outside.v : [0, 0])); gl.viewport(0, 0, canvas.width, canvas.height);
    const H2 = mode === 1 && a !== b ? help(a.n, b.n).filter((n) => ready(n)) : []; H2.forEach((n, i) => { const m = maps.get(n); [pic(n).tex, m.tex, m.rough].forEach((x, j) => { gl.activeTexture(gl.TEXTURE8 + i * 3 + j); gl.bindTexture(gl.TEXTURE_2D, x); }); gl.uniform3fv(U[`p${i + 2}`], pos(n)); gl.uniform1f(U[`m${i + 2}`], m.near); }); gl.uniform1i(U.more, H2.length);
    if (mode === 1) { const ev = info.ev?.[V.evening ? 'evening' : 'day'] || {}, [x, y] = [a.n, b.n].map((n) => ev[n] || 0), to = x + (y - x) * k; gl.uniform4fv(U.g, [0, 1, 2, 3].map((i) => 2 ** ((to - (ev[[a.n, b.n, ...H2][i]] || 0)) / 2.2))); }
    gl.uniform1i(U.mode, mode); gl.uniform1f(U.k, k); gl.uniform3fv(U.P, V.eye); gl.uniform3fv(U.p0, pos(a.n)); gl.uniform3fv(U.p1, pos(b.n)); gl.uniform1f(U.m0, A.near); gl.uniform1f(U.m1, B.near); gl.uniform2f(U.t, V.tx, V.ty);
    gl.uniformMatrix3fv(U.R, false, [cy, -sy, 0, sy * cp, cy * cp, sp, -sy * sp, -cy * sp, cp]); gl.uniform1f(U.sh, moving() || fade ? 0 : V.sh);
    const m = new Float32Array(24); if (V.sh) names.filter((n) => n !== V.at && gap(n, V.at) < 9).sort((x, y) => gap(x, V.at) - gap(y, V.at)).slice(0, 8).forEach((n, i) => m.set([...info.at[n], n === V.over ? 1 : 0.5], i * 3)); gl.uniform3fv(U.M, m); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  // ---- words, and where one is ----
  function words() {
    el.setAttribute('aria-label', t('look.name')); canvas.setAttribute('aria-label', t('look.how')); canvas.setAttribute('role', 'img'); el.querySelector('.look__close').setAttribute('aria-label', t('look.close')); go.setAttribute('aria-label', t('look.go')); hint.textContent = t(matchMedia('(pointer: fine)').matches ? 'look.hint' : 'look.tap');
    for (const b of el.querySelectorAll('[data-room]')) b.textContent = t(`look.${b.dataset.room}`); light.querySelector('span').textContent = t(V.evening ? 'look.evening' : 'look.day');
  }
  onLangChange(words);
  // in the hall no button is lit
  function place(n) { const r = ROOM[n] || n; if (r === V.room) return; V.room = r; for (const b of el.querySelectorAll('[data-room]')) b.setAttribute('aria-pressed', String(b.dataset.room === r)); said.textContent = t(`look.${r}`); }
  function arrive() { if (!(V.slow > 2)) V.scale = Math.min(1, V.scale * 1.25);      // perhaps it was only busy for a moment; but not again and again
    place(V.at); light.setAttribute('aria-pressed', String(V.evening)); words(); V.over = null; load(V.at); map(V.at); sharpen(); ahead(); outside(); wake(); }

  // ---- the hand ----
  let drag = null; const touch = () => hint.classList.add('is-gone');
  const ray = (x, y) => { const u = (x / canvas.clientWidth * 2 - 1) * V.tx, v = (1 - y / canvas.clientHeight * 2) * V.ty, cp = Math.cos(V.pitch), sp = Math.sin(V.pitch), cy = Math.cos(V.yaw), sy = Math.sin(V.yaw), f = cp - v * sp, z = sp + v * cp, l = Math.hypot(u, f, z); return [(u * cy + f * sy) / l, (-u * sy + f * cy) / l, z / l]; };
  // the place that is meant by a point of the picture: the nearest one to what is seen there
  function meant(x, y) {
    const r = ray(x, y), m = maps.get(V.at); if (!m?.d || moving()) { if (r[2] > -0.05) return onward(V.way.at(-1)); const s = (info.floor - info.eye) / r[2]; return nearest(V.eye[0] + r[0] * s, V.eye[1] + r[1] * s); }
    const u = Math.min(m.w - 1, Math.floor((0.5 + Math.atan2(r[0], r[1]) / TAU) * m.w)), v = Math.min(m.h - 1, Math.max(0, Math.floor((0.5 - Math.asin(r[2]) / 2 / info.lat) * m.h))), s = Math.min(30, 1 / Math.max(1e-3, m.d[v * m.w + u] / 4095 * m.near)); return nearest(V.eye[0] + r[0] * s, V.eye[1] + r[1] * s, Math.atan2(r[0], r[1]));
  }
  function nearest(x, y, a) { const n = names.reduce((p, q) => (Math.hypot(info.at[q][0] - x, info.at[q][1] - y) < Math.hypot(info.at[p][0] - x, info.at[p][1] - y) ? q : p)); if (n !== V.at || a === undefined || Math.hypot(V.eye[0] - x, V.eye[1] - y) < 0.7) return n === V.at ? null : n; let best = null, c = 0.6; for (const m of ways[V.at]) { const d = Math.cos(wrap(bearing(V.at, m) - a)); if (d > c) { c = d; best = m; } } return best; }
  canvas.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), t0: performance.now(), far: 0 }; V.vy = V.vp = 0; canvas.setPointerCapture(e.pointerId); wake(); });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) { if (e.pointerType === 'mouse') { const o = moving() || fade ? null : meant(e.clientX, e.clientY); if (o !== V.over) { V.over = o; canvas.classList.toggle('is-way', !!o); if (o) load(o); wake(); } } return; }
    drag.far = Math.max(drag.far, Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0)); if (drag.far < 5) return; if (!drag.on) { drag.on = true; V.face = null; V.guided = false; el.classList.add('is-turning'); touch(); }
    const now = performance.now(), dt = Math.max(4, now - drag.t) / 1000, s = 2 * V.ty / canvas.clientHeight, a = -(e.clientX - drag.x) * s, b = (e.clientY - drag.y) * s; V.yaw = wrap(V.yaw + a); V.pitch += b; V.vy = V.vy * 0.6 + a / dt * 0.4; V.vp = V.vp * 0.6 + b / dt * 0.4; Object.assign(drag, { x: e.clientX, y: e.clientY, t: now }); wake();
  });
  const drop = (e) => { if (!drag) return; const d = drag; drag = null; el.classList.remove('is-turning'); if (d.on) { if (performance.now() - d.t > 80) V.vy = V.vp = 0; if (!moving()) ahead(); } else if (e.type === 'pointerup' && performance.now() - d.t0 < 600) { const n = meant(e.clientX, e.clientY); if (n) walk(n); } wake(); };
  canvas.addEventListener('pointerup', drop); canvas.addEventListener('pointercancel', drop);
  const KEYS = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', KeyA: 'left', KeyD: 'right', KeyW: 'up', KeyS: 'down' };
  el.addEventListener('keydown', (e) => { if (e.key === 'Escape') return close(); const k = KEYS[e.key] || KEYS[e.code]; if (!k || e.metaKey || e.ctrlKey || e.altKey) return; e.preventDefault(); held.add(k); touch(); wake(); });
  el.addEventListener('keyup', (e) => { const k = KEYS[e.key] || KEYS[e.code]; if (k) held.delete(k); if (!moving()) ahead(); }); addEventListener('blur', () => held.clear());
  // the wheel walks here as it does on the page: on, or back, for as long as it turns
  let turn = 0; el.addEventListener('wheel', (e) => { if (e.ctrlKey) return; e.preventDefault(); if (Math.abs(e.deltaY) < 3) return; const k = e.deltaY > 0 ? 'up' : 'down'; held.delete(k === 'up' ? 'down' : 'up'); held.add(k); clearTimeout(turn); turn = setTimeout(() => { held.delete(k); if (!moving()) ahead(); }, 160); touch(); wake(); }, { passive: false });
  go.addEventListener('pointerdown', (e) => { go.setPointerCapture(e.pointerId); held.add('up'); touch(); wake(); }); for (const k of ['pointerup', 'pointercancel']) go.addEventListener(k, () => held.delete('up')); go.addEventListener('contextmenu', (e) => e.preventDefault());
  go.addEventListener('click', (e) => { if (e.detail === 0) { const n = onward(V.at); if (n) walk(n); } });
  for (const b of el.querySelectorAll('[data-room]')) b.addEventListener('click', () => walk(ROOMS[b.dataset.room].at, { face: ROOMS[b.dataset.room].yaw * D, guided: true }));
  plan.addEventListener('click', (e) => { const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(plan.getScreenCTM().inverse()), n = nearest(q.x, -q.y); if (n) walk(n, { guided: true }); });
  el.querySelector('.look__close').addEventListener('click', () => close());
  light.addEventListener('click', () => { if (fade || moving()) return; const e = !V.evening, to = has(V.at, e) ? V.at : ROOMS[V.room]?.at || 'living'; jump(to, e, to === V.at ? null : (ROOMS[V.room] || ROOMS.living).yaw * D); });

  let from = null;
  async function start(room = 'living', evening = false) {
    const r = ROOMS[room]; evening = evening && evenings; Object.assign(V, { at: r.at, evening, yaw: r.yaw * D, pitch: -0.05, vy: 0, vp: 0, eye: pos(r.at), way: [r.at], s: 0, v: 0, face: null, sh: 0, room: null }); await load(r.at); from = document.activeElement;
    hint.classList.remove('is-gone'); el.hidden = false; void el.offsetWidth; el.classList.add('is-in'); for (const x of document.body.children) if (x !== el && x.tagName !== 'SCRIPT') x.inert = true; document.documentElement.classList.add('is-looking'); onopen?.(); canvas.focus({ preventScroll: true }); if (!history.state?.visit) history.pushState({ visit: true }, ''); arrive();
  }
  // the cross, Escape and the back button of the browser all lead back to the same place on the page
  const close = () => (history.state?.visit ? history.back() : shut()); addEventListener('popstate', () => { if (!el.hidden && !history.state?.visit) shut(); });
  function shut() { held.clear(); el.classList.remove('is-in'); for (const x of document.body.children) x.inert = false; document.documentElement.classList.remove('is-looking'); onclose?.(); from?.focus({ preventScroll: true }); setTimeout(() => { el.hidden = true; }, 420); }
  // for checks: stand still at any point between two places
  async function hold(a, b) { await Promise.all([a, b, ...help(a, b)].map((n) => load(n))); Object.assign(V, { at: a, way: [a, b] }); V.held = true; }
  function show(f, yaw, pitch = -0.05) { const [A, B] = V.way.map((n) => info.at[n]); V.s = f * gap(...V.way); V.yaw = yaw; V.pitch = pitch; V.eye = [A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f, info.eye]; draw(0); }
  addEventListener('resize', wake); return { start, close, walk, wake, V, info, ways, help, sharp, draw, ready, hold, show };
}
