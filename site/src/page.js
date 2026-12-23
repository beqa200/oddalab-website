// The secondary page (about.html): text and two pictures. The language, the menu, the contact details, the contours.
import { initLang } from './i18n.js';
import { initMenu, initJumps, initContact, contours } from './chrome.js';

initLang();
document.getElementById('year').textContent = new Date().getFullYear();
contours(); initMenu(); initJumps(); initContact();
// the bar turns dark over the dark half of the page, as it does at dusk on the main one
const dark = document.getElementById('about'), root = document.documentElement;
new IntersectionObserver(([e]) => root.classList.toggle('is-dusk', e.isIntersecting || e.boundingClientRect.top < 0), { rootMargin: '0px 0px -88% 0px' }).observe(dark);
