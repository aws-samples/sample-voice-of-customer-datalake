#!/usr/bin/env node
/**
 * The newest release in CHANGELOG.md must be the version every platform package.json carries, and its
 * package-lock.json too (the lock's own `version` and its root package's `packages[""].version`), and must be
 * numbered above every other release section in the file.
 *
 * CHANGELOG.md writes releases as `## [MAJOR.MINOR.PATCH] - YYYY-MM-DD` with minor and patch
 * parts of at least two digits (`2.09.00`, `7.100.00`); npm needs strict SemVer, so package.json carries `2.9.0`. This compares
 * them numerically, and also checks the release heading is well formed and dated, so a change that
 * lands without bumping both (or bumps only one) fails `scripts/validate.sh`.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const FOLDERS = ['', 'voc-datalake/', 'voc-datalake/frontend/']
// At least two digits in the minor and patch parts: 2.09.00, and 7.100.00 after 7.99.00.
const RELEASE = /^## \[(\d+)\.(\d{2,})\.(\d{2,})\] - (\d{4}-\d{2}-\d{2})$/m
const SEMVER = /^(\d+)\.(\d+)\.(\d+)$/
// SemVer's numeric parts carry no leading zero, and npm refuses one (`7.213.01`, the CHANGELOG's form).
const LEADING_ZERO = /(^|\.)0\d/

/** `[major, minor, patch]` of the newest release heading (the first one after `[Unreleased]`). */
export function newestRelease(changelog) {
  const match = RELEASE.exec(changelog)
  if (match === null) {
    throw new Error('CHANGELOG.md has no release heading of the form "## [2.09.00] - 2026-10-05"')
  }
  return [Number(match[1]), Number(match[2]), Number(match[3])]
}

/** `[major, minor, patch]` of a strict SemVer string. */
export function semverParts(version, where) {
  const match = SEMVER.exec(typeof version === 'string' ? version : '')
  if (match === null) throw new Error(`${where}: version ${JSON.stringify(version)} is not MAJOR.MINOR.PATCH`)
  if (LEADING_ZERO.test(version)) {
    throw new Error(`${where}: version ${JSON.stringify(version)} has a leading zero, which npm refuses: write ` +
      `${JSON.stringify(match.slice(1).map(Number).join('.'))} (CHANGELOG.md keeps the padded form)`)
  }
  return [Number(match[1]), Number(match[2]), Number(match[3])]
}

/** A release as CHANGELOG.md writes it: `2.09.00`. */
const padded = ([major, minor, patch]) => `${major}.${String(minor).padStart(2, '0')}.${String(patch).padStart(2, '0')}`

/** Problems found; empty when every package matches the newest release. */
export function versionProblems(changelog, packages) {
  const release = newestRelease(changelog)
  const shown = padded(release)
  const expected = release.join('.')
  return packages
    .filter(({ path, version }) => semverParts(version, path).join('.') !== expected)
    .map(({ path, version }) => `${path} is ${version}, but CHANGELOG.md's newest release is ${shown} (expected "${expected}")`)
}

// Any release heading, whatever its padding or date: the file keeps historical
// sections in older formats (`## [0.3.0]`), and they still carry a version.
const ANY_RELEASE = /^## \[(\d+)\.(\d+)\.(\d+)\]/gm

function compareParts(a, b) {
  for (let i = 0; i < 3; i += 1) {
    if (a[i] !== b[i]) return a[i] - b[i]
  }
  return 0
}

/**
 * The newest release section must be numbered ABOVE every other section in the file.
 *
 * Released sections are never renumbered, and the file already holds sections out of order
 * BELOW the newest (3.00.03–3.00.05 were cut after 3.01.00–3.03.00); those stay valid. What
 * this refuses is a NEW release numbered at or below one that already exists — the way those
 * slipped in, since the package.json comparison alone cannot see it.
 */
export function releaseOrderProblems(changelog) {
  const newest = newestRelease(changelog)
  const newestAt = RELEASE.exec(changelog)?.index
  const others = [...changelog.matchAll(ANY_RELEASE)]
    .filter((match) => match.index !== newestAt)
    .map((match) => [Number(match[1]), Number(match[2]), Number(match[3])])
  const highest = others.reduce((max, parts) => (max === null || compareParts(parts, max) > 0 ? parts : max), null)
  if (highest === null || compareParts(newest, highest) > 0) return []
  return [
    `CHANGELOG.md's newest release ${padded(newest)} is not above ${padded(highest)}, which is already in the file: ` +
      `number the new release from the highest version (${padded(highest)}), never below it`,
  ]
}

/**
 * Every version the platform's packages carry, as `{ path, version }`: each package.json's `version`, and its
 * package-lock.json's own `version` and root package's `packages[""].version` (npm writes all three on a bump; a lock
 * left behind installs with a stale version). Each is checked with the same strict-SemVer rule.
 */
export function packageVersions(root) {
  const read = (path) => JSON.parse(readFileSync(join(root, path), 'utf8'))
  return FOLDERS.flatMap((folder) => {
    const lock = read(`${folder}package-lock.json`)
    return [
      { path: `${folder}package.json`, version: read(`${folder}package.json`).version },
      { path: `${folder}package-lock.json (version)`, version: lock.version },
      { path: `${folder}package-lock.json (packages[""].version)`, version: lock.packages?.['']?.version },
    ]
  })
}

function main() {
  const changelog = readFileSync(join(ROOT, 'CHANGELOG.md'), 'utf8')
  const packages = packageVersions(ROOT)
  const problems = [...versionProblems(changelog, packages), ...releaseOrderProblems(changelog)]
  if (problems.length > 0) {
    for (const problem of problems) console.error(problem)
    console.error('Bump every package.json and its package-lock.json and add the CHANGELOG.md entry together ' +
      '(.kiro/steering/changelog.md).')
    process.exit(1)
  }
  console.log(`version ${packages[0]?.version ?? ''} matches CHANGELOG.md`)
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main()
