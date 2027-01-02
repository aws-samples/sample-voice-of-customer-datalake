/**
 * @fileoverview An automation that is on with no owner, on the Automations list (7.468.00, rule 6b): its reason is said
 * in red, as a removed connection's (it can't run), and Enable owns it, its notice saying it now runs as you; an
 * automation that has an owner keeps the plain notice.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router-dom'
import { TestRouter } from '@test/TestRouter'
import { renderWithQueryClient } from '@test/query-client'
import { adminFlag, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'

vi.mock('../../../runtimeConfig', (importOriginal) =>
  import('@test/engineeringModule').then((m) => m.runtimeConfigModule(importOriginal)))
vi.mock('../../../store/authStore', (importOriginal) =>
  import('@test/fetchApiRoutes').then((m) => m.authStoreWithOriginal(importOriginal)))
vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { AutomationsTab } = await import('../Agents')

/** A product automation that is on, as the list answers it. */
const digest = (owner: string | null, skip: string | null) => ({
  agent_id: 'ag_d', name: 'Weekly digest', description: 'Sums up the week', enabled: true, workflow_id: 'wf_default',
  owner_sub: owner, scope: { all: true, categories: [], subcategories: [] },
  stats: { runs_total: 3, scheduled_runs_today: 0, model_calls_this_month: 12, last_skip_reason: skip },
})

/** The list with one automation; Enable answers it owned by the administrator. */
function listOf(agent: Record<string, unknown>) {
  const enable = vi.fn(() => ({ agent: { ...agent, owner_sub: 'admin-sub' } }))
  routeFetchApi({
    'GET /agents/plans?limit=20': () => ({ plans: [] }),
    'GET /agents': () => ({ items: [agent] }),
    'POST /agents/ag_d/enable': enable,
  }, { missStatus: 500 })
  renderWithQueryClient(
    <TestRouter initialEntries={['/agents']}>
      <Routes><Route path="/agents" element={<AutomationsTab />} /></Routes>
    </TestRouter>,
  )
  return enable
}

beforeEach(() => {
  resetFetchApi()
  adminFlag.isAdmin = true
})

describe('an automation on with no owner, on the list', () => {
  it("says it can't run, its reason in red", async () => {
    listOf(digest(null, 'no_owner'))
    const row = within(await screen.findByTestId('automation-ag_d'))
    expect(row.getByText("Can't run")).toBeInTheDocument()
    expect(row.getByText('No owner to run as. The administrator who enables it becomes its owner.')).toHaveClass('text-danger')
  })

  it('is owned by Enable, its notice saying it now runs as you', async () => {
    const enable = listOf(digest(null, 'no_owner'))
    const row = within(await screen.findByTestId('automation-ag_d'))
    await userEvent.click(row.getByRole('button', { name: 'Enable Weekly digest' }))
    await waitFor(() => { expect(enable).toHaveBeenCalledExactlyOnceWith(undefined) })
    expect(await row.findByText('Weekly digest enabled. Runs as you.')).toHaveAttribute('role', 'status')
  })

  it('keeps the plain notice for an automation that has an owner', async () => {
    listOf({ ...digest('first-owner-sub', null), enabled: false })
    const row = within(await screen.findByTestId('automation-ag_d'))
    await userEvent.click(row.getByRole('button', { name: 'Enable Weekly digest' }))
    expect(await row.findByText('Weekly digest enabled.')).toHaveAttribute('role', 'status')
  })
})
