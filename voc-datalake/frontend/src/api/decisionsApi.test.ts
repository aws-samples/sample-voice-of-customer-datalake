/**
 * @fileoverview Decision record writes (`/projects/{id}/decisions*`): a create posts the fields and answers the
 * saved document, an edit puts them with the revision it was read at, an unreadable answer reads as no document,
 * and "Pursue" answers the PR/FAQ job it started (an answer without a job id is refused).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { ZodError } from 'zod'
import { resetFetchApi, routeFetchApi as route, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { DecisionInput } from './decisionsApi'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { decisionsApi } = await import('./decisionsApi')

const INPUT: DecisionInput = {
  title: 'Quiet hours for Example Air',
  verdict: 'pursue',
  rationale: 'Many reviews ask for it.',
  success_metric: 'Fewer complaints',
  kill_criterion: 'No change in a month',
  evidence: { feedback_ids: ['fb_1'], document_ids: ['prd_1'] },
  review_by: '2027-01-31',
  launched_at: null,
}

const SAVED = {
  document: { document_id: 'dec 1', document_type: 'decision', title: INPUT.title, content: '', created_at: '2026-12-01' },
}

beforeEach(() => {
  resetFetchApi()
})

describe('createDecision', () => {
  it('posts the decision and answers the saved document', async () => {
    route({ 'POST /projects/proj_1/decisions': () => SAVED })

    const document = await decisionsApi.createDecision('proj_1', INPUT)

    expect(sentFetchApiBody('/projects/proj_1/decisions', 'POST')).toStrictEqual(INPUT)
    expect(document?.document_id).toBe('dec 1')
    expect(document?.document_type).toBe('decision')
  })

  it.each([
    ['no document', { success: true }],
    ['an unreadable document', { document: { title: 'no id' } }],
    ['no object at all', 'saved'],
  ])('answers null for %s', async (_label, answer) => {
    route({ 'POST /projects/proj_1/decisions': () => answer })

    await expect(decisionsApi.createDecision('proj_1', INPUT)).resolves.toBeNull()
  })
})

describe('updateDecision', () => {
  it('puts the fields with the revision it was read at, on the encoded document path', async () => {
    route({ 'PUT /projects/proj_1/decisions/dec%201': () => SAVED })

    const document = await decisionsApi.updateDecision('proj_1', 'dec 1', INPUT, 3)

    expect(sentFetchApiBody('/projects/proj_1/decisions/dec%201', 'PUT')).toStrictEqual({ ...INPUT, expected_revision: 3 })
    expect(document?.title).toBe(INPUT.title)
  })
})

describe('pursueDecision', () => {
  it('starts the PR/FAQ in the chosen language and answers its job id', async () => {
    route({ 'POST /projects/proj_1/decisions/dec%201/pursue': () => ({ job_id: 'job_9', status: 'pending' }) })

    const jobId = await decisionsApi.pursueDecision('proj_1', 'dec 1', 'es')

    expect(sentFetchApiBody('/projects/proj_1/decisions/dec%201/pursue', 'POST')).toStrictEqual({ response_language: 'es' })
    expect(jobId).toBe('job_9')
  })

  it('refuses an answer without a job id', async () => {
    route({ 'POST /projects/proj_1/decisions/dec%201/pursue': () => ({ job_id: '' }) })

    await expect(decisionsApi.pursueDecision('proj_1', 'dec 1', 'en')).rejects.toThrow(ZodError)
  })
})
