// The home one walks through freely: its real shape as triangles, and on every spot of it the colour that the nearest panoramas saw there.
import { MeshoptDecoder } from './meshopt_decoder.mjs';
export const SLOTS = 5;
const TAU = Math.PI * 2;
const COMMON = `#version 300 es
precision highp float;precision highp sampler2D;
uniform float lat;
vec2 at(vec3 d){return vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/(2.*lat));}
float inv(sampler2D s,float m,vec2 u){vec2 e=textureLod(s,u,0.).rg*255.;return(floor(e.x+.5)*16.+floor(e.y/16.+.5))/4095.*m;}
`;
const list = (f) => Array.from({ length: SLOTS }, (_, i) => f(i)).join('\n');
const VS = `#version 300 es
in vec3 a;uniform vec3 lo,E;uniform float size;uniform mat4 VP;out vec3 X;void main(){X=lo+a*size;gl_Position=VP*vec4(X-E,1);}`;
const FS = COMMON + `in vec3 X;out vec4 o;uniform vec3 E;uniform vec4 C[${SLOTS}];uniform vec4 G[${SLOTS}];uniform int dbg;
${list((i) => `uniform sampler2D c${i},d${i};`)}
// what the panorama at C says about the point X: its colour, and how far it can be trusted
void ask(sampler2D c,sampler2D d,vec4 C,vec4 G,vec3 n,vec3 e,float le,inout vec4 S,inout vec4 B){
  if(G.x<=0.)return;vec3 v=X-C.xyz;float l=length(v);vec3 r=v/l;vec2 u=at(r);if(u.y<.002||u.y>.998)return;
  float w=inv(d,C.w,u),z=1./max(w,1e-4),f=abs(dot(n,r)),tol=.018+l*.0042/max(f,.06),off=abs(z-l);vec2 q=1.6/vec2(textureSize(d,0));
  float n0=inv(d,C.w,u+vec2(q.x,0)),n1=inv(d,C.w,u-vec2(q.x,0)),n2=inv(d,C.w,u+vec2(0,q.y)),n3=inv(d,C.w,u-vec2(0,q.y)),near=max(max(n0,n1),max(n2,n3));
  float see=1.-smoothstep(tol,2.2*tol,off),rim=near*l>1.+2.5*tol/l?.12:1.;        // beside the outline of something nearer the picture may already show that
  float turn=acos(clamp(dot(r,e),-1.,1.)),pen=turn+.16*max(0.,l/le-1.)+.10*max(0.,.35-f)+.012;vec3 k=textureLod(c,u,0.).rgb*G.y;
  float p=1./pen;p*=p;p*=p;S+=vec4(k,1)*see*rim*G.x*p;
  B+=vec4(k,1)*G.x*(z>l?1.:.15)*exp(-min(off,4.)*2.)*(p*1e-5+1e-4);}
void main(){vec3 n=normalize(cross(dFdx(X),dFdy(X))),e=X-E;float le=length(e);e/=le;vec4 S=vec4(0),B=vec4(0);
${list((i) => `ask(c${i},d${i},C[${i}],G[${i}],n,e,le,S,B);`)}
  float k=smoothstep(0.,30.,S.a);vec3 a=S.rgb/max(S.a,1e-9),b=B.rgb/max(B.a,1e-12);o=vec4(mix(b,a,k),1);if(dbg==1)o=vec4(mix(vec3(1,0,1),a,k),1);if(dbg==2)o=vec4(n*.5+.5,1);}`;
const VO = `#version 300 es
in vec3 a;uniform vec2 t;uniform mat3 R;out vec3 r;void main(){vec2 q=a.xy*4.-1.;r=R*vec3(q.x*t.x,1.,q.y*t.y);gl_Position=vec4(q,1,1);}`;
const FO = COMMON + `in vec3 r;out vec4 o;uniform vec3 E;uniform sampler2D c0,d0,c1,d1;uniform vec4 C0,C1;uniform vec3 k;
vec3 far(sampler2D c,sampler2D d,vec4 C,vec3 r){float s=200.;vec2 u;for(int i=0;i<7;i++){vec3 v=E+r*s-C.xyz;float l=length(v);u=at(v/l);float z=1./max(inv(d,C.w,u),1e-3);z=z<6.?200.:min(z,400.);s=mix(s,max(s+z-l,4.),.8);}return textureLod(c,u,0.).rgb;}
void main(){vec3 d=normalize(r);o=vec4(far(c0,d0,C0,d)*k.y,1);if(k.x>0.)o.rgb=mix(o.rgb,far(c1,d1,C1,d)*k.z,k.x);}`;
export async function createStage(gl, base, info, { mesh = 'home.mesh' } = {}) {
  const prog = (v, f) => { const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o); } gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return new Proxy({ p }, { get: (o, n) => o[n] ?? (o[n] = gl.getUniformLocation(p, n)) }); };
  const A = prog(VS, FS), O = prog(VO, FO); await MeshoptDecoder.ready;
  const buf = new Uint8Array(await (await fetch(base + mesh)).arrayBuffer()), hl = new DataView(buf.buffer).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(buf.subarray(4, 4 + hl))), vb = buf.subarray(4 + hl, 4 + hl + h.vb), ib = buf.subarray(4 + hl + h.vb), V = new Uint8Array(h.v * 8), I = new Uint8Array(h.i * 4); MeshoptDecoder.decodeVertexBuffer(V, h.v, 8, vb); MeshoptDecoder.decodeIndexBuffer(I, h.i, 4, ib);
  const va = gl.createVertexArray(); gl.bindVertexArray(va); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, V, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.UNSIGNED_SHORT, true, 8, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW);
  const vo = gl.createVertexArray(); gl.bindVertexArray(vo); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  const bind = (u, tex) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, tex); };
  // slots: [{ at: [x, y, z], near, tex, map, on (0..1), g (brightness) }], out: [a, b, mix]
  function draw({ eye, yaw, pitch, tx, ty, slots, out, dbg = 0, w, h: hh }) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), r = [cy, -sy, 0], f = [sy * cp, cy * cp, sp], u = [-sy * sp, -cy * sp, cp], R = [...r, ...f, ...u]; gl.viewport(0, 0, w, hh); gl.disable(gl.BLEND);
    gl.depthMask(false); gl.disable(gl.DEPTH_TEST); gl.useProgram(O.p); gl.bindVertexArray(vo); gl.uniform1f(O.lat, info.lat); gl.uniform2f(O.t, tx, ty); gl.uniformMatrix3fv(O.R, false, R); gl.uniform3fv(O.E, eye); const [a, b, m] = out; bind(0, a.tex); bind(1, a.map); bind(2, b.tex); bind(3, b.map); gl.uniform1i(O.c0, 0); gl.uniform1i(O.d0, 1); gl.uniform1i(O.c1, 2); gl.uniform1i(O.d1, 3); gl.uniform4f(O.C0, ...a.at, a.near); gl.uniform4f(O.C1, ...b.at, b.near); gl.uniform3f(O.k, m, a.g, b.g); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.depthMask(true); gl.enable(gl.DEPTH_TEST); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(A.p); gl.bindVertexArray(va); gl.uniform1f(A.lat, info.lat); gl.uniform3fv(A.lo, h.lo); gl.uniform1f(A.size, h.size); gl.uniform3fv(A.E, eye); gl.uniform1i(A.dbg, dbg);
    const n = 0.06, F = 60, k0 = (F + n) / (F - n), k1 = -2 * F * n / (F - n), M = new Float32Array(16); for (let i = 0; i < 3; i++) { M[i * 4] = r[i] / tx; M[i * 4 + 1] = u[i] / ty; M[i * 4 + 2] = f[i] * k0; M[i * 4 + 3] = f[i]; } M[14] = k1; gl.uniformMatrix4fv(A.VP, false, M);
    const C = new Float32Array(SLOTS * 4), G = new Float32Array(SLOTS * 4); for (let i = 0; i < SLOTS; i++) { const s = slots[i] || slots[0]; bind(i * 2, s.tex); bind(i * 2 + 1, s.map); gl.uniform1i(A[`c${i}`], i * 2); gl.uniform1i(A[`d${i}`], i * 2 + 1); C.set([...s.at, s.near], i * 4); if (slots[i]) G.set([s.on, s.g, 0, 0], i * 4); } gl.uniform4fv(A.C, C); gl.uniform4fv(A.G, G); gl.drawElements(gl.TRIANGLES, h.i, gl.UNSIGNED_INT, 0);
  }
  return { draw, tris: h.i / 3 };
}
