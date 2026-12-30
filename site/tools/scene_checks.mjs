// Moves the test scene the way a visitor does: wheel, keys and finger, never by code (a page that is locked still scrolls by code).
// node tools/scene_checks.mjs [address]
import { chromium, executablePath } from './browser.mjs';
const at = process.argv[2] || 'http://127.0.0.1:4173/', b = await chromium.launch({ executablePath, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
const say = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) bad++; };
async function go(name, options, move) {
  const c = await b.newContext(options), p = await c.newPage(), errors = []; p.on('pageerror', (e) => errors.push(e.message)); await p.goto(at + 'scene.html'); await p.waitForFunction(() => window.__scene?.open > 3, null, { timeout: 30000 });
  await move(p, c); await p.waitForTimeout(1200); const r = await p.evaluate(() => ({ y: scrollY, t: window.__scene.t, title: +getComputedStyle(document.querySelector('.say--title')).opacity })); say(r.y > 300 && r.t > 0.3, `${name}: moved ${Math.round(r.y)} px, ${r.t.toFixed(2)} screens into the scene`); say(r.title < 0.95 && !errors.length, `${name}: the title gives way, no errors ${errors.join(' ')}`); await c.close();
}
await Promise.all([
  go('wheel', { viewport: { width: 1280, height: 720 } }, async (p) => { await p.mouse.move(600, 400); for (let i = 0; i < 8; i++) { await p.mouse.wheel(0, 100); await p.waitForTimeout(40); } }),
  go('keys', { viewport: { width: 1280, height: 720 } }, async (p) => { await p.keyboard.press('PageDown'); await p.waitForTimeout(400); }),
  go('finger', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }, async (p, c) => { const s = await c.newCDPSession(p); const touch = (type, y) => s.send('Input.dispatchTouchEvent', { type, touchPoints: y ? [{ x: 200, y }] : [] }); await touch('touchStart', 700); for (let y = 690; y >= 150; y -= 20) { await touch('touchMove', y); await p.waitForTimeout(16); } await touch('touchEnd'); }),
]);
await b.close(); process.exit(bad ? 1 : 0);
