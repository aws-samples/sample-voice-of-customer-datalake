/**
 * (W1, 7.617.00) The scope of the agents and workflows calls (workspace/agentsCallScope.ts): the agents API acts in the
 * workspace a request names (3g3-a), so the web app names the current workspace when that workspace has its own data
 * (its `GET /me/workspaces/current` says `deployment_shared: false`) or the deployment has moved into default, and the
 * deployment's scope when the workspace still shares the deployment's data, or outside a workspace. No answer, no
 * call: until the workspace's own answer is in, no agents or workflows call is made, and a failed answer fails the call
 * (the page's error and Retry), never a call in the deployment's scope.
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
import { QueryClient } from '@tanstack/react-query'
import { bindAgentsCallScope } from '../workspace/agentsCallScope'
import { currentWorkspaceKey } from './workspacesApi'
import { setDeploymentMoved } from '../workspace/workspacesRequired'
import { agentsApi } from './agentsApi'
import { workflowsApi } from './workflowsApi'

const ACME = { id: 'ws_01JCACME0000000000000000A1', slug: 'acme', name: 'Acme', role: 'admin' } as const
const answer = (shared: boolean) => ({ ...ACME, trial: null, playbook: null, deployment_shared: shared })
/** The app's QueryClient stand-in, emptied before each test (App.tsx binds the app's own). */
const client = new QueryClient()

beforeEach(() => {
  resetFetchApi()
  current.mockReset()
  client.clear()
  bindAgentsCallScope(client)
  setDeploymentMoved(false)
  setCurrentWorkspace(null)
  routeFetchApi({ 'GET /agents': () => ({ items: [] }), 'GET /workflows': () => ({ items: [] }) })
})
afterEach(() => setCurrentWorkspace(null))

describe("the agents' and workflows' calls name the workspace whose data they are", () => {
  it('outside a workspace: the deployment\'s, and the workspace is never asked', async () => {
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'deployment')
    expect(current).not.toHaveBeenCalled()
  })

  it('in a workspace with its own data: that workspace\'s, for the agents and the workflows', async () => {
    setCurrentWorkspace(ACME)
    current.mockResolvedValue(answer(false))
    await agentsApi.list()
    await workflowsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
    expect(fetchApi).toHaveBeenCalledWith('/workflows', undefined, 'workspace')
    expect(current).toHaveBeenCalledTimes(1)   // (asked once for the page load)
  })

  it('in a workspace that still shares the deployment\'s data: the deployment\'s, as before', async () => {
    setCurrentWorkspace(ACME)
    current.mockResolvedValue(answer(true))
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'deployment')
  })

  it('once the deployment has moved into default: the workspace\'s, the workspace never asked', async () => {
    setCurrentWorkspace(ACME)
    setDeploymentMoved(true)
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
    expect(current).not.toHaveBeenCalled()
  })

  it('no answer, no call: nothing is sent until the workspace\'s answer is in', async () => {
    setCurrentWorkspace(ACME)
    const settle: ((value: unknown) => void)[] = []
    current.mockReturnValue(new Promise((resolve) => { settle.push(resolve) }))
    const listed = agentsApi.list()
    await Promise.resolve()
    expect(fetchApi).not.toHaveBeenCalled()
    settle[0]?.(answer(false))
    await listed
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
  })

  it('a failed answer fails the call, sends nothing, and the next call asks again', async () => {
    setCurrentWorkspace(ACME)
    current.mockRejectedValueOnce(new Error('offline'))
    await expect(agentsApi.list()).rejects.toThrow('offline')
    expect(fetchApi).not.toHaveBeenCalled()
    current.mockResolvedValue(answer(false))
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
    expect(current).toHaveBeenCalledTimes(2)
  })

  it('an answer about another workspace is never used: the deployment\'s scope, as before', async () => {
    setCurrentWorkspace(ACME)
    current.mockResolvedValue({ ...answer(false), id: 'ws_01JCJNPR0000000000000000J1' })
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'deployment')
  })

  it('reads the answer the page already holds: the server is not asked again', async () => {
    setCurrentWorkspace(ACME)
    client.setQueryData(currentWorkspaceKey(ACME.id), answer(false))
    await agentsApi.list()
    expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'workspace')
    expect(current).not.toHaveBeenCalled()
  })

  it('the answer it asks for is the one the page then reads', async () => {
    setCurrentWorkspace(ACME)
    current.mockResolvedValue(answer(false))
    await agentsApi.list()
    expect(client.getQueryData(currentWorkspaceKey(ACME.id))).toStrictEqual(answer(false))
  })
})
