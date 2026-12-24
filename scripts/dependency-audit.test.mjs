import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import {
  IGNORE_FILE,
  NPM_DIRS,
  PIP_TARGETS,
  classify,
  matchIgnore,
  npmFindingGates,
  parseNpmAudit,
  parsePipAudit,
  validateIgnores,
} from './dependency-audit.mjs'

const NPM_REPORT = {
  auditReportVersion: 2,
  vulnerabilities: {
    'left-pad': {
      name: 'left-pad',
      severity: 'high',
      via: [{ source: 1001, name: 'left-pad', title: 'Prototype pollution', url: 'https://github.com/advisories/GHSA-j8r2-6x86-q33q', severity: 'high' }],
    },
    'uses-left-pad': { name: 'uses-left-pad', severity: 'high', via: ['left-pad'] },
    'old-thing': {
      name: 'old-thing',
      severity: 'low',
      via: [
        { source: 1002, name: 'old-thing', title: 'ReDoS', url: 'https://example.invalid/advisory/1002', severity: 'low' },
        { source: 1002, name: 'old-thing', title: 'ReDoS', url: 'https://example.invalid/advisory/1002', severity: 'low' },
      ],
    },
  },
}

test('npm: reads advisories from object via entries only, deduplicated, GHSA id from the url', () => {
  const found = parseNpmAudit(NPM_REPORT)
  assert.deepEqual(found.map((f) => [f.id, f.package, f.severity]), [
    ['GHSA-j8r2-6x86-q33q', 'left-pad', 'high'],
    ['npm-1002', 'old-thing', 'low'],
  ])
})

test('npm: an error report or an unknown report shape is a failure, never an empty result', () => {
  assert.throws(() => parseNpmAudit({ error: { code: 'ENOLOCK' } }), /npm audit failed/)
  assert.throws(() => parseNpmAudit({ auditReportVersion: 1, advisories: {} }), /does not understand/)
  assert.throws(() => parseNpmAudit(null), /npm audit failed/)
})

test('npm gate: production fails at high, development only at critical', () => {
  assert.equal(npmFindingGates({ scope: 'production', severity: 'high' }), true)
  assert.equal(npmFindingGates({ scope: 'production', severity: 'moderate' }), false)
  assert.equal(npmFindingGates({ scope: 'development', severity: 'high' }), false)
  assert.equal(npmFindingGates({ scope: 'development', severity: 'critical' }), true)
  assert.equal(npmFindingGates({ scope: 'production', severity: 'unheard-of' }), true, 'an unknown severity fails closed')
})

test('pip: one finding per advisory and package, aliases kept', () => {
  const found = parsePipAudit({
    dependencies: [
      { name: 'requests', version: '2.20.0', vulns: [
        { id: 'PYSEC-2023-74', fix_versions: ['2.31.0'], aliases: ['CVE-2023-32681', 'GHSA-j8r2-6x86-q33q'] },
        { id: 'PYSEC-2023-74', fix_versions: ['2.31.0'], aliases: ['CVE-2023-32681', 'GHSA-j8r2-6x86-q33q'] },
      ] },
      { name: 'six', version: '1.17.0', vulns: [] },
    ],
  })
  assert.equal(found.length, 1)
  assert.deepEqual(found[0].aliases, ['CVE-2023-32681', 'GHSA-j8r2-6x86-q33q'])
  assert.throws(() => parsePipAudit({}), /does not understand/)
})

const entry = (over = {}) => ({ id: 'GHSA-j8r2-6x86-q33q', package: 'left-pad', reason: 'Only reached by the build script, never at runtime.', expires: '2026-11-30', ...over })

test('ignores: a complete entry inside the window is accepted', () => {
  assert.deepEqual(validateIgnores({ ignores: [entry()] }, '2026-10-30'), { ignores: [entry()], problems: [] })
})

test('ignores: expired, too far ahead, malformed and reasonless entries are problems and ignore nothing', () => {
  const { ignores, problems } = validateIgnores({
    ignores: [entry({ expires: '2026-10-29' }), entry({ expires: '2027-06-01' }), entry({ id: 'SNYK-1' }), entry({ reason: 'ok' }), entry({ expires: 'soon' }), 'x'],
  }, '2026-10-30')
  assert.deepEqual(ignores, [])
  assert.equal(problems.length, 6)
  assert.match(problems[0], /expired on 2026-10-29/)
  assert.match(problems[1], /more than 90 days/)
  assert.match(problems[2], /GHSA, PYSEC or CVE/)
  assert.match(problems[3], /reason/)
  assert.match(problems[4], /YYYY-MM-DD/)
  assert.match(problems[5], /not an object/)
})

test('ignores: an entry expiring today still holds', () => {
  assert.deepEqual(validateIgnores({ ignores: [entry({ expires: '2026-10-30' })] }, '2026-10-30').problems, [])
})

test('ignores: the file must hold an "ignores" list', () => {
  assert.match(validateIgnores({}, '2026-10-30').problems[0], /"ignores" list/)
})

test('matching: same package (pip name normalisation) and the id or one of its aliases', () => {
  const pip = { id: 'PYSEC-2023-74', aliases: ['GHSA-j8r2-6x86-q33q'], package: 'Left_Pad' }
  assert.deepEqual(matchIgnore(pip, [entry()]), entry())
  assert.equal(matchIgnore({ ...pip, package: 'other' }, [entry()]), undefined)
  assert.equal(matchIgnore({ ...pip, aliases: [] }, [entry()]), undefined)
})

test('classify: ignored findings are set aside, the rest split on the gate, used ignores recorded', () => {
  const used = new Set()
  const ignore = entry()
  const result = classify([
    { id: 'GHSA-j8r2-6x86-q33q', aliases: [], package: 'left-pad', gates: true },
    { id: 'GHSA-9wx4-h78v-vm56', aliases: [], package: 'requests', gates: true },
    { id: 'GHSA-gc5v-m9x4-r6x2', aliases: [], package: 'vite', gates: false },
  ], [ignore], used)
  assert.deepEqual([result.failing.length, result.reported.length, result.ignored.length], [1, 1, 1])
  assert.equal(result.ignored[0].until, '2026-11-30')
  assert.equal(used.has(ignore), true)
})

test('the committed ignore file parses, the e2e lockfile is audited and the dev requirements are the one report-only pip target', () => {
  const file = JSON.parse(readFileSync(new URL(`../${IGNORE_FILE}`, import.meta.url), 'utf8'))
  assert.equal(Array.isArray(file.ignores), true)
  assert.equal(NPM_DIRS.includes('voc-datalake/frontend/e2e'), true)
  assert.deepEqual(PIP_TARGETS.filter((t) => !t.gating).map((t) => t.file), ['voc-datalake/requirements-dev.txt'])
})

/** Every Lambda layer's requirements.txt, as a repository path. */
function layerRequirementFiles() {
  const layers = new URL('../voc-datalake/lambda/layers/', import.meta.url)
  return readdirSync(layers, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && existsSync(new URL(`${entry.name}/requirements.txt`, layers)))
    .map((entry) => `voc-datalake/lambda/layers/${entry.name}/requirements.txt`)
}

test('every Lambda layer\'s requirements.txt is a gating pip target, and checked for freshness', async () => {
  const { PIP_FILES } = await import('./dependency-freshness.mjs')
  const files = layerRequirementFiles()
  assert.equal(files.includes('voc-datalake/lambda/layers/bedrock-sdk-deps/requirements.txt'), true)
  for (const file of files) {
    assert.equal(PIP_TARGETS.some((t) => t.file === file && t.gating), true, file)
    assert.equal(PIP_FILES.includes(file), true, file)
  }
})

// scripts/audit/py_layers.py judges every layer's pins against the gates' venv, so CI's venv must install every
// layer's requirements.txt; one left out resolves its pins to whatever pip picks that day (8.00.00: python-dateutil 4.0.0
// for bedrock-sdk-deps' 2.9.0.post0).
test('the quality gates\' venv installs every Lambda layer\'s requirements.txt', () => {
  const workflow = readFileSync(new URL('../.github/workflows/quality-gates.yml', import.meta.url), 'utf8')
  const installed = new Set([...workflow.matchAll(/-r (lambda\/layers\/[^/\s]+\/requirements\.txt)/g)]
    .map((m) => `voc-datalake/${m[1]}`))
  const files = layerRequirementFiles()
  assert.equal(files.length > 0, true)
  for (const file of files) assert.equal(installed.has(file), true, file)
})

test('the code knowledge base pins are audited, hashed, for each interpreter the images install them for', () => {
  const kb = PIP_TARGETS.filter((t) => t.file === 'voc-datalake/templates/orchestration/images/common/kb/requirements.txt')
  assert.deepEqual(kb.map((t) => t.resolveArgs[t.resolveArgs.indexOf('--python-version') + 1]), ['3.11', '3.12'])
  for (const target of kb) {
    assert.equal(target.gating, true)
    assert.equal(target.resolveArgs.includes('--require-hashes'), true)
    assert.equal(target.resolveArgs.includes('--only-binary=:all:'), true)
  }
})

test('the engineering checkout cache pins are a gating, hashed pip target for the Lambda target', () => {
  const cache = PIP_TARGETS.filter((t) => t.file === 'voc-datalake/engineering-cache/requirements.txt')
  assert.equal(cache.length, 1)
  assert.equal(cache[0].gating, true)
  assert.equal(cache[0].resolveArgs.includes('--require-hashes'), true)
  assert.equal(cache[0].resolveArgs[cache[0].resolveArgs.indexOf('--python-version') + 1], '3.15')
})

test('a pull request that changes any audited requirements file runs the audit (the workflow path filter)', () => {
  const workflow = readFileSync(new URL('../.github/workflows/dependency-audit.yml', import.meta.url), 'utf8')
  const paths = [...workflow.matchAll(/^\s+- '([^']+)'$/gm)].map((m) => m[1])
  // A GitHub paths glob as a RegExp: `**/` = any directories (or none), `*` = within one segment, all else literal.
  const globToRegExp = (pattern) => new RegExp(`^${pattern.split(/(\*\*\/|\*)/).map((part) => {
    if (part === '**/') return '(?:.*/)?'
    if (part === '*') return '[^/]*'
    return part.replace(/[\\^$.|?+()[\]{}]/g, '\\$&')
  }).join('')}$`)
  const matches = (pattern, file) => globToRegExp(pattern).test(file)
  assert.equal(matches('**/package.json', 'a/b/package.json'), true)
  assert.equal(matches('**/package.json', 'package.json'), true)
  assert.equal(matches('lambda/layers/*/requirements.txt', 'lambda/layers/a/b/requirements.txt'), false)
  assert.equal(matches('a.txt', 'abtxt'), false)
  for (const { file } of PIP_TARGETS) {
    assert.equal(paths.some((pattern) => matches(pattern, file)), true, file)
  }
})
