/**
 * @fileoverview Project → Validate (7.68.00): editors only (its results quote testers); the criteria saved with the
 * revision the editor loaded; the results judged on real testers with the personas' figure beside them, labelled
 * synthetic; a newer prototype version without the card is said; saving the card forgets the one framed prototypes
 * were handed; Create decision once a report exists, prefilled from it.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { prototypeCardKeys } from '../../../components/PrototypePins/usePinBridge'
import { makeDocument } from '../project-detail-fixtures'
import ValidationTab from './ValidationTab'
import type { ValidationView } from '../../../api/validationApi'

const api = vi.hoisted(() => ({
  get: vi.fn(), saveCriteria: vi.fn(), extractCriteria: vi.fn(), writePlan: vi.fn(), runSynthetic: vi.fn(),
  saveCard: vi.fn(), writeReport: vi.fn(),
}))
vi.mock('../../../api/validationApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../../api/validationApi')>(), validationApi: api,
}))

const BLOCK: ValidationView['validation'] = {
  criteria: [{ id: 'c00aa11', text: 'Paying is quick', target: 4.5 }], tasks: [{ id: 't00aa11', text: 'Pay' }],
  prd_document_id: 'prd_1', prototype_document_id: 'proto_1', plan_document_id: null, run_document_id: 'doc_run',
  report_document_id: null, form_id: 'pf_0123456789abcdef', form_open: true, form_language: 'en',
  card_in_prototype: true,
  revision: 3, updated_at: null,
}

function view(overrides: Partial<ValidationView> = {}): ValidationView {
  return {
    validation: BLOCK,
    form: { form_id: 'pf_0123456789abcdef', revision: 2, open: true, questions: 4, has_responses: true, stale: false,
            newer_version: null },
    synthetic: { synthetic: true, document_id: 'doc_run', created_at: '2026-11-20T10:00:00Z', personas: 3 },
    real: { responses: 2, last_response_at: null, ces: { n: 2, average: 6, score: 100 },
      missing: [{ text: 'An export button', at: null, response_id: 'f1' }] },
    criteria: [{ id: 'c00aa11', text: 'Paying is quick', target: 4.5, target_set: true, real: { n: 2, average: 5 },
      outcome: 'not_enough_data', synthetic: { synthetic: true, n: 3, average: 5, reading: 'likely_met' } }],
    tasks: [{ id: 't00aa11', text: 'Pay', real: { n: 2, yes: 2, no: 0, rate: 1 },
      synthetic: { synthetic: true, completed: 3, struggled: 0, failed: 0, n: 3 } }],
    decision_prefill: { title: 'Decide', verdict: 'park', rationale: 'r', success_metric: 'Paying is quick',
      evidence: { document_ids: [], feedback_ids: ['f1'] } },
    methodology: undefined,
    ...overrides,
  }
}

const PROTOTYPE = makeDocument({ document_id: 'proto_1', document_type: 'prototype', title: 'Checkout' })

function renderTab(canEdit = true, client = createTestQueryClient()) {
  renderWithQueryClient(
    <MemoryRouter>
      <ValidationTab projectId="proj_1" canEdit={canEdit} documents={[PROTOTYPE]} onSelectDoc={vi.fn()} />
    </MemoryRouter>,
    client,
  )
}

beforeEach(() => {
  Object.values(api).forEach((mock) => { mock.mockReset() })
  api.get.mockResolvedValue(view())
})

describe('the Validate tab', () => {
  it('is for editors: a viewer is told why and nothing is read', () => {
    renderTab(false)
    expect(screen.getByText(/Only the project's editors can open the validation/)).toBeInTheDocument()
    expect(api.get).not.toHaveBeenCalled()
  })

  it('judges each criterion on real testers, the personas beside it labelled synthetic', async () => {
    renderTab()
    await screen.findByRole('cell', { name: 'Paying is quick' })
    const row = screen.getByRole('row', { name: /Paying is quick/ })
    expect(within(row).getByText('Not enough data')).toBeInTheDocument()
    expect(within(row).getByTestId('synthetic-figure')).toHaveTextContent('5 of 5 (3)Synthetic')
    expect(screen.getByText('“An export button”')).toBeInTheDocument()
  })

  it('saves the criteria with the revision it loaded', async () => {
    api.saveCriteria.mockResolvedValue(BLOCK)
    renderTab()
    const user = userEvent.setup()
    const text = await screen.findByRole('textbox', { name: 'Criterion 1' })
    await user.clear(text)
    await user.type(text, 'Paying takes a minute')
    await user.click(screen.getByRole('button', { name: 'Save criteria' }))
    expect(api.saveCriteria).toHaveBeenCalledWith('proj_1', [{ id: 'c00aa11', text: 'Paying takes a minute', target: 4.5 }], 3)
  })

  it('edits the rows (a target, a removed and an added criterion) before they are saved', async () => {
    api.saveCriteria.mockResolvedValue(BLOCK)
    renderTab()
    const user = userEvent.setup()
    const target = await screen.findByRole('spinbutton', { name: 'Target of 5 1' })
    await user.clear(target)
    await user.type(target, '4')
    await user.click(screen.getByRole('button', { name: 'Add a criterion' }))
    await user.type(screen.getByRole('textbox', { name: 'Criterion 2' }), 'Testers find the export')
    await user.click(screen.getByRole('button', { name: 'Remove criterion 1' }))
    await user.click(screen.getByRole('button', { name: 'Save criteria' }))
    expect(api.saveCriteria).toHaveBeenCalledWith('proj_1', [{ text: 'Testers find the export' }], 3)
  })

  it('reads the criteria from the PRD over saved ones only once the editor confirms', async () => {
    api.extractCriteria.mockResolvedValue(BLOCK)
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true)
    renderTab()
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Read them from the PRD' }))
    expect(api.extractCriteria).not.toHaveBeenCalled()
    await user.click(screen.getByRole('button', { name: 'Read them from the PRD' }))
    expect(api.extractCriteria).toHaveBeenCalledWith('proj_1', true, 'en')
    confirm.mockRestore()
  })

  it('opens the plan and the report with text links, so each step keeps two buttons (design system rule 10)', async () => {
    const plan = makeDocument({ document_id: 'doc_plan', document_type: 'validation_plan', title: 'Plan' })
    const report = makeDocument({ document_id: 'doc_rep', document_type: 'validation_report', title: 'Report' })
    api.get.mockResolvedValue(view({ validation: { ...BLOCK, plan_document_id: 'doc_plan', report_document_id: 'doc_rep' } }))
    renderWithQueryClient(
      <MemoryRouter>
        <ValidationTab projectId="proj_1" canEdit documents={[PROTOTYPE, plan, report]} onSelectDoc={vi.fn()} />
      </MemoryRouter>,
    )
    const openers = [await screen.findByRole('button', { name: 'Open the plan' }), screen.getByRole('button', { name: 'Open the report' })]
    expect(openers.map((opener) => [opener.classList.contains('link'), opener.parentElement?.querySelectorAll('.btn').length]))
      .toStrictEqual([[true, 2], [true, 2]])
  })

  it('offers Create decision once a report exists, prefilled from it', async () => {
    api.get.mockResolvedValue(view({ validation: { ...BLOCK, report_document_id: 'doc_rep' } }))
    renderTab()
    const link = await screen.findByRole('link', { name: 'Create decision' })
    expect(link.getAttribute('href')).toContain('/projects/proj_1/decisions?newDecision=1')
    expect(link.getAttribute('href')).toContain('successMetric=Paying+is+quick')
  })

  it('says when a newer prototype version shows no card', async () => {
    api.get.mockResolvedValue(view({ form: { form_id: 'pf_0123456789abcdef', revision: 2, open: true, questions: 4,
                                             has_responses: true, stale: false, newer_version: 'proto_2' } }))
    renderTab()
    expect(await screen.findByText(/A newer version of the prototype shows no card/u)).toBeInTheDocument()
  })

  it("forgets the card a framed prototype was handed once the card is saved (F8: the query cache's card key)", async () => {
    const client = createTestQueryClient({ gcTime: 60_000 })
    client.setQueryData(prototypeCardKeys.form('pf_0123456789abcdef'), { revision: 1 })
    api.saveCard.mockResolvedValue({})
    renderTab(true, client)
    await userEvent.click(await screen.findByRole('button', { name: 'Save the card' }))
    await vi.waitFor(() => { expect(client.getQueryCache().findAll({ queryKey: prototypeCardKeys.all })).toStrictEqual([]) })
    expect(api.saveCard).toHaveBeenCalledExactlyOnceWith('proj_1', expect.objectContaining({ expectedRevision: 3 }))
  })

  it('keeps the tasks being typed when the criteria are saved, and saves them with the newest revision (frontend-24)', async () => {
    const saved = { ...BLOCK, criteria: [{ id: 'c00aa11', text: 'Paying takes a minute', target: 4.5 }], revision: 4 }
    api.saveCriteria.mockResolvedValue(saved)
    api.saveCard.mockResolvedValue({})
    renderTab()
    const user = userEvent.setup()
    const task = await screen.findByRole('textbox', { name: 'Task 1' })
    await user.clear(task)
    await user.type(task, 'Pay with a saved card')
    const criterion = screen.getByRole('textbox', { name: 'Criterion 1' })
    await user.clear(criterion)
    await user.type(criterion, 'Paying takes a minute')
    api.get.mockResolvedValue(view({ validation: saved }))
    await user.click(screen.getByRole('button', { name: 'Save criteria' }))
    await vi.waitFor(() => { expect(api.get).toHaveBeenCalledTimes(2) })
    expect(screen.getByRole('textbox', { name: 'Task 1' })).toHaveValue('Pay with a saved card')
    await user.click(screen.getByRole('button', { name: 'Save the card' }))
    expect(api.saveCard).toHaveBeenCalledExactlyOnceWith('proj_1', expect.objectContaining({
      tasks: [{ id: 't00aa11', text: 'Pay with a saved card' }], expectedRevision: 4,
    }))
  })

  it('has no Create decision before the report', async () => {
    renderTab()
    await screen.findByRole('button', { name: 'Write the report' })
    expect(screen.queryByRole('link', { name: 'Create decision' })).not.toBeInTheDocument()
  })
})
