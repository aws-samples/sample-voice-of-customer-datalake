/**
 * @fileoverview A person's curation of the engineering agents (8.00.00, G204): the agent memory panel (its drafts
 * first, an approval of the version shown, the retention pass previewed before it is applied), the cross-run Learn
 * panel (the record labelled as model text, no record yet, a hand start) and a held run's caps raised (with a reason).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { AgentMemoryPanel } = await import('./AgentMemoryPanel')
const { CrossRunLearnPanel } = await import('./RunWorkspace/CrossRunLearnPanel')
const { RunCapsRaise } = await import('./RunWorkspace/RunCapsRaise')

const MEMORY = '/agents/engineering/memory/storefront'
const memory = (fields: Record<string, unknown>) => ({
  memory_id: 'amem_0000000000000001', scope: 'repository', role: null, subject: 'test runner', kind: 'convention',
  status: 'active', latest_version: 1, approved_version: 1, statement: 'Tests run in a container.',
  latest_statement: 'Tests run in a container.', confidence: 1, review_by: '2027-03-01', confirmations: 0, revision: 1,
  created_at: '2026-11-01T09:00:00Z', updated_at: '2026-11-01T09:00:00Z', due: '', ...fields,
})
const DRAFT = memory({ memory_id: 'amem_0000000000000002', status: 'proposed', approved_version: 0, statement: '',
  latest_statement: 'Reviewers want one commit per fix.', review_by: null, due: 'unapproved_draft' })

beforeEach(() => { resetFetchApi() })

describe('the agent memory panel', () => {
  const listing = { connection: 'storefront', scopes: [{ scope: 'repository', role: null, memories: [memory({}), DRAFT] }], pending: 1 }

  it('shows the drafts waiting and approves the version shown', async () => {
    routeFetchApi({
      [`GET ${MEMORY}`]: () => listing,
      [`POST ${MEMORY}/amem_0000000000000002/approve`]: () => ({ connection: 'storefront', memory: { ...DRAFT, status: 'active', approved_version: 1 } }),
    })
    renderWithQueryClient(<AgentMemoryPanel connection="storefront" />)
    expect(await screen.findByText('1 waiting for review')).toBeInTheDocument()
    expect(screen.getByText('Never approved')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Approve version 1' }))
    expect(sentFetchApiBody(`${MEMORY}/amem_0000000000000002/approve`, 'POST')).toStrictEqual({ scope: 'repository', version: 1 })
  })

  it('previews the retention pass and applies it only once confirmed', async () => {
    routeFetchApi({
      [`GET ${MEMORY}`]: () => listing,
      [`POST ${MEMORY}/retention`]: (body) => {
        const apply = typeof body === 'object' && body !== null && 'apply' in body && body.apply === true
        return { apply, due: [DRAFT], hidden: apply ? [DRAFT.memory_id] : [], more: false }
      },
    })
    renderWithQueryClient(<AgentMemoryPanel connection="storefront" />)
    await userEvent.click(await screen.findByRole('button', { name: 'Hide what is past review…' }))
    const dialog = await screen.findByRole('dialog', { name: 'Hide these memories?' })
    expect(within(dialog).getByText(/Reviewers want one commit per fix\./)).toBeInTheDocument()
    expect(sentFetchApiBody(`${MEMORY}/retention`, 'POST')).toStrictEqual({ apply: false })
    await userEvent.click(within(dialog).getByRole('button', { name: 'Hide them' }))
    expect(await screen.findByText('Hidden: 1. Restore any of them here.')).toBeInTheDocument()
  })

  it('reads nothing for the shared skills, which hold no memory', () => {
    renderWithQueryClient(<AgentMemoryPanel connection="" />)
    expect(screen.queryByRole('heading', { name: 'Agent memory' })).not.toBeInTheDocument()
  })
})

describe('the cross-run Learn panel', () => {
  const FLOW = 'wf_7c2d9e41a0b3'
  const record = {
    flow: FLOW, week: '2026-W51', weeks: ['2026-W51'], label: 'model text: written by Learn\'s model',
    record: { written_at: '2026-12-21T06:00:00Z', analysis: { outcome: 'analysed', convergence: 'The runs converge.', failures: [] },
      proposals: { lessons: [{ role: 'fixer', statement: 'Test the last page.' }], coach: [] },
      spend: { cost_usd: '0.04', cap_usd: '5.00' } },
  }

  it('shows the record labelled as model text and starts this week\'s pass by hand', async () => {
    routeFetchApi({
      [`GET /agents/engineering/learn?flow=${FLOW}`]: () => record,
      'POST /agents/engineering/learn': () => ({ flow: FLOW, week: '2026-W52', status: 'asked' }),
    })
    renderWithQueryClient(<CrossRunLearnPanel flow={FLOW} name="Fix the paging bugs" />)
    expect(await screen.findByText("model text: written by Learn's model")).toBeInTheDocument()
    expect(screen.getByText('Lesson for fixer: Test the last page.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: "Run this week's Learn now" }))
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: "Run this week's Learn now" }))
    expect(await screen.findByText('Started for 2026-W52. The record appears here when the pass ends.')).toBeInTheDocument()
    expect(sentFetchApiBody('/agents/engineering/learn', 'POST')).toStrictEqual({ flow: FLOW })
  })

  it('says a flow has no record yet rather than that the read failed', async () => {
    routeFetchApi({}, { missStatus: 404 })
    renderWithQueryClient(<CrossRunLearnPanel flow={FLOW} name="Fix the paging bugs" />)
    expect(await screen.findByText('No weekly record of this flow yet.')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

describe('a held run\'s caps', () => {
  const RUN = '01JDA7K3M9Q2R5T8V0W4X6Y1Z3'

  it('raises the cost cap with the person\'s reason, and asks for one first', async () => {
    routeFetchApi({
      [`POST /agents/engineering/${RUN}/caps`]: () => ({ caps: { max_cost_usd: 40, max_tokens: null }, was: { max_cost_usd: 25, max_tokens: null },
        ceiling: { max_cost_usd: 50, max_tokens: 10_000_000 } }),
    })
    renderWithQueryClient(<RunCapsRaise runId={RUN} spent={25} cap={25} />)
    expect(screen.getByText('Spent $25.00 of its $25.00 cap.')).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('New cost cap (USD)'), '40')
    const send = screen.getByRole('button', { name: 'Raise the caps' })
    expect(send).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Why (kept with the raise)'), 'More room for the fix.')
    await userEvent.click(send)
    expect(await screen.findByText(/the cost cap is \$40\.00 now/)).toBeInTheDocument()
    expect(sentFetchApiBody(`/agents/engineering/${RUN}/caps`, 'POST')).toStrictEqual({ reason: 'More room for the fix.', max_cost_usd: 40 })
  })

  it('holds Send while a typed cap does not read as one, never sending the other alone (frontend-15)', async () => {
    renderWithQueryClient(<RunCapsRaise runId={RUN} spent={25} cap={25} />)
    await userEvent.type(screen.getByLabelText('New cost cap (USD)'), '40')
    await userEvent.type(screen.getByLabelText('New token cap'), '2,000,000')
    await userEvent.type(screen.getByLabelText('Why (kept with the raise)'), 'More room for the fix.')
    expect(screen.getByRole('button', { name: 'Raise the caps' })).toBeDisabled()
  })
})
