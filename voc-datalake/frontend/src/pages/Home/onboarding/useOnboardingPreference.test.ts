/**
 * @fileoverview The onboarding preference's browser cache (useOnboardingPreference.ts): outside a workspace under
 * `voc-onboarding:<sub>`, as before; inside one under that workspace's own key (8.00.00, D8), so the checklist cached
 * in one workspace (or outside every workspace) never seeds another's first paint. The API is not configured here, so
 * the hook answers from the cache alone.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { renderHook } from '@testing-library/react'
import { createQueryWrapper } from '@test/query-client'
import { withMemoryLocalStorage } from '@test/memoryLocalStorage'
import { ACME } from '@test/workspaceFixtures'
import { DEFAULT_ONBOARDING } from '../../../api/onboardingApi'
import { useAuthStore } from '../../../store/authStore'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { useOnboardingPreference } from './useOnboardingPreference'

const saved = withMemoryLocalStorage()
const DISMISSED = JSON.stringify({ state: 'dismissed', visible: false })

/** The state the hook answers on its first render (the cache's, else the first-run default). */
function cachedState(): string {
  const { result } = renderHook(() => useOnboardingPreference(), { wrapper: createQueryWrapper() })
  return result.current.preference.state
}

beforeEach(() => {
  useAuthStore.setState({ user: { username: 'ada', email: 'ada@example.com', groups: ['users'], sub: 'sub-ada' } })
})
afterEach(() => {
  setCurrentWorkspace(null)
  useAuthStore.setState({ user: null })
})

describe('the onboarding cache', () => {
  it('outside a workspace: the per-user key, as before', () => {
    saved.set('voc-onboarding:sub-ada', DISMISSED)
    expect(cachedState()).toBe('dismissed')
  })

  it("inside a workspace: its own key, never the deployment's cache", () => {
    saved.set('voc-onboarding:sub-ada', DISMISSED)
    setCurrentWorkspace(ACME)
    expect(cachedState()).toBe(DEFAULT_ONBOARDING.state)
  })

  it("inside a workspace: reads the workspace's own cached answer", () => {
    saved.set(`voc-onboarding:sub-ada:${ACME.id}`, DISMISSED)
    setCurrentWorkspace(ACME)
    expect(cachedState()).toBe('dismissed')
  })
})
