// scripts/validate-sampler.mjs: the opt-in, read-only sampler a full validate starts when VALIDATE_SAMPLE=1 (free
// memory, swap in use, live vitest workers and the 1-minute load, every few seconds, into the run's samples.tsv).
// Runs the real module and the real script on a fake /proc (VALIDATE_SAMPLER_PROC). Each spec waits for a state
// (a file's rows, a process's exit), never for a fixed time, with a bound, so a slow machine is slower, not red.
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, describe, it } from 'node:test';
import { HEADER, countVitestWorkers, parseMeminfo, sample } from './validate-sampler.mjs';

const SCRIPT = new URL('./validate-sampler.mjs', import.meta.url).pathname;
const VALIDATE = new URL('./validate.sh', import.meta.url).pathname;
const MEMINFO = 'MemTotal:       2097152 kB\nMemFree:          10240 kB\nMemAvailable:    1048576 kB\nSwapTotal:        204800 kB\nSwapFree:         102400 kB\n';
const WORKER = ['/usr/bin/node', '/repo/frontend/node_modules/vitest/dist/workers/forks.js'];
const WORKER_WITH_OPTIONS = ['/usr/bin/node', '--conditions', 'node', '/repo/frontend/node_modules/vitest/dist/workers/forks.js'];
const MAIN = ['/usr/bin/node', '/repo/frontend/node_modules/.bin/vitest', 'run'];
const BOUND_MS = 20_000;   // the longest any wait below lasts before the spec says what did not happen
let proc;

/** A fake /proc: meminfo, loadavg and one numbered folder per process, its cmdline NUL-separated as the kernel's. */
function fakeProc(processes) {
  const dir = mkdtempSync(join(tmpdir(), 'sampler-proc-'));
  writeFileSync(join(dir, 'meminfo'), MEMINFO);
  writeFileSync(join(dir, 'loadavg'), '97.25 80.00 60.00 3/1000 42\n');
  processes.forEach((argv, k) => {
    mkdirSync(join(dir, String(100 + k)));
    writeFileSync(join(dir, String(100 + k), 'cmdline'), `${argv.join('\0')}\0`);
  });
  mkdirSync(join(dir, 'self'));   // not a process number: never read
  return dir;
}

/** Polls `check` every 20 ms until it is true; false once BOUND_MS has passed. */
async function until(check) {
  for (const end = Date.now() + BOUND_MS; Date.now() < end;) {
    if (check()) return true;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  return check();
}

const rowsOf = (file) => (existsSync(file) ? readFileSync(file, 'utf8').trim().split('\n') : []);
/** A process's one-letter state ('Z' a zombie), or '': /proc/<pid>/stat, else (no /proc: macOS) `ps -o stat=`. */
const stateOf = (pid) => {
  try {
    const stat = readFileSync(`/proc/${pid}/stat`, 'utf8');
    return stat[stat.lastIndexOf(')') + 2];
  } catch {
    if (existsSync('/proc/self/stat')) return '';
  }
  const ps = spawnSync('ps', ['-o', 'stat=', '-p', String(pid)], { encoding: 'utf8', timeout: 10_000 });
  return ps.status === 0 ? ps.stdout.trim().charAt(0) : '';
};
/** Still running: reachable and not a zombie (where nothing reaps orphans, a stopped process stays one). */
const running = (pid) => {
  try { process.kill(pid, 0); } catch { return false; }
  return stateOf(pid) !== 'Z';
};
const exited = (child) => new Promise((resolve) => { if (child.exitCode !== null) resolve(child.exitCode); else child.on('exit', resolve); });
/** The child's exit code, or 'running' once BOUND_MS has passed; the timer is cleared either way. */
async function exitWithin(child) {
  const timer = {};
  const bound = new Promise((resolve) => { timer.id = setTimeout(() => resolve('running'), BOUND_MS); });
  try {
    return await Promise.race([exited(child), bound]);
  } finally {
    clearTimeout(timer.id);
  }
}
/** The first line a child prints, within BOUND_MS. */
async function firstLine(child) {
  const timer = {};
  try {
    return await Promise.race([
      new Promise((resolve) => child.stdout.once('data', (chunk) => resolve(String(chunk).trim()))),
      new Promise((_, reject) => { timer.id = setTimeout(() => reject(new Error('no output within the bound')), BOUND_MS); }),
    ]);
  } finally {
    clearTimeout(timer.id);
  }
}

before(() => { proc = fakeProc([WORKER, WORKER_WITH_OPTIONS, MAIN, ['/bin/bash', '-c', 'echo vitest/dist/workers/forks.js']]); });
after(() => rmSync(proc, { recursive: true, force: true }));

describe('validate-sampler', () => {
  it('reads the memory the kernel says is available and the swap in use, in MB', () => {
    assert.deepEqual(parseMeminfo(MEMINFO), { availableMb: 1024, swapUsedMb: 100 });
  });

  it('counts a missing swap line as no swap in use, and a missing MemAvailable as unknown', () => {
    assert.deepEqual(parseMeminfo('MemTotal: 1 kB\n'), { availableMb: null, swapUsedMb: 0 });
  });

  it('counts only vitest\'s forked workers (node running its forks.js, after any node options), not the main vitest or a shell naming it', () => {
    // the shell's argument is a path forks.js's own pattern matches: only the node-binary check keeps it out
    const shell = ['/bin/sh', '/repo/frontend/node_modules/vitest/dist/workers/forks.js'];
    assert.equal(countVitestWorkers([WORKER, WORKER_WITH_OPTIONS, MAIN, shell, ['/bin/bash', '-c', 'echo vitest/dist/workers/forks.js']]), 2);
  });

  it('makes one row from a /proc: time, available MB, swap MB, workers, load', () => {
    assert.equal(sample(proc, new Date('2026-11-29T19:00:05Z')), '2026-11-29T19:00:05Z\t1024\t100\t2\t97.25');
    assert.equal(HEADER, 'time\tmem_available_mb\tswap_used_mb\tvitest_workers\tload1');
  });

  it('writes its header and rows while its --parent runs, and stops by itself once that parent has gone', async () => {
    const out = join(proc, 'samples.tsv');
    const parent = spawn('/bin/sleep', ['60']);
    const sampler = spawn(process.execPath, [SCRIPT, out, '0.05', '--parent', String(parent.pid)],
      { env: { ...process.env, VALIDATE_SAMPLER_PROC: proc } });
    assert.ok(await until(() => rowsOf(out).length >= 3), 'no two rows while the parent ran');
    parent.kill();
    const code = await exitWithin(sampler);
    sampler.kill();
    const rows = rowsOf(out);
    assert.equal(code, 0);
    assert.equal(rows[0], HEADER);
    assert.match(rows.at(-1), /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\t1024\t100\t2\t97\.25$/);
  });

  it('stops by itself when the shell that started it exits (it is handed to another parent)', async () => {
    const out = join(proc, 'orphan.tsv');
    const keeper = spawn('/bin/sleep', ['60']);   // a --parent that stays: only the reparent can stop it
    // the shell starts it, says its pid, then exits only when told (after the header shows ppid was read)
    const shell = spawn('/bin/bash', ['-c', `"${process.execPath}" "${SCRIPT}" "${out}" 0.05 --parent ${keeper.pid} & echo $!; read -r _`],
      { env: { ...process.env, VALIDATE_SAMPLER_PROC: proc } });
    const pid = Number(await firstLine(shell));
    assert.ok(await until(() => rowsOf(out)[0] === HEADER), 'the sampler never wrote its header');
    shell.stdin.end('\n');
    await exited(shell);
    const stopped = await until(() => !running(pid));
    if (!stopped) process.kill(pid);
    keeper.kill();
    assert.equal(stopped, true, 'the sampler ran on after the shell that started it had exited');
  });

  it('counts an exited --parent that nobody has reaped yet (a zombie, which a signal 0 still reaches) as gone', async () => {
    // a parent that forks a child that exits at once, and never waits for it: the child stays a zombie
    const holder = spawn('python3', ['-I', '-c', 'import os,sys,time\npid=os.fork()\nif pid==0: os._exit(0)\nprint(pid,flush=True)\ntime.sleep(60)']);
    const zombie = Number(await firstLine(holder));
    assert.ok(await until(() => stateOf(zombie) === 'Z'), `process ${zombie} never became a zombie`);
    const out = join(proc, 'zombie.tsv');
    const sampler = spawn(process.execPath, [SCRIPT, out, '0.05', '--parent', String(zombie)],
      { env: { ...process.env, VALIDATE_SAMPLER_PROC: proc } });
    const code = await exitWithin(sampler);
    sampler.kill();
    holder.kill();
    assert.equal(code, 0, 'the sampler ran on while its --parent was a zombie');
  });

  it('is started by validate.sh only when VALIDATE_SAMPLE=1, and none of its samplers outlives the run', () => {
    const run = (extra, step) => {
      const logDir = mkdtempSync(join(tmpdir(), 'sampler-validate-'));
      const result = spawnSync('/bin/bash', [VALIDATE, '--dry-run', '--only', 'python-tests'], {
        encoding: 'utf8', timeout: 120_000,
        env: { ...process.env, VALIDATE_LOG_DIR: logDir, VALIDATE_DRY_RUN_CMD: step(join(logDir, 'samples.tsv')), VALIDATE_SAMPLE_SECONDS: '0.1', ...extra },
      });
      const rows = rowsOf(join(logDir, 'samples.tsv'));
      // this run's own sampler only (its log folder is in its command line), whatever else the machine runs
      const left = spawnSync('pgrep', ['-f', join(logDir, 'samples.tsv')], { encoding: 'utf8' }).stdout.trim();
      rmSync(logDir, { recursive: true, force: true });
      return { status: result.status, rows, left };
    };
    // off: no file is ever coming, so the step is a short sleep; on: the step waits (at most 20 s) for the header
    assert.deepEqual(run({ VALIDATE_SAMPLE: '' }, () => 'sleep 0.3'), { status: 0, rows: [], left: '' });
    const on = run({ VALIDATE_SAMPLE: '1' }, (file) => `for _ in $(seq 400); do [ -s '${file}' ] && break; sleep 0.05; done`);
    assert.equal(on.status, 0);
    assert.equal(on.rows[0], HEADER);
    assert.equal(on.left, '');
  });

  it('refuses to start without an output file, a --parent, or an interval from 0.01 to 3600 s', async () => {
    const parent = String(process.pid);
    for (const args of [[], [join(proc, 'x.tsv'), '1'], [join(proc, 'x.tsv'), '0', '--parent', parent],
      [join(proc, 'x.tsv'), 'Infinity', '--parent', parent], [join(proc, 'x.tsv'), '3601', '--parent', parent]]) {
      const sampler = spawn(process.execPath, [SCRIPT, ...args], { env: { ...process.env, VALIDATE_SAMPLER_PROC: proc } });
      assert.equal(await exited(sampler), 2, args.join(' '));
    }
  });
});
