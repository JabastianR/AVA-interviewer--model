// Builds ONLY the first two Mock-Live pages (landing + details) as their own small app, served at the site root "/".
// The full original room keeps building from vite.config.js and is served at /classic/.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: '/',
  plugins: [react()],
  build: { outDir: 'dist-start', emptyOutDir: true, rollupOptions: { input: 'start.html' } },
});
