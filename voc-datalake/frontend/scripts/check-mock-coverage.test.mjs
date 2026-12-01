#!/usr/bin/env node

/**
 * Tests for the mock-coverage gate (check-mock-coverage.mjs): call-site
 * extraction, the manifest diff, and how a probe answer is judged.
 *
 * Run: node --test scripts/check-mock-coverage.test.mjs
 */

import { strict as assert } from 'node:assert'
import { spawn } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { after, before, describe, it } from 'node:test'
import { READY_LINE, collectCallSites, manifestProblems, probeFailure, siteKey, startMock } from './check-mock-coverage.mjs'
// The dev mock's restricted-caller switch (mock-scope.js) is part of the same mock contract;
// importing its suite runs it in this step (node --test runs the suites a test file imports).
import './mock-scope.test.mjs'
import './mock-faceted-scope.test.mjs'
// The prototype drafts' routes (docs/prototype-builder.md, part 2), as the API answers them.
import './mock-prototype-drafts.test.mjs'

/** A throwaway `src/` with the given files, removed after the suite. */
function fakeSrc(files) {
  const dir = mkdtempSync(join(tmpdir(), 'mock-coverage-'))
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(join(dir, name, '..'), { recursive: true })
    writeFileSync(join(dir, name), text)
  }
  return dir
}

describe('collectCallSites', () => {
  const dir = fakeSrc({
    'api/things.ts': [
      "export const list = () => fetchApi('/things')",
      "export const make = (b: unknown) => fetchApi('/things', { method: 'POST', body: JSON.stringify(b) })",
      'export const change = (id: string) => fetchApi(`/things/${id}`, put({ a: 1 }))',
      'export const odd = (o: RequestInit) => fetchApi(`/things/odd`, o)',
      // Raw fetches of the API base are API calls too (public routes sent without the session header).
      "export const pub = (t: string) => fetch(`${getBaseUrl()}/public/${t}`, { method: 'POST', body: '{}' })",
      'export const viaBase = (base: string) => fetch(`${base}/via-base`)',
      // Not the API: another origin, a presigned URL, a static asset.
      "export const other = (u: string) => [fetch(u, { method: 'PUT' }), fetch(`https://x.example/${u}`), fetch('/skill.md')]",
    ].join('\n'),
    'api/things.test.ts': "fetchApi('/only-in-a-spec')",
    'pages/x-fixtures.tsx': "fetchApi('/only-in-a-fixture')",
  })
  after(() => rmSync(dir, { recursive: true, force: true }))
  const sites = [...collectCallSites(dir).values()]

  it('reads the method from a literal, a helper, or defaults to GET', () => {
    const byCall = Object.fromEntries(sites.map((s) => [s.call, s.method]))
    // Two sites share the call text '/things'; the method keeps them apart.
    assert.deepEqual(
      sites.filter((s) => s.call === "'/things'").map((s) => s.method).sort((a, b) => a.localeCompare(b)),
      ['GET', 'POST'],
    )
    assert.equal(byCall['`/things/${id}`'], 'PUT')
  })

  it('marks an options argument it cannot read as UNKNOWN so the gate fails loudly', () => {
    assert.match(sites.find((s) => s.call === '`/things/odd`')?.method ?? '', /^UNKNOWN/)
  })

  it('collects raw fetches of the API base with their method, and no other fetch', () => {
    const raw = sites.filter((s) => s.call.startsWith('`${'))
    assert.deepEqual(raw.map((s) => [s.method, s.call]), [
      ['POST', '`${getBaseUrl()}/public/${t}`'],
      ['GET', '`${base}/via-base`'],
    ])
    assert.equal(sites.some((s) => s.call.includes('example') || s.call === 'u' || s.call.includes('skill')), false)
  })

  it('skips specs and fixtures and keys files relative to src/', () => {
    assert.deepEqual([...new Set(sites.map((s) => s.file))], ['api/things.ts'])
  })
})

describe('manifestProblems', () => {
  const site = { file: 'api/a.ts', method: 'GET', call: "'/a'" }
  const sites = new Map([[siteKey(site), site]])

  it('reports nothing when every site has an entry with probes', () => {
    assert.deepEqual(manifestProblems(sites, new Map([[siteKey(site), { ...site, probes: [{ path: '/a' }] }]])), [])
  })

  it('reports a call site that has no entry', () => {
    const [problem] = manifestProblems(sites, new Map())
    assert.match(problem, /not in mock-coverage\.json/)
  })

  it('reports a stale entry and an entry without probes', () => {
    const stale = { file: 'api/gone.ts', method: 'GET', call: "'/gone'", probes: [] }
    const problems = manifestProblems(sites, new Map([[siteKey(site), { ...site, probes: [{ path: '/a' }] }], [siteKey(stale), stale]]))
    assert.equal(problems.length, 2)
    assert.match(problems.join('\n'), /stale .*api\/gone\.ts/)
    assert.match(problems.join('\n'), /entry without probes/)
  })
})

describe('probeFailure', () => {
  const ANSWERS = {
    '/ok': [200, '{"ok":true}'],
    '/validation': [400, '{"success":false,"error":"name is required"}'],
    '/specific-404': [404, '{"success":false,"error":"Project not found"}'],
    '/generic-404': [404, '{"error":"Not found"}'],
    '/method': [405, '{"success":false,"error":"Method not allowed"}'],
    '/boom': [500, '{"error":"boom"}'],
  }
  let server
  let base
  before(async () => {
    server = createServer((req, res) => {
      const [status, body] = ANSWERS[req.url] ?? [404, '{"error":"Not found"}']
      res.writeHead(status, { 'Content-Type': 'application/json' })
      res.end(body)
    })
    await new Promise((done) => server.listen(0, '127.0.0.1', done))
    base = `http://127.0.0.1:${server.address().port}`
  })
  after(() => new Promise((done) => server.close(done)))

  it('passes a 200 and a route-specific 4xx (the route exists)', async () => {
    for (const path of ['/ok', '/validation', '/specific-404']) {
      assert.equal(await probeFailure(base, 'GET', { path }), null, path)
    }
  })

  it("fails the mock's generic fallback 404, a 405 and a 5xx", async () => {
    assert.match(await probeFailure(base, 'GET', { path: '/generic-404' }), /no mock route/)
    assert.match(await probeFailure(base, 'GET', { path: '/method' }), /405/)
    assert.match(await probeFailure(base, 'POST', { path: '/boom', body: { a: 1 } }), /mock error 500/)
  })

  it('fails when nothing is listening', async () => {
    assert.match(await probeFailure('http://127.0.0.1:1', 'GET', { path: '/x' }), /request failed/)
  })
})

// The dev mock picks its own port (PORT=0) and says which: no gap between choosing a free port and binding it, where
// another process could take it and the mock would exit 1 before listening (a flake of the mock suites under load).
describe('the dev mock on a port of its own', () => {
  it('binds any free port when PORT is 0, and names that port in its ready line', async () => {
    const child = spawn(process.execPath, ['mock-server.js'], {
      cwd: join(dirname(fileURLToPath(import.meta.url)), '..'), env: { ...process.env, PORT: '0' }, stdio: ['ignore', 'pipe', 'pipe'],
    })
    try {
      const line = await new Promise((resolveLine, reject) => {
        const timer = setTimeout(() => reject(new Error('no ready line within 20 s')), 20_000)
        let stdout = ''
        child.stdout.on('data', (chunk) => {
          stdout += chunk
          if (READY_LINE.test(stdout)) { clearTimeout(timer); resolveLine(stdout) }
        })
        child.once('exit', (code) => { clearTimeout(timer); reject(new Error(`mock-server.js exited ${code}`)) })
      })
      const port = Number(READY_LINE.exec(line)?.[1])
      assert.ok(port > 0 && port !== 3001, `the ready line names a port of its own: ${line.trim()}`)
      const answer = await fetch(`http://127.0.0.1:${port}/health`).catch((error) => error)
      assert.ok(!(answer instanceof Error), 'the mock serves on the port it named')
    } finally {
      child.kill()
    }
  })

  it('startMock() starts the mock on a port it chose itself and returns that port', async () => {
    const { child, port } = await startMock()
    try {
      const answer = await fetch(`http://127.0.0.1:${port}/health`).catch((error) => error)
      assert.ok(port > 0 && !(answer instanceof Error))
    } finally {
      child.kill()
    }
  })

  it('startMock() rejects with the mock\'s own stderr when the mock exits before listening', async () => {
    const holder = createServer()
    await new Promise((resolveListen) => holder.listen(0, '127.0.0.1', resolveListen))
    try {
      const taken = String(holder.address().port)
      await assert.rejects(startMock({ port: taken }), (error) => {
        assert.match(error.message, /exited \(1\) before listening/)
        assert.match(error.message, new RegExp(`EADDRINUSE.*${taken}`))
        return true
      })
    } finally {
      holder.close()
    }
  })
})
