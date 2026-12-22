import { defineConfig } from 'vite';

// Relative base: the built site works from any folder or sub-path, with no server configuration.
// Two pages: the scroll-driven main page, and one plain page for the team, about and contact sections.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 900, rollupOptions: { input: { main: 'index.html', about: 'about.html' } } },
});
