/**
 * The workspace's settings page: not a page outside a workspace; the brand, which its admins save (also outside the
 * deployment's `admins`) and everyone else reads, a refusal said in words; the plugins the deployment offers, with
 * Enable and Disable for an admin only, an enable the server holds back said as such and offered no more; the name,
 * which everyone reads and its admins rename; the delete, for its admins on a deployment that turns it on only; the
 * workspace's own logs and Kiro API key (8.00.00), for its admins on this page only.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../../test/query-client'
import { TestRouter } from '../../test/TestRouter'
import { ACME, JUNIPER } from '../../test/workspaceFixtures'

// The page reads the brand through `api` and the plugins through `fetchApi`: both answer from the routed double.
vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => ({
  ...m.fetchApiClientModule(),
  api: {
    getBrandSettings: () => m.fetchApi('/settings/brand'),
    saveBrandSettings: (settings: unknown) => m.fetchApi('/settings/brand', { method: 'PUT', body: JSON.stringify(settings) }),
    getCategoriesConfig: () => m.fetchApi('/settings/categories'),
    saveCategoriesConfig: (config: unknown) => m.fetchApi('/settings/categories', { method: 'PUT', body: JSON.stringify(config) }),
  },
})))

// The AI models card (Administration's, its own tests: AiModelSection.test.tsx): here only who is shown it and whether
// it offers Check again.
vi.mock('../Settings/AiModelSection', () => ({
  default: ({ isAdmin, canCheckAgain }: { isAdmin: boolean; canCheckAgain?: boolean }) => (
    <section aria-label="AI models" data-admin={String(isAdmin)} data-check-again={String(canCheckAgain)} />
  ),
}))

// The logs and the Kiro API key (Administration's, their own tests: LogsSection.test.tsx, KiroKeyCard.test.tsx): here
// only who is shown them, and that the logs come without the deployment's system errors and alerts.
vi.mock('../Settings/LogsSection', () => ({
  default: ({ withDeploymentViews }: { withDeploymentViews?: boolean }) => (
    <section aria-label="Logs" data-deployment-views={String(withDeploymentViews ?? true)} />
  ),
}))
vi.mock('../Settings/KiroKeyCard', () => ({ default: () => <section aria-label="Kiro CLI" /> }))

/** Whether the caller is in the deployment's `admins` (useIsAdmin; the test build has no Cognito, so it is mocked). */
const groups = vi.hoisted(() => ({ deploymentAdmin: false }))
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(),
  useIsAdmin: () => groups.deploymentAdmin,
}))

/** Whether the mocked deployment turns the workspace delete on (config.json `features.workspaceDelete`). */
const deployment = vi.hoisted(() => ({ workspaceDelete: false, engineering: true }))
vi.mock('../../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../runtimeConfig')>(),
  isWorkspaceDeleteAvailable: () => deployment.workspaceDelete,
  isEngineeringAvailable: () => deployment.engineering,
}))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { ApiError } from '../../lib/errors'
import { useAuthStore } from '../../store/authStore'
import { useConfigStore } from '../../store/configStore'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import type { CurrentWorkspace } from '../../workspace/currentWorkspace'
import { setDeploymentMoved } from '../../workspace/workspacesRequired'
import WorkspaceSettings, { WorkspaceSettingsCards } from './WorkspaceSettings'

const PLUGINS = '/me/workspaces/current/plugins'
const BRAND = { brand_name: 'Acme Outfitters', brand_handles: ['@acme'], hashtags: ['#trail'], urls_to_track: ['https://example.com/reviews'] }
const OFFERED = [{ id: 'webscraper', enabled: false }, { id: 'github_issues', enabled: true, enabled_at: '2026-11-01T09:00:00Z' }]

/** Route the reads the page and its cards make, and make `workspace` the current one. */
function arrangeWorkspace(workspace: CurrentWorkspace | null, routes: Record<string, RouteHandler> = {}) {
  routeFetchApi({
    'GET /me/workspaces': () => ({ workspaces: [ACME, JUNIPER] }),
    'GET /me/workspaces/current': () => ({ workspace }),
    'GET /settings/brand': () => BRAND,
    [`GET ${PLUGINS}`]: () => ({ plugins: OFFERED }),
    // The workspace's own categories, dimensions and source profiles (the header names it: the routed double
    // answers what the server answers inside the workspace).
    'GET /settings/categories': () => ({ categories: [{ id: 'trail_gear', name: 'trail_gear', description: 'Trail gear', subcategories: [] }] }),
    'GET /settings/dimensions': () => ({ dimensions: [], updated_at: null }),
    'GET /settings/sources': () => ({ sources: [{ id: 'webscraper', label: 'Trail reviews', pii: 'redact', retention_days: null, restricted: false, dimension_defaults: {}, tags: [] }] }),
    'GET /scrapers': () => ({ scrapers: [] }),
    'GET /me/workspaces/current/export': () => ({ export: null }),
    ...routes,
  })
  act(() => setCurrentWorkspace(workspace))
  // The browser's config is each person's own, per workspace (8.00.00): entering the workspace (and signing in, in
  // beforeEach) switches to that record, which starts without the API resetFetchApi pointed the earlier one at.
  useConfigStore.setState((s) => ({ config: { ...s.config, apiEndpoint: 'https://api.example.com' } }))
}

function renderPage(workspace: CurrentWorkspace | null, routes: Record<string, RouteHandler> = {}) {
  arrangeWorkspace(workspace, routes)
  return render(
    <QueryClientProvider client={createTestQueryClient()}>
      <TestRouter initialEntries={['/workspace-settings']}><WorkspaceSettings /></TestRouter>
    </QueryClientProvider>,
  )
}

const brandName = () => screen.findByLabelText('Brand Name')

beforeEach(() => {
  resetFetchApi()
  deployment.workspaceDelete = false
  deployment.engineering = true
  groups.deploymentAdmin = false
  // Not in the deployment's `admins`: inside a workspace only the workspace's role counts.
  useAuthStore.setState({ user: { username: 'ada', email: 'ada@example.com', groups: ['users'], sub: 'sub-ada' } })
})
afterEach(() => {
  setCurrentWorkspace(null)
  useAuthStore.setState({ user: null })
})

describe('WorkspaceSettings outside a workspace', () => {
  it('is not a page and reads nothing', async () => {
    renderPage(null)
    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
    // Past every pending query and effect, so a late read would have been made by now.
    await act(async () => { await new Promise((resolve) => { setTimeout(resolve, 50) }) })
    expect(fetchApi).not.toHaveBeenCalledWith(PLUGINS)
  })
})

describe('WorkspaceSettings: the brand', () => {
  it('lets a workspace admin outside the deployment admins edit and save it', async () => {
    const saved = vi.fn<RouteHandler>((body) => ({ success: true, settings: body }))
    renderPage(ACME, { 'PUT /settings/brand': saved })
    await waitFor(async () => expect(await brandName()).toHaveValue('Acme Outfitters'))
    await userEvent.clear(await brandName())
    await userEvent.type(await brandName(), 'Acme Outfitters Trail Gear')
    await userEvent.click(screen.getByRole('button', { name: 'Save Changes' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Saved')
    expect(saved).toHaveBeenCalledWith({ ...BRAND, brand_name: 'Acme Outfitters Trail Gear' })
  })

  it('shows it read-only to an editor, with who may change it and no Save', async () => {
    renderPage(JUNIPER)
    await waitFor(async () => expect(await brandName()).toHaveValue('Acme Outfitters'))
    expect(await brandName()).toBeDisabled()
    expect(screen.getByText("Only this workspace's admins can change its brand. You can view it here.")).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save Changes' })).not.toBeInTheDocument()
  })

  it('takes the role the server applies over the membership row', async () => {
    renderPage(JUNIPER, { 'GET /me/workspaces/current': () => ({ workspace: { ...JUNIPER, role: 'admin' } }) })
    expect(await screen.findByRole('button', { name: 'Save Changes' })).toBeEnabled()
  })

  it("says the server's 403 in words: only the workspace's admins change its brand", async () => {
    renderPage(ACME, { 'PUT /settings/brand': () => { throw new ApiError(403, 'Workspace admin access required') } })
    await userEvent.click(await screen.findByRole('button', { name: 'Save Changes' }))
    expect(await screen.findByRole('alert')).toHaveTextContent("Only this workspace's admins can change its brand.")
  })
})

describe("WorkspaceSettings: the workspace's categories, dimensions and source policies", () => {
  it("gives a workspace admin outside the deployment admins the workspace's own editors", async () => {
    renderPage(ACME)
    expect(await screen.findByRole('region', { name: 'Categories' })).toHaveTextContent(/A new workspace has none/)
    expect((await screen.findAllByText('Trail gear')).length).toBeGreaterThan(0)
    expect(screen.getByRole('region', { name: 'Dimensions' })).toBeInTheDocument()
  })

  it("keeps the workspace's own editors once the deployment has moved: the page Administration's notice links to", async () => {
    // The route split: Administration's Deployment-scope Categories and Dimensions link here in default
    // (workspace/MovedToDefaultNotice.tsx); this page must be the editors, never that notice again.
    setDeploymentMoved(true)
    try {
      renderPage({ ...ACME, slug: 'default' })
      expect(await screen.findByRole('region', { name: 'Categories' })).toBeInTheDocument()
      expect([screen.getByRole('region', { name: 'Dimensions' }), screen.queryByTestId('moved-to-default')])
        .toStrictEqual([expect.anything(), null])
    } finally {
      setDeploymentMoved(false)
    }
  })

  it("edits the workspace's profiles with no retention field: the deployment's window applies", async () => {
    renderPage(ACME)
    const sources = await screen.findByRole('region', { name: 'Source policies' })
    expect(await within(sources).findByRole('region', { name: 'Trail reviews' })).toBeInTheDocument()
    expect(within(sources).getByText(/Retention windows are the deployment's/)).toBeInTheDocument()
    expect(within(sources).queryByLabelText('Keep reviews forever')).not.toBeInTheDocument()
  })

  it("offers its admins the workspace's own reprocess beside its categories, sent in the workspace", async () => {
    const started = vi.fn<RouteHandler>(() => ({ job: null }))
    renderPage(ACME, {
      'GET /settings/categories/reprocess': () => ({ job: null }),
      'POST /settings/categories/reprocess': started,
    })
    const categories = await screen.findByRole('region', { name: 'Categories' })
    const panel = await within(categories).findByRole('region', { name: 'Reprocess existing feedback' })
    expect(panel).toHaveTextContent("Only this workspace's reviews are read and updated in place")
    await userEvent.click(within(panel).getByRole('button', { name: 'Start reprocessing' }))
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Start reprocessing' }))
    await waitFor(() => expect(started).toHaveBeenCalledWith({ mode: 'processed', include_manual: false, days: 0 }))
    // The workspace's own job: the call names the current workspace ('workspace' scope, never 'deployment').
    const sent = fetchApi.mock.calls.filter(([endpoint]) => endpoint === '/settings/categories/reprocess')
    expect(sent.length).toBeGreaterThan(0)
    expect(sent.every((call) => call[2] === 'workspace')).toBe(true)
  })

  it('tells any other member who changes them, and shows no editor', async () => {
    renderPage(JUNIPER)
    expect(await screen.findByText("Only this workspace's admins can change its categories, dimensions and source policies."))
      .toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Categories' })).not.toBeInTheDocument()
  })
})

describe('WorkspaceSettings: the plugins', () => {
  it('lists every plugin the deployment offers by name, with whether the workspace turned it on', async () => {
    renderPage(JUNIPER)
    const list = await screen.findByRole('list', { name: 'Plugins this deployment offers' })
    expect(list).toHaveTextContent(/Web Scraper\s*Off/)
    expect(list).toHaveTextContent(/GitHub Issues\s*On/)
    expect(screen.getByText("Only this workspace's admins can turn plugins on or off.")).toBeInTheDocument()
  })

  it('offers an editor no Enable or Disable', async () => {
    renderPage(JUNIPER)
    await screen.findByRole('list', { name: 'Plugins this deployment offers' })
    expect(screen.queryByRole('button', { name: /^(Enable|Disable) / })).not.toBeInTheDocument()
  })

  it('enables a plugin for the workspace and reads the list back', async () => {
    const server = { plugins: OFFERED }
    const change = vi.fn<RouteHandler>(() => {
      server.plugins = OFFERED.map((plugin) => (plugin.id === 'webscraper' ? { ...plugin, enabled: true } : plugin))
      return { plugin: { id: 'webscraper', enabled: true, enabled_at: '2026-11-13T09:00:00Z', enabled_by: 'sub-ada' } }
    })
    renderPage(ACME, { [`GET ${PLUGINS}`]: () => server, [`PUT ${PLUGINS}/webscraper`]: change })
    await userEvent.click(await screen.findByRole('button', { name: 'Enable Web Scraper for this workspace' }))
    expect(await screen.findByRole('button', { name: 'Disable Web Scraper for this workspace' })).toBeEnabled()
    expect(change).toHaveBeenCalledWith({ enabled: true })
    expect(screen.getByRole('list', { name: 'Plugins this deployment offers' })).toHaveTextContent(/Web Scraper\s*On/)
  })

  it('says a change made meanwhile in words, and offers Enable again', async () => {
    renderPage(ACME, {
      [`PUT ${PLUGINS}/webscraper`]: () => { throw new ApiError(409, "The workspace's plugins changed meanwhile: reload them and try again") },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Enable Web Scraper for this workspace' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/changed meanwhile/)
    expect(screen.getByRole('button', { name: 'Enable Web Scraper for this workspace' })).toBeEnabled()
  })

  it('disables an enabled plugin and reads the list back', async () => {
    const server = { plugins: OFFERED }
    const change = vi.fn<RouteHandler>(() => {
      server.plugins = OFFERED.map((plugin) => ({ id: plugin.id, enabled: false }))
      return { plugin: { id: 'github_issues', enabled: false } }
    })
    renderPage(ACME, { [`GET ${PLUGINS}`]: () => server, [`PUT ${PLUGINS}/github_issues`]: change })
    await userEvent.click(await screen.findByRole('button', { name: 'Disable GitHub Issues for this workspace' }))
    expect(await screen.findByRole('button', { name: 'Enable GitHub Issues for this workspace' })).toBeEnabled()
    expect(change).toHaveBeenCalledWith({ enabled: false })
  })

  it('says any other refusal in words, and keeps Enable offered', async () => {
    renderPage(ACME, { [`PUT ${PLUGINS}/webscraper`]: () => { throw new ApiError(403, 'You are no longer an admin of this workspace') } })
    await userEvent.click(await screen.findByRole('button', { name: 'Enable Web Scraper for this workspace' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('You are no longer an admin of this workspace. Reload the page.')
    expect(screen.getByRole('button', { name: 'Enable Web Scraper for this workspace' })).toBeEnabled()
  })

  it('offers Try again when the list cannot be read', async () => {
    const list = vi.fn<RouteHandler>(() => { throw new ApiError(500) })
    renderPage(ACME, { [`GET ${PLUGINS}`]: list })
    expect(await screen.findByRole('alert', {}, { timeout: 3000 })).toHaveTextContent('The plugins could not be loaded.')
    list.mockImplementation(() => ({ plugins: OFFERED }))
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('list', { name: 'Plugins this deployment offers' })).toBeInTheDocument()
  })
})

describe("WorkspaceSettings: the workspace's name and its delete", () => {
  it('shows every member the name and its address, and offers Rename to its admins only', async () => {
    renderPage(JUNIPER)
    const name = await screen.findByRole('region', { name: 'Workspace name' })
    expect(name).toHaveTextContent('Juniper Trail Co.')
    expect(name).toHaveTextContent('/workspace/juniper')
    expect(within(name).queryByRole('button', { name: 'Rename' })).not.toBeInTheDocument()
  })

  it('offers its admins the delete, last, on a deployment that turns it on', async () => {
    deployment.workspaceDelete = true
    renderPage(ACME)
    expect(within(await screen.findByRole('region', { name: 'Workspace name' })).getByRole('button', { name: 'Rename' })).toBeEnabled()
    const del = screen.getByRole('region', { name: 'Delete workspace' })
    // After the export it points to.
    const exportCard = screen.getByRole('region', { name: 'Export' })
    expect(exportCard.compareDocumentPosition(del) & Node.DOCUMENT_POSITION_FOLLOWING).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
    expect(within(del).getByRole('button', { name: 'Delete workspace…' })).toBeEnabled()
  })

  it('offers no delete on a deployment that does not turn it on, even to an admin', async () => {
    renderPage(ACME)
    await screen.findByRole('region', { name: 'Workspace name' })
    expect(screen.queryByRole('region', { name: 'Delete workspace' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete workspace…' })).not.toBeInTheDocument()
  })

  it('shows no delete to a member who is not an admin, even when the deployment turns it on', async () => {
    deployment.workspaceDelete = true
    renderPage(JUNIPER)
    await screen.findByRole('region', { name: 'Workspace name' })
    expect(screen.queryByRole('region', { name: 'Delete workspace' })).not.toBeInTheDocument()
  })
})

describe("WorkspaceSettings: the workspace's AI models (8.00.00)", () => {
  it("shows the workspace's admin its AI models, without Check again outside the deployment's admins", async () => {
    renderPage(ACME)
    const card = await screen.findByRole('region', { name: 'AI models' })
    expect(card).toHaveAttribute('data-admin', 'true')
    expect(card).toHaveAttribute('data-check-again', 'false')
  })

  it("offers Check again to a workspace admin who is also in the deployment's admins", async () => {
    groups.deploymentAdmin = true
    renderPage(ACME)
    expect(await screen.findByRole('region', { name: 'AI models' })).toHaveAttribute('data-check-again', 'true')
  })

  it('shows no AI models to a member who is not an admin', async () => {
    renderPage(JUNIPER)
    await screen.findByRole('region', { name: 'Workspace name' })
    expect(screen.queryByRole('region', { name: 'AI models' })).not.toBeInTheDocument()
  })
})

describe("WorkspaceSettings: the workspace's logs and Kiro API key (8.00.00)", () => {
  it("shows the workspace's admin outside the deployment's admins its own logs, without the deployment's views, and its Kiro key", async () => {
    renderPage(ACME)
    expect(await screen.findByRole('region', { name: 'Logs' })).toHaveAttribute('data-deployment-views', 'false')
    expect(screen.getByRole('region', { name: 'Kiro CLI' })).toBeInTheDocument()
  })

  it('offers no Kiro key while the engineering agents are off', async () => {
    deployment.engineering = false
    renderPage(ACME)
    await screen.findByRole('region', { name: 'Logs' })
    expect(screen.queryByRole('region', { name: 'Kiro CLI' })).not.toBeInTheDocument()
  })

  it('shows neither to a member who is not an admin', async () => {
    renderPage(JUNIPER)
    await screen.findByRole('region', { name: 'Workspace name' })
    expect([screen.queryByRole('region', { name: 'Logs' }), screen.queryByRole('region', { name: 'Kiro CLI' })])
      .toStrictEqual([null, null])
  })
})

describe('the cards as a section of Administration (Workspaces → This workspace, 7.59.00)', () => {
  it('is, as its own page, titled Workspace settings', async () => {
    renderPage(ACME)
    expect(await screen.findByRole('heading', { level: 1, name: 'Workspace settings' })).toBeInTheDocument()
  })

  it('shows the same cards under no page title, once the role is known', async () => {
    arrangeWorkspace(ACME)
    render(
      <QueryClientProvider client={createTestQueryClient()}>
        <TestRouter initialEntries={['/admin/workspaces/settings']}><WorkspaceSettingsCards workspace={ACME} /></TestRouter>
      </QueryClientProvider>,
    )
    expect(await screen.findByRole('region', { name: 'Workspace name' })).toBeInTheDocument()
    expect(await screen.findByLabelText('Brand Name')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { level: 1 })).not.toBeInTheDocument()
    // (Administration shows the logs and the Kiro key itself: This workspace does not repeat them)
    expect([screen.queryByRole('region', { name: 'Logs' }), screen.queryByRole('region', { name: 'Kiro CLI' })])
      .toStrictEqual([null, null])
  })
})
