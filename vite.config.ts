import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      '@cue': path.resolve(__dirname, './src/_cue_core')
    }
  },
  build: {
    sourcemap: true
  }
});
