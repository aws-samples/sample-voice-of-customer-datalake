/**
 * Settings › Daily responses (8.00.00): the saved form's cap and whether it is the default; an admin raises it (at once,
 * outside the draft) or puts it back; anyone else reads it; a value out of range is never sent.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { DailyLimit } from '../../model/formsV2'

const setFormDailyLimit = vi.fn<(formId: string, limit: number | null) => Promise<DailyLimit>>()
const access = { admin: true }

vi.mock('../../../../api/formDailyLimitApi', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../../../api/formDailyLimitApi')>()),
  setFormDailyLimit: (formId: string, limit: number | null) => setFormDailyLimit(formId, limit),
}))
vi.mock('../../../Scrapers/ImportWizard/useCanImport', () => ({ useCanImport: () => access.admin }))

import { renderWithDraft, sampleForm, STORED_META } from '../../test/draftHarness'
import DailyLimitSection from './DailyLimitSection'

const DEFAULT_CAP: DailyLimit = { limit: 10_000, default: 10_000, highest: 100_000, raised: false }
const RAISED_CAP: DailyLimit = { ...DEFAULT_CAP, limit: 25_000, raised: true, set_by: 'sub-ad', set_at: '2026-12-26T10:00:00Z' }

const renderCap = (cap: DailyLimit | undefined) =>
  renderWithDraft(<DailyLimitSection />, sampleForm(), { meta: cap === undefined ? {} : { daily_limit: cap } })

describe('DailyLimitSection', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    access.admin = true
  })

  it('says how many responses a day the form takes, and that it is the default', () => {
    renderCap(DEFAULT_CAP)
    expect(screen.getByText(/This form takes up to 10,000 responses a day\. That is the default\./)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Back to the default' })).not.toBeInTheDocument()
  })

  it('lets an admin raise it at once, then shows the cap the server holds', async () => {
    const user = userEvent.setup()
    setFormDailyLimit.mockResolvedValue({ ...RAISED_CAP, limit: 30_000 })
    renderCap(DEFAULT_CAP)
    const input = screen.getByLabelText('Responses a day')
    await user.clear(input)
    await user.type(input, '30000')
    await user.click(screen.getByRole('button', { name: 'Save cap' }))
    expect(setFormDailyLimit).toHaveBeenCalledWith(STORED_META.form_id, 30_000)
    expect(await screen.findByText('Saved.')).toBeInTheDocument()
    expect(screen.getByText(/up to 30,000 responses a day\. An admin raised it from the default\./)).toBeInTheDocument()
  })

  it('puts a raised cap back to the default with null', async () => {
    const user = userEvent.setup()
    setFormDailyLimit.mockResolvedValue(DEFAULT_CAP)
    renderCap(RAISED_CAP)
    await user.click(screen.getByRole('button', { name: 'Back to the default' }))
    expect(setFormDailyLimit).toHaveBeenCalledWith(STORED_META.form_id, null)
    expect(await screen.findByText(/up to 10,000 responses a day\. That is the default\./)).toBeInTheDocument()
  })

  /** Render the default cap and clear its field; answers the user and the field. */
  async function clearedField() {
    const user = userEvent.setup()
    renderCap(DEFAULT_CAP)
    const input = screen.getByLabelText('Responses a day')
    await user.clear(input)
    return { user, input }
  }

  /** The field marked invalid, Save off, nothing sent. */
  const UNSENT = { invalid: 'true', saveOff: true, sent: [] }
  /** What the section shows of a typed cap: the field's invalid mark, whether Save is off, the saves sent. */
  const refusal = (input: HTMLElement) => ({
    invalid: input.getAttribute('aria-invalid'),
    saveOff: screen.getByRole('button', { name: 'Save cap' }).hasAttribute('disabled'),
    sent: setFormDailyLimit.mock.calls,
  })

  it.each(['9999', '100001', '20000.5', 'many'])('never sends %j: Save stays off', async (typed) => {
    const { user, input } = await clearedField()
    await user.type(input, typed)
    expect(refusal(input)).toStrictEqual(UNSENT)
  })

  it('never sends an empty field: Save stays off', async () => {
    const { input } = await clearedField()
    expect(refusal(input)).toStrictEqual(UNSENT)
  })

  it('says so when the server refuses, and keeps the cap it showed', async () => {
    const user = userEvent.setup()
    setFormDailyLimit.mockRejectedValue(new Error('403'))
    renderCap(DEFAULT_CAP)
    const input = screen.getByLabelText('Responses a day')
    await user.clear(input)
    await user.type(input, '20000')
    await user.click(screen.getByRole('button', { name: 'Save cap' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('The cap could not be saved. Try again.')
    expect(screen.getByText(/up to 10,000 responses a day/)).toBeInTheDocument()
  })

  it('shows a non-admin the cap and who may change it, with nothing to change', () => {
    access.admin = false
    renderCap(RAISED_CAP)
    expect(screen.getByText(/up to 25,000 responses a day/)).toBeInTheDocument()
    expect(screen.getByText('Only an admin can raise it.')).toBeInTheDocument()
    expect(screen.queryByLabelText('Responses a day')).not.toBeInTheDocument()
  })

  it('shows nothing for a form whose server sent no cap', () => {
    renderCap(undefined)
    expect(screen.queryByText(/responses a day/)).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Responses a day')).not.toBeInTheDocument()
  })
})
