/**
 * @fileoverview Who is signed in to the board's own pool in this tab: the store's three states, the one
 * sign-in service per board pool (none without a pool, a new one when the pool changes), and reading
 * or forgetting the cached board session.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createBoardAuth } from '../services/boardAuth'
import { fakeJwt } from '@test/fakeJwt'
import type { BoardPoolConfig } from '../runtimeConfig'
import type { SessionStorage } from '../services/boardSession'

const boardPool = vi.hoisted(() => vi.fn<() => BoardPoolConfig | null>(() => null))

vi.mock('../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../runtimeConfig')>(),
  getBoardPoolConfig: boardPool,
}))

import { getBoardAuth, restoreBoardSession, signOutOfBoard, useBoardSessionStore } from './boardSessionStore'

const POOL_A: BoardPoolConfig = { userPoolId: 'us-east-1_boardA', clientId: 'client-a', region: 'us-east-1' }
const POOL_B: BoardPoolConfig = { userPoolId: 'us-east-1_boardB', clientId: 'client-b', region: 'us-east-1' }
const LAST_USER = `CognitoIdentityServiceProvider.${POOL_A.clientId}.LastAuthUser`

/** An in-memory session store, holding a valid board session for `email` when one is given. */
function sessionStorageFor(email?: string): { storage: SessionStorage; saved: Map<string, string> } {
  const saved = new Map<string, string>()
  const storage: SessionStorage = {
    getItem: (key) => saved.get(key) ?? null,
    setItem: (key, value) => { saved.set(key, value) },
    removeItem: (key) => { saved.delete(key) },
  }
  const signedIn: Array<[string, string]> = email === undefined ? [] : [
    [LAST_USER, email],
    [`CognitoIdentityServiceProvider.${POOL_A.clientId}.${email}.idToken`, fakeJwt({ email, exp: Math.floor(Date.now() / 1000) + 3600 })],
  ]
  for (const [key, value] of signedIn) saved.set(key, value)
  return { storage, saved }
}

const boardAuthOver = (storage: SessionStorage) => createBoardAuth({ pool: POOL_A, storage, fetchImpl: vi.fn<typeof fetch>() })

/** What the board shell renders from: the store's data, without its setters. */
function shown() {
  const { status, email, landing } = useBoardSessionStore.getState()
  return { status, email, landing }
}

beforeEach(() => {
  useBoardSessionStore.setState({ status: 'unknown', email: null, landing: null })
})

describe('useBoardSessionStore', () => {
  it('starts with nobody known', () => {
    expect(shown()).toStrictEqual({ status: 'unknown', email: null, landing: null })
  })

  it.each([
    ['the board they opened', '/board/sales-requests', '/board/sales-requests'],
    ['no landing, so /board', undefined, null],
  ])('signs in with %s', (_label, landingIn, landingOut) => {
    useBoardSessionStore.getState().setSignedIn('dana@example.com', landingIn)
    expect(shown()).toStrictEqual({ status: 'signedIn', email: 'dana@example.com', landing: landingOut })
  })

  it('forgets the email and the landing on sign-out', () => {
    useBoardSessionStore.getState().setSignedIn('dana@example.com', '/board/beta')
    useBoardSessionStore.getState().setSignedOut()
    expect(shown()).toStrictEqual({ status: 'signedOut', email: null, landing: null })
  })
})

describe('getBoardAuth', () => {
  it('has no sign-in service when the deployment has no board pool', () => {
    boardPool.mockReturnValue(null)
    expect(getBoardAuth()).toBeNull()
  })

  it('keeps one service while the pool stays the same', () => {
    boardPool.mockReturnValue(POOL_A)
    const first = getBoardAuth()
    expect(first).not.toBeNull()
    expect(getBoardAuth()).toBe(first)
  })

  it('makes a new service for another pool', () => {
    boardPool.mockReturnValue(POOL_A)
    const first = getBoardAuth()
    boardPool.mockReturnValue(POOL_B)
    expect(getBoardAuth()).not.toBe(first)
  })
})

describe('restoreBoardSession', () => {
  it('reads a cached board session as signed in', async () => {
    const { storage } = sessionStorageFor('dana@example.com')
    await restoreBoardSession(boardAuthOver(storage))
    expect(shown()).toStrictEqual({ status: 'signedIn', email: 'dana@example.com', landing: null })
  })

  it('reads no cached session as signed out', async () => {
    const { storage } = sessionStorageFor()
    await restoreBoardSession(boardAuthOver(storage))
    expect(useBoardSessionStore.getState().status).toBe('signedOut')
  })
})

describe('signOutOfBoard', () => {
  it('forgets the session in this browser and marks the tab signed out', () => {
    const { storage, saved } = sessionStorageFor('dana@example.com')
    useBoardSessionStore.getState().setSignedIn('dana@example.com')
    signOutOfBoard(boardAuthOver(storage))
    expect(saved.has(LAST_USER)).toBe(false)
    expect(useBoardSessionStore.getState().status).toBe('signedOut')
  })
})
