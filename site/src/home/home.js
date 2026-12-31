// The page. Part 1 stays on the screen while the page scrolls past it: this file reads how far the page has come, smooths
// that one number, and takes everything from it in the same frame: the place on the flight (reel.js), the title and the
// words. When nothing moves, nothing runs. Part 2 is a page like any other; the menu jumps to it over the film.
import { Reel, able } from './reel.js';
import { load, loading, drop } from './loader.js';
import { initLang, onLangChange } from '../i18n.js';
import { initMenu, initJumps, initContact } from '../chrome.js';
import { initUnit, initForm } from '../form.js';
import floors from './floors.json';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const upright = matchMedia('(max-aspect-ratio: 4/5)'), fine = matchMedia('(hover: hover) and (pointer: fine)'), less = matchMedia('(prefers-reduced-motion: reduce)');
const base = new URL('film/', document.baseURI).href, debug = new URLSearchParams(location.search).has('debug'), root = document.documentElement;

// ---- how the flight lies along the scroll: at how many screens of scroll the camera passes which place (blender/src/flight.py) ----
const AT = { river: 0, quay: 2.0, garden: 3.0, court: 4.0, rise: 5.0, balcony: 6.3, door: 7.4, raw: 8.1, bare: 11.8, living: 14.5, sunset: 15.7 }, LAST = 16.1;
// when each caption comes and goes; the last one stays. Between the sixth and the seventh the room is built, and nothing stands in front of it
const CAPS = [[-1, -0.5, 0.3, 0.7], [1.75, 2.1, 2.7, 3.05], [3.5, 3.85, 4.45, 4.8], [4.95, 5.3, 5.85, 6.15], [6.2, 6.55, 7.1, 7.4], [7.7, 8.0, 8.5, 8.8], [12.2, 12.55, 13.25, 13.6], [14.6, 15.05, 99, 100]];
const TITLE = [0.42, 0.95];                                          // the title fades on the way to the towers that rise in front of it
const span = ([a, b, c, d], t) => smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)));

addEventListener('pagehide', () => { try { sessionStorage.setItem('oddalab-y', Math.round(scrollY)); } catch { /* private window */ } });      // whoever comes back in the middle does not get the loading screen (index.html)
initLang(); $('#year').textContent = new Date().getFullYear(); initMenu(); initContact(); initUnit(); initForm(); part2();
let film = null; initJumps((id) => jump(id)); begin();

async function begin() {
  if (less.matches || navigator.connection?.saveData === true || !able()) return standStill();
  try { film = await play(); if (debug) window.__film = film; } catch (e) { console.warn('[film] standing still:', e); standStill(); }
}

async function play() {
  const section = $('.film'), stage = $('.film__stage'), picture = $('.film__picture'), shade = $('.film__shade'), skip = $('.film__skip'), note = $('.film__note'), caps = $$('.cap'), h1 = $('h1'), foot = $('.cap__foot'), ticks = $$('.film__ticks li'), site = $('.site');
  const S = { y: scrollY, v: 0, vw: 1, vh: 1, gx: 0, gy: 0, px: 0, py: 0, t: 0, rest: 0, scale: 1, over: 0 }; let reel = null, map = null, raf = 0, last = 0, shown = false, live = true, opening = null, bar = null, top = 0;
  root.classList.add('is-film'); measure(); if (location.hash.length > 1) $(location.hash)?.scrollIntoView({ behavior: 'instant' }); S.y = scrollY; S.t = S.y / S.vh;
  const res = await fetch(`${base}film.json${__FILM__}`); if (!res.ok) throw new Error(`film ${res.status}`); const data = await res.json(); start(upright.matches ? 'tall' : 'wide');

  function start(kind) {
    const c = document.createElement('canvas'), old = reel; c.className = 'film__reel'; picture.insertBefore(c, shade); shown = false; root.classList.remove('is-rolling');
    const names = Object.keys(AT); map = monotone(names.map((n) => AT[n]), names.map((n) => (n === 'river' ? 0 : n === 'sunset' ? 1 : data[kind].marks[n]))); reel = new Reel(c, base, data[kind], kind, wake); reel.at = Math.round(map(S.t) * (reel.n - 1)); if (old) { old.stop(); old.canvas.remove(); } size(); words(); wake();
  }
  function measure() { S.vw = stage.clientWidth || root.clientWidth; S.vh = stage.clientHeight; section.style.height = `${Math.round((LAST + 2) * S.vh)}px`; top = site.getBoundingClientRect().top + scrollY; if (reel) { size(); words(); } wake(); }
  function size() {
    const k = Math.min(devicePixelRatio || 1, 2), most = reel.kind === 'tall' ? 1300 : 3456, w = Math.round(Math.min(S.vw * k, most) * S.scale), h = Math.round(w * S.vh / S.vw), c = reel.canvas; if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    reel.choose(Math.max(S.vw, S.vh * reel.size[0] / reel.size[1]) * k, /2g|3g/.test(navigator.connection?.effectiveType || ''));
  }
  // the title as a picture for the sky behind the towers, drawn exactly where the page has it
  function words() {
    const lines = $$('.line > span', h1), k = Math.min(devicePixelRatio || 1, 2) * (S.vw > 1900 ? 1 : 1.25), box = stage.getBoundingClientRect(), cs = getComputedStyle(h1), px = parseFloat(cs.fontSize), gap = parseFloat(cs.letterSpacing) || 0, R = lines.map((l) => l.getBoundingClientRect()); if (!px || !R[0]?.width) return;
    const pad = px * 0.25, x0 = Math.min(...R.map((r) => r.left)) - pad, y0 = Math.min(...R.map((r) => r.top)) - pad, x1 = Math.max(...R.map((r) => r.right)) + pad, y1 = Math.max(...R.map((r) => r.bottom)) + pad, c = document.createElement('canvas'); c.width = Math.ceil((x1 - x0) * k); c.height = Math.ceil((y1 - y0) * k);
    const x = c.getContext('2d'); x.scale(k, k); x.fillStyle = '#fff'; x.font = `${cs.fontWeight} ${px}px ${cs.fontFamily}`; x.textBaseline = 'alphabetic'; if (cs.fontVariationSettings && 'fontKerning' in x) x.fontKerning = 'normal';
    lines.forEach((l, i) => {
      const s = l.textContent, m = x.measureText(s), a = m.fontBoundingBoxAscent, d = m.fontBoundingBoxDescent, y = R[i].top - y0 + a * R[i].height / (a + d), left = R[i].left - x0;
      if ('letterSpacing' in x) { x.letterSpacing = `${gap}px`; x.fillText(s, left, y); } else for (let j = 0; j < s.length; j++) x.fillText(s[j], left + x.measureText(s.slice(0, j + 1)).width - x.measureText(s[j]).width + gap * j, y);
    });
    reel.glass.words(c, [(x0 - box.left) / S.vw, (y0 - box.top) / S.vh, (x1 - x0) / S.vw, (y1 - y0) / S.vh]); wake();
  }

  function frame(now) {
    raf = 0; const dt = Math.min(0.05, (now - last) / 1000 || 0.016), fresh = now - last < 200; last = now;
    // a critically damped spring: follows at once, never overshoots, and gives the same movement at any frame rate
    const w = 8.5, d = S.y - scrollY, e = Math.exp(-w * dt), k = (S.v + w * d) * dt; S.y = scrollY + (d + k) * e; S.v = (S.v - w * k) * e; const still = Math.abs(S.y - scrollY) < 0.1 && Math.abs(S.v) < 1; if (still) { S.y = scrollY; S.v = 0; }
    const g = 1 - Math.exp(-3.5 * dt); S.px += (S.gx - S.px) * g; S.py += (S.gy - S.py) * g; const calm = Math.abs(S.gx - S.px) + Math.abs(S.gy - S.py) < 0.002, t = S.t = S.y / S.vh;
    const onSite = scrollY > top - 76; if (onSite !== bar) { bar = onSite; root.classList.toggle('on-site', onSite); } if (t > LAST + 1.02) { if (!still) wake(); return; }                                // the page has covered the film
    let dark = 0, here = 0; caps.forEach((c, i) => { const s = span(CAPS[i], t), out = t > CAPS[i][2]; if (t >= CAPS[i][0] - 0.2) here = i; if (i) dark = Math.max(dark, s); if (c.s === s) return; c.s = s; (i ? c : foot).style.opacity = s; (i ? c : foot).style.transform = `translate3d(0,${((out ? -1 : 1) * (1 - s) * 34).toFixed(1)}px,0)`; const on = s > 0.02; if (on !== c.on) { c.on = on; c.classList.toggle('is-on', on); } });
    const title = 1 - smooth((t - TITLE[0]) / (TITLE[1] - TITLE[0])); if (!shown) h1.style.opacity = title;
    shade.style.opacity = dark; note.style.opacity = skip.style.opacity = 1 - smooth((t - LAST - 0.1) / 0.3); ticks.forEach((x, i) => { const on = i === here; if (on !== x.on) { x.on = on; x.classList.toggle('is-on', on); } });
    const over = clamp(t - LAST); if (over !== S.over) { S.over = over; picture.style.transform = over ? `translate3d(0,${(-11 * over).toFixed(2)}%,0) scale(${(1 + 0.07 * over).toFixed(4)})` : ''; }      // the room moves away behind the page that slides over it
    let more = false;
    if (reel) {
      // where one stops, the film comes to rest on a whole picture, not between two
      const speed = Math.abs(S.v) / S.vh; S.rest += ((speed < 0.02 ? 1 : 0) - S.rest) * (1 - Math.exp(-(speed < 0.02 ? 5 : 14) * dt)); if (S.rest > 0.999) S.rest = 1; more = S.rest > 0 && S.rest < 1;
      let p = map(t) * (reel.n - 1); p += (Math.round(p) - p) * smooth(S.rest);
      const ok = reel.draw(p, S.v, [S.px, S.py], title); if (ok && !shown && (t > 0.01 || now > 1700 || loading())) { shown = true; reel.canvas.classList.add('is-on'); h1.style.opacity = ''; root.classList.add('is-rolling'); } if (fresh && !still) watch(now);
    }
    if (!still || !calm || more || (reel && (!shown || reel.feeding))) wake();
  }
  // If the machine cannot keep up, the picture gives way before the movement does. But only when that helps: a screen that is
  // drawn 30 times a second (a Mac saving battery) looks slow too, and a smaller picture would only make it soft.
  let seen = 0, sum = 0, count = 0, before = 0, settled = false;
  function watch(now) {
    const gap = now - seen; seen = now; if (settled || gap > 200) return; sum += gap; if (++count < 40) return; const mean = sum / count; sum = count = 0;
    if (before && mean > before * 0.85) { S.scale = Math.min(1, S.scale / 0.8); settled = true; size(); return; }
    before = 0; if (mean > 26 && S.scale > 0.65) { before = mean; S.scale *= 0.8; size(); }
  }
  function wake() { if (!raf && live) raf = requestAnimationFrame(frame); }

  addEventListener('scroll', wake, { passive: true });
  if (fine.matches) { addEventListener('pointermove', (e) => { if (S.t > LAST + 1) return; S.gx = e.clientX / S.vw * 2 - 1; S.gy = e.clientY / S.vh * 2 - 1; wake(); }, { passive: true }); document.addEventListener('pointerleave', () => { S.gx = S.gy = 0; wake(); }); }
  let was = [innerWidth, innerHeight];
  addEventListener('resize', () => { const [w, h] = was; if (!fine.matches && w === innerWidth && Math.abs(h - innerHeight) < 170) return; was = [innerWidth, innerHeight]; const t = S.t; measure(); if (t < LAST) { scrollTo({ top: t * S.vh, behavior: 'instant' }); } S.y = scrollY; const kind = upright.matches ? 'tall' : 'wide'; if (reel && reel.kind !== kind) start(kind); });
  load(() => reel);
  document.fonts?.ready.then(measure); onLangChange(() => requestAnimationFrame(measure));
  return { S, AT, LAST, reel: () => reel, settle() { S.y = scrollY; S.v = 0; S.rest = 1; wake(); }, pause(v) { live = !v; if (reel) reel.paused = v; if (!v) { last = performance.now(); wake(); } } };
}

// ---- the menu: near places are scrolled to; for far ones the picture dips, so that the film is not run through ----
function jump(id) {
  const el = id && id !== 'top' ? document.getElementById(id) : null, y = el ? el.getBoundingClientRect().top + scrollY - (id === 'demo' ? 90 : 0) : 0; if (el && drop()) { scrollTo({ top: y, behavior: 'instant' }); film?.settle(); return true; } if (!film || Math.abs(y - scrollY) < innerHeight * 1.6) return false;
  root.classList.add('is-dipping'); setTimeout(() => { scrollTo({ top: y, behavior: 'instant' }); film.settle(); setTimeout(() => root.classList.remove('is-dipping'), 280); }, 260); return true;
}

// ---- walking by yourself (../walk/visit.js), loaded when it is asked for ----
let visit = null;
for (const b of $$('[data-look]')) b.addEventListener('click', async () => {
  if (b.classList.contains('is-busy')) return; b.classList.add('is-busy');
  try { visit ??= import('../walk/visit.js').then(({ createVisit }) => createVisit(base, { onopen: () => film?.pause(true), onclose: () => film?.pause(false) })); const v = await visit; if (debug) window.__visit = v; await v.start(b.dataset.look, false); } catch (e) { console.warn('[visit]', e); visit = null; }
  b.classList.remove('is-busy');
});

// ---- Part 2: the floors on the tower, and the line between sunset and night ----
function part2() {
  const svg = $('.pick__marks'), buttons = $$('.floors [data-floor]'), NS = 'http://www.w3.org/2000/svg'; let floor = 8;
  const choose = (n) => { floor = n; buttons.forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.floor === n))); $$('g', svg).forEach((g) => g.classList.toggle('is-on', +g.dataset.floor === n)); };
  const draw = () => { const { box, floors: F } = floors[upright.matches ? 'tall' : 'wide']; svg.setAttribute('viewBox', box); svg.replaceChildren(...F.map(({ floor: n, line, area }) => { const g = document.createElementNS(NS, 'g'); g.dataset.floor = n; for (const [c, d] of [['area', area], ['line', line]]) { const p = document.createElementNS(NS, 'path'); p.setAttribute('class', c); p.setAttribute('d', d); g.append(p); } g.addEventListener('click', () => choose(n)); return g; })); choose(floor); };
  buttons.forEach((b) => b.addEventListener('click', () => choose(+b.dataset.floor))); upright.addEventListener('change', draw); draw();
  const light = $('.light__pair'), range = $('input', light), show = (v) => light.style.setProperty('--at', `${v}%`); let own = less.matches; range.addEventListener('input', () => { own = true; show(range.value); }); for (const e of ['pointerdown', 'keydown']) range.addEventListener(e, () => { own = true; });
  // the first time it is seen, night comes over the room by itself, up to the middle
  if (own || !('IntersectionObserver' in window)) return; const from = 88, to = +range.value; show(from);
  new IntersectionObserver((E, o) => { if (!E.some((e) => e.isIntersecting)) return; o.disconnect(); let t0 = 0; const step = (now) => { if (own) return show(range.value); t0 ||= now; const x = clamp((now - t0 - 250) / 2200); show(from + (to - from) * smooth(x)); if (x < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); }, { threshold: 0.6 }).observe(light);
}

// ---- the film standing still: less motion asked for, data saving, or no WebGL 2. Each caption has its own picture ----
function standStill() {
  drop();   root.classList.add('is-still'); root.classList.remove('is-film', 'is-rolling'); $('.film').style.height = ''; const m = upright.matches ? '-m' : '';
  $$('.cap').forEach((c, i) => { const img = new Image(); img.alt = ''; img.loading = i ? 'lazy' : 'eager'; img.src = `${base}still/${c.dataset.still}${m}.jpg${__FILM__}`; img.className = 'cap__still'; c.prepend(img); });
  const site = $('.site'), turn = () => root.classList.toggle('on-site', site.getBoundingClientRect().top < 76); addEventListener('scroll', turn, { passive: true }); turn();
}

// A smooth curve through the given points that never turns back (Fritsch and Carlson).
function monotone(X, Y) {
  const n = X.length, h = [], s = [], m = []; for (let i = 0; i < n - 1; i++) { h[i] = X[i + 1] - X[i]; s[i] = (Y[i + 1] - Y[i]) / h[i]; }
  m[0] = s[0]; m[n - 1] = 0; for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  return (x) => { if (x <= X[0]) return Y[0]; if (x >= X[n - 1]) return Y[n - 1]; let i = 0; while (x > X[i + 1]) i++; const t = (x - X[i]) / h[i], t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * Y[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (3 * t2 - 2 * t3) * Y[i + 1] + (t3 - t2) * h[i] * m[i + 1]; };
}
