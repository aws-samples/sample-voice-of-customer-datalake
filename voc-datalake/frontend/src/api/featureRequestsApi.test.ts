/**
 * The feature-request client: lenient normalizers and the board transport.
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { ApiError, AuthError } from '../lib/errors'
import {
  appFeatureRequestsApi, boardTransport, createFeatureRequestsApi, deploymentFeatureRequestsApi, normalizeRequestDetail,
  normalizeRequestList,
} from './featureRequestsApi'
import { setCurrentWorkspace } from '../workspace/currentWorkspace'
import { ACME } from '../test/workspaceFixtures'

/** Whether the mocked origin check trusts the API's origin (a test flips it; every other test trusts it), and the URLs
 *  it was asked about (the request's own, never another). */
const origin = vi.hoisted(() => {
  const asked: string[] = []
  return { trusted: true, asked }
})
vi.mock('../lib/trustedOrigins', () => ({
  isTrustedOrigin: (url: string) => {
    origin.asked.push(url)
    return origin.trusted
  },
}))
vi.mock('./baseUrl', () => ({ getBaseUrl: () => 'https://api.example.com/v1' }))
vi.mock('./client', () => ({
  fetchApi: vi.fn(),
  apiErrorFor: (response: Response) => Promise.resolve(new ApiError(response.status, 'Only an admin can do that')),
}))

const REQUEST = {
  request_id: 'fr_1', title: 'SSO for Acme', description: 'SAML', status: 'planned',
  reporter_email: 'dana@example.com', reporter_name: 'Dana', created_at: '2026-10-01T00:00:00Z', updated_at: '2026-10-02T00:00:00Z',
  totals: { supporters: 2, customers: 2, committed_usd: 50000, at_risk_usd: 120000 },
}

afterEach(() => {
  vi.unstubAllGlobals()
  origin.trusted = true
  origin.asked.length = 0
})

describe('feature-request normalizers', () => {
  it('reads a list response with its viewer', () => {
    const result = normalizeRequestList({ requests: [REQUEST], viewer: { email: 'dana@example.com', name: 'Dana', is_admin: true, pool: 'app' } })
    expect(result.requests).toHaveLength(1)
    expect(result.viewer).toStrictEqual({ email: 'dana@example.com', name: 'Dana', is_admin: true, pool: 'app' })
  })

  it('drops a row without an id but keeps the others', () => {
    const result = normalizeRequestList({ requests: [{ title: 'no id' }, REQUEST], viewer: {} })
    expect(result.requests.map((request) => request.request_id)).toStrictEqual(['fr_1'])
  })

  it('never reads an unreadable viewer as an admin', () => {
    const result = normalizeRequestList({ requests: [], viewer: 'junk' })
    expect(result.viewer).toStrictEqual({ email: '', name: '', is_admin: false, pool: 'board' })
  })

  it('keeps any status key for its board to read, a missing one as new, and junk totals as zero', () => {
    const [request, bare] = normalizeRequestList({ requests: [
      { ...REQUEST, status: 'archived', totals: { supporters: '3', committed_usd: -5, at_risk_usd: null } },
      { ...REQUEST, request_id: 'fr_2', status: 7 },
    ] }).requests
    expect(request?.status).toBe('archived')
    expect(bare?.status).toBe('new')
    expect(request?.totals).toStrictEqual({ supporters: 3, customers: 0, committed_usd: 0, at_risk_usd: 0 })
  })

  it('reads an empty or non-object list body as no requests', () => {
    expect(normalizeRequestList(null).requests).toStrictEqual([])
  })

  it('reads supports, with an unknown impact as none and optional fields absent', () => {
    const detail = normalizeRequestDetail({
      request: REQUEST,
      supports: [{ support_id: 'sup_1', email: 'lee@example.com', name: 'Lee', customer: 'Example Air', impact: 'maybe', amount_usd: '25000', deal: '' }],
    })
    expect(detail.supports[0]).toMatchObject({ impact: 'none', amount_usd: 25000, is_reporter: false })
    expect(detail.supports[0]?.deal).toBeUndefined()
  })
})

describe('the board transport', () => {
  function stubFetch(...responses: Response[]) {
    const fetchMock = vi.fn<typeof fetch>()
    for (const response of responses) fetchMock.mockResolvedValueOnce(response)
    vi.stubGlobal('fetch', fetchMock)
    return fetchMock
  }

  it('sends the board token and parses the answer', async () => {
    const fetchMock = stubFetch(new Response(JSON.stringify({ requests: [REQUEST], viewer: { pool: 'board' } })))
    const api = createFeatureRequestsApi(boardTransport(() => Promise.resolve('board-id-token')))

    const result = await api.listRequests()

    expect(result.requests).toHaveLength(1)
    expect(fetchMock.mock.calls[0]?.[0]).toBe('https://api.example.com/v1/feature-requests')
    expect(new Headers(fetchMock.mock.calls[0]?.[1]?.headers).get('Authorization')).toBe('board-id-token')
  })

  it("sends a workspace's public board header, as the token, only to a trusted origin (7.536.00)", async () => {
    const fetchMock = stubFetch(new Response(JSON.stringify({ requests: [], viewer: {} })), new Response(JSON.stringify({ requests: [], viewer: {} })))
    const api = createFeatureRequestsApi(boardTransport(() => Promise.resolve('board-id-token'), { 'X-Board-Workspace': 'northwind-labs' }))

    await api.listRequests()
    origin.trusted = false
    await api.listRequests()

    const sent = fetchMock.mock.calls.map((call) => new Headers(call[1]?.headers))
    expect(sent.map((headers) => headers.get('X-Board-Workspace'))).toStrictEqual(['northwind-labs', null])
    expect(sent.map((headers) => headers.get('Authorization'))).toStrictEqual(['board-id-token', null])
    // The check is asked about each request's own URL, never the page's or the base alone.
    expect(origin.asked).toStrictEqual(['https://api.example.com/v1/feature-requests', 'https://api.example.com/v1/feature-requests'])
  })

  it('names the current workspace like the app client does, and none outside one', async () => {
    const fetchMock = stubFetch(new Response(JSON.stringify({ requests: [], viewer: {} })), new Response(JSON.stringify({ requests: [], viewer: {} })))
    const api = createFeatureRequestsApi(boardTransport(() => Promise.resolve('board-id-token')))

    setCurrentWorkspace(ACME)
    await api.listRequests()
    setCurrentWorkspace(null)
    await api.listRequests()

    expect(fetchMock.mock.calls.map((call) => new Headers(call[1]?.headers).get('X-Workspace-Id')))
      .toStrictEqual([ACME.id, null])
  })

  it('refreshes once on 401 and retries with the new token', async () => {
    const fetchMock = stubFetch(new Response('{}', { status: 401 }), new Response(JSON.stringify({ requests: [], viewer: {} })))
    const getToken = vi.fn((force: boolean) => Promise.resolve(force ? 'fresh' : 'stale'))
    const api = createFeatureRequestsApi(boardTransport(getToken))

    await api.listRequests()

    expect(getToken.mock.calls).toStrictEqual([[false], [true]])
    expect(new Headers(fetchMock.mock.calls[1]?.[1]?.headers).get('Authorization')).toBe('fresh')
  })

  it('reports a session that stays refused as an AuthError', async () => {
    stubFetch(new Response('{}', { status: 401 }), new Response('{}', { status: 401 }))
    const api = createFeatureRequestsApi(boardTransport(() => Promise.resolve(null)))
    await expect(api.listRequests()).rejects.toBeInstanceOf(AuthError)
  })

  it('reports a refusal with the status and the server reason', async () => {
    stubFetch(new Response(JSON.stringify({ success: false, message: 'Only an admin can do that' }), { status: 403 }))
    const api = createFeatureRequestsApi(boardTransport(() => Promise.resolve('t')))
    await expect(api.setStatus('fr_1', 'planned')).rejects.toMatchObject({ status: 403, message: 'Only an admin can do that' })
  })
})

describe('the deployment board API (7.455.00)', () => {
  it('asks for the deployment’s boards, never the workspace’s, from inside a workspace', async () => {
    const { fetchApi } = await import('./client')
    vi.mocked(fetchApi).mockResolvedValue({ boards: [], viewer: {} })
    setCurrentWorkspace(ACME)
    try {
      await deploymentFeatureRequestsApi.listBoards()
      expect(fetchApi).toHaveBeenCalledWith('/feature-requests/boards', undefined, 'deployment')
      vi.mocked(fetchApi).mockClear()
      await appFeatureRequestsApi.listBoards()
      expect(vi.mocked(fetchApi).mock.calls[0]?.[2]).toBeUndefined()
    } finally {
      setCurrentWorkspace(null)
    }
  })
})
