import { defineConfig } from 'vite';

// Relative base: the built site works from any folder or sub-path, with no server configuration.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 },
});
