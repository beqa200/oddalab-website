// The secondary page (about.html): text only. The language, the menu and the contact details, nothing else.
import { initLang } from './i18n.js';
import { initMenu, initJumps, initReveals, initContact } from './chrome.js';

initLang();
document.getElementById('year').textContent = new Date().getFullYear();
document.documentElement.classList.add('explaining');        // the header of a text page is the header of the explanation
initMenu(); initJumps(); initReveals(); initContact();
