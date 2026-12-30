// Renders the flight above and through the clouds, one picture after another, with a ray marcher in a headless browser.
// Usage: node tools/clouds.mjs <noise128.bin> <out dir> <wide|tall> [scale] [first,last,step]
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire('/opt/')('playwright'), [,, noise, out, kind = 'wide', scale = '1', range = ''] = process.argv; fs.mkdirSync(out, { recursive: true });
const N = 72, [W, H] = (kind === 'wide' ? [1280, 720] : [648, 1152]).map((v) => Math.round(v * scale)), [a, b, c] = range ? range.split(',').map(Number) : [0, N - 1, 1];
const FRAG = `#version 300 es
precision highp float;precision highp sampler3D;uniform sampler3D n;uniform vec2 res;uniform vec3 eye;uniform mat3 cam;uniform vec2 lens;uniform float open,seed;out vec4 o;
const vec3 SUN=normalize(vec3(.34,1.,.115));const float TOP=1.05;
float remap(float x,float a,float b){return clamp((x-a)/(b-a),0.,1.);}
float dens(vec3 p,bool fine){
  if(p.z<0.&&open>.5){float g=(p.z+.62)/.56;if(g<0.||g>1.)return 0.;float w0=textureLod(n,vec3(p.xy*.11,.13),0.).b;vec4 a=textureLod(n,p*vec3(.52,.52,.6),0.),b=textureLod(n,p*2.3,0.);float c0=mix(.30,.60,smoothstep(.40,.62,w0))*smoothstep(0.,.3,g)*(1.-smoothstep(.45,1.,g));return remap(remap(a.r*.7+a.g*.3,1.-c0,1.),(b.g*.6+b.a*.4)*.45,1.)*.8;}
  if(p.z<0.||p.z>TOP)return 0.;vec2 q=p.xy;float w=textureLod(n,vec3(q*.055,.31),0.).b,w2=textureLod(n,vec3(q*.021+.4,.77),0.).b;
  float tall=mix(.26,1.,smoothstep(.42,.66,w*.5+w2*.5)),h=p.z/(TOP*tall);if(h>1.)return 0.;
  float cov=mix(.52,.86,smoothstep(.36,.62,w));vec4 s=textureLod(n,p*vec3(.30,.30,.34)+vec3(0,0,w*.3),0.);
  float prof=smoothstep(0.,.16,h)*(1.-smoothstep(.35,1.,h));float d=remap(s.r*.72+s.g*.28,1.-cov*prof*1.12,1.);if(d<=0.)return 0.;
  if(fine){vec4 t=textureLod(n,p*1.37+vec3(.2,.5,.1),0.),v=textureLod(n,p*4.1,0.);float e=t.g*.55+v.g*.3+v.a*.15;e=mix(e,1.-e,.35*clamp(h*2.,0.,1.));d=remap(d,e*.56,1.);}
  return d*mix(.7,1.4,h);
}
float hg(float c,float g){return (1.-g*g)/pow(1.+g*g-2.*g*c,1.5)*.0796;}
vec3 sky(vec3 d){float e=clamp(d.z,-.05,1.),s=max(dot(d,SUN),0.);vec3 c=mix(vec3(1.04,.52,.265),vec3(.56,.375,.285),smoothstep(-.01,.15,e));c=mix(c,vec3(.17,.145,.15),smoothstep(.06,.50,e));
  c+=vec3(1.,.55,.24)*(pow(s,6.)*.35+pow(s,60.)*.7+pow(s,900.)*3.);c+=vec3(1.,.9,.7)*smoothstep(.99985,.99993,s)*14.;c=mix(c,vec3(.36,.235,.185),smoothstep(-.02,-.16,d.z));return c;}
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453);}
void main(){
  vec2 u=(gl_FragCoord.xy/res*2.-1.)*lens;vec3 rd=normalize(cam*vec3(u,-1.)),ro=eye,bg=sky(rd);float t0=0.,t1=70.;
  float LOW=open>.5?-.62:0.;if(abs(rd.z)>1e-4){float a=(LOW-ro.z)/rd.z,b=(TOP-ro.z)/rd.z;float lo=min(a,b),hi=max(a,b);t0=max(lo,0.);t1=min(hi,70.);}else if(ro.z>TOP)t1=-1.;
  float T=1.,c=dot(rd,SUN);vec3 L=vec3(0);float far=0.,wsum=0.;
  if(t1>t0){
    float t=t0+.012*rnd(gl_FragCoord.xy);float ph0=mix(hg(c,.72),hg(c,-.18),.42),ph1=mix(hg(c,.42),hg(c,-.1),.5);int miss=0;
    for(int i=0;i<420;i++){
      if(t>t1||T<.006)break;float st=max(.014,t*.0058);vec3 p=ro+rd*t;float d=dens(p,t<26.);
      if(d<=0.){miss++;t+=st*(miss>4?2.6:1.);continue;}if(miss>4){t-=st*1.6;miss=0;continue;}miss=0;
      float od=0.;float ls=.035;vec3 lp=p;for(int k=0;k<9;k++){lp+=SUN*ls;od+=dens(lp,k<4)*ls;ls*=1.5;}
      float h=p.z/TOP,E=26.*d,tau=od*26.;
      vec3 sun=vec3(1.,.60,.33)*(20.*exp(-tau)*ph0+8.*exp(-tau*.34)*ph1+1.05*exp(-tau*.11));                      // light that was scattered once, a few times, many times
      vec3 amb=mix(vec3(.10,.082,.085),vec3(.36,.30,.295),clamp(h*1.3,0.,1.))*.72;vec3 S=(sun*(1.-.55*exp(-d*9.))+amb);
      vec3 hz=mix(vec3(.90,.52,.29),bg,.5);float f=1.-exp(-t/21.);S=mix(S,hz,f);float a=1.-exp(-E*st);L+=T*a*S;far+=T*a*t;wsum+=T*a;T*=1.-a;t+=st;
    }
  }
  vec3 col=open>.5?L:L+T*bg*1.0;float A=open>.5?1.-T:1.;
  if(open<.5){float f=1.;}
  col=A>1e-4?col/A:col;col*=.80;vec3 x=max(col-.004,0.);col=(x*(6.2*x+.5))/(x*(6.2*x+1.7)+.06);                       // a film curve; it also turns light into screen values
  float l=dot(col,vec3(.3,.6,.1));col=mix(vec3(l),col,1.02);o=vec4(clamp(col,0.,1.),A);
}`;
const PAGE = `<canvas id=c></canvas>`;
// the way: a glide over the sea of clouds, then the eye looks down and sinks in; the last quarter comes out below, over the land (with see-through pictures)
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10); }, mix = (p, q, t) => p + (q - p) * t;
const E = (process.env.EYE || '40,37').split(',').map(Number);
function shot(i) {
  const t = i / 47, under = i >= 48, s = (i - 48) / 23; let e, pitch, yaw = 0.10, v = kind === 'wide' ? 0.40 : 0.62;
  if (!under) { const k = ss(0.18, 1.0, t); e = [E[0] + t * 0.35, E[1] + 2.9 * t, mix(1.42, 0.42, Math.pow(k, 1.25))]; pitch = mix(-0.075, -0.60, ss(0.05, 1, t)); }
  else { e = [E[0] + 0.35 + s * 0.05, E[1] + 2.9 + 0.55 * s, mix(0.42, -0.68, s)]; pitch = -0.60 + 0.0 * s; }
  const f = [Math.sin(yaw) * Math.cos(pitch), Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)], r = [Math.cos(yaw), -Math.sin(yaw), 0], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  return { eye: e, cam: [...r, ...u, -f[0], -f[1], -f[2]], lens: [v * W / H, v], open: under ? 1 : 0, seed: 0 };
}
const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), pg = await br.newPage(); await pg.setContent(PAGE);
pg.on('console', (m) => console.log(m.text()));
await pg.evaluate(async ({ FRAG, W, H, bin }) => {
  const c = document.getElementById('c'); c.width = W; c.height = H; const gl = c.getContext('webgl2', { alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true }), sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) console.log(gl.getShaderInfoLog(x)); return x; }, p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, '#version 300 es\nin vec2 a;void main(){gl_Position=vec4(a,0,1);}')); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(gl.getAttribLocation(p, 'a'), 2, gl.FLOAT, false, 0, 0);
  const d = Uint8Array.from(atob(bin), (x) => x.charCodeAt(0)); gl.bindTexture(gl.TEXTURE_3D, gl.createTexture()); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, 128, 128, 128, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  window.gl = gl; window.pr = p; window.shot = async (s) => {
    const U = (n) => gl.getUniformLocation(p, n); gl.viewport(0, 0, W, H); gl.uniform2f(U('res'), W, H); gl.uniform3fv(U('eye'), s.eye); gl.uniformMatrix3fv(U('cam'), false, s.cam); gl.uniform2fv(U('lens'), s.lens); gl.uniform1f(U('open'), s.open); gl.uniform1f(U('seed'), s.seed); gl.enable(gl.SCISSOR_TEST); for (let y = 0; y < H; y += 90) { gl.scissor(0, y, W, 90); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.finish(); }
    const b = await new Promise((r) => c.toBlob(r, 'image/png')), a = new Uint8Array(await b.arrayBuffer()); let o = ''; for (let i = 0; i < a.length; i += 32768) o += String.fromCharCode(...a.subarray(i, i + 32768)); return btoa(o);
  };
}, { FRAG, W, H, bin: fs.readFileSync(noise).toString('base64') });
for (let i = a; i <= b; i += c) { const f = path.join(out, `${String(i).padStart(2, '0')}.png`); if (fs.existsSync(f) && !process.env.FORCE) continue; const t = Date.now(); fs.writeFileSync(f, Buffer.from(await pg.evaluate((s) => window.shot(s), shot(i)), 'base64')); console.log(i, `${((Date.now() - t) / 1000).toFixed(1)}s`); }
await br.close();
