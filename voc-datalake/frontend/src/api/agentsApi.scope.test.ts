/**
 * (8.00.00, every feature per workspace) The scope of the agents and workflows calls (workspace/agentsCallScope.ts):
 * the agents API acts in the workspace a request names, so every agents and workflows call goes in the current
 * workspace's scope (its `X-Workspace-Id`; none outside a workspace: the deployment's agents), without first asking
 * the server about the workspace. That the header is then sent is pinned in client.test.ts.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
const current = vi.fn<() => Promise<unknown>>()
vi.mock('./workspacesApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('./workspacesApi')>(),
  workspacesApi: { current: () => current() },
}))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { setCurrentWorkspace } from '../workspace/currentWorkspace'
import { agentsApi } from './agentsApi'
import { workflowsApi } from './workflowsApi'

const ACME = { id: 'ws_01JCACME0000000000000000A1', slug: 'acme', name: 'Acme', role: 'admin' } as const
/** (an answer of the wrong shape makes the call reject: only the request it sent is checked here) */
const answerShapeIgnored = (): null => null

beforeEach(() => {
  resetFetchApi()
  current.mockReset()
  setCurrentWorkspace(null)
  routeFetchApi({ 'GET /agents': () => ({ items: [] }), 'GET /workflows': () => ({ items: [] }), 'POST /agents': () => ({ agent: null }) })
})
afterEach(() => setCurrentWorkspace(null))

describe("the agents' and workflows' calls name the current workspace", () => {
  it("in a workspace: that workspace's, for the agents, their creation and the workflows, the server never asked first", async () => {
    setCurrentWorkspace(ACME)
    await agentsApi.list()
    await workflowsApi.list()
    await agentsApi.create({ name: 'Scout' }).catch(answerShapeIgnored)
    expect(fetchApi.mock.calls.map(([path, options, scope]) => [path, options?.method ?? 'GET', scope])).toStrictEqual([
      ['/agents', 'GET', 'workspace'], ['/workflows', 'GET', 'workspace'], ['/agents', 'POST', 'workspace']])
    expect(current).not.toHaveBeenCalled()
  })

  it('outside a workspace: the same scope, which names none (the deployment\'s agents)', async () => {
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
    expect(current).not.toHaveBeenCalled()
  })
})
