/**
 * Test support: one synth per vitest run for each distinct synth input, shared by every test file and worker.
 *
 * Most suites ask for the same few synths (the whole app with the committed context, the API stack with no plugins
 * or all of them), and each file asked again: 57 files synthesized the same API stack in-process, ten the same whole
 * app out of process. The first file to ask builds it into this run's cache directory; every other file reads it
 * from there.
 *
 * What keeps a shared synth the one a file would have made itself:
 * - a run's own directory: lib/test-support/synth-cache.global-setup.ts makes it when the run starts (in
 *   {@link SYNTH_CACHE_ENV}), empties it when watch mode re-runs, and removes it when the run ends, so the source
 *   tree a synth read never changes under it;
 * - the key is the synth's whole input (`kind` and `args`, which hold everything the caller varies);
 * - never under Stryker (`STRYKER_MUTATOR_WORKER`): a mutant is switched on in the process that runs the test, so
 *   each of its synths must run with it;
 * - a synth that throws is not kept: each file that asks for it runs it again and sees the same error;
 * - each reader parses its own copy of what was written, so no file can change another file's template.
 *
 * A file that changes what a synth produces by other means (a `vi.mock` of a construct, an environment variable)
 * must not use the shared helpers for that synth; none does today (the `vi.mock` users build their stacks
 * themselves). A file that watches a synth being built (a spy on a construct's factory) wraps it in
 * {@link ownSynths} (lib/utils/python-lambda-asset.test.ts).
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

import { isRecord } from './guards';
/** Where the run's cache directory travels to the workers (set by synth-cache.global-setup.ts). */
export const SYNTH_CACHE_ENV = 'VOC_SYNTH_CACHE_DIR';
/** The marker a finished entry holds; an entry without it is still being built, or was abandoned. */
const DONE = '.done';
/** How long a waiting reader sleeps between looks at an entry another worker is building. */
const POLL_MS = 200;

/** The run's cache directory, or undefined when this process must synthesize for itself. */
export function synthCacheDir(): string | undefined {
  if (process.env.STRYKER_MUTATOR_WORKER !== undefined) return undefined;
  const dir = process.env[SYNTH_CACHE_ENV];
  return dir !== undefined && dir !== '' && existsSync(dir) ? dir : undefined;
}

/**
 * Run `body` with every synth it asks for made in this process, none read from the run's cache: for a suite that
 * observes the construction itself (a spy on a construct's factory), which a shared template would skip.
 */
export function ownSynths<T>(body: () => T): T {
  const dir = process.env[SYNTH_CACHE_ENV];
  delete process.env[SYNTH_CACHE_ENV];
  try {
    return body();
  } finally {
    if (dir !== undefined) process.env[SYNTH_CACHE_ENV] = dir;
  }
}

/** The entry name of one synth input. */
function synthCacheKey(kind: string, args: unknown): string {
  const digest = createHash('sha256').update(kind).update('\0').update(JSON.stringify(args)).digest('hex');
  return `${kind}-${digest.slice(0, 32)}`;
}

function sleep(ms: number): void {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

/** True while process `pid` exists (EPERM: it exists but belongs to another user). */
function isAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return errorCode(error) === 'EPERM';
  }
}

function errorCode(error: unknown): unknown {
  return error instanceof Error && 'code' in error ? error.code : undefined;
}

/** Remove the directories `<base>/<prefix><pid>-…` whose process `pid` is gone (a killed run or worker). */
export function removeDirsOfDeadProcesses(base: string, prefix: string): void {
  for (const name of readdirSync(base)) {
    if (!name.startsWith(prefix)) continue;
    const pid = Number.parseInt(name.slice(prefix.length).split('-')[0] ?? '', 10);
    if (Number.isInteger(pid) && pid > 0 && pid !== process.pid && !isAlive(pid)) {
      rmSync(join(base, name), { recursive: true, force: true });
    }
  }
}

/** Take the build lock of an entry (a file holding the builder's pid); false when another process holds it. */
function tryLock(lock: string): boolean {
  try {
    writeFileSync(lock, String(process.pid), { flag: 'wx' });
    return true;
  } catch (error) {
    if (errorCode(error) !== 'EEXIST') throw error;
  }
  let owner: number;
  try {
    owner = Number.parseInt(readFileSync(lock, 'utf8'), 10);
  } catch (error) {
    if (errorCode(error) === 'ENOENT') return false; // released meanwhile: look again
    throw error;
  }
  // A lock whose builder is gone (a killed worker): take it over on the next look.
  if (Number.isInteger(owner) && owner > 0 && !isAlive(owner)) rmSync(lock, { force: true });
  return false;
}

/** Build into a work directory, then move it into place whole, so a reader never sees half an entry. */
function buildEntry(entry: string, build: (dir: string) => void): void {
  const work = mkdtempSync(`${entry}.work-`);
  try {
    build(work);
    writeFileSync(join(work, DONE), '');
    // The entry exists only if an earlier builder finished it after its lock was taken over: keep that one.
    if (!existsSync(join(entry, DONE))) renameSync(work, entry);
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

/**
 * The JSON documents `build()` makes (by name), built once per run for `kind` of `args` and read back by every file
 * that asks: each caller gets its own parsed copy. Undefined when the cache is off: the caller builds them itself.
 */
export function sharedJson(kind: string, args: unknown,
  build: () => Record<string, unknown>): ((name: string) => Record<string, unknown>) | undefined {
  const entry = sharedSynth(kind, args, (dir) => {
    for (const [name, document] of Object.entries(build())) writeFileSync(join(dir, `${name}.json`), JSON.stringify(document));
  });
  if (entry === undefined) return undefined;
  return (name) => {
    const parsed: unknown = JSON.parse(readFileSync(join(entry, `${name}.json`), 'utf8'));
    if (!isRecord(parsed)) throw new Error(`${entry}/${name}.json: not an object`);
    return parsed;
  };
}

/**
 * The directory holding the synth `kind` of `args`, built by `build(dir)` the first time this run asks for it.
 * Undefined when the cache is off ({@link synthCacheDir}): the caller then synthesizes for itself, as before.
 * Throws what `build` throws, and keeps nothing then.
 */
export function sharedSynth(kind: string, args: unknown, build: (dir: string) => void): string | undefined {
  const root = synthCacheDir();
  if (root === undefined) return undefined;
  const entry = join(root, synthCacheKey(kind, args));
  const lock = `${entry}.lock`;
  for (;;) {
    if (existsSync(join(entry, DONE))) return entry;
    if (tryLock(lock)) return buildLocked(entry, lock, build);
    sleep(POLL_MS);
  }
}

/** Build `entry` (unless another builder finished it meanwhile) while holding its lock, then release the lock. */
function buildLocked(entry: string, lock: string, build: (dir: string) => void): string {
  try {
    if (!existsSync(join(entry, DONE))) buildEntry(entry, build);
    return entry;
  } finally {
    rmSync(lock, { force: true });
  }
}
