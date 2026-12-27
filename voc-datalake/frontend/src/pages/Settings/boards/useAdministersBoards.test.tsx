/**
 * Who the board editors let save (useAdministersBoards.ts), as the engagement API decides it (8.00.00): in a workspace
 * its admin, outside the deployment's `admins` too, and never its editor or viewer, even one in that group; outside a
 * workspace the deployment's `admins`.
 */
import { createElement, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../../../test/query-client'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

import { adminFlag, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ACME } from '../../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { useServerRole } from '../../../workspace/useMyWorkspaces'
import { useAdministersBoards } from './useAdministersBoards'

/** The hook's answer once the server says the caller acts as `role` in ACME, beside that role (null until read). */
function administersAs(role: string) {
  routeFetchApi({
    'GET /me/workspaces': () => ({ workspaces: [{ ...ACME, role }] }),
    'GET /me/workspaces/current': () => ({ workspace: { ...ACME, role, platform_admin: false } }),
  })
  const client = createTestQueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => createElement(QueryClientProvider, { client }, children)
  return renderHook(() => ({ administers: useAdministersBoards(), role: useServerRole(ACME) }), { wrapper }).result
}

beforeEach(() => { resetFetchApi(); adminFlag.isAdmin = true })
afterEach(() => { setCurrentWorkspace(null); adminFlag.isAdmin = true })

describe('the board editors save', () => {
  it("in a workspace for its admin outside the deployment's admins", async () => {
    setCurrentWorkspace(ACME)
    adminFlag.isAdmin = false
    const result = administersAs('admin')
    await waitFor(() => { expect(result.current).toStrictEqual({ administers: true, role: 'admin' }) })
  })

  it.each(['editor', 'viewer'])("not in a workspace for its %s in the deployment's admins", async (role) => {
    setCurrentWorkspace(ACME)
    const result = administersAs(role)
    await waitFor(() => { expect(result.current.role).toBe(role) })
    expect(result.current.administers).toBe(false)
  })

  it.each([[true, true], [false, false]])("outside a workspace by the deployment's admins (admin: %s → %s)", (admin, saves) => {
    adminFlag.isAdmin = admin
    expect(administersAs('viewer').current.administers).toBe(saves)
  })
})
