/**
 * Members → Category access (the owner's (i), 2026-12-08): a workspace's admins set which categories and sources
 * each of its members sees there, from the member's row. The dialog reads and saves that workspace's own row (its
 * categories, its sources, its id in `X-Workspace-Id`, the member by sub), never the deployment's; a viewer or an
 * editor gets no such button. A row without an email has it too: the member is named by sub, not by an address.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../../test/query-client'
import { TestRouter } from '../../test/TestRouter'
import { defined } from '../../test/defined'
import { ACME, JUNIPER } from '../../test/workspaceFixtures'

const scopes = vi.hoisted(() => {
  const categories: unknown[] = []
  const sources: unknown[] = []
  return { categories, sources }
})
vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../hooks/useCategories', () => ({
  useCategoriesConfig: (scope: unknown) => {
    scopes.categories.push(scope)
    return { isLoading: false, data: { categories: [{ id: 'cat_delivery', name: 'delivery', description: 'Delivery', subcategories: [] }] } }
  },
}))
vi.mock('../../hooks/useDimensions', () => ({
  useSourceProfiles: (scope: unknown) => {
    scopes.sources.push(scope)
    return { isLoading: false, data: [] }
  },
}))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { useAuthStore } from '../../store/authStore'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import type { CurrentWorkspace } from '../../workspace/currentWorkspace'
import Members from './Members'

const MEMBERS = '/me/workspaces/current/members'
const VIC_ACCESS = '/users/sub-vic/category-access'
const ADA = { sub: 'sub-ada', role: 'admin', email: 'ada@example.com', name: 'Ada Admin', joined_at: '' }
const VIC = { sub: 'sub-vic', role: 'viewer', email: 'vic@example.com', name: '', joined_at: '' }
const ERASED = { sub: 'sub-gone', role: 'viewer', email: '', name: 'Former Member', joined_at: '' }
const GRANT = { success: true, all: true, categories: ['*'], sources: null, owned_categories: [], updated_at: null }

/** The server's answers the page reads on entering `workspace`: the caller's workspaces, its role there, the list. */
const pageRoutes = (workspace: CurrentWorkspace): Record<string, RouteHandler> => ({
  [`GET ${MEMBERS}`]: () => ({ next_cursor: null, members: [ADA, VIC, ERASED] }),
  'GET /me/workspaces/current': () => ({ workspace }),
  'GET /me/workspaces': () => ({ workspaces: [ACME, JUNIPER] }),
})

/** Members inside `workspace`, as Ada (who holds no deployment group), with `routes` answered too. */
function renderPage(workspace: CurrentWorkspace, routes: Record<string, RouteHandler> = {}) {
  useAuthStore.setState({ user: { sub: 'sub-ada', username: 'ada', email: 'ada@example.com', groups: ['users'] } })
  routeFetchApi({ ...pageRoutes(workspace), ...routes })
  act(() => setCurrentWorkspace(workspace))
  const page = <TestRouter initialEntries={['/members']}><Members /></TestRouter>
  return render(<QueryClientProvider client={createTestQueryClient()}>{page}</QueryClientProvider>)
}

/** The member's list item, from the line that names them. */
const row = (who: string): HTMLElement => defined(screen.getByText(who).closest('li') ?? undefined, who)

beforeEach(() => {
  scopes.categories.length = 0
  scopes.sources.length = 0
  resetFetchApi()
})
afterEach(() => {
  useAuthStore.setState({ user: null })
  setCurrentWorkspace(null)
})

describe("Members → a member's category access, for a workspace admin", () => {
  /** Opens Vic's dialog, picks Delivery only and saves; answers the PUT's handler. */
  async function saveDeliveryOnly() {
    const user = userEvent.setup()
    const saved = vi.fn<RouteHandler>(() => ({ ...GRANT, all: false, categories: ['delivery'] }))
    renderPage(ACME, { [`GET ${VIC_ACCESS}`]: () => GRANT, [`PUT ${VIC_ACCESS}`]: saved })
    await user.click(await screen.findByRole('button', { name: 'Category access for vic@example.com' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(await within(dialog).findByRole('radio', { name: 'Only selected categories' }))
    await user.click(within(dialog).getByRole('checkbox', { name: /Delivery/ }))
    await user.click(within(dialog).getByRole('button', { name: 'Save Changes' }))
    await waitFor(() => expect(saved).toHaveBeenCalledWith({ categories: ['delivery'], sources: null }))
  }

  it("reads and saves the member's row in this workspace, named by its id and the member by sub, then says so", async () => {
    await saveDeliveryOnly()
    expect(fetchApi).toHaveBeenCalledWith(VIC_ACCESS, { method: 'GET' }, { workspaceId: ACME.id })
    expect(fetchApi).toHaveBeenCalledWith(VIC_ACCESS, expect.objectContaining({ method: 'PUT' }), { workspaceId: ACME.id })
    expect(await screen.findByRole('status')).toHaveTextContent('Category access saved for vic@example.com.')
  })

  it("lists this workspace's own categories and sources and says where the access applies", async () => {
    renderPage(ACME, { [`GET ${VIC_ACCESS}`]: () => GRANT })
    await userEvent.click(await screen.findByRole('button', { name: 'Category access for vic@example.com' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByText(`This access applies in ${ACME.name} only. What this person sees on the deployment and in other workspaces is set there.`)).toBeInTheDocument()
    expect(within(dialog).getByText("People in the deployment's administrators group always see every category here, whatever is saved.")).toBeInTheDocument()
    await userEvent.click(await within(dialog).findByRole('radio', { name: 'Only selected categories' }))
    await userEvent.click(within(dialog).getByRole('radio', { name: /selected sources/i }))
    // Every scope named is this workspace's (the app's label hook names none: the current workspace's too).
    expect(new Set([...scopes.categories, ...scopes.sources].filter((scope) => scope !== undefined))).toStrictEqual(new Set(['workspace']))
  })

  it('offers the editor on a row without an email too, saving that member by sub', async () => {
    const saved = vi.fn<RouteHandler>(() => GRANT)
    renderPage(ACME, { 'GET /users/sub-gone/category-access': () => GRANT, 'PUT /users/sub-gone/category-access': saved })
    expect(await screen.findByText('Former Member')).toBeInTheDocument()
    await userEvent.click(await within(row('Former Member')).findByRole('button', { name: 'Category access for Former Member' }))
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Save Changes' }))
    await waitFor(() => expect(saved).toHaveBeenCalledWith({ categories: ['*'], sources: null }))
  })
})

describe("Members → a member's category access, for an editor or a viewer", () => {
  it('offers no editor', async () => {
    renderPage(JUNIPER)
    expect(await screen.findByText('vic@example.com')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Category access for/ })).not.toBeInTheDocument()
  })
})
