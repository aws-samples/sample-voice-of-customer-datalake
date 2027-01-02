/**
 * @fileoverview Who approved a knowledge pack version and who decided a tenets version, by name (7.182.00), never
 * by the person's account id alone. The routes answer the name the user pool holds now
 * (`approved_by_name`, `decided_by_name`, read at answer time, never stored); with none (an unknown or erased person, a
 * failed look-up, an answer from before) the line falls back to the sub, never to nothing.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { KnowledgeReview } = await import('./KnowledgeReview')
const { TenetsReview } = await import('./TenetsReview')

const SUB = '11111111-1111-4111-8111-111111111111'
const AT = '2026-11-16T10:00:00Z'
const KNOWLEDGE = '/agents/engineering/knowledge/storefront'
const TENETS = '/agents/engineering/tenets/storefront'

const pack = (name?: string | null) => ({ package: '.', version: 1, status: 'approved', author: 'understander-1',
  author_kind: 'agent', built_from: 'a'.repeat(40), created_at: '2026-11-16T09:00:00Z', approved_by: SUB, approved_at: AT,
  ...(name === undefined ? {} : { approved_by_name: name }) })
const tenets = (name?: string | null) => ({ version: 1, status: 'accepted', current: true, ids: [], author: 'understander-1',
  author_kind: 'agent', run_id: null, base_version: 0, created_at: '2026-11-16T09:00:00Z', decided_by: SUB, decided_at: AT,
  reason: null, record: { summary: 'What we value.', tenets: [] }, ...(name === undefined ? {} : { decided_by_name: name }) })

function renderBoth(name?: string | null) {
  routeFetchApi({
    [`GET ${KNOWLEDGE}`]: () => ({ connection: 'storefront', rendering: null,
      packages: [{ package: '.', segment: '=2E', approved_version: 1, versions: [pack(name)] }] }),
    [`GET ${KNOWLEDGE}/%3D2E/versions/1`]: () => ({ connection: 'storefront', version: pack(name), documents: {} }),
    [`GET ${TENETS}`]: () => ({ connection: 'storefront', versions: [tenets(name)],
      head: { versions: 1, accepted_version: 1, accepted_ids: [], accepted_by: SUB, accepted_at: AT } }),
    [`GET ${TENETS}/versions/1`]: () => ({ connection: 'storefront', version: tenets(name), log: [] }),
  }, { missStatus: 500 })
  renderWithQueryClient(<TestRouter><KnowledgeReview connection="storefront" /><TenetsReview connection="storefront" /></TestRouter>)
}

beforeEach(() => { resetFetchApi() })

describe('who approved and who decided', () => {
  it('are named as the user pool names them', async () => {
    renderBoth('Ada Example')
    expect(await screen.findByText(/^Approved by Ada Example, /)).toBeInTheDocument()
    expect(await screen.findByText(/^Decided by Ada Example, /)).toBeInTheDocument()
    expect(screen.queryByText(new RegExp(SUB))).toBeNull()
  })

  it.each([['no name known', null], ['an answer from before the names', undefined]])(
    'fall back to the sub with %s', async (_case, name) => {
      renderBoth(name)
      expect(await screen.findByText(new RegExp(`^Approved by ${SUB}, `))).toBeInTheDocument()
      expect(await screen.findByText(new RegExp(`^Decided by ${SUB}, `))).toBeInTheDocument()
    })
})
