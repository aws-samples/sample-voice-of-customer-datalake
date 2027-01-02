/**
 * The reprocess panel's source slice in its scope (8.00.00): beside a workspace's categories it offers the workspace's
 * own sources (`GET /settings/categories/reprocess` → `sources` with the workspace's `X-Workspace-Id`, the reprocess
 * route's own gate, review frontend-06) and starts a job of those; in Administration it offers the deployment's. It
 * never reads the erasure list, which lets no platform admin's entry in.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

/** Every fetchApi call with its scope, and each scope's sources (hoisted: the mock factory runs at import). */
const { calls, SOURCES, answer } = vi.hoisted(() => {
  const sent: Array<{ endpoint: string; options: unknown; scope: unknown }> = []
  return { calls: sent, SOURCES: { workspace: ['web_trail_reviews'], deployment: ['webscraper'] },
    answer: { unread: false, refused: false } }
})
vi.mock('../../api/client', () => ({
  fetchApi: (endpoint: string, options?: unknown, scope?: unknown) => {
    calls.push({ endpoint, options, scope })
    const method = typeof options === 'object' && options !== null && 'method' in options ? options.method : undefined
    if (endpoint === '/settings/categories/reprocess' && method === 'GET') {
      if (answer.refused) return Promise.reject(new Error('API Error: 500'))
      const sources = scope === 'workspace' ? SOURCES.workspace : SOURCES.deployment
      return Promise.resolve({ job: null, sources: answer.unread ? null : sources })
    }
    return Promise.resolve({ job: null })
  },
}))

import ReprocessPanel from './ReprocessPanel'

const UNREAD = 'The list of sources could not be read here, so the job covers every source in the window.'

function renderPanel(inWorkspace: boolean) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={queryClient}><ReprocessPanel inWorkspace={inWorkspace} /></QueryClientProvider>)
}

beforeEach(() => { calls.length = 0; answer.unread = false; answer.refused = false })

describe('ReprocessPanel: the source slice in its scope', () => {
  it("offers a workspace's own sources beside its categories and starts a job of them", async () => {
    const user = userEvent.setup()
    renderPanel(true)
    await user.click(await screen.findByRole('checkbox', { name: 'web_trail_reviews' }))
    expect(screen.queryByRole('checkbox', { name: 'webscraper' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Start reprocessing' }))
    await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Start reprocessing' }))
    await waitFor(() => expect(calls.some((call) => call.endpoint === '/settings/categories/reprocess'
      && JSON.stringify(call.options).includes('web_trail_reviews'))).toBe(true))
    expect(calls.some((call) => call.endpoint === '/settings/erasure')).toBe(false)
  })

  it("offers the deployment's sources in Administration", async () => {
    renderPanel(false)
    expect(await screen.findByRole('checkbox', { name: 'webscraper' })).toBeInTheDocument()
    expect(calls.filter((call) => call.endpoint === '/settings/categories/reprocess').map((call) => call.scope))
      .toContain('deployment')
    expect(calls.some((call) => call.endpoint === '/settings/erasure')).toBe(false)
  })

  it('says the source list could not be read when the server answers none, never hides the slice silently', async () => {
    answer.unread = true
    renderPanel(true)
    expect(await screen.findByText(UNREAD)).toHaveAttribute('role', 'note')
  })

  it('says so when the read itself fails', async () => {
    answer.refused = true
    renderPanel(true)
    expect(await screen.findByText(UNREAD)).toHaveAttribute('role', 'note')
  })
})
