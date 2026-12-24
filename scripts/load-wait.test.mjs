// scripts/lib/load-wait.sh (7.105.00; macOS and the machine's CPUs 7.445.01): validate.sh's CodeQL step waits while
// the 5-minute load average is at or over its limit (VOC_CODEQL_MAX_LOAD, else 0.85 x the machine's online CPUs), at
// most VOC_CODEQL_MAX_WAIT minutes. Runs the real script on a fake /proc/loadavg (VALIDATE_LOADAVG_FILE), a fake
// machine CPU count (VALIDATE_MACHINE_CPUS), and for macOS a stand-in system name and sysctl (VALIDATE_UNAME,
// VALIDATE_SYSCTL).
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, describe, it } from 'node:test';

const SCRIPT = new URL('./lib/load-wait.sh', import.meta.url).pathname;
let dir;
let loadavg;

before(() => {
  dir = mkdtempSync(join(tmpdir(), 'load-wait-'));
  loadavg = join(dir, 'loadavg');
});
after(() => rmSync(dir, { recursive: true, force: true }));

/** Writes the fake load file atomically, so the script never reads it half-written. */
function setLoad(one, five, fifteen) {
  writeFileSync(`${loadavg}.new`, `${one} ${five} ${fifteen} 3/1000 42\n`);
  renameSync(`${loadavg}.new`, loadavg);
}

/** The script's env: the fake file and CPU count, no CI, a short interval; then `extra`. */
function envWith(extra = {}) {
  const env = { ...process.env, VALIDATE_LOADAVG_FILE: loadavg, VALIDATE_LOAD_WAIT_SECONDS: '0.05',
    VALIDATE_MACHINE_CPUS: '100', VALIDATE_CPUS: '' };
  delete env.GITHUB_ACTIONS;
  return { ...env, ...extra };
}

function runNow(args, extra) {
  const result = spawnSync('/bin/bash', [SCRIPT, 'codeql', ...args], { encoding: 'utf8', env: envWith(extra), timeout: 10000 });
  return { status: result.status, out: `${result.stdout}${result.stderr}` };
}

describe('load-wait.sh', () => {
  it('starts at once, saying nothing, when the 5-minute load is under the limit', () => {
    setLoad('250.00', '159.99', '300.00');
    assert.deepEqual(runNow(['160', '60']), { status: 0, out: '' });
  });

  it('reads the second field: a high 1- and 15-minute load does not hold it', () => {
    setLoad('400.00', '10.00', '400.00');
    assert.deepEqual(runNow(['160', '60']), { status: 0, out: '' });
  });

  it("takes 0.85 x the machine's CPUs as its limit when none is given", () => {
    setLoad('1.00', '84.99', '1.00');
    assert.deepEqual(runNow(['', '60']), { status: 0, out: '' });
    setLoad('1.00', '85.00', '1.00');
    const { status, out } = runNow(['', '0.001']);
    assert.equal(status, 0);
    assert.match(out.split('\n')[0], /^load-wait: codeql waits: the 5-minute load average is 85\.00, at or over 85\.00 \(0\.85 x the machine's 100 CPUs\); checking every 0\.05s, at most 0\.001 min$/);
  });

  // The load average is the whole machine's, so the limit is too: a run pinned to some of its CPUs (validate.sh's
  // node 0, or a host that narrows VoC's runs) must not hold itself to its own share of a load the others carry.
  it("holds the machine's load to the machine's CPUs, not the CPUs validate.sh sized itself for", () => {
    setLoad('1.00', '100.00', '1.00');
    assert.deepEqual(runNow(['', '60'], { VALIDATE_MACHINE_CPUS: '192', VALIDATE_CPUS: '64' }), { status: 0, out: '' });
  });

  const realTaskset = spawnSync('/bin/sh', ['-c', 'command -v taskset'], { encoding: 'utf8' }).stdout.trim();
  const machineCpus = Number(spawnSync('/bin/sh', ['-c', 'getconf _NPROCESSORS_ONLN'], { encoding: 'utf8' }).stdout.trim());
  /** The first CPU this process may run on (a run pinned elsewhere may not use CPU 0). */
  const firstCpu = () => /^Cpus_allowed_list:\s*(\d+)/m.exec(
    spawnSync('/bin/sh', ['-c', 'cat /proc/self/status'], { encoding: 'utf8' }).stdout ?? '')?.[1] ?? '0';
  it('counts every CPU of the machine when narrowed to one, with no count named', {
    skip: !(realTaskset && machineCpus >= 2) && 'needs taskset and two CPUs',
  }, () => {
    // Half the machine's CPUs: over 0.85 x the one CPU the run may use, under 0.85 x the machine's.
    setLoad('1.00', (machineCpus / 2).toFixed(2), '1.00');
    const r = spawnSync(realTaskset, ['-c', firstCpu(), '/bin/bash', SCRIPT, 'codeql', '', '0.001'],
      { encoding: 'utf8', env: envWith({ VALIDATE_MACHINE_CPUS: '' }), timeout: 10000 });
    assert.deepEqual({ status: r.status, out: `${r.stdout}${r.stderr}` }, { status: 0, out: '' });
  });

  it('starts anyway, with a warning, once it has waited its longest', () => {
    setLoad('1.00', '222.00', '1.00');
    const { status, out } = runNow(['160', '0.001']);
    assert.equal(status, 0);
    assert.deepEqual(out.trimEnd().split('\n'), [
      'load-wait: codeql waits: the 5-minute load average is 222.00, at or over 160; checking every 0.05s, at most 0.001 min',
      'load-wait: WARNING: codeql starts anyway after 0.001 min: the 5-minute load average is still 222.00 (limit 160)',
    ]);
  });

  it('runs the command after -- once it may start, with its exit code, also after the longest wait', () => {
    setLoad('1.00', '10.00', '1.00');
    assert.deepEqual(runNow(['160', '60', '--', 'bash', '-c', 'echo ran; exit 5']), { status: 5, out: 'ran\n' });
    setLoad('1.00', '222.00', '1.00');
    const { status, out } = runNow(['160', '0.001', '--', 'bash', '-c', 'echo ran']);
    assert.equal(status, 0);
    assert.match(out, /starts anyway after 0\.001 min[^\n]*\nran\n$/);
    assert.equal(runNow(['160', '60', 'bash']).status, 2);
  });

  it('does not wait in CI, when a named stand-in file is missing, or when the file holds no number', () => {
    setLoad('222.00', '222.00', '222.00');
    assert.deepEqual(runNow(['160', '60'], { GITHUB_ACTIONS: 'true' }), { status: 0, out: '' });
    // As macOS, with a loaded sysctl: only the missing stand-in's rule keeps it from reading sysctl and waiting.
    const loadedMac = { VALIDATE_UNAME: 'Darwin', VALIDATE_SYSCTL: sysctlStub('222.00', '222.00', '222.00') };
    assert.deepEqual(runNow(['160', '60'], { VALIDATE_LOADAVG_FILE: join(dir, 'none'), ...loadedMac }), { status: 0, out: '' });
    writeFileSync(loadavg, 'garbage\n');
    assert.deepEqual(runNow(['160', '60']), { status: 0, out: '' });
  });

  it('does not wait on a machine with neither /proc/loadavg nor macOS\'s sysctl', () => {
    assert.deepEqual(runNow(['160', '60'], { VALIDATE_LOADAVG_FILE: '', VALIDATE_UNAME: 'FreeBSD' }), { status: 0, out: '' });
  });

  /** A stand-in `sysctl` that prints macOS's `vm.loadavg` answer for these loads. */
  function sysctlStub(one, five, fifteen) {
    const path = join(dir, 'sysctl');
    writeFileSync(path, `#!/bin/sh\n[ "$1 $2" = "-n vm.loadavg" ] || exit 1\necho "{ ${one} ${five} ${fifteen} }"\n`, { mode: 0o755 });
    return path;
  }

  it('reads macOS\'s 5-minute load from sysctl vm.loadavg when there is no load file', () => {
    const darwin = (stub) => ({ VALIDATE_LOADAVG_FILE: '', VALIDATE_UNAME: 'Darwin', VALIDATE_SYSCTL: stub });
    assert.deepEqual(runNow(['160', '60'], darwin(sysctlStub('400.00', '10.00', '400.00'))), { status: 0, out: '' });
    const { status, out } = runNow(['160', '0.001'], darwin(sysctlStub('1.00', '222.00', '1.00')));
    assert.equal(status, 0);
    assert.deepEqual(out.trimEnd().split('\n'), [
      'load-wait: codeql waits: the 5-minute load average is 222.00, at or over 160; checking every 0.05s, at most 0.001 min',
      'load-wait: WARNING: codeql starts anyway after 0.001 min: the 5-minute load average is still 222.00 (limit 160)',
    ]);
  });

  // Only where the comma-decimal locale is installed (a Mac has it): elsewhere awk falls back to C and the case would
  // pass whatever the script does, so it skips and says so.
  const commaLocale = /^es_CL\.utf-?8$/im.test(spawnSync('/bin/sh', ['-c', 'locale -a'], { encoding: 'utf8' }).stdout ?? '');
  it('reads decimals the same in a locale whose decimal mark is a comma', {
    skip: !commaLocale && 'es_CL.UTF-8 is not installed here',
  }, () => {
    setLoad('1.00', '222.00', '1.00');
    const { status, out } = runNow(['160', '0.001'], { LC_ALL: 'es_CL.UTF-8', LC_NUMERIC: 'es_CL.UTF-8' });
    assert.equal(status, 0);
    assert.match(out, /^load-wait: codeql waits: the 5-minute load average is 222\.00, at or over 160; checking every 0\.05s, at most 0\.001 min\nload-wait: WARNING: codeql starts anyway after 0\.001 min/);
  });

  for (const [args, extra, message] of [
    [['lots', '60'], {}, /the load limit must be a number \(got lots\)/],
    [['160', 'x'], {}, /the longest wait must be a number of minutes \(got x\)/],
    [['160', '60'], { VALIDATE_LOAD_WAIT_SECONDS: '0' }, /the interval must be a number of seconds over 0 \(got 0\)/],
    [['160', '60'], { VALIDATE_LOAD_WAIT_SECONDS: '-1' }, /the interval must be a number of seconds over 0 \(got -1\)/],
    [['', '60'], { VALIDATE_MACHINE_CPUS: 'many' }, /the CPU count must be a whole number \(got many\)/],
  ]) {
    it(`refuses ${JSON.stringify([...args, extra])}`, () => {
      const { status, out } = runNow(args, extra);
      assert.equal(status, 2);
      assert.match(out, message);
    });
  }

  it('waits at the limit, says why once, and starts when the load falls under it', { timeout: 20000 }, async () => {
    setLoad('230.00', '160.00', '225.00');
    const child = spawn('/bin/bash', [SCRIPT, 'codeql', '160', '60'], { env: envWith() });
    let out = '';
    const waiting = new Promise((resolve) => {
      child.stdout.on('data', (chunk) => {
        out += chunk;
        if (out.includes('\n')) resolve();
      });
    });
    const exited = new Promise((resolve) => child.on('close', resolve));
    await waiting;
    assert.equal(child.exitCode, null);
    setLoad('120.00', '150.00', '130.00');
    assert.equal(await exited, 0);
    assert.deepEqual(out.trimEnd().split('\n'), [
      'load-wait: codeql waits: the 5-minute load average is 160.00, at or over 160; checking every 0.05s, at most 60 min',
    ]);
  });
});
