// Playwright and a Chrome for the tool scripts (stills, screenshots, checks). They are not needed to build the site.
//   npm i -D playwright && npx playwright install chromium
// A system Chrome is used when there is one, otherwise the browser Playwright downloaded. CHROME=/path overrides.
import { createRequire } from 'node:module';
import fs from 'node:fs';
let chromium;
try { ({ chromium } = await import('playwright')); }
catch { ({ chromium } = createRequire(process.env.PLAYWRIGHT_DIR || '/opt/node-tools/node_modules/')('playwright')); }
export { chromium };
export const executablePath = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/chromium'].find((p) => fs.existsSync(p));
// Run in the page: scroll the tour's timeline to progress t (0..1). The timeline is the track inside the tour when
// there is one (the page goes on through the rooms after it), otherwise the whole section.
export const toProgress = (t) => { const el = document.querySelector('.scroll3d'), track = el.querySelector('.scroll3d__track'), r = el.getBoundingClientRect(); scrollTo({ top: scrollY + r.top + t * (track && track.offsetHeight ? track.offsetHeight : r.height - innerHeight), behavior: 'instant' }); };
