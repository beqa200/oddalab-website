// Pictures of the whole page for review: the tour at each stop, then every section in its room.
//   node tools/pageshots.mjs <url> <outDir> [--mobile] [--ka] [--lite] [--only tour|sections]
import fs from 'node:fs';
import { chromium, executablePath, toProgress } from './browser.mjs';
const [url, out = '/tmp/pageshots', ...rest] = process.argv.slice(2);
const flag = (n) => rest.includes(n), val = (n) => (rest.includes(n) ? rest[rest.indexOf(n) + 1] : null);
const mobile = flag('--mobile'), only = val('--only');
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
const ctx = await browser.newContext(mobile ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { viewport: { width: +(val('--w') || 1440), height: +(val('--h') || 900) }, deviceScaleFactor: 1 });
const page = await ctx.newPage();
await page.addInitScript(([ka, lite]) => { window.__tourQuality = lite ? 'lite' : 'high'; try { localStorage.setItem('oddalab.lang', ka ? 'ka' : 'en'); } catch {} }, [flag('--ka'), flag('--lite')]);
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text(), m.location().url || ''); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('response', (r) => { if (r.status() >= 400) console.log('[http]', r.status(), r.url()); });
await page.goto(url, { waitUntil: 'load' });
await page.waitForFunction(() => document.querySelector('.scroll3d.is-ready, .scroll3d--static'), null, { timeout: 120000 }).catch(() => console.log('tour not ready after 120 s'));
const tag = (mobile ? 'm' : 'd') + (flag('--ka') ? '-ka' : '');
if (only !== 'sections') {
  const stops = await page.evaluate(async () => (await (await fetch('./hero/stops.json')).json()).stops);
  for (const s of stops) {
    await page.evaluate(toProgress, s.t);
    await page.waitForTimeout(1500);
    await page.screenshot({ path: `${out}/${tag}-tour-${s.name}.png` });
  }
}
if (only !== 'tour') {
  // each section where it is read: its glass a little under the bar, the page's walk come to rest in its room
  const rest = async () => { let last = ''; for (let i = 0; i < 60; i++) { await page.waitForTimeout(400); const now = await page.evaluate(() => `${document.querySelector('.scroll3d').dataset.guideAt}|${scrollY}`); if (now === last) return; last = now; } };
  for (const id of ['product', 'how', 'team', 'about', 'demo']) {
    await page.evaluate((id) => { const p = document.querySelector(`#${id} .scene__panel`) || document.getElementById(id); scrollTo({ top: scrollY + p.getBoundingClientRect().top - innerHeight * 0.14, behavior: 'instant' }); }, id);
    await rest();
    await page.screenshot({ path: `${out}/${tag}-${id}.png` });
    const h = await page.evaluate((id) => (document.querySelector(`#${id} .scene__panel`) || document.getElementById(id)).getBoundingClientRect().height, id);
    if (h > innerHeightOf(page) * 0.9) { await page.mouse.wheel(0, Math.min(h - 200, innerHeightOf(page) * 0.8)); await rest(); await page.screenshot({ path: `${out}/${tag}-${id}-2.png` }); }
  }
  await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
  await rest();
  await page.screenshot({ path: `${out}/${tag}-footer.png` });
}
function innerHeightOf(p) { return p.viewportSize().height; }
await browser.close();
console.log('done', tag);
