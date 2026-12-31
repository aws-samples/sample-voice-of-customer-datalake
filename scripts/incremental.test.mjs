// The incremental local gate (8.00.00; scripts/lib/incremental.{mjs,sh}, scripts/lib/pytest_select.py, the incremental
// paths of scripts/pytest-suite.sh, scripts/lib/vitest-incremental.sh): its state, the pytest selection on a small
// fixture tree, the failed-first and affected runs with a stand-in pytest, the combine that judges only shards of the
// tree now, and the skipped steps. No real suite runs here: pytest is a stand-in script, and validate.sh runs --dry-run.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, describe, it } from 'node:test';
import {
  changedPaths, green, inputDigest, manifest, mentions, readManifest, record, vitestFailed,
} from './lib/incremental.mjs';

const HERE = dirname(new URL(import.meta.url).pathname);
const ROOT = dirname(HERE);
const SELECT = join(HERE, 'lib', 'pytest_select.py');
const SUITE = join(HERE, 'pytest-suite.sh');
const VALIDATE = join(HERE, 'validate.sh');
const VENV_PYTHON = join(ROOT, 'voc-datalake', '.venv', 'bin', 'python');
const PYTHON = existsSync(VENV_PYTHON) ? VENV_PYTHON : 'python3';
const dirs = [];
after(() => { for (const dir of dirs) rmSync(dir, { recursive: true, force: true }); });
const tempDir = (prefix) => { const dir = mkdtempSync(join(tmpdir(), prefix)); dirs.push(dir); return dir; };

function write(root, files) {
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  }
}
/** Run a command; it must pass. */
function ok(command, args) {
  const result = spawnSync(command, args, { encoding: 'utf8' });
  assert.equal(result.status, 0, `${command} ${args.join(' ')}: ${result.stderr}`);
}
function gitTree(files) {
  const root = tempDir('incr-git-');
  write(root, { '.gitignore': '.cache/\nbin/\n', ...files });
  ok('git', ['-C', root, 'init', '-q']);
  ok('git', ['-C', root, 'add', '-A']);
  ok('git', ['-C', root, '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qm', 'tree']);
  return root;
}

// A Python tree: module a (imported by c), b, a conftest in other/, a module named in a patch() string, a data file.
const PY_TREE = {
  'voc-datalake/pytest.ini': '[pytest]\n',
  'voc-datalake/conftest.py': 'import suite_helpers\n',
  'voc-datalake/suite_helpers.py': 'X = 1\n',
  'voc-datalake/lambda/conftest.py': 'import os\n',
  'voc-datalake/lambda/pkg/__init__.py': '',
  'voc-datalake/lambda/pkg/a.py': 'A = 1\n',
  'voc-datalake/lambda/pkg/b.py': 'B = 1\n',
  'voc-datalake/lambda/pkg/c.py': 'from pkg import a\n',
  'voc-datalake/lambda/pkg/data.json': '{}\n',
  'voc-datalake/lambda/pkg/test/test_a.py': 'from pkg.a import A\n\ndef test_a():\n    assert A\n',
  'voc-datalake/lambda/pkg/test/test_b.py': 'import pkg.b\n\ndef test_b():\n    assert pkg.b.B\n',
  'voc-datalake/lambda/pkg/test/test_c.py': 'from pkg import c\n\ndef test_c():\n    assert c\n',
  'voc-datalake/lambda/pkg/test/test_patch.py': "from unittest import mock\n\ndef test_p():\n    with mock.patch('pkg.b.B', 2):\n        pass\n",
  'voc-datalake/lambda/pkg/test/test_data.py': "from pathlib import Path\n\ndef test_d():\n    assert (Path(__file__).parent.parent / 'data.json').exists()\n",
  'voc-datalake/lambda/other/test/conftest.py': 'import helper_fixtures\n',
  'voc-datalake/lambda/other/test/helper_fixtures.py': 'F = 1\n',
  'voc-datalake/lambda/other/test/test_other.py': 'def test_o():\n    assert True\n',
  'voc-datalake/lambda/pkg/handler.py': 'H = 1\n',
  'voc-datalake/lambda/zed/handler.py': 'Z = 1\n',
  'voc-datalake/lambda/pkg/test/test_h.py': "def test_h():\n    assert 'handler.py'\n",
  'voc-datalake/lambda/zed/test/test_zed.py': "def test_z():\n    assert 'lambda/zed/handler.py'\n",
};

function selectFor(root, changed) {
  const list = join(root, 'changed.txt');
  writeFileSync(list, `${changed.join('\n')}\n`);
  const result = spawnSync(PYTHON, [SELECT, 'affected', '--cdk', join(root, 'voc-datalake'), '--changed', list], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  return result.stdout.split('\n').filter(Boolean);
}

describe('pytest_select.py affected: the tests a change reaches, through the import graph', () => {
  const root = tempDir('incr-py-');
  write(root, PY_TREE);
  const T = 'lambda/pkg/test/';

  it("selects a changed module's tests and its importers' tests, not another module's", () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/pkg/a.py']), [`${T}test_a.py`, `${T}test_c.py`]);
  });

  it('counts a module a string names (a patch target) as imported', () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/pkg/b.py']), [`${T}test_b.py`, `${T}test_patch.py`]);
  });

  it('selects the tests that name a changed data file, and a changed test module itself', () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/pkg/data.json']), [`${T}test_data.py`]);
    assert.deepEqual(selectFor(root, [`voc-datalake/${T}test_b.py`]), [`${T}test_b.py`]);
  });

  it('selects every test below a changed conftest or a test-support module it imports, and nothing for a doc', () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/other/test/helper_fixtures.py']), ['lambda/other/test/test_other.py']);
    assert.equal(selectFor(root, ['voc-datalake/lambda/conftest.py']).length, 8);
    assert.equal(selectFor(root, ['voc-datalake/suite_helpers.py']).length, 8);
    assert.deepEqual(selectFor(root, ['docs/unrelated.md']), []);
  });

  it("links a bare 'handler.py' to its own package's only, and a path to that file only", () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/pkg/handler.py']), [`${T}test_h.py`]);
    assert.deepEqual(selectFor(root, ['voc-datalake/lambda/zed/handler.py']), ['lambda/zed/test/test_zed.py']);
  });

  it('answers ALL for a setting every test reads', () => {
    assert.deepEqual(selectFor(root, ['voc-datalake/pytest.ini']), ['ALL voc-datalake/pytest.ini']);
    assert.deepEqual(selectFor(root, ['voc-datalake/requirements-dev.txt']), ['ALL voc-datalake/requirements-dev.txt']);
  });

  it('still reaches the importers of a deleted module', () => {
    const gone = tempDir('incr-py-gone-');
    write(gone, PY_TREE);
    rmSync(join(gone, 'voc-datalake/lambda/pkg/a.py'));
    assert.deepEqual(selectFor(gone, ['voc-datalake/lambda/pkg/a.py']), [`${T}test_a.py`, `${T}test_c.py`]);
  });
});

const JUNIT = `<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" tests="4">
<testcase classname="lambda.pkg.test.test_a" name="test_a" time="0.1"><failure message="x">boom</failure></testcase>
<testcase classname="lambda.pkg.test.test_b.TestB" name="test_b[one-two]" time="0.1"><error message="x">setup</error></testcase>
<testcase classname="lambda.pkg.test.test_c" name="test_c" time="0.1"/>
<testcase classname="" name="lambda.pkg.test.test_patch" time="0.1"><error message="collection">E</error></testcase>
</testsuite></testsuites>`;

describe('pytest_select.py failed / count: the junit report of a run', () => {
  it('turns failed and errored testcases back into node ids (classes, parameters, a collection error)', () => {
    const root = tempDir('incr-junit-');
    write(root, { ...PY_TREE, 'run/pytest-all.xml': JUNIT });
    const result = spawnSync(PYTHON, [SELECT, 'failed', '--cdk', join(root, 'voc-datalake'), join(root, 'run/pytest-all.xml')], { encoding: 'utf8' });
    assert.equal(result.status, 0, result.stderr);
    assert.deepEqual(result.stdout.split('\n').filter(Boolean), [
      'lambda/pkg/test/test_a.py::test_a', 'lambda/pkg/test/test_b.py::TestB::test_b[one-two]', 'lambda/pkg/test/test_patch.py',
    ]);
    const count = spawnSync(PYTHON, [SELECT, 'count', join(root, 'run/pytest-all.xml'), join(root, 'run/none.xml')], { encoding: 'utf8' });
    assert.equal(count.stdout.trim(), '4');
  });
});

describe('incremental.mjs: the trees steps passed on', () => {
  it('records a tree, and tells what changed since (an edit, a new untracked file, a deletion), never an ignored file', () => {
    const root = gitTree({ 'a.py': 'A = 1\n', 'b.md': 'doc\n', 'c.ts': 'x\n' });
    const state = join(root, '.cache', 'state');
    const before = manifest(root);
    record(state, 'pytest', before, 'run-1');
    assert.equal(green(state, 'pytest').run, 'run-1');
    write(root, { 'a.py': 'A = 2\n', 'new.py': 'N = 1\n', '.cache/ignored.txt': 'x' });
    rmSync(join(root, 'c.ts'));
    const now = manifest(root);
    assert.deepEqual(changedPaths(readManifest(join(state, 'trees', `${green(state, 'pytest').tree}.tsv`)), now), ['a.py', 'c.ts', 'new.py']);
  });

  it("digests only CodeQL's inputs: a doc change leaves it as it was, a source or its config changes it", () => {
    const step = 'codeql: security and quality';
    const tree = new Map([['a.py', '1'], ['README.md', '1'], ['scripts/codeql-config.yml', '1']]);
    const base = inputDigest(step, tree);
    assert.equal(inputDigest(step, new Map([...tree, ['README.md', '2']])), base);
    assert.notEqual(inputDigest(step, new Map([...tree, ['a.py', '2']])), base);
    assert.notEqual(inputDigest(step, new Map([...tree, ['scripts/codeql-config.yml', '2']])), base);
    assert.notEqual(inputDigest(step, tree, 'codeql 2.99'), base, 'a new CLI reruns it');
    assert.notEqual(inputDigest('audit: detector tests', new Map([...tree, ['README.md', '2']])), inputDigest('audit: detector tests', tree));
  });

  it("reads vitest's JSON report for its failed files, and finds the tests that name a changed file", () => {
    const root = tempDir('incr-vitest-');
    write(root, {
      'r.json': JSON.stringify({ numTotalTests: 3, testResults: [{ name: '/x/a.test.ts', status: 'failed' }, { name: '/x/b.test.ts', status: 'passed' }] }),
      'lib/reads.test.ts': "readFileSync('../lambda/jobs/sweeps.py')\n", 'lib/other.test.ts': 'import x from "./x"\n',
      'lib/uses-gone.test.ts': "import { y } from './removed-helper'\n", 'node_modules/dep/z.test.ts': 'sweeps.py',
    });
    assert.deepEqual(vitestFailed([join(root, 'r.json'), join(root, 'missing.json')]), ['/x/a.test.ts']);
    assert.deepEqual(mentions(root, ['voc-datalake/lambda/jobs/sweeps.py', 'lib/x.ts']), [join(root, 'lib/reads.test.ts')]);
    assert.deepEqual(mentions(root, ['lib/removed-helper.ts'], root), [join(root, 'lib/uses-gone.test.ts')]);
  });
});

/**
 * A tree for pytest-suite.sh's incremental paths: PY_TREE in git, a stand-in python whose `-m pytest` appends its
 * arguments to calls.log, writes a junit report with two tests when asked, and exits FAKE_RC (else 0); every other
 * call (the selector) is the real Python.
 */
function suiteTree() {
  const root = gitTree({ ...PY_TREE, 'scripts/coverage/check-per-file-coverage.mjs': '' });
  const python = join(root, 'bin', 'python');
  write(root, {
    'bin/python': `#!/bin/bash\nif [[ "$1" == -m && "$2" == pytest ]]; then\n  printf '%s\\n' "$*" >> "${root}/.cache/calls.log"\n  for a in "$@"; do case "$a" in --junitxml=*) printf '<testsuites><testsuite><testcase classname="x" name="a"/><testcase classname="x" name="b"/></testsuite></testsuites>' > "\${a#--junitxml=}" ;; esac; done\n  exit "\${FAKE_RC:-0}"\nfi\nexec ${PYTHON} "$@"\n`,
    '.cache/coverage/python.coverage': 'the full run\'s data\n',
  });
  chmodSync(python, 0o755);
  const state = join(root, '.cache', 'incr');
  const run = join(root, '.cache', 'run');
  mkdirSync(run, { recursive: true });
  return { root, state, run, calls: () => callsOf(root) };
}
/** What the stand-in tool was called with, one call a line. */
const callsOf = (root) => {
  const log = join(root, '.cache', 'calls.log');
  return existsSync(log) ? readFileSync(log, 'utf8').trim().split('\n') : [];
};
/**
 * One step's script on `tree` as validate.sh's run_step starts it: the tree now as its manifest, the state folder, a
 * note file and a full command that only says it ran. Its exit status, output and note.
 */
function stepRun(tree, script, args, env) {
  const tm = join(tree.root, '.cache', 'tree-now.tsv');
  spawnSync('node', [join(HERE, 'lib', 'incremental.mjs'), 'manifest', tree.root, tm]);
  const cdk = join(tree.root, 'voc-datalake');
  const noteFile = join(tree.root, '.cache', 'note.txt');
  const result = spawnSync('/bin/bash', [script, ...args], {
    encoding: 'utf8',
    env: {
      PATH: process.env.PATH, HOME: process.env.HOME, ROOT: tree.root, CDK: cdk, FRONTEND: join(cdk, 'frontend'),
      STREAM: join(cdk, 'lambda', 'stream'), VALIDATE_RUN: join(tree.root, '.cache', 'run'), VALIDATE_STATE_DIR: tree.state,
      VALIDATE_STEP_MANIFEST: tm, VALIDATE_STEP_NOTE: noteFile, VALIDATE_STEP_FULL_CMD: 'echo FULL-STEP', ...env,
    },
  });
  const note = existsSync(noteFile) ? readFileSync(noteFile, 'utf8').trim() : '';
  return { status: result.status, out: `${result.stdout}${result.stderr}`, note };
}
function suite(tree, args, env = {}) {
  return stepRun(tree, SUITE, args, {
    PYTHON_BIN: join(tree.root, 'bin', 'python'), VALIDATE_PYTEST_WORKERS: '4', COVERAGE_PRUNE: '', GITHUB_SHA: '',
    VALIDATE_STEP: 'pytest', ...env,
  });
}
const recordNow = (tree) => record(tree.state, 'pytest', manifest(tree.root), 'run-green');

describe('pytest-suite.sh incremental: failed tests first, then the affected ones, untraced', () => {
  it('stops on a failed test of the last run that still fails, without running the others', () => {
    const tree = suiteTree();
    recordNow(tree);
    const last = join(tree.root, '.cache', 'last');
    write(last, { 'pytest-all.xml': JUNIT });
    write(tree.root, { 'voc-datalake/lambda/pkg/b.py': 'B = 2\n' });
    const result = suite(tree, ['incremental', 'all'], { VALIDATE_LAST_RUN: last, FAKE_RC: '1' });
    assert.equal(result.status, 1, result.out);
    const calls = tree.calls();
    assert.equal(calls.length, 1, calls.join('\n'));
    assert.match(calls[0], /-n 2 --dist loadgroup --no-cov/);
    assert.match(calls[0], /lambda\/pkg\/test\/test_a\.py::test_a/);
    assert.match(calls[0], /test_b\.py::TestB::test_b\[one-two\] lambda\/pkg\/test\/test_patch\.py$/);
    assert.match(result.note, /still fail/);
  });

  it('then runs only the affected tests, untraced, leaving the full run\'s coverage data as it was', () => {
    const tree = suiteTree();
    recordNow(tree);
    write(tree.root, { 'voc-datalake/lambda/pkg/a.py': 'A = 2\n' });
    mkdirSync(join(tree.state, 'counts'), { recursive: true });
    writeFileSync(join(tree.state, 'counts', 'pytest-all'), '69000\n');
    const result = suite(tree, ['incremental', 'all']);
    assert.equal(result.status, 0, result.out);
    const calls = tree.calls();
    assert.equal(calls.length, 2, calls.join('\n'));   // the traced kind's tests, then the timing ones
    for (const call of calls) {
      assert.match(call, /--no-cov/);
      assert.match(call, /lambda\/pkg\/test\/test_a\.py lambda\/pkg\/test\/test_c\.py$/);
    }
    assert.match(calls[0], /-n 2 --dist loadgroup -m not timing/);
    assert.match(calls[1], /-p no:xdist --no-cov -m timing/);
    assert.equal(result.note, 'incremental — 4 of 69000 tests, coverage gate not judged');
    assert.equal(readFileSync(join(tree.root, '.cache/coverage/python.coverage'), 'utf8'), 'the full run\'s data\n');
    assert.deepEqual(spawnSync('ls', [join(tree.root, '.cache/coverage')], { encoding: 'utf8' }).stdout.trim().split('\n'), ['python.coverage']);
  });

  it('runs nothing when no change reaches a test, and the full step with no green run or after a global change', () => {
    const tree = suiteTree();
    recordNow(tree);
    write(tree.root, { 'docs/notes.md': 'x\n' });
    const none = suite(tree, ['incremental', 'all']);
    assert.equal(none.status, 0, none.out);
    assert.deepEqual(tree.calls(), []);
    assert.match(none.note, /^incremental — 0 tests .*coverage gate not judged$/);
    write(tree.root, { 'voc-datalake/pytest.ini': '[pytest]\naddopts = -x\n' });
    assert.match(suite(tree, ['incremental', 'all']).out, /pytest\.ini changed, which every test reads[\s\S]*FULL-STEP/);
    const fresh = suiteTree();
    assert.match(suite(fresh, ['incremental', 'all']).out, /no green run of this step recorded yet[\s\S]*FULL-STEP/);
  });

  it('under --failed runs the full step when the last failure was no failed test (the coverage gate)', () => {
    const tree = suiteTree();
    recordNow(tree);
    const last = join(tree.root, '.cache', 'last');
    write(last, { 'pytest-all.xml': '<testsuites><testsuite><testcase classname="x" name="ok"/></testsuite></testsuites>' });
    const result = suite(tree, ['incremental', 'all'], { VALIDATE_LAST_RUN: last, VALIDATE_MODE: 'failed', VALIDATE_STEP_LAST_STATUS: 'FAIL' });
    assert.equal(result.status, 0, result.out);
    assert.match(result.out, /no failed test[\s\S]*FULL-STEP/);
    assert.deepEqual(tree.calls(), []);
  });

  it('writes the junit report a later --failed reads (a local full run), and none on CI', () => {
    const tree = suiteTree();
    assert.equal(suite(tree, ['all']).status, 0);
    assert.ok(existsSync(join(tree.run, 'pytest-all.xml')));
    assert.equal(readFileSync(join(tree.state, 'counts', 'pytest-all'), 'utf8').trim(), '4');
    const ci = suiteTree();
    assert.equal(suite(ci, ['all'], { GITHUB_ACTIONS: 'true' }).status, 0);
    assert.ok(!existsSync(join(ci.run, 'pytest-all.xml')));
    assert.ok(ci.calls().every((call) => !call.includes('--junitxml')));
  });

  it('combines in incremental mode only shards of the tree now, else says the coverage gate is not judged', () => {
    const tree = suiteTree();
    const result = suite(tree, ['combine-current']);
    assert.equal(result.status, 0, result.out);
    assert.match(result.note, /^not judged: the shards' coverage data is not of this tree/);
    assert.equal(readFileSync(join(tree.root, '.cache/coverage/python.coverage'), 'utf8'), 'the full run\'s data\n');
    assert.equal(suite(tree, ['combine']).status, 1, 'the full gate\'s combine still refuses');
  });
});

/**
 * scripts/lib/vitest-incremental.sh on a git tree whose CDK suite has two specs, with a stand-in `npx` that appends
 * its arguments to calls.log, writes the JSON report it is asked for (3 tests) and exits FAKE_RC.
 */
function vitestTree() {
  const root = gitTree({
    'voc-datalake/lib/a.ts': 'export const a = 1\n', 'voc-datalake/lib/a.test.ts': "import { a } from './a'\n",
    'voc-datalake/lib/reads.test.ts': "readFileSync('sweeps.py')\n", 'voc-datalake/lambda/jobs/sweeps.py': 'X = 1\n',
  });
  write(root, {
    'bin/npx': `#!/bin/bash\nprintf '%s\\n' "$*" >> "${root}/.cache/calls.log"\nfor a in "$@"; do case "$a" in --outputFile.json=*) printf '{"numTotalTests":3,"testResults":[]}' > "\${a#--outputFile.json=}" ;; esac; done\nexit "\${FAKE_RC:-0}"\n`,
  });
  chmodSync(join(root, 'bin', 'npx'), 0o755);
  mkdirSync(join(root, '.cache', 'run'), { recursive: true });
  const state = join(root, '.cache', 'incr');
  record(state, 'vitest: CDK app', manifest(root), 'run-green');
  return { root, state, calls: () => callsOf(root) };
}
function vitestSuite(tree, env = {}) {
  return stepRun(tree, join(HERE, 'lib', 'vitest-incremental.sh'), ['cdk'], {
    PATH: `${join(tree.root, 'bin')}:${process.env.PATH}`, VALIDATE_STEP: 'vitest: CDK app', VALIDATE_VITEST_TIMEOUT_MS: '30000', ...env,
  });
}

describe('vitest-incremental.sh: failed files first, then vitest related, without coverage', () => {
  it('stops on a failed file of the last run that still fails, without the related run', () => {
    const tree = vitestTree();
    const failed = join(tree.root, 'voc-datalake', 'lib', 'a.test.ts');
    const last = join(tree.root, '.cache', 'last');
    write(last, { 'vitest-cdk.json': JSON.stringify({ testResults: [{ name: failed, status: 'failed' }] }) });
    const result = vitestSuite(tree, { VALIDATE_LAST_RUN: last, FAKE_RC: '1' });
    assert.equal(result.status, 1, result.out);
    assert.deepEqual(tree.calls().map((c) => c.split(' ').slice(0, 3).join(' ')), [`vitest run ${failed}`]);
    assert.match(result.note, /still fail/);
  });

  it('runs vitest related on the changed source and the specs that name a changed file, files before options', () => {
    const tree = vitestTree();
    write(tree.root, { 'voc-datalake/lib/a.ts': 'export const a = 2\n', 'voc-datalake/lambda/jobs/sweeps.py': 'X = 2\n' });
    const result = vitestSuite(tree);
    assert.equal(result.status, 0, result.out);
    const calls = tree.calls();
    assert.equal(calls.length, 1, calls.join('\n'));
    const cdk = join(tree.root, 'voc-datalake');
    assert.ok(calls[0].startsWith(`vitest related ${cdk}/lib/a.ts ${cdk}/lib/reads.test.ts --run --passWithNoTests `), calls[0]);
    assert.doesNotMatch(calls[0], /coverage/);
    assert.equal(result.note, 'incremental — 3 tests, coverage gate not judged');
  });

  it('runs the full step after a change to a setting the whole suite reads', () => {
    const tree = vitestTree();
    write(tree.root, { 'voc-datalake/vitest.config.ts': 'export default {}\n' });
    assert.match(vitestSuite(tree).out, /vitest\.config\.ts changed[\s\S]*FULL-STEP/);
    assert.deepEqual(tree.calls(), []);
  });
});

// validate.sh in a dry run, with a state folder of the test's own (VALIDATE_DRY_RUN_STATE): a dry run never records
// into the real one.
const LANES = {
  VOC_VALIDATE_JOBS: '', VOC_VALIDATE_RAM: 'off', GITHUB_ACTIONS: '', VALIDATE_PINNED: '', VALIDATE_STATE_DIR: '',
  VALIDATE_NUMA_ROOT: tempDir('incr-numa-'),
};
function validate(args, env = {}) {
  const result = spawnSync('/bin/bash', [VALIDATE, ...args], { encoding: 'utf8', env: { ...process.env, ...LANES, ...env } });
  return { status: result.status, out: `${result.stdout}${result.stderr}` };
}
const commands = (args, env) => {
  const result = validate(args, env);
  assert.equal(result.status, 0, result.out);
  return new Map(result.out.split('\n').filter(Boolean).map((line) => [line.split('\t')[0], line.split('\t').slice(1).join('\t')]));
};

describe('validate.sh: a run without the flags keeps every step and command; incremental mode swaps only the test steps', () => {
  it('runs on CI exactly the defined commands, and locally adds only the vitest JSON report', () => {
    const defined = commands([], { VALIDATE_LIST_COMMANDS: 'defined' });
    assert.ok(defined.size > 60);
    assert.deepEqual(commands([], { VALIDATE_LIST_COMMANDS: 'effective', GITHUB_ACTIONS: 'true' }), defined);
    const local = commands([], { VALIDATE_LIST_COMMANDS: 'effective' });
    assert.deepEqual([...local.keys()], [...defined.keys()]);
    for (const [name, command] of local) {
      if (/^vitest: (CDK app|stream Lambda|frontend)$/.test(name)) {
        assert.equal(command.replace(/--reporter=default --reporter=json --outputFile\.json="\$VALIDATE_RUN\/vitest-[a-z]+\.json" /, ''), defined.get(name));
      } else {
        assert.equal(command, defined.get(name), name);
      }
    }
  });

  it('in --incremental runs the pytest step and the vitest suites incrementally, every other step as defined', () => {
    const defined = commands([], { VALIDATE_LIST_COMMANDS: 'defined' });
    const incremental = commands(['--incremental'], { VALIDATE_LIST_COMMANDS: 'effective' });
    const swapped = [...incremental].filter(([name, command]) => command !== defined.get(name)).map(([name]) => name);
    assert.deepEqual(swapped, ['pytest', 'vitest: CDK app', 'vitest: stream Lambda', 'vitest: frontend']);
    assert.match(incremental.get('pytest'), /pytest-suite\.sh incremental all$/);
  });
});

describe('validate.sh --incremental skips an unchanged slow step', () => {
  const STEP = 'codeql: security and quality';
  const state = tempDir('incr-state-');
  const logs = tempDir('incr-logs-');
  let n = 0;
  const run = (args) => validate(['--dry-run', '--only', 'codeql', ...args], {
    VALIDATE_DRY_RUN_STATE: state, VALIDATE_LOG_ROOT: logs, VALIDATE_LOG_DIR: join(logs, String(++n).padStart(3, '0')),
  });

  it('runs it in a normal run (recording its green tree), skips it while its inputs are as then, reruns a changed one', () => {
    const full = run([]);
    assert.equal(full.status, 0, full.out);
    assert.match(full.out, /\] start +codeql: security and quality/);
    assert.ok(green(state, STEP), 'the normal run recorded its green tree');
    assert.match(run([]).out, /\] start +codeql/, 'a normal run never skips');
    const skipped = run(['--incremental']);
    assert.equal(skipped.status, 0, skipped.out);
    assert.match(skipped.out, /\] skip +codeql: security and quality \(unchanged since \d+\)/);
    assert.match(skipped.out, /^skipped +0 +sec +codeql: security and quality$/m);
    assert.match(skipped.out, /validate: incremental: run the full gate \(CI does\) before merging/);
    // An input changed since (its recorded digest is another tree's): it runs again.
    const file = join(state, 'green', 'codeql-security-and-quality.json');
    writeFileSync(file, JSON.stringify({ ...JSON.parse(readFileSync(file, 'utf8')), digest: 'another tree' }));
    assert.match(run(['--incremental']).out, /\] start +codeql: security and quality/);
  });

  it('counts a skipped step as passed for --failed', () => {
    const skippedLast = run(['--incremental']);
    assert.equal(skippedLast.status, 0, skippedLast.out);
    assert.match(skippedLast.out, /\] skip +codeql/);
    assert.match(run(['--failed']).out, /nothing to re-run/);
  });
});
