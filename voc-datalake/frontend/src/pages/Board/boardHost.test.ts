/**
 * What a `/board` path names (owner decision D1 (a): `/board/<workspace>/<board>`, told from the deployment's boards by
 * the shape of its segments alone), where a sign-in lands, and the workspace host's calls (a fetch double).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  boardHostFor, boardLandingPath, boardLoginPath, boardPlace, boardTarget, loginTarget,
  placeWorkspace, targetBoard, targetWorkspace, workspaceAppPath,
} from './boardHost'
import type { BoardPlace } from './boardHost'
import type { BoardAuth } from '../../services/boardAuth'

/** The header a workspace's public board page names its workspace by (shared/request_workspace.py). */
const BOARD_WORKSPACE_HEADER = 'X-Board-Workspace'

vi.mock('../../lib/trustedOrigins', () => ({ isTrustedOrigin: () => true }))
vi.mock('../../api/baseUrl', () => ({ getBaseUrl: () => 'https://api.example.com/v1' }))

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('boardPlace', () => {
  it.each<[string, BoardPlace]>([
    ['/board', { kind: 'chooser' }],
    ['/board/', { kind: 'chooser' }],
    // The deployment's boards, as before.
    ['/board/sales-feature-requests', { kind: 'board', board: 'sales-feature-requests' }],
    ['/board/northwind-labs', { kind: 'board', board: 'northwind-labs' }],
    ['/board/requests/fr_0a1b', { kind: 'lookup', requestId: 'fr_0a1b' }],
    ['/board/sales-feature-requests/fr_0a1b', { kind: 'board', board: 'sales-feature-requests', requestId: 'fr_0a1b' }],
    // A workspace's public boards.
    ['/board/northwind-labs/product-ideas', { kind: 'board', workspace: 'northwind-labs', board: 'product-ideas' }],
    ['/board/northwind-labs/product-ideas/fr_0a1b', { kind: 'board', workspace: 'northwind-labs', board: 'product-ideas', requestId: 'fr_0a1b' }],
    ['/board/northwind-labs/requests/fr_0a1b', { kind: 'lookup', workspace: 'northwind-labs', requestId: 'fr_0a1b' }],
    // `requests` is a workspace slug the rule allows: with a board after it, it is that workspace's.
    ['/board/requests/product-ideas', { kind: 'board', workspace: 'requests', board: 'product-ideas' }],
    ['/board/requests/requests/fr_0a1b', { kind: 'lookup', workspace: 'requests', requestId: 'fr_0a1b' }],
  ])('%s', (pathname, place) => {
    expect(boardPlace(pathname)).toStrictEqual(place)
  })

  it.each(['/board/login', '/board/login/', '/board/login/sales', '/board/login/northwind-labs/product-ideas/fr_1'])(
    '%s is always the sign-in (a workspace slugged login has no public page)', (pathname) => {
      expect(boardPlace(pathname)).toStrictEqual({ kind: 'login' })
    },
  )

  it.each<[string, BoardPlace]>([
    // Not a workspace slug (a platform word, too short, upper case): the deployment's board with that "request".
    ['/board/admin/product-ideas', { kind: 'board', board: 'admin', requestId: 'product-ideas' }],
    ['/board/ab/product-ideas', { kind: 'board', board: 'ab', requestId: 'product-ideas' }],
    ['/board/Northwind/product-ideas', { kind: 'board', board: 'Northwind', requestId: 'product-ideas' }],
    // A reserved board slug is never a workspace's board.
    ['/board/northwind-labs/insights', { kind: 'board', board: 'northwind-labs', requestId: 'insights' }],
    ['/board/northwind-labs/requests', { kind: 'board', board: 'northwind-labs', requestId: 'requests' }],
    // A request lookup whose id is no request id keeps its lookup (which then says it is not found).
    ['/board/requests/FR-1', { kind: 'lookup', requestId: 'FR-1' }],
    // A third segment that is no request id names no request here (FeatureBoard reads the path itself).
    ['/board/northwind-labs/product-ideas/more', { kind: 'board', workspace: 'northwind-labs', board: 'product-ideas' }],
    ['/board/sales/fr_1/more', { kind: 'board', board: 'sales', requestId: 'fr_1' }],
  ])('%s keeps a meaning of before', (pathname, place) => {
    expect(boardPlace(pathname)).toStrictEqual(place)
  })

  it.each<[string, string | undefined]>([
    ['/board/northwind-labs/product-ideas', 'northwind-labs'],
    ['/board/northwind-labs/requests/fr_1', 'northwind-labs'],
    ['/board/product-ideas/fr_1', undefined],
    ['/board', undefined],
    ['/board/login', undefined],
  ])('the workspace of %s is %s', (pathname, workspace) => {
    expect(placeWorkspace(boardPlace(pathname))).toBe(workspace)
  })
})

describe('the sign-in target', () => {
  it.each<[string, string[]]>([
    ['/board/login', []],
    ['/board/login/sales', ['sales']],
    ['/board/login/sales/fr_1', ['sales', 'fr_1']],
    ['/board/login/requests/fr_1', ['requests', 'fr_1']],
    ['/board/login/northwind-labs/product-ideas', ['northwind-labs', 'product-ideas']],
    ['/board/login/northwind-labs/product-ideas/fr_1', ['northwind-labs', 'product-ideas', 'fr_1']],
    ['/board/login/northwind-labs/requests/fr_1/more', ['northwind-labs', 'requests', 'fr_1']],
  ])('loginTarget(%s)', (pathname, target) => {
    expect(loginTarget(pathname)).toStrictEqual(target)
  })

  it.each<[string, string[]]>([
    ['/board', []],
    ['/board/login/sales', []],
    ['/board/sales/fr_1', ['sales', 'fr_1']],
    ['/board/northwind-labs/product-ideas/fr_1', ['northwind-labs', 'product-ideas', 'fr_1']],
    ['/board/northwind-labs/product-ideas/fr_1/more', ['northwind-labs', 'product-ideas', 'fr_1']],
  ])('boardTarget(%s)', (pathname, target) => {
    expect(boardTarget(pathname)).toStrictEqual(target)
  })

  it('sends a signed-out visitor to the sign-in page naming the same place', () => {
    expect(boardLoginPath([])).toBe('/board/login')
    expect(boardLoginPath(boardTarget('/board/northwind-labs/product-ideas/fr_1'))).toBe('/board/login/northwind-labs/product-ideas/fr_1')
    expect(boardLoginPath(boardTarget('/board/northwind-labs/requests/fr_1'))).toBe('/board/login/northwind-labs/requests/fr_1')
  })

  it.each<[string[], string | undefined, string | undefined]>([
    [['sales'], 'sales', undefined],
    [['sales', 'fr_1'], 'sales', undefined],
    [['northwind-labs', 'product-ideas', 'fr_1'], 'product-ideas', 'northwind-labs'],
    [['requests', 'fr_1'], undefined, undefined],
    // A lookup names its workspace for the sign-up's metadata (the pending sign-in keeps it only beside a board).
    [['northwind-labs', 'requests', 'fr_1'], undefined, 'northwind-labs'],
    [[], undefined, undefined],
    [['Not A Slug'], undefined, undefined],
  ])('reads %j as board %s, workspace %s', (target, board, workspace) => {
    expect([targetBoard(target), targetWorkspace(target)]).toStrictEqual([board, workspace])
  })
})

describe('boardLandingPath', () => {
  it.each<[string[], string]>([
    [[], '/board'],
    [['sales'], '/board/sales'],
    [['sales', 'fr_1'], '/board/sales/fr_1'],
    [['sales', 'bad id!'], '/board/sales'],
    [['requests', 'fr_1'], '/board/requests/fr_1'],
    [['requests'], '/board'],
    [['northwind-labs', 'product-ideas'], '/board/northwind-labs/product-ideas'],
    [['northwind-labs', 'product-ideas', 'fr_1'], '/board/northwind-labs/product-ideas/fr_1'],
    [['northwind-labs', 'requests', 'fr_1'], '/board/northwind-labs/requests/fr_1'],
    [['northwind-labs', 'requests', 'bad id!'], '/board'],
  ])('lands %j on %s', (target, path) => {
    expect(boardLandingPath(target)).toBe(path)
  })

  // The emailed link (no target) lands on the remembered board, in its workspace when one rides along; the page's own
  // target wins over what was remembered.
  it.each<[string[], { board?: string; workspace?: string }, string]>([
    [[], { board: 'beta-board' }, '/board/beta-board'],
    [[], { board: 'product-ideas', workspace: 'northwind-labs' }, '/board/northwind-labs/product-ideas'],
    [[], { board: 'product-ideas', workspace: 'admin' }, '/board/product-ideas'],
    [[], { workspace: 'northwind-labs' }, '/board'],
    [[], { board: '../admin' }, '/board'],
    [['sales'], { board: 'product-ideas', workspace: 'northwind-labs' }, '/board/sales'],
  ])('lands %j, remembering %j, on %s', (target, remembered, path) => {
    expect(boardLandingPath(target, remembered)).toBe(path)
  })
})

describe('workspaceAppPath', () => {
  it.each<[string, string | null]>([
    ['/board/northwind-labs/product-ideas', '/workspace/northwind-labs/feature-requests/product-ideas'],
    ['/board/northwind-labs/product-ideas/fr_1', '/workspace/northwind-labs/feature-requests/product-ideas/fr_1'],
    ['/board/northwind-labs/requests/fr_1', '/workspace/northwind-labs/feature-requests/requests/fr_1'],
    ['/board/sales', null],
    ['/board/sales/fr_1', null],
    ['/board', null],
    ['/board/login/northwind-labs/product-ideas', null],
  ])('opens %s in the app at %s', (pathname, path) => {
    expect(workspaceAppPath(boardPlace(pathname))).toBe(path)
  })
})

describe('boardHostFor', () => {
  function fakeAuth(): BoardAuth {
    return {
      mode: 'email_otp',
      selfSignUp: true,
      requestCode: vi.fn<BoardAuth['requestCode']>(),
      pending: () => null,
      pendingExpiredFor: () => false,
      verifyCode: vi.fn<BoardAuth['verifyCode']>(),
      cancelPending: vi.fn(),
      getIdToken: () => Promise.resolve('board-id-token'),
      currentEmail: () => Promise.resolve('sam@example.com'),
      signOut: vi.fn(),
    }
  }

  function stubFetch() {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(new Response(JSON.stringify({ boards: [], viewer: { pool: 'board' } }))))
    vi.stubGlobal('fetch', fetchMock)
    return fetchMock
  }

  it("names the workspace on every call of a workspace's host, its cache and paths its own (filing open since 7.557.00)", async () => {
    const fetchMock = stubFetch()
    const host = boardHostFor(fakeAuth(), 'northwind-labs')
    await host.api.listBoards()
    await host.api.listRequests('product-ideas')
    const headers = fetchMock.mock.calls.map((call) => new Headers(call[1]?.headers))
    expect(headers.map((sent) => sent.get(BOARD_WORKSPACE_HEADER))).toStrictEqual(['northwind-labs', 'northwind-labs'])
    expect(headers.map((sent) => sent.get('Authorization'))).toStrictEqual(['board-id-token', 'board-id-token'])
    expect(host).toStrictEqual({ api: host.api, basePath: '/board/northwind-labs', session: 'board:northwind-labs', boardsPath: '/board' })
  })

  it("names no workspace on the deployment's host, whose cache stays apart from every workspace's", async () => {
    const fetchMock = stubFetch()
    const host = boardHostFor(fakeAuth())
    await host.api.listBoards()
    expect(new Headers(fetchMock.mock.calls[0]?.[1]?.headers).has(BOARD_WORKSPACE_HEADER)).toBe(false)
    expect(host).toStrictEqual({ api: host.api, basePath: '/board', session: 'board' })
    expect(boardHostFor(fakeAuth(), 'acme').session).not.toBe(boardHostFor(fakeAuth(), 'northwind-labs').session)
  })
})
