/**
 * An admin's resolution of an erasure job's participants part (8.00.00): the reason sent to
 * `POST /settings/erasure/{job_id}/resolve-participants` in the job's own scope, the resolution read back, and an
 * answer without one refused.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fetchApi, resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { resolveErasureParticipants } = await import('./erasureResolutionApi')

const PATH = '/settings/erasure/er%201/resolve-participants'
const RESOLUTION = { by: 'admin-sub', at: '2026-12-02T09:00:00Z', reason: 'Mended by hand, ticket VOC-7' }

beforeEach(() => { resetFetchApi() })

describe('resolveErasureParticipants', () => {
  it("sends the reason for the job, encoded, in the workspace's scope by default, and answers the resolution", async () => {
    routeFetchApi({ [`POST ${PATH}`]: () => ({ success: true, job_id: 'er 1', participants_resolution: RESOLUTION }) })
    expect(await resolveErasureParticipants('er 1', RESOLUTION.reason)).toStrictEqual(RESOLUTION)
    expect(sentFetchApiBody(PATH, 'POST')).toStrictEqual({ reason: RESOLUTION.reason })
    expect(fetchApi.mock.calls.map((call) => call[2])).toStrictEqual(['workspace'])
  })

  it("resolves a deployment's job as a deployment-wide request", async () => {
    routeFetchApi({ [`POST ${PATH}`]: () => ({ participants_resolution: RESOLUTION }) })
    await resolveErasureParticipants('er 1', RESOLUTION.reason, 'deployment')
    expect(fetchApi.mock.calls.map((call) => call[2])).toStrictEqual(['deployment'])
  })

  it('refuses an answer that names no resolution', async () => {
    routeFetchApi({ [`POST ${PATH}`]: () => ({ success: true, job_id: 'er 1' }) })
    await expect(resolveErasureParticipants('er 1', RESOLUTION.reason)).rejects.toThrow(/participants_resolution/)
  })
})
