import { CONFIG } from './config.js';
import { initLang, onLangChange, t, lang } from './i18n.js';
import { initMenu, initJumps, initContact, contours } from './chrome.js';

initLang();
document.getElementById('year').textContent = new Date().getFullYear();
contours();

// ---------------------------------------------------------------- the walk behind the page (src/story.js)
// It needs WebGL 2 and AVIF pictures, which every current browser has. A visitor who asks for less motion or saves
// data, or whose browser lacks either, gets the same page standing still.
const base = new URL('film/', document.baseURI).href, debug = new URLSearchParams(location.search).has('debug');
let story = null;
const less = matchMedia('(prefers-reduced-motion: reduce)');
async function begin() {
  const { startStory, standStill } = await import('./story.js');
  if (less.matches || navigator.connection?.saveData === true) return standStill(base);
  try { story = await startStory(base); if (debug) window.__story = story; } catch (err) { console.warn('[film] standing still:', err); standStill(base); }
}
initMenu(); initJumps((id) => story?.go(id) === true);
begin();

// ---------------------------------------------------------------- walking by yourself (src/film/visit.js), loaded when it is asked for
let visit = null;
for (const b of document.querySelectorAll('[data-look]')) b.addEventListener('click', async () => {
  if (b.classList.contains('is-busy')) return; b.classList.add('is-busy');
  try {
    visit ??= import('./film/visit.js').then(({ createVisit }) => createVisit(base, { onopen: () => story?.pause(true), onclose: () => story?.pause(false) }));
    const v = await visit; if (debug) window.__visit = v; await v.start(b.dataset.look, b.dataset.evening === 'yes');
  } catch (err) { console.warn('[visit]', err); visit = null; document.getElementById('walk').scrollIntoView(); }
  b.classList.remove('is-busy');
});

// ---------------------------------------------------------------- the example card: it can be tried, and says what a request is
const unit = document.querySelector('.unit');
unit.querySelector('.unit__btn').addEventListener('click', () => { unit.dataset.state = unit.dataset.state === 'held' ? 'free' : 'held'; });

// ---------------------------------------------------------------- contact details (only what is filled in)
initContact();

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
