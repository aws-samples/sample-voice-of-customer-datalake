/**
 * A workspace's feedback boards on its settings page (8.00.00): its admins, outside the deployment's `admins` too,
 * reach the boards from a card and configure them at `/workspace-settings/boards`, a board's editor at
 * `/workspace-settings/boards/<id>`; an editor or a viewer gets no card and is sent back from the address; any other
 * path under the page is "Page not found". The section itself is Administration's (its own tests).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { useLocation } from 'react-router-dom'
import { createTestQueryClient } from '../../test/query-client'
import { TestRouter } from '../../test/TestRouter'
import { ACME, JUNIPER } from '../../test/workspaceFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => ({
  ...m.fetchApiClientModule(),
  api: { getBrandSettings: () => m.fetchApi('/settings/brand'), getCategoriesConfig: () => m.fetchApi('/settings/categories') },
})))
vi.mock('../Settings/AiModelSection', () => ({ default: () => <section aria-label="AI models" /> }))
// Administration's Boards section (BoardsSection.test.tsx): here only where it is open and how it opens a board.
vi.mock('../Settings/boards/BoardsSection', () => ({
  BoardsSectionAt: ({ boardId, openBoard }: { boardId: string | null; openBoard: (id: string | null) => void }) => (
    <section aria-label="Boards section" data-board={boardId ?? 'list'}>
      <button type="button" onClick={() => openBoard('brd_sales')}>Open the sales board</button>
      <button type="button" onClick={() => openBoard(null)}>Back to the list</button>
    </section>
  ),
}))
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(),
  // Not in the deployment's `admins`: inside a workspace only the workspace's role counts.
  useIsAdmin: () => false,
}))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import type { CurrentWorkspace } from '../../workspace/currentWorkspace'
import WorkspaceSettings from './WorkspaceSettings'

function Address() {
  const { pathname } = useLocation()
  return <output aria-label="address">{pathname}</output>
}

function renderAt(path: string, workspace: CurrentWorkspace) {
  routeFetchApi({
    'GET /me/workspaces': () => ({ workspaces: [ACME, JUNIPER] }),
    'GET /me/workspaces/current': () => ({ workspace: { ...workspace, platform_admin: false } }),
    'GET /settings/brand': () => ({ brand_name: 'Acme Outfitters', brand_handles: [], hashtags: [], urls_to_track: [] }),
    'GET /me/workspaces/current/plugins': () => ({ plugins: [] }),
    'GET /settings/categories': () => ({ categories: [] }),
    'GET /settings/dimensions': () => ({ dimensions: [], updated_at: null }),
    'GET /settings/sources': () => ({ sources: [] }),
    'GET /scrapers': () => ({ scrapers: [] }),
    'GET /me/workspaces/current/export': () => ({ export: null }),
  })
  act(() => setCurrentWorkspace(workspace))
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <TestRouter initialEntries={[path]}><WorkspaceSettings /><Address /></TestRouter>
    </QueryClientProvider>,
  )
}

const address = () => screen.getByRole('status', { name: 'address' })

beforeEach(() => { resetFetchApi() })
afterEach(() => { setCurrentWorkspace(null) })

describe("a workspace's feedback boards", () => {
  it('are a card of the settings page for its admin, linking to the boards', async () => {
    renderAt('/workspace-settings', ACME)
    const card = await screen.findByRole('region', { name: 'Feedback boards' })
    expect(within(card).getByRole('link', { name: 'Configure boards' })).toHaveAttribute('href', '/workspace-settings/boards')
  })

  it('are no card of the settings page for its editor', async () => {
    renderAt('/workspace-settings', JUNIPER)
    expect(await screen.findByRole('heading', { name: 'Workspace settings' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Feedback boards' })).not.toBeInTheDocument()
  })

  it("open for its admin at the boards' address, a board's editor at its own, Back to the list again", async () => {
    renderAt('/workspace-settings/boards', ACME)
    const section = await screen.findByRole('region', { name: 'Boards section' })
    expect(section).toHaveAttribute('data-board', 'list')
    await userEvent.click(within(section).getByRole('button', { name: 'Open the sales board' }))
    expect(address()).toHaveTextContent('/workspace-settings/boards/brd_sales')
    expect(screen.getByRole('region', { name: 'Boards section' })).toHaveAttribute('data-board', 'brd_sales')
    await userEvent.click(screen.getByRole('button', { name: 'Back to the list' }))
    expect(address()).toHaveTextContent(/^\/workspace-settings\/boards$/)
  })

  it("open a board's editor straight from its address", async () => {
    renderAt('/workspace-settings/boards/brd_service', ACME)
    expect(await screen.findByRole('region', { name: 'Boards section' })).toHaveAttribute('data-board', 'brd_service')
  })

  it('send its editor back to the settings page', async () => {
    renderAt('/workspace-settings/boards', JUNIPER)
    expect(await screen.findByRole('heading', { name: 'Workspace settings' })).toBeInTheDocument()
    expect(address()).toHaveTextContent(/^\/workspace-settings$/)
    expect(screen.queryByRole('region', { name: 'Boards section' })).not.toBeInTheDocument()
  })

  it('leave every other path under the page not found', async () => {
    renderAt('/workspace-settings/elsewhere', ACME)
    expect(await screen.findByText('Page not found')).toBeInTheDocument()
  })
})
