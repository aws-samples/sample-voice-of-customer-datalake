/**
 * @fileoverview The playbook's "subscribe to the brief" evidence reads the person's brief preferences under the one key
 * Home's brief writes, in the request's scope (briefPreferencesScopedKey: the person and the workspace), so a subscribe
 * from Home's call to action shows on the playbook at once, with no second read.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
import { createQueryWrapper, createTestQueryClient } from '@test/query-client'
import { ACME } from '@test/workspaceFixtures'
import { DEFAULT_PREFERENCES, briefPreferencesScopedKey } from '../../../api/briefingApi'
import { useAuthStore } from '../../../store/authStore'
import { useConfigStore } from '../../../store/configStore'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { ROLES, needsEvidence } from './playbookCatalogue'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { usePlaybookFacts } = await import('./usePlaybookFacts')

const ANN = { username: 'ann', email: 'ann@example.com', groups: ['users'], sub: 'sub-ann' }

beforeEach(() => {
  useConfigStore.setState((state) => ({ config: { ...state.config, apiEndpoint: 'https://api.example.com' } }))
})

afterEach(() => {
  setCurrentWorkspace(null)
  useAuthStore.getState().logout()
})

describe("the playbook's brief evidence", () => {
  it("reads the preferences Home's brief saved for this person in this workspace (frontend-21)", () => {
    const role = ROLES.find((each) => needsEvidence(each, 'brief_subscribed')) ?? null
    setCurrentWorkspace(ACME)
    useAuthStore.getState().setUser(ANN)
    const client = createTestQueryClient({ staleTime: Infinity })
    client.setQueryData(briefPreferencesScopedKey(ANN.sub, ACME.id), { ...DEFAULT_PREFERENCES, enabled: true })

    const facts = renderHook(() => usePlaybookFacts(role), { wrapper: createQueryWrapper(client) })

    expect([role !== null, facts.result.current.briefSubscribed]).toStrictEqual([true, true])
  })
})
