// Behaviour checks on the built site: the walk, the slabs with the text, the languages, the example card, looking around
// a room, the form, the second page, and what is left without motion, without WebGL and without scripts.
//   npm run build && npm run preview   (in another terminal)
//   npm run checks -- [http://127.0.0.1:4173/] [screenshot folder]
// PARTS=page,phone npm run checks   runs only those parts: page, phone, widths, look, calm, plain, noscript, about.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium, executablePath } from './browser.mjs';
const url = process.argv[2] || 'http://127.0.0.1:4173/', out = process.argv[3] || path.join(os.tmpdir(), 'oddalab-checks'); fs.mkdirSync(out, { recursive: true });
const soft = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'], parts = process.env.PARTS?.split(','), results = [];
const ok = (name, pass, note = '') => { results.push(!!pass); console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${note !== '' && (!pass || typeof note === 'string') ? `  (${typeof note === 'string' ? note : JSON.stringify(note)})` : ''}`); };
const CHAPTERS = ['product', 'floors', 'walk', 'reserve', 'light', 'view', 'how'];
let browser = null;
async function open(where = '?debug', opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, locale: 'en-US', ...opts }), page = await ctx.newPage(), errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); }); page.on('pageerror', (e) => errors.push(String(e))); page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(url + where, { waitUntil: 'load' }); return { page, errors, ctx };
}
const film = (page) => page.waitForFunction(() => document.querySelector('.stage__film canvas.is-on'), null, { timeout: 60000 });
const rest = (page) => page.waitForFunction(() => { const s = window.__story.S; return Math.abs(s.y - scrollY) < 0.2 && Math.abs(s.v) < 1; }, null, { timeout: 30000 });
const to = async (page, id) => { await page.evaluate((id) => { const p = window.__story.parts.find((x) => x.id === id); scrollTo({ top: p ? p.rest : window.__story.S.ask, behavior: 'instant' }); }, id); await page.waitForTimeout(80); await rest(page); };
const inside = (sel) => { const r = document.querySelector(sel).getBoundingClientRect(); return r.top >= 0 && r.left >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1; };
async function part(name, fn, args = soft) {
  if (parts && !parts.includes(name)) return; console.log(`\n${name}`); browser = await chromium.launch({ executablePath, args });
  try { await fn(); } catch (e) { ok(`${name}: ran to the end`, false, String(e).split('\n')[0]); } await browser.close();
}

await part('page', async () => {
  const { page, errors } = await open();
  ok('the headline and the way to the demo are on the first screen, before the film', await page.evaluate(inside, 'h1') && await page.evaluate(inside, '.hero .btn'));
  await film(page); ok('the film takes over from the still', true);
  // the order of the walk is the order of the page, and it never turns back
  const run = await page.evaluate(() => { const s = window.__story, n = 400, U = []; for (let i = 0; i <= n; i++) U.push(s.uAt(i / n * s.S.end)); let back = 0, top = 0; for (let i = 1; i <= n; i++) { back = Math.min(back, U[i] - U[i - 1]); top = Math.max(top, U[i] - U[i - 1]); } return { back, top, from: U[0], to: U[n] }; });
  ok('scrolling moves the walk forward everywhere, without a jump', run.back >= 0 && run.top < 0.012 && run.from === 0 && run.to > 0.999, run);
  for (const id of CHAPTERS) {
    await to(page, id);
    const s = await page.evaluate((id) => { const p = window.__story.parts.find((x) => x.id === id), h = p.el.querySelector('h2').getBoundingClientRect(), bar = document.querySelector('.bar').getBoundingClientRect(), c = document.querySelector('.stage__film canvas'); return { u: window.__story.S.u, want: p.u, head: h.top >= bar.bottom - 2 && h.bottom <= innerHeight && h.left >= 0 && h.right <= innerWidth, alone: window.__story.parts.filter((x) => x.on).length, canvas: c.width > 0 }; }, id);
    ok(`${id}: the text is on the screen and the walk stands at its place`, s.head && Math.abs(s.u - s.want) < 0.004 && s.alone === 1, s);
  }
  // the movement: a flick of the wheel is followed smoothly and settles without swinging back
  await to(page, 'walk'); const trace = await page.evaluate(() => new Promise((done) => { const s = window.__story.S, from = s.y, L = []; scrollTo({ top: scrollY + 240, behavior: 'instant' }); const step = () => { L.push(s.y - from); if (L.length < 4 || Math.abs(s.y - scrollY) > 0.2) requestAnimationFrame(step); else done(L); }; requestAnimationFrame(step); }));
  ok('a wheel step is followed without overshoot', trace.every((v, i) => !i || v >= trace[i - 1] - 0.01) && Math.max(...trace) <= 240.5, `${trace.length} frames`);
  await page.waitForTimeout(600); ok('when nothing moves, nothing is drawn', await page.evaluate(() => new Promise((done) => { const f = window.__story.film(), draw = f.draw; let n = 0; f.draw = (...a) => { n++; return draw.apply(f, a); }; setTimeout(() => { f.draw = draw; done(n < 3); }, 700); })));
  // floors
  await to(page, 'floors'); const line = () => page.evaluate(() => [document.querySelector('.marks__fill').getAttribute('d'), document.querySelector('.marks__tag').textContent]); const a = await line(); await page.click('[data-floor="4"]'); await page.waitForTimeout(200); const b = await line();
  ok('floors: a floor can be chosen, and is marked on the house', a[0]?.length > 20 && b[0] !== a[0] && b[1].includes('Apartment 401') && await page.getAttribute('[data-floor="4"]', 'aria-pressed') === 'true', b[1]);
  // the example card
  await to(page, 'reserve'); await page.click('.unit__btn'); ok('the example card says a request is not yet a reservation', (await page.innerText('.unit__say')).startsWith('Requested, not yet reserved')); await page.click('.unit__btn'); ok('and the request can be taken back', await page.getAttribute('.unit', 'data-state') === 'free');
  // links and keyboard
  await page.click('.bar__nav a[href="#how"]'); await page.waitForTimeout(700); await rest(page); ok('a link in the bar goes to its part', await page.evaluate(() => document.querySelector('#how-h').getBoundingClientRect().top > 0 && window.__story.parts.find((p) => p.id === 'how').on));
  await page.click('.bar__logo'); await page.waitForTimeout(700); await rest(page); ok('the logo goes back to the start', await page.evaluate(() => scrollY === 0));
  await page.keyboard.press('Tab'); for (let i = 0; i < 14 && !(await page.evaluate(() => document.activeElement?.closest('#product'))); i++) await page.keyboard.press('Tab');
  await page.waitForTimeout(900); await rest(page); ok('the keyboard brings its slab along', await page.evaluate(() => { const r = document.activeElement.getBoundingClientRect(); return !!document.activeElement.closest('#product') && r.top >= 0 && r.bottom <= innerHeight && r.left >= 0; }));
  // languages
  await page.click('[data-lang="ka"]'); await page.waitForTimeout(300); const left = await page.evaluate(() => [...document.querySelectorAll('[data-i18n]')].filter((e) => !/[Ⴀ-ჿ]/.test(e.textContent)).map((e) => e.dataset.i18n));
  ok('Georgian: every text is translated', left.length === 0 && await page.getAttribute('html', 'lang') === 'ka', left); await to(page, 'how'); await page.screenshot({ path: `${out}/ka-how.jpg`, type: 'jpeg' });
  // the form
  await to(page, 'demo'); await page.click('#demo-send'); ok('form: an empty one shows three messages', await page.evaluate(() => document.querySelectorAll('.field__error:not([hidden])').length === 3)); await page.click('[data-lang="en"]'); ok('and they follow the language', (await page.innerText('#f-name-err')) === 'Enter your name.');
  await page.fill('#f-name', 'Test Person'); await page.fill('#f-company', 'Test Developments'); await page.fill('#f-email', 'person@example.com'); await page.click('#demo-send'); await page.waitForTimeout(200); ok('form: it says plainly that this preview sends nothing', (await page.innerText('#form-status-title')) === 'Not sent yet'); await page.screenshot({ path: `${out}/form.jpg`, type: 'jpeg' });
  ok('no errors and no missing files', errors.length === 0, errors.slice(0, 3));
});

await part('phone', async () => {
  const { page, errors } = await open('?debug', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: 'ka-GE' }); ok('first screen: headline and demo button', await page.evaluate(inside, 'h1') && await page.evaluate(inside, '.hero .btn')); await film(page);
  ok('an upright screen gets the upright film', await page.evaluate(() => window.__story.film().base.includes('/tall/')));
  for (const id of CHAPTERS) { await to(page, id); const s = await page.evaluate((id) => { const p = window.__story.parts.find((x) => x.id === id), r = p.slab.getBoundingClientRect(), h = p.el.querySelector('h2').getBoundingClientRect(); return { free: Math.round(r.top / innerHeight * 100), head: h.top > 60 && h.bottom < innerHeight, wide: document.documentElement.scrollWidth <= innerWidth }; }, id); ok(`${id}: the text is there and the picture keeps its share`, s.head && s.wide && s.free >= 15, s); }
  await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(300); await rest(page); await page.tap('.menu-btn'); ok('the menu opens', await page.isVisible('#site-menu a[href="about.html#contact"]')); await page.keyboard.press('Escape'); ok('and closes', !(await page.isVisible('#site-menu a[href="about.html#contact"]')));
  ok('no errors and no missing files', errors.length === 0, errors.slice(0, 3));
});

await part('widths', async () => {
  for (const file of ['', 'about.html']) {
    const { page, ctx } = await open(file, { reducedMotion: 'reduce' }), bad = [];
    for (const l of ['en', 'ka']) { await page.setViewportSize({ width: 1440, height: 900 }); await page.click(`[data-lang="${l}"]`); for (const w of [320, 360, 390, 480, 600, 768, 900, 1024, 1100, 1180, 1280, 1366, 1440, 1920, 2560]) { await page.setViewportSize({ width: w, height: 900 }); await page.waitForTimeout(60);
      const r = await page.evaluate(() => { const W = document.documentElement.clientWidth, P = ['.bar__logo', '.bar__nav', '.bar__end'].map((s) => document.querySelector(s)).filter((e) => getComputedStyle(e).position !== 'absolute' && getComputedStyle(e).position !== 'fixed' && getComputedStyle(e).visibility !== 'hidden' && e.offsetWidth).map((e) => e.getBoundingClientRect()); return { wide: document.documentElement.scrollWidth > W, touch: P.some((b, i) => i && b.left < P[i - 1].right), out: P.some((b) => b.left < 0 || b.right > W) }; });
      if (r.wide || r.touch || r.out) bad.push(`${l} ${w} ${Object.keys(r).filter((k) => r[k])}`); } }
    ok(`${file || 'main page'}: fits every width from 320 to 2560, in both languages`, bad.length === 0, bad); await ctx.close();
  }
});

await part('look', async () => {
  const { page, errors } = await open(); await film(page); await to(page, 'walk'); await page.click('[data-look="living"]'); await page.waitForFunction(() => window.__look?.V.tex, null, { timeout: 30000 }); ok('the room opens, and the page behind it rests', await page.evaluate(() => document.querySelector('main').inert && document.activeElement.closest('.look') !== null));
  const yaw = () => page.evaluate(() => window.__look.V.yaw); const a = await yaw(); await page.mouse.move(700, 300); await page.mouse.down(); await page.mouse.move(400, 320, { steps: 6 }); await page.waitForTimeout(150); await page.mouse.up(); const b = await yaw(); ok('dragging turns the head', b - a > 0.3, `${(b - a).toFixed(2)} rad`);
  await page.click('.look [data-room="kitchen"]'); await page.waitForFunction(() => window.__look.V.room === 'kitchen', null, { timeout: 30000 }); ok('one can go to the next room', true); await page.click('.look__light'); await page.waitForFunction(() => window.__look.V.evening, null, { timeout: 30000 }); ok('and turn day into evening', (await page.innerText('.look__light')).trim() === 'Evening');
  await page.keyboard.press('Escape'); await page.waitForTimeout(600); ok('Escape goes back to the same place on the page', await page.evaluate(() => document.querySelector('.look').hidden && !document.querySelector('main').inert && document.activeElement.dataset.look === 'living')); ok('no errors and no missing files', errors.length === 0, errors.slice(0, 3));
});

async function standing(name, opts, args) {
  await part(name, async () => { const { page } = await open('', opts); await page.waitForFunction(() => document.documentElement.classList.contains('is-still'), null, { timeout: 30000 }); ok('the page stands still, with no canvas', await page.evaluate(() => !document.querySelector('.stage canvas')));
    for (const id of ['walk', 'how']) { await page.evaluate((id) => document.getElementById(id).scrollIntoView({ block: 'center', behavior: 'instant' }), id); await page.waitForFunction(() => [...document.querySelectorAll('.still.is-on')].some((i) => i.complete && i.naturalWidth), null, { timeout: 10000 }); ok(`${id}: text and its picture are there`, await page.isVisible(`#${id} h2`)); } await page.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg' }); }, args);
}
await standing('calm', { reducedMotion: 'reduce' }, soft);
await standing('plain', {}, ['--no-sandbox', '--disable-gpu', '--disable-software-rasterizer', '--disable-3d-apis']);
await part('noscript', async () => { const { page } = await open('', { javaScriptEnabled: false }); const seen = []; for (const id of CHAPTERS) seen.push(await page.isVisible(`#${id} h2`)); ok('without scripts every part can be read', seen.every(Boolean), seen); });
await part('about', async () => { const { page, errors } = await open('about.html'); for (const id of ['team', 'about', 'contact']) { await page.evaluate((id) => document.getElementById(id).scrollIntoView({ behavior: 'instant' }), id); ok(`${id}: is there`, await page.isVisible(`#${id} h2, #${id} h1`)); } ok('it leads back to the request form', await page.locator('a[href*="#demo"]').count() > 0); ok('no errors and no missing files', errors.length === 0, errors.slice(0, 3)); });

console.log(`\n${results.filter(Boolean).length} of ${results.length} checks passed. Pictures in ${out}`); process.exit(results.every(Boolean) ? 0 : 1);
