// The film on the page. It stays on the screen while the page scrolls past it: this file reads how far the page has come, smooths
// that one number, and takes everything from it in the same frame: the place on the flight (reel.js), the title and the
// words. When nothing moves, nothing runs.
import { Reel } from './reel.js';
import { load, loading } from './loader.js';
import { onLangChange } from '../i18n.js';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)], root = document.documentElement;
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const upright = matchMedia('(max-aspect-ratio: 4/5)'), fine = matchMedia('(hover: hover) and (pointer: fine)'), less = matchMedia('(prefers-reduced-motion: reduce)');
const span = ([a, b, c, d], t) => smooth((t - a) / (b - a)) * (1 - smooth((t - c) / (d - c)));

// base: the folder of the pictures. LAST: how many screens of scroll the film takes. CAPS: when each caption comes and goes, in screens
// (from, there, until, gone); the last one stays. TITLE: when the title fades. place(data): gives the function from the
// screens of scroll to the share of the film, for the wide or the upright pictures.
export async function play({ base, LAST, CAPS, TITLE, place }) {
  const section = $('.film'), stage = $('.film__stage'), picture = $('.film__picture'), shade = $('.film__shade'), skip = $('.film__skip'), note = $('.film__note'), caps = $$('.cap'), h1 = $('h1'), foot = $('.cap__foot'), ticks = $$('.film__ticks li'), site = $('.site');
  const S = { y: scrollY, v: 0, vw: 1, vh: 1, gx: 0, gy: 0, px: 0, py: 0, t: 0, rest: 0, scale: 1, over: 0 }; let reel = null, map = null, raf = 0, last = 0, shown = false, live = true, opening = null, bar = null, top = 0;
  root.classList.add('is-film'); measure(); if (location.hash.length > 1) $(location.hash)?.scrollIntoView({ behavior: 'instant' }); S.y = scrollY; S.t = S.y / S.vh;
  const res = await fetch(`${base}film.json${__FILM__}`); if (!res.ok) throw new Error(`film ${res.status}`); const data = await res.json(); start(upright.matches ? 'tall' : 'wide');

  function start(kind) {
    const c = document.createElement('canvas'), old = reel; c.className = 'film__reel'; picture.insertBefore(c, shade); shown = false; root.classList.remove('is-rolling');
    map = place(data[kind], data); reel = new Reel(c, base, data[kind], kind, wake); reel.at = Math.round(map(S.t) * (reel.n - 1)); if (old) { old.stop(); old.canvas.remove(); } size(); words(); wake();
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
  return { S, LAST, reel: () => reel, settle() { S.y = scrollY; S.v = 0; S.rest = 1; wake(); }, pause(v) { live = !v; if (reel) reel.paused = v; if (!v) { last = performance.now(); wake(); } } };
}

// A smooth curve through the given points that never turns back (Fritsch and Carlson).
export function monotone(X, Y) {
  const n = X.length, h = [], s = [], m = []; for (let i = 0; i < n - 1; i++) { h[i] = X[i + 1] - X[i]; s[i] = (Y[i + 1] - Y[i]) / h[i]; }
  m[0] = s[0]; m[n - 1] = 0; for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  return (x) => { if (x <= X[0]) return Y[0]; if (x >= X[n - 1]) return Y[n - 1]; let i = 0; while (x > X[i + 1]) i++; const t = (x - X[i]) / h[i], t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * Y[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (3 * t2 - 2 * t3) * Y[i + 1] + (t3 - t2) * h[i] * m[i + 1]; };
}
