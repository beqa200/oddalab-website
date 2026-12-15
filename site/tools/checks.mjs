// Behaviour checks on the built site: tour, the walk-through at its last stop, header, the scenes under the tour, language switch, form,
// static fallback, reduced motion, no script.
//   npm run build && npm run preview   (in another terminal)
//   node tools/checks.mjs [http://127.0.0.1:4173/] [screenshot folder]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium, executablePath } from './browser.mjs';
const url = process.argv[2] || 'http://127.0.0.1:4173/', out = process.argv[3] || path.join(os.tmpdir(), 'oddalab-checks'); fs.mkdirSync(out, { recursive: true });
const gl = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'];
const results = [];
const ok = (name, pass, note = '') => { results.push(`${pass ? 'PASS' : 'FAIL'}  ${name}${note ? '  (' + note + ')' : ''}`); };
async function open(browser, opts = {}, query = '') {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, ...opts });
  const page = await ctx.newPage(); const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('pageerror ' + e.message));
  page.on('requestfailed', (r) => errors.push('failed ' + r.url()));
  page.on('response', (r) => { if (r.status() >= 400) errors.push(r.status() + ' ' + r.url()); });
  await page.goto(url + query, { waitUntil: 'load' });
  return { page, errors, ctx };
}
const innerHeightOf = (page) => page.viewportSize().height;
const ready = (page) => page.waitForFunction(() => document.querySelector('.scroll3d.is-ready, .scroll3d--static'), null, { timeout: 180000 });

// 1. normal load, language, form
let browser = await chromium.launch({ executablePath, args: gl });
{
  const { page, errors } = await open(browser);
  await ready(page);
  ok('3D tour starts (WebGL)', await page.evaluate(() => document.querySelector('.scroll3d').classList.contains('is-ready')));
  ok('no console errors or failed requests', errors.length === 0, errors.slice(0, 3).join(' | '));
  const h = await page.evaluate(() => document.querySelector('.scroll3d').style.height);
  ok('section height set from the timeline', /vh$/.test(h), h);
  // inert panels
  ok('inactive panels are inert', await page.evaluate(() => [...document.querySelectorAll('.scroll3d__panel')].filter((p) => p.hasAttribute('inert')).length === 4));
  // start tour button
  await page.click('[data-goto="around"]'); await page.waitForTimeout(2500);
  ok('"Start tour" travels to the next stop', await page.evaluate(() => document.querySelector('.scroll3d').dataset.stop === 'around'));
  ok('stop list marks the current stop', await page.evaluate(() => document.querySelector('.tour-rail [aria-current]')?.dataset.goto === 'around'));
  ok('rail: ticks sit at the stops of the timeline', await page.evaluate(async () => { const stops = (await (await fetch('./hero/stops.json')).json()).stops; return [...document.querySelectorAll('.tour-rail li')].every((li, i) => Math.abs(parseFloat(li.style.getPropertyValue('--t')) - stops[i].t) < 1e-4); }));
  // the header: its parts float over the tour and come together on one bar once the page moves
  const bar = () => page.evaluate(() => ({ solid: document.querySelector('.site-header').classList.contains('is-solid'), glass: getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity }));
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  // software rendering can hold the page for a second after the jump: wait for the bar to come to rest (ten seconds at most), then read it
  await page.waitForFunction(() => !document.querySelector('.site-header').classList.contains('is-solid') && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '0', null, { timeout: 10000 }).catch(() => {});
  const b0 = await bar();
  // the scenes under the tour: what has not been reached waits, the menu marks the scene being read, renders drift against their light
  const scene = () => page.evaluate(() => ({
    menu: [...document.querySelectorAll('.site-nav__list [aria-current]')].map((a) => a.getAttribute('href')).join(','),
    waiting: [...document.querySelectorAll('[data-reveal]')].filter((e) => !e.classList.contains('is-in')).length,
    v: parseFloat(document.querySelector('#product').style.getPropertyValue('--v')),
  }));
  const s0 = await scene();
  ok('scenes: what has not been reached waits below the tour', s0.waiting === await page.locator('[data-reveal]').count() && s0.waiting > 8, JSON.stringify(s0));
  await page.evaluate(() => { const r = document.querySelector('#product').getBoundingClientRect(); scrollTo({ top: scrollY + r.top + 200, behavior: 'instant' }); }); await page.waitForTimeout(900);
  // the same patience for the bar coming together: under software rendering its 320 ms can take a few seconds
  await page.waitForFunction(() => document.querySelector('.site-header').classList.contains('is-solid') && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '1', null, { timeout: 10000 }).catch(() => {});
  const b1 = await bar(), s1 = await scene();
  ok('header: floats over the tour, one glass bar once the page moves', !b0.solid && b0.glass === '0' && b1.solid && b1.glass === '1', JSON.stringify([b0, b1]));
  ok('header: the menu marks the scene being read', s1.menu === '#product', s1.menu);
  await page.evaluate(() => scrollBy({ top: 260, behavior: 'instant' })); await page.waitForTimeout(500);
  const s2 = await scene();
  ok('scenes: the render drifts against its light as the page moves', Number.isFinite(s1.v) && Number.isFinite(s2.v) && s2.v < s1.v, `${s1.v} then ${s2.v}`);
  await page.click('.site-nav__list a[href="#team"]'); await page.waitForTimeout(1800);
  const landed = await page.evaluate(() => { const h = document.querySelector('#team-h').getBoundingClientRect(), bar = document.querySelector('.site-header__inner').getBoundingClientRect(); return { menu: [...document.querySelectorAll('.site-nav__list [aria-current]')].map((a) => a.getAttribute('href')).join(','), clear: h.top >= bar.bottom && h.bottom < innerHeight }; });
  ok('header: a menu link lands in its own scene, headline clear of the bar', landed.menu === '#team' && landed.clear, JSON.stringify(landed));
  // go down the whole page once: everything settles in, every picture is there
  for (let y = await page.evaluate(() => document.querySelector('#scenes').getBoundingClientRect().top + scrollY - innerHeight), end = await page.evaluate(() => document.documentElement.scrollHeight); y < end; y += 400) { await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y); await page.waitForTimeout(120); }
  await page.waitForTimeout(700);
  const settled = await page.evaluate(() => ({ waiting: [...document.querySelectorAll('[data-reveal]')].filter((e) => !e.classList.contains('is-in') || +getComputedStyle(e).opacity < 1).length, broken: [...document.querySelectorAll('.scenes img')].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.getAttribute('src')).join(',') }));
  ok('scenes: everything has settled in once the page has been read to the end', settled.waiting === 0, JSON.stringify(settled));
  ok('scenes: every render and still is loaded', settled.broken === '', settled.broken);
  const route = async (where) => { await page.evaluate((w) => { const r = document.querySelector('#steps').getBoundingClientRect(); scrollTo({ top: scrollY + (w === 'before' ? r.top - innerHeight : r.bottom - innerHeight * 0.5), behavior: 'instant' }); }, where); await page.waitForTimeout(500); return page.evaluate(() => parseFloat(document.querySelector('#plan-figure').style.getPropertyValue('--route'))); };
  const r0 = await route('before'), r1 = await route('after');
  ok('plan: the route draws as the steps are read', r0 === 0 && r1 === 1, `before ${r0}, after ${r1}`);
  ok('plan: the tile of light stays behind its glass', await page.evaluate(() => { const l = document.querySelector('.plan-stage__light').getBoundingClientRect(), g = document.querySelector('#plan-figure').getBoundingClientRect(); return Math.abs(l.left + l.width * 0.75 - (g.left + g.width / 2)) < 2 && Math.abs(l.top + l.height / 2 - (g.top + g.height / 2)) < 34; }));
  // language
  await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(800);
  ok('header: nothing marked in the menu over the tour', await page.evaluate(() => document.querySelectorAll('.site-nav__list [aria-current]').length === 0));
  await page.click('#lang-switch [data-lang="ka"]'); await page.waitForTimeout(600);
  ok('language switch: Georgian is pressed, English is not', await page.evaluate(() => document.querySelector('#lang-switch').dataset.active === 'ka' && document.querySelector('[data-lang="ka"]').getAttribute('aria-pressed') === 'true' && document.querySelector('[data-lang="en"]').getAttribute('aria-pressed') === 'false' && document.querySelector('#lang-switch').getAttribute('aria-label') === 'ენა'));
  ok('Georgian: html lang and headline', await page.evaluate(() => document.documentElement.lang === 'ka' && document.querySelector('h1').textContent.includes('აშენდება')));
  ok('Georgian: every marked element translated', await page.evaluate(() => [...document.querySelectorAll('[data-i18n]')].every((e) => /[Ⴀ-ჿ]/.test(e.textContent))), await page.evaluate(() => [...document.querySelectorAll('[data-i18n]')].filter((e) => !/[Ⴀ-ჿ]/.test(e.textContent)).map((e) => e.dataset.i18n).join(',')));
  ok('Georgian: no horizontal overflow', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.screenshot({ path: `${out}/ka-hero.png` });
  await page.evaluate(() => document.querySelector('#how').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(700);
  await page.screenshot({ path: `${out}/ka-how.png` });
  // form: empty submit, then filled
  await page.evaluate(() => document.querySelector('#demo').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(500);
  await page.click('#demo-form [type=submit]');
  ok('form: empty submit shows three field errors', await page.evaluate(() => document.querySelectorAll('.field__error:not([hidden])').length === 3));
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${out}/ka-form-errors.png` });
  await page.click('#lang-switch [data-lang="en"]'); await page.waitForTimeout(300);
  ok('English restored, errors follow the language', await page.evaluate(() => document.documentElement.lang === 'en' && document.querySelector('#f-name-err').textContent === 'Enter your name.'));
  await page.fill('#f-name', 'Test Person'); await page.fill('#f-company', 'Test Developments'); await page.fill('#f-email', 'person@example.com');
  await page.click('#demo-form [type=submit]'); await page.waitForTimeout(300);
  ok('form: unconnected preview says the request was not sent', await page.evaluate(() => !document.querySelector('#form-status').hidden && document.querySelector('#form-status-title').textContent === 'Not sent yet'));
  await page.screenshot({ path: `${out}/form-status.png` });
  await page.evaluate(() => document.querySelector('#about').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${out}/about.png` });
  // every width from a small phone to a wide monitor, in both languages: nothing wider than the screen, the pieces of
  // the header neither touch each other nor leave it, the names on the tour bar neither touch nor leave the bar
  {
    const bad = [];
    for (const lang of ['en', 'ka']) {
      await page.setViewportSize({ width: 1440, height: 900 }); await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(200);
      await page.click(`#lang-switch [data-lang="${lang}"]`); await page.waitForTimeout(300);
      for (const w of [320, 360, 390, 414, 480, 600, 640, 720, 721, 768, 820, 860, 960, 1024, 1080, 1081, 1140, 1180, 1200, 1201, 1280, 1320, 1321, 1366, 1440, 1600, 1920, 2560]) {
        await page.setViewportSize({ width: w, height: 900 }); await page.waitForTimeout(150);
        const r = await page.evaluate(() => {
          const cw = document.documentElement.clientWidth, box = (sel) => document.querySelector(sel).getBoundingClientRect();
          const full = getComputedStyle(document.querySelector('.site-nav')).position !== 'fixed';      // the names are in the bar, not in the menu
          const parts = [box('.logo'), ...(full ? [box('.site-nav__list')] : []), box('.site-header__actions')];
          const rail = box('.tour-rail'), names = [...document.querySelectorAll('.tour-rail button span')].map((n) => n.getBoundingClientRect()).filter((n) => n.width > 2);   // on a tall screen the names are hidden
          const unit = box('.unit');
          return { wide: document.documentElement.scrollWidth > cw, out: parts.some((b) => b.left < 8 || b.right > cw - 8), touch: parts.some((b, i) => i > 0 && b.left < parts[i - 1].right + 8),
            names: names.some((n, i) => (i > 0 && n.left < names[i - 1].right + 6) || n.right > rail.right - 8 || n.left < rail.left + 8), card: unit.left < 0 || unit.right > cw };
        });
        if (Object.values(r).some(Boolean)) bad.push(`${lang} ${w}px ${Object.keys(r).filter((k) => r[k]).join('+')}`);
      }
    }
    ok('every width, both languages: nothing wider than the screen, header pieces clear, tour names clear', bad.length === 0, bad.slice(0, 6).join('; '));
    // Georgian labels are long: two fields side by side must keep their boxes level when one label wraps
    await page.setViewportSize({ width: 1100, height: 900 }); await page.waitForTimeout(200);
    ok('form, Georgian: fields side by side stay level', await page.evaluate(() => { const y = (id) => document.getElementById(id).getBoundingClientRect().top; return Math.abs(y('f-name') - y('f-company')) < 1 && Math.abs(y('f-email') - y('f-phone')) < 1; }));
    await page.setViewportSize({ width: 1440, height: 900 }); await page.click('#lang-switch [data-lang="en"]');
  }
  // phone: menu
  const m = await open(browser, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ready(m.page);
  ok('phone: uses the phone camera', await m.page.evaluate(() => document.querySelector('.scroll3d').dataset.camera === 'PhoneCam'), await m.page.evaluate(() => document.querySelector('.scroll3d').dataset.camera));
  // touch: controls are pressed, not read. A press and hold must not select a label, and a tap must not leave a button lit.
  ok('phone: no control label can be selected', await m.page.evaluate(() => {
    const controls = [...document.querySelectorAll('button, .btn, .logo, .site-nav a')];
    document.execCommand('selectAll'); const all = String(getSelection()); getSelection().removeAllRanges();
    return controls.length > 10 && controls.every((e) => [e, ...e.querySelectorAll('*')].every((x) => getComputedStyle(x).userSelect === 'none'))
      && !all.includes(document.querySelector('[data-i18n="hero.btn"]').textContent) && all.includes(document.querySelector('[data-i18n="hero.p"]').textContent.slice(0, 20));
  }));
  {
    const b = await m.page.locator('.scroll3d__panel[data-stop="hero"] .btn--primary').boundingBox();
    await m.page.touchscreen.tap(b.x + b.width * 0.4, b.y + b.height / 2); await m.page.waitForTimeout(1600);
    const t = await m.page.evaluate(() => { const btn = document.querySelector('.scroll3d__panel[data-stop="hero"] .btn--primary'); return { stop: document.querySelector('.scroll3d__panel.is-active')?.dataset.stop, bg: getComputedStyle(btn).backgroundColor, icon: getComputedStyle(btn.querySelector('.icon')).transform, selected: String(getSelection()) }; });
    ok('phone: a tap on Start tour moves the tour and leaves the button as it was', t.stop === 'around' && t.bg === 'rgb(31, 212, 198)' && t.icon === 'none' && t.selected === '', JSON.stringify(t));
    await m.page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await m.page.waitForTimeout(700);
  }
  await m.page.click('#menu-btn'); await m.page.waitForTimeout(300);
  ok('phone: menu opens', await m.page.evaluate(() => document.querySelector('#site-nav').classList.contains('is-open') && document.querySelector('#menu-btn').getAttribute('aria-expanded') === 'true'));
  await m.page.screenshot({ path: `${out}/m-menu.png` });
  ok('phone: no horizontal overflow', await m.page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await m.page.click('#lang-switch [data-lang="ka"]'); await m.page.click('#menu-btn').catch(() => {}); await m.page.waitForTimeout(500);
  await m.page.screenshot({ path: `${out}/m-ka-hero.png` });
  ok('phone, Georgian: no horizontal overflow', await m.page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await m.page.evaluate(() => document.querySelector('#product').scrollIntoView({ behavior: 'instant' })); await m.page.waitForTimeout(900);
  await m.page.screenshot({ path: `${out}/m-ka-product.png`, fullPage: false });
  // the menu must fill the screen wherever the page has been scrolled to, and say where the reader is
  await m.page.click('#menu-btn'); await m.page.waitForTimeout(500);
  ok('phone: menu fills the screen when opened part-way down the page, and marks the scene', await m.page.evaluate(() => { const n = document.querySelector('#site-nav').getBoundingClientRect(); return scrollY > 100 && n.top === 0 && n.left === 0 && Math.abs(n.width - innerWidth) < 1 && Math.abs(n.height - innerHeight) < 1 && getComputedStyle(document.querySelector('#site-nav')).visibility === 'visible' && document.querySelector('.site-nav__list [aria-current]')?.getAttribute('href') === '#product'; }));
  await m.page.screenshot({ path: `${out}/m-ka-menu.png` });
}
// 1b. the walk-through: at the last stop the visitor takes the camera
// (?debug hands the page's tour and walk to the checks, so they can ask the plan whether a place is clear of walls)
const WALK = {
  dataset: (page) => page.evaluate(() => ({ ...document.querySelector('.scroll3d').dataset })),
  at: async (page) => (await page.evaluate(() => document.querySelector('.scroll3d').dataset.walkAt)).split(',').map(Number),
  toStop: (page) => page.evaluate(() => { const s = document.querySelector('.scroll3d'), r = s.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + 0.95643 * (r.height - innerHeight), behavior: 'instant' }); }),
  mode: (page, mode, ms = 30000) => page.waitForFunction((m) => document.querySelector('.scroll3d').dataset.mode === m, mode, { timeout: ms }).then(() => true, () => false),
  // wait for a walk to start (it may be over before we look) and then to end
  still: async (page) => {
    await page.waitForFunction(() => document.querySelector('.scroll3d').dataset.walkMoving === 'yes', null, { timeout: 1500 }).catch(() => {});
    await page.waitForFunction(() => document.querySelector('.scroll3d').dataset.walkMoving === 'no', null, { timeout: 60000 }).catch(() => {});
    await page.waitForTimeout(800);
  },
};
{
  const { page, errors } = await open(browser, {}, '?debug');
  await ready(page);
  await page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 });
  // every place the visitor is at while something happens, and how near to a wall or a piece of furniture the nearest of them was
  const trace = {
    start: () => page.evaluate(() => { window.__trace = []; clearInterval(window.__tracer); window.__tracer = setInterval(() => window.__trace.push(document.querySelector('.scroll3d').dataset.walkAt), 40); }),
    least: () => page.evaluate(() => { clearInterval(window.__tracer); const plan = window.__oddalab.walk.plan; return Math.min(...window.__trace.map((s) => { const [x, z] = s.split(',').map(Number); return plan.clearAt(x, z); })); }),
  };
  const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const start = page.locator('button[data-walk]');
  const atTop = await start.isVisible();
  await WALK.toStop(page); await page.waitForTimeout(2500);
  const offer = await page.evaluate(() => ({ hidden: document.querySelector('button[data-walk]').hidden, demo: getComputedStyle(document.querySelector('.actions__demo')).backgroundColor, more: getComputedStyle(document.querySelector('.actions__more')).display }));
  ok('walk: offered at the last stop of the tour and nowhere before it; the demo button steps back', !atTop && await start.isVisible() && !offer.hidden && offer.demo !== 'rgb(31, 212, 198)' && offer.more === 'none', JSON.stringify({ atTop, ...offer }));
  await page.screenshot({ path: `${out}/walk-offer.png` });
  const y0 = await page.evaluate(() => scrollY);
  await start.click();
  await page.waitForFunction(() => getComputedStyle(document.querySelector('.walk')).opacity === '1', null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(2500);
  const inside = await page.evaluate(() => { const see = (sel) => getComputedStyle(document.querySelector(sel)).visibility, d = document.querySelector('.scroll3d').dataset; return {
    mode: d.mode, room: d.room, header: see('.site-header'), copy: see('.scroll3d__panel[data-stop="inside"] .scroll3d__copy'), rail: see('.tour-rail'), hud: !document.querySelector('.walk').hidden && getComputedStyle(document.querySelector('.walk')).opacity,
    focus: document.activeElement.className, camera: window.__oddalab.tour.view === window.__oddalab.walk.camera, current: document.querySelector('.walk__rooms [aria-current]')?.dataset.room, said: document.querySelector('.walk__status').textContent }; });
  ok('walk: the button hands over the camera; the words, the rail and the header step aside', inside.mode === 'walk' && inside.room === 'entrance' && inside.header === 'hidden' && inside.copy === 'hidden' && inside.rail === 'hidden' && inside.hud === '1' && inside.focus === 'walk__surface' && inside.camera && inside.current === 'entrance' && inside.said === 'Entrance', JSON.stringify(inside));
  await page.screenshot({ path: `${out}/walk-entrance.png` });
  // a drag turns the head (the picture follows the hand), and the same drag back brings the view back
  const a0 = await WALK.at(page);
  await page.mouse.move(700, 400); await page.mouse.down(); await page.mouse.move(400, 400, { steps: 8 }); await page.mouse.up(); await page.waitForTimeout(1200);
  const a1 = await WALK.at(page);
  await page.mouse.move(400, 400); await page.mouse.down(); await page.mouse.move(700, 400, { steps: 8 }); await page.mouse.up(); await page.waitForTimeout(1200);
  const a2 = await WALK.at(page), turned = ((a0[2] - a1[2]) % 360 + 360) % 360;
  ok('walk: a drag turns the head, and the same drag back turns it back', turned > 20 && turned < 50 && Math.abs(a2[2] - a0[2]) <= 2 && far(a0, a1) < 0.01, `${a0[2]} then ${a1[2]} then ${a2[2]} degrees`);
  // a click on the floor walks there, keeping clear of the furniture on the way
  await trace.start(); await page.mouse.click(640, 640); await WALK.still(page);
  const b1 = await WALK.at(page), b1least = await trace.least();
  ok('walk: a click on the floor walks to it', far(a0, b1) > 1.5 && b1least >= 0.15 && await page.evaluate(([x, z]) => window.__oddalab.walk.plan.isOpen(x, z), b1), `from ${a0.slice(0, 2)} to ${b1.slice(0, 2)}, never nearer than ${b1least.toFixed(2)} m to anything`);
  // nothing lets you through: the edge of the apartment at the front door, a table, the glass of the balcony door
  const push = async (x, z, yaw, ms = 3500) => {
    await page.evaluate(([x, z, yaw]) => window.__oddalab.walk.stand(x, z, yaw, 0), [x, z, yaw]); await page.waitForTimeout(300);
    await trace.start(); await page.keyboard.down('ArrowUp'); await page.waitForTimeout(ms); await page.keyboard.up('ArrowUp'); await page.waitForTimeout(800);
    return { least: await trace.least(), end: await WALK.at(page) };
  };
  const door = await push(14.21, -3.6, 0), table = await push(14.4, 3.6, 90), glass = await push(14.0, 5.6, 180);
  ok('walk: the arrow keys walk, and the front door, a table and the glass each stop you',
    door.least >= 0.235 && door.end[1] < -3.75 && door.end[1] > -4.3 && table.least >= 0.235 && table.end[0] < 14.2 && table.end[0] > 13.3 && glass.least >= 0.235 && glass.end[1] > 5.8 && glass.end[1] < 6.25,
    `door ${door.end.slice(0, 2)}, table ${table.end.slice(0, 2)}, glass ${glass.end.slice(0, 2)}, least clearances ${[door, table, glass].map((r) => r.least.toFixed(2))}`);
  // every room has a button; it takes you there through the doorways and says where you are
  const rooms = [];
  for (const id of await page.evaluate(() => window.__oddalab.walk.cfg.rooms.map((r) => r.id))) {
    await trace.start(); await page.click(`.walk__rooms [data-room="${id}"]`); await WALK.still(page);
    const r = await page.evaluate(() => ({ room: document.querySelector('.scroll3d').dataset.room, current: document.querySelector('.walk__rooms [aria-current]')?.dataset.room, said: document.querySelector('.walk__status').textContent, label: document.querySelector('.walk__rooms [aria-current]')?.textContent.trim() }));
    const least = await trace.least();
    if (r.room !== id || r.current !== id || r.said !== r.label || least < 0.15) rooms.push(`${id}: ${JSON.stringify(r)} least ${least.toFixed(2)}`);
    await page.screenshot({ path: `${out}/walk-${id}.png` });
  }
  ok('walk: every room button takes you to its room, through the doorways, and says where you are', rooms.length === 0, rooms.join('; '));
  // the small plan: you are the aqua dot, and a click on the plan walks there
  await page.click('.walk__rooms [data-room="bedroom"]'); await WALK.still(page);
  const dot = await page.evaluate(() => { const c = document.querySelector('.walk__map canvas'), p = window.__oddalab.walk.plan, [x, z] = document.querySelector('.scroll3d').dataset.walkAt.split(',').map(Number);
    return [...c.getContext('2d').getImageData(Math.round((p.x1 - x) / (p.x1 - p.x0) * c.width), Math.round((p.z1 - z) / (p.z1 - p.z0) * c.height), 1, 1).data]; });
  const mapBox = await page.locator('.walk__map canvas').boundingBox();
  await page.mouse.click(mapBox.x + mapBox.width * 0.25, mapBox.y + mapBox.height * 0.45); await WALK.still(page);
  const c1 = await WALK.at(page), want = await page.evaluate(() => { const p = window.__oddalab.walk.plan; return [p.x1 - 0.25 * (p.x1 - p.x0), p.z1 - 0.45 * (p.z1 - p.z0)]; });
  ok('walk: the plan marks where you are, and a click on it walks there', dot[0] < 120 && dot[1] > 150 && dot[2] > 140 && far(c1, want) < 0.6, `dot ${dot}, at ${c1.slice(0, 2)}, wanted ${want.map((v) => v.toFixed(2))}`);
  // the wheel walks; the page under the walk does not move
  await page.mouse.move(700, 400); await page.mouse.wheel(0, -200); await page.waitForTimeout(2500);
  const c2 = await WALK.at(page), y1 = await page.evaluate(() => scrollY);
  ok('walk: the wheel walks, and the page under it stays where it is', far(c1, c2) > 0.2 && Math.abs(y1 - y0) < 2 && (await WALK.dataset(page)).mode === 'walk', `moved ${far(c1, c2).toFixed(2)} m, page at ${y1} (was ${y0})`);
  // out again: Escape from a far room, the button from the door
  await page.keyboard.press('Escape'); const left = await WALK.mode(page, 'tour'); await page.waitForTimeout(1500);
  const after = await page.evaluate(() => ({ hud: document.querySelector('.walk').hidden, header: getComputedStyle(document.querySelector('.site-header')).visibility, copy: getComputedStyle(document.querySelector('.scroll3d__panel[data-stop="inside"] .scroll3d__copy')).visibility,
    focus: document.activeElement.matches('button[data-walk]'), view: window.__oddalab.tour.view, hold: window.__oddalab.tour.hold, y: scrollY, stop: document.querySelector('.scroll3d').dataset.stop, canvas: getComputedStyle(document.querySelector('.scroll3d__canvas')).opacity, inert: document.querySelectorAll('main[inert], .site-header[inert]').length }));
  ok('walk: Escape gives the camera back to the tour, with the page where it was', left && after.hud && after.header === 'visible' && after.copy === 'visible' && after.focus && after.view === null && after.hold === null && Math.abs(after.y - y0) < 2 && after.stop === 'inside' && after.canvas === '1' && after.inert === 0, JSON.stringify(after));
  await page.keyboard.press('Enter'); const again = await WALK.mode(page, 'walk'); await page.waitForTimeout(1500);
  await page.click('.walk__exit'); const back = await WALK.mode(page, 'tour');
  ok('walk: the keyboard starts it too, and "Back to the tour" ends it', again && back);
  // the page moved by something else (the scroll bar, a link): the walk is over
  await start.click(); await WALK.mode(page, 'walk'); await page.waitForTimeout(800);
  await page.evaluate(() => scrollBy({ top: -500, behavior: 'instant' }));
  const away = await WALK.mode(page, 'tour', 8000);
  await WALK.toStop(page); await page.waitForTimeout(1500);
  await start.click(); await WALK.mode(page, 'walk'); await page.waitForTimeout(800);
  await page.click('.walk__demo'); await page.waitForTimeout(2500);
  const form = await page.evaluate(() => ({ mode: document.querySelector('.scroll3d').dataset.mode, hash: location.hash, top: Math.round(document.querySelector('#demo').getBoundingClientRect().top), header: getComputedStyle(document.querySelector('.site-header')).visibility }));
  ok('walk: scrolling away ends it, and its demo button goes to the form', away && form.mode === 'tour' && form.hash === '#demo' && form.top < innerHeightOf(page) && form.header === 'visible', JSON.stringify({ away, ...form }));
  // Georgian, from a small phone to a desktop: the controls stay on screen and clear of each other
  {
    await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await page.waitForTimeout(500);
    await page.click('#lang-switch [data-lang="ka"]'); await WALK.toStop(page); await page.waitForTimeout(1500);
    await start.click(); await WALK.mode(page, 'walk'); await page.waitForTimeout(1200);
    const bad = [];
    for (const [w, h] of [[320, 640], [390, 844], [844, 390], [768, 1024], [1024, 768], [1440, 810], [1920, 1080]]) {
      await page.setViewportSize({ width: w, height: h }); await page.waitForTimeout(700);
      const r = await page.evaluate(() => {
        const box = (sel) => document.querySelector(sel).getBoundingClientRect(), cw = document.documentElement.clientWidth, ch = innerHeight;
        const exit = box('.walk__exit'), demo = box('.walk__demo'), map = box('.walk__map'), rooms = box('.walk__rooms'), hint = box('.walk__hint'), here = box('.walk__rooms [aria-current]');
        return { mode: document.querySelector('.scroll3d').dataset.mode !== 'walk', wide: document.documentElement.scrollWidth > cw, out: [exit, demo, map, rooms, hint].some((b) => b.left < 4 || b.right > cw - 4 || b.top < 4 || b.bottom > ch - 4),
          touch: exit.right > demo.left - 8 || map.top < Math.max(exit.bottom, demo.bottom) + 4 || hint.bottom > rooms.top - 4 || map.bottom > rooms.top - 4, here: here.left < rooms.left || here.right > rooms.right, small: exit.width < 44 || exit.height < 44 };
      });
      if (Object.values(r).some(Boolean)) bad.push(`${w}x${h} ${Object.keys(r).filter((k) => r[k]).join('+')}`);
      if (w === 390) await page.screenshot({ path: `${out}/walk-ka-phone.png` });
    }
    ok('walk, Georgian, every size: its controls stay on screen, clear of each other, and the walk goes on', bad.length === 0, bad.join('; '));
    await page.setViewportSize({ width: 1440, height: 810 });
  }
  ok('walk: no console errors or failed requests', errors.length === 0, errors.slice(0, 3).join(' | '));
}
// 1c. the walk-through on a phone: a tap on the floor walks, a finger turns the head
{
  const { page, ctx } = await open(browser, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ready(page);
  await WALK.toStop(page); await page.waitForTimeout(2500);
  const tap = async (sel) => { const b = await page.locator(sel).boundingBox(); await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2); };
  await tap('button[data-walk]'); const entered = await WALK.mode(page, 'walk'); await page.waitForTimeout(2500);
  const cdp = await ctx.newCDPSession(page), finger = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }] });
  const p0 = await WALK.at(page), y0 = await page.evaluate(() => scrollY);
  await finger('touchStart', 300, 420); for (let i = 1; i <= 8; i++) { await finger('touchMove', 300 - i * 25, 420); await page.waitForTimeout(40); } await finger('touchEnd'); await page.waitForTimeout(1200);
  const p1 = await WALK.at(page);
  await page.touchscreen.tap(190, 560); await WALK.still(page);
  const p2 = await WALK.at(page), turned = ((p0[2] - p1[2]) % 360 + 360) % 360;
  const state = await page.evaluate(() => ({ y: scrollY, selected: String(getSelection()), hint: getComputedStyle(document.querySelector('.walk__hint-touch')).display, mouse: getComputedStyle(document.querySelector('.walk__hint-mouse')).display, wide: document.documentElement.scrollWidth > innerWidth }));
  ok('phone: in the walk a finger turns the head and a tap on the floor walks there; the page does not move', entered && turned > 15 && turned < 60 && Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 0.01 && Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) > 0.8 && Math.abs(state.y - y0) < 2 && state.selected === '' && state.hint !== 'none' && state.mouse === 'none' && !state.wide,
    `turned ${turned} degrees, walked ${Math.hypot(p2[0] - p1[0], p2[1] - p1[1]).toFixed(2)} m, ${JSON.stringify(state)}`);
  await page.screenshot({ path: `${out}/m-walk.png` });
  await tap('.walk__exit');
  ok('phone: the arrow in the corner goes back to the tour', await WALK.mode(page, 'tour'));
  await ctx.close();
}
// 2. reduced motion: the camera cuts from stop to stop
{
  const { page } = await open(browser, { reducedMotion: 'reduce' });
  await ready(page);
  const p = await page.evaluate(async () => {
    const el = document.querySelector('.scroll3d'); const r = el.getBoundingClientRect();
    scrollTo({ top: scrollY + r.top + 0.33 * (r.height - innerHeight), behavior: 'instant' });
    await new Promise((res) => setTimeout(res, 900));
    return getComputedStyle(el).getPropertyValue('--p');
  });
  const stops = await page.evaluate(async () => (await (await fetch('./hero/stops.json')).json()).stops.map((s) => s.t));
  ok('reduced motion: camera rests exactly on a stop', stops.some((t) => Math.abs(t - parseFloat(p)) < 0.001), `p=${p}`);
  ok('reduced motion: nothing waits to settle, nothing drifts, the route is simply drawn', await page.evaluate(() => !document.documentElement.classList.contains('reveals') && [...document.querySelectorAll('[data-reveal]')].every((e) => +getComputedStyle(e).opacity === 1 && getComputedStyle(e).transform === 'none')
    && [...document.querySelectorAll('.scene')].every((e) => e.style.getPropertyValue('--v') === '') && document.querySelector('#plan-figure').style.getPropertyValue('--route') === ''));
  // the walk-through does not travel either: you are at the entrance, then on the balcony
  await WALK.toStop(page); await page.waitForTimeout(1500);
  await page.click('button[data-walk]'); await WALK.mode(page, 'walk');
  await page.evaluate(() => { window.__moved = 0; new MutationObserver(() => { if (document.querySelector('.scroll3d').dataset.walkMoving === 'yes') window.__moved++; }).observe(document.querySelector('.scroll3d'), { attributes: true }); });
  await page.click('.walk__rooms [data-room="balcony"]');
  const there = await page.waitForFunction(() => document.querySelector('.scroll3d').dataset.room === 'balcony', null, { timeout: 8000 }).then(() => true, () => false);
  await page.mouse.click(700, 600); await page.waitForTimeout(1200);
  const cut = await page.evaluate(() => ({ travelled: window.__moved, at: document.querySelector('.scroll3d').dataset.walkAt }));
  await page.keyboard.press('Escape');
  ok('reduced motion: the walk cuts from place to place instead of travelling', there && cut.travelled === 0 && !cut.at.startsWith('13.40,7.40') && await WALK.mode(page, 'tour', 5000), JSON.stringify(cut));
}
await browser.close();
// 3. no WebGL: stacked blocks with stills
browser = await chromium.launch({ executablePath, args: ['--disable-3d-apis', '--disable-gpu', '--no-sandbox'] });
{
  const { page } = await open(browser);
  await ready(page);
  ok('no WebGL: static layout', await page.evaluate(() => document.querySelector('.scroll3d').classList.contains('scroll3d--static')));
  ok('no WebGL: five readable blocks', await page.evaluate(() => [...document.querySelectorAll('.scroll3d__copy')].every((c) => getComputedStyle(c).visibility === 'visible' && +getComputedStyle(c).opacity === 1)));
  ok('no WebGL: no walk on offer, and the demo button leads at the last stop', await page.evaluate(() => document.querySelector('button[data-walk]').hidden && document.querySelector('.walk').hidden && getComputedStyle(document.querySelector('.actions__demo')).backgroundColor === 'rgb(31, 212, 198)' && getComputedStyle(document.querySelector('.actions__more')).display !== 'none'));
  await page.evaluate(() => document.querySelector('[data-stop="plan"]').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/static-plan.png` });
}
// 4. no script at all
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, javaScriptEnabled: false });
  const page = await ctx.newPage(); await page.goto(url, { waitUntil: 'load' });
  ok('no script: all tour copy visible', await page.locator('.scroll3d__copy').count() === 5 && await page.locator('.scroll3d__copy >> visible=true').count() === 5);
  ok('no script: no walk on offer', await page.locator('button[data-walk] >> visible=true').count() === 0 && await page.locator('.walk >> visible=true').count() === 0 && await page.locator('.actions__demo >> visible=true').count() === 1);
  ok('no script: every scene is there and the header keeps its glass', await page.evaluate(() => [...document.querySelectorAll('[data-reveal]')].every((e) => +getComputedStyle(e).opacity === 1) && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '1' && getComputedStyle(document.querySelector('#lang-switch')).display === 'none'));
  await page.screenshot({ path: `${out}/nojs.png` });
}
await browser.close();
console.log(results.join('\n'));
