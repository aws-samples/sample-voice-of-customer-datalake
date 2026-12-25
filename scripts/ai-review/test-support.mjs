// What the AI review tests (scripts/ai-review/*.test.mjs) build their scratch repositories with: the trusted prompts
// a review reads, git with a fixed committer, a scratch pull request and a bin dir holding only git and node.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { copyFileSync, mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

export const ROOT = join(import.meta.dirname, '..', '..')

/** TENETS.md and the two reviewers' prompts copied into `target`, where a review reads them. */
export function copyReviewPrompts(target) {
  mkdirSync(join(target, '.kiro/agents/prompts'), { recursive: true })
  copyFileSync(join(ROOT, 'TENETS.md'), join(target, 'TENETS.md'))
  for (const agent of ['tenets-reviewer', 'commit-reviewer']) {
    copyFileSync(join(ROOT, `.kiro/agents/prompts/${agent}.md`), join(target, `.kiro/agents/prompts/${agent}.md`))
  }
}

/** git in `repo` with a fixed committer: `run('add', '.')` answers spawnSync's result. */
export const gitIn = (repo) => (...args) =>
  spawnSync('git', ['-c', 'user.email=t@example.com', '-c', 'user.name=t', ...args], { cwd: repo, encoding: 'utf8' })

/**
 * A scratch pull request under a new temporary dir named from `prefix`: `repo` with stack.ts committed on
 * refs/pr/base, then `headFiles` ({path: text}) committed on refs/pr/head, and `trusted`, the prompts root.
 */
export function pullRequestRepo(prefix, headFiles) {
  const dir = mkdtempSync(join(tmpdir(), prefix))
  const repo = join(dir, 'repo')
  const trusted = join(dir, 'trusted')
  mkdirSync(repo)
  copyReviewPrompts(trusted)
  const run = gitIn(repo)
  run('init', '-q', '-b', 'main')
  writeFileSync(join(repo, 'stack.ts'), 'export const a = 1\n')
  run('add', '.')
  run('commit', '-q', '-m', 'base')
  run('update-ref', 'refs/pr/base', 'HEAD')
  for (const [path, text] of Object.entries(headFiles)) writeFileSync(join(repo, path), text)
  run('add', '.')
  run('commit', '-q', '-m', '5.75.01: add a NAT gateway')
  run('update-ref', 'refs/pr/head', 'HEAD')
  return { dir, repo, trusted, run }
}

/** The CI review's arguments for a scratch pull request: its event, conversation and comment beside `repo`. */
export const pullRequestArgs = (dir, repo, trusted) => ['--repo', repo, '--prompts-root', trusted,
  '--event', join(dir, 'event.json'), '--issue-comments', join(dir, 'comments.json'), '--out', join(dir, 'comment.md')]

/** `dir/bin`, made, holding only this machine's git and node (symlinked), for fake CLIs beside them. */
export function binWithGitAndNode(dir) {
  const bin = join(dir, 'bin')
  mkdirSync(bin)
  for (const tool of ['git', 'node']) {
    const found = spawnSync('/bin/sh', ['-c', `command -v ${tool}`], { encoding: 'utf8' }).stdout.trim()
    assert.ok(found, `${tool} on PATH`)
    symlinkSync(found, join(bin, tool))
  }
  return bin
}
