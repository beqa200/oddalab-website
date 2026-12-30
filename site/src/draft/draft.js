// The draft with the film. Part 1 stays on the screen while the page scrolls past it: this file reads how far the page has
// come, smooths that one number, and derives everything from it in the same frame: the clouds (overlay.js), the place on the
// flight and the walk (../film/player.js), the words, and the light round the floor. When nothing moves, nothing runs.
// Part 2 is a page like any other; only the menu jumps to it over the film.
import { Film } from '../film/player.js';
import { Overlay, CLOUDS, OPAQUE } from './overlay.js';
import { initLang, onLangChange } from '../i18n.js';
import { initMenu, initJumps, initContact } from '../chrome.js';
import { initUnit, initForm } from '../form.js';
import floors from './floors.json';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const upright = matchMedia('(max-aspect-ratio: 4/5)'), fine = matchMedia('(hover: hover) and (pointer: fine)'), less = matchMedia('(prefers-reduced-motion: reduce)');
const base = new URL('film/', document.baseURI).href, debug = new URLSearchParams(location.search).has('debug'), root = document.documentElement;

// ---- how the film lies along the scroll, in screens ----
const AT = { under: 1.4, below: 2.0, pond: 4.5, house: 5.7, floors: 6.8, balcony: 8.0, raw: 8.75, w1: 10.0, w2: 10.8, f1: 11.2, f2: 12.0, end: 12.7 }, LAST = 13.1;
// when each caption comes and goes; the last one stays
const CAPS = [[-1, -0.5, 0.4, 0.85], [2.25, 2.6, 3.35, 3.7], [4.2, 4.55, 5.35, 5.7], [6.05, 6.4, 7.2, 7.5], [7.95, 8.25, 8.75, 9.05], [9.2, 9.5, 9.95, 10.2], [10.6, 10.9, 11.3, 11.55], [12.05, 12.45, 99, 100]];
const MARK = [6.2, 6.75, 7.2, 7.5];                                   // the light round the third floor
const DEEP = [[0, 320], [3.2, 150], [4.5, 45], [5.7, 30], [6.8, 17], [8, 7], [9, 5], [12, 4.5]];   // how far away things are, in metres: the pointer moves the eye in proportion
const span = ([a, b, c, d], t) => smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)));

initLang(); $('#year').textContent = new Date().getFullYear(); initMenu(); initContact(); initUnit(); initForm(); part2();
let film1 = null; initJumps((id) => jump(id)); begin();

async function begin() {
  const still = less.matches || navigator.connection?.saveData === true; if (still) return standStill();
  try { film1 = await play(); if (debug) window.__film = film1; } catch (e) { console.warn('[film] standing still:', e); standStill(); }
}

async function play() {
  const section = $('.film'), stage = $('.film__stage'), picture = $('.film__picture'), poster = $('.film__poster'), shade = $('.film__shade'), tag = $('.film__tag'), skip = $('.film__skip'), note = $('.film__note'), caps = $$('.cap'), ticks = $$('.film__ticks li'), site = $('.site');
  const S = { y: scrollY, v: 0, goal: scrollY, vw: 1, vh: 1, gx: 0, gy: 0, px: 0, py: 0, scale: 1, t: 0 }; let film = null, over = null, map = null, raf = 0, last = 0, shown = false, live = true, making = null, bar = null;

  async function open(tall) {
    const kind = tall ? 'tall' : 'wide', dir = `${base}draft/${kind}/`, res = await fetch(dir + 'film.json'); if (!res.ok) throw new Error('film ' + res.status); const data = await res.json();
    const a = document.createElement('canvas'), b = document.createElement('canvas'); b.className = 'is-front'; const f = new Film(a, dir, data, { keep: tall ? 7 : 9 }), o = new Overlay(b, `${dir}sky/`, kind); f.tall = tall; f.coarse = S.scale < 1;
    const m = data.marks, X = [AT.under, AT.pond, AT.house, AT.floors, AT.balcony, AT.raw, AT.w1, AT.w2, AT.f1, AT.f2, AT.end], Y = [0, m.pond, m.house, m.floors, m.balcony, m.raw, m.w1, m.w2, m.f1, m.f2, 1];
    const old = [film, over]; map = monotone(X, Y); film = f; over = o; f.onready = f.onload = o.onready = wake; shown = false; poster.style.visibility = ''; picture.insertBefore(a, shade); picture.insertBefore(b, shade); size(); f.here = f.at(map(S.t)).i; await f.test(f.here);
    // whoever begins at the top sees the clouds first, so they come first; whoever arrives in the middle waits for the film
    const slow = navigator.connection?.effectiveType === '3g'; if (S.t < AT.below) { f.paused = true; const go = () => { f.paused = !live; }; o.load('first.avif').finally(go); setTimeout(go, slow ? 9000 : 2500); } else o.load('first.avif'); f.loadAll(slow ? 2 : 5);
    if (old[0]) { old[0].canvas.remove(); old[0].stop(); old[1].r.domElement.remove(); old[1].stop(); } wake();
  }
  function size() {
    if (!film) return; const k = Math.min(devicePixelRatio || 1, 2), W = Math.round(Math.min(S.vw * k, film.tall ? 900 : 1920, 1188 * S.vw / S.vh * (film.tall ? 2 : 1)) * S.scale), H = Math.round(W * S.vh / S.vw);
    if (film.canvas.width !== W || film.canvas.height !== H) { film.canvas.width = W; film.canvas.height = H; } const w = Math.round(Math.min(S.vw * k, film.tall ? 900 : 2200)); over.setSize(w, Math.round(w * S.vh / S.vw));
  }
  function measure() { S.vw = root.clientWidth; S.vh = stage.clientHeight; section.style.height = `${Math.round((LAST + 2) * S.vh)}px`; S.end = LAST * S.vh; S.top = site.getBoundingClientRect().top + scrollY; S.goal = scrollY; size(); wake(); }

  // which picture of the clouds, or null once they are behind us
  const cloud = (t) => (t < AT.under ? t / AT.under * (OPAQUE - 1) : t < AT.below ? OPAQUE - 1 + (t - AT.under) / (AT.below - AT.under) * (CLOUDS - OPAQUE) : null);
  function frame(now) {
    raf = 0; const dt = Math.min(0.05, (now - last) / 1000 || 0.016), fresh = now - last < 200; last = now;
    // a critically damped spring: follows at once, never overshoots, and gives the same movement at any frame rate
    const w = 10, d = S.y - S.goal, e = Math.exp(-w * dt), k = (S.v + w * d) * dt; S.y = S.goal + (d + k) * e; S.v = (S.v - w * k) * e; const still = Math.abs(S.y - S.goal) < 0.1 && Math.abs(S.v) < 1; if (still) { S.y = S.goal; S.v = 0; }
    const g = 1 - Math.exp(-4 * dt); S.px += (S.gx - S.px) * g; S.py += (S.gy - S.py) * g; const calm = Math.abs(S.gx - S.px) + Math.abs(S.gy - S.py) < 0.002;
    const t = S.t = S.y / S.vh, onSite = scrollY > S.top - 76; if (onSite !== bar) { bar = onSite; root.classList.toggle('on-site', onSite); }
    if (t > LAST + 1.02) { if (!still) wake(); return; }                                                      // the page has covered the film
    let foot = 0; caps.forEach((c, i) => { const s = span(CAPS[i], t), out = t > CAPS[i][2]; if (i === 0) title(c, t); else { c.style.opacity = s; c.style.transform = `translate3d(0,${((out ? -1 : 1) * (1 - s) * 34).toFixed(1)}px,0)`; } const on = s > 0.02; if (on !== c.on) { c.on = on; c.classList.toggle('is-on', on); } foot = Math.max(foot, s); });
    shade.style.opacity = foot; note.style.opacity = skip.style.opacity = 1 - smooth((t - LAST - 0.1) / 0.3); const n = CAPS.reduce((a, c, i) => (t >= c[0] - 0.3 ? i : a), 0); ticks.forEach((x, i) => { const on = i === Math.max(0, n - 1); if (on !== x.on) { x.on = on; x.classList.toggle('is-on', on); } });

    let busy = false; const c = cloud(t);
    if (film) {
      const u = map(t); if (S.y > 2) film.moved = true; busy = film.prepare(u, S.v); busy = over.prepare(c) || busy; let there = false; const t0 = performance.now();
      if (smaller) { smaller = false; size(); }
      if (t > AT.under - 0.12) {
        const at = film.at(u), deep = along(DEEP, t), F = film.keys[0].t[0] / film.keys[0].t[1], A = S.vw / S.vh, tx = (A >= F ? at.t : at.t * A / F) * 0.965, lean = [S.px * 0.011 * deep, -S.py * 0.006 * deep];
        there = film.draw(u, { shift: lean, zoom: 0.965, lens: [lean[0] / deep / tx, lean[1] / deep / tx * A] });
      }
      const mark = film.view && there && !film.view.apart ? span(MARK, t) : 0, covered = over.draw(c, mark, film.view); there = there || covered; label(mark);
      film.canvas.style.visibility = t > AT.under - 0.12 ? '' : 'hidden'; if (there && !shown) { shown = true; film.canvas.classList.add('is-on'); over.r.domElement.classList.add('is-on'); setTimeout(() => { poster.style.visibility = 'hidden'; }, 500); }
      if (fresh && !still) watch(now, performance.now() - t0);
    }
    if (!still || !calm || busy) wake();
  }
  // the first words stand in the sky and are left behind there as the eye goes down into the clouds
  function title(c, t) { const s = smooth((t - 0.32) / 0.55); c.style.opacity = 1 - s; c.style.transform = `translate3d(0,${(-t * 0.2 * S.vh).toFixed(1)}px,0) scale(${(1 + t * 0.09).toFixed(4)})`; }
  function label(mark) {
    const on = mark > 0.5; if (on !== tag.on) { tag.on = on; tag.wide = tag.offsetWidth; tag.classList.toggle('is-on', on); } if (mark <= 0) return; let best = null; const want = film.tall ? 0.34 : 0.6;
    for (const [x, y] of over.low) { const q = film.project([x, y, over.z0]); if (q && (!best || Math.abs(q[0] - want) < Math.abs(best[0] - want))) best = q; } if (best) tag.style.transform = `translate3d(${clamp(best[0] * S.vw, 16, S.vw - tag.wide - 16).toFixed(1)}px,${clamp(best[1] * S.vh - 22, 80, S.vh * 0.8).toFixed(1)}px,0)`;
  }
  // if the machine cannot keep up, the picture gives way before the movement does
  let slow = 0, seen = 0, smaller = false;
  function watch(now) { const gap = now - seen; seen = now; if (gap > 200) return; slow = slow * 0.94 + (gap > 24 ? 0.06 : 0); if (slow > 0.55 && S.scale > 0.5) { S.scale *= 0.8; film.coarse = true; slow = 0; smaller = true; } }
  function wake() { if (!raf && live) raf = requestAnimationFrame(frame); }

  addEventListener('scroll', () => { S.goal = scrollY; wake(); }, { passive: true });
  if (fine.matches) { addEventListener('pointermove', (e) => { if (S.t > LAST + 1) return; S.gx = e.clientX / S.vw * 2 - 1; S.gy = e.clientY / S.vh * 2 - 1; wake(); }, { passive: true }); document.addEventListener('pointerleave', () => { S.gx = S.gy = 0; wake(); }); }
  let was = [innerWidth, innerHeight];
  addEventListener('resize', () => { const [w, h] = was; if (!fine.matches && w === innerWidth && Math.abs(h - innerHeight) < 170) return; was = [innerWidth, innerHeight]; measure(); S.y = S.goal = scrollY; if (film && film.tall !== upright.matches && !making) making = open(upright.matches).finally(() => { making = null; }); });
  document.fonts?.ready.then(measure); onLangChange(() => requestAnimationFrame(measure)); root.classList.add('is-film'); measure(); if (location.hash.length > 1) $(location.hash)?.scrollIntoView({ behavior: 'instant' }); S.y = S.goal = scrollY; S.t = S.y / S.vh; await open(upright.matches);
  return { S, AT, LAST, film: () => film, over: () => over, ready: () => { const a = film.prepare(map(S.t), 0), b = over.prepare(cloud(S.t)); wake(); return !a && !b; }, settle() { S.goal = S.y = scrollY; S.v = 0; wake(); }, pause(v) { live = !v; film.paused = v; if (!v) { last = performance.now(); wake(); } } };
}

// ---- the menu: near places are scrolled to; for far ones the picture dips, so that the film is not run through ----
function jump(id) {
  const el = id && id !== 'top' ? document.getElementById(id) : null, y = el ? el.getBoundingClientRect().top + scrollY - (id === 'demo' ? 90 : 0) : 0, dip = $('.film__dip'); if (!film1 || Math.abs(y - scrollY) < innerHeight * 1.6) return false;
  root.classList.add('is-dipping'); setTimeout(() => { scrollTo({ top: y, behavior: 'instant' }); film1.settle(); setTimeout(() => root.classList.remove('is-dipping'), 280); }, 260); return true;
}

// ---- walking by yourself (../film/visit.js), loaded when it is asked for ----
let visit = null;
for (const b of $$('[data-look]')) b.addEventListener('click', async () => {
  if (b.classList.contains('is-busy')) return; b.classList.add('is-busy');
  try { visit ??= import('../film/visit.js').then(({ createVisit }) => createVisit(base, { onopen: () => film1?.pause(true), onclose: () => film1?.pause(false) })); const v = await visit; if (debug) window.__visit = v; await v.start(b.dataset.look, false); } catch (e) { console.warn('[visit]', e); visit = null; }
  b.classList.remove('is-busy');
});

// ---- Part 2: the floors on the house, and the line between day and evening ----
function part2() {
  const svg = $('.pick__marks'), buttons = $$('.floors [data-floor]'), NS = 'http://www.w3.org/2000/svg'; let floor = 3;
  const choose = (n) => { floor = n; buttons.forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.floor === n))); $$('g', svg).forEach((g) => g.classList.toggle('is-on', +g.dataset.floor === n)); };
  const draw = () => { const { box, floors: F } = floors[upright.matches ? 'tall' : 'wide']; svg.setAttribute('viewBox', box); svg.replaceChildren(...F.map(({ line, area }, i) => { const g = document.createElementNS(NS, 'g'); g.dataset.floor = i + 1; for (const [c, d] of [['area', area], ['line', line]]) { const p = document.createElementNS(NS, 'path'); p.setAttribute('class', c); p.setAttribute('d', d); g.append(p); } g.addEventListener('click', () => choose(i + 1)); return g; })); choose(floor); };
  buttons.forEach((b) => b.addEventListener('click', () => choose(+b.dataset.floor))); upright.addEventListener('change', draw); draw();
  const light = $('.light__pair'), range = $('input', light); range.addEventListener('input', () => light.style.setProperty('--at', `${range.value}%`));
}

// ---- the film standing still: less motion asked for, data saving, no WebGL 2 or no AVIF. Each caption has its own picture ----
function standStill() {
  root.classList.add('is-still'); root.classList.remove('is-film'); $('.film').style.height = ''; const m = upright.matches ? '-m' : '', own = ['clouds', 'land', 'balcony', 'raw', 'bare'];
  for (const c of $$('.cap')) { const n = c.dataset.still, img = new Image(); img.alt = ''; img.loading = c === $('.cap') ? 'eager' : 'lazy'; img.src = `${base}${own.includes(n) ? 'draft/' : ''}still/${n}${m}.jpg`; img.className = 'cap__still'; c.prepend(img); }
  const site = $('.site'), turn = () => root.classList.toggle('on-site', site.getBoundingClientRect().top < 76); addEventListener('scroll', turn, { passive: true }); turn();
}

function along(K, t) { for (let i = 1; i < K.length; i++) if (t <= K[i][0]) return mix(K[i - 1][1], K[i][1], (t - K[i - 1][0]) / (K[i][0] - K[i - 1][0])); return K.at(-1)[1]; }
// A smooth curve through the given points that never turns back (Fritsch and Carlson).
function monotone(X, Y) {
  const n = X.length, h = [], s = [], m = []; for (let i = 0; i < n - 1; i++) { h[i] = X[i + 1] - X[i]; s[i] = (Y[i + 1] - Y[i]) / h[i]; }
  m[0] = s[0] * 0.8; m[n - 1] = 0; for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  return (x) => { if (x <= X[0]) return Y[0]; if (x >= X[n - 1]) return Y[n - 1]; let i = 0; while (x > X[i + 1]) i++; const t = (x - X[i]) / h[i], t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * Y[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (3 * t2 - 2 * t3) * Y[i + 1] + (t3 - t2) * h[i] * m[i + 1]; };
}
