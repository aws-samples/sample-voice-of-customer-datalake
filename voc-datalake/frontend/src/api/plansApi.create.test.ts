/**
 * Approving a plan (8.00.00, G183): `POST /agents/plans` carries the page context its steps run in (`env`: the
 * window, reply language and date basis) beside the plan and the conversation, and leaves out what it was not given.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { planSchema } from '@stream/assistant/plan/schema'
import { planEnvironment } from '../assistant/approvals/planEnvironment'
import type { PlanEnvironment } from './plansApi'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { plansApi } = await import('./plansApi')

const PATH = '/agents/plans'
const PLAN = planSchema.parse({
  schema: 'voc-plan/1',
  goal: 'Make a project',
  steps: [{ id: 's1', pack: 'core', kind: 'write', title: 'Create a project', write: { tool: 'create_project', args: { name: 'P' } } }],
})

beforeEach(() => {
  resetFetchApi()
  routeFetchApi({ [`POST ${PATH}`]: () => ({ plan_id: 'pl_a1b2c3d4e5f6', status: 'approved' }) })
})

describe('plansApi.create', () => {
  it('sends the page context with the plan and the conversation', async () => {
    const env: PlanEnvironment = { days: 90, response_language: 'pt-BR', date_basis: 'review' }
    expect(await plansApi.create(PLAN, 'conv_1', env)).toStrictEqual({ plan_id: 'pl_a1b2c3d4e5f6', status: 'approved' })
    expect(sentFetchApiBody(PATH, 'POST')).toStrictEqual({ plan: PLAN, conversation_id: 'conv_1', env })
  })

  it('sends neither an empty context nor an absent conversation', async () => {
    await plansApi.create(PLAN, undefined, {})
    expect(sentFetchApiBody(PATH, 'POST')).toStrictEqual({ plan: PLAN })
  })
})

describe('planEnvironment', () => {
  it('takes the card’s window and language and the page’s date basis', () => {
    expect(planEnvironment({ days: 30, responseLanguage: 'es' }, 'review'))
      .toStrictEqual({ days: 30, response_language: 'es', date_basis: 'review' })
  })

  it('leaves out a value the server would refuse, so the step falls back to its default', () => {
    expect(planEnvironment({ days: 10_000, responseLanguage: 'cimode' }, 'imported')).toStrictEqual({ date_basis: 'imported' })
    expect(planEnvironment({ days: 1.5, responseLanguage: 'EN' }, 'imported')).toStrictEqual({ date_basis: 'imported' })
  })
})
