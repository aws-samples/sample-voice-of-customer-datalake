// The pull request review on CI fails, and sends nothing, when it cannot read its change (voc-mp-g, 2026-12-06 15:40):
// a diff past AI_REVIEW_GIT_MAX_BUFFER, or a list of changed paths git cannot give, is never "nothing to review".
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { main } from './ci-review.mjs'
import { changedPaths, contextFiles } from './context.mjs'
import { pullRequestArgs, pullRequestRepo } from './test-support.mjs'

function pullRequest(lines) {
  const { dir, repo, trusted, run } = pullRequestRepo('ai-review-unreadable-', {
    'stack.ts': `export const a = 1\n${'new NatGateway()\n'.repeat(lines)}`,
  })
  const headSha = run('rev-parse', 'HEAD').stdout.trim()
  writeFileSync(join(dir, 'event.json'), JSON.stringify({ pull_request: { number: 9, head: { sha: headSha }, title: 'NAT', body: '' } }))
  writeFileSync(join(dir, 'comments.json'), JSON.stringify([[]]))
  return { dir, repo, args: pullRequestArgs(dir, repo, trusted) }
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

test('the CI review fails, posts nothing and calls no model, when its change is past the buffer', async (t) => {
  const box = pullRequest(400)
  t.after(() => { rmSync(box.dir, { recursive: true, force: true }) })
  const out = join(box.dir, 'github-output')
  const requests = []
  const { result, stdout } = await captured(() => main(box.args, { GITHUB_OUTPUT: out, AI_REVIEW_GIT_MAX_BUFFER: '1024' }, {
    call: async (request) => { requests.push(request); throw new Error('no model call expected') },
  }))
  assert.equal(result, 1, stdout)
  assert.match(stdout, /::error title=AI review::the change since \w{8} could not be read \(.*over 1024 bytes\); nothing was reviewed/)
  assert.doesNotMatch(stdout, /nothing to review/)
  assert.equal(requests.length, 0)
  assert.match(readFileSync(out, 'utf8'), /^comment<<(\S+)\nfalse\n\1\n$/)
  assert.equal(existsSync(join(box.dir, 'comment.md')), false)
})

test('the changed paths and the context list are errors, never empty, when git cannot give them', () => {
  const failing = () => null
  assert.throws(() => changedPaths(failing, '/nowhere', 'a', 'b'), /git diff --name-only failed/)
  assert.throws(() => contextFiles(failing, '/nowhere', 'b', { changed: ['x.ts'], referenced: [], maxChars: 100 }), /git diff --name-only failed/)
  assert.deepEqual(changedPaths(() => 'a.ts\nb.ts\n', '/nowhere', 'a', 'b'), ['a.ts', 'b.ts'])
  assert.deepEqual(changedPaths(() => '', '/nowhere', 'a', 'b'), [])
})
