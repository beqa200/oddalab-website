import { defineConfig } from 'vite';

// Relative base: the built site works from any folder or sub-path, with no server configuration.
// One page: the film that the scroll plays, and the website below it.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0 },
});
