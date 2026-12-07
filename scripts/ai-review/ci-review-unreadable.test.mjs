// The pull request review on CI fails, and sends nothing, when it cannot read its change (voc-mp-g, 2026-12-06 15:40):
// a diff past AI_REVIEW_GIT_MAX_BUFFER, or a list of changed paths git cannot give, is never "nothing to review".
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { main } from './ci-review.mjs'
import { changedPaths, contextFiles } from './context.mjs'

const ROOT = join(import.meta.dirname, '..', '..')

function pullRequest(lines) {
  // jscpd:ignore-start
  const dir = mkdtempSync(join(tmpdir(), 'ai-review-unreadable-'))
  const repo = join(dir, 'repo')
  const trusted = join(dir, 'trusted')
  mkdirSync(repo)
  mkdirSync(join(trusted, '.kiro/agents/prompts'), { recursive: true })
  copyFileSync(join(ROOT, 'TENETS.md'), join(trusted, 'TENETS.md'))
  for (const agent of ['tenets-reviewer', 'commit-reviewer']) {
    copyFileSync(join(ROOT, `.kiro/agents/prompts/${agent}.md`), join(trusted, `.kiro/agents/prompts/${agent}.md`))
  }
  const run = (...args) => spawnSync('git', ['-c', 'user.email=t@example.com', '-c', 'user.name=t', ...args], { cwd: repo, encoding: 'utf8' })
  run('init', '-q', '-b', 'main')
  writeFileSync(join(repo, 'stack.ts'), 'export const a = 1\n')
  run('add', '.')
  run('commit', '-q', '-m', 'base')
  run('update-ref', 'refs/pr/base', 'HEAD')
  writeFileSync(join(repo, 'stack.ts'), `export const a = 1\n${'new NatGateway()\n'.repeat(lines)}`)
  // jscpd:ignore-end
  run('add', '.')
  run('commit', '-q', '-m', '5.75.01: add a NAT gateway')
  run('update-ref', 'refs/pr/head', 'HEAD')
  const headSha = run('rev-parse', 'HEAD').stdout.trim()
  writeFileSync(join(dir, 'event.json'), JSON.stringify({ pull_request: { number: 9, head: { sha: headSha }, title: 'NAT', body: '' } }))
  writeFileSync(join(dir, 'comments.json'), JSON.stringify([[]]))
  const args = ['--repo', repo, '--prompts-root', trusted, '--event', join(dir, 'event.json'), '--issue-comments', join(dir, 'comments.json'), '--out', join(dir, 'comment.md')]
  return { dir, repo, args }
}

async function captured(fn) {
  const lines = []
  const log = console.log
  console.log = (...parts) => { lines.push(parts.join(' ')) }
  try {
    return { result: await fn(), stdout: lines.join('\n') }
  } finally {
    console.log = log
  }
}

test('the CI review fails, posts nothing and calls no model, when its change is past the buffer', async () => {
  const box = pullRequest(400)
  try {
    const out = join(box.dir, 'github-output')
    const requests = []
    const { result, stdout } = await captured(() => main(box.args, { GITHUB_OUTPUT: out, AI_REVIEW_GIT_MAX_BUFFER: '1024' }, {
      call: async (request) => { requests.push(request); throw new Error('no model call expected') },
    }))
    assert.equal(result, 1, stdout)
    assert.match(stdout, /::error title=AI review::the change since \w{8} could not be read \(.*over 1024 bytes\); nothing was reviewed/)
    assert.doesNotMatch(stdout, /nothing to review/)
    assert.equal(requests.length, 0)
    // jscpd:ignore-start
    assert.match(readFileSync(out, 'utf8'), /^comment<<(\S+)\nfalse\n\1\n$/)
    assert.equal(existsSync(join(box.dir, 'comment.md')), false)
  } finally {
    rmSync(box.dir, { recursive: true, force: true })
  }
})

test('the changed paths and the context list are errors, never empty, when git cannot give them', () => {
    // jscpd:ignore-end
  const failing = () => null
  assert.throws(() => changedPaths(failing, '/nowhere', 'a', 'b'), /git diff --name-only failed/)
  assert.throws(() => contextFiles(failing, '/nowhere', 'b', { changed: ['x.ts'], referenced: [], maxChars: 100 }), /git diff --name-only failed/)
  assert.deepEqual(changedPaths(() => 'a.ts\nb.ts\n', '/nowhere', 'a', 'b'), ['a.ts', 'b.ts'])
  assert.deepEqual(changedPaths(() => '', '/nowhere', 'a', 'b'), [])
})
