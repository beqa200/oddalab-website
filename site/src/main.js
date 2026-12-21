import { CONFIG } from './config.js';
import { initLang, onLangChange, t, lang } from './i18n.js';

initLang();
document.getElementById('year').textContent = new Date().getFullYear();

const calm = matchMedia('(prefers-reduced-motion: reduce)');
const section = document.querySelector('.scroll3d'), explain = document.getElementById('explain'), jump = document.querySelector('.demo-jump');

// ---------------------------------------------------------------- where the visitor is on the page
// The way to the demo request is not there at the start: the envelope arrives once the visitor has scrolled well
// into the visit. From the explanation on, the page is "explaining" (the header says so in its own way).
let queued = false;
function place() {
  queued = false;
  const far = scrollY > innerHeight * 1.2, reading = explain.getBoundingClientRect().top < innerHeight * 0.55;
  if (far && jump.hidden) { jump.hidden = false; void jump.offsetWidth; }
  jump.classList.toggle('is-in', far);
  jump.tabIndex = far ? 0 : -1;
  document.documentElement.classList.toggle('explaining', reading);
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

// ---------------------------------------------------------------- the visit
// With 3D the scroll moves a camera. Without it (data saving, less motion asked for, no WebGL) the same visit is a
// column of pictures, and each fades in as it comes on screen: that is all the motion there is.
function pictures() {
  section.classList.add('scroll3d--static');
  const stills = [...section.querySelectorAll('.still')];
  if (!('IntersectionObserver' in window)) { for (const el of stills) el.classList.add('is-in'); return; }
  const seen = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add('is-in'); seen.unobserve(e.target); }
  }, { threshold: 0.12 });
  for (const el of stills) seen.observe(el);
}

let tour = null;
if (navigator.connection?.saveData === true || calm.matches) pictures();
else {
  try {
    const { startTour, createWalk, createStory } = await import('./tour.js');   // three.js loads after the first still is on screen
    tour = await startTour(section);
    if (!tour) pictures();                                   // no WebGL: the rig has said so
    else {
      // from the last stop on the page walks through the apartment, and the visitor can take the camera in any room
      const walk = await createWalk(tour, section);
      // what the picture shows besides the model, and the two things in the model that the scroll changes
      const story = createStory(tour, walk, section), step = tour.onFrame;
      tour.onFrame = (dt) => { const a = step ? step(dt) === true : false, b = story.update(dt) === true; return a || b; };
      tour.invalidate();
      if (new URLSearchParams(location.search).has('debug')) window.__oddalab = { tour, walk, story };
    }
  } catch (err) {
    console.warn('[tour] falling back to pictures:', err);
    pictures();
  }
}

// ---------------------------------------------------------------- the route on the plan draws as the steps are read
// Without script, or with reduced motion, the route is simply there (the stylesheet's default).
const plan = document.getElementById('plan-figure'), steps = document.getElementById('steps');
if (plan && steps && !calm.matches) {
  let waiting = false;
  const draw = () => {
    waiting = false;
    const beside = plan.getBoundingClientRect().top < steps.getBoundingClientRect().bottom;      // the plan stands beside the steps; on a narrow screen it follows them
    const r = (beside ? steps : plan).getBoundingClientRect(), from = innerHeight * 0.82, span = beside ? r.height : r.height * 0.7;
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
