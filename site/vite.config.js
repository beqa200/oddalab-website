import { defineConfig } from 'vite';

// Relative base: the built site works from any folder or sub-path, with no server configuration.
// Pages: the scroll-driven main page, one plain page for the team, about and contact sections, and the draft that opens with the film.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0, rollupOptions: { input: { main: 'index.html', about: 'about.html', film: 'film.html', scene: 'scene.html' } } },
});
