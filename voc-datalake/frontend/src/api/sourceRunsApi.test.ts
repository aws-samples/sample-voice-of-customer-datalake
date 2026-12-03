/**
 * @fileoverview Run now from the assistant (`POST /sources/{source}/run`): the run id the route answered, or a
 * failure when it named none (an empty id is no run anyone can find), in the place the run belongs to.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fetchApi, resetFetchApi, routeFetchApi as route } from '@test/fetchApiRoutes'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { RunNotStartedError, startSourceRun } = await import('./sourceRunsApi')

beforeEach(() => {
  resetFetchApi()
})

describe('startSourceRun', () => {
  it('answers the run id the route recorded', async () => {
    route({ 'POST /sources/app_reviews_ios/run': () => ({ success: true, message: 'ok', source: 'app_reviews_ios', execution_id: 'run_1' }) })

    await expect(startSourceRun('app_reviews_ios')).resolves.toStrictEqual({ execution_id: 'run_1' })
    expect(fetchApi).toHaveBeenCalledWith('/sources/app_reviews_ios/run', expect.objectContaining({ method: 'POST' }))
  })

  it.each([
    ['an empty execution id', { success: true, source: 'app_reviews_ios', execution_id: '' }],
    ['no execution id', { success: true, source: 'app_reviews_ios' }],
    ['an execution id that is not a string', { success: true, source: 'app_reviews_ios', execution_id: 7 }],
    ['no body', null],
  ])('throws when the answer carries no usable execution id, never answering an empty id', async (_name, answer) => {
    route({ 'POST /sources/app_reviews_ios/run': () => answer })

    const started = startSourceRun('app_reviews_ios')
    await expect(started).rejects.toBeInstanceOf(RunNotStartedError)
    await expect(started).rejects.toThrow('The app_reviews_ios import was not started: the server named no run. Try again.')
  })

  it('starts S3 import in the deployment, the only place it runs', async () => {
    route({ 'POST /sources/s3_import/run': () => ({ success: true, source: 's3_import', execution_id: 'run_s3' }) })

    await expect(startSourceRun('s3_import')).resolves.toStrictEqual({ execution_id: 'run_s3' })
    expect(fetchApi).toHaveBeenCalledWith('/sources/s3_import/run', expect.objectContaining({ method: 'POST' }), 'deployment')
  })
})
