/**
 * The run's shared synths (synth-cache.ts) give each file what its own synth would have: built once per input, never
 * under Stryker, never kept when the synth throws, and emptied when watch mode re-runs.
 */
import { existsSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { synthApiTemplate } from './api-stack-template';
import { coreTemplateOf } from './core-held-policies';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from './synth-app';
import { ownSynths, sharedJson, sharedSynth, SYNTH_CACHE_ENV, synthCacheDir } from './synth-cache';
import setup from './synth-cache.global-setup';

afterAll(cleanupAssemblyDirs);

describe('a shared synth', () => {
  let root: string;
  beforeEach(() => {
    root = mkdtempSync(join(tmpdir(), 'voc-synth-cache-test-'));
    vi.stubEnv(SYNTH_CACHE_ENV, root);
    vi.stubEnv('STRYKER_MUTATOR_WORKER', undefined);
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    rmSync(root, { recursive: true, force: true });
  });

  it('is built once per input and read back by every later ask', () => {
    const build = vi.fn((dir: string) => { writeFileSync(join(dir, 'out'), 'x'); });
    const first = sharedSynth('kind', { a: 1 }, build) ?? '';
    expect(sharedSynth('kind', { a: 1 }, build)).toBe(first);
    expect(build).toHaveBeenCalledTimes(1);
    expect(existsSync(join(first, 'out'))).toBe(true);
  });

  it('is built again for another input or another kind', () => {
    const build = vi.fn();
    const first = sharedSynth('kind', { a: 1 }, build);
    expect(sharedSynth('kind', { a: 2 }, build)).not.toBe(first);
    expect(sharedSynth('other', { a: 1 }, build)).not.toBe(first);
    expect(build).toHaveBeenCalledTimes(3);
  });

  it('keeps nothing when the synth throws: the next ask runs it again', () => {
    const failing = vi.fn(() => { throw new Error('synth failed'); });
    expect(() => sharedSynth('kind', {}, failing)).toThrow('synth failed');
    expect(() => sharedSynth('kind', {}, failing)).toThrow('synth failed');
    expect(failing).toHaveBeenCalledTimes(2);
    expect(readdirSync(root)).toStrictEqual([]);
  });

  it('is off under Stryker, whose mutant is switched on in the process that runs the test', () => {
    vi.stubEnv('STRYKER_MUTATOR_WORKER', '1');
    const build = vi.fn();
    expect(synthCacheDir()).toBeUndefined();
    expect(sharedSynth('kind', {}, build)).toBeUndefined();
    expect(sharedJson('kind', {}, () => ({}))).toBeUndefined();
    expect(build).not.toHaveBeenCalled();
  });

  it('is off outside a run that made the cache directory', () => {
    vi.stubEnv(SYNTH_CACHE_ENV, undefined);
    expect(synthCacheDir()).toBeUndefined();
    vi.stubEnv(SYNTH_CACHE_ENV, join(root, 'gone'));
    expect(synthCacheDir()).toBeUndefined();
  });

  it('is off inside ownSynths, for a suite that watches the build, and back on after it, even when it throws', () => {
    expect(ownSynths(() => synthCacheDir())).toBeUndefined();
    expect(() => ownSynths(() => { throw new Error('inside'); })).toThrow('inside');
    expect(synthCacheDir()).toBe(root);
  });

  it('hands each reader its own parsed copy', () => {
    const read = sharedJson('kind', {}, () => ({ doc: { Resources: {} } }));
    expect(read).toBeDefined();
    const first = read?.('doc') ?? {};
    first.Resources = 'changed';
    expect(read?.('doc')).toStrictEqual({ Resources: {} });
  });
});

describe("the run's cache directory", () => {
  it('is made at the start, emptied on a watch re-run and removed at the end', () => {
    const before = process.env[SYNTH_CACHE_ENV];
    const rerun: (() => void)[] = [];
    const teardown = setup({ onTestsRerun: (cb) => { rerun.push(() => { void cb([]); }); } });
    try {
      const dir = process.env[SYNTH_CACHE_ENV] ?? '';
      expect(dir).not.toBe(before);
      writeFileSync(join(dir, 'entry'), 'x');
      for (const cb of rerun) cb();
      expect(readdirSync(dir)).toStrictEqual([]);
      teardown();
      expect(existsSync(dir)).toBe(false);
    } finally {
      if (before !== undefined) process.env[SYNTH_CACHE_ENV] = before;
    }
  });
});

describe('what a shared synth serves', () => {
  it('is the API stack template (and its dependency stack) a file would synthesize itself', () => {
    expect(synthCacheDir(), 'the run made no cache: vitest.config.ts globalSetup').toBeDefined();
    const shared = synthApiTemplate();
    const own = ownSynths(() => synthApiTemplate());
    expect(shared.toJSON()).toStrictEqual(own.toJSON());
    expect(coreTemplateOf(shared).toJSON()).toStrictEqual(coreTemplateOf(own).toJSON());
  }, SYNTH_TIMEOUT_MS);

  it('is the whole-app assembly a file would synthesize itself', () => {
    const shared = synthApp();
    const own = ownSynths(() => synthApp());
    expect(shared.outdir).not.toBe(own.outdir);
    expect(shared.stackNames).toStrictEqual(own.stackNames);
    for (const stack of own.stackNames) expect(shared.canonicalTemplate(stack)).toBe(own.canonicalTemplate(stack));
    expect(shared.annotations).toStrictEqual(own.annotations);
  }, SYNTH_TIMEOUT_MS);
});
