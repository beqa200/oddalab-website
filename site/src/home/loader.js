// The loading screen: the film is fetched, unpacked and drawn once before the page can be scrolled. The number and the lines of the
// logo follow what has really arrived. It is over earlier for someone who presses "Start now" or uses the menu, and nobody waits longer than MOST.
const root = document.documentElement, $ = (s) => document.querySelector(s), OFFER = 5000, MOST = 25000, LEAST = 900;
let leave = null;
export const loading = () => root.classList.contains('is-loading');
// away with it at once, without the window opening: the visitor goes somewhere else
export function drop() { if (!loading()) return false; root.classList.remove('is-loading'); $('meta[name=theme-color]').content = '#3a2a22'; leave?.(); return true; }

// reel: gives the film that is being fetched (another one when the screen is turned)
export async function load(reel) {
  clearTimeout(window.__wait); if (!loading()) return; const film = $('.film'), number = $('.load__n'), bar = $('.load__bar'), now = $('.load__now'), t0 = performance.now(); let p = 0, all = false, last = t0, said = -1, hurry = false;
  const left = new Promise((r) => { leave = () => { hurry = true; r(); }; }); now.addEventListener('click', () => leave());
  const turned = new Promise((r) => { const step = (t) => { if (!loading()) return r(); const dt = Math.min(0.1, Math.max(0, t - last) / 1000), to = all ? 1 : reel().done * 0.97; last = t; p = Math.min(1, Math.max(p, Math.min(p + (to - p) * (1 - Math.exp(-6 * dt)) + (all ? dt * 0.4 : 0), (t - t0) / LEAST))); film.style.setProperty('--p', p.toFixed(4)); const n = Math.floor(p * 100 + 0.01); if (n !== said) { number.textContent = said = n; bar.setAttribute('aria-valuenow', n); }
    if (t - t0 > OFFER && p < 0.85) now.hidden = false; if (t - t0 > MOST) leave(); if (p >= 1 || (hurry && all)) r(); else requestAnimationFrame(step); }; requestAnimationFrame(step); });
  for (let r = null; r !== reel() && !hurry;) { r = reel(); await Promise.race([r.ready, left]); }
  await reel().warm(); all = true; await turned; if (!loading()) return;
  // the window opens: it takes the title with it, which is dark on the wall and light in the sky, at the very same place
  root.classList.add('is-opening'); root.classList.remove('is-loading'); $('meta[name=theme-color]').content = '#3a2a22'; setTimeout(() => root.classList.remove('is-opening'), 1650);
}
