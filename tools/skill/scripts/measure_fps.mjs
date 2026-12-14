#!/usr/bin/env node
// Scroll through the 3D section in real Chrome and report how smooth it was.
//   npm i -D playwright            (once, in the site project)
//   node measure_fps.mjs http://localhost:5173/ [--selector .scroll3d] [--seconds 12] [--mobile] [--headless]
//                        [--width 1440 --height 900] [--min-fps 50] [--chrome-arg=--flag ...]
// Runs headed by default so the page gets the real GPU. Prints average fps, the slowest 5% of frames, the share of
// frames longer than 33 ms, and which GPU drew it. Exits 1 below --min-fps. If the GPU line says SwiftShader or
// llvmpipe, Chrome was drawing in software and the numbers say nothing about real devices.
import { createRequire } from 'node:module';
import path from 'node:path';

const argv = process.argv.slice(2);
const url = argv.find((a) => !a.startsWith('--'));
const flag = (n) => argv.includes('--' + n);
const val = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };
if (!url) { console.error('usage: node measure_fps.mjs <url> [--selector .scroll3d] [--seconds 12] [--mobile] [--headless] [--min-fps 50]'); process.exit(2); }
let chromium;
for (const from of [path.join(process.cwd(), 'x.js'), import.meta.url]) { try { ({ chromium } = createRequire(from)('playwright')); break; } catch {} }
if (!chromium) { console.error('Playwright is not installed here. Run:  npm i -D playwright'); process.exit(2); }

const selector = val('selector', '.scroll3d'), seconds = Number(val('seconds', 12)), minFps = Number(val('min-fps', 0));
const mobile = flag('mobile');
const viewport = mobile ? { width: 390, height: 844 } : { width: Number(val('width', 1440)), height: Number(val('height', 900)) };
const extra = argv.filter((a) => a.startsWith('--chrome-arg=')).map((a) => a.slice(13));
const browser = await chromium.launch({ channel: 'chrome', headless: flag('headless'), args: extra });
const page = await (await browser.newContext({ viewport, deviceScaleFactor: mobile ? 3 : 1, isMobile: mobile, hasTouch: mobile })).newPage();
const errors = []; page.on('pageerror', (e) => errors.push(String(e)));
await page.goto(url, { waitUntil: 'load' });
try {
  await page.waitForFunction((s) => { const el = document.querySelector(s); return el && (el.classList.contains('is-ready') || el.classList.contains('scroll3d--static')); }, selector, { timeout: 60000 });
} catch { console.error(`"${selector}" never became ready (no .is-ready class after 60 s).`, errors[0] || ''); await browser.close(); process.exit(1); }

const r = await page.evaluate(async ({ selector, seconds }) => {
  const el = document.querySelector(selector);
  if (el.classList.contains('scroll3d--static')) return { static: true };
  const c = document.createElement('canvas').getContext('webgl2') || document.createElement('canvas').getContext('webgl');
  const ext = c && c.getExtension('WEBGL_debug_renderer_info');
  const gpu = c ? (ext ? c.getParameter(ext.UNMASKED_RENDERER_WEBGL) : c.getParameter(c.RENDERER)) : 'no WebGL';
  const rect = el.getBoundingClientRect(), top = scrollY + rect.top, dist = rect.height - innerHeight;
  scrollTo(0, top); await new Promise((r) => setTimeout(r, 500));
  const deltas = []; let prev = 0, start = 0;
  await new Promise((done) => {
    const step = (now) => {
      if (!start) start = now; else deltas.push(now - prev);
      prev = now;
      const t = Math.min(1, (now - start) / (seconds * 1000));
      scrollTo(0, top + dist * t);                          // constant-speed scroll from the first stop to the last
      if (t < 1) requestAnimationFrame(step); else done();
    };
    requestAnimationFrame(step);
  });
  deltas.sort((a, b) => a - b);
  const sum = deltas.reduce((a, b) => a + b, 0);
  return { gpu, frames: deltas.length, fps: 1000 * deltas.length / sum, p95: deltas[Math.floor(deltas.length * 0.95)], worst: deltas[deltas.length - 1], long: deltas.filter((d) => d > 33.4).length / deltas.length, dpr: devicePixelRatio, w: innerWidth, h: innerHeight };
}, { selector, seconds });
await browser.close();

if (r.static) { console.log('The section is in its static fallback (no WebGL in this browser): nothing to measure.'); process.exit(1); }
const soft = /swiftshader|llvmpipe|software/i.test(r.gpu);
console.log(`${url}  ${r.w}x${r.h} @${r.dpr}x`);
console.log(`  GPU: ${r.gpu}${soft ? '   <-- software rendering: these numbers do not reflect real devices' : ''}`);
console.log(`  ${r.fps.toFixed(1)} fps average over ${r.frames} frames; slowest 5% of frames take ${r.p95.toFixed(1)} ms or more; worst ${r.worst.toFixed(0)} ms; ${(r.long * 100).toFixed(1)}% of frames over 33 ms`);
if (errors.length) console.log('  page errors:', errors.slice(0, 3).join(' | '));
if (minFps && r.fps < minFps) { console.log(`  FAIL: below ${minFps} fps`); process.exit(1); }
