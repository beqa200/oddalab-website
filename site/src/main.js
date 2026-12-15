import { CONFIG } from './config.js';
import { initLang, onLangChange, t, lang } from './i18n.js';

initLang();
document.getElementById('year').textContent = new Date().getFullYear();

// ---------------------------------------------------------------- header, and where you are
const header = document.querySelector('.site-header');
const nav = document.getElementById('site-nav');
const menuBtn = document.getElementById('menu-btn');
const scenes = [...document.querySelectorAll('.scene')];
const links = new Map([...nav.querySelectorAll('.site-nav__list a')].map((a) => [a.getAttribute('href').slice(1), a]));
const calm = matchMedia('(prefers-reduced-motion: reduce)');
let queued = false;

// "Here" is one line across the screen, a little above the middle: the scene it crosses is the current one, and its
// name is marked in the header. Each scene on screen also learns how far it is from the middle (--v, 1 below the
// screen to -1 above it), which lets its render drift a little against the light behind it.
function place() {
  queued = false;
  header.classList.toggle('is-solid', scrollY > 24);
  const line = Math.min(innerHeight * 0.42, 380), marks = [];
  let here = null;
  for (const el of scenes) {
    const r = el.getBoundingClientRect();
    if (r.top <= line && r.bottom > line) here = el;
    if (!calm.matches && r.bottom > 0 && r.top < innerHeight) marks.push([el, ((r.top + r.height / 2 - innerHeight / 2) / ((innerHeight + r.height) / 2)).toFixed(3)]);
  }
  for (const [el, v] of marks) el.style.setProperty('--v', v);
  for (const [id, a] of links) { if (here?.id === id) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); }
}
const ask = () => { if (!queued) { queued = true; requestAnimationFrame(place); } };
addEventListener('scroll', ask, { passive: true }); addEventListener('resize', ask); place();

// What arrives on screen settles into place, once. The class that hides things first is added here, so a page
// whose script never ran, or a visitor who asked for less motion, simply sees everything.
if ('IntersectionObserver' in window && !calm.matches) {
  document.documentElement.classList.add('reveals');
  const seen = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add('is-in'); seen.unobserve(e.target); }
  }, { rootMargin: '0px 0px -10% 0px', threshold: 0.06 });
  for (const el of document.querySelectorAll('[data-reveal]')) seen.observe(el);
}
// On the three cards the light follows the pointer.
for (const el of document.querySelectorAll('.role')) {
  el.addEventListener('pointermove', (e) => { const r = el.getBoundingClientRect(); el.style.setProperty('--mx', `${(e.clientX - r.left).toFixed(0)}px`); el.style.setProperty('--my', `${(e.clientY - r.top).toFixed(0)}px`); });
}

function setMenu(open) {
  nav.classList.toggle('is-open', open); header.classList.toggle('menu-open', open); menuBtn.setAttribute('aria-expanded', String(open));
  document.documentElement.style.overflow = open ? 'hidden' : '';
}
matchMedia('(min-width: 1321px)').addEventListener('change', () => setMenu(false));
menuBtn.addEventListener('click', () => setMenu(!nav.classList.contains('is-open')));
nav.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
addEventListener('keydown', (e) => { if (e.key === 'Escape' && nav.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); } });

// ---------------------------------------------------------------- the scroll tour
const section = document.querySelector('.scroll3d');
const stopButtons = [...section.querySelectorAll('.tour-rail [data-goto]')];
function markStop(name) {
  for (const b of stopButtons) { if (b.dataset.goto === name) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); }
}
markStop('hero');

let tour = null;
const saveData = navigator.connection?.saveData === true;
if (saveData) {
  section.classList.add('scroll3d--static');                 // respect data saving: pictures instead of the 3D model
} else {
  try {
    const { startTour, createWalk } = await import('./tour.js');   // three.js loads after the headline and first still are on screen
    tour = await startTour(section, { onStop: markStop });
    // each tick of the rail goes where its stop is on the timeline, so the line that fills it is true to the scroll
    if (tour) for (const b of stopButtons) { const stop = tour.stops.find((x) => x.name === b.dataset.goto); if (stop) b.parentElement.style.setProperty('--t', stop.t); }
    // at the last stop the visitor can take the camera and walk around the apartment
    const walk = tour ? await createWalk(tour, section) : null;
    if (new URLSearchParams(location.search).has('debug')) window.__oddalab = { tour, walk };
  } catch (err) {
    console.warn('[tour] falling back to pictures:', err);
    section.classList.add('scroll3d--static');
  }
}
// Buttons that move the tour: the "Start tour" button and the stop list. Without 3D they scroll to the stop's block.
section.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-goto]'); if (!btn) return;
  if (tour) tour.scrollToStop(btn.dataset.goto);
  else section.querySelector(`[data-stop="${btn.dataset.goto}"]`)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
});

// ---------------------------------------------------------------- the route on the plan draws as the steps are read
// Without script, or with reduced motion, the route is simply there (the stylesheet's default).
const plan = document.getElementById('plan-figure'), steps = document.getElementById('steps');
if (plan && steps && !calm.matches) {
  const beside = matchMedia('(min-width: 1081px)');         // the plan stays beside the steps; below that it follows them
  let waiting = false;
  const draw = () => {
    waiting = false;
    const r = (beside.matches ? steps : plan).getBoundingClientRect(), from = innerHeight * 0.82, span = beside.matches ? r.height : r.height * 0.7;
    plan.style.setProperty('--route', Math.min(1, Math.max(0, (from - r.top) / span)).toFixed(3));
  };
  const redraw = () => { if (!waiting) { waiting = true; requestAnimationFrame(draw); } };
  addEventListener('scroll', redraw, { passive: true }); addEventListener('resize', redraw); draw();
}

// ---------------------------------------------------------------- contact details (only what is filled in)
const contact = document.getElementById('contact-list');
const icons = {
  email: '<path d="M4 6h16v12H4zM4 7l8 6 8-6"/>',
  phone: '<path d="M6 3h4l1.5 5-2.5 1.5a11 11 0 0 0 5.5 5.5L16 12.5l5 1.5v4a2 2 0 0 1-2 2A16 16 0 0 1 4 5a2 2 0 0 1 2-2Z"/>',
  address: '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
};
function row(kind, text, href) {
  const li = document.createElement('li');
  li.innerHTML = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${icons[kind]}</svg>`;
  const el = document.createElement(href ? 'a' : 'span'); el.textContent = text; if (href) el.href = href;
  li.append(el); contact.append(li);
}
if (CONFIG.email) row('email', CONFIG.email, `mailto:${CONFIG.email}`);
if (CONFIG.phone) row('phone', CONFIG.phone, `tel:${CONFIG.phone.replace(/[^+\d]/g, '')}`);
if (CONFIG.address) row('address', CONFIG.address);
contact.hidden = !contact.children.length;

// ---------------------------------------------------------------- demo request
const form = document.getElementById('demo-form');
const status = document.getElementById('form-status');
const fields = [['name', 'err.name'], ['company', 'err.company'], ['email', 'err.email']];
let shown = null;                                            // last status, so it can follow a language switch

function fieldError(name, key) {
  const input = form.elements[name], box = document.getElementById(`f-${name}-err`);
  const bad = name === 'email' ? !/^\S+@\S+\.\S+$/.test(input.value.trim()) : !input.value.trim();
  input.setAttribute('aria-invalid', String(bad));
  if (bad) { box.textContent = t(key); box.hidden = false; input.setAttribute('aria-describedby', box.id); }
  else { box.hidden = true; input.removeAttribute('aria-describedby'); }
  return bad;
}
function show(kind, titleKey, textKey, withEmail = false) {
  shown = [kind, titleKey, textKey, withEmail];
  status.dataset.kind = kind;
  document.getElementById('form-status-title').textContent = t(titleKey);
  const p = document.getElementById('form-status-text'); p.textContent = t(textKey);
  if (withEmail && CONFIG.email) { const a = document.createElement('a'); a.href = `mailto:${CONFIG.email}`; a.textContent = CONFIG.email; p.append(' ', a, '.'); }
  status.hidden = false;
}
// A message clears as soon as its field is put right. Waiting for blur would move the
// button between press and release, and the click on "Request a demo" would be lost.
for (const [name, key] of fields) {
  for (const type of ['input', 'blur']) form.elements[name].addEventListener(type, () => { if (form.elements[name].getAttribute('aria-invalid') === 'true') fieldError(name, key); });
}
onLangChange(() => {
  for (const [name, key] of fields) if (form.elements[name].getAttribute('aria-invalid') === 'true') fieldError(name, key);
  if (shown) show(...shown);
});

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const bad = fields.filter(([name, key]) => fieldError(name, key));
  if (bad.length) { form.elements[bad[0][0]].focus(); return; }
  const data = Object.fromEntries(new FormData(form)); data.language = lang();
  const button = form.querySelector('[type="submit"]');
  if (CONFIG.formEndpoint) {
    button.disabled = true;
    try {
      const res = await fetch(CONFIG.formEndpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(data) });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      form.reset(); show('ok', 'sent.t', 'sent.p');
    } catch { show('warn', 'fail.t', 'fail.p'); }
    button.disabled = false;
  } else if (CONFIG.email) {
    const body = [`${data.name}, ${data.company}`, data.email, data.phone, '', data.message].filter((v) => v !== undefined).join('\n');
    location.href = `mailto:${CONFIG.email}?subject=${encodeURIComponent(`${t('mail.subject')}: ${data.company}`)}&body=${encodeURIComponent(body)}`;
    show('ok', 'mail.t', 'mail.p', true);
  } else {
    show('warn', 'unset.t', 'unset.p');
  }
});
