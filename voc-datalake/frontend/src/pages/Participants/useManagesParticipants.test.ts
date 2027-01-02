/**
 * Who manages the participants (8.00.00): inside a workspace its admins, by the role the server applies there (a
 * platform admin who entered included), whatever the deployment's group; outside one the deployment's `admins`.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
import { ACME, JUNIPER } from '../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'

interface Access { deploymentAdmin: boolean; serverRole: string | null }
const access = vi.hoisted((): Access => ({ deploymentAdmin: false, serverRole: null }))
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(), useIsAdmin: () => access.deploymentAdmin,
}))
vi.mock('../../workspace/useMyWorkspaces', () => ({ useServerRole: () => access.serverRole }))

const { useManagesParticipants } = await import('./useManagesParticipants')

afterEach(() => {
  setCurrentWorkspace(null)
  access.deploymentAdmin = false
  access.serverRole = null
})

describe('useManagesParticipants', () => {
  it('admits a workspace\'s admin who is not in the deployment\'s admins group', () => {
    setCurrentWorkspace(ACME)
    access.serverRole = 'admin'
    expect(renderHook(() => useManagesParticipants()).result.current).toBe(true)
  })

  it.each(['editor', 'viewer', null])('refuses a workspace\'s %s, even one in the deployment\'s admins group', (role) => {
    setCurrentWorkspace(JUNIPER)
    access.deploymentAdmin = true
    access.serverRole = role
    expect(renderHook(() => useManagesParticipants()).result.current).toBe(false)
  })

  it.each([true, false])('outside a workspace follows the deployment\'s admins group (%s), as before', (admin) => {
    access.deploymentAdmin = admin
    access.serverRole = 'admin'
    expect(renderHook(() => useManagesParticipants()).result.current).toBe(admin)
  })
})
