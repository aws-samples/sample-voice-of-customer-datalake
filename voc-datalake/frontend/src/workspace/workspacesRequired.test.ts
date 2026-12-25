/**
 * Whether a workspace is required here (3h-S12a-2b, workspacesRequired.ts): what `GET /me/workspaces` says (only a
 * `workspaces_required: true` counts), and a 409 `workspace_required` from any query or mutation of the app's
 * QueryClient (api/queryPolicies.ts); any other refusal says nothing.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
// TanStack's, not the DOM's MutationObserver: a mutation run outside React.
import { MutationObserver as QueryMutationObserver } from '@tanstack/react-query'

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { createAppQueryClient } from '../api/queryPolicies'
import { workspacesApi } from '../api/workspacesApi'
import { ApiError } from '../lib/errors'
import { ACME } from '../test/workspaceFixtures'
import {
  isDeploymentMoved, setDeploymentMoved, setWorkspacesRequired, useDeploymentMoved, useWorkspacesRequired,
} from './workspacesRequired'

const REFUSED = new ApiError(409, 'Projects are kept in workspaces on this deployment: open a workspace first.',
  'workspace_required')

/** What the gate reads now. */
function required(): boolean {
  return renderHook(() => useWorkspacesRequired()).result.current
}

/** A query of the app's client that `error` refuses, its rejection awaited. */
async function refusedQuery(error: ApiError): Promise<void> {
  const client = createAppQueryClient()
  await expect(client.query({ queryKey: ['projects'], queryFn: () => Promise.reject(error) })).rejects.toBe(error)
}

beforeEach(() => {
  resetFetchApi()
  setWorkspacesRequired(false)
  setDeploymentMoved(false)
})

describe('a workspace required, as GET /me/workspaces says', () => {
  it('is required when the list says workspaces_required: true, its rows read as before', async () => {
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], workspaces_required: true }) })
    await expect(workspacesApi.list()).resolves.toStrictEqual([ACME])
    expect(required()).toBe(true)
  })

  it('is not required when the list says anything but true, even after a refusal said so', async () => {
    setWorkspacesRequired(true)
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [], workspaces_required: 'yes' }) })
    await workspacesApi.list()
    expect(required()).toBe(false)
  })
})

describe('the deployment moved into default, as GET /me/workspaces says (the route split, slice E)', () => {
  it('is moved when the list says deployment_moved: true (with workspaces_required, as the server sends it)', async () => {
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], workspaces_required: true, deployment_moved: true }) })
    await workspacesApi.list()
    expect([isDeploymentMoved(), renderHook(() => useDeploymentMoved()).result.current, required()])
      .toStrictEqual([true, true, true])
  })

  it.each([
    ['says nothing of a move (before it, under the freeze, a mark that cannot be read)', {}],
    ['says anything but true', { deployment_moved: 'yes' }],
  ])('is not moved when the list %s', async (_case, extra) => {
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], workspaces_required: true, ...extra }) })
    await workspacesApi.list()
    expect(isDeploymentMoved()).toBe(false)
  })

  it('stays moved for the page load when a later list says nothing of it (a mark that could not be read then)', async () => {
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], workspaces_required: true, deployment_moved: true }) })
    await workspacesApi.list()
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME] }) })
    await workspacesApi.list()
    expect([isDeploymentMoved(), required()]).toStrictEqual([true, true])
  })

  it('is not moved by a 409 workspace_required, which says only that a workspace is required', async () => {
    await refusedQuery(REFUSED)
    expect([isDeploymentMoved(), required()]).toStrictEqual([false, true])
  })
})

describe('a workspace required, from a 409 workspace_required', () => {
  it('is required after a query of the app\'s client is refused so', async () => {
    await refusedQuery(REFUSED)
    expect(required()).toBe(true)
  })

  it('is required after a mutation of the app\'s client is refused so', async () => {
    const observer = new QueryMutationObserver(createAppQueryClient(), { mutationFn: () => Promise.reject(REFUSED) })
    await expect(observer.mutate()).rejects.toBe(REFUSED)
    expect(required()).toBe(true)
  })

  it('stays as it was for any other refusal', async () => {
    await refusedQuery(new ApiError(409, 'Not per workspace yet', 'not_per_workspace_yet'))
    expect(required()).toBe(false)
  })
})
