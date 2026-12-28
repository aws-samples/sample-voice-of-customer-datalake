import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import {
  EPSILON, branchCountsOf, branchReport, evaluate, initBaseline, main, normalisePath, parseArgs, parseBaseline, parseReport,
  rateOf, shrinkBaseline,
} from './check-per-file-coverage.mjs'

const REPO = '/repo'
const PY = { repoRoot: REPO, base: 'voc-datalake' }
const pyReport = (files) => JSON.stringify({
  meta: { format: 3 },
  files: Object.fromEntries(Object.entries(files).map(([path, [covered, total]]) => [path, { summary: { covered_lines: covered, num_statements: total } }])),
})
const vitestReport = (files) => JSON.stringify({
  total: { lines: { total: 1, covered: 1 } },
  ...Object.fromEntries(Object.entries(files).map(([path, [covered, total]]) => [path, { lines: { covered, total, pct: 0 } }])),
})
const filesOf = (entries) => new Map(Object.entries(entries).map(([path, [covered, total]]) => [path, { covered, total }]))
const baseline = (...rows) => `# header\n${rows.join('\n')}\n`

test('rates are truncated to two decimals, never rounded up', () => {
  assert.equal(rateOf(2, 3), 66.66)
  assert.equal(rateOf(799, 1000), 79.9)
  assert.equal(rateOf(7999, 10000), 79.99)
  assert.equal(rateOf(5, 5), 100)
})

test('report paths become repo-relative POSIX paths, relative ones against the base', () => {
  assert.equal(normalisePath('lambda/api/x.py', PY), 'voc-datalake/lambda/api/x.py')
  assert.equal(normalisePath('/repo/voc-datalake/frontend/src/a.ts', { repoRoot: REPO, base: 'voc-datalake/frontend' }), 'voc-datalake/frontend/src/a.ts')
  assert.equal(normalisePath('./lambda/../plugins/p.py', PY), 'voc-datalake/plugins/p.py')
})

test('a report path outside the repository cannot run', () => {
  assert.throws(() => normalisePath('/elsewhere/a.ts', PY), /outside the repository/)
  assert.throws(() => normalisePath('../../x.py', PY), /outside the repository/)
})

test('reads coverage.py JSON (statements) and vitest json-summary (lines)', () => {
  assert.deepEqual(parseReport('py', pyReport({ 'lambda/a.py': [3, 4] }), PY), new Map([['voc-datalake/lambda/a.py', { covered: 3, total: 4, branches: null }]]))
  const fe = parseReport('vitest', vitestReport({ '/repo/f/src/a.tsx': [1, 2] }), { repoRoot: REPO, base: 'f' })
  assert.deepEqual(fe, new Map([['f/src/a.tsx', { covered: 1, total: 2, branches: null }]]))
})

test('malformed reports fail closed', () => {
  assert.throws(() => parseReport('py', '{not json', PY), /not valid JSON/)
  assert.throws(() => parseReport('py', '[]', PY), /not a JSON object/)
  assert.throws(() => parseReport('py', '{"totals": {}}', PY), /no "files" object/)
  assert.throws(() => parseReport('vitest', '{"/repo/a.ts": {"lines": {"covered": 1, "total": 1}}}', PY), /no "total" entry/)
  assert.throws(() => parseReport('py', pyReport({}), PY), /lists no files/)
  assert.throws(() => parseReport('vitest', vitestReport({}), PY), /lists no files/)
  assert.throws(() => parseReport('py', pyReport({ 'a.py': [5, 4] }), PY), /no valid covered\/total/)
  assert.throws(() => parseReport('py', pyReport({ 'a.py': [1.5, 4] }), PY), /no valid covered\/total/)
  assert.throws(() => parseReport('py', '{"files": {"a.py": {}}}', PY), /no valid covered\/total/)
  assert.throws(() => parseReport('xml', pyReport({ 'a.py': [1, 1] }), PY), /unknown --format/)
  assert.throws(() => parseReport('py', pyReport({ 'a.py': [1, 1], './a.py': [1, 1] }), PY), /twice/)
})

test('baseline rows parse; comments and blank lines are not rows', () => {
  const rows = parseBaseline('# rule\n\na/b.py 12.50   # 1/8\nc.ts 0\n')
  assert.deepEqual(rows.map(({ path, rate }) => [path, rate]), [['a/b.py', 12.5], ['c.ts', 0]])
})

test('malformed, unsorted and duplicated baselines cannot run', () => {
  assert.throws(() => parseBaseline('a.py\n'), /line 1 is not/)
  assert.throws(() => parseBaseline('a.py abc\n'), /line 1 is not/)
  assert.throws(() => parseBaseline('a.py 101\n'), /line 1 is not/)
  assert.throws(() => parseBaseline('/abs/a.py 10\n'), /line 1 is not/)
  assert.throws(() => parseBaseline('a\\b.py 10\n'), /line 1 is not/)
  assert.throws(() => parseBaseline('b.py 10\na.py 10\n'), /out of order/)
  assert.throws(() => parseBaseline('a.py 10\na.py 20\n'), /repeats/)
})

test('(a) an unlisted file below the floor fails; one at the floor passes', () => {
  const result = evaluate(filesOf({ 'new.py': [79, 100], 'ok.py': [80, 100] }), [], 80)
  assert.deepEqual(result.belowFloor, ['new.py: 79.00% (79/100) is below the 80% floor'])
  assert.deepEqual([result.regressed, result.stale], [[], []])
})

test('(b) a listed file under its recorded rate fails, within EPSILON it passes', () => {
  assert.equal(EPSILON, 0.1)
  const rows = parseBaseline('old.py 50.00\n')
  assert.deepEqual(evaluate(filesOf({ 'old.py': [4990, 10000] }), rows, 80).regressed, [])
  assert.deepEqual(evaluate(filesOf({ 'old.py': [60, 100] }), rows, 80).regressed, [])
  assert.deepEqual(evaluate(filesOf({ 'old.py': [49, 100] }), rows, 80).regressed, ['old.py: 49.00% (49/100) fell below its recorded 50.00%'])
})

test('(c) stale rows: graduated, vanished, and nothing to measure', () => {
  const rows = parseBaseline('empty.py 10\ngone.py 10\nup.py 10\n')
  const result = evaluate(filesOf({ 'empty.py': [0, 0], 'up.py': [80, 100] }), rows, 80)
  assert.deepEqual([...result.stalePaths].sort(), ['empty.py', 'gone.py', 'up.py'])
  assert.equal(result.stale.length, 3)
  assert.deepEqual([result.belowFloor, result.regressed], [[], []])
})

test('a file with nothing to measure is never below the floor', () => {
  assert.deepEqual(evaluate(filesOf({ 'types.ts': [0, 0] }), [], 80).belowFloor, [])
})

test('shrinking deletes only the stale rows and keeps every other line verbatim', () => {
  const text = '# rule\n#   indented comment\n\na.py 10.00   # 1/10\nb.py 20   #  odd spacing kept\n'
  assert.equal(shrinkBaseline(text, new Set(['a.py'])), '# rule\n#   indented comment\n\nb.py 20   #  odd spacing kept\n')
  assert.equal(shrinkBaseline(text, new Set()), text)
})

test('a first baseline lists the files under the floor, sorted, with truncated rates and counts', () => {
  const text = initBaseline(filesOf({ 'z.py': [1, 3], 'a.py': [2, 3], 'ok.py': [9, 10], 'empty.py': [0, 0] }), 80, 'REFRESH')
  assert.match(text, /^# Per-file coverage baseline/)
  assert.match(text, /^# {3}REFRESH$/m)
  assert.deepEqual(parseBaseline(text).map(({ line }) => line), ['a.py 66.66   # 2/3', 'z.py 33.33   # 1/3'])
})

test('options: --suite supplies every value and cannot be mixed with explicit ones', () => {
  const suites = { _comment: 'x', py: { format: 'py', report: 'r.json', base: 'voc-datalake', baseline: 'b.txt', floor: 80 } }
  assert.deepEqual(parseArgs(['--suite', 'py'], suites), { suite: 'py', format: 'py', report: 'r.json', base: 'voc-datalake', baseline: 'b.txt', floor: 80 })
  assert.throws(() => parseArgs(['--suite', 'py', '--floor', '10'], suites), /drop --floor/)
  assert.throws(() => parseArgs(['--suite', 'nope'], suites), /unknown --suite/)
  assert.throws(() => parseArgs(['--suite', '_comment'], suites), /unknown --suite/)
  assert.throws(() => parseArgs(['--format', 'py', '--report', 'r', '--baseline', 'b'], {}), /--floor is required/)
  assert.throws(() => parseArgs(['--format', 'py', '--report', 'r', '--baseline', 'b', '--floor', '0'], {}), /percentage/)
  assert.throws(() => parseArgs(['--init', '--update-baseline'], {}), /exclusive/)
  assert.throws(() => parseArgs(['--prune-graduated', '--update-baseline'], {}), /exclusive/)
  assert.throws(() => parseArgs(['--prune-graduated', '--init'], {}), /exclusive/)
  assert.throws(() => parseArgs(['--accept-new'], {}), /unknown or incomplete option/)
  assert.throws(() => parseArgs(['--report'], {}), /unknown or incomplete option/)
})

/**
 * A throwaway repository with a report (coverage.py by default, from `files`; or `report(repoRoot)` in `format`);
 * returns helpers to run main() against it.
 */
function fixtureRepo(files, { format = 'py', report = () => pyReport(files) } = {}) {
  const repoRoot = mkdtempSync(join(tmpdir(), 'coverage-gate-'))
  mkdirSync(join(repoRoot, 'voc-datalake'))
  writeFileSync(join(repoRoot, 'report.json'), report(repoRoot))
  const lines = []
  const run = (...extra) => main(
    ['--format', format, '--report', 'report.json', '--base', 'voc-datalake', '--baseline', 'baseline.txt', '--floor', '80', ...extra],
    { repoRoot, log: (line) => lines.push(line), error: (line) => lines.push(line) },
  )
  const baselineFile = join(repoRoot, 'baseline.txt')
  return { repoRoot, run, lines, baselineFile, cleanup: () => rmSync(repoRoot, { recursive: true, force: true }) }
}

test('end to end: --init once, the check passes, a second --init refuses', () => {
  const repo = fixtureRepo({ 'lambda/low.py': [1, 4], 'lambda/high.py': [9, 10] })
  try {
    assert.equal(repo.run('--init'), 0)
    assert.match(readFileSync(repo.baselineFile, 'utf8'), /^voc-datalake\/lambda\/low\.py 25\.00 {3}# 1\/4$/m)
    assert.equal(repo.run(), 0)
    assert.equal(repo.run('--init'), 2)
    assert.match(repo.lines.at(-1), /--init refuses/)
  } finally {
    repo.cleanup()
  }
})

/** Rows of a baseline with one regressed, one vanished and one graduated file (MIXED_REPORT below). */
const DOWN_ROW = 'voc-datalake/lambda/down.py 50.00   # 5/10'
const GONE_ROW = 'voc-datalake/lambda/gone.py 10.00   # 1/10'
const UP_ROW = 'voc-datalake/lambda/up.py 10.00   # 1/10'
const MIXED_REPORT = { 'lambda/up.py': [9, 10], 'lambda/down.py': [1, 10], 'lambda/new.py': [1, 10] }

/** The two findings MIXED_REPORT always leaves: a new file under the floor and a regressed baselined one. */
function assertMixedFindings(lines) {
  assert.ok(lines.some((line) => line.includes('new.py: 10.00% (1/10) is below the 80% floor')))
  assert.ok(lines.some((line) => line.includes('down.py: 10.00% (1/10) fell below its recorded 50.00%')))
}

test('end to end: --update-baseline only deletes, and a remaining regression still fails', () => {
  const repo = fixtureRepo(MIXED_REPORT)
  try {
    writeFileSync(repo.baselineFile, baseline(DOWN_ROW, GONE_ROW, UP_ROW))
    assert.equal(repo.run(), 1)
    assert.equal(repo.run('--update-baseline'), 1)
    assert.equal(readFileSync(repo.baselineFile, 'utf8'), baseline(DOWN_ROW))
    assertMixedFindings(repo.lines)
  } finally {
    repo.cleanup()
  }
})

test('end to end: --prune-graduated deletes only rows that reach the floor, names them and then passes', () => {
  const repo = fixtureRepo({ 'lambda/up.py': [9, 10], 'lambda/low.py': [3, 10] })
  try {
    const before = baseline('voc-datalake/lambda/low.py 30.00   # 3/10', 'voc-datalake/lambda/up.py 10.00   # 1/10')
    writeFileSync(repo.baselineFile, before)
    assert.equal(repo.run('--prune-graduated'), 0)
    assert.equal(readFileSync(repo.baselineFile, 'utf8'), baseline('voc-datalake/lambda/low.py 30.00   # 3/10'))
    assert.ok(repo.lines.some((line) => /removed 1 graduated row\(s\).*commit this change/.test(line)))
    assert.ok(repo.lines.includes('  voc-datalake/lambda/up.py'))
  } finally {
    repo.cleanup()
  }
})

test('end to end: --prune-graduated keeps every other stale row and finding failing', () => {
  const repo = fixtureRepo(MIXED_REPORT)
  try {
    writeFileSync(repo.baselineFile, baseline(DOWN_ROW, GONE_ROW, UP_ROW))
    assert.equal(repo.run('--prune-graduated'), 1)
    assert.equal(readFileSync(repo.baselineFile, 'utf8'), baseline(DOWN_ROW, GONE_ROW))
    assert.ok(repo.lines.some((line) => line.includes('gone.py: not in the report')))
    assertMixedFindings(repo.lines)
  } finally {
    repo.cleanup()
  }
})

test('end to end: --prune-graduated writes nothing when no row graduated', () => {
  const repo = fixtureRepo({ 'lambda/low.py': [3, 10] })
  try {
    const before = baseline('voc-datalake/lambda/low.py 30.00   # 3/10')
    writeFileSync(repo.baselineFile, before)
    assert.equal(repo.run('--prune-graduated'), 0)
    assert.equal(readFileSync(repo.baselineFile, 'utf8'), before)
    assert.ok(!repo.lines.some((line) => line.includes('graduated row')))
  } finally {
    repo.cleanup()
  }
})

test('end to end: a missing report or baseline cannot run, and --init writes nothing on a bad report', () => {
  const repo = fixtureRepo({ 'lambda/a.py': [1, 1] })
  try {
    assert.equal(repo.run(), 2)
    assert.match(repo.lines.at(-1), /cannot read the baseline/)
    writeFileSync(join(repo.repoRoot, 'report.json'), '{}')
    assert.equal(repo.run('--init'), 2)
    assert.equal(existsSync(repo.baselineFile), false)
    rmSync(join(repo.repoRoot, 'report.json'))
    assert.equal(repo.run('--init'), 2)
    assert.match(repo.lines.at(-1), /cannot read the report/)
  } finally {
    repo.cleanup()
  }
})

test('the shipped suite configuration is complete and every floor is a percentage', () => {
  const suites = JSON.parse(readFileSync(new URL('./suites.json', import.meta.url), 'utf8'))
  for (const name of ['python', 'frontend', 'stream']) {
    const options = parseArgs(['--suite', name], suites)
    assert.ok(options.floor > 0 && options.floor <= 100, name)
    assert.equal(options.baseline, `scripts/coverage/baselines/${name}.txt`)
  }
})

// Branch coverage: reported beside the gate, never judged (docs/coverage-gate.md → Branch coverage).

/**
 * One file of coverage.py 7.18's `coverage json`, run with `branch = True`: [lines covered, statements, branches
 * covered, branches]. `percent_covered` (statements and branches combined) is a figure the gate must not read: 0 here.
 */
const pyBranchEntry = ([covered, total, branchesCovered, branches]) => ({
  executed_lines: [],
  summary: {
    covered_lines: covered, num_statements: total, percent_covered: 0, percent_covered_display: '0',
    missing_lines: total - covered, excluded_lines: 0,
    num_branches: branches, num_partial_branches: 0, covered_branches: branchesCovered,
    missing_branches: branches - branchesCovered, percent_branches_covered: 0, percent_branches_covered_display: '0',
  },
  missing_lines: [], excluded_lines: [], executed_branches: [], missing_branches: [],
})
const pyBranchReport = (files) => JSON.stringify({
  meta: { format: 3, version: '7.18.0', timestamp: '2026-12-26T00:00:00', branch_coverage: true, show_contexts: false },
  files: Object.fromEntries(Object.entries(files).map(([path, counts]) => [path, pyBranchEntry(counts)])),
  totals: {},
})
const metric = (covered, total) => ({ total, covered, skipped: 0, pct: total === 0 ? 100 : rateOf(covered, total) })
/** One file of vitest's v8 json-summary: [lines covered, lines, branches covered, branches]; no branch pair, no `branches`. */
const vitestBranchEntry = ([covered, total, ...branches]) => ({
  lines: metric(covered, total), statements: metric(covered, total), functions: metric(1, 1),
  ...(branches.length === 2 ? { branches: metric(branches[0], branches[1]) } : {}),
})
/** A json-summary keyed by absolute paths, as vitest writes it. */
const vitestBranchReport = (repoRoot, files) => JSON.stringify({
  total: vitestBranchEntry([1, 1, 1, 1]),
  ...Object.fromEntries(Object.entries(files).map(([path, counts]) => [join(repoRoot, path), vitestBranchEntry(counts)])),
})
const NOTE = 'report only, never fails; docs/coverage-gate.md → Branch coverage'

test('branch counts: coverage.py summary and vitest `branches`; none, or none valid, is null and never an error', () => {
  assert.deepEqual(branchCountsOf('py', pyBranchEntry([9, 10, 6, 8])), { covered: 6, total: 8 })
  assert.deepEqual(branchCountsOf('vitest', vitestBranchEntry([9, 10, 1, 4])), { covered: 1, total: 4 })
  assert.deepEqual(branchCountsOf('vitest', vitestBranchEntry([9, 10, 0, 0])), { covered: 0, total: 0 })
  assert.equal(branchCountsOf('py', { summary: { covered_lines: 1, num_statements: 1 } }), null)
  assert.equal(branchCountsOf('vitest', vitestBranchEntry([1, 1])), null)
  assert.equal(branchCountsOf('py', { summary: { covered_branches: 5, num_branches: 4 } }), null)
  assert.equal(branchCountsOf('vitest', { branches: { covered: 1.5, total: 4 } }), null)
  assert.equal(branchCountsOf('vitest', { branches: { covered: -1, total: 4 } }), null)
  assert.equal(branchCountsOf('py', undefined), null)
})

test('a report with branch data keeps the counts the gate judges (statements, never the combined percent)', () => {
  const files = parseReport('py', pyBranchReport({ 'lambda/a.py': [9, 10, 1, 8] }), PY)
  assert.deepEqual(files, new Map([['voc-datalake/lambda/a.py', { covered: 9, total: 10, branches: { covered: 1, total: 8 } }]]))
  assert.deepEqual(evaluate(files, [], 80).belowFloor, [])
})

test('a malformed branch figure fails nothing: the file has no branch data', () => {
  const text = JSON.stringify({ total: {}, '/repo/f/a.ts': { lines: metric(1, 1), branches: { covered: 'x' } } })
  assert.deepEqual(parseReport('vitest', text, { repoRoot: REPO, base: 'f' }), new Map([['f/a.ts', { covered: 1, total: 1, branches: null }]]))
})

test('the branch report: a row per measured file by path, the files under the mark worst first, ties by path', () => {
  const file = (branches) => ({ covered: 1, total: 1, branches })
  const files = new Map([
    ['b.py', file({ covered: 3, total: 5 })],
    ['a.py', file({ covered: 6, total: 10 })],
    ['c.py', file({ covered: 1, total: 8 })],
    ['d.py', file({ covered: 8, total: 10 })],
    ['e.py', file({ covered: 0, total: 0 })],
    ['f.py', file(null)],
    ['empty.py', { covered: 0, total: 0, branches: null }],
  ])
  const report = branchReport(files, 80)
  assert.deepEqual(report.rows.map(({ path, rate }) => [path, rate]), [['a.py', 60], ['b.py', 60], ['c.py', 12.5], ['d.py', 80], ['e.py', null], ['f.py', null]])
  assert.deepEqual(report.under.map(({ path }) => path), ['c.py', 'a.py', 'b.py'])
  assert.deepEqual(report.missing, ['f.py'])
  assert.equal(report.withBranches, 4)
})

const PY_BRANCH_FILES = {
  'lambda/shared/low.py': [9, 10, 1, 8],
  'lambda/shared/mid.py': [10, 10, 6, 10],
  'lambda/shared/full.py': [10, 10, 4, 4],
  'lambda/shared/flat.py': [5, 5, 0, 0],
  'lambda/shared/__init__.py': [0, 0, 0, 0],
  'plugins/p/tie.py': [10, 10, 3, 5],
}

/** The lines a run of `repo` against the default baseline prints, the run passing; the fixture cleaned up after. */
function passingRunLines(repo) {
  try {
    writeFileSync(repo.baselineFile, baseline())
    assert.equal(repo.run(), 0)
    return repo.lines
  } finally {
    repo.cleanup()
  }
}

test('end to end (coverage.py): the per-file table, the files under the floor worst first, and the check passes', () => {
  const repo = fixtureRepo({}, { report: () => pyBranchReport(PY_BRANCH_FILES) })
  assert.deepEqual(passingRunLines(repo), [
    `branch coverage baseline.txt, per file (${NOTE}):`,
    '  voc-datalake/lambda/shared/flat.py no branches',
    '  voc-datalake/lambda/shared/full.py 100.00% (4/4)',
    '  voc-datalake/lambda/shared/low.py 12.50% (1/8)',
    '  voc-datalake/lambda/shared/mid.py 60.00% (6/10)',
    '  voc-datalake/plugins/p/tie.py 60.00% (3/5)',
    `branch coverage baseline.txt: 3 of 4 file(s) with branches under 80%, worst first; 0 without branch data (${NOTE}):`,
    '  voc-datalake/lambda/shared/low.py 12.50% (1/8)',
    '  voc-datalake/lambda/shared/mid.py 60.00% (6/10)',
    '  voc-datalake/plugins/p/tie.py 60.00% (3/5)',
    'coverage baseline.txt: 5 file(s) measured, floor 80%, 0 baselined, OK',
  ])
})

test('end to end (vitest json-summary): a file without branch data is named, and the check passes', () => {
  const files = {
    'voc-datalake/frontend/src/a.tsx': [10, 10, 1, 4],
    'voc-datalake/frontend/src/b.ts': [10, 10, 0, 0],
    'voc-datalake/frontend/src/c.ts': [9, 10],
  }
  const repo = fixtureRepo({}, { format: 'vitest', report: (repoRoot) => vitestBranchReport(repoRoot, files) })
  assert.deepEqual(passingRunLines(repo), [
    `branch coverage baseline.txt, per file (${NOTE}):`,
    '  voc-datalake/frontend/src/a.tsx 25.00% (1/4)',
    '  voc-datalake/frontend/src/b.ts no branches',
    '  voc-datalake/frontend/src/c.ts no branch data',
    `branch coverage baseline.txt: 1 of 1 file(s) with branches under 80%, worst first; 1 without branch data (${NOTE}):`,
    '  voc-datalake/frontend/src/a.tsx 25.00% (1/4)',
    'coverage baseline.txt: 3 file(s) measured, floor 80%, 0 baselined, OK',
  ])
})

test('end to end: a report without branch data says so in one line, and the verdict is the line gate\'s', () => {
  const repo = fixtureRepo({ 'lambda/a.py': [9, 10], 'lambda/b.py': [1, 10] })
  try {
    writeFileSync(repo.baselineFile, baseline())
    assert.equal(repo.run(), 1)
    assert.equal(repo.lines[0], `branch coverage baseline.txt: the report holds no branch data (${NOTE})`)
    assert.ok(!repo.lines.some((line) => line.includes(', per file (')))
    assert.match(repo.lines.at(-1), /, 1 finding\(s\)$/)
  } finally {
    repo.cleanup()
  }
})

test('end to end: branch figures neither fail nor rescue a file, and the gate findings stay at the end of the log', () => {
  const repo = fixtureRepo({}, { report: () => pyBranchReport({ 'lambda/hit.py': [10, 10, 0, 6], 'lambda/untested.py': [1, 10, 2, 2] }) })
  try {
    writeFileSync(repo.baselineFile, baseline())
    assert.equal(repo.run(), 1)
    assert.ok(repo.lines.includes('  voc-datalake/lambda/hit.py 0.00% (0/6)'))
    assert.deepEqual(repo.lines.slice(-3), [
      'files below the 80% floor and not in baseline.txt (add tests) (1):',
      '  voc-datalake/lambda/untested.py: 10.00% (1/10) is below the 80% floor',
      'coverage baseline.txt: 2 file(s) measured, floor 80%, 0 baselined, 1 finding(s)',
    ])
  } finally {
    repo.cleanup()
  }
})

test('end to end: the branch report writes nothing (no branch baseline), in every mode that checks', () => {
  const repo = fixtureRepo({}, { report: () => pyBranchReport(PY_BRANCH_FILES) })
  try {
    writeFileSync(repo.baselineFile, baseline())
    const listing = () => [readdirSync(repo.repoRoot).sort(), readdirSync(join(repo.repoRoot, 'voc-datalake'))]
    const before = listing()
    for (const mode of [[], ['--update-baseline'], ['--prune-graduated']]) {
      assert.equal(repo.run(...mode), 0, mode.join(' '))
      assert.deepEqual(listing(), before)
      assert.equal(readFileSync(repo.baselineFile, 'utf8'), baseline())
    }
  } finally {
    repo.cleanup()
  }
})

test('the shipped coverage.py configuration records branch data, so the Python report carries it', () => {
  const rc = readFileSync(new URL('./python.coveragerc', import.meta.url), 'utf8')
  const run = rc.split(/^\[report\]$/m)[0]
  assert.match(run, /^\[run\]$/m)
  assert.match(run, /^branch = True$/m)
})
