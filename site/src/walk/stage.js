// The home one walks through freely: its real shape as triangles (walk/home.mesh, made by blender/tbilisi/walkmesh_pack.py), and on
// every spot of it the colour that the nearest panoramas saw there. Each panorama comes with a map of how far away everything
// is, so one knows which of them really see a spot, and which have something standing before it. Of those that see it, the ones that look at it
// from almost the same side as the eye count most. Behind the windows, where the shape ends, it is the town as seen from in front of them.
import { MeshoptDecoder } from 'meshoptimizer/decoder';

const COMMON = `#version 300 es
precision highp float;precision highp sampler2D;
uniform float lat;uniform int crisp;uniform vec4 used;
// what the eye does in a room that is darker than the one beside it; black and white stay what they are
vec3 eyed(vec3 c){c*=used.rgb;return c*(1.+used.a*(1.-min(c,1.)));}
vec2 at(vec3 d){return vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/(2.*lat));}
float inv(sampler2D s,float m,vec2 u){vec2 e=textureLod(s,u,0.).rg*255.;return(floor(e.x+.5)*16.+floor(e.y/16.+.5))/4095.*m;}
// standing still, the picture is read with a curve through four points each way (Catmull and Rom) instead of a straight line between two
vec3 pic(sampler2D s,vec2 u){if(crisp==0)return textureLod(s,u,0.).rgb;
  vec2 z=vec2(textureSize(s,0)),p=u*z,c=floor(p-.5)+.5,f=p-c,w0=f*(f*(1.-.5*f)-.5),w1=1.+f*f*(1.5*f-2.5),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(.5*f-.5),w=w1+w2,a=(c-1.)/z,b=(c+w2/w)/z,e=(c+2.)/z;
  #define T(x,y) textureLod(s,vec2(x,y),0.).rgb
  return max((T(a.x,a.y)*w0.x+T(b.x,a.y)*w.x+T(e.x,a.y)*w3.x)*w0.y+(T(a.x,b.y)*w0.x+T(b.x,b.y)*w.x+T(e.x,b.y)*w3.x)*w.y+(T(a.x,e.y)*w0.x+T(b.x,e.y)*w.x+T(e.x,e.y)*w3.x)*w3.y,0.);}
float grain(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453)-.5;}
`;
const VS = `#version 300 es
in vec3 a;in float b;uniform vec3 lo,E;uniform float size;uniform mat4 VP;out vec3 X;flat out int kind;out float face;invariant gl_Position;void main(){kind=int(b+.5);face=(b-256.)/1023.-.5;X=lo+a*size;gl_Position=VP*vec4(X-E,1);}`;
const FS = (N) => COMMON + `in vec3 X;flat in int kind;out vec4 o;uniform vec3 E;uniform vec4 C[${N}],G[${N}],ring,Z[24];uniform float peak,fl,px;uniform int dbg;
${Array.from({ length: N }, (_, i) => `uniform sampler2D c${i},d${i};`).join('')}
// what the panorama at C says about the point X: its colour, and how far it can be trusted
void ask(sampler2D c,sampler2D d,vec4 C,vec4 G,vec3 n,vec3 e,float le,inout vec4 S,inout vec4 B,inout float sure){
  if(G.x<=0.)return;vec3 v=X-C.xyz;float l=length(v);vec3 r=v/l;vec2 u=at(r);if(u.y<.002||u.y>.998)return;
  float w=inv(d,C.w,u),z=1./max(w,1e-4),f=abs(dot(n,r)),tol=.018+l*.0042/max(f,.06),off=abs(z-l);vec2 q=1.6/vec2(textureSize(d,0));
  float see=1.-smoothstep(tol,2.2*tol,off);
  // beside the outline of something nearer the picture may already show that
  float n0=inv(d,C.w,u+vec2(q.x,0)),n1=inv(d,C.w,u-vec2(q.x,0)),n2=inv(d,C.w,u+vec2(0,q.y)),n3=inv(d,C.w,u-vec2(0,q.y)),near=max(max(n0,n1),max(n2,n3)),rim=near*l>1.+2.5*tol/l?.12:1.;
  float pen=acos(clamp(dot(r,e),-1.,1.))+.16*max(0.,l/le-1.)+.10*max(0.,.35-f)+.012,p=1./(pen*pen),t=see*rim*G.x;vec3 k=pic(c,u)*G.y;
  sure+=t;S+=vec4(k,1)*t*pow(p,peak);B+=vec4(k,1)*G.x*mix(.15,1.,smoothstep(-tol,0.,z-l))*exp(-min(off,4.)*2.)*(p*1e-5+1e-4);}
// what no panorama sees, such as the wall behind a lamp: the colour of the nearest spots of the same flat surface that one of them does see
void fill(sampler2D c,sampler2D d,vec4 C,vec4 G,vec3 a,vec3 b,inout vec4 F){
  if(G.x<=0.)return;for(int i=0;i<30;i++){float R=.03*exp2(float(i/6)*.95),h=(float(i%6)+.37*float(i/6))*1.0471976;vec3 v=X+R*(a*cos(h)+b*sin(h))-C.xyz;float l=length(v);vec2 u=at(v/l);if(u.y<.002||u.y>.998)continue;
  float t=G.x*(1.-smoothstep(.018,.05,abs(1./max(inv(d,C.w,u),1e-4)-l)))/(R*R*R*(1.+l));if(t>0.)F+=vec4(textureLod(c,u,0.).rgb*G.y,1)*t;}}
// the ball of a lamp looks the same from everywhere: bright in the middle, darker at its rim. So the point p of its disc (-1 to 1) is taken from the same point of the disc that a panorama saw
void orb(sampler2D c,sampler2D d,vec4 C,vec4 G,vec4 b,vec2 p,vec3 e,float le,inout vec4 S){
  if(G.x<=0.)return;vec3 w=b.xyz-C.xyz;float l=length(w);w/=l;vec3 u=normalize(cross(w,vec3(0,0,1))),v=cross(u,w),r=normalize(w+(u*p.x+v*p.y)*b.w/sqrt(l*l-b.w*b.w));vec2 q=at(r);if(q.y<.002||q.y>.998)return;
  float z=1./max(inv(d,C.w,q),1e-4),see=1.-smoothstep(.05,.14,abs(z-l+b.w*sqrt(max(0.,1.-dot(p,p))))),pen=acos(clamp(dot(w,e),-1.,1.))+.25*max(0.,l/le-1.)+.05;S+=vec4(pic(c,q)*G.y,1)*G.x*(see+1e-4)*pow(1./(pen*pen),peak);}
void main(){vec3 n=normalize(cross(dFdx(X),dFdy(X))),e=X-E;float le=length(e),sure=0.;e/=le;vec4 S=vec4(0),B=vec4(0);vec3 c;
  if(kind>0&&kind<255){vec4 b=Z[kind-1];vec3 w=b.xyz-E;float l=length(w);w/=l;vec3 u=normalize(cross(w,vec3(0,0,1))),v=cross(u,w);vec2 p=vec2(dot(e,u),dot(e,v))/dot(e,w)*sqrt(l*l-b.w*b.w)/b.w*.96;p*=min(1.,.96/max(length(p),1e-3));
${Array.from({ length: N }, (_, i) => `orb(c${i},d${i},C[${i}],G[${i}],b,p,w,l,S);`).join('')}c=S.rgb/max(S.a,1e-20);}
  else{${Array.from({ length: N }, (_, i) => `ask(c${i},d${i},C[${i}],G[${i}],n,e,le,S,B,sure);`).join('')}
  float k=smoothstep(0.,.1,sure);vec3 a=S.rgb/max(S.a,1e-20),b=B.rgb/max(B.a,1e-12);
  if(k<1.){vec4 F=vec4(0);vec3 u=normalize(cross(n,abs(n.z)<.8?vec3(0,0,1):vec3(1,0,0))),v=cross(n,u);${Array.from({ length: N }, (_, i) => `fill(c${i},d${i},C[${i}],G[${i}],u,v,F);`).join('')}b=mix(b,F.rgb/max(F.a,1e-9),smoothstep(0.,1.,F.a));}
  c=mix(b,a,k);if(dbg==1)c=mix(vec3(1,0,1),a,k);}c=eyed(c);
  // the ring on the floor where a click leads; as soft as a pixel is large there
  if(ring.z>0.&&abs(X.z-fl)<.03&&abs(n.z)>.8){vec2 b=X.xy-ring.xy;float d=length(b),l=le/max(E.z-fl,.1),h=dot(b,normalize(e.xy))/max(d,1e-3),s=.8*px*le*sqrt(1.+h*h*(l*l-1.));c=mix(c,vec3(.97,.94,.90),ring.z*(smoothstep(s,-s,abs(d-.24)-max(.011,.45*s))+.16*smoothstep(s,-s,d-.24)+.8*smoothstep(s,-s,d-.045)));}
  o=vec4(c+grain(gl_FragCoord.xy)*.01,1);}`;
const VO = `#version 300 es
in vec3 a;uniform vec2 t;uniform mat3 R;out vec3 r;out vec2 uv;void main(){vec2 q=a.xy*4.-1.;uv=q*.5+.5;r=R*vec3(q.x*t.x,1.,q.y*t.y);gl_Position=vec4(q,1,1);}`;
// A ray that leaves the house: where it meets the town is found by looking a few times how far that is
const FO = COMMON + `in vec3 r;in vec2 uv;out vec4 o;uniform vec3 E;uniform sampler2D c0,d0,c1,d1,c2,d2,c3,d3;uniform vec4 C0,C1,C2,C3;uniform vec3 k,m;uniform vec2 q;
// its colour, and whether one sees it from C. q: the part of a panorama that the picture holds, where it begins, and how many of them would go round
vec4 far(sampler2D c,sampler2D d,vec4 C,vec3 r,vec2 q){float s=200.;vec2 u;for(int i=0;i<7;i++){vec3 v=E+r*s-C.xyz;float l=length(v);u=at(v/l);u.x=fract(u.x-q.x)*q.y;float z=1./max(inv(d,C.w,u),1e-3);z=z<6.?200.:min(z,400.);s=mix(s,max(s+z-l,4.),.8);}
  vec2 e=1.5/vec2(textureSize(d,0));float n=max(max(inv(d,C.w,u+e),inv(d,C.w,u-e)),max(inv(d,C.w,u+vec2(e.x,-e.y)),inv(d,C.w,u+vec2(-e.x,e.y))));return vec4(pic(c,u),n<.16?1.:0.);}
// from inside one sees it as it looks from in front of the windows, to the west and to the south; else, and on the balconies, as from the nearest place out there
void main(){vec3 d=normalize(r),c=vec3(0);vec4 S=vec4(0);
  if(m.x>0.){float a=smoothstep(.04,.3,-d.x),b=smoothstep(.04,.3,-d.y);if(a>0.){vec4 t=far(c2,d2,C2,d,vec2(q.x,2));S+=vec4(t.rgb*m.y,1)*t.a*a;}if(b>0.){vec4 t=far(c3,d3,C3,d,vec2(q.y,2));S+=vec4(t.rgb*m.z,1)*t.a*b;}c=S.rgb/max(S.a,1e-4);}
  float w=min(1.,S.a*8.)*m.x;if(w<1.){vec3 n=far(c0,d0,C0,d,vec2(0,1)).rgb*k.y;if(k.x>0.)n=mix(n,far(c1,d1,C1,d,vec2(0,1)).rgb*k.z,k.x);c=mix(n,c,w);}
  o=vec4(eyed(c)+grain(gl_FragCoord.xy)*.01,1);}`;
// Thin curtains are laid over all that, as the cloth they are: linen with thicker threads here and there, of which a fold shows more the more it turns away, and through which the sun shines
const FC = COMMON + `in vec3 X;in float face;out vec4 o;uniform vec3 E,sun,tone;
float rough(vec2 p){vec2 i=floor(p),f=fract(p);f*=f*(3.-2.*f);vec4 h=fract(sin(vec4(0,1,57,58)+dot(i,vec2(1,57)))*43758.5453);return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y);}
void main(){float a=face*3.14159;vec3 n=vec3(sin(a),cos(a),0),e=normalize(X-E);float u=X.x+X.y*.3,w=fwidth(X.z)+fwidth(u);
  float t=mix(.5,rough(vec2(u*7.,X.z*420.)),smoothstep(.006,.001,w))+mix(.5,rough(vec2(u*420.,X.z*7.)),smoothstep(.006,.001,w))-1.,k=rough(vec2(u*1.7,X.z*90.))-.5;
  float s=abs(dot(n,sun)),v=.56+.16*t+.07*k;v=1.-pow(1.-v,min(1./max(abs(dot(n,e)),.3),2.2)*.9);o=vec4(eyed(tone*(.70+.34*s+.05*t))+grain(gl_FragCoord.xy)*.01,clamp(v,0.,.97));}`;
const FP = `#version 300 es
precision highp float;in vec3 X;out vec4 o;uniform vec3 E;void main(){float d=clamp(length(X-E)/60.,0.,.9999)*255.;o=vec4(floor(d)/255.,floor(fract(d)*255.)/255.,fract(fract(d)*255.),1);}`;
const FF = `#version 300 es
precision highp float;in vec2 uv;in vec3 r;out vec4 o;uniform sampler2D c0;uniform float k;void main(){o=vec4(texture(c0,uv).rgb,k);}`;

// slots: how many panoramas are asked at once
export async function createStage(canvas, url, info, { slots: N = 6, smooth = true } = {}) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: smooth, depth: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('no webgl2');
  const prog = (v, f) => { const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); } gl.bindAttribLocation(p, 0, 'a'); gl.bindAttribLocation(p, 1, 'b'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error('walk: ' + gl.getProgramInfoLog(p) + gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)).join()); const u = new Map(); return { p, u: (n) => { if (!u.has(n)) u.set(n, gl.getUniformLocation(p, n)); return u.get(n); } }; };
  const [buf] = await Promise.all([fetch(url).then((r) => { if (!r.ok) throw new Error('mesh ' + r.status); return r.arrayBuffer(); }).then((b) => new Uint8Array(b)), MeshoptDecoder.ready]);
  const A = prog(VS, FS(N)), O = prog(VO, FO), W = prog(VS, FC), Q = prog(VS, FP), F = prog(VO, FF), hl = new DataView(buf.buffer).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(buf.subarray(4, 4 + hl))), V = new Uint8Array(h.v * 8), I = new Uint8Array(h.i * 4);
  MeshoptDecoder.decodeVertexBuffer(V, h.v, 8, buf.subarray(4 + hl, 4 + hl + h.vb)); MeshoptDecoder.decodeIndexBuffer(I, h.i, 4, buf.subarray(4 + hl + h.vb));
  const array = (data, n, type, norm, stride) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, n, type, norm, stride, 0); return v; };
  const va = array(V, 3, gl.UNSIGNED_SHORT, true, 8); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_SHORT, false, 8, 6); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); const vo = array(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), 3, gl.FLOAT, false, 0);
  const texture = (w, hh, f = gl.LINEAR, wrap = gl.REPEAT) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, hh); for (const [a, v] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f]]) gl.texParameteri(gl.TEXTURE_2D, a, v); return x; };
  const put = (tex, x, y, b) => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, x, y, gl.RGBA, gl.UNSIGNED_BYTE, b); };
  const bind = (u, tex) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, tex); };
  let keep = null, fbo = null, snap = null, sw = 0, sh = 0;
  const turned = ({ yaw, pitch }) => { const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch); return { r: [cy, -sy, 0], f: [sy * cp, cy * cp, sp], u: [-sy * sp, -cy * sp, cp] }; };
  // dx, dy, zoom: for one point of the picture only
  const matrix = ({ r, f, u }, tx, ty, dx = 0, dy = 0, zoom = 1) => { const n = 0.05, Z = 60, M = new Float32Array(16); for (let i = 0; i < 3; i++) { M[i * 4] = (r[i] / tx - dx * f[i]) * zoom; M[i * 4 + 1] = (u[i] / ty - dy * f[i]) * zoom; M[i * 4 + 2] = f[i] * (Z + n) / (Z - n); M[i * 4 + 3] = f[i]; } M[14] = -2 * Z * n / (Z - n); return M; };
  const shape = (p, eye, thin = false) => { gl.uniform3fv(p.u('lo'), h.lo); gl.uniform1f(p.u('size'), h.size); gl.uniform3fv(p.u('E'), eye); gl.bindVertexArray(va); const n = h.thin || 0; gl.drawElements(gl.TRIANGLES, thin ? n : h.i - n, gl.UNSIGNED_INT, thin ? (h.i - n) * 4 : 0); };
  // view: eye, yaw, pitch, tx, ty. slots: [{ at, near, tex, map, on, g }], out: [a, b, how much of b], town: { of: [west, south], on: how much of them, g }
  function draw(view, slots, out, { ring = [0, 0, 0], peak = 1, crisp = false, used = [1, 1, 1, 0], town = null, cloth = null, dbg = 0 } = {}) {
    keep = view; const R = turned(view), { tx, ty, eye } = view, w = canvas.width, hh = canvas.height; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, hh); gl.disable(gl.BLEND); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
    // first only how far away everything is, so that the colour is worked out once for a point of the picture and not for what lies behind it
    gl.colorMask(false, false, false, false); gl.useProgram(Q.p); gl.uniformMatrix4fv(Q.u('VP'), false, matrix(R, tx, ty)); shape(Q, eye); gl.colorMask(true, true, true, true); gl.depthFunc(gl.LEQUAL); gl.depthMask(false);
    gl.useProgram(A.p); gl.uniform1f(A.u('lat'), info.lat); gl.uniform1i(A.u('crisp'), crisp ? 1 : 0); gl.uniform4fv(A.u('used'), used); gl.uniform1i(A.u('dbg'), dbg); gl.uniform1f(A.u('peak'), peak); gl.uniform1f(A.u('fl'), info.floor); gl.uniform1f(A.u('px'), 2 * ty / hh); gl.uniform4f(A.u('ring'), ring[0], ring[1], ring[2], 0); gl.uniformMatrix4fv(A.u('VP'), false, matrix(R, tx, ty));
    const C = new Float32Array(N * 4), G = new Float32Array(N * 4); for (let i = 0; i < N; i++) { const s = slots[i] || slots[0]; bind(i * 2, s.tex); bind(i * 2 + 1, s.map); gl.uniform1i(A.u(`c${i}`), i * 2); gl.uniform1i(A.u(`d${i}`), i * 2 + 1); C.set([...s.at, s.near], i * 4); if (slots[i]) G.set([s.on, s.g, 0, 0], i * 4); } gl.uniform4fv(A.u('C'), C); gl.uniform4fv(A.u('G'), G); if (h.balls?.length) gl.uniform4fv(A.u('Z'), h.balls.flat()); shape(A, eye);
    // the town last, only where nothing else is
    gl.depthFunc(gl.LEQUAL); gl.depthMask(false); gl.useProgram(O.p); gl.bindVertexArray(vo); gl.uniform1f(O.u('lat'), info.lat); gl.uniform1i(O.u('crisp'), crisp ? 1 : 0); gl.uniform4fv(O.u('used'), used); gl.uniform2f(O.u('t'), tx, ty); gl.uniformMatrix3fv(O.u('R'), false, [...R.r, ...R.f, ...R.u]); gl.uniform3fv(O.u('E'), eye); const [a, b, m] = out, [v, x] = town?.of || [a, a]; [a.tex, a.map, b.tex, b.map, v.tex, v.map, x.tex, x.map].forEach((y, i) => bind(i, y)); ['c0', 'd0', 'c1', 'd1', 'c2', 'd2', 'c3', 'd3'].forEach((n, i) => gl.uniform1i(O.u(n), i)); gl.uniform4f(O.u('C2'), ...v.at, v.near); gl.uniform4f(O.u('C3'), ...x.at, x.near); gl.uniform3f(O.u('m'), town?.on || 0, town?.g || 1, town?.g || 1); gl.uniform2f(O.u('q'), v.from || 0, x.from || 0); gl.uniform4f(O.u('C0'), ...a.at, a.near); gl.uniform4f(O.u('C1'), ...b.at, b.near); gl.uniform3f(O.u('k'), m, a.g, b.g); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LESS);
    if (h.thin && cloth) { gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(W.p); gl.uniform4fv(W.u('used'), used); gl.uniform3fv(W.u('sun'), cloth.sun); gl.uniform3fv(W.u('tone'), cloth.tone); gl.uniformMatrix4fv(W.u('VP'), false, matrix(R, tx, ty)); shape(W, eye, true); gl.disable(gl.BLEND); }
  }
  // how far away is what one sees at the point x, y of the picture (-1 to 1)? null: it is outside
  function pick(x, y, view = keep) {
    if (!view) return null; if (!fbo) { fbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); const t = texture(1, 1, gl.NEAREST, gl.CLAMP_TO_EDGE), d = gl.createRenderbuffer(); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, 1, 1); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.viewport(0, 0, 1, 1); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(Q.p); gl.uniformMatrix4fv(Q.u('VP'), false, matrix(turned(view), view.tx, view.ty, x, y, 400)); shape(Q, view.eye); const q = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, q); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return q[3] ? (q[0] + (q[1] + q[2] / 255) / 255) / 255 * 60 : null;
  }
  // the picture as it is now, kept to fade away over the next ones. Right after draw, in the same frame
  function hold() { if (sw !== canvas.width || sh !== canvas.height) { if (snap) gl.deleteTexture(snap); sw = canvas.width; sh = canvas.height; snap = texture(sw, sh, gl.LINEAR, gl.CLAMP_TO_EDGE); } bind(0, snap); gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, sw, sh); }
  function over(k) { if (!snap || k <= 0) return; gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(F.p); gl.bindVertexArray(vo); gl.uniform2f(F.u('t'), 1, 1); bind(0, snap); gl.uniform1i(F.u('c0'), 0); gl.uniform1f(F.u('k'), k); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.BLEND); }
  return { gl, draw, pick, hold, over, texture, put, drop: (t) => t && gl.deleteTexture(t), N, tris: h.i / 3 };
}
