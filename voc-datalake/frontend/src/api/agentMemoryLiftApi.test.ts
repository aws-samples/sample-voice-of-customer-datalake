/**
 * An admin's lift of a person's refusal to the engineering agents' memory (8.00.00): the address and the reason sent to
 * `POST /settings/erasure/agent-memory-lift`, the lift read back from the answer, and an answer without one refused.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { liftAgentMemoryRefusal } = await import('./agentMemoryLiftApi')

const PATH = '/settings/erasure/agent-memory-lift'
const LIFT = { tombstone_at: '2026-12-01T10:00:00Z', lifted_at: '2026-12-02T09:00:00Z', reason: 'Ticket VOC-12' }

beforeEach(() => { resetFetchApi() })

describe('liftAgentMemoryRefusal', () => {
  it('sends the address and the reason, and answers the lift the server recorded', async () => {
    routeFetchApi({ [`POST ${PATH}`]: () => ({ success: true, lift: { ...LIFT, lifted_by: 'admin-sub', person_hash: 'h' } }) })
    expect(await liftAgentMemoryRefusal('ada@example.com', 'Ticket VOC-12')).toStrictEqual(LIFT)
    expect(sentFetchApiBody(PATH, 'POST')).toStrictEqual({ email: 'ada@example.com', reason: 'Ticket VOC-12' })
  })

  it('refuses an answer that names no lift', async () => {
    routeFetchApi({ [`POST ${PATH}`]: () => ({ success: true }) })
    await expect(liftAgentMemoryRefusal('ada@example.com', 'Ticket VOC-12')).rejects.toThrow(/lift/)
  })
})
