import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api/v1/': 'http://core-api:8000' } },
  test: { environment: 'jsdom', setupFiles: ['./src/test/setup.ts'], maxWorkers: 2 },
});
