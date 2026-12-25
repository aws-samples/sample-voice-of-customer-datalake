import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { newestRelease, packageVersions, releaseOrderProblems, semverParts, versionProblems } from './check-version.mjs'

const CHANGELOG = `# Changelog

## [Unreleased]

## [2.09.00] - 2026-10-05

### Added

## [2.08.00] - 2026-10-05

## [0.3.0] - 2026-09-10
`
const pkg = (version, path = 'package.json') => ({ path, version })

test('reads the first dated release under Unreleased, with two-digit minor and patch', () => {
  assert.deepEqual(newestRelease(CHANGELOG), [2, 9, 0])
})

test('no problems when every package carries the release in strict SemVer', () => {
  assert.deepEqual(versionProblems(CHANGELOG, [pkg('2.9.0'), pkg('2.9.0', 'voc-datalake/package.json')]), [])
})

test('names the package that was not bumped and the expected value', () => {
  assert.deepEqual(versionProblems(CHANGELOG, [pkg('2.9.0'), pkg('2.8.0', 'voc-datalake/frontend/package.json')]), [
    'voc-datalake/frontend/package.json is 2.8.0, but CHANGELOG.md\'s newest release is 2.09.00 (expected "2.9.0")',
  ])
})

test('a package ahead of the changelog is a problem too (entry missing)', () => {
  assert.equal(versionProblems(CHANGELOG, [pkg('2.10.0')]).length, 1)
})

test('refuses a changelog whose newest heading is undated or not zero-padded', () => {
  assert.throws(() => newestRelease('## [Unreleased]\n\n## [2.9.0] - 2026-10-05\n'), /no release heading/)
  assert.throws(() => newestRelease('## [Unreleased]\n\n## [2.09.00]\n'), /no release heading/)
})

test('refuses a package.json version that is not strict SemVer', () => {
  assert.throws(() => semverParts('2.09.00x', 'package.json'), /not MAJOR\.MINOR\.PATCH/)
  assert.throws(() => semverParts(undefined, 'package.json'), /not MAJOR\.MINOR\.PATCH/)
})

test("refuses a package.json version written with the CHANGELOG's padding: npm rejects a leading zero", () => {
  for (const version of ['7.213.01', '7.212.00', '7.09.0', '07.1.0']) {
    assert.throws(() => semverParts(version, 'package.json'), /leading zero/, version)
  }
  for (const [version, parts] of [['7.213.0', [7, 213, 0]], ['0.10.0', [0, 10, 0]], ['0.1.0', [0, 1, 0]],
    ['10.0.0', [10, 0, 0]], ['1.0.10', [1, 0, 10]], ['7.100.0', [7, 100, 0]]]) {
    assert.deepEqual(semverParts(version, 'package.json'), parts, version)
  }
})

const withNewest = (newest, older) => `# Changelog\n\n## [Unreleased]\n\n## [${newest}] - 2026-10-08\n\n${older
  .map((v) => `## [${v}] - 2026-10-01\n`)
  .join('\n')}`

test('a newest release above every older section is in order', () => {
  assert.deepEqual(releaseOrderProblems(CHANGELOG), [])
})

test('historical out-of-order sections BELOW the newest stay valid', () => {
  // 3.00.03 was cut after 3.01.00 — released sections are never renumbered.
  assert.deepEqual(releaseOrderProblems(withNewest('3.02.00', ['3.00.03', '3.01.00', '3.00.02'])), [])
})

test('a newest release numbered below an older section fails, naming both', () => {
  assert.deepEqual(releaseOrderProblems(withNewest('3.05.06', ['3.08.04', '3.05.05'])), [
    "CHANGELOG.md's newest release 3.05.06 is not above 3.08.04, which is already in the file: " +
      'number the new release from the highest version (3.08.04), never below it',
  ])
})

test('a newest release equal to an older section fails too', () => {
  assert.equal(releaseOrderProblems(withNewest('3.08.04', ['3.08.04'])).length, 1)
})

test('the comparison is numeric, not textual, and reads old unpadded headings', () => {
  assert.deepEqual(releaseOrderProblems(withNewest('2.10.00', ['2.09.00', '0.3.0'])), [])
  assert.equal(releaseOrderProblems(withNewest('0.10.00', ['0.11.0'])).length, 1)
})

test('only the newest heading is exempt from the comparison, not every heading with its version', () => {
  // A malformed heading above the newest well-formed one is still an "other" section.
  const changelog = '## [Unreleased]\n\n## [9.0.0] - 2026-10-09\n\n## [3.08.05] - 2026-10-08\n'
  assert.equal(releaseOrderProblems(changelog).length, 1)
})

test('a three-digit minor is a release: 7.100.00 is newer than 7.99.00 and matches the SemVer 7.100.0', () => {
  const changelog = '## [Unreleased]\n\n## [7.100.00] - 2026-11-27\n\n## [7.99.00] - 2026-11-27\n'
  assert.deepEqual(newestRelease(changelog), [7, 100, 0])
  assert.deepEqual(versionProblems(changelog, [pkg('7.100.0')]), [])
  assert.equal(versionProblems(changelog, [pkg('7.99.0')]).length, 1)
  assert.deepEqual(releaseOrderProblems(changelog), [])
  // And numbered below an existing 7.100.00, 7.99.01 is refused (the comparison is numeric).
  assert.equal(releaseOrderProblems('## [Unreleased]\n\n## [7.99.01] - 2026-11-28\n\n## [7.100.00] - 2026-11-27\n')
    .length, 1)
})

test('a two-digit release still reads and prints as before (2.09.00 is 2.9.0)', () => {
  assert.deepEqual(newestRelease(CHANGELOG), [2, 9, 0])
  assert.deepEqual(versionProblems(CHANGELOG, [pkg('2.8.0')]), [
    'package.json is 2.8.0, but CHANGELOG.md\'s newest release is 2.09.00 (expected "2.9.0")',
  ])
  assert.match(versionProblems('## [Unreleased]\n\n## [7.100.00] - 2026-11-27\n', [pkg('7.99.0')])[0], /7\.100\.00/)
})

test("the repository's own CHANGELOG.md is in order", () => {
  const changelog = readFileSync(new URL('../CHANGELOG.md', import.meta.url), 'utf8')
  assert.deepEqual(releaseOrderProblems(changelog), [])
})

/** A tree with the three packages, each with a package.json and a package-lock.json at the given versions. */
function tree(versions) {
  const root = mkdtempSync(join(tmpdir(), 'check-version-'))
  for (const [folder, { pkg: version, lock, lockRoot }] of Object.entries(versions)) {
    mkdirSync(join(root, folder), { recursive: true })
    writeFileSync(join(root, folder, 'package.json'), JSON.stringify({ name: 'x', version }))
    const packages = lockRoot === undefined ? {} : { '': { name: 'x', version: lockRoot } }
    writeFileSync(join(root, folder, 'package-lock.json'), JSON.stringify({ name: 'x', version: lock, packages }))
  }
  return root
}
const same = (version) => ({ pkg: version, lock: version, lockRoot: version })

test('reads every package.json and both versions of its package-lock.json', () => {
  const root = tree({ '.': same('2.9.0'), 'voc-datalake': same('2.9.0'), 'voc-datalake/frontend': same('2.9.0') })
  try {
    assert.deepEqual(packageVersions(root).map(({ path }) => path), [
      'package.json', 'package-lock.json (version)', 'package-lock.json (packages[""].version)',
      'voc-datalake/package.json', 'voc-datalake/package-lock.json (version)',
      'voc-datalake/package-lock.json (packages[""].version)',
      'voc-datalake/frontend/package.json', 'voc-datalake/frontend/package-lock.json (version)',
      'voc-datalake/frontend/package-lock.json (packages[""].version)'])
    assert.deepEqual(versionProblems(CHANGELOG, packageVersions(root)), [])
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test('names a lock whose version or root package lags the release', () => {
  const root = tree({ '.': same('2.9.0'), 'voc-datalake': { pkg: '2.9.0', lock: '2.8.0', lockRoot: '2.9.0' },
    'voc-datalake/frontend': { pkg: '2.9.0', lock: '2.9.0', lockRoot: '2.8.0' } })
  try {
    assert.deepEqual(versionProblems(CHANGELOG, packageVersions(root)), [
      'voc-datalake/package-lock.json (version) is 2.8.0, but CHANGELOG.md\'s newest release is 2.09.00 (expected "2.9.0")',
      'voc-datalake/frontend/package-lock.json (packages[""].version) is 2.8.0, but CHANGELOG.md\'s newest release is ' +
        '2.09.00 (expected "2.9.0")'])
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test("refuses a lock version with the CHANGELOG's padding, or a lock with no root package", () => {
  const padded = tree({ '.': { pkg: '2.9.0', lock: '2.09.00', lockRoot: '2.9.0' }, 'voc-datalake': same('2.9.0'),
    'voc-datalake/frontend': same('2.9.0') })
  const rootless = tree({ '.': same('2.9.0'), 'voc-datalake': { pkg: '2.9.0', lock: '2.9.0' },
    'voc-datalake/frontend': same('2.9.0') })
  try {
    assert.throws(() => versionProblems(CHANGELOG, packageVersions(padded)), /package-lock\.json \(version\): .*leading zero/)
    assert.throws(() => versionProblems(CHANGELOG, packageVersions(rootless)),
      /voc-datalake\/package-lock\.json \(packages\[""\]\.version\): version undefined is not MAJOR\.MINOR\.PATCH/)
  } finally {
    rmSync(padded, { recursive: true, force: true })
    rmSync(rootless, { recursive: true, force: true })
  }
})

test("the repository's own packages and locks carry its newest release", () => {
  const root = fileURLToPath(new URL('..', import.meta.url))
  const changelog = readFileSync(join(root, 'CHANGELOG.md'), 'utf8')
  assert.deepEqual(versionProblems(changelog, packageVersions(root)), [])
})
