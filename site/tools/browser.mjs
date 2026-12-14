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
