// The draft of the new flight over Tbilisi (blender/tbilisi/): only the film and its captions, to judge movement and speed.
// When it is approved, home.js takes over these numbers and pictures, and this page goes.
import { able } from '../home/reel.js';
import { play } from '../home/film.js';
import { initLang } from '../i18n.js';
import { initJumps } from '../chrome.js';

const base = new URL('flight/', document.baseURI).href;
// The way is measured in steps (blender/tbilisi/flight.py). How many screens of scroll one step takes, from which place on:
// more where the camera turns round in the rooms or goes up the house close to the wall, so that it never whirls
const TEMPO = [[0, 0.8], [6.4, 0.8], [6.9, 1], [8.3, 1], [8.7, 0.8], [10.2, 0.8], [10.7, 1.15], [11.4, 1.15], [11.8, 0.95], [12.9, 0.95], [13.3, 1.15], [18.2, 1.15], [18.7, 0.9], [19.6, 0.9], [20, 1.15], [21, 1.15], [21.6, 0.85], [23.4, 0.85]], FINE = 100;
const WAY = [0]; for (let i = 1, k = 0; i <= TEMPO.at(-1)[0] * FINE; i++) { const s = (i - 0.5) / FINE; while (s > TEMPO[k + 1][0]) k++; const [a, p] = TEMPO[k], [b, q] = TEMPO[k + 1]; WAY.push(WAY.at(-1) + (p + (q - p) * (s - a) / (b - a)) / FINE); }
// between two known places it goes evenly: where x stands in the rising list L, as a number between 0 and its last place
const find = (L, x) => { let a = 0, b = L.length - 1; if (x <= L[0]) return 0; if (x >= L[b]) return b; while (b - a > 1) { const m = (a + b) >> 1; if (L[m] > x) b = m; else a = m; } return a + (x - L[a]) / (L[b] - L[a]); };
const screens = (s) => WAY[Math.min(WAY.length - 1, Math.round(s * FINE))], LAST = WAY.at(-1), FADE = 0.36, at = (a, b) => [screens(a), screens(a) + FADE, screens(b) - FADE, screens(b)];
const CAPS = [[-1, -0.5, 0.3, 0.7], at(1.8, 3.6), at(4.6, 6.2), at(6.7, 8.2), at(8.8, 10.3), at(12.0, 13.6), at(15.0, 16.9), [screens(21.4), screens(21.4) + FADE, 99, 100]], TITLE = [0.62, 1.0];
const place = ({ steps }) => (t) => find(steps, find(WAY, t) / FINE) / (steps.length - 1);

addEventListener('pagehide', () => { try { sessionStorage.setItem('oddalab-flight-y', Math.round(scrollY)); } catch { /* private window */ } });
initLang(); initJumps(() => false);
if (able()) play({ base, LAST, CAPS, TITLE, place }).then((film) => { if (new URLSearchParams(location.search).has('debug')) window.__film = film; }, (e) => { console.warn('[flight]', e); document.documentElement.classList.remove('is-loading'); });
else document.documentElement.classList.remove('is-loading');
