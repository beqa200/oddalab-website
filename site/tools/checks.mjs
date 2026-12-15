// Behaviour checks on the built site: tour, header, the scenes under the tour, language switch, form, static fallback, reduced motion, no script.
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
async function open(browser, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, ...opts });
  const page = await ctx.newPage(); const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('pageerror ' + e.message));
  page.on('requestfailed', (r) => errors.push('failed ' + r.url()));
  page.on('response', (r) => { if (r.status() >= 400) errors.push(r.status() + ' ' + r.url()); });
  await page.goto(url, { waitUntil: 'load' });
  return { page, errors, ctx };
}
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
}
await browser.close();
// 3. no WebGL: stacked blocks with stills
browser = await chromium.launch({ executablePath, args: ['--disable-3d-apis', '--disable-gpu', '--no-sandbox'] });
{
  const { page } = await open(browser);
  await ready(page);
  ok('no WebGL: static layout', await page.evaluate(() => document.querySelector('.scroll3d').classList.contains('scroll3d--static')));
  ok('no WebGL: five readable blocks', await page.evaluate(() => [...document.querySelectorAll('.scroll3d__copy')].every((c) => getComputedStyle(c).visibility === 'visible' && +getComputedStyle(c).opacity === 1)));
  await page.evaluate(() => document.querySelector('[data-stop="plan"]').scrollIntoView({ behavior: 'instant' })); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/static-plan.png` });
}
// 4. no script at all
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, javaScriptEnabled: false });
  const page = await ctx.newPage(); await page.goto(url, { waitUntil: 'load' });
  ok('no script: all tour copy visible', await page.locator('.scroll3d__copy').count() === 5 && await page.locator('.scroll3d__copy >> visible=true').count() === 5);
  ok('no script: every scene is there and the header keeps its glass', await page.evaluate(() => [...document.querySelectorAll('[data-reveal]')].every((e) => +getComputedStyle(e).opacity === 1) && getComputedStyle(document.querySelector('.site-header__inner'), '::before').opacity === '1' && getComputedStyle(document.querySelector('#lang-switch')).display === 'none'));
  await page.screenshot({ path: `${out}/nojs.png` });
}
await browser.close();
console.log(results.join('\n'));
