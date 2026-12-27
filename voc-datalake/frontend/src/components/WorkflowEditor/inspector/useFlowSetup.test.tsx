/**
 * Who reads a flow's setup (the Registry's cards, the gates, the vocabulary, a call's expansion: the engineering
 * routes) from the canvas (useFlowSetup.ts `useCanReadSetup`), as the agents API decides it (8.00.00, every feature per
 * workspace): in a workspace one of its admins, by their own membership, whatever the deployment's `admins` group
 * (the engineering routes' gate, lambda/shared/engineering_gate.py); outside a workspace the deployment's `admins`;
 * never where the engineering agents are off.
 */
import { createElement, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../../../test/query-client'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../../store/authStore', () => import('@test/fetchApiRoutes').then((m) => m.authStoreModule()))
vi.mock('../../../runtimeConfig', (importOriginal) =>
  import('@test/engineeringModule').then((m) => m.runtimeConfigModule(importOriginal)))

import { adminFlag, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { engineeringModule } from '@test/engineeringModule'
import { ACME } from '../../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { useMyWorkspaces } from '../../../workspace/useMyWorkspaces'
import { useCanReadSetup } from './useFlowSetup'

/** The hook's answer (`reads`) beside whether the caller's memberships, which say `role` in ACME (null: not a
 *  member), have been read (`read`). */
function readsSetup(role: string | null) {
  routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: role === null ? [] : [{ ...ACME, role }] }) })
  const client = createTestQueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => createElement(QueryClientProvider, { client }, children)
  return renderHook(() => ({ reads: useCanReadSetup(), read: useMyWorkspaces().isSuccess }), { wrapper }).result
}

beforeEach(() => {
  resetFetchApi()
  engineeringModule.available = true
  adminFlag.isAdmin = true
})
afterEach(() => {
  setCurrentWorkspace(null)
  adminFlag.isAdmin = true
})

describe('the flow canvas reads the setup', () => {
  it("in a workspace, for one of its admins who is in the deployment's admins too", async () => {
    setCurrentWorkspace(ACME)
    const result = readsSetup('admin')
    await waitFor(() => { expect(result.current).toStrictEqual({ reads: true, read: true }) })
  })

  it.each(['editor', 'viewer', null])("not in a workspace for its %s, even in the deployment's admins", async (role) => {
    setCurrentWorkspace(ACME)
    const result = readsSetup(role)
    await waitFor(() => { expect(result.current.read).toBe(true) })
    expect(result.current.reads).toBe(false)
  })

  // 8.00.00: the engineering routes admit a workspace's admin there whatever the deployment's group, so the canvas asks.
  it("in a workspace, for its admin outside the deployment's admins", async () => {
    setCurrentWorkspace(ACME)
    adminFlag.isAdmin = false
    const result = readsSetup('admin')
    await waitFor(() => { expect(result.current).toStrictEqual({ reads: true, read: true }) })
  })

  it.each([[true, true], [false, false]])(
    "outside a workspace by the deployment's admins group (admin: %s → %s)", (admin, reads) => {
      adminFlag.isAdmin = admin
      expect(readsSetup(null).current.reads).toBe(reads)
    })

  it('never where the engineering agents are off', () => {
    engineeringModule.available = false
    expect(readsSetup(null).current.reads).toBe(false)
  })
})
