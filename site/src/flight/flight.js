// The draft of the new flight over Tbilisi (blender/tbilisi/): only the film and its captions, to judge movement and speed.
// When it is approved, home.js takes over these numbers and pictures, and this page goes.
import { able } from '../home/reel.js';
import { play } from '../home/film.js';
import { initLang } from '../i18n.js';
import { initJumps } from '../chrome.js';

const base = new URL('flight/', document.baseURI).href;
// The way is measured in steps (blender/tbilisi/flight.py); one step takes this many screens of scroll
const STEP = 0.8, END = 23.4, FADE = 0.36, at = (a, b) => [a * STEP, a * STEP + FADE, b * STEP - FADE, b * STEP];
const CAPS = [[-1, -0.5, 0.3, 0.7], at(1.8, 3.6), at(4.6, 6.2), at(6.7, 8.3), at(8.8, 10.3), at(12.0, 13.7), at(15.0, 17.3), [21.4 * STEP, 21.4 * STEP + FADE, 99, 100]], TITLE = [0.62, 1.0];
// the place of every picture is known (steps): between two of them it goes evenly
const place = ({ steps }) => (t) => { const s = t / STEP, n = steps.length - 1; if (s <= 0) return 0; if (s >= steps[n]) return 1; let a = 0, b = n; while (b - a > 1) { const m = (a + b) >> 1; if (steps[m] > s) b = m; else a = m; } return (a + (s - steps[a]) / (steps[b] - steps[a])) / n; };

addEventListener('pagehide', () => { try { sessionStorage.setItem('oddalab-flight-y', Math.round(scrollY)); } catch { /* private window */ } });
initLang(); initJumps(() => false);
if (able()) play({ base, LAST: END * STEP, CAPS, TITLE, place }).then((film) => { if (new URLSearchParams(location.search).has('debug')) window.__film = film; }, (e) => { console.warn('[flight]', e); document.documentElement.classList.remove('is-loading'); });
else document.documentElement.classList.remove('is-loading');
