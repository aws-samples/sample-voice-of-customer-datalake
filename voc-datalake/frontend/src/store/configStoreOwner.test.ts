/**
 * The browser-saved config (the header's time range and date basis, the cached brand) is each signed-in person's own
 * (since 8.00.00, store/configStore.ts): a second person on the same browser never sees or changes the first one's,
 * the shared record of earlier releases is carried into no one's, and "Reset local settings" leaves another person's
 * records alone.
 */
import { describe, expect, it, vi } from 'vitest'
import { stubLocationAssign } from '../test/location'
import { withMemoryLocalStorage } from '../test/memoryLocalStorage'

/** The browser's localStorage, kept in a map for this file. */
const saved = withMemoryLocalStorage()

const ANN = { username: 'ann', email: 'ann@example.com', groups: ['users'], sub: 'sub-ann' }
const BEN = { username: 'ben', email: 'ben@example.com', groups: ['users'], sub: 'sub-ben' }

/** The auth and config stores as a full page load of `pathname` creates them. */
async function storesAt(pathname = '/dashboard') {
  vi.resetModules()
  stubLocationAssign(pathname)
  const [{ useAuthStore }, config, storage] = await Promise.all([
    import('./authStore'), import('./configStore'), import('../workspace/workspaceStorage'),
  ])
  return { useAuthStore, ...config, ...storage }
}

/** The time range a stored record of the config holds, `undefined` when none is stored under `key`. */
function storedRange(key: string): unknown {
  const raw = saved.get(key)
  if (raw === undefined) return undefined
  const blob: unknown = JSON.parse(raw)
  if (typeof blob !== 'object' || blob === null || !('state' in blob)) return undefined
  const { state } = blob
  return typeof state === 'object' && state !== null && 'timeRange' in state ? state.timeRange : undefined
}

describe('the config of a signed-in person', () => {
  it('is saved under their own key, and the shared record of earlier releases stays as it was', async () => {
    saved.set('voc-config', JSON.stringify({ state: { timeRange: '90d' }, version: 3 }))
    const { useAuthStore, useConfigStore, configStorageKey } = await storesAt()
    useAuthStore.getState().setUser(ANN)

    expect(configStorageKey()).toBe('voc-config:u/sub-ann')
    // The shared record is not carried into Ann's: she starts at the default.
    expect(useConfigStore.getState().timeRange).toBe('14d')
    useConfigStore.getState().setTimeRange('30d')
    expect(storedRange('voc-config:u/sub-ann')).toBe('30d')
    expect(storedRange('voc-config')).toBe('90d')
  })

  it('is not seen, nor changed, by the next person who signs in on the same browser', async () => {
    const { useAuthStore, useConfigStore } = await storesAt()
    useAuthStore.getState().setUser(ANN)
    useConfigStore.getState().setTimeRange('30d')
    useConfigStore.getState().setDateBasis('review')

    useAuthStore.getState().logout()
    useAuthStore.getState().setUser(BEN)

    expect(useConfigStore.getState().timeRange).toBe('14d')
    expect(useConfigStore.getState().dateBasis).toBe('imported')
    useConfigStore.getState().setTimeRange('24h')
    expect(storedRange('voc-config:u/sub-ann')).toBe('30d')
    expect(storedRange('voc-config:u/sub-ben')).toBe('24h')
  })

  it('is back when its person signs in again, whatever another person saved meanwhile', async () => {
    const { useAuthStore, useConfigStore } = await storesAt()
    useAuthStore.getState().setUser(ANN)
    useConfigStore.getState().setTimeRange('30d')
    useAuthStore.getState().setUser(BEN)
    useConfigStore.getState().setTimeRange('24h')

    useAuthStore.getState().setUser(ANN)

    expect(useConfigStore.getState().timeRange).toBe('30d')
  })

  it("reads a page load's own person's record when the session is restored at load", async () => {
    saved.set('voc-auth', JSON.stringify({ state: { user: ANN, accessToken: 'a', idToken: 'i', isAuthenticated: true }, version: 1 }))
    saved.set('voc-config:u/sub-ann', JSON.stringify({ state: { timeRange: '48h' }, version: 3 }))
    const { useConfigStore } = await storesAt()

    expect(useConfigStore.getState().timeRange).toBe('48h')
  })

  it('takes config.json\'s API endpoint at a sign-in, over one their record saved before the API changed', async () => {
    const runtime = { apiEndpoint: 'https://new-api.example.com/v1', cognito: { userPoolId: 'p', clientId: 'c', region: 'us-east-1' } }
    vi.doMock('../runtimeConfig', async (original) => ({
      ...await original<typeof import('../runtimeConfig')>(), isConfigLoaded: () => true, getRuntimeConfig: () => runtime,
    }))
    const stale = { apiEndpoint: 'https://old-api.example.com/v1', brandName: '', brandHandles: [], hashtags: [], urlsToTrack: [], sources: {} }
    saved.set('voc-config:u/sub-ann', JSON.stringify({ state: { config: stale, timeRange: '48h' }, version: 3 }))
    try {
      const { useAuthStore, useConfigStore } = await storesAt('/login')
      useAuthStore.getState().setUser(ANN)

      await vi.waitFor(() => { expect(useConfigStore.getState().config.apiEndpoint).toBe('https://new-api.example.com/v1') })
      expect(useConfigStore.getState().timeRange).toBe('48h')
    } finally {
      vi.doUnmock('../runtimeConfig')
    }
  })

  it('is per workspace too, inside one', async () => {
    const { useAuthStore, useConfigStore, configStorageKey } = await storesAt('/workspace/acme/dashboard')
    useAuthStore.getState().setUser(ANN)
    useConfigStore.getState().setTimeRange('30d')

    expect(configStorageKey()).toBe('voc-config:w/acme:u/sub-ann')
    expect(storedRange('voc-config:w/acme:u/sub-ann')).toBe('30d')
  })
})

describe('Reset local settings with per-person records', () => {
  it("forgets this person's other records and the shared ones, never another person's", async () => {
    for (const key of ['voc-config', 'voc-config:w/acme', 'voc-config:u/sub-ann', 'voc-config:w/juniper:u/sub-ann', 'voc-config:u/sub-ben', 'voc-config:w/acme:u/sub-ben', 'voc-theme']) {
      saved.set(key, '{}')
    }
    const { forgetOtherRecords } = await storesAt('/workspace/acme/account')

    forgetOtherRecords('voc-config', 'voc-config:w/acme:u/sub-ann')

    expect([...saved.keys()].sort((a, b) => a.localeCompare(b)))
      .toStrictEqual(['voc-config:u/sub-ben', 'voc-config:w/acme:u/sub-ben', 'voc-theme'])
  })
})

describe("a deleted workspace's records", () => {
  it("are forgotten for every person, and another workspace's are kept", async () => {
    for (const key of ['voc-config:w/juniper', 'voc-config:w/juniper:u/sub-ann', 'voc-config:w/juniper:u/sub-ben', 'voc-config:w/acme:u/sub-ann']) {
      saved.set(key, '{}')
    }
    const { forgetWorkspaceRecords } = await storesAt('/workspace/juniper/workspace-settings')

    forgetWorkspaceRecords('juniper')

    expect([...saved.keys()]).toStrictEqual(['voc-config:w/acme:u/sub-ann'])
  })
})
