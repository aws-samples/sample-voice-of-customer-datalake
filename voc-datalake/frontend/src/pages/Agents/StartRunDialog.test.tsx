/**
 * @fileoverview "Start a run"'s dialog: its form checks each field as the server does before anything is sent (the
 * first wrong field focused, each message tied to its field), sends the commit in lower case and the goal on one
 * line, shows the flow's budget, and opens the run monitor on the new run; a refusal is said in the server's words
 * and the dialog stays open; Cancel and Escape close it, having sent nothing. Where it is offered is the flow page's
 * (WorkflowPage.test.tsx).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RouterProvider, createMemoryRouter } from 'react-router-dom'
import { renderWithQueryClient } from '@test/query-client'
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { said } from '@test/describedField'
import { FABLE_CASES, expectFableShown, fableListing } from '@test/registryCardFixtures'
import { ApiError } from '../../lib/errors'
import type { RouteHandler as Handler } from '@test/fetchApiRoutes'
import type { WorkflowSummary } from '../../api/workflowsApi'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { StartRunDialog } = await import('./StartRunDialog')

const RUN_ID = '01JDA7K3M9Q2R5T8V0W4X6Y1Z3'
const COMMIT = '0123456789abcdef0123456789abcdef01234567'
const FLOW: WorkflowSummary = {
  workflow_id: 'wf_1', slug: 'bug-hunt', name: 'Bug hunt', description: '', revision: 1, derived_from: null,
  builtin: false, updated_at: null, updated_by_username: null, status: 'active', kind: 'engineering',
  monthly_budget_usd: 49.99,
}

function renderDialog(start?: Handler, workflow: WorkflowSummary = FLOW, routes: Record<string, Handler> = {},
  reviews = false) {
  routeFetchApi({ ...routes, ...(start === undefined ? {} : { 'POST /agents/engineering/runs': start }) })
  const onClose = vi.fn()
  const router = createMemoryRouter([
    { path: '/agents/workflows/wf_1', element: <StartRunDialog workflow={workflow} reviews={reviews} onClose={onClose} /> },
    { path: '/agents/engineering/:runId', element: <p>Run monitor</p> },
    { path: '/agents', element: <p>Agents</p> },
    { path: '/agents/runs', element: <p>Agents → Runs</p> },
  ], { initialEntries: ['/agents/workflows/wf_1'] })
  renderWithQueryClient(<RouterProvider router={router} />)
  return { router, onClose, dialog: screen.getByRole('dialog', { name: 'Start a run of Bug hunt' }) }
}

const starts = () => fetchApi.mock.calls.filter(([endpoint]) => endpoint === '/agents/engineering/runs')
/** The dialog's page went on to the new run's monitor. */
const expectRunMonitor = (router: ReturnType<typeof renderDialog>['router']) =>
  waitFor(() => expect(router.state.location.pathname).toBe(`/agents/engineering/${RUN_ID}`))
/** The start's fields the dialog fills by default (fill), besides its language and goal. */
const STARTED_ON = { workflow_id: 'wf_1', connection: 'conn-storefront', commit: COMMIT }
const submit = (dialog: HTMLElement) => userEvent.click(within(dialog).getByRole('button', { name: 'Start the run' }))

async function fill(dialog: HTMLElement, fields: { connection?: string; commit?: string; goal?: string }) {
  const { connection = 'conn-storefront', commit = COMMIT, goal = 'Fix the paging bugs' } = fields
  if (connection !== '') await userEvent.type(within(dialog).getByLabelText('Repository connection'), connection)
  if (commit !== '') await userEvent.type(within(dialog).getByLabelText('Commit'), commit)
  if (goal !== '') await userEvent.type(within(dialog).getByLabelText('Goal'), goal)
}

beforeEach(() => { resetFetchApi() })

describe('the Start a run dialog', () => {
  // (the server answers 202 once the run is written, its coordinator's launch under way: client.test.ts reads a 202's
  // body like a 200's)
  it('starts the flow with the checked fields and opens the run monitor on the new run', async () => {
    const start = vi.fn((_body: unknown) => ({ run: { run_id: RUN_ID, status: 'active' } }))
    const { router, dialog } = renderDialog(start)
    expect(within(dialog).getByText('Its monthly budget is the flow’s: $49.99.')).toBeInTheDocument()
    await fill(dialog, { commit: COMMIT.toUpperCase(), goal: '  Fix the   paging bugs ' })
    await userEvent.selectOptions(within(dialog).getByLabelText('Language'), 'JavaScript and TypeScript')
    await submit(dialog)
    await expectRunMonitor(router)
    expect(start.mock.calls).toStrictEqual([[{
      ...STARTED_ON, language: 'node', goal: 'Fix the paging bugs',
    }]])
  })

  it('hands what the start said beside the run to the run monitor it opens (7.63.00)', async () => {
    const expiring = "The connection's fine-grained token expires in 2 days: its owner replaces it under Agents → Connections before then, or the run's push is refused."
    const warned = renderDialog(() => ({ run: { run_id: RUN_ID, status: 'active' }, warnings: [expiring] }))
    await fill(warned.dialog, {})
    await submit(warned.dialog)
    await waitFor(() => expect(warned.router.state.location.pathname).toBe(`/agents/engineering/${RUN_ID}`))
    expect(warned.router.state.location.state).toStrictEqual({ startWarnings: [expiring] })
  })

  it('opens the run monitor with nothing to show when the start said nothing beside the run', async () => {
    const quiet = renderDialog(() => ({ run: { run_id: RUN_ID, status: 'active' }, warnings: [] }))
    await fill(quiet.dialog, {})
    await submit(quiet.dialog)
    await waitFor(() => expect(quiet.router.state.location.pathname).toBe(`/agents/engineering/${RUN_ID}`))
    expect(quiet.router.state.location.state).toBeNull()
  })

  it('says what is wrong with each field before anything is sent, and focuses the first', async () => {
    const { dialog } = renderDialog()
    await fill(dialog, { connection: 'conn/1', commit: COMMIT.slice(1), goal: '' })
    await submit(dialog)
    expect(within(dialog).getByLabelText('Repository connection')).toHaveFocus()
    expect([said(dialog, 'Repository connection'), said(dialog, 'Commit'), said(dialog, 'Goal')]).toStrictEqual([
      ['true', 'Enter the connection’s id: 1 to 63 letters, digits or hyphens.'],
      ['true', 'Enter the full commit id: 40 characters, 0 to 9 and a to f.'],
      ['true', 'Say what the run is for.'],
    ])
    expect(starts()).toStrictEqual([])
    // A field's message goes once it is changed.
    await userEvent.type(within(dialog).getByLabelText('Commit'), '7')
    expect(said(dialog, 'Commit')).toStrictEqual(['false', 'The full commit id the run starts from: 40 hexadecimal characters.'])
  })

  it('refuses a goal over 500 characters', async () => {
    const { dialog } = renderDialog()
    await fill(dialog, { goal: '' })
    within(dialog).getByLabelText('Goal').focus()
    await userEvent.paste('x'.repeat(501))
    await submit(dialog)
    expect(said(dialog, 'Goal')).toStrictEqual(['true', 'Keep the goal to 500 characters or fewer.'])
    expect(starts()).toStrictEqual([])
  })

  it('says the server\'s refusal in its own words and stays open', async () => {
    const reason = 'no rust image in this deployment: start the run in one of [\'python\']'
    const { dialog, onClose } = renderDialog(() => { throw new ApiError(409, reason) })
    await fill(dialog, {})
    await userEvent.selectOptions(within(dialog).getByLabelText('Language'), 'Rust')
    await submit(dialog)
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(reason)
    expect(onClose).not.toHaveBeenCalled()
  })

  it('offers the run a 503 names, keeps Start off, and opens its monitor', async () => {
    const reason = `run ${RUN_ID} may have been started: open the run monitor before you start another`
    const { router, dialog } = renderDialog(() => { throw new ApiError(503, reason) })
    await fill(dialog, {})
    await submit(dialog)
    const alert = await within(dialog).findByRole('alert')
    expect([alert.textContent.includes(reason), within(dialog).getByRole('button', { name: 'Start the run' })])
      .toStrictEqual([true, expect.objectContaining({ disabled: true })])
    await submit(dialog)   // (a second press starts nothing: there may already be a run)
    expect(starts()).toHaveLength(1)
    await userEvent.click(within(alert).getByRole('link', { name: 'Open the run' }))
    await expectRunMonitor(router)
  })

  it.each([
    ['a 504', () => { throw new ApiError(504, 'Endpoint request timed out') }],
    ['a network failure', () => { throw new TypeError('Failed to fetch') }],
    ['an answer that is not one', () => '<html>gateway</html>'],
  ])('after %s says the run may have been started, keeps Start off and offers the flow\'s runs', async (_what, answer) => {
    const { router, dialog } = renderDialog(answer)
    await fill(dialog, {})
    await submit(dialog)
    const alert = await within(dialog).findByRole('alert')
    expect([alert.textContent.includes('The run may have been started: check the runs list before you start another.'),
      within(dialog).getByRole('button', { name: 'Start the run' })])
      .toStrictEqual([true, expect.objectContaining({ disabled: true })])
    await userEvent.click(within(alert).getByRole('link', { name: 'See the flow’s runs' }))
    await waitFor(() => expect(`${router.state.location.pathname}${router.state.location.search}`)
      .toBe('/agents/runs?flow=wf_1'))
    expect(starts()).toHaveLength(1)
  })

  it('fits the window: its body scrolls between the title and the buttons (7.50.01)', () => {
    const { dialog } = renderDialog()
    const body = dialog.querySelector('.dialog-body')
    expect([dialog.classList.contains('max-h-[90vh]'), body?.contains(within(dialog).getByRole('button', { name: 'Cancel' })),
      body?.contains(within(dialog).getByRole('button', { name: 'Start the run' }))]).toStrictEqual([true, false, false])
  })

  it('says a flow has no budget, and closes on Cancel or Escape having sent nothing', async () => {
    const { dialog, onClose } = renderDialog(undefined, { ...FLOW, monthly_budget_usd: null })
    expect(within(dialog).getByText('The flow has no monthly budget.')).toBeInTheDocument()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }))
    await userEvent.keyboard('{Escape}')
    expect([onClose.mock.calls.length, starts().length]).toStrictEqual([2, 0])
  })
})

describe('the Start a run dialog\'s model for this run (7.58.00)', () => {
  const started = () => ({ run: { run_id: RUN_ID, status: 'active' } })

  it('starts on each role\'s own model unless one is chosen for every role, as Run now', async () => {
    const start = vi.fn((_body: unknown) => started())
    const { router, dialog } = renderDialog(start)
    const field = within(dialog).getByLabelText('Model for this run')
    expect(field).toHaveDisplayValue('Each role\'s own model')
    expect(within(dialog).getByText('The run\'s start records its model; a Resume or a Restart of the run keeps it.'))
      .toBeInTheDocument()
    await fill(dialog, {})
    await userEvent.selectOptions(field, 'opus')
    await submit(dialog)
    await expectRunMonitor(router)
    expect(start.mock.calls).toStrictEqual([[{ ...STARTED_ON, language: 'python', goal: 'Fix the paging bugs', model: 'opus' }]])
  })

  it.each(FABLE_CASES)('shows Fable as the listing says ($listing): greyed with the note only while held (7.616.00)',
    async (want) => {
      const { dialog } = renderDialog(undefined, FLOW,
        { 'GET /agents/engineering/registry': () => fableListing(want.state, want.kiro) })
      await expectFableShown(within(dialog).getByLabelText('Model for this run'), dialog, want)
    })

  it('shows the model id field only for Other model…, and holds the start until the id has its shape', async () => {
    const start = vi.fn((_body: unknown) => started())
    const { dialog } = renderDialog(start)
    const hidden = within(dialog).queryByLabelText('Model ID')
    await fill(dialog, {})
    await userEvent.selectOptions(within(dialog).getByLabelText('Model for this run'), 'other')
    const id = within(dialog).getByLabelText('Model ID')
    await submit(dialog)
    const sentWithNoId = starts().length
    await userEvent.type(id, 'https://example.com/model')
    const marked = id.getAttribute('aria-invalid')
    await submit(dialog)
    expect([hidden, sentWithNoId, marked, starts().length]).toStrictEqual([null, 0, 'true', 0])
    await userEvent.clear(id)
    await userEvent.type(id, 'claude-sonnet-4.5')
    await submit(dialog)
    await waitFor(() => expect(start).toHaveBeenCalledTimes(1))
    expect(start.mock.calls[0]?.[0]).toMatchObject({ model: 'claude-sonnet-4.5' })
  })
})

describe('the Start a run dialog of a flow that reviews a pull request (8.00.00)', () => {
  it('asks for the pull request in place of the commit, offers no issue, and starts the review', async () => {
    const start = vi.fn((_body: unknown) => ({ run: { run_id: RUN_ID, status: 'active' } }))
    const { router, dialog } = renderDialog(start, FLOW, {}, true)
    expect(within(dialog).getByText(/it reviews one open pull request of a connected repository/)).toBeInTheDocument()
    expect([within(dialog).queryByLabelText('Commit'), within(dialog).queryByLabelText('Issue (optional)')])
      .toStrictEqual([null, null])
    await fill(dialog, { commit: '', goal: 'Review the paging change' })
    await userEvent.type(within(dialog).getByLabelText('Pull request'), ' 42 ')
    await submit(dialog)
    await expectRunMonitor(router)
    expect(start.mock.calls).toStrictEqual([[{
      workflow_id: 'wf_1', connection: 'conn-storefront', pull_request: 42, language: 'python',
      goal: 'Review the paging change',
    }]])
  })

  it('says a pull request number off its rule is wrong and sends nothing', async () => {
    const { dialog } = renderDialog(undefined, FLOW, {}, true)
    await fill(dialog, { commit: '' })
    await userEvent.type(within(dialog).getByLabelText('Pull request'), '#42')
    await submit(dialog)
    expect(within(dialog).getByLabelText('Pull request')).toHaveFocus()
    expect(said(dialog, 'Pull request')).toStrictEqual(['true', 'Enter the pull request’s number, a whole number from 1.'])
    expect(starts()).toStrictEqual([])
  })
})
