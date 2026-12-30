import { initLang } from './i18n.js';
import { initMenu, initJumps, initContact, contours } from './chrome.js';
import { initUnit, initForm } from './form.js';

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

// ---------------------------------------------------------------- the example card, the contact details and the demo request
initUnit(); initContact(); initForm();
