/**
 * @fileoverview The agent memory panel's other parts (8.00.00, G204; the drafts and the retention pass's preview are
 * curation.test.tsx's): each scope under its title, an empty one said as such; Add a memory in a repository or a role's
 * lessons (its kinds the scope's own, the subject lower-cased); a refused add said; a retention pass that finds
 * nothing, and one cancelled; a list that cannot be read.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { ApiError } from '../../lib/errors'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { AgentMemoryPanel } = await import('./AgentMemoryPanel')

const MEMORY = '/agents/engineering/memory/storefront'
const LISTING = {
  connection: 'storefront', pending: 0,
  scopes: [{ scope: 'repository', role: null, memories: [] }, { scope: 'role', role: 'fixer', memories: [] }],
}
const WRITTEN = {
  memory: {
    memory_id: 'amem_9', scope: 'role', role: 'fixer', subject: 'pagination', kind: 'lesson', status: 'active',
    latest_version: 1, approved_version: 1, statement: 'Test the last page.', latest_statement: 'Test the last page.',
    confidence: 1, review_by: null, confirmations: 0, revision: 1, created_at: '', updated_at: '', due: '',
  },
}

/** The panel over the listing, with `routes` beside it: the user. */
async function renderPanel(routes: Record<string, RouteHandler> = {}) {
  routeFetchApi({ [`GET ${MEMORY}`]: () => LISTING, ...routes })
  renderWithQueryClient(<AgentMemoryPanel connection="storefront" />)
  await screen.findByRole('form', { name: 'Add a memory' })
  return userEvent.setup()
}

beforeEach(() => { resetFetchApi() })

describe('the agent memory panel', () => {
  it('titles each scope and says when one holds no memory', async () => {
    await renderPanel()
    expect(within(screen.getByRole('region', { name: 'This repository' })).getByText('No memory yet.')).toBeInTheDocument()
    expect(within(screen.getByRole('region', { name: 'Lessons of Fixer' })).getByText('No memory yet.')).toBeInTheDocument()
  })

  it("adds a role's lesson, approved, with the subject in lower case", async () => {
    const user = await renderPanel({ [`POST ${MEMORY}`]: () => WRITTEN })
    const form = screen.getByRole('form', { name: 'Add a memory' })
    await user.selectOptions(within(form).getByLabelText('Where'), 'role')
    await user.selectOptions(within(form).getByLabelText('Role'), 'builder')
    expect([...within(form).getByLabelText('Kind').querySelectorAll('option')].map((option) => option.textContent)).toStrictEqual(['Lesson'])
    await user.type(within(form).getByLabelText('Subject'), 'Pagination')
    await user.type(within(form).getByLabelText('What to remember'), ' Test the last page. ')
    await user.click(within(form).getByRole('button', { name: 'Add, approved' }))
    expect(sentFetchApiBody(MEMORY, 'POST')).toStrictEqual(
      { scope: 'role', role: 'builder', subject: 'pagination', kind: 'lesson', statement: 'Test the last page.' })
    expect(await within(form).findByLabelText('Subject')).toHaveValue('')
  })

  it('adds nothing without a subject and a statement, and says a refused add', async () => {
    const user = await renderPanel({ [`POST ${MEMORY}`]: () => { throw new ApiError(400, 'That subject is taken') } })
    const form = screen.getByRole('form', { name: 'Add a memory' })
    expect(within(form).getByRole('button', { name: 'Add, approved' })).toBeDisabled()
    await user.type(within(form).getByLabelText('Subject'), 'runner')
    await user.type(within(form).getByLabelText('What to remember'), 'Tests run in a container.')
    await user.click(within(form).getByRole('button', { name: 'Add, approved' }))
    expect(await within(form).findByRole('alert')).toHaveTextContent('Not saved: That subject is taken')
  })

  it('says when the retention pass finds nothing past its review', async () => {
    const user = await renderPanel({ [`POST ${MEMORY}/retention`]: () => ({ apply: false, due: [], hidden: [], more: false }) })
    await user.click(screen.getByRole('button', { name: 'Hide what is past review…' }))
    expect(await screen.findByText('Nothing is past its review.')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('hides nothing when the retention pass is cancelled', async () => {
    const due = { ...WRITTEN.memory, statement: '', latest_statement: 'An old draft.', due: 'unapproved_draft' }
    const user = await renderPanel({ [`POST ${MEMORY}/retention`]: () => ({ apply: false, due: [due], hidden: [], more: false }) })
    await user.click(screen.getByRole('button', { name: 'Hide what is past review…' }))
    const dialog = await screen.findByRole('dialog', { name: 'Hide these memories?' })
    expect(within(dialog).getByText('An old draft. (Never approved)')).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('says a refused retention pass', async () => {
    const user = await renderPanel({ [`POST ${MEMORY}/retention`]: () => { throw new ApiError(503, 'The store is busy') } })
    await user.click(screen.getByRole('button', { name: 'Hide what is past review…' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Not saved: The store is busy')
  })

  it('says when the memory cannot be read', async () => {
    routeFetchApi({})
    renderWithQueryClient(<AgentMemoryPanel connection="storefront" />)
    expect(await screen.findByText('The agent memory could not be loaded. Try again in a moment.')).toBeInTheDocument()
  })
})
