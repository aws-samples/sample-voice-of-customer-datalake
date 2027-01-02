import { describe, expect, it, vi } from 'vitest';

// Pins vitest.config.ts's worker flag; the reason is in the frontend's vitest.config.ts.
describe('the vitest worker', () => {
  it("runs with V8's WebAssembly trap handler off (--disable-wasm-trap-handler, vitest.config.ts)", () => {
    // Stryker's own runs (below) get none, and its initial test run runs this spec too.
    expect(process.execArgv.includes('--disable-wasm-trap-handler')).toBe(process.env.STRYKER_MUTATOR_WORKER === undefined);
  });

  it('passes no worker flag under Stryker, whose threads pool refuses it (ERR_WORKER_INVALID_EXEC_ARGV)', async () => {
    // The config loaded again with Stryker's variable set as its runner sets it (this package is CommonJS, so a node of
    // its own would not load the config as a module; the frontend and stream specs use one).
    vi.stubEnv('STRYKER_MUTATOR_WORKER', '1');
    vi.resetModules();
    try {
      const { default: config } = await import('../../vitest.config');
      expect(config.test?.execArgv).toStrictEqual([]);
    } finally {
      vi.unstubAllEnvs();
    }
  });
});
