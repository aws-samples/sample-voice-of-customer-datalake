/**
 * @fileoverview One memory on Agents → Skills (8.00.00, G204): its status, review date and why the retention pass
 * would hide it; an edit (a new version on the one read, approved at once), Cancel, forget and restore; a waiting
 * draft beside the approved statement; the history of every version; a refusal said in the server's words.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { ApiError } from '../../lib/errors'
import type { AgentMemory } from '../../api/engineeringMemoryApi'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { AgentMemoryItem } = await import('./AgentMemoryItem')

const BASE = '/agents/engineering/memory/storefront/amem_1'
const RAW: AgentMemory = {
  memory_id: 'amem_1', scope: 'role', role: 'fixer', subject: 'test runner', kind: 'lesson', status: 'active',
  latest_version: 2, approved_version: 1, statement: 'Tests run in a container.', latest_statement: 'Tests run in Docker.',
  confidence: 1, review_by: '2027-03-01', confirmations: 0, revision: 2, created_at: '2026-11-01T09:00:00Z',
  updated_at: '2026-11-02T09:00:00Z', due: 'past_review',
}

/** The memory `fields` change, as the panel's list hands it over, rendered with `routes` answering. */
function renderMemory(fields: Partial<AgentMemory> = {}, routes: Record<string, RouteHandler> = {}) {
  routeFetchApi(routes)
  renderWithQueryClient(<ul><AgentMemoryItem connection="storefront" memory={{ ...RAW, ...fields }} /></ul>)
  return userEvent.setup()
}

const changed = () => ({ memory: RAW })

beforeEach(() => { resetFetchApi() })

describe('a memory', () => {
  it('shows its status, subject, review date and why the retention pass would hide it', () => {
    renderMemory()
    const item = screen.getByRole('listitem')
    expect(within(item).getByText('Approved')).toHaveClass('badge-info')
    expect(within(item).getByText('Past its review')).toHaveClass('badge-warn')
    expect(within(item).getByText(/^Review by /)).toBeInTheDocument()
    expect(within(item).getByText('test runner')).toBeInTheDocument()
  })

  it('shows the approved statement and, beside it, the draft waiting', () => {
    renderMemory()
    expect(screen.getByText('Tests run in a container.')).toBeInTheDocument()
    expect(screen.getByText('Waiting draft, version 2: Tests run in Docker.')).toBeInTheDocument()
  })

  it('edits it as a new version on the one read, and closes the editor once saved', async () => {
    const user = renderMemory({}, { [`POST ${BASE}/edit`]: changed })
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    const field = screen.getByLabelText('What to remember')
    await user.clear(field)
    await user.type(field, '  Tests run in a pod.  ')
    await user.click(screen.getByRole('button', { name: 'Save as a new version' }))
    expect(sentFetchApiBody(`${BASE}/edit`, 'POST'))
      .toStrictEqual({ scope: 'role', role: 'fixer', base_version: 2, statement: 'Tests run in a pod.' })
    expect(await screen.findByRole('button', { name: 'Edit' })).toBeInTheDocument()
  })

  it('saves no empty statement, and Cancel leaves the memory as it was', async () => {
    const user = renderMemory()
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    await user.clear(screen.getByLabelText('What to remember'))
    expect(screen.getByRole('button', { name: 'Save as a new version' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByText('Tests run in a container.')).toBeInTheDocument()
  })

  it('forgets a memory, and restores a forgotten one, which it no longer offers to edit', async () => {
    const user = renderMemory({ status: 'archived', due: '' }, { [`POST ${BASE}/restore`]: changed })
    expect([screen.getByText('Forgotten').className.includes('badge-muted'), screen.queryByRole('button', { name: 'Edit' })])
      .toStrictEqual([true, null])
    await user.click(screen.getByRole('button', { name: 'Restore' }))
    expect(sentFetchApiBody(`${BASE}/restore`, 'POST')).toStrictEqual({ scope: 'role', role: 'fixer' })
  })

  it('says a refused change in the server\'s words', async () => {
    const user = renderMemory({}, { [`POST ${BASE}/forget`]: () => { throw new ApiError(409, 'It changed since you read it') } })
    await user.click(screen.getByRole('button', { name: 'Forget' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Not saved: It changed since you read it')
  })
})

describe('a memory\'s history', () => {
  const DETAIL = `GET ${BASE}?scope=role&role=fixer`
  const version = (n: number, status: string, statement: string) => ({
    version: n, status, statement, review_by: null, author: 'agent', author_kind: 'agent', base_version: n - 1,
    created_at: '2026-11-01T09:00:00Z', approved_by: null, approved_at: null,
  })

  it('lists every version, oldest first, with whether it was approved', async () => {
    const user = renderMemory({}, { [DETAIL]: () => ({ memory: RAW, versions: [version(1, 'approved', 'Tests run in a container.'), version(2, 'draft', 'Tests run in Docker.')] }) })
    await user.click(screen.getByRole('button', { name: 'History' }))
    const history = await screen.findByRole('list', { name: 'History' })
    expect(within(history).getAllByRole('listitem').map((item) => item.textContent)).toStrictEqual([
      expect.stringMatching(/^v1 · approved · .+: Tests run in a container\.$/),
      expect.stringMatching(/^v2 · draft · .+: Tests run in Docker\.$/),
    ])
  })

  it('says when the history cannot be read', async () => {
    const user = renderMemory()
    await user.click(screen.getByRole('button', { name: 'History' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('The agent memory could not be loaded.')
  })
})
