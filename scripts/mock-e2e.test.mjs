// scripts/mock-e2e.sh (7.185.00; 7.217.00): the dev-mock e2e step. Its plan (--plan) shows the commands with the
// mock's flags, each server asked for port 0, and starts nothing; a run starts the mock, reads the port it bound from
// its ready line, starts Vite the same way with the mock's port, runs Playwright on both and exits with its code; on
// every exit it stops only what it started. The servers and Playwright are stubs (MOCK_E2E_*_CMD), so nothing heavy
// runs: a stub binds the port it is asked for (0: any) and prints the ready line its real server prints.
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, describe, it } from 'node:test';

const SCRIPT = join(dirname(new URL(import.meta.url).pathname), 'mock-e2e.sh');
const work = mkdtempSync(join(tmpdir(), 'mock-e2e-test-'));
after(() => rmSync(work, { recursive: true, force: true }));

// The ready lines the real servers print, with the port they bound (mock-server.js; Vite's "Local:" line).
const READY = { MOCK_E2E_API_PORT: 'Mock API server running at http://localhost:%d (bound to 127.0.0.1)',
  MOCK_E2E_SITE_PORT: '  ➜  Local:   http://127.0.0.1:%d/' };
/** A stub server's node code: listens on 127.0.0.1:$<portVar> (0: any free port) and prints its ready line. */
const listens = (portVar) => `const s=require('net').createServer();s.listen(Number(process.env.${portVar}),'127.0.0.1',()=>console.log('${READY[portVar]}'.replace('%d',s.address().port)))`;
/** A stub server: as listens(), until it is stopped. */
const server = (portVar) => `exec node -e "${listens(portVar)}"`;
/** The second pass (the @switched tests), stubbed: its Vite as the first's, its Playwright a pass. */
const SWITCHED = { MOCK_E2E_SWITCHED_VITE_CMD: server('MOCK_E2E_SITE_PORT'), MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: 'exit 0' };
const STUBS = { MOCK_E2E_MOCK_CMD: server('MOCK_E2E_API_PORT'), MOCK_E2E_VITE_CMD: server('MOCK_E2E_SITE_PORT'), ...SWITCHED };

// One run, not the default three shards: the tests of one run's behaviour set it (the shards' tests name their count).
const ONE_SHARD = { MOCK_E2E_SHARDS: '1' };

/** The script with `env` (a plan shows the real commands; a run gets the second pass's stubs unless `env` names its own);
 * one shard unless `env` names a count, and a key set to null is unset (the default count). */
function run(env, args = []) {
  const passes = args.includes('--plan') ? {} : SWITCHED;
  const merged = { ...process.env, ...ONE_SHARD, MOCK_E2E_OUT: mkdtempSync(join(work, 'out-')), ...passes, ...env };
  return spawnSync('/bin/bash', [SCRIPT, ...args], {
    encoding: 'utf8', timeout: 60_000,
    env: Object.fromEntries(Object.entries(merged).filter(([, value]) => value !== null)),
  });
}

/** Whether 127.0.0.1:<port> accepts a connection now. */
function answers(port) {
  return spawnSync('node', ['-e', `require('net').connect(${port},'127.0.0.1').on('connect',()=>process.exit(0)).on('error',()=>process.exit(1))`]).status === 0;
}

/** A port free on 127.0.0.1 now (asked of the OS, then let go). */
const freePort = () => Number(spawnSync('node', ['-e', "const s=require('net').createServer();s.listen(0,'127.0.0.1',()=>{console.log(s.address().port);s.close()})"], { encoding: 'utf8' }).stdout.trim());

/** TERMs `child` once `ready()` holds (checked every 100 ms), or after `maxMs`; resolves with its exit code. */
function termOnce(child, ready, maxMs) {
  const began = Date.now();
  const poll = setInterval(() => {
    if (ready() || Date.now() - began > maxMs) { clearInterval(poll); child.kill('SIGTERM'); }
  }, 100);
  return new Promise((resolve) => { child.on('exit', (code) => resolve(code)); });
}

const planned = (stdout) => Object.fromEntries([...stdout.matchAll(/^ {2}(\w+) +(.*)$/gm)].map((m) => [m[1], m[2]]));

describe('mock-e2e.sh --plan', () => {
  it('lets each server pick its port on 127.0.0.1 and name it, shows the mock run, and starts nothing', () => {
    const { status, stdout } = run({}, ['--plan']);
    const plan = planned(stdout);
    assert.equal(status, 0);
    assert.deepEqual([plan.api, plan.site], ['127.0.0.1:0 (the mock picks a free port and names it)',
      '127.0.0.1:5173 or the next free port (Vite picks it and names it)']);
    // (every command reads its ports from the environment when it runs: the asked ones, then the bound ones)
    assert.match(plan.mock, /PORT=\$MOCK_E2E_API_PORT exec node mock-server\.js$/);
    assert.match(plan.vite, /VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http:\/\/127\.0\.0\.1:\$MOCK_E2E_API_PORT exec npx vite --host 127\.0\.0\.1$/);
    assert.match(plan.run, /E2E_MOCK=1 E2E_SITE=http:\/\/127\.0\.0\.1:\$MOCK_E2E_SITE_PORT E2E_API=http:\/\/127\.0\.0\.1:\$MOCK_E2E_API_PORT /);
  });

  it('runs the @switched tests apart: the first pass leaves them out, the second runs only them on a switched Vite', () => {
    const plan = planned(run({}, ['--plan']).stdout);
    assert.match(plan.run, / --grep-invert '@switched\( \|\$\)'$/);
    assert.match(plan.vite2, /VITE_PROJECTS_PER_WORKSPACE=true VITE_API_ENDPOINT=http:\/\/127\.0\.0\.1:\$MOCK_E2E_API_PORT exec npx vite --host 127\.0\.0\.1$/);
    assert.doesNotMatch(plan.vite, /VITE_PROJECTS_PER_WORKSPACE/);
    assert.match(plan.run2, /E2E_MOCK=1 E2E_SITE=http:\/\/127\.0\.0\.1:\$MOCK_E2E_SITE_PORT E2E_API=http:\/\/127\.0\.0\.1:\$MOCK_E2E_API_PORT /);
    assert.match(plan.run2, / --grep '@switched\( \|\$\)' --pass-with-no-tests$/);
  });

  it('keeps a port it is given (MOCK_E2E_API_PORT, MOCK_E2E_SITE_PORT), for a fixed pair; Vite strict on it', () => {
    const plan = planned(run({ MOCK_E2E_API_PORT: '3419', MOCK_E2E_SITE_PORT: '5419' }, ['--plan']).stdout);
    assert.deepEqual([plan.api, plan.site], ['127.0.0.1:3419', '127.0.0.1:5419']);
    assert.match(plan.vite, /--host 127\.0\.0\.1 --port 5419 --strictPort$/);
  });
});

describe('the validate.sh step', () => {
  it('is in the opt-in lane with the recorded assistant evals, and its own group, so --only e2e-mock selects it alone', () => {
    const validate = join(dirname(SCRIPT), 'validate.sh');
    const { status, stdout } = spawnSync('/bin/bash', [validate, '--list', '--lane', 'e2e'], { encoding: 'utf8' });
    const rows = stdout.split('\n').filter((line) => /\be2e-mock\b|^e2e /.test(line));
    assert.equal(status, 0);
    assert.deepEqual(rows.map((line) => line.split(/\s{2,}/)),
      [['e2e', 'e2e-mock', 'e2e: dev mock'], ['e2e', 'evals', 'evals: assistant (recorded)']]);
    const only = spawnSync('/bin/bash', [validate, '--list', '--only', 'e2e-mock'], { encoding: 'utf8' });
    assert.deepEqual(only.stdout.split('\n').filter((line) => /^e2e /.test(line)).map((line) => line.split(/\s{2,}/)[1]), ['e2e-mock']);
  });

  it('is opt-in: a run that does not name it leaves it out; its group or its lane takes it', () => {
    const validate = join(dirname(SCRIPT), 'validate.sh');
    const dry = (args) => spawnSync('/bin/bash', [validate, '--dry-run', ...args], { encoding: 'utf8', timeout: 120_000,
      env: { ...process.env, VOC_VALIDATE_JOBS: '', VOC_VALIDATE_RAM: 'off', VALIDATE_LOG_DIR: mkdtempSync(join(work, 'vlog-')) } }).stdout;
    const starts = (out) => /\] start +e2e: dev mock$/m.test(out);
    assert.deepEqual([starts(dry([])), starts(dry(['--only', 'repo'])), starts(dry(['--only', 'e2e-mock'])),
      starts(dry(['--lane', 'e2e']))], [false, false, true, true]);
    const named = spawnSync('/bin/bash', [validate, '--only', 'e2e-mock'], { encoding: 'utf8', timeout: 120_000,
      env: { ...process.env, ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0', VOC_VALIDATE_JOBS: '',
        VOC_VALIDATE_RAM: 'off', VALIDATE_LOG_DIR: mkdtempSync(join(work, 'vlog-')), MOCK_E2E_OUT: mkdtempSync(join(work, 'o-')) } });
    assert.equal(named.status, 0, named.stdout + named.stderr);
    assert.match(named.stdout, /ok +\d+ +e2e +e2e: dev mock/);
  });

  it('is rerun by --failed after a red run, never passed as skipped', () => {
    const validate = join(dirname(SCRIPT), 'validate.sh');
    const logs = mkdtempSync(join(work, 'vroot-'));
    const env = (playwright) => ({ ...process.env, ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: playwright, VOC_VALIDATE_JOBS: '',
      VOC_VALIDATE_RAM: 'off', VALIDATE_LOG_ROOT: logs, VALIDATE_LOG_DIR: '',
      MOCK_E2E_OUT: mkdtempSync(join(work, 'o-')) });
    const red = spawnSync('/bin/bash', [validate, '--only', 'e2e-mock'], { encoding: 'utf8', timeout: 120_000, env: env('exit 1') });
    const again = spawnSync('/bin/bash', [validate, '--failed'], { encoding: 'utf8', timeout: 120_000, env: env('exit 1') });
    assert.equal(red.status, 1);
    assert.equal(again.status, 1, again.stdout);
    assert.match(again.stdout, /FAIL +\d+ +e2e +e2e: dev mock/);
  });

  it('is left out by --failed after a red default run, which never took it', () => {
    const validate = join(dirname(SCRIPT), 'validate.sh');
    const env = { ...process.env, VOC_VALIDATE_JOBS: '', VOC_VALIDATE_RAM: 'off',
      VALIDATE_LOG_ROOT: mkdtempSync(join(work, 'vroot-')), VALIDATE_LOG_DIR: '' };
    // (--serial: the steps after the red one are left not-run, as a fail-fast default run leaves them)
    const red = spawnSync('/bin/bash', [validate, '--dry-run', '--serial'], { encoding: 'utf8', timeout: 120_000,
      env: { ...env, VALIDATE_DRY_RUN_FAIL: 'node: validate.sh scheduling' } });
    const again = spawnSync('/bin/bash', [validate, '--failed', '--dry-run'], { encoding: 'utf8', timeout: 120_000, env });
    assert.equal(red.status, 1, red.stdout);
    assert.match(again.stdout, /\] start +node: validate\.sh scheduling$/m);
    assert.doesNotMatch(again.stdout, /e2e: dev mock/);
  });
});

describe('mock-e2e.sh run', () => {
  it('asks each server for port 0 and runs on the ports they bound and named: no port is chosen first and bound later', () => {
    // (each stub writes the port it was asked for and the one it bound; Playwright's stub echoes the ports it is given)
    const asked = (portVar, file) => `exec node -e "require('fs').writeFileSync('${file}',process.env.${portVar});const s=require('net').createServer();s.listen(Number(process.env.${portVar}),'127.0.0.1',()=>{require('fs').appendFileSync('${file}',' '+s.address().port);console.log('${READY[portVar]}'.replace('%d',s.address().port))})"`;
    const out = mkdtempSync(join(work, 'ask-'));
    const { status, stdout, stderr } = run({ MOCK_E2E_MOCK_CMD: asked('MOCK_E2E_API_PORT', join(out, 'mock')),
      MOCK_E2E_VITE_CMD: asked('MOCK_E2E_SITE_PORT', join(out, 'vite')),
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "PORTS $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"' });
    assert.equal(status, 0, stderr);
    const [mockAsked, mockBound] = readFileSync(join(out, 'mock'), 'utf8').split(' ');
    const [viteAsked, viteBound] = readFileSync(join(out, 'vite'), 'utf8').split(' ');
    assert.deepEqual([mockAsked, viteAsked], ['0', '0']);
    assert.match(stdout, new RegExp(`PORTS ${mockBound} ${viteBound}\\b`));
  });

  it('hands Vite the port the mock bound, where its API endpoint reads it (MOCK_E2E_API_PORT)', () => {
    const { status, stdout } = run({ ...STUBS, MOCK_E2E_VITE_CMD: `echo "VITE_SAW $MOCK_E2E_API_PORT"; ${server('MOCK_E2E_SITE_PORT')}`,
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "PORTS $MOCK_E2E_API_PORT"; cat "$MOCK_E2E_OUT/vite.log"' });
    const [, api] = /PORTS (\d+)/.exec(stdout) ?? [];
    assert.equal(status, 0);
    assert.notEqual(api, '0');
    assert.match(stdout, new RegExp(`VITE_SAW ${api}\\b`));
  });

  it('exits with Playwright\'s code: a failing spec fails the step, a passing run passes', () => {
    assert.equal(run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 1' }).status, 1);
    assert.equal(run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' }).status, 0);
  });

  it('runs the second pass on a second Vite with the mock\'s port, the first Vite already gone, whatever the first pass did', () => {
    const out = mkdtempSync(join(work, 'second-'));
    const first = `echo "FIRST $MOCK_E2E_SITE_PORT" > '${join(out, 'first')}'; exit 1`;
    // (the second pass's stub probes the first Vite's port while the run still runs: it must be closed by then)
    const probe = `node -e "require('net').connect(Number(require('fs').readFileSync('${join(out, 'first')}','utf8').split(' ')[1]),'127.0.0.1').on('connect',()=>{console.log('FIRST_UP');process.exit(0)}).on('error',()=>{console.log('FIRST_GONE');process.exit(0)})"`;
    const second = `echo "SECOND $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"; ${probe}; cat "$MOCK_E2E_OUT/vite-switched.log"`;
    const { status, stdout, stderr } = run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: first, MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: second,
      MOCK_E2E_SWITCHED_VITE_CMD: `echo "SWITCHED_VITE_SAW $MOCK_E2E_API_PORT"; ${server('MOCK_E2E_SITE_PORT')}` });
    assert.equal(status, 1, stderr);  // the first pass's failure stands
    const [, api, secondSite] = /SECOND (\d+) (\d+)/.exec(stdout) ?? [];
    assert.ok(api && secondSite, stdout);
    assert.notEqual(secondSite, '0');
    assert.match(stdout, /FIRST_GONE/);
    assert.match(readFileSync(join(out, 'first'), 'utf8'), /^FIRST \d+/);
    assert.match(stdout, new RegExp(`SWITCHED_VITE_SAW ${api}\\b`));  // the switched Vite's API endpoint is the mock's
  });

  it('keeps a fixed site port for both passes (MOCK_E2E_SITE_PORT): the second Vite binds it once the first let it go', () => {
    const site = String(freePort());
    const { status, stdout, stderr } = run({ ...STUBS, MOCK_E2E_SITE_PORT: site,
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "FIRST $MOCK_E2E_SITE_PORT"', MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: 'echo "SECOND $MOCK_E2E_SITE_PORT"' });
    assert.equal(status, 0, stderr);
    assert.match(stdout, new RegExp(`FIRST ${site}\\b`));
    assert.match(stdout, new RegExp(`SECOND ${site}\\b`));
  });

  it('keeps the first pass\'s failure when the switched Vite does not start, naming it', () => {
    const failed = run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 2', MOCK_E2E_SWITCHED_VITE_CMD: 'exit 7' });
    assert.equal(failed.status, 2);
    assert.match(failed.stderr, /the vite-switched exited before it named the port it bound/);
    assert.equal(run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0', MOCK_E2E_SWITCHED_VITE_CMD: 'exit 7' }).status, 1);
  });

  it('fails the step when only the second pass fails, and passes when both pass', () => {
    assert.equal(run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0', MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: 'exit 3' }).status, 3);
    assert.equal(run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0', MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: 'exit 0' }).status, 0);
  });

  it('fails, naming the server, when one does not name its port in time', () => {
    const { status, stderr } = run({ ...STUBS, MOCK_E2E_VITE_CMD: 'exec sleep 30', MOCK_E2E_START_SECONDS: '2',
      MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' });
    assert.equal(status, 1);
    assert.match(stderr, /the vite did not name the port it bound in 2 s/);
  });

  it('stops only what it started: its servers are gone, another process is still alive', () => {
    const other = spawn('sleep', ['60'], { detached: true, stdio: 'ignore' });
    try {
      const { status, stdout } = run({ ...STUBS, MOCK_E2E_PLAYWRIGHT_CMD: 'echo "PORTS $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"' });
      const [, api, site] = /PORTS (\d+) (\d+)/.exec(stdout) ?? [];
      assert.equal(status, 0);
      assert.deepEqual([answers(Number(api)), answers(Number(site))], [false, false]);
      assert.equal(spawnSync('kill', ['-0', String(other.pid)]).status, 0);
    } finally {
      other.kill();
    }
  });

  it('stops a server\'s children too, and the servers on a TERM mid-run', () => {
    // (a server that forks a grandchild, as npx forks vite: the group goes, the grandchild with it)
    const forking = (portVar) => `node -e "${listens(portVar)}" & wait`;
    const child = spawn('/bin/bash', [SCRIPT], { env: { ...process.env, ...ONE_SHARD, ...SWITCHED, MOCK_E2E_OUT: mkdtempSync(join(work, 'out-')),
      MOCK_E2E_MOCK_CMD: forking('MOCK_E2E_API_PORT'), MOCK_E2E_VITE_CMD: forking('MOCK_E2E_SITE_PORT'),
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "PORTS $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"; sleep 30' }, stdio: ['ignore', 'pipe', 'pipe'] });
    const began = Date.now();
    return new Promise((resolve, reject) => {
      let out = '';
      child.stdout.on('data', (data) => {
        out += String(data);
        const ports = /PORTS (\d+) (\d+)/.exec(out);
        if (ports !== null) child.kill('SIGTERM');
      });
      child.on('exit', (code) => {
        try {
          const [, api, site] = /PORTS (\d+) (\d+)/.exec(out) ?? [];
          assert.equal(code, 143);
          assert.deepEqual([answers(Number(api)), answers(Number(site))], [false, false]);
          assert.ok(Date.now() - began < 15_000, 'the TERM stopped the run at once, not after Playwright\'s 30 s');
          resolve();
        } catch (error) { reject(error); }
      });
    });
  });

  it('stops the mock and the switched Vite on a TERM during the second pass', () => {
    const child = spawn('/bin/bash', [SCRIPT], { env: { ...process.env, ...ONE_SHARD, ...STUBS, MOCK_E2E_OUT: mkdtempSync(join(work, 'out-')),
      MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0',
      MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: 'echo "SECOND_UP $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"; sleep 30' },
    stdio: ['ignore', 'pipe', 'pipe'] });
    const began = Date.now();
    let out = '';
    return new Promise((resolve, reject) => {
      child.stdout.on('data', (data) => {
        out += String(data);
        if (/SECOND_UP \d+ \d+/.test(out)) child.kill('SIGTERM');
      });
      child.on('exit', (code) => {
        try {
          const [, api, site] = /SECOND_UP (\d+) (\d+)/.exec(out) ?? [];
          assert.equal(code, 143);
          assert.deepEqual([answers(Number(api)), answers(Number(site))], [false, false]);
          assert.ok(Date.now() - began < 15_000, 'the TERM stopped the second pass at once, not after its 30 s');
          resolve();
        } catch (error) { reject(error); }
      });
    });
  });

  it('stops at once on a TERM while a server is still starting (not after its start time)', () => {
    const out = mkdtempSync(join(work, 'out-'));
    const child = spawn('/bin/bash', [SCRIPT], { env: { ...process.env, ...ONE_SHARD, ...STUBS, MOCK_E2E_OUT: out,
      MOCK_E2E_MOCK_CMD: 'exec sleep 60', MOCK_E2E_START_SECONDS: '60', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' },
    stdio: ['ignore', 'ignore', 'ignore'] });
    const began = Date.now();
    // (the TERM once the run has started its mock, so its traps are set: at most 10 s)
    return termOnce(child, () => existsSync(join(out, 'mock.log')), 10_000).then((code) => {
      assert.equal(code, 143);
      assert.ok(Date.now() - began < 15_000, `stopped ${Date.now() - began} ms after its start, not after its 60 s`);
    });
  });

  it('kills a server that ignores TERM once its stop time is up', () => {
    const stubborn = `exec node -e "process.on('SIGTERM',()=>{});${listens('MOCK_E2E_API_PORT')}"`;
    const started = Date.now();
    const { status, stdout } = run({ ...STUBS, MOCK_E2E_MOCK_CMD: stubborn, MOCK_E2E_STOP_SECONDS: '1',
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "PORTS $MOCK_E2E_API_PORT"' });
    const [, api] = /PORTS (\d+)/.exec(stdout) ?? [];
    assert.equal(status, 0);
    assert.equal(answers(Number(api)), false);
    assert.ok(Date.now() - started < 8_000, 'killed after its 1 s stop time, not the default 10 s');
  });

  it('fails, naming the server and its port, when one names its port and exits before it answers', () => {
    const { status, stderr } = run({ ...STUBS, MOCK_E2E_MOCK_CMD: `node -e "console.log('${READY.MOCK_E2E_API_PORT}'.replace('%d','4'))"; exit 3`,
      MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' });
    assert.equal(status, 1);
    assert.match(stderr, /the mock exited before it answered on 127\.0\.0\.1:4, the port it named/);
  });

  it('fails at once, naming the server, when one exits before it answers', () => {
    const started = Date.now();
    const { status, stderr } = run({ ...STUBS, MOCK_E2E_MOCK_CMD: 'exit 3', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' });
    assert.equal(status, 1);
    assert.match(stderr, /the mock exited before it named the port it bound/);
    assert.ok(Date.now() - started < 20_000);
  });

  it('says how to install a missing Playwright browser', () => {
    const { status, stderr } = run({ ...STUBS,
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "browserType.launch: Executable doesn\'t exist at /x/chrome"; exit 1' });
    assert.equal(status, 1);
    assert.match(stderr, /npx playwright install chromium/);
  });
});

describe('mock-e2e.sh MOCK_E2E_SHARDS (shards side by side, each its own mock and Vite)', () => {
  it('plans shard i of N on both passes, each under its own output folder', () => {
    const { status, stdout } = run({ MOCK_E2E_SHARDS: '2', MOCK_E2E_OUT: join(work, 'plan-out') }, ['--plan']);
    assert.equal(status, 0);
    const shards = stdout.split(/^== shard /m).slice(1).map((part) => planned(part));
    assert.equal(shards.length, 2);
    shards.forEach((plan, k) => {
      assert.equal(plan.out, join(work, 'plan-out', `shard-${k + 1}`));
      assert.match(plan.run, new RegExp(` --grep-invert '@switched\\( \\|\\$\\)' --shard=${k + 1}/2$`));
      assert.match(plan.run2, new RegExp(` --pass-with-no-tests --shard=${k + 1}/2$`));
    });
    assert.doesNotMatch(run({}, ['--plan']).stdout, /--shard/);  // MOCK_E2E_SHARDS=1: one run, the commands as before
  });

  it('runs 3 shards by default (8.00.00), and one run with MOCK_E2E_SHARDS=1', () => {
    const { status, stdout } = run({ MOCK_E2E_SHARDS: null, MOCK_E2E_OUT: join(work, 'default-out') }, ['--plan']);
    assert.equal(status, 0);
    assert.match(stdout, /^mock-e2e plan: 3 shards side by side/m);
    assert.deepEqual(stdout.split(/^== shard /m).slice(1).map((part) => planned(part).out),
      [1, 2, 3].map((k) => join(work, 'default-out', `shard-${k}`)));
    const one = run({ MOCK_E2E_SHARDS: '1' }, ['--plan']).stdout;
    assert.doesNotMatch(one, /--shard|== shard/);
    assert.match(planned(one).run, / --grep-invert '@switched\( \|\$\)'$/);
  });

  it('runs every shard on ports of its own, prints each shard\'s console, and passes when every shard does', () => {
    const { status, stdout, stderr } = run({ ...STUBS, MOCK_E2E_SHARDS: '3',
      MOCK_E2E_PLAYWRIGHT_CMD: 'echo "SHARD $MOCK_E2E_SHARD $MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT"' });
    assert.equal(status, 0, stderr);
    const seen = [...stdout.matchAll(/^SHARD (\d)\/3 (\d+) (\d+)$/gm)];
    assert.deepEqual(seen.map((m) => m[1]), ['1', '2', '3']);
    assert.equal(new Set(seen.flatMap((m) => [m[2], m[3]])).size, 6, 'six servers, six ports');
    assert.match(stdout, /^== shard 3\/3: exit 0/m);
  });

  it('fails with the first failing shard\'s code, in shard order', () => {
    const fails = 'case "$MOCK_E2E_SHARD" in 2/3) exit 3;; 3/3) exit 4;; *) exit 0;; esac';
    assert.equal(run({ ...STUBS, MOCK_E2E_SHARDS: '3', MOCK_E2E_PLAYWRIGHT_CMD: fails }).status, 3);
    assert.equal(run({ ...STUBS, MOCK_E2E_SHARDS: '3', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0',
      MOCK_E2E_SWITCHED_PLAYWRIGHT_CMD: '[ "$MOCK_E2E_SHARD" = 3/3 ] && exit 5 || exit 0' }).status, 5);
  });

  it('refuses fixed ports and a shard count that is not a number', () => {
    const fixed = run({ ...STUBS, MOCK_E2E_SHARDS: '2', MOCK_E2E_API_PORT: '3419', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' });
    assert.equal(fixed.status, 2);
    assert.match(fixed.stderr, /unset MOCK_E2E_API_PORT and MOCK_E2E_SITE_PORT, or set MOCK_E2E_SHARDS=1/);
    // (the default count is several shards too: fixed ports alone are refused, with the setting that keeps them)
    const byDefault = run({ ...STUBS, MOCK_E2E_SHARDS: null, MOCK_E2E_API_PORT: '3419', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' });
    assert.equal(byDefault.status, 2);
    assert.match(byDefault.stderr, /^mock-e2e: 3 shards run on ports their servers pick/m);
    assert.equal(run({ ...STUBS, MOCK_E2E_SHARDS: 'many', MOCK_E2E_PLAYWRIGHT_CMD: 'exit 0' }).status, 2);
  });

  it('stops every shard\'s servers on a TERM mid-run', () => {
    const out = mkdtempSync(join(work, 'out-'));
    const portsFile = join(out, 'ports');
    const child = spawn('/bin/bash', [SCRIPT], { env: { ...process.env, ...STUBS, MOCK_E2E_SHARDS: '2', MOCK_E2E_OUT: out,
      MOCK_E2E_PLAYWRIGHT_CMD: `echo "$MOCK_E2E_API_PORT $MOCK_E2E_SITE_PORT" >> '${portsFile}'; sleep 30` },
    stdio: ['ignore', 'ignore', 'ignore'] });
    const began = Date.now();
    const ports = () => (existsSync(portsFile) ? readFileSync(portsFile, 'utf8').trim().split(/\s+/).filter(Boolean) : []);
    return termOnce(child, () => ports().length >= 4, 20_000).then((code) => {
      assert.equal(code, 143);
      assert.equal(ports().length, 4, 'both shards were running');
      assert.deepEqual(ports().map((port) => answers(Number(port))), [false, false, false, false]);
      assert.ok(Date.now() - began < 30_000, 'the TERM stopped the shards at once, not after Playwright\'s 30 s');
    });
  });
});
