/**
 * Administration → Users edits the deployment's category access (7.456.00): its two calls are deployment-wide requests
 * (the client's explicit opt-out of `X-Workspace-Id`), so they never act on the workspace the app is in, whose access is
 * its own admins' (docs/multi-workspace.md, "Category access per workspace").
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { categoryAccessApi } from './categoryAccessApi'

const GRANT = { success: true, username: 'rita', all: true, categories: ['*'], sources: null, owned_categories: [], updated_at: null }

beforeEach(() => resetFetchApi())

describe("a user's category access in Administration", () => {
  it('reads GET /users/{username}/category-access as a deployment-wide request', async () => {
    routeFetchApi({ 'GET /users/rita/category-access': () => GRANT })
    await categoryAccessApi.getUserGrant('rita')
    expect(fetchApi).toHaveBeenCalledWith('/users/rita/category-access', { method: 'GET' }, 'deployment')
  })

  it('saves with PUT /users/{username}/category-access as a deployment-wide request', async () => {
    routeFetchApi({ 'PUT /users/rita/category-access': () => GRANT })
    await categoryAccessApi.saveUserGrant('rita', { all: true, categories: [] })
    expect(fetchApi).toHaveBeenCalledWith('/users/rita/category-access', expect.objectContaining({ method: 'PUT' }),
      'deployment')
  })
})

// Members → Category access (7.458.00, the owner's (i)): a workspace's admins set its members' access, in that workspace.
describe("a member's category access on the Members page", () => {
  it('reads and saves in the workspace it names (X-Workspace-Id), the member by sub', async () => {
    routeFetchApi({ 'GET /users/sub-vic/category-access': () => GRANT, 'PUT /users/sub-vic/category-access': () => GRANT })
    const acme = { workspaceId: 'ws_01JCACME0000000000000000A1' }
    await categoryAccessApi.getUserGrant('sub-vic', acme)
    await categoryAccessApi.saveUserGrant('sub-vic', { all: true, categories: [] }, undefined, acme)
    expect(fetchApi).toHaveBeenCalledWith('/users/sub-vic/category-access', { method: 'GET' }, acme)
    expect(fetchApi).toHaveBeenCalledWith('/users/sub-vic/category-access', expect.objectContaining({ method: 'PUT' }), acme)
  })
})
