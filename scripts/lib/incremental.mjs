#!/usr/bin/env node
// The incremental local gate's state (8.00.00): scripts/validate.sh --failed / --incremental re-run only what failed or
// changed since a step's last green run. A FULL run (no flag) runs every check as before; locally it also records here
// the tree each tracked step passed on. CI records nothing (docs/coverage-gate.md → Incremental local runs).
//
//   node scripts/lib/incremental.mjs manifest <root> <out>            the tree now: every tracked file but the deleted
//                                                                     ones, and every untracked file git does not ignore,
//                                                                     as `path<TAB>blob hash` lines (sorted)
//   node scripts/lib/incremental.mjs record <state> <step> <manifest> <run> [<extra>]
//                                                                     the step passed on that tree: keep the tree and the
//                                                                     digest of the step's inputs (INPUTS below)
//   node scripts/lib/incremental.mjs green <state> <step>             the step's last green record (JSON), exit 1 if none
//   node scripts/lib/incremental.mjs green-tree <state> <step>        the path of that record's manifest, exit 1 if none
//   node scripts/lib/incremental.mjs unchanged <state> <step> <manifest> [<extra>]
//                                                                     exit 0 and print the green run's id when the step's
//                                                                     inputs are as they were then; exit 1 otherwise
//   node scripts/lib/incremental.mjs changed <manifest a> <manifest b>  the paths that differ (added, removed, changed)
//   node scripts/lib/incremental.mjs vitest-failed <report.json>...   the test files a vitest JSON report holds failed
//   node scripts/lib/incremental.mjs vitest-count <report.json>       the number of tests it ran
//   node scripts/lib/incremental.mjs mentions <root> <changed list> [<repo>]
//                                                                     the vitest test files (.test/.spec) under <root>
//                                                                     that name a changed non-code file (its basename)
//                                                                     or a deleted code file (its stem)
import { createHash, randomUUID } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';

/** The files a step reads, when that is narrower than the whole tree (default: every file). */
export const INPUTS = {
  // CodeQL extracts the Python and the JS/TS family (and the files the JS extractor reads beside them), under the
  // config's path filters and its accepted-findings list.
  'codeql: security and quality': {
    extensions: ['.py', '.pyi', '.ts', '.tsx', '.mts', '.cts', '.js', '.jsx', '.mjs', '.cjs', '.vue', '.html', '.htm',
      '.json', '.yml', '.yaml', '.xml'],
    files: ['scripts/codeql.sh', 'scripts/codeql-config.yml', 'scripts/codeql-summary.mjs'],
  },
};

/** Run git in `root`; its stdout, or null when it failed (not a work tree). */
function git(root, args, input) {
  const result = spawnSync('git', ['-C', root, ...args], { encoding: 'utf8', input, maxBuffer: 1 << 30 });
  return result.status === 0 ? result.stdout : null;
}

const nulSplit = (text) => text.split('\0').filter(Boolean);

/** The tree now: path -> blob hash, for every tracked file still there and every untracked, not ignored file. */
export function manifest(root) {
  const staged = git(root, ['ls-files', '-s', '-z']);
  if (staged === null) return null;
  const tree = new Map();
  for (const entry of nulSplit(staged)) {
    const tab = entry.indexOf('\t');
    tree.set(entry.slice(tab + 1), entry.slice(0, tab).split(' ')[1]);
  }
  // One `git status` for the rest (2 git calls in all): a file changed or deleted in the work tree since the index,
  // and every untracked, not ignored file (`??`).
  const rehash = [];
  for (const entry of nulSplit(git(root, ['status', '--porcelain=v1', '-z', '--untracked-files=all', '--no-renames']) ?? '')) {
    const state = entry.slice(0, 2);
    const path = entry.slice(3);
    if (state === '??') rehash.push(path);
    else if (state[1] === 'D') tree.delete(path);
    else if (state[1] === 'M' || state[1] === 'T') rehash.push(path);
  }
  const hashable = rehash.filter((path) => !path.includes('\n'));
  if (hashable.length > 0) {
    const batch = git(root, ['hash-object', '--stdin-paths'], `${hashable.join('\n')}\n`);
    // A path git cannot hash (a link to a folder) fails the whole batch: then one at a time, leaving that one out.
    const hashes = batch === null ? hashable.map((path) => git(root, ['hash-object', '--', path])) : batch.trim().split('\n');
    hashable.forEach((path, k) => { const hash = hashes[k]?.trim(); if (hash) tree.set(path, hash); });
  }
  return tree;
}

const serialize = (tree) => [...tree.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
  .map(([path, hash]) => `${path}\t${hash}\n`).join('');

export function readManifest(file) {
  const tree = new Map();
  for (const line of readFileSync(file, 'utf8').split('\n')) {
    const tab = line.lastIndexOf('\t');
    if (tab > 0) tree.set(line.slice(0, tab), line.slice(tab + 1));
  }
  return tree;
}

/** Whether `path` is one of `step`'s inputs. */
export function isInput(step, path) {
  const spec = INPUTS[step];
  if (spec === undefined) return true;
  return spec.files.includes(path) || spec.extensions.some((ext) => path.endsWith(ext));
}

/** The digest of `step`'s inputs in `tree`, with `extra` (what else decides its result, e.g. a tool's version). */
export function inputDigest(step, tree, extra = '') {
  const hash = createHash('sha256');
  hash.update(`${extra}\n`);
  for (const [path, blob] of [...tree.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))) {
    if (isInput(step, path)) hash.update(`${path}\t${blob}\n`);
  }
  return hash.digest('hex');
}

/** The paths whose content differs between two trees (either side may lack it). */
export function changedPaths(a, b) {
  const out = new Set();
  for (const [path, hash] of a) if (b.get(path) !== hash) out.add(path);
  for (const path of b.keys()) if (!a.has(path)) out.add(path);
  return [...out].sort();
}

export const slug = (step) => step.replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 80);
const recordFile = (state, step) => join(state, 'green', `${slug(step)}.json`);

/** Write `text` to `file` in one step: a temporary file of this writer's own, then a rename over `file`, so a reader
 * (or a lane recording at the same time) sees the whole old file or the whole new one, never a partial one, and no
 * existence check stands between a look and the write. */
function writeAtomic(file, text) {
  const tmp = `${file}.${process.pid}.${randomUUID()}.tmp`;
  writeFileSync(tmp, text);
  renameSync(tmp, file);
}

/** Keep `tree` (content-addressed under trees/) as the one `step` last passed on, with its inputs' digest. */
export function record(state, step, tree, run, extra = '') {
  const text = serialize(tree);
  const treeId = createHash('sha256').update(text).digest('hex');
  mkdirSync(join(state, 'trees'), { recursive: true });
  mkdirSync(join(state, 'green'), { recursive: true });
  // Content-addressed: rewriting an existing tree writes the same bytes, so it is written without a look first.
  writeAtomic(join(state, 'trees', `${treeId}.tsv`), text);
  const entry = { step, run, tree: treeId, digest: inputDigest(step, tree, extra), at: new Date().toISOString() };
  writeAtomic(recordFile(state, step), `${JSON.stringify(entry)}\n`);
  return entry;
}

/** `step`'s last green record, or null. */
export function green(state, step) {
  const file = recordFile(state, step);
  if (!existsSync(file)) return null;
  try {
    const entry = JSON.parse(readFileSync(file, 'utf8'));
    if (typeof entry?.tree !== 'string' || typeof entry?.digest !== 'string' || typeof entry?.run !== 'string') return null;
    return existsSync(join(state, 'trees', `${entry.tree}.tsv`)) ? entry : null;
  } catch {
    return null;
  }
}

/** The failed test files of vitest JSON reports (absolute paths, as vitest writes them). */
export function vitestFailed(reports) {
  const failed = new Set();
  for (const file of reports) {
    if (!existsSync(file)) continue;
    const report = JSON.parse(readFileSync(file, 'utf8'));
    for (const result of Array.isArray(report?.testResults) ? report.testResults : []) {
      if (result?.status === 'failed' && typeof result.name === 'string') failed.add(result.name);
    }
  }
  return [...failed].sort();
}

const CODE = /\.(?:[cm]?[jt]sx?)$/;
const TEST_FILE = /\.(?:test|spec)\.(?:[cm]?[jt]sx?)$/;
const SKIP_DIRS = new Set(['node_modules', 'dist', 'cdk.out', 'coverage', '.cache', '.git', '.venv', 'coverage_html']);

function* testFiles(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name)) yield* testFiles(join(dir, entry.name));
    } else if (entry.isFile() && TEST_FILE.test(entry.name)) {
      yield join(dir, entry.name);
    }
  }
}

/**
 * The vitest test files under `root` that name a changed file they may read rather than import: a changed non-code
 * file's basename, or a deleted code file's stem (its importers can no longer be found through the import graph).
 * `repo` is where the changed paths are relative to.
 */
export function mentions(root, changed, repo = root) {
  const names = new Set();
  for (const path of changed) {
    const name = basename(path);
    if (!CODE.test(path)) names.add(name);
    else if (!existsSync(join(repo, path))) {
      const stem = name.replace(CODE, '').replace(/\.(?:test|spec)$/, '');
      if (stem.length >= 4) names.add(stem);
    }
  }
  if (names.size === 0) return [];
  const wanted = [...names];
  return [...testFiles(root)].filter((file) => {
    const text = readFileSync(file, 'utf8');
    return wanted.some((name) => text.includes(name));
  }).sort();
}

function main(argv) {
  const [command, ...args] = argv;
  const need = (n) => { if (args.length < n) { console.error(`incremental: ${command} needs ${n} argument(s)`); process.exit(2); } };
  switch (command) {
    case 'manifest': {
      need(2);
      const tree = manifest(args[0]);
      if (tree === null) { console.error(`incremental: ${args[0]} is not a git work tree`); process.exit(3); }
      writeFileSync(args[1], serialize(tree));
      return;
    }
    case 'record': {
      need(4);
      const entry = record(args[0], args[1], readManifest(args[2]), args[3], args[4] ?? '');
      console.log(entry.run);
      return;
    }
    case 'green':
    case 'green-tree': {
      need(2);
      const entry = green(args[0], args[1]);
      if (entry === null) process.exit(1);
      console.log(command === 'green' ? JSON.stringify(entry) : join(args[0], 'trees', `${entry.tree}.tsv`));
      return;
    }
    case 'unchanged': {
      need(3);
      const entry = green(args[0], args[1]);
      if (entry === null || entry.digest !== inputDigest(args[1], readManifest(args[2]), args[3] ?? '')) process.exit(1);
      console.log(entry.run);
      return;
    }
    case 'changed': {
      need(2);
      for (const path of changedPaths(readManifest(args[0]), readManifest(args[1]))) console.log(path);
      return;
    }
    case 'vitest-failed': {
      for (const file of vitestFailed(args)) console.log(file);
      return;
    }
    case 'vitest-count': {
      need(1);
      const report = JSON.parse(readFileSync(args[0], 'utf8'));
      console.log(Number.isInteger(report?.numTotalTests) ? report.numTotalTests : 0);
      return;
    }
    case 'mentions': {
      need(2);
      const changed = readFileSync(args[1], 'utf8').split('\n').filter(Boolean);
      for (const file of mentions(args[0], changed, args[2] ?? args[0])) console.log(file);
      return;
    }
    default:
      console.error('usage: incremental.mjs manifest|record|green|green-tree|unchanged|changed|vitest-failed|vitest-count|mentions …');
      process.exit(2);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main(process.argv.slice(2));
