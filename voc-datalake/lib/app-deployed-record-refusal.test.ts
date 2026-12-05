/**
 * A synth the deployed record's read refuses leaves no assembly a later `cdk deploy --app cdk.out` could deploy: bin/
 * runs `new cdk.App({ autoSynth: false })`, so nothing is written after the refusal (an App left to auto-synth on
 * `beforeExit` with CDK_OUTDIR set would write the whole assembly), and the refusal removes a manifest an earlier synth
 * left in the outdir (the CLI never clears cdk.out). The outdir is found, and seeded with such a stale manifest, by
 * watching synth-app.ts's `mkdtempSync` (in this file alone, so nothing else sees the stand-in).
 */
import { existsSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';

import { afterAll, describe, expect, it, vi } from 'vitest';

import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead } from './test-support/synth-app';

const made = vi.hoisted(() => ({ dirs: new Array<string>() }));
vi.mock('node:fs', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:fs')>();
  return {
    ...actual,
    mkdtempSync: (...args: Parameters<typeof actual.mkdtempSync>) => {
      const dir = String(actual.mkdtempSync(...args));
      made.dirs.push(dir);
      // An earlier synth's assembly, as a reused cdk.out holds it.
      if (basename(dir).startsWith('voc-synth-')) writeFileSync(join(dir, 'manifest.json'), '{"version":"stale"}');
      return dir;
    },
  };
});
afterAll(cleanupAssemblyDirs);

describe('a refused synth', () => {
  it('leaves no manifest in its output directory, a stale one removed', () => {
    const deployedRead: FakeDeployedRead = {
      parameterName: '/voc/projects/workspaces-native',
      answer: { kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' },
    };
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(/The read of SSM parameter/);
    const outdirs = made.dirs.filter((dir) => basename(dir).startsWith('voc-synth-'));
    expect(outdirs).toHaveLength(1);
    expect(outdirs.map((dir) => existsSync(join(dir, 'manifest.json')))).toStrictEqual([false]);
  }, SYNTH_TIMEOUT_MS);
});
