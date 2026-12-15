// Poster stills, photographed from the real three.js scene so they line up with it exactly: one for every stop of
// the tour, and one for every section of the site, taken from the place in the apartment where that section is read.
//   npm run dev   (in another terminal)
//   node tools/stills.mjs [http://127.0.0.1:5173] [--rooms]      (--rooms: only the sections' stills)
// Writes public/hero/stills/<stop or section>.jpg (16:9) and <name>-m.jpg (phone). Needs playwright and a Chrome.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { chromium, executablePath, toProgress } from './browser.mjs';
const base = process.argv.slice(2).find((a) => !a.startsWith('--')) || 'http://127.0.0.1:5173', roomsOnly = process.argv.includes('--rooms');
const out = path.resolve('public/hero/stills'); fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
for (const [suffix, viewport, scale] of roomsOnly ? [] : [['', { width: 1600, height: 900 }, 1], ['-m', { width: 390, height: 844 }, 2]]) {
  const page = await (await browser.newContext({ viewport, deviceScaleFactor: scale })).newPage();
  await page.addInitScript(() => { window.__tourQuality = 'high'; });   // stills are taken with the glow pass on
  await page.goto(`${base}/scene-test.html`, { waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelector('.scroll3d.is-ready'), null, { timeout: 180000 });
  const stops = await page.evaluate(async () => (await (await fetch('./hero/stops.json')).json()).stops);
  for (const s of stops) {
    await page.evaluate(toProgress, s.t);
    await page.waitForTimeout(2500);
    await save(page, s.name + suffix);
  }
}
// the rooms: the page itself, with everything but the picture hidden, at the middle of each section's stay
for (const [suffix, viewport, scale] of [['', { width: 1600, height: 900 }, 1], ['-m', { width: 390, height: 844 }, 2]]) {
  const page = await (await browser.newContext({ viewport, deviceScaleFactor: scale })).newPage();
  await page.addInitScript(() => { window.__tourQuality = 'high'; });
  await page.goto(`${base}/?debug`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__oddalab?.walk && document.querySelector('.scroll3d.is-ready'), null, { timeout: 180000 });
  await page.addStyleTag({ content: '.site-header, .scenes, .scroll3d__stage > :not(.scroll3d__canvas), body > div[style*="monospace"] { visibility: hidden !important; }' });
  const stays = await page.evaluate(() => window.__oddalab.walk.guide.S.filter((s) => s.el).map((s) => ({ id: s.id, y: (s.arrive + s.depart) / 2 })));
  for (const s of stays) {
    await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), s.y);
    await page.waitForFunction(() => { const w = window.__oddalab; return Math.abs(w.walk.guide.y - scrollY) < 1 && w.tour.progress >= 0.999; }, null, { timeout: 120000 });
    await page.waitForTimeout(2500);
    await save(page, s.id + suffix);
  }
}
await browser.close();
async function save(page, name) {
  const png = path.join(out, `${name}.png`);
  await page.screenshot({ path: png });
  execFileSync('python3', ['-c', 'import sys;from PIL import Image;Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2],quality=80,optimize=True,progressive=True)', png, png.replace(/\.png$/, '.jpg')]);
  fs.rmSync(png);
  console.log('still', name);
}
