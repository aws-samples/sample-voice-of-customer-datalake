/**
 * The run's synth cache directory (synth-cache.ts): made when the run starts, emptied when watch mode re-runs (the
 * source may have changed), removed when the run ends. A run killed before its end leaves it in the system temp dir
 * under `voc-synth-cache-<pid>-`; the next run removes those whose process is gone.
 */
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import type { TestProject } from 'vitest/node';

import { removeDirsOfDeadProcesses, SYNTH_CACHE_ENV } from './synth-cache';

const PREFIX = 'voc-synth-cache-';

export default function setup(project: Pick<TestProject, 'onTestsRerun'>): () => void {
  const base = tmpdir();
  removeDirsOfDeadProcesses(base, PREFIX);
  const dir = mkdtempSync(join(base, `${PREFIX}${process.pid}-`));
  // Set before the workers start: each one inherits this process's environment.
  process.env[SYNTH_CACHE_ENV] = dir;
  project.onTestsRerun(() => {
    rmSync(dir, { recursive: true, force: true });
    mkdirSync(dir);
  });
  return () => {
    rmSync(dir, { recursive: true, force: true });
    delete process.env[SYNTH_CACHE_ENV];
  };
}
