// The home one walks through freely: its real shape as triangles (walk/home.mesh, made by blender/tbilisi/walkmesh_pack.py), and on
// every spot of it the colour that the nearest panoramas saw there. Each panorama comes with a map of how far away everything
// is, so one knows which of them really see a spot, and which have something standing before it. Of those that see it, the ones that look at it
// from almost the same side as the eye count most. Behind the windows, where the shape ends, it is the town as seen from the balcony.
import { MeshoptDecoder } from 'meshoptimizer/decoder';

const COMMON = `#version 300 es
precision highp float;precision highp sampler2D;
uniform float lat;uniform int crisp;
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
in vec3 a;uniform vec3 lo,E;uniform float size;uniform mat4 VP;out vec3 X;void main(){X=lo+a*size;gl_Position=VP*vec4(X-E,1);}`;
const FS = (N) => COMMON + `in vec3 X;out vec4 o;uniform vec3 E;uniform vec4 C[${N}],G[${N}],ring;uniform float peak,fl,px;uniform int dbg;
${Array.from({ length: N }, (_, i) => `uniform sampler2D c${i},d${i};`).join('')}
// what the panorama at C says about the point X: its colour, and how far it can be trusted
void ask(sampler2D c,sampler2D d,vec4 C,vec4 G,vec3 n,vec3 e,float le,inout vec4 S,inout vec4 B,inout float sure){
  if(G.x<=0.)return;vec3 v=X-C.xyz;float l=length(v);vec3 r=v/l;vec2 u=at(r);if(u.y<.002||u.y>.998)return;
  float w=inv(d,C.w,u),z=1./max(w,1e-4),f=abs(dot(n,r)),tol=.018+l*.0042/max(f,.06),off=abs(z-l);vec2 q=1.6/vec2(textureSize(d,0));
  float n0=inv(d,C.w,u+vec2(q.x,0)),n1=inv(d,C.w,u-vec2(q.x,0)),n2=inv(d,C.w,u+vec2(0,q.y)),n3=inv(d,C.w,u-vec2(0,q.y)),near=max(max(n0,n1),max(n2,n3));
  float see=1.-smoothstep(tol,2.2*tol,off),rim=near*l>1.+2.5*tol/l?.12:1.;        // beside the outline of something nearer the picture may already show that
  float pen=acos(clamp(dot(r,e),-1.,1.))+.16*max(0.,l/le-1.)+.10*max(0.,.35-f)+.012,p=1./(pen*pen),t=see*rim*G.x;vec3 k=pic(c,u)*G.y;
  sure+=t*p;S+=vec4(k,1)*t*pow(p,peak);B+=vec4(k,1)*G.x*(z>l?1.:.15)*exp(-min(off,4.)*2.)*(p*1e-5+1e-4);}
void main(){vec3 n=normalize(cross(dFdx(X),dFdy(X))),e=X-E;float le=length(e),sure=0.;e/=le;vec4 S=vec4(0),B=vec4(0);
${Array.from({ length: N }, (_, i) => `ask(c${i},d${i},C[${i}],G[${i}],n,e,le,S,B,sure);`).join('')}
  float k=smoothstep(0.,30.,sure);vec3 a=S.rgb/max(S.a,1e-20),b=B.rgb/max(B.a,1e-12),c=mix(b,a,k);if(dbg==1)c=mix(vec3(1,0,1),a,k);
  // the ring on the floor where a click leads; as soft as a pixel is large there
  if(ring.z>0.&&abs(X.z-fl)<.03&&abs(n.z)>.8){vec2 b=X.xy-ring.xy;float d=length(b),l=le/max(E.z-fl,.1),h=dot(b,normalize(e.xy))/max(d,1e-3),s=.8*px*le*sqrt(1.+h*h*(l*l-1.));c=mix(c,vec3(.97,.94,.90),ring.z*(smoothstep(s,-s,abs(d-.24)-max(.011,.45*s))+.16*smoothstep(s,-s,d-.24)+.8*smoothstep(s,-s,d-.045)));}
  o=vec4(c+grain(gl_FragCoord.xy)*.01,1);}`;
const VO = `#version 300 es
in vec3 a;uniform vec2 t;uniform mat3 R;out vec3 r;out vec2 uv;void main(){vec2 q=a.xy*4.-1.;uv=q*.5+.5;r=R*vec3(q.x*t.x,1.,q.y*t.y);gl_Position=vec4(q,1,1);}`;
// A ray that leaves the house: where it meets the town is found by looking a few times how far that is
const FO = COMMON + `in vec3 r;in vec2 uv;out vec4 o;uniform vec3 E;uniform sampler2D c0,d0,c1,d1;uniform vec4 C0,C1;uniform vec3 k;
vec3 far(sampler2D c,sampler2D d,vec4 C,vec3 r){float s=200.;vec2 u;for(int i=0;i<7;i++){vec3 v=E+r*s-C.xyz;float l=length(v);u=at(v/l);float z=1./max(inv(d,C.w,u),1e-3);z=z<6.?200.:min(z,400.);s=mix(s,max(s+z-l,4.),.8);}return pic(c,u);}
void main(){vec3 d=normalize(r);o=vec4(far(c0,d0,C0,d)*k.y,1);if(k.x>0.)o.rgb=mix(o.rgb,far(c1,d1,C1,d)*k.z,k.x);o.rgb+=grain(gl_FragCoord.xy)*.01;}`;
const FP = `#version 300 es
precision highp float;in vec3 X;out vec4 o;uniform vec3 E;void main(){float d=clamp(length(X-E)/60.,0.,.9999)*255.;o=vec4(floor(d)/255.,floor(fract(d)*255.)/255.,fract(fract(d)*255.),1);}`;
const FF = `#version 300 es
precision highp float;in vec2 uv;in vec3 r;out vec4 o;uniform sampler2D c0;uniform float k;void main(){o=vec4(texture(c0,uv).rgb,k);}`;

// slots: how many panoramas are asked at once
export async function createStage(canvas, url, info, { slots: N = 6, smooth = true } = {}) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: smooth, depth: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('no webgl2');
  const prog = (v, f) => { const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); } gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error('walk: ' + gl.getProgramInfoLog(p) + gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)).join()); const u = new Map(); return { p, u: (n) => { if (!u.has(n)) u.set(n, gl.getUniformLocation(p, n)); return u.get(n); } }; };
  const [buf] = await Promise.all([fetch(url).then((r) => { if (!r.ok) throw new Error('mesh ' + r.status); return r.arrayBuffer(); }).then((b) => new Uint8Array(b)), MeshoptDecoder.ready]);
  const A = prog(VS, FS(N)), O = prog(VO, FO), Q = prog(VS, FP), F = prog(VO, FF), hl = new DataView(buf.buffer).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(buf.subarray(4, 4 + hl))), V = new Uint8Array(h.v * 8), I = new Uint8Array(h.i * 4);
  MeshoptDecoder.decodeVertexBuffer(V, h.v, 8, buf.subarray(4 + hl, 4 + hl + h.vb)); MeshoptDecoder.decodeIndexBuffer(I, h.i, 4, buf.subarray(4 + hl + h.vb));
  const array = (data, n, type, norm, stride) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, n, type, norm, stride, 0); return v; };
  const va = array(V, 3, gl.UNSIGNED_SHORT, true, 8); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW); const vo = array(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), 3, gl.FLOAT, false, 0);
  const texture = (w, hh, f = gl.LINEAR, wrap = gl.REPEAT) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, x); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, hh); for (const [a, v] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f]]) gl.texParameteri(gl.TEXTURE_2D, a, v); return x; };
  const put = (tex, x, y, b) => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, x, y, gl.RGBA, gl.UNSIGNED_BYTE, b); };
  const bind = (u, tex) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, tex); };
  let keep = null, fbo = null, snap = null, sw = 0, sh = 0;
  const turned = ({ yaw, pitch }) => { const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch); return { r: [cy, -sy, 0], f: [sy * cp, cy * cp, sp], u: [-sy * sp, -cy * sp, cp] }; };
  // dx, dy, zoom: for one point of the picture only
  const matrix = ({ r, f, u }, tx, ty, dx = 0, dy = 0, zoom = 1) => { const n = 0.05, Z = 60, M = new Float32Array(16); for (let i = 0; i < 3; i++) { M[i * 4] = (r[i] / tx - dx * f[i]) * zoom; M[i * 4 + 1] = (u[i] / ty - dy * f[i]) * zoom; M[i * 4 + 2] = f[i] * (Z + n) / (Z - n); M[i * 4 + 3] = f[i]; } M[14] = -2 * Z * n / (Z - n); return M; };
  const shape = (p, eye) => { gl.uniform3fv(p.u('lo'), h.lo); gl.uniform1f(p.u('size'), h.size); gl.uniform3fv(p.u('E'), eye); gl.bindVertexArray(va); gl.drawElements(gl.TRIANGLES, h.i, gl.UNSIGNED_INT, 0); };
  // view: eye, yaw, pitch, tx, ty. slots: [{ at, near, tex, map, on, g }], out: [a, b, how much of b]
  function draw(view, slots, out, { ring = [0, 0, 0], peak = 1, crisp = false, dbg = 0 } = {}) {
    keep = view; const R = turned(view), { tx, ty, eye } = view, w = canvas.width, hh = canvas.height; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, hh); gl.disable(gl.BLEND); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
    gl.useProgram(A.p); gl.uniform1f(A.u('lat'), info.lat); gl.uniform1i(A.u('crisp'), crisp ? 1 : 0); gl.uniform1i(A.u('dbg'), dbg); gl.uniform1f(A.u('peak'), peak); gl.uniform1f(A.u('fl'), info.floor); gl.uniform1f(A.u('px'), 2 * ty / hh); gl.uniform4f(A.u('ring'), ring[0], ring[1], ring[2], 0); gl.uniformMatrix4fv(A.u('VP'), false, matrix(R, tx, ty));
    const C = new Float32Array(N * 4), G = new Float32Array(N * 4); for (let i = 0; i < N; i++) { const s = slots[i] || slots[0]; bind(i * 2, s.tex); bind(i * 2 + 1, s.map); gl.uniform1i(A.u(`c${i}`), i * 2); gl.uniform1i(A.u(`d${i}`), i * 2 + 1); C.set([...s.at, s.near], i * 4); if (slots[i]) G.set([s.on, s.g, 0, 0], i * 4); } gl.uniform4fv(A.u('C'), C); gl.uniform4fv(A.u('G'), G); shape(A, eye);
    // the town last, only where nothing else is
    gl.depthFunc(gl.LEQUAL); gl.depthMask(false); gl.useProgram(O.p); gl.bindVertexArray(vo); gl.uniform1f(O.u('lat'), info.lat); gl.uniform1i(O.u('crisp'), crisp ? 1 : 0); gl.uniform2f(O.u('t'), tx, ty); gl.uniformMatrix3fv(O.u('R'), false, [...R.r, ...R.f, ...R.u]); gl.uniform3fv(O.u('E'), eye); const [a, b, m] = out; [a.tex, a.map, b.tex, b.map].forEach((x, i) => bind(i, x)); ['c0', 'd0', 'c1', 'd1'].forEach((n, i) => gl.uniform1i(O.u(n), i)); gl.uniform4f(O.u('C0'), ...a.at, a.near); gl.uniform4f(O.u('C1'), ...b.at, b.near); gl.uniform3f(O.u('k'), m, a.g, b.g); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LESS);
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
