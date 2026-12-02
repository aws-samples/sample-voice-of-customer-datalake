/**
 * 7.223.00, through the page: the PRD / PR-FAQ wizard's Generate is wired to the start that
 * retries only what was refused. A component test of the wizard can only prove it calls its
 * own prop; this proves ProjectDetail passes the last attempt's started types, wakes the jobs
 * list for the job that did start, and clears the refusal when the wizard closes.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ApiError } from '../../lib/errors'
import { PAGE_PROJECT } from './project-detail-fixtures'
import { renderProjectDetailPage } from './project-detail-page-fixtures'
import { resetWizardMocks } from './wizard-fixtures'
import { useConfigStore } from '../../store/configStore'

const mockGetProject = vi.fn<(...args: unknown[]) => unknown>()
const mockGetJobs = vi.fn<(...args: unknown[]) => unknown>()
type GenerateBody = { doc_type: string; title: string }
const mockGenerateDocument = vi.fn<(projectId: string, body: GenerateBody) => Promise<unknown>>()

vi.mock('../../api/projectsApi', () => ({
  projectsApi: {
    getProject: (...args: unknown[]) => mockGetProject(...args),
    getJobs: (...args: unknown[]) => mockGetJobs(...args),
    generateDocument: (projectId: string, body: GenerateBody) => mockGenerateDocument(projectId, body),
    dismissJob: vi.fn(),
    updateProject: vi.fn(),
  },
}))
vi.mock('../../api/client', async () => (
  await import('../../components/DataSourceWizard/dataSourceWizard-fixtures')).wizardApiClientMock())

const REFUSED = 'The project has no feedback in this window'
const STARTED = { success: true, job_id: 'job_1', status: 'pending', message: '' }

/** The page, its doc wizard opened, both types ticked, the brief typed, at the final step. */
async function openDocWizardForBoth() {
  const user = userEvent.setup()
  renderProjectDetailPage()
  const card = (await screen.findByText('Generate PRD / PR/FAQ'))
    .closest('section, article, li, div[class*="card"]')
  const cardScope = within(card instanceof HTMLElement ? card : document.body)
  await user.click(cardScope.getByRole('button', { name: /generate/i }))
  const dialog = await screen.findByRole('dialog')
  while (!within(dialog).queryByText(/document type/i)) {
    await user.click(within(dialog).getByRole('button', { name: /next/i }))
  }
  await user.click(within(dialog).getByRole('button', { name: /^PRD/ }))
  await user.type(within(dialog).getByRole('textbox', { name: /feature\/product title/i }), 'Checkout revamp')
  await user.type(within(dialog).getByRole('textbox', { name: /feature description/i }), 'Pay in one tap')
  const generate = () => within(dialog).getByRole('button', { name: /generate prd \+ pr\/faq/i })
  return { user, dialog, generate }
}

/** The doc types the page asked to generate, in order. */
function requestedTypes(): string[] {
  return mockGenerateDocument.mock.calls.map(([, body]) => body.doc_type)
}

describe('ProjectDetail: the PRD / PR-FAQ start (7.223.00)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    resetWizardMocks()
    useConfigStore.setState({ config: { ...useConfigStore.getState().config, apiEndpoint: 'https://api.test' } })
    mockGetProject.mockResolvedValue({ project: PAGE_PROJECT, personas: [], documents: [] })
    mockGetJobs.mockResolvedValue({ jobs: [] })
    mockGenerateDocument.mockImplementation((_id, body) => (body.doc_type === 'prd'
      ? Promise.reject(new ApiError(400, REFUSED)) : Promise.resolve(STARTED)))
  })

  it('says which start was refused, keeps the wizard open, and wakes the jobs list for the one that started', async () => {
    const { user, dialog, generate } = await openDocWizardForBoth()
    await waitFor(() => expect(mockGetJobs).toHaveBeenCalledWith('proj-1'))
    const jobsBefore = mockGetJobs.mock.calls.length

    await user.click(generate())

    const alert = await within(dialog).findByRole('alert')
    expect(alert).toHaveTextContent(`PRD wasn't started: ${REFUSED}PR/FAQ started and is running.`)
    await waitFor(() => expect(mockGetJobs.mock.calls.length).toBeGreaterThan(jobsBefore))
    expect(new Set(requestedTypes())).toStrictEqual(new Set(['prd', 'prfaq']))
  })

  it('asks only for the refused type when Generate is clicked again', async () => {
    const { user, dialog, generate } = await openDocWizardForBoth()
    await user.click(generate())
    await within(dialog).findByRole('alert')
    mockGenerateDocument.mockClear()
    mockGenerateDocument.mockResolvedValue(STARTED)

    await user.click(generate())

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(requestedTypes()).toStrictEqual(['prd'])
  })

  it('clears the refusal when the wizard is closed and opened again', async () => {
    const { user, dialog, generate } = await openDocWizardForBoth()
    await user.click(generate())
    await within(dialog).findByRole('alert')

    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    const reopened = await openDocWizardForBoth()

    expect(within(reopened.dialog).queryByRole('alert')).not.toBeInTheDocument()
  })
})
