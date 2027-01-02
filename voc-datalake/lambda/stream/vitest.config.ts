import { availableParallelism } from 'node:os';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  // The SPA modules a cross-side spec loads (runtime/spa-reasoning-roundtrip.test.ts) import this package's
  // shared modules as `@stream/...` (frontend/streamSource.ts); the alias resolves them here too.
  resolve: { alias: { '@stream': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: {
    // At most 32 workers (vitest's default scaled with every CPU of a big machine); availableParallelism honours taskset's
    // pin. On a small machine this is its CPU count, one more than vitest's default.
    maxWorkers: Math.min(32, availableParallelism()),
    // Workers start with V8's WebAssembly trap handler off, but not under Stryker (STRYKER_MUTATOR_WORKER), whose
    // threads pool refuses the flag. Why: frontend/vitest.config.ts. Pinned by src/worker-flags.test.ts.
    execArgv: process.env.STRYKER_MUTATOR_WORKER === undefined ? ['--disable-wasm-trap-handler'] : [],
    globals: true,
    environment: 'node',
    include: ['src/**/*.test.ts'],
    // The per-file coverage gate (docs/coverage-gate.md) reads this through scripts/validate.sh, which adds
    // `--coverage.enabled --coverage.reporter=json-summary` on the command line.
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json'],
      include: ['src/**/*.ts'],
      // Spec files and test-only data (`*-fixtures.ts`, `__fixtures__/`) are not production code.
      exclude: ['src/**/*.test.ts', 'src/**/*-fixtures.ts', 'src/**/__fixtures__/**'],
    },
  },
});
