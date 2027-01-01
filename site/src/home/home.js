// The page. Part 1 is the film (film.js). Part 2 is a page like any other; the menu jumps to it over the film.
import { able } from './reel.js';
import { drop } from './loader.js';
import { play, clamp, smooth, upright, less } from './film.js';
import { initLang } from '../i18n.js';
import { initMenu, initJumps, initContact } from '../chrome.js';
import { initUnit, initForm } from '../form.js';
import floors from './floors.json';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const base = new URL('flight/', document.baseURI).href, debug = new URLSearchParams(location.search).has('debug'), root = document.documentElement;

// ---- how the flight lies along the scroll ----
// The way is measured in steps (blender/tbilisi/flight.py). How many screens of scroll one step takes, from which place on:
// more where the camera turns round in the rooms or goes up the house close to the wall, so that it never whirls
const TEMPO = [[0, 0.8], [6.4, 0.8], [6.9, 1], [8.3, 1], [8.7, 0.8], [10.2, 0.8], [10.7, 1.15], [11.4, 1.15], [11.8, 0.95], [12.9, 0.95], [13.3, 1.15], [18.2, 1.15], [18.7, 0.9], [19.6, 0.9], [20, 1.15], [21, 1.15], [21.6, 0.85], [23.4, 0.85]], FINE = 100;
const WAY = [0]; for (let i = 1, k = 0; i <= TEMPO.at(-1)[0] * FINE; i++) { const s = (i - 0.5) / FINE; while (s > TEMPO[k + 1][0]) k++; const [a, p] = TEMPO[k], [b, q] = TEMPO[k + 1]; WAY.push(WAY.at(-1) + (p + (q - p) * (s - a) / (b - a)) / FINE); }
// between two known places it goes evenly: where x stands in the rising list L, as a number between 0 and its last place
const find = (L, x) => { let a = 0, b = L.length - 1; if (x <= L[0]) return 0; if (x >= L[b]) return b; while (b - a > 1) { const m = (a + b) >> 1; if (L[m] > x) b = m; else a = m; } return a + (x - L[a]) / (L[b] - L[a]); };
const screens = (s) => WAY[Math.min(WAY.length - 1, Math.round(s * FINE))], LAST = WAY.at(-1), FADE = 0.36, at = (a, b) => [screens(a), screens(a) + FADE, screens(b) - FADE, screens(b)];
const place = ({ steps }) => (t) => find(steps, find(WAY, t) / FINE) / (steps.length - 1);
// when each caption comes and goes; the last one stays. While the dandelion bursts nothing stands in front of it
const CAPS = [[-1, -0.5, 0.3, 0.7], at(1.8, 3.6), at(4.6, 6.2), at(6.7, 8.2), at(8.8, 10.3), at(12.0, 13.6), at(15.0, 16.9), [screens(21.4), screens(21.4) + FADE, 99, 100]];
const TITLE = [0.62, 1.0];                                           // the title fades before the camera rises from the hill

addEventListener('pagehide', () => { try { sessionStorage.setItem('oddalab-y', Math.round(scrollY)); } catch { /* private window */ } });      // whoever comes back in the middle does not get the loading screen (index.html)
initLang(); $('#year').textContent = new Date().getFullYear(); initMenu(); initContact(); initUnit(); initForm(); part2();
let film = null; initJumps((id) => jump(id)); begin();

async function begin() {
  if (less.matches || navigator.connection?.saveData === true || !able()) return standStill();
  try { film = await play({ base, LAST, CAPS, TITLE, place }); film.screens = screens; if (debug) window.__film = film; } catch (e) { console.warn('[film] standing still:', e); standStill(); }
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
  try { visit ??= import('../walk/visit.js').then(({ createVisit }) => createVisit(base, { onopen: () => film?.pause(true), onclose: () => film?.pause(false) })); const v = await visit; if (debug) window.__visit = v; await v.start(b.dataset.look, b.dataset.light === 'night'); } catch (e) { console.warn('[visit]', e); visit = null; }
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
