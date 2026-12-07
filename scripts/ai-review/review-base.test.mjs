// The AI review step reads its change or fails (voc-mp-g, 2026-12-06 15:40; the Mac VoC 15:38): a `git diff` it
// cannot read (an output past its buffer, or any error) fails the step, never "nothing to review"; and the base is the
// branch's upstream when it has one, main only without one, AI_REVIEW_BASE over both.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { chmodSync, copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync, existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { collectChange, gitMaxBuffer, MAX_BUFFER, reviewBase } from './review.mjs'

const ROOT = join(import.meta.dirname, '..', '..')

function repoWith() {
  const dir = mkdtempSync(join(tmpdir(), 'review-base-'))
  const repo = join(dir, 'repo')
  // jscpd:ignore-start
  mkdirSync(join(repo, '.kiro/agents/prompts'), { recursive: true })
  copyFileSync(join(ROOT, 'TENETS.md'), join(repo, 'TENETS.md'))
  for (const agent of ['tenets-reviewer', 'commit-reviewer']) {
    copyFileSync(join(ROOT, `.kiro/agents/prompts/${agent}.md`), join(repo, `.kiro/agents/prompts/${agent}.md`))
  }
  writeFileSync(join(repo, '.gitignore'), '.cache/\n')
  // jscpd:ignore-end
  writeFileSync(join(repo, 'stack.ts'), 'export const a = 1\n')
  const run = (...args) => {
    const out = spawnSync('git', ['-c', 'user.email=t@example.com', '-c', 'user.name=t', ...args], { cwd: repo, encoding: 'utf8' })
    assert.equal(out.status, 0, out.stderr)
    return out.stdout.trim()
  }
  run('init', '-q', '-b', 'main')
  run('add', '.')
  run('commit', '-q', '-m', 'base')
  return { dir, repo, run, rev: (ref) => run('rev-parse', ref) }
}

test('a change git cannot hand over within the buffer is an error, never an empty change', () => {
  const box = repoWith()
  try {
    writeFileSync(join(box.repo, 'stack.ts'), `export const a = 1\n${'// a long line of the change\n'.repeat(400)}`)
    assert.throws(() => collectChange(box.repo, box.rev('HEAD'), null, { maxBuffer: 1024 }), /over 1024 bytes/)
    assert.match(collectChange(box.repo, box.rev('HEAD')).diff, /a long line of the change/)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('the step fails, and sends nothing, when its change is past the buffer', () => {
  const box = repoWith()
  try {
    writeFileSync(join(box.repo, 'stack.ts'), `export const a = 1\n${'new NatGateway()\n'.repeat(400)}`)
    const bin = join(box.dir, 'bin')
    mkdirSync(bin)
    for (const tool of ['git', 'node']) {
      symlinkSync(spawnSync('/bin/sh', ['-c', `command -v ${tool}`], { encoding: 'utf8' }).stdout.trim(), join(bin, tool))
    }
    const called = join(box.dir, 'called')
    writeFileSync(join(bin, 'claude'), `#!/usr/bin/env node\nrequire('fs').writeFileSync(${JSON.stringify(called)}, 'x')\nprocess.stdout.write('REVIEW-VERDICT: tenets PASS\\n')\n`)
    chmodSync(join(bin, 'claude'), 0o755)
    const result = spawnSync(process.execPath, [join(ROOT, 'scripts/ai-review/review.mjs'), '--kind', 'tenets'], {
      cwd: box.repo, encoding: 'utf8', env: { PATH: bin, HOME: dirname(bin), AI_REVIEW_GIT_MAX_BUFFER: '1024' },
    })
    assert.equal(result.status, 1, result.stdout + result.stderr)
    assert.match(result.stdout, /tenets review: failed: .*over 1024 bytes/)
    assert.doesNotMatch(result.stdout, /nothing to review/)
    assert.equal(existsSync(called), false)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('the base is the merge base with the branch\'s upstream when it has one', () => {
  const box = repoWith()
  try {
    box.run('switch', '-q', '-c', 'shared')
    writeFileSync(join(box.repo, 'shared.ts'), 'export const s = 1\n')
    box.run('add', '.')
    box.run('commit', '-q', '-m', 'the shared branch moves on')
    box.run('switch', '-q', '-c', 'mine', '--track', 'shared')
    writeFileSync(join(box.repo, 'mine.ts'), 'export const m = 1\n')
    box.run('add', '.')
    box.run('commit', '-q', '-m', 'my commit')
    assert.equal(reviewBase(box.repo, {}), box.rev('shared'))
    assert.equal(reviewBase(box.repo, { AI_REVIEW_BASE: 'main' }), box.rev('main'))
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('without an upstream the base is the merge base with main, as before', () => {
  const box = repoWith()
  try {
    const main = box.rev('main')
    box.run('switch', '-q', '-c', 'solo')
    writeFileSync(join(box.repo, 'solo.ts'), 'export const s = 1\n')
    box.run('add', '.')
    box.run('commit', '-q', '-m', 'solo')
    assert.equal(reviewBase(box.repo, {}), main)
    assert.equal(readFileSync(join(box.repo, 'solo.ts'), 'utf8'), 'export const s = 1\n')
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('a git that exits non-zero is an error, never an empty change', () => {
  const box = repoWith()
  try {
    assert.throws(() => collectChange(box.repo, '0000000000000000000000000000000000000000'), /git diff exited 128/)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('a change that is truly empty still passes as nothing to review', () => {
  const box = repoWith()
  try {
    // jscpd:ignore-start
    const bin = join(box.dir, 'bin')
    mkdirSync(bin)
    for (const tool of ['git', 'node']) {
      symlinkSync(spawnSync('/bin/sh', ['-c', `command -v ${tool}`], { encoding: 'utf8' }).stdout.trim(), join(bin, tool))
    }
    writeFileSync(join(bin, 'claude'), '#!/bin/sh\nexit 3\n')
    // jscpd:ignore-end
    chmodSync(join(bin, 'claude'), 0o755)
    const result = spawnSync(process.execPath, [join(ROOT, 'scripts/ai-review/review.mjs'), '--kind', 'tenets'], {
      cwd: box.repo, encoding: 'utf8', env: { PATH: bin, HOME: dirname(bin) },
    })
    assert.equal(result.status, 0, result.stdout + result.stderr)
    assert.match(result.stdout, /nothing to review/)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('a detached HEAD, or an upstream that is gone, falls back to main', () => {
  const box = repoWith()
  try {
    const main = box.rev('main')
    box.run('switch', '-q', '-c', 'shared')
    writeFileSync(join(box.repo, 'shared.ts'), 'export const s = 1\n')
    box.run('add', '.')
    box.run('commit', '-q', '-m', 'shared')
    box.run('switch', '-q', '-c', 'mine', '--track', 'shared')
    box.run('switch', '-q', '--detach', 'HEAD')
    assert.equal(reviewBase(box.repo, {}), main)
    box.run('switch', '-q', 'mine')
    box.run('branch', '-q', '-D', 'shared')
    assert.equal(reviewBase(box.repo, {}), main)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('AI_REVIEW_GIT_MAX_BUFFER counts only as a positive whole number of bytes', () => {
  assert.equal(gitMaxBuffer({ AI_REVIEW_GIT_MAX_BUFFER: '1024' }), 1024)
  for (const value of [undefined, '', '0', '-5', '12abc', '1e3', '2.5', ' 7']) {
    assert.equal(gitMaxBuffer({ AI_REVIEW_GIT_MAX_BUFFER: value }), MAX_BUFFER, String(value))
  }
})
