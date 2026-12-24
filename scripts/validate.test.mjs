// Scheduling of scripts/validate.sh (5.55.01): --pytest-first runs the pytest step to the end before any other
// lane starts, and a pytest failure there stops the run unless --keep-going. Uses --dry-run, so every step's
// command is a no-op (VALIDATE_DRY_RUN_FAIL names the one that fails): this tests the runner, not the gates.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, describe, it } from 'node:test';

const SCRIPT = new URL('./validate.sh', import.meta.url).pathname;
const logRoot = mkdtempSync(join(tmpdir(), 'validate-test-'));
after(() => rmSync(logRoot, { recursive: true, force: true }));

// The lanes unless a test asks for the pool: a machine whose profile sets VOC_VALIDATE_JOBS runs this file too.
// The values a pool exports to its steps are cleared too: this file runs as one of them on such a machine.
// No NUMA node 1 under VALIDATE_NUMA_ROOT: a test run never re-execs itself onto node 0 (its own tests below do).
const ONE_NODE = mkdtempSync(join(tmpdir(), 'validate-numa-'));
after(() => rmSync(ONE_NODE, { recursive: true, force: true }));
const LANES = {
  VOC_VALIDATE_JOBS: '', VOC_VALIDATE_RAM: 'off', CODEQL_PARALLEL: '', CODEQL_THREADS: '', VALIDATE_PYTEST_WORKERS: '',
  VALIDATE_CDK_VITEST_WORKERS: '', VALIDATE_AUDIT_TEST_WORKERS: '', VALIDATE_ESLINT_CONCURRENCY: '', VALIDATE_CPUS: '',
  VALIDATE_PINNED: '', VALIDATE_NUMA_ROOT: ONE_NODE, VALIDATE_NPROC: '', VALIDATE_NPROC_ALL: '', GITHUB_ACTIONS: '',
  OMP_NUM_THREADS: '', OMP_THREAD_LIMIT: '',
};
let runs = 0;
/** Progress lines and exit status of a dry run with `args`; `fail` names the step that exits 1. */
function dryRun(args, fail = '', extraEnv = {}) {
  runs += 1;
  const env = { ...process.env, ...LANES, VALIDATE_LOG_DIR: join(logRoot, String(runs)), VALIDATE_DRY_RUN_FAIL: fail, ...extraEnv };
  const result = spawnSync('/bin/bash', [SCRIPT, '--dry-run', ...args], { encoding: 'utf8', env });
  return { status: result.status, lines: `${result.stdout}${result.stderr}`.split('\n') };
}

/** Index of the first progress line `<event> <step>` (any lane), -1 when absent. */
const indexOf = (lines, event, step) => lines.findIndex((l) => new RegExp(`\\] ${event} +${step}( \\(|$)`).test(l));
/** Index of the first `start` of any step other than pytest. */
const firstOtherStart = (lines) => lines.findIndex((l) => /\] start +/.test(l) && !/\] start +pytest$/.test(l));
/** The final report's status for `step`. */
const reported = (lines, step) => lines.find((l) => new RegExp(`^\\S+ +\\S+ +\\S+ +${step}$`).test(l))?.split(/ +/)[0];
/** The progress lines of a dry run under `extraEnv` that ruff stops: it exits 1 and reports ruff FAIL. */
function ruffStoppedRun(extraEnv) {
  const { status, lines } = dryRun([], '', extraEnv);
  assert.equal(status, 1);
  assert.equal(reported(lines, 'ruff'), 'FAIL');
  return lines;
}

describe('validate.sh --pytest-first', () => {
  it('finishes pytest before any other step starts, and runs every step', () => {
    const { status, lines } = dryRun(['--pytest-first']);
    assert.equal(status, 0, lines.join('\n'));
    const pytestOk = indexOf(lines, 'ok', 'pytest');
    assert.ok(pytestOk >= 0, 'pytest ran');
    assert.ok(pytestOk < firstOtherStart(lines), 'no other step started before pytest finished');
    assert.match(lines.join('\n'), /validate: every gate passed/);
  });

  it('starts no other lane when pytest fails, and reports them not-run', () => {
    const { status, lines } = dryRun(['--pytest-first'], 'pytest');
    assert.equal(status, 1);
    assert.equal(firstOtherStart(lines), -1);
    assert.equal(reported(lines, 'pytest'), 'FAIL');
    assert.equal(reported(lines, 'ruff'), 'not-run');
  });

  it('still runs the other lanes after a pytest failure with --keep-going', () => {
    const { status, lines } = dryRun(['--pytest-first', '--keep-going'], 'pytest');
    assert.equal(status, 1);
    assert.equal(reported(lines, 'pytest'), 'FAIL');
    assert.equal(reported(lines, 'ruff'), 'ok');
  });

  it('runs a selection that is only pytest', () => {
    const { status, lines } = dryRun(['--pytest-first', '--only', 'python-tests']);
    assert.equal(status, 0, lines.join('\n'));
    assert.equal(reported(lines, 'pytest'), 'ok');
  });

  it('is a no-op when the selection has no pytest step', () => {
    const { status, lines } = dryRun(['--pytest-first', '--only', 'repo']);
    assert.equal(status, 0, lines.join('\n'));
    assert.equal(indexOf(lines, 'start', 'pytest'), -1);
    assert.doesNotMatch(lines[0] ?? '', /after pytest alone/);
  });
});

describe('validate.sh without --pytest-first', () => {
  it('runs pytest in the py lane beside the others', () => {
    const { status, lines } = dryRun([]);
    assert.equal(status, 0, lines.join('\n'));
    assert.ok(lines.some((l) => /\[py +\] ok +pytest/.test(l)));
  });
});

/** The steps a dry run started, by name. */
const startedSteps = (lines) => lines.flatMap((l) => /\] start +(.+)$/.exec(l)?.[1] ?? []);

describe('validate.sh --lane (CI runs one lane per job)', () => {
  it('runs only the steps defined in the named lane', () => {
    const { status, lines } = dryRun(['--lane', 'web']);
    assert.equal(status, 0, lines.join('\n'));
    assert.deepEqual(startedSteps(lines).sort(), ["playwright: e2e suite's own checks", 'vitest: frontend']);
  });

  it('takes several lanes, and every step belongs to exactly one lane (the vite build to the audit lane too)', () => {
    const all = startedSteps(dryRun([]).lines).sort();
    const byLane = ['py', 'tsc', 'lint', 'test', 'audit', 'web', 'sec'].flatMap((lane) => startedSteps(dryRun(['--lane', lane]).lines));
    assert.deepEqual(byLane.sort(), [...all, 'vite build: frontend'].sort());
    assert.deepEqual(startedSteps(dryRun(['--lane', 'py,web']).lines).sort(),
      [...startedSteps(dryRun(['--lane', 'py']).lines), 'vitest: frontend', "playwright: e2e suite's own checks"].sort());
  });

  it('gives pytest the py lane alone, the Python static steps leading the lint lane (CI: pytest starts at once)', () => {
    assert.deepEqual(startedSteps(dryRun(['--lane', 'py']).lines), ['pytest']);
    const lint = startedSteps(dryRun(['--lane', 'lint', '--only', 'python']).lines);
    assert.deepEqual(lint, ['ruff', 'vulture: production code', 'vulture: test-support code', 'pyright',
      'pyright: production (private usage)', 'check_tests_assert', 'check_timing_tests', 'check_test_imports', 'orchestration: validate']);
  });

  it('keeps pytest in the py lane under --pytest-first and --serial', () => {
    for (const extra of [['--pytest-first'], ['--serial']]) {
      const { status, lines } = dryRun([...extra, '--lane', 'py']);
      assert.equal(status, 0, lines.join('\n'));
      assert.ok(startedSteps(lines).includes('pytest'), `${extra.join(' ')}: ${lines.join('\n')}`);
    }
  });

  it('combines with --only: a step must be in the lane AND one of the groups', () => {
    const { status, lines } = dryRun(['--lane', 'lint', '--only', 'frontend']);
    assert.equal(status, 0, lines.join('\n'));
    assert.deepEqual(startedSteps(lines), ['eslint: frontend']);
  });

  it('refuses an unknown lane', () => {
    const { status, lines } = dryRun(['--lane', 'nope']);
    assert.equal(status, 2);
    assert.ok(lines.some((l) => l.includes('unknown lane nope')));
  });
});

describe('validate.sh CI pytest split (lanes py1, py2, pycov: two shards, then their coverage combined)', () => {
  const SHARD_1 = 'pytest: shard 1/2';
  const SHARD_2 = 'pytest: shard 2/2';
  const COMBINE = 'pytest: coverage (shards combined)';
  const SPLIT = [SHARD_1, SHARD_2, COMBINE];
  const escaped = (step) => step.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
  /** The final report's status for `step` (a name with regex characters, unlike `reported`'s). */
  const status = (lines, step) => lines.find((l) => new RegExp(`^\\S+ +\\S+ +\\S+ +${escaped(step)}$`).test(l))?.split(/ +/)[0];

  it('is opt-in by lane: a run that does not name the lanes keeps the one pytest step', () => {
    for (const args of [[], ['--only', 'python'], ['--only', 'python-tests'], ['--lane', 'py']]) {
      const started = startedSteps(dryRun(args).lines);
      assert.deepEqual(SPLIT.filter((step) => started.includes(step)), [], args.join(' '));
      assert.ok(started.includes('pytest'), args.join(' '));
    }
  });

  it('runs one shard or the combine alone when its lane is named', () => {
    assert.deepEqual([['py1'], ['py2'], ['pycov']].map((lane) => startedSteps(dryRun(['--lane', lane[0]]).lines)),
      [[SHARD_1], [SHARD_2], [COMBINE]]);
  });

  it('named together without the pool, runs the shards and then the combine, one after another in one lane', () => {
    const { status: code, lines } = dryRun(['--lane', 'py1,py2,pycov']);
    assert.equal(code, 0, lines.join('\n'));
    assert.deepEqual(startedSteps(lines), SPLIT);
    assert.ok(indexOf(lines, 'ok', escaped(SHARD_2)) < indexOf(lines, 'start', escaped(COMBINE)), lines.join('\n'));
    assert.match(lines[0], /1 lane\(s\) \[pycov\]/);
  });

  it('never combines after a failed shard, also with --keep-going', () => {
    for (const extra of [[], ['--keep-going']]) {
      const { status: code, lines } = dryRun(['--lane', 'py1,py2,pycov', ...extra], SHARD_1);
      assert.equal(code, 1);
      assert.deepEqual([status(lines, SHARD_1), status(lines, COMBINE)], ['FAIL', 'not-run'], extra.join(' '));
    }
  });

  it('in the pool, starts the combine once both shards passed, and never after a failed one', () => {
    const env = { VOC_VALIDATE_JOBS: '4', VALIDATE_LOG_ROOT: join(logRoot, 'split-pool') };
    const ok = dryRun(['--lane', 'py1,py2,pycov'], '', env);
    assert.equal(ok.status, 0, ok.lines.join('\n'));
    const combineStart = indexOf(ok.lines, 'start', escaped(COMBINE));
    assert.ok([SHARD_1, SHARD_2].every((step) => indexOf(ok.lines, 'ok', escaped(step)) < combineStart), ok.lines.join('\n'));
    const red = dryRun(['--lane', 'py1,py2,pycov', '--keep-going'], SHARD_2, env);
    assert.deepEqual([status(red.lines, SHARD_1), status(red.lines, SHARD_2), status(red.lines, COMBINE)],
      ['ok', 'FAIL', 'not-run']);
  });

  it('is what CI runs in place of the py lane: the matrix holds py1 and py2, not py, and a job runs pycov', () => {
    const workflow = readFileSync(new URL('../.github/workflows/quality-gates.yml', import.meta.url), 'utf8');
    const matrix = /^ +lane: \[([^\]]+)\]$/m.exec(workflow)?.[1].split(',').map((lane) => lane.trim());
    assert.deepEqual(matrix, ['py1', 'py2', 'tsc', 'lint', 'test', 'audit', 'web']);
    assert.match(workflow, /run: bash scripts\/validate\.sh --lane pycov$/m);
    // Every step a default run takes but pytest and CodeQL (sec, GitHub's code scanning) runs in one of CI's lanes,
    // once, but the vite build, which the test and audit jobs each run for their own frontend/dist.
    const all = [...matrix, 'pycov'].flatMap((lane) => startedSteps(dryRun(['--lane', lane]).lines));
    assert.equal(all.filter((step) => step === 'vite build: frontend').length, 2);
    const ci = [...new Set(all)];
    assert.equal(ci.length, all.length - 1, 'no other step runs in two jobs');
    const sec = startedSteps(dryRun(['--lane', 'sec']).lines);
    assert.deepEqual(ci.filter((step) => !SPLIT.includes(step)).sort(),
      startedSteps(dryRun([]).lines).filter((step) => step !== 'pytest' && !sec.includes(step)).sort());
    assert.deepEqual(ci.filter((step) => SPLIT.includes(step)), SPLIT);
  });
});

describe('validate.sh audit lane (CI\'s split of the test lane: the synth-based audit steps in a job of their own)', () => {
  const SYNTH = 'audit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function';
  const BUILD = 'vite build: frontend';
  const DETECTORS = 'audit: detector tests';
  /** `[lane, step]` of every step a dry run with `args` starts, in the order they start. */
  const placed = (args) => {
    const { status, lines } = dryRun(args);
    assert.equal(status, 0, lines.join('\n'));
    return lines.flatMap((l) => { const m = /\[(\S+) *\] start +(.+)$/.exec(l); return m ? [[m[1], m[2]]] : []; });
  };

  it('named alone (CI), runs the vite build, the synth, then the detector tests, in its own lane', () => {
    assert.deepEqual(placed(['--lane', 'audit']), [['audit', BUILD], ['audit', SYNTH], ['audit', DETECTORS]]);
    assert.deepEqual(placed(['--lane', 'audit,web']).filter(([lane]) => lane === 'audit').map(([, step]) => step),
      [BUILD, SYNTH, DETECTORS]);
  });

  it('leaves the test lane its build and the vitest suites, the CDK suite after the build', () => {
    assert.deepEqual(placed(['--lane', 'test']), [['test', BUILD], ['test', 'vitest: CDK app'], ['test', 'vitest: stream Lambda']]);
  });

  it('folds into the test lane after its build in any other run, so one machine never builds frontend/dist twice at once', () => {
    const order = [BUILD, SYNTH, DETECTORS, 'vitest: CDK app', 'vitest: stream Lambda'];
    for (const args of [[], ['--lane', 'test,audit'], ['--keep-going']]) {
      const steps = placed(args).filter(([, step]) => order.includes(step));
      assert.deepEqual(steps, order.map((step) => ['test', step]), args.join(' '));
    }
    assert.deepEqual(placed(['--only', 'audit-py-synth']), [['test', BUILD], ['test', SYNTH]]);
  });

  it('never starts the synth or the detector tests after a failed build', () => {
    const { status, lines } = dryRun(['--lane', 'audit'], BUILD);
    assert.equal(status, 1);
    assert.deepEqual(startedSteps(lines), [BUILD]);
  });
});

describe('the lanes the docs name are the lanes validate.sh accepts', () => {
  const read = (path) => readFileSync(new URL(path, import.meta.url), 'utf8');
  const accepted = /case "\$want" in ([a-z0-9|]+)\) ;; \*\) printf 'validate: unknown lane/.exec(read('./validate.sh'))?.[1].split('|');
  const NUMBERS = ['ten', 'eleven', 'twelve', 'thirteen'];
  /** The lanes a `knows <n> lanes ...: <a>, <b> ... and <z>` sentence names, and its count word. */
  const named = (text) => {
    const match = /knows (\w+) lanes[^:]*: ([^.;]+?) and `?(\w+)`?[;.]/.exec(text.replace(/\n(# )?/g, ' '));
    assert.ok(match, 'the sentence naming the lanes');
    return { count: match[1], lanes: [...match[2].replaceAll('`', '').split(/, */), match[3]] };
  };

  for (const [doc, path] of [['CONTRIBUTING.md', '../CONTRIBUTING.md'], ['quality-gates.yml', '../.github/workflows/quality-gates.yml']]) {
    it(`in ${doc}`, () => {
      assert.ok(accepted && accepted.length > 5, 'the lane list in validate.sh');
      const { count, lanes } = named(read(path));
      assert.deepEqual([...lanes].sort(), [...accepted].sort());
      assert.equal(count, NUMBERS[accepted.length - 10]);
    });
  }
});

describe('validate.sh coverage baseline mode (local prunes graduated rows, CI stays strict)', () => {
  /** The first line (the banner) of a dry run of the web lane with `env` replacing process.env. */
  const banner = (env) => {
    runs += 1;
    const result = spawnSync('/bin/bash', [SCRIPT, '--dry-run', '--lane', 'web'], {
      // LANES clears GITHUB_ACTIONS (the NUMA tests); these cases set it themselves.
      encoding: 'utf8', env: { ...env, ...LANES, GITHUB_ACTIONS: env.GITHUB_ACTIONS ?? '', VALIDATE_LOG_DIR: join(logRoot, `banner-${runs}`) },
    });
    return result.stdout.split('\n')[0];
  };

  it('is strict on GitHub Actions', () => {
    assert.match(banner({ ...process.env, GITHUB_ACTIONS: 'true' }), /coverage baseline strict \(CI\)/);
  });

  it('prunes graduated rows on a local run', () => {
    const { GITHUB_ACTIONS: _ci, ...local } = process.env;
    assert.match(banner(local), /graduated rows pruned \(local\)/);
  });
});

describe('validate.sh --failed (re-run only what did not pass last time)', () => {
  const failedRoot = join(logRoot, 'failed');
  /** A dry run whose logs go under failedRoot, the root --failed reads the last run from. */
  const runIn = (args, fail = '') => dryRun(args, fail, {
    VALIDATE_LOG_ROOT: failedRoot, VALIDATE_LOG_DIR: join(failedRoot, String(runs + 1).padStart(3, '0')),
  });

  it('needs an earlier run', () => {
    const { status, lines } = runIn(['--failed']);
    assert.equal(status, 2);
    assert.ok(lines.some((l) => l.includes('--failed needs an earlier run')));
  });

  it('re-runs the failed step and the rest of its lane, not the steps that passed, until nothing is left', () => {
    // ruff is the lint lane's first step (8.00.00: the Python static steps left the py lane, pytest has it alone).
    const first = runIn(['--lane', 'lint,web', '--keep-going'], 'ruff');
    assert.equal(first.status, 1);
    const lintLane = spawnSync('/bin/bash', [SCRIPT, '--list', '--lane', 'lint'], { encoding: 'utf8' }).stdout
      .split('\n').filter(Boolean).map((line) => line.trim().split(/\s+/).slice(2).join(' ')); // lane, groups, name
    assert.equal(lintLane[0], 'ruff');
    const again = runIn(['--failed']);
    assert.equal(again.status, 0, again.lines.join('\n'));
    assert.ok(again.lines.some((l) => l.includes(`re-running the ${lintLane.length} step(s)`)), again.lines.join('\n'));
    assert.deepEqual(startedSteps(again.lines).sort(), [...lintLane].sort());
    assert.ok(!startedSteps(again.lines).includes('vitest: frontend'), 'a step that passed is not re-run');
    const done = runIn(['--failed']);
    assert.equal(done.status, 0);
    assert.ok(done.lines.some((l) => l.includes('nothing to re-run')));
  });

  it('re-runs both pytest shards with a combine it re-runs, so a fix never meets a shard\'s data of before it', () => {
    const steps = ['pytest: shard 1/2', 'pytest: shard 2/2', 'pytest: coverage (shards combined)'];
    const first = runIn(['--lane', 'py1,py2,pycov'], steps[2]);
    assert.equal(first.status, 1);
    const again = runIn(['--failed']);
    assert.equal(again.status, 0, again.lines.join('\n'));
    assert.ok(again.lines.some((l) => l.includes('re-running the 3 step(s)')), again.lines.join('\n'));
    assert.deepEqual(startedSteps(again.lines), steps);
  });

  it('ignores dry runs when the run itself is real', () => {
    const own = join(logRoot, 'dry-only');
    runs += 1;
    spawnSync('/bin/bash', [SCRIPT, '--dry-run', '--lane', 'web'], { encoding: 'utf8', env: { ...process.env, ...LANES, VALIDATE_LOG_ROOT: own, VALIDATE_LOG_DIR: join(own, 'a'), VALIDATE_DRY_RUN_FAIL: 'vitest: frontend' } });
    const env = { ...process.env, ...LANES, VALIDATE_LOG_ROOT: own };
    const result = spawnSync('/bin/bash', [SCRIPT, '--failed', '--list'], { encoding: 'utf8', env });
    assert.equal(result.status, 2, result.stdout + result.stderr);
    assert.match(result.stderr, /--failed needs an earlier run/);
  });
});

describe('validate.sh pool (VOC_VALIDATE_JOBS: every step its own job)', () => {
  const SYNTH = 'audit: py_reachability + py_env_contract + py_iam_contract + py_layers + py_sfn_errors + py_shared_constants + py_doc_refs + clones_struct.py --kind function';
  /** A pool dry run; `events` holds each step's start (s) and end (e), in order, when `record` is set. */
  function poolRun(args, { jobs = '8', fail = '', record = false, env = {} } = {}) {
    const events = join(logRoot, `events-${runs + 1}.tsv`);
    const cmd = record
      ? 'printf "s\\t%s\\n" "$VALIDATE_STEP" >> "$EVENTS"; sleep 0.1; printf "e\\t%s\\n" "$VALIDATE_STEP" >> "$EVENTS"'
      : '';
    const result = dryRun(args, fail, { VOC_VALIDATE_JOBS: jobs, EVENTS: events, VALIDATE_DRY_RUN_CMD: cmd, ...env });
    const log = record && existsSync(events)
      ? readFileSync(events, 'utf8').trim().split('\n').map((l) => l.split('\t'))
      : [];
    return { ...result, events: log };
  }
  const at = (events, kind, step) => events.findIndex(([k, s]) => k === kind && s === step);

  it('runs every step the lanes run, once, and passes', () => {
    const lanes = startedSteps(dryRun([]).lines).sort();
    const { status, lines } = poolRun([]);
    assert.equal(status, 0, lines.join('\n'));
    assert.match(lines[0], /^validate: pool of 8 jobs, /);
    assert.deepEqual(startedSteps(lines).sort(), lanes);
    assert.match(lines.join('\n'), /validate: every gate passed/);
  });

  it('runs at most N steps at once, and more than one', () => {
    const { status, lines, events } = poolRun([], { jobs: '4', record: true });
    assert.equal(status, 0, lines.join('\n'));
    let now = 0;
    let most = 0;
    for (const [kind] of events) {
      now += kind === 's' ? 1 : -1;
      most = Math.max(most, now);
    }
    assert.ok(most <= 4, `at most 4 at once, saw ${most}`);
    assert.ok(most >= 2, `the steps ran side by side, saw ${most}`);
  });

  it('keeps the lanes\' orders: the vite build, the synth, the detector tests; the CDK suite after the build', () => {
    // Its own log root, as the other pool tests: the order would otherwise follow this machine's real runs' timings.
    const { status, lines, events } = poolRun([], { jobs: '64', record: true, env: { VALIDATE_LOG_ROOT: join(logRoot, 'orders') } });
    assert.equal(status, 0, lines.join('\n'));
    assert.ok(at(events, 'e', 'vite build: frontend') < at(events, 's', SYNTH));
    assert.ok(at(events, 'e', SYNTH) < at(events, 's', 'audit: detector tests'));
    assert.ok(at(events, 'e', 'vite build: frontend') < at(events, 's', 'vitest: CDK app'));
    assert.ok(at(events, 's', 'vitest: CDK app') < at(events, 'e', SYNTH), 'the CDK suite does not wait for the synth');
  });

  it('fails fast: the failing step is named, the steps that need it never start', () => {
    const { status, lines } = poolRun([], { fail: 'vite build: frontend' });
    assert.equal(status, 1);
    assert.equal(reported(lines, 'vite build: frontend'), 'FAIL');
    for (const step of ['audit: detector tests', 'vitest: CDK app']) assert.equal(reported(lines, step), 'not-run', step);
    assert.match(lines.join('\n'), /vite build: frontend failed; stopping the other jobs/);
    assert.match(lines.join('\n'), /validate: FAILED/);
  });

  it('stops the jobs still running when one fails: they are "stopped", the failing one FAIL with its log', () => {
    // No earlier run under this log root: definition order, so ruff (the first step) starts at once. It fails only
    // once another step has started (600 tries, about 30 s), and the others end only when stopped (120 s): on a
    // loaded machine a 5 s sleep ended before the stop, or ruff failed before anything else started (7.613.00).
    const mark = join(logRoot, 'stop-a-started');
    const cmd = 'if [ "$VALIDATE_STEP" = ruff ]; then '
      + 'for _ in $(seq 600); do [ -e "$MARK" ] && exit 1; sleep 0.05; done; exit 2; fi; touch "$MARK"; sleep 120';
    const env = {
      VOC_VALIDATE_JOBS: '8', VALIDATE_DRY_RUN_CMD: cmd, VALIDATE_LOG_ROOT: join(logRoot, 'stop-a'), MARK: mark,
    };
    const lines = ruffStoppedRun(env);
    const stopped = lines.filter((l) => /^stopped /.test(l));
    assert.ok(stopped.length >= 1, lines.join('\n'));
    assert.ok(lines.some((l) => /^not-run /.test(l)), 'the steps not started yet are not-run');
    assert.match(lines.join('\n'), /FAILED: ruff \(exit 1\)/);
    assert.doesNotMatch(lines.join('\n'), /FAILED: (?!ruff)/, 'only the failing step\'s log is printed');
  });

  it('reports the step that stopped the run FAIL even when it died from a signal', () => {
    const cmd = '[ "$VALIDATE_STEP" = ruff ] && kill -TERM $$; sleep 5';
    const env = { VOC_VALIDATE_JOBS: '8', VALIDATE_DRY_RUN_CMD: cmd, VALIDATE_LOG_ROOT: join(logRoot, 'stop-b') };
    const lines = ruffStoppedRun(env);
    assert.match(lines.join('\n'), /FAILED: ruff \(exit 143\)/);
  });

  it('with --keep-going runs every step whose needs passed, and not the ones whose need failed', () => {
    const { status, lines } = poolRun(['--keep-going'], { fail: 'vite build: frontend' });
    assert.equal(status, 1);
    assert.equal(reported(lines, 'vitest: CDK app'), 'not-run');
    assert.equal(reported(lines, 'audit: detector tests'), 'not-run');
    assert.equal(reported(lines, 'vitest: frontend'), 'ok');
    assert.equal(reported(lines, 'ruff'), 'ok');
  });

  it('starts the longest chain first, by each step\'s newest passed duration', () => {
    const root = join(logRoot, 'order');
    mkdirSync(join(root, 'earlier'), { recursive: true });
    writeFileSync(join(root, 'earlier', 'timings.tsv'),
      'ok\t500\tpy\tpytest\nok\t600\ttest\taudit: detector tests\nok\t2\ttest\tvite build: frontend\n');
    // A newer, narrower run (--only tenets) and a newer one where pytest failed early: neither hides the full run.
    mkdirSync(join(root, 'narrow'));
    writeFileSync(join(root, 'narrow', 'timings.tsv'), 'ok\t20\ttsc\ttenets: AI review\nFAIL\t3\tpy\tpytest\n');
    const hourAgo = new Date(Date.now() - 3600_000);
    utimesSync(join(root, 'earlier', 'timings.tsv'), hourAgo, hourAgo);
    const { status, lines } = poolRun([], { jobs: '2', env: { VALIDATE_LOG_ROOT: root } });
    assert.equal(status, 0, lines.join('\n'));
    // The vite build takes 2 s but 600 s of detector tests wait on it, pytest 500 s: with two jobs those two start
    // first (their own start lines may print in either order), every other step only once one of them ended.
    assert.deepEqual(startedSteps(lines).slice(0, 2).sort(), ['pytest', 'vite build: frontend']);
  });

  it('under --pytest-first runs pytest alone, then the pool', () => {
    const { status, lines } = poolRun(['--pytest-first']);
    assert.equal(status, 0, lines.join('\n'));
    assert.ok(indexOf(lines, 'ok', 'pytest') < firstOtherStart(lines));
    assert.match(lines[0], /pool of 8 jobs after pytest alone/);
  });

  it('is off under --serial and for 1 job, and refuses a value that is not a number', () => {
    assert.match(poolRun(['--serial']).lines[0], /^validate: 1 lane\(s\) \[serial\]/);
    assert.match(poolRun([], { jobs: '1' }).lines[0], /^validate: 6 lane\(s\)/);
    const bad = poolRun([], { jobs: 'many' });
    assert.equal(bad.status, 2);
    assert.ok(bad.lines.some((l) => l.includes('VOC_VALIDATE_JOBS must be a number')));
  });

  /** The environment the pytest step gets in a dry run with `env`. */
  function stepEnv(env, args = []) {
    const out = join(logRoot, `env-${runs + 1}.txt`);
    const cmd = '[ "$VALIDATE_STEP" != pytest ] || env > "$OUT"';
    const { status, lines } = dryRun(['--only', 'python-tests', ...args], '', { VALIDATE_DRY_RUN_CMD: cmd, OUT: out, ...env });
    assert.equal(status, 0, lines.join('\n'));
    return Object.fromEntries(readFileSync(out, 'utf8').trim().split('\n').map((l) => [l.split('=')[0], l.slice(l.indexOf('=') + 1)]));
  }
  // A machine of `cpus` CPUs, named (VALIDATE_CPUS), never read from the host: a shared host changes this process
  // tree's affinity while the file runs, so a count read once at the start can differ from a step's own a minute later.
  // That the script reads nproc, as taskset left it, is the "counts the CPUs" case's.
  const cpus = 96;
  const machine = { VALIDATE_CPUS: String(cpus) };
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, Math.floor(v)));
  const lanesPytest = (n) => Math.min(32, n > 6 ? n - 4 : 2);

  it('gives the steps exactly the old environment without the pool', () => {
    const env = stepEnv({ ...machine });
    for (const name of ['CODEQL_PARALLEL', 'CODEQL_THREADS', 'VALIDATE_POOL', 'VALIDATE_CDK_VITEST_WORKERS', 'VALIDATE_AUDIT_TEST_WORKERS']) {
      assert.equal(env[name] ?? '', '', name);
    }
    assert.equal(env.VALIDATE_PYTEST_WORKERS, String(lanesPytest(cpus)));
  });

  it('sizes the pool\'s suites from the cores, and keeps what was set by hand', () => {
    const sized = stepEnv({ ...machine, VOC_VALIDATE_JOBS: '8' });
    assert.equal(sized.VALIDATE_POOL, '1');
    assert.equal(sized.CODEQL_PARALLEL, '1');
    assert.equal(sized.CODEQL_THREADS, String(clamp(cpus / 4, 1, 16)));
    assert.equal(sized.VALIDATE_PYTEST_WORKERS, String(clamp(cpus / 2, 2, 32)));
    assert.equal(sized.VALIDATE_CDK_VITEST_WORKERS, String(clamp(cpus / 6, 4, 32)));
    assert.equal(sized.VALIDATE_AUDIT_TEST_WORKERS, String(clamp(cpus / 12, 2, 16)));
    const given = stepEnv({ ...machine, VOC_VALIDATE_JOBS: '8', VALIDATE_PYTEST_WORKERS: '7', CODEQL_THREADS: '3', VALIDATE_CDK_VITEST_WORKERS: '5' });
    assert.deepEqual([given.VALIDATE_PYTEST_WORKERS, given.CODEQL_THREADS, given.VALIDATE_CDK_VITEST_WORKERS], ['7', '3', '5']);
    // --pytest-first: pytest runs alone before the pool, on the lanes' count.
    assert.equal(stepEnv({ ...machine, VOC_VALIDATE_JOBS: '8' }, ['--pytest-first']).VALIDATE_PYTEST_WORKERS, String(lanesPytest(cpus)));
  });

  it('caps every worker count on a big machine, and keeps what was set by hand', () => {
    const lanes = stepEnv({ VALIDATE_CPUS: '192' });
    assert.deepEqual([lanes.VALIDATE_PYTEST_WORKERS, lanes.VALIDATE_ESLINT_CONCURRENCY], ['32', '8']);
    // A CI runner's 4 CPUs: eslint on 2 threads, as `auto` gave it.
    assert.equal(stepEnv({ VALIDATE_CPUS: '4' }).VALIDATE_ESLINT_CONCURRENCY, '2');
    const pool = stepEnv({ VALIDATE_CPUS: '192', VOC_VALIDATE_JOBS: '8' });
    assert.deepEqual([pool.VALIDATE_PYTEST_WORKERS, pool.CODEQL_THREADS], ['32', '16']);
    // A laptop and CI (fewer than 32 CPUs) see what they saw.
    assert.equal(stepEnv({ VALIDATE_CPUS: '12' }).VALIDATE_PYTEST_WORKERS, '8');
    const given = stepEnv({ VALIDATE_CPUS: '192', VALIDATE_PYTEST_WORKERS: '64', VALIDATE_ESLINT_CONCURRENCY: '3' });
    assert.deepEqual([given.VALIDATE_PYTEST_WORKERS, given.VALIDATE_ESLINT_CONCURRENCY], ['64', '3']);
  });

  it("gives eslint its capped concurrency, never 'auto'", () => {
    const script = readFileSync(SCRIPT, 'utf8');
    assert.ok(!/--concurrency auto/.test(script), 'no step runs eslint on every core');
    assert.equal(script.match(/--concurrency "\$VALIDATE_ESLINT_CONCURRENCY"/g)?.length, 3);
  });

  const taskset = spawnSync('taskset', ['--version'], { encoding: 'utf8' }).status === 0;
  /** The first CPU this process may run on (a run pinned elsewhere may not use CPU 0). */
  const firstCpu = () => {
    const allowed = /^Cpus_allowed_list:\s*(\d+)/m.exec(existsSync('/proc/self/status')
      ? readFileSync('/proc/self/status', 'utf8') : '');
    return allowed?.[1] ?? '0';
  };
  it('counts the CPUs it may run on, as taskset left them', { skip: !taskset && 'no taskset here' }, () => {
    const out = join(logRoot, `env-pinned-${runs + 1}.txt`);
    runs += 1;
    const result = spawnSync('taskset', ['-c', firstCpu(), '/bin/bash', SCRIPT, '--dry-run', '--only', 'python-tests'], {
      encoding: 'utf8',
      env: { ...process.env, ...LANES, VALIDATE_LOG_DIR: join(logRoot, String(runs)), OUT: out,
        VALIDATE_DRY_RUN_CMD: '[ "$VALIDATE_STEP" != pytest ] || env > "$OUT"' },
    });
    assert.equal(result.status, 0, `${result.stdout}${result.stderr}`);
    assert.match(readFileSync(out, 'utf8'), /^VALIDATE_PYTEST_WORKERS=2$/m);
  });

  /** A fake /sys/devices/system/node with `nodes` nodes, node 0 on `cpu` only (this process's first CPU). */
  function numaRoot(nodes, cpu = firstCpu()) {
    const root = mkdtempSync(join(ONE_NODE, 'fake-'));
    for (let n = 0; n < nodes; n += 1) mkdirSync(join(root, `node${n}`));
    writeFileSync(join(root, 'node0', 'cpulist'), `${cpu}\n`);
    return root;
  }
  // "Not pinned yet": the run may use every CPU of the machine (both counts named: the host's own may move meanwhile,
  // and a gate run already pinned to node 0 runs these too).
  const unpinned = { VALIDATE_NPROC: String(cpus), VALIDATE_NPROC_ALL: String(cpus) };

  it('re-runs itself on NUMA node 0 on a machine with more than one node', { skip: !taskset && 'no taskset here' }, () => {
    const pinned = stepEnv({ VALIDATE_NUMA_ROOT: numaRoot(2), ...unpinned });
    assert.deepEqual([pinned.VALIDATE_PINNED, pinned.VALIDATE_PYTEST_WORKERS], ['1', '2']);
  });

  it('pins a --failed run too (before any option is read), and its steps run on node 0 alone', { skip: !taskset && 'no taskset here' }, () => {
    // The last run: pytest failed. --failed re-runs it, re-exec'd under taskset first.
    const last = join(logRoot, 'failed-root');
    mkdirSync(join(last, 'run1'), { recursive: true });
    writeFileSync(join(last, 'run1', 'timings.tsv'), 'FAIL\t3\tpy\tpytest\nok\t1\tpy\truff\n');
    const affinity = join(logRoot, `affinity-${runs + 1}.txt`);
    // The step's own shell, and a grandchild of it (a sub-script), report the CPUs they may use.
    const cmd = '[ "$VALIDATE_STEP" != pytest ] || { env > "$OUT"; bash -c "grep Cpus_allowed_list /proc/self/status" > "$AFF"; }';
    for (const args of [['--failed'], ['--only', 'python-tests']]) {
      const out = join(logRoot, `env-failed-${runs + 1}.txt`);
      const cpu = firstCpu();   // read once: node 0's CPU and the one the step must run on are the same
      const { status, lines } = dryRun(args, '', { VALIDATE_DRY_RUN_CMD: cmd, OUT: out, AFF: affinity, VALIDATE_LOG_ROOT: last,
        VALIDATE_NUMA_ROOT: numaRoot(2, cpu), ...unpinned });
      assert.equal(status, 0, lines.join('\n'));
      assert.match(readFileSync(out, 'utf8'), /^VALIDATE_PINNED=1$/m, args.join(' '));
      if (existsSync('/proc/self/status')) {
        assert.equal(readFileSync(affinity, 'utf8').trim().split(/\s+/)[1], cpu, args.join(' '));
      }
    }
  });

  it('stays as it is on one node, on CI, or when already pinned', () => {
    assert.equal(stepEnv({ VALIDATE_NUMA_ROOT: numaRoot(1), ...unpinned }).VALIDATE_PINNED ?? '', '');
    assert.equal(stepEnv({ VALIDATE_NUMA_ROOT: numaRoot(2), ...unpinned, GITHUB_ACTIONS: 'true' }).VALIDATE_PINNED ?? '', '');
    assert.equal(stepEnv({ VALIDATE_NUMA_ROOT: numaRoot(2), ...unpinned, ...machine, VALIDATE_PINNED: '1' })
      .VALIDATE_PYTEST_WORKERS, String(lanesPytest(cpus)));
    // A caller's own taskset (fewer CPUs than the machine has) counts as pinned.
    assert.equal(stepEnv({ VALIDATE_NUMA_ROOT: numaRoot(2), VALIDATE_NPROC: String(cpus),
      VALIDATE_NPROC_ALL: String(cpus + 96) }).VALIDATE_PINNED ?? '', '');
  });

  it('names RAM in its banner, and a dry run never touches it', () => {
    const ram = join(logRoot, 'ram-untouched');
    const { status, lines } = poolRun(['--lane', 'web'], { env: { VOC_VALIDATE_RAM: ram } });
    assert.equal(status, 0, lines.join('\n'));
    assert.match(lines[0], /not touched by a dry run/);
    assert.ok(!existsSync(ram));
  });
});
