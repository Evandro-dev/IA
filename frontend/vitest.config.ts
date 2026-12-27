import { defineConfig, mergeConfig } from 'vitest/config';
import vite from './vite.config.ts';
export default mergeConfig(
  vite,
  defineConfig({
    test: {
      environment: 'jsdom',
      include: ['src/**/*.test.{ts,tsx}'],
      coverage: { provider: 'v8', reporter: ['text', 'html'] },
    },
  }),
);
