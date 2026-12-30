import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Dev: Vite on :5173, API proxied to the Spring Boot backend on :8000.
// Build: output goes into Spring Boot's static folder, so the backend
// serves the checkout app itself at http://localhost:8000/app/
export default defineConfig({
  plugins: [react()],
  base: '/app/',
  server: {
    port: 5173,
    proxy: {
      '/payments': 'http://localhost:8000',
      '/api': 'http://localhost:8000',
      '/recovery': 'http://localhost:8000',
      '/reconciliation': 'http://localhost:8000',
      '/bank-statement.csv': 'http://localhost:8000',
      '/outbox': 'http://localhost:8000',
    },
  },
  build: {
    outDir: '../src/main/resources/static/app',
    emptyOutDir: true,
  },
});
