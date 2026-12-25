/**
 * (7.615.00) The engineering agents' Kiro key client: the state read leniently field by field (an answer that is no
 * object is an error), the key stored write-only and removed, Refresh models asked with an empty body, and the key's
 * shape as the server checks it.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { engineeringKiroApi, KIRO_KEY, kiroKeys } from './engineeringKiroApi'

const STATE = {
  set: true, last4: 'ests', stored_at: '2026-12-18T05:00:00+00:00', stored_by: 'alice', removed_at: null,
  removed_by: null, listed_at: '2026-12-18T05:01:00+00:00', models: ['claude-opus-5.5'], unread: null, under_way: false,
}
/** A stand-in key: plain words, of a key's shape. */
const KEY = 'kiro-placeholder-for-tests'

beforeEach(() => resetFetchApi())

describe('engineeringKiroApi', () => {
  it('reads the state', async () => {
    routeFetchApi({ 'GET /agents/engineering/kiro': () => STATE })
    await expect(engineeringKiroApi.state()).resolves.toStrictEqual(STATE)
  })

  it('reads each field leniently: a wrong one is its empty value', async () => {
    routeFetchApi({ 'GET /agents/engineering/kiro': () => ({ set: 'yes', models: 'one', under_way: 1, last4: 7 }) })
    await expect(engineeringKiroApi.state()).resolves.toStrictEqual({
      set: false, last4: null, stored_at: null, stored_by: null, removed_at: null, removed_by: null, listed_at: null,
      models: [], unread: null, under_way: false,
    })
  })

  it('refuses an answer that is no object at all', async () => {
    routeFetchApi({ 'GET /agents/engineering/kiro': () => 'not an object' })
    await expect(engineeringKiroApi.state()).rejects.toThrow('The Kiro key answer was unreadable')
  })

  it('stores the key with PUT, write-only, and removes it with DELETE', async () => {
    routeFetchApi({ 'PUT /agents/engineering/kiro-key': () => STATE, 'DELETE /agents/engineering/kiro-key': () => ({ ...STATE, set: false }) })
    await expect(engineeringKiroApi.store(KEY)).resolves.toStrictEqual(STATE)
    await expect(engineeringKiroApi.remove()).resolves.toMatchObject({ set: false })
    expect(fetchApi).toHaveBeenCalledWith('/agents/engineering/kiro-key', expect.objectContaining({
      method: 'PUT', body: JSON.stringify({ key: KEY }),
    }))
    expect(fetchApi).toHaveBeenCalledWith('/agents/engineering/kiro-key', expect.objectContaining({ method: 'DELETE' }))
  })

  it('asks for a refresh with POST and an empty body', async () => {
    routeFetchApi({ 'POST /agents/engineering/kiro/refresh': () => ({ listing: { status: 'started' } }) })
    await expect(engineeringKiroApi.refresh()).resolves.toBeUndefined()
    expect(fetchApi).toHaveBeenCalledWith('/agents/engineering/kiro/refresh', expect.objectContaining({
      method: 'POST', body: JSON.stringify({}),
    }))
  })

  it('holds a key to its shape, as the server does: 16 to 4096 printable characters, no space', () => {
    expect([KIRO_KEY.test(KEY), KIRO_KEY.test('short'), KIRO_KEY.test('has a space in it, ok'), KIRO_KEY.test('k'.repeat(4097))])
      .toStrictEqual([true, false, false, false])
    expect(kiroKeys.state()).toStrictEqual(['engineering-kiro'])
  })
})
