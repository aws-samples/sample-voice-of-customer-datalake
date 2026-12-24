import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    globals: true,
    environment: 'node',
    include: ['lib/**/*.test.ts', 'scripts/**/*.test.ts'],
    // Each test file synthesizes into its own temp dir, removed when the file ends (a bare
    // `new cdk.App()` otherwise leaves a ~340 MB cdk.out* in $TMPDIR per synth).
    setupFiles: ['lib/test-support/cdk-tmpdir.setup.ts'],
    // One synth per run for each distinct synth input, shared by every file (lib/test-support/synth-cache.ts).
    globalSetup: ['lib/test-support/synth-cache.global-setup.ts'],
    // Files run in parallel, on a bounded pool. This used to be `fileParallelism:
    // false`: two suites shell out to a whole-app `cdk synth`, and on a cold run
    // parallel files once pushed api-stack.test.ts's heaviest case past the 5s
    // default. Measured again (2026-10-07, 41 files / 795 tests, 12-core Mac):
    // serial 89s, 4 workers 30s, 8 workers 20s; the slowest IN-PROCESS case at
    // 4 workers was 2.8s (the cdk-nag pass in api-stack-jobs.test.ts), the
    // out-of-process synth cases (SYNTH_TIMEOUT_MS) 7–11s. Four workers keep
    // most of the gain and leave headroom under the 5s default; the default
    // timeout itself stays put deliberately — raising it globally would make a
    // hung test take minutes to report. scripts/validate.sh, which runs this
    // suite beside three other lanes, passes its own --testTimeout for load.
    //
    // Sharing synthesized templates across files was measured then (2026-10-07, 122 in-process synths, ~13 s of
    // CPU) and not done. By 8.00.00 the suite had 233 files and 57 of them synthesized the same API stack, so each
    // distinct synth input is now built once per run and read by every file (lib/test-support/synth-cache.ts);
    // module isolation per file is unchanged (a file's own `vi.mock` users build their own stacks).
    fileParallelism: true,
    pool: 'forks',
    maxWorkers: 4,
    // Workers start with V8's WebAssembly trap handler off, but not under Stryker (STRYKER_MUTATOR_WORKER), whose
    // threads pool refuses the flag. Why: frontend/vitest.config.ts. Pinned by lib/test-support/worker-flags.test.ts.
    execArgv: process.env.STRYKER_MUTATOR_WORKER === undefined ? ['--disable-wasm-trap-handler'] : [],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['lib/**/*.ts'],
      exclude: ['lib/**/*.test.ts'],
    },
  },
});
