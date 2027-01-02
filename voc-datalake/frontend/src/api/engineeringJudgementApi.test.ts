/**
 * (7.616.00) "Use Fable for the judgement seats" client: the state read leniently field by field (an answer that is no
 * object is an error), each seat's line likewise, and the switch set with PUT `{on}`, its answer read the same way.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { engineeringJudgementApi, judgementKeys } from './engineeringJudgementApi'

const ROUTE = '/agents/engineering/judgement-fable'
const HELD = "Fable needs this account's Bedrock data retention set to aws_review"
const STATE = {
  on: true, by: 'alice', at: '2026-12-19T02:40:00+00:00',
  seats: {
    hunter: { applies: true, model: 'fable', reason: null },
    'final-go': { applies: false, model: null, reason: HELD },
  },
}

beforeEach(() => resetFetchApi())

describe('engineeringJudgementApi', () => {
  it('reads the state, each seat what turning it on does', async () => {
    routeFetchApi({ [`GET ${ROUTE}`]: () => STATE })
    await expect(engineeringJudgementApi.state()).resolves.toStrictEqual(STATE)
    expect(judgementKeys.state()).toStrictEqual(['engineering-judgement-fable'])
  })

  it('reads each field leniently: a wrong one is off, none or no seats', async () => {
    routeFetchApi({ [`GET ${ROUTE}`]: () => ({ on: 'yes', by: 7, seats: 'six' }) })
    await expect(engineeringJudgementApi.state()).resolves.toStrictEqual({ on: false, by: null, at: null, seats: {} })
  })

  it("reads a seat's line leniently: a wrong field never applies, nor names a model or a reason", async () => {
    routeFetchApi({ [`GET ${ROUTE}`]: () => ({ ...STATE, seats: { hunter: { applies: 'true', model: 5, reason: false } } }) })
    await expect(engineeringJudgementApi.state()).resolves.toMatchObject({
      seats: { hunter: { applies: false, model: null, reason: null } },
    })
  })

  it('refuses an answer that is no object at all', async () => {
    routeFetchApi({ [`GET ${ROUTE}`]: () => 'not an object' })
    await expect(engineeringJudgementApi.state()).rejects.toThrow('The judgement seats setting was unreadable')
  })

  it('sets the switch with PUT {on} and reads its answer the same way', async () => {
    routeFetchApi({ [`PUT ${ROUTE}`]: () => ({ ...STATE, on: false }) })
    await expect(engineeringJudgementApi.set(false)).resolves.toStrictEqual({ ...STATE, on: false })
    expect(fetchApi).toHaveBeenCalledWith(ROUTE, expect.objectContaining({ method: 'PUT', body: JSON.stringify({ on: false }) }))
  })

  it('refuses a set whose answer is no object at all', async () => {
    routeFetchApi({ [`PUT ${ROUTE}`]: () => null })
    await expect(engineeringJudgementApi.set(true)).rejects.toThrow('The judgement seats setting was unreadable')
  })
})
