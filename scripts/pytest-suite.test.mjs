// scripts/pytest-suite.sh's shards and combine (8.00.00): each shard stamps its coverage data with the tree it tested,
// and the combine refuses a shard whose stamp is not the tree's now, so a shard re-run after a fix is never combined
// with the other shard's data of before it. Runs the real script on a throwaway git tree, with a stand-in Python that
// writes a coverage file for pytest and does nothing for coverage.py, and a stand-in per-file gate.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, describe, it } from 'node:test';

const SCRIPT = new URL('./pytest-suite.sh', import.meta.url).pathname;
const roots = [];
after(() => { for (const root of roots) rmSync(root, { recursive: true, force: true }); });

const git = (root, ...args) => {
  const result = spawnSync('git', ['-C', root, ...args], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
};

/** A git tree with a voc-datalake/ file, a stand-in Python and per-file gate; `withGit: false` leaves out the repository. */
function makeRoot({ withGit = true } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'pytest-suite-'));
  roots.push(root);
  mkdirSync(join(root, 'voc-datalake', 'lambda'), { recursive: true });
  mkdirSync(join(root, 'scripts', 'coverage'), { recursive: true });
  writeFileSync(join(root, 'voc-datalake', 'lambda', 'handler.py'), 'X = 1\n');
  writeFileSync(join(root, 'scripts', 'coverage', 'check-per-file-coverage.mjs'), '');
  writeFileSync(join(root, '.gitignore'), '.cache/\nbin/\n');
  mkdirSync(join(root, 'bin'));
  const python = join(root, 'bin', 'python');
  // pytest writes the traced run's data to COVERAGE_FILE; every other call (coverage.py) succeeds and writes nothing.
  writeFileSync(python, '#!/bin/bash\nif [[ "$2" == pytest && -n "${COVERAGE_FILE:-}" ]]; then echo data > "$COVERAGE_FILE"; fi\nexit 0\n');
  chmodSync(python, 0o755);
  if (withGit) {
    git(root, 'init', '-q');
    git(root, 'add', '-A');
    git(root, '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qm', 'tree');
  }
  return root;
}

/** `pytest-suite.sh <args>` on `root`: exit status and stderr. */
function suite(root, args, env = {}) {
  const result = spawnSync('/bin/bash', [SCRIPT, ...args], {
    encoding: 'utf8',
    env: {
      PATH: process.env.PATH, HOME: process.env.HOME, ROOT: root, CDK: join(root, 'voc-datalake'),
      PYTHON_BIN: join(root, 'bin', 'python'), VALIDATE_PYTEST_WORKERS: '1', COVERAGE_PRUNE: '', GITHUB_SHA: '', ...env,
    },
  });
  return { status: result.status, stderr: result.stderr };
}
const passes = (result) => assert.equal(result.status, 0, result.stderr);
const shards = (root, env) => { passes(suite(root, ['shard', '1'], env)); passes(suite(root, ['shard', '2'], env)); };

describe('pytest-suite.sh combine judges only both shards of the tree now', () => {
  it('combines a fresh pair', () => {
    const root = makeRoot();
    shards(root);
    passes(suite(root, ['combine']));
    assert.ok(existsSync(join(root, '.cache', 'coverage', 'shards', 'python-1.stamp')));
  });

  it('refuses, naming it, a shard of a tree that changed since (a tracked edit, then only shard 1 again)', () => {
    const root = makeRoot();
    shards(root);
    writeFileSync(join(root, 'voc-datalake', 'lambda', 'handler.py'), 'X = 2\n');
    passes(suite(root, ['shard', '1']));
    const result = suite(root, ['combine']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /the coverage data of shard 2\/2 is of another tree/);
    passes(suite(root, ['shard', '2']));
    passes(suite(root, ['combine']));
  });

  it('counts an untracked file under voc-datalake/, never an ignored one', () => {
    const root = makeRoot();
    shards(root);
    mkdirSync(join(root, '.cache', 'other'), { recursive: true });
    writeFileSync(join(root, '.cache', 'other', 'report.json'), '{}');
    passes(suite(root, ['combine']));
    writeFileSync(join(root, 'voc-datalake', 'lambda', 'new_test.py'), 'def test_x():\n    pass\n');
    const result = suite(root, ['combine']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /shard 1\/2 is of another tree/);
  });

  it('refuses a shard with no stamp (its data from before the stamps)', () => {
    const root = makeRoot();
    shards(root);
    rmSync(join(root, '.cache', 'coverage', 'shards', 'python-2.stamp'));
    const result = suite(root, ['combine']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /shard 2\/2 is of another tree \(no stamp;/);
  });

  it('on CI goes by the run\'s commit: a re-run of a failed job (same commit) combines, another commit does not', () => {
    const root = makeRoot();
    shards(root, { GITHUB_SHA: 'aaaa' });
    writeFileSync(join(root, 'voc-datalake', 'lambda', 'handler.py'), 'X = 3\n');   // a runner's tree is the commit's
    passes(suite(root, ['shard', '2'], { GITHUB_SHA: 'aaaa' }));
    passes(suite(root, ['combine'], { GITHUB_SHA: 'aaaa' }));
    passes(suite(root, ['shard', '1'], { GITHUB_SHA: 'bbbb' }));
    const result = suite(root, ['combine'], { GITHUB_SHA: 'bbbb' });
    assert.equal(result.status, 1);
    assert.match(result.stderr, /shard 2\/2 is of another tree \(commit aaaa; now commit bbbb\)/);
  });

  it('outside a git work tree, combines only within the validate run that ran both shards', () => {
    const root = makeRoot({ withGit: false });
    shards(root, { VALIDATE_RUN: 'run-a' });
    passes(suite(root, ['combine'], { VALIDATE_RUN: 'run-a' }));
    assert.equal(suite(root, ['combine'], { VALIDATE_RUN: 'run-b' }).status, 1);
  });
});
