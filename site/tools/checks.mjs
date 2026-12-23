// Behaviour checks on the built site: the walk, the slabs with the text, the languages, the example card, walking
// by oneself, the form, the second page, and what is left without motion, without WebGL and without scripts.
//   npm run build && npm run preview   (in another terminal)
//   npm run checks -- [http://127.0.0.1:4173/] [screenshot folder]
// PARTS=page,phone npm run checks   runs only those parts: page, phone, widths, visit, evening, calm, plain, noscript, about.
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
  // on a slow machine the picture gets coarser; the canvas may never be left empty by that
  await page.evaluate(() => { const f = window.__story.film(), draw = f.draw; let w = f.canvas.width; window.__empty = 0; f.draw = (...a) => { const r = draw.apply(f, a); w = f.canvas.width; return r; }; (function look() { requestAnimationFrame(() => setTimeout(() => { if (f.canvas.width !== w) window.__empty++; look(); })); })(); });
  for (const id of CHAPTERS) {
    await to(page, id);
    const s = await page.evaluate((id) => { const p = window.__story.parts.find((x) => x.id === id), h = p.el.querySelector('h2').getBoundingClientRect(), bar = document.querySelector('.bar').getBoundingClientRect(), c = document.querySelector('.stage__film canvas'); return { u: window.__story.S.u, want: p.u, head: h.top >= bar.bottom - 2 && h.bottom <= innerHeight && h.left >= 0 && h.right <= innerWidth, alone: window.__story.parts.filter((x) => x.on).length, canvas: c.width > 0 }; }, id);
    ok(`${id}: the text is on the screen and the walk stands at its place`, s.head && Math.abs(s.u - s.want) < 0.004 && s.alone === 1, s);
  }
  // the movement: a flick of the wheel is followed smoothly and settles without swinging back
  await to(page, 'walk'); const trace = await page.evaluate(() => new Promise((done) => { const s = window.__story.S, from = s.y, L = []; scrollTo({ top: scrollY + 240, behavior: 'instant' }); const step = () => { L.push(s.y - from); if (L.length < 4 || Math.abs(s.y - scrollY) > 0.2) requestAnimationFrame(step); else done(L); }; requestAnimationFrame(step); }));
  ok('a wheel step is followed without overshoot', trace.every((v, i) => !i || v >= trace[i - 1] - 0.01) && Math.max(...trace) <= 240.5, `${trace.length} frames`);
  await page.waitForTimeout(600); ok('when nothing moves, nothing is drawn', await page.evaluate(() => new Promise((done) => { const f = window.__story.film(), draw = f.draw; let n = 0; f.draw = (...a) => { n++; return draw.apply(f, a); }; setTimeout(() => { f.draw = draw; done(n < 3); }, 700); })));
  const gone = await page.evaluate(() => [window.__empty, window.__story.S.scale]); ok('the picture never goes black when it gets coarser', gone[0] === 0, `scale ${gone[1].toFixed(2)}, ${gone[0]} empty frames`);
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

await part('visit', async () => {
  const { page, errors } = await open('?debug', { viewport: { width: 960, height: 540 }, screen: { width: 1280, height: 800 } }); await film(page); await to(page, 'walk'); await page.click('#walk [data-look="living"]'); await page.waitForFunction(() => window.__visit && document.querySelector('.look.is-in'), null, { timeout: 40000 });
  ok('one can go in by oneself, and the page behind rests', await page.evaluate(() => document.querySelector('main').inert && document.activeElement.closest('.look') !== null));
  const see = (f, arg) => page.evaluate(f, arg), yaw = () => see(() => window.__visit.V.yaw), info = await see(async () => (await fetch('film/places/places.json')).json()), there = (n) => page.waitForFunction((n) => { const V = window.__visit.V; return V.at === n && V.way.length === 1; }, n, { timeout: 90000 });
  const a = await yaw(); await page.mouse.move(600, 220); await page.mouse.down(); await page.mouse.move(300, 240, { steps: 6 }); await page.waitForTimeout(150); await page.mouse.up(); const b = await yaw(); ok('dragging turns the head', b - a > 0.3, `${(b - a).toFixed(2)} rad`);
  // look towards the next place, and click on its floor
  const spot = await see(([[x, y], floor]) => { const v = window.__visit, V = v.V, dx = x - V.eye[0], dy = y - V.eye[1]; V.yaw = Math.atan2(dx, dy); V.pitch = -0.4; V.vy = V.vp = 0; v.wake(); const f = Math.hypot(dx, dy), z = floor - V.eye[2], c = Math.cos(V.pitch), s = Math.sin(V.pitch); return [innerWidth / 2, innerHeight * (0.5 - (z * c - f * s) / (f * c + z * s) / V.ty / 2)]; }, [info.at.step, info.floor]);
  await page.waitForTimeout(500); await see(() => { const V = window.__visit.V; let last = null; window.__path = []; (function log() { const e = [...V.eye]; if (last) window.__path.push(Math.hypot(e[0] - last[0], e[1] - last[1])); last = e; requestAnimationFrame(log); })(); });
  await page.mouse.click(...spot); await there('step'); const path = await see(() => window.__path); ok('a click on the floor walks there', true); ok('without a jump on the way', Math.max(...path) < 0.16 && path.filter((d) => d > 0).length > 8, `longest step ${(Math.max(...path) * 100).toFixed(0)} cm in ${path.filter((d) => d > 0).length} frames`);
  await see(([x, y]) => { const v = window.__visit, V = v.V; V.yaw = Math.atan2(x - V.eye[0], y - V.eye[1]); V.pitch = -0.05; v.wake(); }, info.at.terrace); await page.keyboard.down('ArrowUp'); await page.waitForFunction(() => window.__visit.V.way.length > 1, null, { timeout: 20000 }); await page.keyboard.up('ArrowUp'); await there('terrace'); ok('the arrow up walks forward', true);
  ok('the room one is in is named', await see(() => document.querySelector('.look [data-room="terrace"]').getAttribute('aria-pressed') === 'true' && document.querySelector('.look [role="status"]').textContent !== ''));
  // the long way through the rooms, on which one picture does not come at the first try
  let lost = 0; await page.route('**/kitchen-day/b2.avif', (r) => (lost++ ? r.continue() : r.abort()));
  await page.click('.look [data-room="kitchen"]'); await there('kitchen'); ok('a room button walks the whole way to that room', true); ok('and a picture that was lost on the way is asked for again', lost > 1, `${lost} requests`); await page.waitForFunction(() => Math.abs(window.__visit.V.vy) < 0.01 && window.__visit.V.face === null, null, { timeout: 20000 }); await page.screenshot({ path: `${out}/visit-kitchen.png` });
  await page.keyboard.press('Escape'); await page.waitForTimeout(600); const back = (y) => see((y) => document.querySelector('.look').hidden && !document.querySelector('main').inert && document.activeElement.dataset.look === 'living' && Math.abs(scrollY - y) < 2, y), y = await see(() => scrollY); ok('Escape goes back to the same place on the page', await back(y));
  for (const [name, out] of [['the cross', () => page.click('.look__close')], ['the back button of the browser', () => page.goBack()]]) { await page.click('#walk [data-look="living"]'); await page.waitForSelector('.look.is-in', { timeout: 40000 }); await page.waitForTimeout(700); await out(); await page.waitForTimeout(700); ok(`so does ${name}`, await back(y) && page.url().startsWith(url)); }
  const others = errors.filter((e) => !e.includes('net::ERR_FAILED')); ok('no errors and no missing files', others.length === 0, others.slice(0, 3));
});

await part('evening', async () => {
  const { page, errors } = await open('?debug', { viewport: { width: 960, height: 540 }, screen: { width: 1280, height: 800 } }); await film(page); await to(page, 'light'); await page.click('#light [data-look]'); await page.waitForFunction(() => window.__visit && document.querySelector('.look.is-in'), null, { timeout: 40000 });
  const V = () => page.evaluate(() => { const V = window.__visit.V; return { at: V.at, evening: V.evening, on: document.querySelector('.look__light').getAttribute('aria-pressed') === 'true', way: V.way.length }; }), a = await V(); ok('from the part about light one steps into the bedroom in the evening', a.at === 'bedroom' && a.evening && a.on, a);
  await page.evaluate(() => { const V = window.__visit.V; let last = 0; window.__back = 0; (function log() { if (V.way.length > 1) { window.__back = Math.max(window.__back, last - V.s); last = V.s; } requestAnimationFrame(log); })(); });
  await page.click('.look [data-room="terrace"]'); await page.waitForFunction(() => window.__visit.V.at === 'terrace' && window.__visit.V.way.length === 1, null, { timeout: 90000 }); const b = await V(); ok('and it stays evening on the way through the rooms', b.evening && b.on, b); const thrown = await page.evaluate(() => window.__back); ok('the longest way goes on without being thrown back', thrown < 0.001, `${thrown.toFixed(2)} m`);
  await page.click('.look__light'); await page.waitForFunction(() => !window.__visit.V.evening, null, { timeout: 30000 }); const c = await V(); ok('the switch brings back the day in the same place', c.at === 'terrace' && !c.on, c); await page.screenshot({ path: `${out}/evening-day.jpg`, type: 'jpeg' });
  await page.evaluate(() => { const V = window.__visit.V; V.yaw = -1.571; V.face = null; }); await page.mouse.move(480, 200); for (let i = 0; i < 40 && (await V()).way < 2; i++) { await page.mouse.wheel(0, 100); await page.waitForTimeout(60); } await page.waitForFunction(() => window.__visit.V.at !== 'terrace' && window.__visit.V.way.length === 1, null, { timeout: 60000 }); const d = await V(); ok('the wheel walks on, as it does on the page', d.at === 'rail2' || d.at === 'rail3', d.at); ok('no errors and no missing files', errors.length === 0, errors.slice(0, 3));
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
