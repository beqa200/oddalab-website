// The main page as one movement. The page scrolls as any page does; this file reads how far, smooths that one number,
// and derives everything on the screen from it in the same frame: the place on the walk, the slabs that slide in with
// the text, and the middle of the picture, which moves over to what the slab leaves free. Nothing is measured while
// scrolling. When nothing moves, nothing runs.
import { Film } from './film/player.js';
import house from './film/house.json';
import { onLangChange } from './i18n.js';

const IN = 0.42, STAY = 0.5, OUT = 0.36;                     // how much scrolling a slab takes to come, stay and go, in screens
const GAP = { product: 0, floors: 0, walk: 1.35, reserve: 0.35, light: 0.4, view: 0.9, how: 0.15 };   // extra open film before each part
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * t * (t * (6 * t - 15) + 10); };
const upright = matchMedia('(max-aspect-ratio: 4/5)'), fine = matchMedia('(hover: hover) and (pointer: fine)');

export async function startStory(base) {
  const stage = document.querySelector('.stage'), holder = stage.querySelector('.stage__film'), foot = stage.querySelector('.stage__foot'), dip = stage.querySelector('.stage__dip'), poster = stage.querySelector('.stage__poster');
  const hero = document.querySelector('.hero'), heroIn = hero.querySelector('.hero__in'), ask = document.querySelector('.ask'), root = document.documentElement;
  const parts = [...document.querySelectorAll('.chapter')].map((el) => ({ el, id: el.id, kind: el.dataset.kind, side: el.dataset.side === 'right' ? 1 : -1, u: +el.dataset.film, want: [+el.dataset.film, +(el.dataset.filmUpright ?? el.dataset.film)], pin: el.querySelector('.pin'), slab: el.querySelector('.wall, .plate, .open'), text: el.querySelector('.wall__in'), top: 0, h: 0, over: 0, w: 0, on: null }));
  const S = { y: scrollY, v: 0, goal: scrollY, u: 0, vh: 1, vw: 1, sh: 1, sheet: false, px: 0, py: 0, gx: 0, gy: 0, scale: 1 };
  let film = null, raf = 0, last = 0, map = null, shown = false, dusk = null, live = true;

  // ---- the film: one cut for screens wider than high, one for upright ones ----
  let making = null;
  async function open(tall) {
    const dir = `${base}${tall ? 'tall' : 'wide'}/`, res = await fetch(dir + 'film.json'); if (!res.ok) throw new Error('film ' + res.status);
    const data = await res.json(), canvas = document.createElement('canvas'), next = new Film(canvas, dir, data, { keep: tall ? 7 : 9 }); next.tall = tall; next.coarse = S.scale < 1;
    next.dist = data.keys.reduce((a, k, i) => (a.push(i ? a[i - 1] + Math.hypot(...k.p.map((v, d) => v - data.keys[i - 1].p[d])) : 0), a), []);
    for (const p of parts) { const want = p.want[tall ? 1 : 0]; p.u = data.keys.reduce((a, k) => (Math.abs(k.u - want) < Math.abs(a - want) ? k.u : a), 9); }   // the walk rests on a keyframe, where the picture is exact
    next.onready = wake; next.onload = wake; holder.append(canvas); const old = film; film = next; shown = false; measure(); film.here = film.at(S.u).i; await next.test(film.here); film.loadAll(navigator.connection?.effectiveType === '3g' ? 2 : 5); if (old) { old.canvas.remove(); old.stop(); } wake();
  }
  function size() {
    if (!film) return; const w = S.vw, h = S.sh, k = Math.min(devicePixelRatio || 1, 2), W = Math.min(w * k, film.tall ? 900 : 1920, 1080 * 1.1 * w / h * (film.tall ? 2 : 1)) * S.scale, c = film.canvas, a = Math.round(W), b = Math.round(W * h / w);
    if (c.width !== a || c.height !== b) { c.width = a; c.height = b; }
  }

  // ---- measuring: at the start, and when the window, the language or a typeface changes ----
  function measure() {
    S.vw = root.clientWidth; S.vh = parts[0].pin.clientHeight; S.sh = stage.clientHeight; S.sheet = upright.matches;
    for (const p of parts) { p.over = p.text ? Math.max(0, p.text.scrollHeight - S.vh) : 0; if (S.sheet && p.kind !== 'open') p.over = Math.max(0, p.slab.scrollHeight - S.vh * 0.8); p.el.style.height = `${Math.round(S.vh * (1 + IN + STAY + OUT) + p.over)}px`; p.el.style.marginTop = `${Math.round(S.vh * ((GAP[p.id] ?? 0) - 0.35))}px`; }
    for (const p of parts) { const r = p.el.getBoundingClientRect(); p.top = r.top + scrollY; p.h = r.height; p.w = p.slab.offsetWidth; p.sh = p.slab.offsetHeight; p.rest = p.top + S.vh * (IN + STAY / 2) + p.over / 2; }
    S.ask = ask.getBoundingClientRect().top + scrollY - (S.sheet ? 72 : 0); S.end = Math.min(S.ask, root.scrollHeight - innerHeight);
    // the walk slows down where there is something to read, and goes on after it
    const X = [0], Y = [0]; parts.forEach((p, i) => { const a = parts[i - 1] || { rest: 0, u: 0 }, b = parts[i + 1] || { rest: S.end, u: 1 }, d = Math.min(S.vh * STAY / 2 + p.over / 2, (p.rest - a.rest) / 3, (b.rest - p.rest) / 3), e = 0.3 * d * Math.min((p.u - a.u) / (p.rest - a.rest), (b.u - p.u) / (b.rest - p.rest)); X.push(p.rest - d, p.rest, p.rest + d); Y.push(p.u - e, p.u, p.u + e); });
    map = monotone([...X, S.end], [...Y, 1]); size(); S.goal = scrollY; wake();
  }

  // ---- one frame ----
  function frame(now) {
    raf = 0; const dt = Math.min(0.05, (now - last) / 1000 || 0.016), fresh = now - last < 200; last = now;
    // a critically damped spring: follows at once, never overshoots, and gives the same movement at any frame rate
    const w = 11, d = S.y - S.goal, e = Math.exp(-w * dt), k = (S.v + w * d) * dt; S.y = S.goal + (d + k) * e; S.v = (S.v - w * k) * e;
    const still = Math.abs(S.y - S.goal) < 0.1 && Math.abs(S.v) < 1; if (still) { S.y = S.goal; S.v = 0; }
    const g = 1 - Math.exp(-4.5 * dt); S.px += (S.gx - S.px) * g; S.py += (S.gy - S.py) * g; const calm = Math.abs(S.gx - S.px) + Math.abs(S.gy - S.py) < 0.002;
    const y = S.y, vh = S.vh; S.u = map(y); if (film && y > 2) film.moved = true;

    // the slabs, and how much of the screen they take
    let cx = 0, cy = 0, night = 0, line = 0;
    for (const p of parts) {
      const t = y - p.top, a = t / (IN * vh), b = (p.h - vh - t) / (OUT * vh), on = t > -0.02 * vh && t < p.h - vh * 0.98; if (!on) { if (p.on !== false) { p.on = false; place(p, 0, 0); } continue; }
      p.on = true; const s = Math.min(smooth(a), smooth(b)); place(p, s, p.over ? clamp((t - IN * vh * 0.9) / (p.h - vh * (1 + IN * 0.9 + OUT * 0.9))) * p.over : 0);
      if (p.kind === 'open') { night = Math.max(night, s); } else if (S.sheet) cy = Math.max(cy, s * p.sh / S.sh); else if (p.kind === 'wall') cx -= p.side * s * p.w / S.vw;
      if (p.id === 'floors') line = s; if (p.id === 'light') turn(p);
    }
    const lead = clamp(y / (0.42 * vh)), over = clamp((S.ask - y) / vh); if (S.sheet) cy = Math.max(cy, Math.min(0.62, 1 - over) * 0.9);
    if (S.sheet) cy = Math.max(cy, 0.33 * (1 - smooth((y / vh - 0.22) / 0.5)));                          // on the first screen the house stands above the headline
    heroIn.style.opacity = S.sheet ? 1 - clamp(y / (0.3 * vh)) ** 2 : 1 - lead * lead; foot.style.opacity = Math.max(1 - smooth(S.sheet ? (y / vh - 0.4) / 0.6 : y / (0.75 * vh)), night * 0.74);
    const dark = S.u > 0.7; if (dark !== dusk) { dusk = dark; root.classList.toggle('is-dusk', dark); }

    let busy = false;
    if (film) {
      busy = film.prepare(S.u, S.v); const c = film.at(S.u), deep = depthAt(S.u), pace = Math.abs(S.v) * dt, along = mix(film.dist[c.i], film.dist[c.j], c.f);
      // the eye leans with the pointer, round what it is looking at; on foot it also rises and falls a little with every step
      const lean = [S.px * 0.011 * deep, -S.py * 0.006 * deep], foot_ = onFoot(S.u) / (1 + (pace / 40) ** 2), step = along * Math.PI / 0.74, shift = [lean[0] + Math.sin(step) * 0.007 * foot_, lean[1] + Math.cos(step * 2) * 0.009 * foot_];
      const aspect = S.vw / S.sh, F = film.keys[0].t[0] / film.keys[0].t[1], tx = (aspect >= F ? c.t : c.t * aspect / F) * 0.965, lens = [cx + lean[0] / deep / tx, cy * 0.96 + lean[1] / deep / tx * aspect];
      if (smaller) { smaller = false; size(); }                                                                  // a new size wipes the canvas, so it is set only just before it is drawn on
      const t0 = performance.now(); if (film.draw(S.u, { shift, zoom: 0.965, lens }) && !shown) { shown = true; film.canvas.classList.add('is-on'); setTimeout(() => { poster.style.visibility = 'hidden'; }, 700); }
      mark(line); if (fresh && !still) watch(now, performance.now() - t0);
    }
    if (!still || !calm || busy) wake();
  }
  function wake() { if (!raf && live) { raf = requestAnimationFrame(frame); } }
  function place(p, s, lift) {
    const k = p.slab.style;
    if (p.kind === 'open') { k.opacity = s; k.transform = `translate3d(0,${((1 - s) * 40).toFixed(1)}px,0)`; }
    else if (S.sheet) k.transform = `translate3d(0,${((1 - s) * (p.sh + 30) + (p.sh > S.vh * 0.8 ? p.over - lift : 0)).toFixed(1)}px,0)`;
    else if (p.kind === 'plate') { k.transform = `translate3d(${((1 - s) * -(p.w + 80)).toFixed(1)}px,0,0)`; }
    else { k.transform = `translate3d(${(p.side * (1 - s) * (p.w + 90)).toFixed(1)}px,0,0)`; p.text.style.transform = `translate3d(${(p.side * (1 - s) * -0.22 * p.w).toFixed(1)}px,${(-lift).toFixed(1)}px,0)`; }
    const seen = s > 0; if (seen !== p.seen) { p.seen = seen; if (p.kind !== 'open') k.opacity = seen ? 1 : 0; k.pointerEvents = seen ? '' : 'none'; }
  }

  // ---- the floors, marked on the building where it stands in the picture ----
  const svg = stage.querySelector('.marks'), area = svg.querySelector('.marks__fill'), stroke = svg.querySelector('.marks__line'), tag = stage.querySelector('.marks__tag'), buttons = [...document.querySelectorAll('[data-floor]')];
  let floor = 3, drawn = 0, lit = 1;
  function choose(n) {
    floor = n; lit = 0; for (const b of buttons) b.setAttribute('aria-pressed', String(+b.dataset.floor === n));
    const b = buttons.find((x) => +x.dataset.floor === n), said = b.querySelector('em').textContent; tag.firstElementChild.textContent = n; tag.lastElementChild.textContent = b.querySelector('span').textContent + (said ? `, ${said}` : ''); wake();
  }
  for (const b of buttons) b.addEventListener('click', () => choose(+b.dataset.floor)); choose(3); onLangChange(() => { choose(floor); requestAnimationFrame(measure); });
  function mark(line) {
    if (line < 0.02 && !drawn) return; drawn = line >= 0.02; svg.style.opacity = tag.style.opacity = drawn ? line : 0; if (!drawn || film.view?.apart) return;
    const E = house.edges, L = house.levels, k = Math.max(0, floor - 2), up = Math.min(4, floor - 1), z0 = floor === 1 ? 0.25 : L[floor - 1] + 0.52, z1 = floor === 5 ? L[5] - 0.2 : L[floor] - 0.45, W = S.vw, H = S.sh;
    const run = (P, z) => { const Q = P.map(([x, y]) => film.project([x, y, z])); let a = 0, b = Q.length - 1; Q.forEach((q, i) => { if (!q) return; if (!Q[a] || q[0] < Q[a][0]) a = i; if (!Q[b] || q[0] > Q[b][0]) b = i; }); return Q.slice(Math.min(a, b), Math.max(a, b) + 1).filter(Boolean).map((q) => [q[0] * W, q[1] * H]); };
    const low = run(E[k], z0), high = run(E[floor === 1 ? 0 : up], z1), path = (Q) => Q.map((q) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join('L'); if (low.length < 2 || high.length < 2) return;
    area.setAttribute('d', `M${path(low)}L${path(high.reverse())}Z`); stroke.setAttribute('d', `M${path(low)}`);
    const end = low.reduce((a, q) => (Math.abs(q[0] - W * (S.sheet ? 0.3 : 0.62)) < Math.abs(a[0] - W * (S.sheet ? 0.3 : 0.62)) ? q : a)); tag.style.transform = `translate3d(${clamp(end[0], 12, W - 260).toFixed(1)}px,${clamp(end[1] - 23, 90, H * (S.sheet ? 0.4 : 0.92)).toFixed(1)}px,0)`;
  }

  // ---- day turning into night, in the bedroom ----
  const dial = document.querySelector('.dial'); let sun = -1;
  function turn(p) { const v = Math.round(clamp((S.u - 0.5) / 0.22) * 200) / 200; if (v !== sun) { sun = v; dial.style.setProperty('--sun', (0.45 + v * 0.55).toFixed(3)); p.slab.style.setProperty('--shade', (v * 0.24).toFixed(3)); } }

  // ---- if the machine cannot keep up, the picture gives way before the movement does ----
  let slow = 0, seenAt = 0, smaller = false;
  function watch(now) { const gap = now - seenAt; seenAt = now; if (gap > 200) return; slow = slow * 0.94 + (gap > 24 ? 0.06 : 0); if (slow > 0.55 && S.scale > 0.5) { S.scale *= 0.8; film.coarse = true; slow = 0; smaller = true; } }

  // ---- events ----
  addEventListener('scroll', () => { S.goal = scrollY; wake(); }, { passive: true });
  if (fine.matches) { addEventListener('pointermove', (e) => { S.gx = e.clientX / S.vw * 2 - 1; S.gy = e.clientY / S.sh * 2 - 1; wake(); }, { passive: true }); document.addEventListener('pointerleave', () => { S.gx = S.gy = 0; wake(); }); }
  let size0 = [innerWidth, innerHeight];
  addEventListener('resize', () => { const [w, h] = size0; if (!fine.matches && w === innerWidth && Math.abs(h - innerHeight) < 170) return; size0 = [innerWidth, innerHeight]; measure(); S.y = S.goal = scrollY; if (film && film.tall !== upright.matches && !making) making = open(upright.matches).finally(() => { making = null; }); });
  document.fonts?.ready.then(measure);
  measure(); S.y = S.goal; await open(upright.matches);

  // ---- a link to a part of the page: near ones are scrolled to; for far ones the picture dips, so that the visit is not run through ----
  const where = (id) => { const p = parts.find((x) => x.id === id); return p ? p.top + S.vh * (IN + 0.06) : id === 'demo' ? S.ask : null; };
  function go(id) {
    const y = !id || id === 'top' ? 0 : where(id); if (y == null) return false;
    if (Math.abs(y - scrollY) < S.vh * 1.9) scrollTo({ top: y, behavior: 'smooth' });
    else { dip.classList.add('is-on'); setTimeout(() => { scrollTo({ top: y, behavior: 'instant' }); S.goal = S.y = scrollY; S.v = 0; wake(); setTimeout(() => dip.classList.remove('is-on'), 260); }, 240); }
    return true;
  }
  // the keyboard can reach a link on a slab that has slid away: the page then moves to where the slab stands
  document.addEventListener('focusin', (e) => { const p = parts.find((x) => x.el.contains(e.target)); if (!p || !e.target.matches(':focus-visible')) return; const t = scrollY - p.top; if (t < S.vh * IN * 0.9 || t > p.h - S.vh * (1 + OUT * 0.9)) requestAnimationFrame(() => go(p.id)); });
  if (location.hash.length > 1 && where(location.hash.slice(1)) != null) { scrollTo({ top: where(location.hash.slice(1)), behavior: 'instant' }); S.goal = S.y = scrollY; wake(); }
  return { go, S, parts, film: () => film, uAt: (y) => map(y), measure, pause(v) { live = !v; if (film) film.paused = v; if (!v) { last = performance.now(); wake(); } } };
}

// How far away things are along the walk, in metres: the pointer moves the eye in proportion.
const DEEP = [[0, 45], [0.05, 32], [0.1, 18], [0.15, 10], [0.2, 6.5], [0.3, 5], [0.6, 4.5], [0.74, 6], [0.8, 14], [0.88, 17], [1, 40]];
function depthAt(u) { for (let i = 1; i < DEEP.length; i++) if (u <= DEEP[i][0]) { const [a, x] = DEEP[i - 1], [b, y] = DEEP[i]; return mix(x, y, (u - a) / (b - a)); } return DEEP.at(-1)[1]; }
const onFoot = (u) => clamp((u - 0.2) / 0.05) * clamp((0.79 - u) / 0.05);
// A smooth curve through the given points that never turns back (Fritsch and Carlson).
function monotone(X, Y) {
  const n = X.length, h = [], s = [], m = []; for (let i = 0; i < n - 1; i++) { h[i] = Math.max(1, X[i + 1] - X[i]); s[i] = (Y[i + 1] - Y[i]) / h[i]; }
  m[0] = s[0] * 0.7; m[n - 1] = s[n - 2] * 0.5; for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  return (x) => { if (x <= X[0]) return Y[0]; if (x >= X[n - 1]) return Y[n - 1]; let i = 0; while (x > X[i + 1]) i++; const t = (x - X[i]) / h[i], t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * Y[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (3 * t2 - 2 * t3) * Y[i + 1] + (t3 - t2) * h[i] * m[i + 1]; };
}

// The page standing still: less motion asked for, data saving, no WebGL 2 or no AVIF. The picture behind the text is
// one still for each part, and changes when the next part is read.
export function standStill(base) {
  document.documentElement.classList.add('is-still'); const holder = document.querySelector('.stage__film'), tall = upright.matches ? '-m' : '', names = { product: 'pond', floors: 'floors', walk: 'living', reserve: 'kitchen', light: 'bedroom', view: 'terrace', how: 'garden', demo: 'end' };
  const seen = new IntersectionObserver((list) => {
    for (const e of list) if (e.isIntersecting) {
      const n = names[e.target.id]; let img = n && holder.querySelector(`[data-still="${n}"]`); if (n && !img) { img = new Image(); img.className = 'still'; img.dataset.still = n; img.alt = ''; img.src = `${base}still/${n}${tall}.jpg`; holder.append(img); }
      const show = () => { for (const x of holder.children) x.classList.toggle('is-on', x === img); }; if (img && !img.complete) img.onload = show; else show();
      document.documentElement.classList.toggle('is-dusk', ['light', 'view', 'how', 'demo'].includes(e.target.id));
    }
  }, { rootMargin: '-45% 0px -45% 0px' });
  for (const el of document.querySelectorAll('.hero, .chapter, .ask')) seen.observe(el);
}
