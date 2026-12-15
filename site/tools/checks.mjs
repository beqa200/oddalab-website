// Behaviour checks on the built site: the tour, the walk through the rooms that the page leads after it (every section
// of the site read in one of them), walking freely, header, language switch, form, static fallback, reduced motion,
// no script.
//   npm run build && npm run preview   (in another terminal)
//   node tools/checks.mjs [http://127.0.0.1:4173/] [screenshot folder]
// PARTS=rooms,static node tools/checks.mjs ...   runs only those parts (page, walk, walk-phone, rooms, rooms-link,
// rooms-phone, calm, static, noscript), which helps while one of them is being fixed.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium, executablePath, toProgress } from './browser.mjs';
const url = process.argv[2] || 'http://127.0.0.1:4173/', out = process.argv[3] || path.join(os.tmpdir(), 'oddalab-checks'); fs.mkdirSync(out, { recursive: true });
const gl = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'];
const results = [];
const parts = process.env.PARTS ? process.env.PARTS.split(',') : null, part = (name) => !parts || parts.includes(name);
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
if (part('page')) {
  const { page, errors } = await open(browser);
  await ready(page);
  ok('3D tour starts (WebGL)', await page.evaluate(() => document.querySelector('.scroll3d').classList.contains('is-ready')));
  ok('no console errors or failed requests', errors.length === 0, errors.slice(0, 3).join(' | '));
  const h = await page.evaluate(() => { const t = document.querySelector('.scroll3d__track'); return `${t.style.height} ${Math.round(t.offsetHeight / innerHeight * 100)}`; });
  ok('the track of the tour gets its height from the timeline', /^7\d\d(\.\d+)?vh 7\d\d$/.test(h), h);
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
  // the sections: what has not been reached waits, the menu marks the section being read
  const scene = () => page.evaluate(() => ({
    menu: [...document.querySelectorAll('.site-nav__list [aria-current]')].map((a) => a.getAttribute('href')).join(','),
    waiting: [...document.querySelectorAll('[data-reveal]')].filter((e) => !e.classList.contains('is-in')).length,
  }));
  const s0 = await scene();
  ok('sections: what has not been reached waits', s0.waiting === await page.locator('[data-reveal]').count() && s0.waiting > 5, JSON.stringify(s0));
  await page.evaluate(() => { const r = document.querySelector('#product').getBoundingClientRect(); scrollTo({ top: scrollY + r.top + 200, behavior: 'instant' }); }); await page.waitForTimeout(900);
  // the same patience for the bar coming together: under software rendering its 320 ms can take a few seconds
  await page.waitForFunction(() => document.querySelector('.site-header').classList.contains('is-solid') && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '1', null, { timeout: 10000 }).catch(() => {});
  const b1 = await bar(), s1 = await scene();
  ok('header: floats over the tour, one glass bar once the page moves', !b0.solid && b0.glass === '0' && b1.solid && b1.glass === '1', JSON.stringify([b0, b1]));
  ok('header: the menu marks the section being read', s1.menu === '#product', s1.menu);
  await page.click('.site-nav__list a[href="#team"]'); await page.waitForTimeout(1800);
  const landed = await page.evaluate(() => { const h = document.querySelector('#team-h').getBoundingClientRect(), bar = document.querySelector('.site-header__inner').getBoundingClientRect(); return { menu: [...document.querySelectorAll('.site-nav__list [aria-current]')].map((a) => a.getAttribute('href')).join(','), clear: h.top >= bar.bottom && h.bottom < innerHeight }; });
  ok('header: a menu link lands in its own section, headline clear of the bar', landed.menu === '#team' && landed.clear, JSON.stringify(landed));
  // go down the whole page once: everything settles in, every picture is there
  for (let y = await page.evaluate(() => document.querySelector('#scenes').getBoundingClientRect().top + scrollY - innerHeight), end = await page.evaluate(() => document.documentElement.scrollHeight); y < end; y += 400) { await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y); await page.waitForTimeout(120); }
  await page.waitForTimeout(700);
  const settled = await page.evaluate(() => ({ waiting: [...document.querySelectorAll('[data-reveal]')].filter((e) => !e.classList.contains('is-in') || +getComputedStyle(e).opacity < 1).length, stills: performance.getEntriesByType('resource').filter((r) => /stills\/(product|how|team|about|demo)/.test(r.name)).length }));
  ok('sections: everything has settled in once the page has been read to the end', settled.waiting === 0, JSON.stringify(settled));
  ok('sections: with the 3D running, the stills of the rooms are not downloaded', settled.stills === 0, String(settled.stills));
  const route = async (where) => { await page.evaluate((w) => { const r = document.querySelector('#steps').getBoundingClientRect(); scrollTo({ top: scrollY + (w === 'before' ? r.top - innerHeight : r.bottom - innerHeight * 0.5), behavior: 'instant' }); }, where); await page.waitForTimeout(500); return page.evaluate(() => parseFloat(document.querySelector('#plan-figure').style.getPropertyValue('--route'))); };
  const r0 = await route('before'), r1 = await route('after');
  ok('plan: the route draws as the steps are read', r0 === 0 && r1 === 1, `before ${r0}, after ${r1}`);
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
          const unit = box('.unit'), glass = [...document.querySelectorAll('.scene__panel, .scene__card')].map((g) => g.getBoundingClientRect());
          return { wide: document.documentElement.scrollWidth > cw, glass: glass.some((g) => g.width < 200 || g.left < 0 || g.right > cw + 0.5), out: parts.some((b) => b.left < 8 || b.right > cw - 8), touch: parts.some((b, i) => i > 0 && b.left < parts[i - 1].right + 8),
            names: names.some((n, i) => (i > 0 && n.left < names[i - 1].right + 6) || n.right > rail.right - 8 || n.left < rail.left + 8), card: unit.left < 0 || unit.right > cw };
        });
        if (Object.values(r).some(Boolean)) bad.push(`${lang} ${w}px ${Object.keys(r).filter((k) => r[k]).join('+')}`);
      }
    }
    ok('every width, both languages: nothing wider than the screen, header pieces clear, tour names clear, every glass on screen', bad.length === 0, bad.slice(0, 6).join('; '));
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
  ok('phone: menu fills the screen when opened part-way down the page, and marks the section', await m.page.evaluate(() => { const n = document.querySelector('#site-nav').getBoundingClientRect(); return scrollY > 100 && n.top === 0 && n.left === 0 && Math.abs(n.width - innerWidth) < 1 && Math.abs(n.height - innerHeight) < 1 && getComputedStyle(document.querySelector('#site-nav')).visibility === 'visible' && document.querySelector('.site-nav__list [aria-current]')?.getAttribute('href') === '#product'; }));
  await m.page.screenshot({ path: `${out}/m-ka-menu.png` });
}
// 1b. walking freely: at the last stop the visitor takes the camera
// (?debug hands the page's tour and walk to the checks, so they can ask the plan whether a place is clear of walls)
const WALK = {
  dataset: (page) => page.evaluate(() => ({ ...document.querySelector('.scroll3d').dataset })),
  at: async (page) => (await page.evaluate(() => document.querySelector('.scroll3d').dataset.walkAt)).split(',').map(Number),
  toStop: (page) => page.evaluate(toProgress, 0.95643),
  mode: (page, mode, ms = 30000) => page.waitForFunction((m) => document.querySelector('.scroll3d').dataset.mode === m, mode, { timeout: ms }).then(() => true, () => false),
  // wait for a walk to start (it may be over before we look) and then to end
  still: async (page) => {
    await page.waitForFunction(() => document.querySelector('.scroll3d').dataset.walkMoving === 'yes', null, { timeout: 1500 }).catch(() => {});
    await page.waitForFunction(() => document.querySelector('.scroll3d').dataset.walkMoving === 'no', null, { timeout: 60000 }).catch(() => {});
    await page.waitForTimeout(800);
  },
};
if (part('walk')) {
  const { page, errors } = await open(browser, {}, '?debug');
  await ready(page);
  await page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 });
  // every place the visitor is at while something happens, and how near to a wall or a piece of furniture the nearest of them was
  const trace = {
    start: () => page.evaluate(() => { window.__trace = []; clearInterval(window.__tracer); window.__tracer = setInterval(() => window.__trace.push(document.querySelector('.scroll3d').dataset.walkAt), 40); }),
    least: () => page.evaluate(() => { clearInterval(window.__tracer); const plan = window.__oddalab.walk.plan; return Math.min(...window.__trace.map((s) => { const [x, z] = s.split(',').map(Number); return plan.clearAt(x, z); })); }),
  };
  const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const start = page.locator('.scroll3d__panel button[data-walk]');
  const atTop = await start.isVisible();
  await WALK.toStop(page); await start.waitFor({ state: 'visible', timeout: 60000 }).catch(() => {}); await page.waitForTimeout(1200);   // the camera glides to the stop: wait for it to arrive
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
if (part('walk-phone')) {
  const { page, ctx } = await open(browser, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ready(page);
  await WALK.toStop(page); await page.waitForTimeout(2500);
  const tap = async (sel) => { const b = await page.locator(sel).boundingBox(); await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2); };
  await tap('.scroll3d__panel button[data-walk]'); const entered = await WALK.mode(page, 'walk'); await page.waitForTimeout(2500);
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
// 1d. the rooms: from the last stop on, the page itself walks through the apartment, and every section of the site
// is read in one of its rooms
const ROOMS = {
  // the view follows the page a little behind it: wait until it has caught up
  rest: (page) => page.waitForFunction(() => { const w = window.__oddalab; return Math.abs(w.walk.guide.y - scrollY) < 1 && (w.tour.progress >= 0.999 || scrollY < w.walk.guide.S[0].depart || matchMedia('(prefers-reduced-motion: reduce)').matches); }, null, { timeout: 90000 }).then(() => page.waitForTimeout(400), () => {}),
  to: async (page, y) => { await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y); await ROOMS.rest(page); },
  stays: (page) => page.evaluate(() => window.__oddalab.walk.guide.S.map((s) => ({ id: s.id, x: s.x, z: s.z, arrive: s.arrive, depart: s.depart, shift: s.shift, room: s.label?.textContent.trim() || '' }))),
  now: (page) => page.evaluate(() => { const s = document.querySelector('.scroll3d'), w = window.__oddalab, [x, z, yaw] = (s.dataset.guideAt || '0,0,0').split(',').map(Number), see = (sel) => getComputedStyle(document.querySelector(sel)).visibility;
    return { x, z, yaw, scene: s.dataset.scene || '', rooms: s.classList.contains('in-rooms'), view: w.tour.view === w.walk.camera, offset: w.walk.camera.view?.enabled ? Math.round(w.walk.camera.view.offsetX) : 0, open: w.walk.plan.isOpen(x, z),
      copy: see('.scroll3d__panel[data-stop="inside"] .scroll3d__copy'), rail: see('.tour-rail'), solid: document.querySelector('.site-header').classList.contains('is-solid'), menu: document.querySelector('.site-nav__list [aria-current]')?.getAttribute('href') || '',
      tag: +getComputedStyle(document.querySelector('.tour-room')).opacity * (getComputedStyle(document.querySelector('.tour-room')).visibility === 'visible' ? 1 : 0), said: document.querySelector('.tour-room span').textContent, y: Math.round(scrollY) }; }),
};
if (part('rooms')) {
  const { page, errors } = await open(browser, { viewport: { width: 1440, height: 900 } }, '?debug');
  await ready(page);
  await page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 });
  const top = await page.evaluate(() => ({ rooms: document.querySelector('.scroll3d').classList.contains('in-rooms'), scene: document.querySelector('.scroll3d').dataset.scene || '', view: window.__oddalab.tour.view == null, walks: [...document.querySelectorAll('.scene button[data-walk]')].filter((b) => !b.hidden).length }));
  const S = await ROOMS.stays(page), visit = await page.evaluate(() => window.__oddalab.walk.cfg.visit);
  ok('rooms: every section of the site has its place in the apartment, in the order of the page', S.length === 6 && S.slice(1).map((s) => s.id).join() === 'product,how,team,about,demo' && visit.length === 5 && S.slice(1).every((s, i) => s.arrive > S[i].depart && s.depart > s.arrive) && top.walks === 5, JSON.stringify(S.map((s) => [s.id, Math.round(s.arrive), Math.round(s.depart)])));
  ok('rooms: over the tour itself nothing has changed', !top.rooms && top.scene === '' && top.view, JSON.stringify(top));
  // every leg of the walk, as it was laid: on open floor, clear of walls and furniture, in even steps, no sudden turn of the head
  const legs = await page.evaluate(() => { const w = window.__oddalab.walk, p = w.plan; return w.guide.legs.map((l) => { let least = 9, step = 0, turn = 0, shut = 0;
    for (let k = 0; k < l.n; k++) { least = Math.min(least, p.clearAt(l.X[k], l.Z[k])); if (!p.isOpen(l.X[k], l.Z[k])) shut++; if (k) { step = Math.max(step, Math.hypot(l.X[k] - l.X[k - 1], l.Z[k] - l.Z[k - 1])); turn = Math.max(turn, Math.abs(l.Y[k] - l.Y[k - 1]) * 180 / Math.PI); } }
    return { len: +l.len.toFixed(2), least: +least.toFixed(2), step: +step.toFixed(3), turn: +turn.toFixed(1), shut }; }); });
  ok('rooms: the way from each room to the next keeps to open floor, clear of walls and furniture, without a sudden turn', legs.length === 5 && legs.every((l) => l.shut === 0 && l.least >= 0.3 && l.step <= 0.06 && l.turn <= 1.5 && l.len > 0.5), JSON.stringify(legs));
  // the whole walk in steps of a hundredth of a screen: the view never turns or moves far for one of them (a wheel's notch is about ten)
  const pace = await page.evaluate(() => { const w = window.__oddalab.walk, S = w.guide.S, step = innerHeight / 100; let prev = null, turn = 0, move = 0;
    for (let y = S[0].depart - 50; y < S[S.length - 1].depart + 50; y += step) { const p = w.poseAt(y); if (prev) { turn = Math.max(turn, Math.abs(p.yaw - prev.yaw) * 180 / Math.PI); move = Math.max(move, Math.hypot(p.x - prev.x, p.z - prev.z)); } prev = p; }
    return { turn: +turn.toFixed(2), move: +move.toFixed(3), longest: Math.max(...S.slice(1).map((s, i) => (s.arrive - S[i].depart) / innerHeight)).toFixed(2) }; });
  ok('rooms: the walk is paced by how far the view moves and turns: no more than 3.5 degrees or 20 cm for a hundredth of a screen', pace.turn <= 3.5 && pace.move <= 0.2 && pace.longest <= 2.2, JSON.stringify(pace));
  // each section, half-way through its stay: the page has brought the view to its place, looking where walk.json says, and the tour's own furniture has stepped aside
  const bad = [], tags = [];
  const deg = (dx, dz) => ((Math.round(Math.atan2(-dx, -dz) * 180 / Math.PI) % 360) + 360) % 360, off = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
  for (let i = 1; i < S.length; i++) {
    const s = S[i], v = visit.find((x) => x.scene === s.id);
    await ROOMS.to(page, (s.arrive + s.depart) / 2);
    const n = await ROOMS.now(page), panel = await page.evaluate((id) => { const r = document.querySelector(`#${id} .scene__panel`).getBoundingClientRect(), bar = document.querySelector('.site-header__inner').getBoundingClientRect(); return { seen: (Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)) / Math.min(r.height, innerHeight), side: r.left + r.width / 2 > innerWidth / 2 ? 'right' : 'left', want: document.getElementById(id).dataset.side, opacity: +getComputedStyle(document.querySelector(`#${id} .scene__panel`)).opacity, walk: !document.querySelector(`#${id} button[data-walk]`).hidden && document.querySelector(`#${id} button[data-walk]`).getBoundingClientRect().width > 40 }; }, s.id);
    const wrong = [n.scene !== s.id && 'scene', Math.hypot(n.x - s.x, n.z - s.z) > 0.03 && 'place', Math.hypot(n.x - v.at[0], n.z - v.at[1]) > 0.3 && 'far from walk.json', off(n.yaw, deg(v.look[0] - v.at[0], v.look[1] - v.at[1])) > 3 && 'look', !n.rooms && 'in-rooms', !n.view && 'camera', !n.open && 'floor',
      n.copy !== 'hidden' && 'tour words', n.rail !== 'hidden' && 'rail', !n.solid && 'bar', (s.id === 'demo' ? n.menu !== '' : n.menu !== '#' + s.id) && 'menu', n.tag > 0.01 && 'tag', panel.seen < 0.6 && 'glass off screen', panel.side !== panel.want && 'side', panel.opacity < 1 && 'glass faint', !panel.walk && 'walk button',
      (panel.want === 'right' ? n.offset <= 0 : n.offset >= 0) && 'view not turned to the free side', !s.room && 'room name'].filter(Boolean);
    if (wrong.length) bad.push(`${s.id}: ${wrong.join('+')} ${JSON.stringify(n)}`);
    await page.screenshot({ path: `${out}/room-${s.id}.png` });
  }
  ok('rooms: each section is read in its own room, on glass at one side with the room on the other', bad.length === 0, bad.join('; '));
  // between two sections: the page walks, nothing is being read, and on a long way the room ahead is named
  const walks = [];
  for (let i = 0; i + 1 < S.length; i++) {
    for (const f of [0.25, 0.5, 0.75]) {
      await ROOMS.to(page, S[i].depart + (S[i + 1].arrive - S[i].depart) * f);
      const n = await ROOMS.now(page), a = Math.hypot(n.x - S[i].x, n.z - S[i].z), b = Math.hypot(n.x - S[i + 1].x, n.z - S[i + 1].z);
      if (n.scene !== '' || !n.open || !n.view || (legs[i].len > 2 && (a < 0.05 || b < 0.05)) || (i > 0 && !n.rooms)) walks.push(`${S[i].id} to ${S[i + 1].id} at ${f}: ${JSON.stringify(n)}`);
      if (f === 0.5) { tags.push(`${S[i + 1].id}:${n.tag.toFixed(2)}:${n.said}`); if (legs[i].len > 5 && i > 0) { if (n.tag < 0.9 || n.said !== S[i + 1].room) walks.push(`no name for the room ahead of ${S[i + 1].id}: ${n.tag} "${n.said}"`); await page.screenshot({ path: `${out}/room-walk-to-${S[i + 1].id}.png` }); } }
    }
  }
  ok('rooms: between two sections the page walks, and on a long way names the room ahead', walks.length === 0, walks.join('; ') || tags.join(' '));
  // the page can be scrolled back: the same places in the other direction
  await ROOMS.to(page, (S[3].arrive + S[3].depart) / 2); const there = await ROOMS.now(page);
  await ROOMS.to(page, (S[1].arrive + S[1].depart) / 2); const back = await ROOMS.now(page);
  await ROOMS.to(page, 0); const home = await ROOMS.now(page);
  ok('rooms: scrolling back walks back, and at the top the tour has its camera again', there.scene === 'team' && back.scene === 'product' && Math.hypot(back.x - S[1].x, back.z - S[1].z) < 0.03 && !home.rooms && home.scene === '' && await page.evaluate(() => window.__oddalab.tour.view == null) && home.copy === 'hidden' && await page.evaluate(() => getComputedStyle(document.querySelector('.scroll3d__panel[data-stop="hero"] .scroll3d__copy')).visibility === 'visible'), JSON.stringify([there.scene, back.scene, home]));
  // "Walk around" in a room: the visitor starts where the page has brought them, and the page waits where it is
  await ROOMS.to(page, S[3].arrive + (S[3].depart - S[3].arrive) * 0.35);
  const before = await ROOMS.now(page);
  await page.click('#team button[data-walk]'); const entered = await WALK.mode(page, 'walk');
  await page.waitForFunction(() => getComputedStyle(document.querySelector('.walk')).opacity === '1', null, { timeout: 20000 }).catch(() => {});
  // the view turns from the side the glass left free to straight ahead as the camera is handed over: wait until that is done
  await page.waitForFunction(() => !window.__oddalab.walk.camera.view?.enabled, null, { timeout: 30000 }).catch(() => {}); await page.waitForTimeout(500);
  const walking = await page.evaluate(() => { const d = document.querySelector('.scroll3d').dataset, w = window.__oddalab; return { room: d.room, at: d.walkAt.split(',').map(Number), sections: getComputedStyle(document.querySelector('.scenes')).visibility, header: getComputedStyle(document.querySelector('.site-header')).visibility, offset: w.walk.camera.view?.enabled ? w.walk.camera.view.offsetX : 0, hold: w.tour.hold, y: Math.round(scrollY), focus: document.activeElement.className }; });
  ok('rooms: "Walk around" in a room starts where the page stands, and the page steps aside', entered && walking.room === 'bedroom' && Math.hypot(walking.at[0] - before.x, walking.at[1] - before.z) < 0.05 && Math.abs(((walking.at[2] - before.yaw + 540) % 360) - 180) <= 2 && walking.sections === 'hidden' && walking.header === 'hidden' && walking.offset === 0 && walking.hold === null && walking.y === before.y && walking.focus === 'walk__surface', JSON.stringify({ before, walking }));
  await page.mouse.click(720, 680); await WALK.still(page);
  const moved = await WALK.at(page);
  await page.keyboard.press('Escape'); const left = await WALK.mode(page, 'tour'); await ROOMS.rest(page); await page.waitForTimeout(600);
  const after = await ROOMS.now(page), given = await page.evaluate(() => ({ focus: document.activeElement.matches('#team button[data-walk]'), sections: getComputedStyle(document.querySelector('.scenes')).visibility, opacity: +getComputedStyle(document.querySelector('.scenes')).opacity, inert: document.querySelectorAll('main[inert], .site-header[inert]').length, hud: document.querySelector('.walk').hidden }));
  ok('rooms: leaving the walk gives the room back to the page, where it was', left && Math.hypot(moved[0] - before.x, moved[1] - before.z) > 0.5 && after.y === before.y && after.scene === 'team' && Math.hypot(after.x - before.x, after.z - before.z) < 0.03 && after.offset === before.offset && given.focus && given.sections === 'visible' && given.inert === 0 && given.hud, JSON.stringify({ moved, after, given }));
  // from another room the way back would go through walls: the picture dips and comes back where the page is
  await page.click('#team button[data-walk]'); await WALK.mode(page, 'walk'); await page.waitForTimeout(800);
  await page.click('.walk__rooms [data-room="kitchen"]'); await WALK.still(page);
  const farAt = await WALK.at(page);
  await page.click('.walk__exit'); const left2 = await WALK.mode(page, 'tour'); await ROOMS.rest(page);
  const after2 = await ROOMS.now(page);
  await ROOMS.to(page, after2.y + 600); const on = await ROOMS.now(page);
  ok('rooms: from a far room "Back to the tour" returns to the section, and scrolling on walks on', left2 && Math.hypot(farAt[0] - before.x, farAt[1] - before.z) > 3 && after2.y === before.y && after2.scene === 'team' && Math.hypot(after2.x - before.x, after2.z - before.z) < 0.03 && (on.scene !== 'team' || on.yaw !== after2.yaw), JSON.stringify({ farAt, after2, on }));
  // a different window: the stays follow the new layout, and a walk in progress keeps its section in place
  await page.setViewportSize({ width: 1100, height: 800 }); await page.waitForTimeout(800);
  const S2 = await ROOMS.stays(page);
  await ROOMS.to(page, (S2[4].arrive + S2[4].depart) / 2); const small = await ROOMS.now(page);
  await page.click('#about button[data-walk]'); await WALK.mode(page, 'walk'); await page.waitForTimeout(800);
  const t0 = await page.evaluate(() => Math.round(document.querySelector('#about').getBoundingClientRect().top));
  await page.setViewportSize({ width: 1300, height: 760 }); await page.waitForTimeout(1500);
  const kept = await page.evaluate(() => ({ mode: document.querySelector('.scroll3d').dataset.mode, top: Math.round(document.querySelector('#about').getBoundingClientRect().top) }));
  await page.keyboard.press('Escape'); await WALK.mode(page, 'tour'); await ROOMS.rest(page);
  const after3 = await ROOMS.now(page);
  ok('rooms: after the window changes size each section is still read in its room, also when it changes during a walk', small.scene === 'about' && kept.mode === 'walk' && Math.abs(kept.top - t0) < 40 && after3.scene === 'about', JSON.stringify({ small: small.scene, t0, kept, after3: after3.scene }));
  await page.setViewportSize({ width: 1440, height: 900 });
  ok('rooms: no console errors or failed requests', errors.length === 0, errors.slice(0, 3).join(' | '));
}
// 1e. a link straight to a section opens in its room
if (part('rooms-link')) {
  const { page } = await open(browser, { viewport: { width: 1440, height: 900 } }, '?debug#demo');
  await ready(page);
  await page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 }); await ROOMS.rest(page); await page.waitForTimeout(800);
  const n = await ROOMS.now(page), h = await page.evaluate(() => { const r = document.querySelector('#demo-h').getBoundingClientRect(), bar = document.querySelector('.site-header__inner').getBoundingClientRect(); return r.top >= bar.bottom && r.bottom < innerHeight; });
  ok('rooms: a link straight to the form opens on the balcony, headline clear of the bar', n.scene === 'demo' && n.rooms && n.view && h, JSON.stringify(n));
  await page.screenshot({ path: `${out}/room-link-demo.png` });
  await page.close();
}
// 1f. the rooms on a phone: the glass takes the width, the room is seen in the walk between two sections
if (part('rooms-phone')) {
  const { page, ctx } = await open(browser, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, '?debug');
  await ready(page);
  await page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 });
  const S = await ROOMS.stays(page), bad = [];
  for (let i = 1; i < S.length; i++) {
    await ROOMS.to(page, S[i].arrive + (S[i].depart - S[i].arrive) * 0.3);
    const n = await ROOMS.now(page), g = await page.evaluate((id) => { const r = document.querySelector(`#${id} .scene__panel`).getBoundingClientRect(), b = document.querySelector(`#${id} button[data-walk]`).getBoundingClientRect(); return { left: r.left, right: innerWidth - r.right, wide: document.documentElement.scrollWidth > innerWidth, blur: getComputedStyle(document.querySelector(`#${id} .scene__panel`)).backdropFilter, tap: Math.min(b.width, b.height) }; }, S[i].id);
    if (n.scene !== S[i].id || !n.view || n.offset !== 0 || g.left < 8 || g.right < 8 || g.wide || g.blur !== 'none' || g.tap < 44) bad.push(`${S[i].id}: ${JSON.stringify({ ...g, scene: n.scene, offset: n.offset })}`);
    if (i === 1 || i === 5) await page.screenshot({ path: `${out}/m-room-${S[i].id}.png` });
  }
  // half-way along each of the longer walks most of the screen is the room
  const gaps = [];
  for (const i of [0, 2, 3]) {
    await ROOMS.to(page, S[i].depart + (S[i + 1].arrive - S[i].depart) * 0.5);
    const covered = await page.evaluate(() => [...document.querySelectorAll('.scene__panel, .scene__card')].reduce((sum, e) => { const r = e.getBoundingClientRect(); return sum + Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)); }, 0) / innerHeight);
    if (covered > 0.3) gaps.push(`${S[i + 1].id}: ${covered.toFixed(2)} of the screen under glass`);
    if (i === 2) await page.screenshot({ path: `${out}/m-room-walk.png` });
  }
  ok('phone: each section is read in its room on glass of the full width, without overflow', bad.length === 0, bad.join('; '));
  ok('phone: between two sections the room has the screen', gaps.length === 0, gaps.join('; '));
  // "Walk around" from a room, by touch
  await ROOMS.to(page, S[1].arrive + (S[1].depart - S[1].arrive) * 0.2);
  const b = await page.locator('#product button[data-walk]').boundingBox(); await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
  const entered = await WALK.mode(page, 'walk'); await page.waitForTimeout(1500);
  const room = (await WALK.dataset(page)).room, y = await page.evaluate(() => scrollY);
  const e = await page.locator('.walk__exit').boundingBox(); await page.touchscreen.tap(e.x + e.width / 2, e.y + e.height / 2);
  const left = await WALK.mode(page, 'tour'); await ROOMS.rest(page);
  const n = await ROOMS.now(page);
  ok('phone: "Walk around" in a room hands over the camera, and the arrow gives the section back', entered && room === 'living' && left && n.scene === 'product' && Math.abs(n.y - y) < 2, JSON.stringify({ room, y, n }));
  await ctx.close();
}
// 2. reduced motion: the camera cuts from stop to stop
if (part('calm')) {
  const { page } = await open(browser, { reducedMotion: 'reduce' });
  await ready(page);
  await page.evaluate(toProgress, 0.33); await page.waitForTimeout(900);
  const p = await page.evaluate(() => getComputedStyle(document.querySelector('.scroll3d')).getPropertyValue('--p'));
  const stops = await page.evaluate(async () => (await (await fetch('./hero/stops.json')).json()).stops.map((s) => s.t));
  ok('reduced motion: camera rests exactly on a stop', stops.some((t) => Math.abs(t - parseFloat(p)) < 0.001), `p=${p}`);
  ok('reduced motion: nothing waits to settle, the route is simply drawn', await page.evaluate(() => !document.documentElement.classList.contains('reveals') && [...document.querySelectorAll('[data-reveal]')].every((e) => +getComputedStyle(e).opacity === 1 && getComputedStyle(e).transform === 'none')
    && document.querySelector('#plan-figure').style.getPropertyValue('--route') === ''));
  // the page does not walk through the rooms either: it shows one room, then the next
  {
    const r = await open(browser, { viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' }, '?debug');
    await ready(r.page); await r.page.waitForFunction(() => window.__oddalab, null, { timeout: 30000 });
    const S = await ROOMS.stays(r.page), seen = [];
    for (const f of [0.1, 0.3, 0.45, 0.55, 0.7, 0.9]) { await ROOMS.to(r.page, S[2].depart + (S[3].arrive - S[2].depart) * f); const n = await ROOMS.now(r.page); seen.push([f, n.x, n.z]); }
    const at = (p, s) => Math.hypot(p[1] - s.x, p[2] - s.z) < 0.03;
    ok('reduced motion: the page shows one room, then the next, without walking between them', seen.slice(0, 3).every((p) => at(p, S[2])) && seen.slice(3).every((p) => at(p, S[3])), JSON.stringify(seen));
    await r.ctx.close();
  }
  // walking freely does not travel either: you are at the entrance, then on the balcony
  await WALK.toStop(page); await page.waitForTimeout(1500);
  await page.click('.scroll3d__panel button[data-walk]'); await WALK.mode(page, 'walk');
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
if (part('static')) {
  const { page } = await open(browser);
  await ready(page);
  ok('no WebGL: static layout', await page.evaluate(() => document.querySelector('.scroll3d').classList.contains('scroll3d--static')));
  ok('no WebGL: five readable blocks', await page.evaluate(() => [...document.querySelectorAll('.scroll3d__copy')].every((c) => getComputedStyle(c).visibility === 'visible' && +getComputedStyle(c).opacity === 1)));
  ok('no WebGL: no walk on offer, and the demo button leads at the last stop', await page.evaluate(() => [...document.querySelectorAll('button[data-walk]')].every((b) => b.hidden) && document.querySelector('.walk').hidden && getComputedStyle(document.querySelector('.actions__demo')).backgroundColor === 'rgb(31, 212, 198)' && getComputedStyle(document.querySelector('.actions__more')).display !== 'none'));
  await page.evaluate(() => document.querySelector('[data-stop="plan"]').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/static-plan.png` });
  // the sections: each in front of a still of its room, no walk, no empty stretches between them
  for (let y = 0, end = await page.evaluate(() => document.documentElement.scrollHeight); y < end; y += 500) { await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y); await page.waitForTimeout(80); }
  await page.waitForFunction(() => [...document.querySelectorAll('.scene__still img')].every((i) => i.complete), null, { timeout: 15000 }).catch(() => {});
  await page.waitForFunction(() => [...document.querySelectorAll('.scene__panel')].every((g) => +getComputedStyle(g).opacity === 1), null, { timeout: 8000 }).catch(() => {});      // each settles in as it is reached
  const still = await page.evaluate(() => { const scenes = [...document.querySelectorAll('.scene')]; return {
    broken: [...document.querySelectorAll('.scene__still img')].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.currentSrc.split('/').pop()).join(','),
    shown: scenes.every((s) => { const p = s.querySelector('.scene__still').getBoundingClientRect(), r = s.getBoundingClientRect(); return getComputedStyle(s.querySelector('.scene__still')).display === 'block' && p.width >= r.width - 1 && p.height > 300; }),
    gaps: scenes.map((s, i) => Math.round(s.getBoundingClientRect().top - (i ? scenes[i - 1].getBoundingClientRect().bottom : document.querySelector('.scroll3d__stage').getBoundingClientRect().bottom))).join(','),
    track: getComputedStyle(document.querySelector('.scroll3d__track')).display, tag: getComputedStyle(document.querySelector('.tour-room')).display, glass: [...document.querySelectorAll('.scene__panel')].every((g) => +getComputedStyle(g).opacity === 1), wide: document.documentElement.scrollWidth > innerWidth }; });
  ok('no WebGL: every section stands in front of a still of its room, one after the other', still.broken === '' && still.shown && still.gaps === '0,0,0,0,0' && still.track === 'none' && still.tag === 'none' && still.glass && !still.wide, JSON.stringify(still));
  await page.evaluate(() => document.querySelector('#team').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(800);
  await page.screenshot({ path: `${out}/static-team.png` });
}
// 4. no script at all
if (part('noscript')) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, javaScriptEnabled: false });
  const page = await ctx.newPage(); await page.goto(url, { waitUntil: 'load' });
  ok('no script: all tour copy visible', await page.locator('.scroll3d__copy').count() === 5 && await page.locator('.scroll3d__copy >> visible=true').count() === 5);
  ok('no script: no walk on offer', await page.locator('button[data-walk] >> visible=true').count() === 0 && await page.locator('.walk >> visible=true').count() === 0 && await page.locator('.actions__demo >> visible=true').count() === 1);
  ok('no script: every scene is there and the header keeps its glass', await page.evaluate(() => [...document.querySelectorAll('[data-reveal]')].every((e) => +getComputedStyle(e).opacity === 1) && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '1' && getComputedStyle(document.querySelector('#lang-switch')).display === 'none'));
  ok('no script: every section has its still, and nothing of the walk through the rooms is left', await page.evaluate(() => [...document.querySelectorAll('.scene')].every((s) => getComputedStyle(s.querySelector('.scene__still')).display === 'block' && s.getBoundingClientRect().height > 300) && getComputedStyle(document.querySelector('.scroll3d__track')).display === 'none' && document.documentElement.scrollWidth <= innerWidth));
  await page.screenshot({ path: `${out}/nojs.png` });
  await page.evaluate(() => document.querySelector('#product').scrollIntoView()); await page.waitForTimeout(600);
  await page.screenshot({ path: `${out}/nojs-product.png` });
}
await browser.close();
console.log(results.join('\n'));
