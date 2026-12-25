/**
 * Boots the dev mock (mock-server.js) on a port of its own for a node:test file, as check-mock-coverage.mjs does.
 *
 *   const mock = useMockServer()          // at the top of a test file: starts before, stops after
 *   await fetch(`${mock.base}/feedback`)
 *   const call = mockCaller(mock)         // [status, json] of one JSON request
 *   const [status, body] = await call('PUT', '/feedback/f1/category', { category: 'billing' })
 */

import { after, before } from 'node:test'
import { startMock } from './check-mock-coverage.mjs'

/**
 * The running mock's base URL and a `stop()` that ends it. The mock chooses its own port and names it (startMock):
 * no port is probed first and bound later, the gap in which another process could take it. Rejects, with the mock's
 * stderr, when it does not start in time.
 */
async function startMockServer() {
  const { child, port } = await startMock()
  return { base: `http://127.0.0.1:${port}`, stop: () => { child.kill() } }
}

/** Registers before/after hooks that run the mock for the calling test file; `base` is set once it is up. */
export function useMockServer() {
  const server = { base: '' }
  let mock
  before(async () => {
    mock = await startMockServer()
    server.base = mock.base
  })
  after(() => { mock?.stop() })
  return server
}

/** `(id, method, path, body?) => [status, json]` against the mock, with X-Workspace-Id `id` (none when undefined). */
export function workspaceCaller(server) {
  return async (id, method, path, body) => {
    const headers = { 'Content-Type': 'application/json', ...(id === undefined ? {} : { 'X-Workspace-Id': id }) }
    const response = await fetch(`${server.base}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
    return [response.status, await response.json()]
  }
}

/** `(method, path, body?) => [status, json]` against the mock `useMockServer` returned. */
export function mockCaller(server) {
  return async (method, path, body) => {
    const response = await fetch(`${server.base}${path}`, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
    return [response.status, await response.json()]
  }
}

/** Turns the mock's workspaces on and returns the id of the one whose slug is `slug` (`call` is a `mockCaller`). */
export async function enableWorkspacesAndFind(call, slug = 'acme') {
  const [status] = await call('PUT', '/__mock/workspaces', { enabled: true })
  if (status !== 200) throw new Error(`the mock refused to turn workspaces on (${status})`)
  const [, { workspaces }] = await call('GET', '/me/workspaces')
  return workspaces.find((workspace) => workspace.slug === slug).id
}

/**
 * Registers before/after hooks, inside the calling `describe`, that turn the mock's workspaces on and off; the ids of
 * acme and juniper (the two seeded workspaces) are set on the returned object once they are on.
 */
export function useSeededWorkspaces(call) {
  const ids = { acme: '', juniper: '' }
  before(async () => {
    ids.acme = await enableWorkspacesAndFind(call)
    ids.juniper = await enableWorkspacesAndFind(call, 'juniper')
  })
  after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })
  return ids
}
