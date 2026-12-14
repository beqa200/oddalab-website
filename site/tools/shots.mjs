// Screenshots of the scroll tour at each stop, in real Chrome (software GL is fine for pictures, not for timing).
//   node tools/shots.mjs <url> <outDir> [--mobile] [--stops hero,around] [--at 0.1,0.3] [--full]
import fs from 'node:fs';
import { chromium, executablePath } from './browser.mjs';
const [url, out = '/tmp/shots', ...rest] = process.argv.slice(2);
const flag = (n) => rest.includes(n);
const val = (n) => (rest.includes(n) ? rest[rest.indexOf(n) + 1] : null);
const mobile = flag('--mobile');
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
const ctx = await browser.newContext(mobile ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { viewport: { width: +(val('--w') || 1440), height: +(val('--h') || 810) }, deviceScaleFactor: 1, reducedMotion: flag('--reduce') ? 'reduce' : 'no-preference' });
const page = await ctx.newPage();
await page.addInitScript(() => { window.__tourQuality = 'high'; });   // pictures are taken with the glow pass on, however slow software GL is
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('[console]', m.type(), m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto(url, { waitUntil: 'load' });
await page.waitForFunction(() => document.querySelector('.scroll3d.is-ready, .scroll3d--static'), null, { timeout: 120000 }).catch(() => console.log('tour not ready after 120 s'));
const info = await page.evaluate(async () => { const s = await (await fetch('./hero/stops.json')).json(); return s.stops; });
const tag = mobile ? 'm' : 'd';
const points = val('--at') ? val('--at').split(',').map((t) => ({ name: 't' + t, t: +t })) : info.filter((s) => !val('--stops') || val('--stops').split(',').includes(s.name));
for (const s of points) {
  await page.evaluate((t) => { const el = document.querySelector('.scroll3d'); const r = el.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + t * (r.height - innerHeight), behavior: 'instant' }); }, s.t);
  await page.waitForTimeout(1600);
  await page.screenshot({ path: `${out}/${tag}-${s.name}.png` });
  console.log('shot', s.name);
}
if (flag('--full')) { await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(500); await page.screenshot({ path: `${out}/${tag}-full.png`, fullPage: true }); }
await browser.close();
