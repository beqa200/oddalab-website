// Poster stills for the scroll tour, photographed from the real three.js scene so they line up with it exactly.
//   npm run dev   (in another terminal)
//   node tools/stills.mjs [http://127.0.0.1:5173]
// Writes public/hero/stills/<stop>.jpg (16:9) and <stop>-m.jpg (phone). Needs playwright and a Chrome.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { chromium, executablePath } from './browser.mjs';
const base = process.argv[2] || 'http://127.0.0.1:5173';
const out = path.resolve('public/hero/stills'); fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
for (const [suffix, viewport, scale] of [['', { width: 1600, height: 900 }, 1], ['-m', { width: 390, height: 844 }, 2]]) {
  const page = await (await browser.newContext({ viewport, deviceScaleFactor: scale })).newPage();
  await page.addInitScript(() => { window.__tourQuality = 'high'; });   // stills are taken with the glow pass on
  await page.goto(`${base}/scene-test.html`, { waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelector('.scroll3d.is-ready'), null, { timeout: 180000 });
  const stops = await page.evaluate(async () => (await (await fetch('./hero/stops.json')).json()).stops);
  for (const s of stops) {
    await page.evaluate((t) => { const el = document.querySelector('.scroll3d'); const r = el.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + t * (r.height - innerHeight), behavior: 'instant' }); }, s.t);
    await page.waitForTimeout(2500);
    const png = path.join(out, `${s.name}${suffix}.png`);
    await page.screenshot({ path: png });
    execFileSync('python3', ['-c', 'import sys;from PIL import Image;Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2],quality=80,optimize=True,progressive=True)', png, png.replace(/\.png$/, '.jpg')]);
    fs.rmSync(png);
    console.log('still', s.name + suffix);
  }
}
await browser.close();
