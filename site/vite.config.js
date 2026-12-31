import { defineConfig } from 'vite';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';

// Web servers and browsers keep files for some minutes. After a new version is published, an old page must not meet new
// files, or the new page old ones: so files keep their names, and every address carries the mark of the version.
const files = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? files(`${dir}/${f.name}`) : `${dir}/${f.name}`)).sort();
// The film has a mark of its own: a new sentence on the page does not send anyone for the film again.
const root = new URL('.', import.meta.url).pathname, page = createHash('sha256'), film = createHash('sha256');
for (const f of [...files(`${root}src`), `${root}index.html`]) page.update(f.slice(root.length)).update(readFileSync(f));
for (const f of files(`${root}public/film`)) film.update(`${f.slice(root.length)} ${statSync(f).size}`).update(f.endsWith('.json') ? readFileSync(f) : '');
const [version, reel] = [page, film].map((h) => h.digest('hex').slice(0, 8)), mark = (s) => s.replace(/((?:\.\/|\.\.\/|(?<=")\/?)(film|assets)\/[\w./-]+\.(?:jpg|webp|js|css))(?=["')\s])/g, (_, at, dir) => `${at}?v=${dir === 'film' ? reel : version}`);

// Relative base: the built site works from any folder or sub-path, with no server configuration.
// One page: the film that the scroll plays, and the website below it.
export default defineConfig({
  base: './',
  define: { __FILM__: JSON.stringify(`?v=${reel}`) },
  build: { target: 'es2022', assetsInlineLimit: 0, rollupOptions: { output: { entryFileNames: 'assets/[name].js', chunkFileNames: 'assets/[name].js', assetFileNames: 'assets/[name][extname]' } } },
  plugins: [{ name: 'version', apply: 'build', enforce: 'post', generateBundle: { order: 'post', handler(_, out) { for (const f of Object.values(out)) if (f.type === 'chunk') f.code = f.code.replace(/(["'`]\.\/[\w-]+\.js)(?=["'`])/g, `$1?v=${version}`); else if (/\.(css|html)$/.test(f.fileName)) f.source = mark(String(f.source)); } } }],
});
