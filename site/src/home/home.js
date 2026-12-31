// The page. Part 1 is the film (film.js). Part 2 is a page like any other; the menu jumps to it over the film.
import { able } from './reel.js';
import { drop } from './loader.js';
import { play, monotone, clamp, smooth, upright, less } from './film.js';
import { initLang } from '../i18n.js';
import { initMenu, initJumps, initContact } from '../chrome.js';
import { initUnit, initForm } from '../form.js';
import floors from './floors.json';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const base = new URL('film/', document.baseURI).href, debug = new URLSearchParams(location.search).has('debug'), root = document.documentElement;

// ---- how the flight lies along the scroll: at how many screens of scroll the camera passes which place (blender/src/flight.py) ----
const AT = { river: 0, quay: 2.0, garden: 3.0, court: 4.0, rise: 5.0, balcony: 6.3, door: 7.4, raw: 8.1, bare: 11.8, living: 14.5, sunset: 15.7 }, LAST = 16.1;
const place = ({ marks }) => { const names = Object.keys(AT); return monotone(names.map((n) => AT[n]), names.map((n) => (n === 'river' ? 0 : n === 'sunset' ? 1 : marks[n]))); };
// when each caption comes and goes; the last one stays. Between the sixth and the seventh the room is built, and nothing stands in front of it
const CAPS = [[-1, -0.5, 0.3, 0.7], [1.75, 2.1, 2.7, 3.05], [3.5, 3.85, 4.45, 4.8], [4.95, 5.3, 5.85, 6.15], [6.2, 6.55, 7.1, 7.4], [7.7, 8.0, 8.5, 8.8], [12.2, 12.55, 13.25, 13.6], [14.6, 15.05, 99, 100]];
const TITLE = [0.42, 0.95];                                          // the title fades on the way to the towers that rise in front of it

addEventListener('pagehide', () => { try { sessionStorage.setItem('oddalab-y', Math.round(scrollY)); } catch { /* private window */ } });      // whoever comes back in the middle does not get the loading screen (index.html)
initLang(); $('#year').textContent = new Date().getFullYear(); initMenu(); initContact(); initUnit(); initForm(); part2();
let film = null; initJumps((id) => jump(id)); begin();

async function begin() {
  if (less.matches || navigator.connection?.saveData === true || !able()) return standStill();
  try { film = await play({ base, LAST, CAPS, TITLE, place }); film.AT = AT; if (debug) window.__film = film; } catch (e) { console.warn('[film] standing still:', e); standStill(); }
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
