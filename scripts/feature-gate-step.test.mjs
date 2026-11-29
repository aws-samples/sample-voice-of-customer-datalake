// Tests for scripts/feature-gate-step.sh. Its parts run through fake python, ruff and npx that print their argv, in a
// throwaway git repository, so the real default commands, the strict-base rule and the local base default are seen
// as the step builds them; the real check, tests, ruff and pyright are not run here. Stubbed parts (the test switch)
// show that every part runs and that the step fails naming each failed one.
import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { spawnSync } from 'node:child_process'
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const SCRIPT = new URL('./feature-gate-step.sh', import.meta.url).pathname
const PARTS = ['CHECK', 'TESTS', 'RUFF', 'PYRIGHT']

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' })
  assert.equal(r.status, 0, r.stderr)
  return r.stdout.trim()
}

const commit = (dir, message) =>
  git(dir, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-q', '--allow-empty', '-m', message)

/** A throwaway repository: HEAD is two commits, `origin/voc-multiplayer` names the first (the fork point) unless
 * `noBase`; with `tipMoved` it names a later commit off HEAD's line instead, as when the base branch moved on after a
 * helper forked from it. */
function repo({ noBase = false, tipMoved = false } = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'feature-gate-step-'))
  git(dir, 'init', '-q')
  commit(dir, 'one')
  const fork = git(dir, 'rev-parse', 'HEAD')
  commit(dir, 'two')
  if (tipMoved) {
    const head = git(dir, 'rev-parse', 'HEAD')
    git(dir, 'checkout', '-q', fork)
    commit(dir, 'on the base branch since')
    git(dir, 'update-ref', 'refs/remotes/origin/voc-multiplayer', git(dir, 'rev-parse', 'HEAD'))
    git(dir, 'checkout', '-q', head)
  } else if (!noBase) {
    git(dir, 'update-ref', 'refs/remotes/origin/voc-multiplayer', fork)
  }
  const bin = join(dir, 'bin')
  mkdirSync(bin)
  mkdirSync(join(dir, 'cdk'))
  for (const name of ['python-fake', 'ruff', 'npx']) {
    writeFileSync(join(bin, name), `#!/bin/sh\necho "${name} pwd=$(basename "$(pwd)" | cut -c1-18) base=$FEATURE_GATE_BASE_REF args=$*"\n`)
    chmodSync(join(bin, name), 0o755)
  }
  return { dir, bin, fork }
}

function run({ statuses = null, env: extra = {}, noBase = false, tipMoved = false } = {}) {
  const { dir, bin, fork } = repo({ noBase, tipMoved })
  try {
    const env = { ...process.env, PATH: `${bin}:${process.env.PATH}`, ROOT: dir, CDK: join(dir, 'cdk'),
      PYTHON_BIN: join(bin, 'python-fake'), ...extra }
    for (const key of ['CI', 'GITHUB_ACTIONS', 'FEATURE_GATE_BASE_REF', 'FEATURE_GATE_STEP_TEST',
      ...PARTS.map((p) => `FEATURE_GATE_STEP_${p}`)]) if (!(key in extra)) delete env[key]
    if (statuses) {
      env.FEATURE_GATE_STEP_TEST = '1'
      for (const part of PARTS) env[`FEATURE_GATE_STEP_${part}`] = `echo ${part.toLowerCase()}-ran; exit ${statuses[part] ?? 0}`
    }
    const result = spawnSync('bash', [SCRIPT], { env, encoding: 'utf8' })
    return { status: result.status, out: result.stdout + result.stderr, fork }
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

test('the real parts: the check strict against the fork point, the tests, ruff from CDK, pyright', () => {
  const { status, out, fork } = run()
  assert.equal(status, 0, out)
  assert.match(out, new RegExp(`python-fake pwd=feature-gate-step- base=${fork} args=scripts/feature_gate.py check --strict-base`))
  assert.match(out, /python-fake pwd=feature-gate-step- base=\S+ args=-m pytest -c scripts\/feature_gate\/pytest.ini scripts\/feature_gate\/test/)
  assert.match(out, /ruff pwd=cdk base=\S+ args=check --config ruff.toml ..\/scripts\/feature_gate ..\/scripts\/feature_gate.py/)
  assert.match(out, /npx pwd=feature-gate-step- base=\S+ args=pyright --pythonpath \S+python-fake -p scripts\/feature_gate\/pyproject.toml/)
  assert.match(out, new RegExp(`features: ok \\(check, tests, ruff, pyright; base ${fork}, this tree's fork point\\)`))
})

test("a helper's tree whose base branch moved on compares against its fork point, not the tip", () => {
  const { status, out, fork } = run({ tipMoved: true })
  assert.equal(status, 0, out)
  assert.match(out, new RegExp(`features: base ${fork} \\(this tree's fork point\\)`))
  assert.match(out, new RegExp(`base=${fork} args=scripts/feature_gate.py check --strict-base`))
})

test('a set FEATURE_GATE_BASE_REF wins over the fork point, and CI never takes the fork point', () => {
  const set = run({ env: { FEATURE_GATE_BASE_REF: 'HEAD' } })
  assert.match(set.out, /python-fake pwd=\S+ base=HEAD args=scripts\/feature_gate.py check --strict-base/)
  for (const flag of ['CI', 'GITHUB_ACTIONS']) {
    const ci = run({ env: { [flag]: 'true' } })
    assert.match(ci.out, /base=origin\/voc-multiplayer args=scripts\/feature_gate.py check --strict-base/, flag)
    assert.match(ci.out, /features: base origin\/voc-multiplayer \(CI's default\)/, flag)
  }
})

test('a base ref with shell characters reaches the check as data, never as shell', () => {
  const payload = 'x"; echo INJECTED; "$(echo INJECTED)'
  const { out } = run({ env: { FEATURE_GATE_BASE_REF: payload } })
  // Run as shell, the payload would print a line that is exactly INJECTED; as data it only appears quoted back.
  assert.doesNotMatch(out, /^INJECTED$/m)
  assert.ok(out.includes(`features: base ${payload} (set)`), out)
})

test('with no base branch here the check falls back to the tip, says so, and is not strict', () => {
  const { status, out } = run({ noBase: true })
  assert.equal(status, 0, out)
  assert.match(out, /features: base origin\/voc-multiplayer \(the tip: no merge-base with origin\/voc-multiplayer here/)
  assert.match(out, /base=origin\/voc-multiplayer args=scripts\/feature_gate.py check\s*$/m)
})

test('a red check still runs the tests, ruff and pyright, and fails naming the check', () => {
  // The case that let two lint errors land: a helper's check was red on the base's newer items.
  const { status, out } = run({ statuses: { CHECK: 1 } })
  assert.equal(status, 1, out)
  for (const part of ['tests', 'ruff', 'pyright']) assert.match(out, new RegExp(`${part}-ran`))
  assert.match(out, /features: FAILED: check \(every part ran/)
})

test('each failed part is named, a passing one is not, and any one failed part fails the step', () => {
  const two = run({ statuses: { RUFF: 1, PYRIGHT: 2 } })
  assert.equal(two.status, 1, two.out)
  assert.match(two.out, /features: FAILED: ruff pyright \(/)
  for (const part of PARTS) {
    const { status, out } = run({ statuses: { [part]: 1 } })
    assert.equal(status, 1, `${part}: ${out}`)
    assert.match(out, new RegExp(`FAILED: ${part.toLowerCase()} \\(`))
  }
})

test('a run with overridden parts names them and exits 3, never 0', () => {
  const { status, out } = run({ statuses: {} })
  assert.equal(status, 3, out)
  assert.match(out, /features: check \(overridden for a test\)/)
  assert.match(out, /features: NOT A GATE: overridden parts: check tests ruff pyright \(a test run; exits 3\)/)
  assert.doesNotMatch(out, /features: ok/)
})

test('a stray override is ignored without the test switch, and in CI even with it', () => {
  const stray = run({ env: { FEATURE_GATE_STEP_RUFF: 'true' } })
  assert.match(stray.out, /ruff pwd=cdk/)            // the real ruff part ran
  assert.doesNotMatch(stray.out, /overridden/)
  const ci = run({ env: { CI: 'true', FEATURE_GATE_STEP_TEST: '1', FEATURE_GATE_STEP_RUFF: 'true' } })
  assert.match(ci.out, /ruff pwd=cdk/)
  assert.doesNotMatch(ci.out, /overridden/)
})

for (const name of ['ROOT', 'CDK', 'PYTHON_BIN']) {
  test(`the step refuses to run without validate.sh's ${name}`, () => {
    const env = { ...process.env, ROOT: '/x', CDK: '/x', PYTHON_BIN: 'python3' }
    delete env[name]
    const result = spawnSync('bash', [SCRIPT], { env, encoding: 'utf8' })
    assert.notEqual(result.status, 0)
    assert.match(result.stdout + result.stderr, new RegExp(`${name} is set by validate\\.sh`))
  })
}
