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
import { setWorkspacesRequired, useWorkspacesRequired } from './workspacesRequired'

const REFUSED = new ApiError(409, 'Projects are kept in workspaces on this deployment: open a workspace first.',
  'workspace_required')

/** What the gate reads now. */
function required(): boolean {
  return renderHook(() => useWorkspacesRequired()).result.current
}

/** A query of the app's client that `error` refuses, its rejection awaited. */
async function refusedQuery(error: ApiError): Promise<void> {
  const client = createAppQueryClient()
  await expect(client.fetchQuery({ queryKey: ['projects'], queryFn: () => Promise.reject(error) })).rejects.toBe(error)
}

beforeEach(() => {
  resetFetchApi()
  setWorkspacesRequired(false)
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
