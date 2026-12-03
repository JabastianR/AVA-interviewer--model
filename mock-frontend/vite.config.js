import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: process.env.VITE_BASE || '/',   // Docker build keeps '/', served at the gateway root
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true,
    proxy: {
      // Proxy API calls (LiveKit token, legacy avatar list) → Node server
      '/api': {
        target: 'http://localhost:3001',
        changeOrigin: true,
      },
      // Proxy WebSocket calls → FastAPI backend (for later)
      '/ws': {
        target: 'ws://localhost:9001',
        ws: true,
        changeOrigin: true,
      },
    },
  },
  optimizeDeps: {
    // Force-include packages that might be lazy-loaded
    include: [
      'react',
      'react-dom',
      '@livekit/components-react',
      'livekit-client',
    ],
  },
});
