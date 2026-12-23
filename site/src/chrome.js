// What both pages have around their content: the contours along the slabs, the menu behind its button, links that move
// within the page, and the contact details from src/config.js.
import { CONFIG } from './config.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)');

// Seven contours, the mark of the logo: the edge of the slab is the first, these are the other six. Drawn only.
export function contours() {
  for (const slab of document.querySelectorAll('.wall, .ask__in, [data-contours]')) {
    const box = document.createElement('div'); box.className = 'contours'; box.setAttribute('aria-hidden', 'true');
    for (let n = 1; n < 7; n++) { const i = document.createElement('i'); i.style.setProperty('--n', n); box.append(i); }
    slab.prepend(box);
  }
}

// On a wide screen the links stand in the bar. Where there is no room for them, a button opens them.
export function initMenu() {
  const btn = document.querySelector('.menu-btn'), menu = document.getElementById('site-menu'), root = document.documentElement;
  if (!btn || !menu) return;
  let openedAt = 0;
  const isOpen = () => root.classList.contains('menu-open');
  const set = (open, refocus = false) => { root.classList.toggle('menu-open', open); btn.setAttribute('aria-expanded', String(open)); if (open) { openedAt = scrollY; menu.querySelector('a')?.focus({ preventScroll: true }); } else if (refocus) btn.focus({ preventScroll: true }); };
  btn.addEventListener('click', () => set(!isOpen()));
  menu.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && isOpen()) set(false, true); });
  addEventListener('pointerdown', (e) => { if (isOpen() && !e.target.closest('#site-menu, .menu-btn')) set(false); });
  addEventListener('scroll', () => { if (isOpen() && Math.abs(scrollY - openedAt) > 48) set(false); }, { passive: true });
}

// A link to a place on this page. The main page knows where its slabs stand (go); otherwise the place is scrolled to.
// Either way the place takes the focus, so the keyboard goes on from there.
export function initJumps(go = () => false) {
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const id = a.getAttribute('href').slice(1), el = id && id !== 'top' ? document.getElementById(id) : null;
    if (id && id !== 'top' && !el) return;
    e.preventDefault();
    if (!go(id)) { const y = el ? el.getBoundingClientRect().top + scrollY : 0; scrollTo({ top: y, behavior: calm.matches || Math.abs(y - scrollY) > innerHeight * 2 ? 'instant' : 'smooth' }); }
    if (el) { if (!el.matches('a, button, input, textarea, [tabindex]')) el.tabIndex = -1; el.focus({ preventScroll: true }); }
    history.replaceState(null, '', el ? `#${id}` : location.pathname + location.search);
  });
}

// Email, phone and address, as far as src/config.js has them.
export function initContact() {
  const contact = document.getElementById('contact-list');
  if (!contact) return;
  const icons = {
    email: '<path d="M4 6h16v12H4zM4 7l8 6 8-6"/>',
    phone: '<path d="M6 3h4l1.5 5-2.5 1.5a11 11 0 0 0 5.5 5.5L16 12.5l5 1.5v4a2 2 0 0 1-2 2A16 16 0 0 1 4 5a2 2 0 0 1 2-2Z"/>',
    address: '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
  };
  const row = (kind, text, href) => {
    const li = document.createElement('li');
    li.innerHTML = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${icons[kind]}</svg>`;
    const el = document.createElement(href ? 'a' : 'span'); el.textContent = text; if (href) el.href = href;
    li.append(el); contact.append(li);
  };
  if (CONFIG.email) row('email', CONFIG.email, `mailto:${CONFIG.email}`);
  if (CONFIG.phone) row('phone', CONFIG.phone, `tel:${CONFIG.phone.replace(/[^+\d]/g, '')}`);
  if (CONFIG.address) row('address', CONFIG.address);
  contact.hidden = !contact.children.length;
}
