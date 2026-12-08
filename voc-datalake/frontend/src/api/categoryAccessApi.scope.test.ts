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
