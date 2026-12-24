/**
 * 7.622.00, through the page: Remix Documents works from the documents a person ticks. Its wizard shows no
 * customer-feedback source and never the time-range step, so no control of it goes unread; its summary lists only what
 * is ticked, and its persona step says only the ticked are used (the research wizard's still says none = all); and its
 * request says `use_feedback: false` (the merger reads feedback only when it is true).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PAGE_PROJECT, makeDocument, makePersona } from './project-detail-fixtures'
import { renderProjectDetailPage } from './project-detail-page-fixtures'
import { resetWizardMocks } from './wizard-fixtures'
import { useConfigStore } from '../../store/configStore'

const mockGetProject = vi.fn<(...args: unknown[]) => unknown>()
const mockGetJobs = vi.fn<(...args: unknown[]) => unknown>()
type MergeBody = Record<string, unknown>
const mockMergeDocuments = vi.fn<(projectId: string, body: MergeBody) => Promise<unknown>>()

vi.mock('../../api/projectsApi', () => ({
  projectsApi: {
    getProject: (...args: unknown[]) => mockGetProject(...args),
    getJobs: (...args: unknown[]) => mockGetJobs(...args),
    mergeDocuments: (projectId: string, body: MergeBody) => mockMergeDocuments(projectId, body),
    dismissJob: vi.fn(),
    updateProject: vi.fn(),
  },
}))
vi.mock('../../api/client', async () => (
  await import('../../components/DataSourceWizard/dataSourceWizard-fixtures')).wizardApiClientMock())

const DOCUMENTS = [
  makeDocument({ document_id: 'd1', title: 'Checkout PRD' }),
  makeDocument({ document_id: 'd2', title: 'Checkout PR/FAQ', document_type: 'prfaq' }),
  makeDocument({ document_id: 'd3', title: 'Refunds PRD' }),
]

/** More Next presses than the wizard has steps (four at most): past it, a step never came. */
const MAX_NEXT = 6

const PERSONAS = [
  makePersona({ persona_id: 'p1', name: 'Budget shopper' }),
  makePersona({ persona_id: 'p2', name: 'Frequent buyer' }),
]

/**
 * The page with the wizard its Overview card's `button` opens (Remix Documents unless named). `nextUntil(reached,
 * onStep?)` presses Next until `reached()`, calling `onStep` after each press, and fails after MAX_NEXT presses (a Next
 * disabled or gone); `timeRangeShown` says whether the step on screen shows the time range.
 */
async function openWizard(button: RegExp = /select & remix/i) {
  const user = userEvent.setup()
  renderProjectDetailPage()
  await user.click(await screen.findByRole('button', { name: button }))
  const dialog = await screen.findByRole('dialog')
  const timeRangeShown = () => within(dialog).queryByText('Time Range') !== null
  const nextUntil = async (reached: () => boolean, onStep?: () => void, left = MAX_NEXT): Promise<void> => {
    if (reached()) return
    if (left === 0) throw new Error(`the step was not reached after ${MAX_NEXT} presses of Next`)
    await user.click(within(dialog).getByRole('button', { name: /^next$/i }))
    onStep?.()
    await nextUntil(reached, onStep, left - 1)
  }
  const atFinalStep = () => within(dialog).queryByText(/remix instructions/i) !== null
  const atPersonaStep = () => within(dialog).queryByText('Select Personas') !== null
  return { user, dialog, timeRangeShown, nextUntil, atFinalStep, atPersonaStep }
}

/** The summary's line that starts with `label` (the final step). */
function summaryLine(dialog: HTMLElement, label: string) {
  return within(dialog).getByText(label).closest('p')
}

describe('ProjectDetail: Remix Documents (7.622.00)', () => {
  beforeEach(() => {
    resetWizardMocks() // vi.clearAllMocks() too
    mockGetProject.mockResolvedValue({ project: PAGE_PROJECT, personas: PERSONAS, documents: DOCUMENTS })
    mockGetJobs.mockResolvedValue({ jobs: [] })
    mockMergeDocuments.mockResolvedValue({ success: true, job_id: 'job_1', status: 'pending', message: '' })
    useConfigStore.setState({ config: { ...useConfigStore.getState().config, apiEndpoint: 'https://api.test' } })
  })

  it('shows no customer-feedback source and never the time-range step', async () => {
    const { dialog, timeRangeShown, nextUntil, atFinalStep } = await openWizard()

    expect(within(dialog).queryByRole('checkbox', { name: /customer feedback/i })).not.toBeInTheDocument()
    const seen = [timeRangeShown()]
    await nextUntil(atFinalStep, () => seen.push(timeRangeShown()))
    expect(seen).toStrictEqual(seen.map(() => false))
  })

  it('says none selected when no document is ticked, never all of them', async () => {
    const { dialog, nextUntil, atFinalStep } = await openWizard()
    await nextUntil(atFinalStep)

    expect(summaryLine(dialog, 'Documents:')).toHaveTextContent('Documents: None selected')
    expect(within(dialog).getByText('Select at least 2 documents to remix.')).toBeInTheDocument()
  })

  it('lists the two documents ticked and asks for them with feedback off', async () => {
    const { user, dialog, nextUntil, atFinalStep } = await openWizard()
    await nextUntil(() => within(dialog).queryByRole('checkbox', { name: /checkout prd/i }) !== null)
    await user.click(within(dialog).getByRole('checkbox', { name: /checkout prd/i }))
    await user.click(within(dialog).getByRole('checkbox', { name: /refunds prd/i }))
    await nextUntil(atFinalStep)
    expect(summaryLine(dialog, 'Documents:')).toHaveTextContent('Documents: Checkout PRD, Refunds PRD')

    await user.type(within(dialog).getByPlaceholderText('e.g., Virtual Concierge PRD'), 'Checkout, merged')
    await user.click(within(dialog).getByRole('button', { name: /^remix documents$/i }))

    await waitFor(() => expect(mockMergeDocuments).toHaveBeenCalledExactlyOnceWith('proj-1', expect.objectContaining({
      use_feedback: false, feedback_sources: [], feedback_categories: [], selected_document_ids: ['d1', 'd3'],
    })))
  })

  it('says the merge reads only the personas ticked, never that none ticked means all', async () => {
    // A merge with none ticked reads no personas (the merger's selected_persona_ids), as its summary now says.
    const { user, dialog, nextUntil, atPersonaStep } = await openWizard()
    await user.click(within(dialog).getByRole('checkbox', { name: /include user personas/i }))
    await nextUntil(atPersonaStep)

    expect(within(dialog).getByText('Only the personas you select are used')).toBeInTheDocument()
    expect(within(dialog).queryByText('Leave empty to use all personas')).not.toBeInTheDocument()
  })

  it('leaves the research wizard saying none ticked means all', async () => {
    const { dialog, nextUntil, atPersonaStep } = await openWizard(/run research/i)
    await nextUntil(atPersonaStep)

    expect(within(dialog).getByText('Leave empty to use all personas')).toBeInTheDocument()
  })
})
