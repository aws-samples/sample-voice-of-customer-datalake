/**
 * Administration → Sources → Source settings (7.59.00, DataSourcesPage.tsx; 7.54.00's Data sources): This workspace |
 * Deployment.
 *
 * The real API client runs against a stubbed `fetch`, so these specs read the request headers themselves. In the
 * deployment's scope (`?scope=deployment`, a platform admin's, inside a workspace) no request of the page carries
 * `X-Workspace-Id` (the credentials' status, read and save, the schedules and their pauses, a reset, the GitHub Issues
 * card's App sign-in and the Apps it lists), and the two-sentence notice says what these sources feed;
 * `/admin/sources/plugins/github_issues?scope=deployment` opens the GitHub Issues card, scrolled into view. In this
 * workspace's scope every request but the deployment-only schedule switch names the workspace; since 8.00.00 the card
 * signs in with the workspace's own GitHub App too, listed with the workspace's header (a workspace's run mints only
 * for an App that workspace connected, plugins/github_issues/ingestor). The cards come health first; Email inbox,
 * Radar and Integrations are Sources' other sections (no fold).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { stubElementScrollIntoView } from '@test/stubScrollTo'
import { ACME } from '@test/workspaceFixtures'
import { fetchMock, installFetchMock, requestHeaders, requestUrl } from '@test/fetch-mock'
import type { PluginManifest } from '../../plugins/types'

const API = 'https://api.example.com'
vi.mock('../../store/configStore', () => import('@test/api-mocks').then((m) => m.configStoreMock('https://api.example.com')))
vi.mock('../../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../runtimeConfig')>(),
  ...(await import('@test/api-mocks')).runtimeConfigMock('https://api.example.com'),
}))
vi.mock('../../services/auth', () => import('@test/api-mocks').then((m) => m.authServiceMock()))
vi.mock('../../components/S3ImportExplorer/S3ImportExplorer', () => ({ default: () => null }))

const ISSUES = 'github_issues'
const issuesManifest: PluginManifest = {
  id: ISSUES, name: 'GitHub Issues', icon: 'GitHub', enabled: true, hasIngestor: true, hasWebhook: true, hasS3Trigger: false,
  config: [
    { key: 'repos', label: 'Repositories', type: 'textarea', required: true, secret: false },
    { key: 'token', label: 'Fine-grained token (read-only Issues + Metadata)', type: 'password', required: false, secret: true },
    { key: 'github_app_id', label: 'GitHub App id (optional)', type: 'text', required: false, secret: false },
  ],
}
const scraperManifest: PluginManifest = {
  id: 'webscraper', name: 'Web scraper', icon: 'Web', enabled: true, hasIngestor: true, hasWebhook: false, hasS3Trigger: false, config: [],
}
const plugins = { list: [issuesManifest] }
vi.mock('../../plugins', () => ({ getEnabledPlugins: () => plugins.list }))

import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { setDeploymentMoved } from '../../workspace/workspacesRequired'
import DataSourcesPage from './DataSourcesPage'

const TRIPPED = { tripped: true, tripped_at: '2026-11-16T09:00:00Z', failure_count: 5, last_error: 'HTTPError: 429' }
const CLOSED = { tripped: false, tripped_at: null, failure_count: 0, last_error: null }
const APPS = { apps: [{ app_id: '271828', slug: 'voc-agents-3f9a2c', owner: 'example-org', owner_type: 'Organization',
  html_url: 'https://github.com/apps/voc-agents-3f9a2c', webhook: true, connections: [], created_at: null, created_by: null,
  version: 1 }], limit: 5 }
/** What the stubbed API answers, by `<METHOD> <path>` (the query left out). */
const ANSWERS: Readonly<Record<string, unknown>> = {
  'GET /integrations/status': { [ISSUES]: { configured: true, credentials_set: ['repos'] } },
  'GET /sources/status': { sources: { [ISSUES]: { enabled: true, exists: true, circuit: TRIPPED } } },
  [`GET /integrations/${ISSUES}/credentials`]: { github_app_id: '271828' },
  [`PUT /integrations/${ISSUES}/credentials`]: { success: true, message: 'Saved' },
  [`POST /sources/${ISSUES}/reset`]: { success: true, source: ISSUES, enabled: true, circuit: CLOSED },
  'GET /agents/engineering/github-apps': APPS,
}
/** What the card sends as `useTheCard` drives it, in either scope (the App sign-in's list included). */
const CARD_REQUESTS = new Set([
  'GET /integrations/status', 'GET /sources/status', `POST /sources/${ISSUES}/reset`,
  `GET /integrations/${ISSUES}/credentials`, 'GET /agents/engineering/github-apps', `PUT /integrations/${ISSUES}/credentials`,
])
/** The schedule switch is the deployment's wherever it is pressed (api/client.ts enableSource, disableSource). */
const DEPLOYMENT_ONLY = new Set([`PUT /sources/${ISSUES}/enable`, `PUT /sources/${ISSUES}/disable`])
/** The caller's role in the current workspace (workspace/useScopeAdmin.ts): the app's own read, not the card's. */
const ROLE_READ = 'GET /me/workspaces/current'

interface Sent { readonly request: string; readonly workspace: string | undefined }

/** A request's method, as `fetch` was given it (`GET` when the init names none). */
function methodOf(init: unknown): string {
  return typeof init === 'object' && init !== null && 'method' in init && typeof init.method === 'string' ? init.method : 'GET'
}

/** Every request the page sent: `<METHOD> <path>` and the `X-Workspace-Id` it carried. */
function sent(): Sent[] {
  return fetchMock().mock.calls.map((call: unknown[], index) => ({
    request: `${methodOf(call[1])} ${new URL(requestUrl(index)).pathname}`,
    workspace: requestHeaders(index)['X-Workspace-Id'],
  })).filter((s) => s.request !== ROLE_READ)
}

beforeEach(() => {
  installFetchMock().mockImplementation((url: string, init: unknown) => {
    const key = `${methodOf(init)} ${new URL(url).pathname}`
    return Promise.resolve(key in ANSWERS
      ? { ok: true, status: 200, json: () => Promise.resolve(ANSWERS[key]) }
      : { ok: false, status: 404, text: () => Promise.resolve('{"error":"Not found"}') })
  })
  act(() => setCurrentWorkspace(ACME))
})
afterEach(() => {
  setCurrentWorkspace(null)
  plugins.list = [issuesManifest]
})

/** The section at `path` for a platform admin (`isPlatformAdmin` false: a plain administrator). */
const pageAt = (path: string, isPlatformAdmin = true) => (
  <TestRouter initialEntries={[path]}>
    <DataSourcesPage apiEndpoint={`${API}/`} isAdmin isPlatformAdmin={isPlatformAdmin} />
  </TestRouter>)

/** Data sources at `path` for a platform admin (`isPlatformAdmin` false: a plain administrator). */
const renderPage = (path: string, isPlatformAdmin = true) => renderWithQueryClient(pageAt(path, isPlatformAdmin))

/** The deployment's sources (`?scope=deployment`). */
const renderDeployment = (path = '/admin/sources/plugins') => renderPage(`${path}?scope=deployment`)

/** Reset the card's pause, open it and save its credentials (it opens on its App sign-in: choosing the token back). */
async function useTheCard() {
  const user = userEvent.setup()
  await user.click(await screen.findByRole('button', { name: 'Reset' }))
  await user.click(screen.getByRole('button', { name: /GitHub Issues/ }))
  await user.click(await screen.findByRole('button', { name: 'Use a fine-grained token instead' }))
  await user.click(screen.getByRole('button', { name: /save/i }))
  await waitFor(() => { expect(sent().map((s) => s.request)).toContain(`PUT /integrations/${ISSUES}/credentials`) })
}

describe("the deployment's Data sources", () => {
  it('sends no X-Workspace-Id on any request inside a workspace, the App sign-in included', async () => {
    renderDeployment()
    await useTheCard()

    expect(new Set(sent().map((s) => s.request))).toStrictEqual(CARD_REQUESTS)
    expect(sent().filter((s) => s.workspace !== undefined)).toStrictEqual([])
  })

  it('says in two sentences what its sources feed and who reads it, and offers the switch back', async () => {
    renderDeployment()
    expect(screen.getByRole('note')).toHaveTextContent(
      'These sources bring in deployment-wide feedback, outside every workspace. It is the only feedback the engineering automations read.')
    expect(screen.getByRole('radio', { name: 'Deployment' })).toHaveAttribute('aria-checked', 'true')
    expect(await screen.findByRole('button', { name: /GitHub Issues/ })).toBeInTheDocument()
  })

  it('opens the GitHub Issues card from /admin/sources/plugins/github_issues?scope=deployment, scrolled into view', async () => {
    const restore = stubElementScrollIntoView()
    try {
      renderDeployment(`/admin/sources/plugins/${ISSUES}`)
      expect(screen.getByRole('button', { name: /GitHub Issues/ })).toHaveAttribute('aria-expanded', 'true')
      expect(await screen.findByText(/Signs in with your GitHub App/)).toBeInTheDocument()
      expect(Element.prototype.scrollIntoView).toHaveBeenCalledTimes(1)
    } finally {
      restore()
    }
  })

  it('keeps the card closed on the page\'s own address', () => {
    renderDeployment()
    expect(screen.getByRole('button', { name: /GitHub Issues/ })).toHaveAttribute('aria-expanded', 'false')
  })
})

describe("this workspace's sources (the page's default)", () => {
  // 8.00.00: a workspace has its own GitHub Apps (Agents → Connections in it), so its card signs in with them too.
  it("still names the workspace on every request but the schedule switch, the App sign-in's list included", async () => {
    renderPage('/admin/sources/plugins')
    await useTheCard()

    const requests = sent().filter((s) => !DEPLOYMENT_ONLY.has(s.request))
    expect(new Set(requests.map((s) => s.request))).toStrictEqual(CARD_REQUESTS)
    expect(requests.filter((s) => s.workspace !== ACME.id)).toStrictEqual([])
  })

  it('switches to the deployment as a radio group (This workspace checked), with no notice yet', async () => {
    renderPage('/admin/sources/plugins')
    const user = userEvent.setup()
    expect([screen.getByRole('radio', { name: 'This workspace' }).getAttribute('aria-checked'), screen.queryByRole('note')])
      .toStrictEqual(['true', null])
    await user.click(screen.getByRole('radio', { name: 'Deployment' }))
    expect(await screen.findByRole('note')).toHaveTextContent('deployment-wide feedback')
  })

  it('moves between the scopes by the arrow keys, choosing the one it moves to', async () => {
    renderPage('/admin/sources/plugins')
    const user = userEvent.setup()
    await user.click(screen.getByRole('radio', { name: 'This workspace' }))
    await user.keyboard('{ArrowRight}')
    const deployment = screen.getByRole('radio', { name: 'Deployment' })
    expect([deployment.getAttribute('aria-checked'), document.activeElement === deployment]).toStrictEqual(['true', true])
    expect(await screen.findByRole('note')).toHaveTextContent('deployment-wide feedback')
  })

  it("once the deployment has moved into default, offers no Deployment scope and shows the workspace's, ?scope=deployment too", () => {
    // The route split: a Reset or a credential save naming no workspace is the 409 workspace_required after the move.
    act(() => setDeploymentMoved(true))
    try {
      renderDeployment()
      expect(screen.queryByRole('radiogroup')).toBeNull()
      // It says where the deployment's sources went, linking there with a full page load.
      expect(screen.getByRole('note')).toHaveTextContent("these settings are the default workspace's")
      expect(screen.getByRole('link', { name: 'Open them in the default workspace' }))
        .toHaveAttribute('href', '/workspace/default/admin/sources/plugins')
    } finally {
      act(() => setDeploymentMoved(false))
    }
  })

  // 7.569.00's commit review: a deep link to one source's card in the Deployment scope (the readiness fix, the setup
  // guide: deploymentSourcePath) must not lose the source it opened once moved.
  // (A source with no card here, so nothing scrolls into view: only the address is read.)
  it("keeps the source a deep link opened, linking to that source's card in default", () => {
    act(() => setDeploymentMoved(true))
    try {
      renderDeployment('/admin/sources/plugins/sales_csv')
      expect(screen.getByRole('link', { name: 'Open them in the default workspace' }))
        .toHaveAttribute('href', '/workspace/default/admin/sources/plugins/sales_csv')
    } finally {
      act(() => setDeploymentMoved(false))
    }
  })

  it('says nothing of the move to a platform administrator who did not ask for the Deployment scope', () => {
    act(() => setDeploymentMoved(true))
    try {
      renderPage('/admin/sources/plugins')
      expect([screen.queryByRole('radiogroup'), screen.queryByTestId('moved-to-default')]).toStrictEqual([null, null])
    } finally {
      act(() => setDeploymentMoved(false))
    }
  })

  it('offers no switch to a plain administrator', () => {
    renderPage('/admin/sources/plugins', false)
    expect(screen.queryByRole('radiogroup')).not.toBeInTheDocument()
  })

  it('offers no switch outside a workspace, where the page is the deployment\'s', () => {
    act(() => setCurrentWorkspace(null))
    renderPage('/admin/sources/plugins')
    expect([screen.queryByRole('radiogroup'), screen.getByRole('note')]).toStrictEqual([null, expect.anything()])
  })

  it('puts a paused source on top (health first)', async () => {
    plugins.list = [scraperManifest, issuesManifest]
    renderPage('/admin/sources/plugins')
    await waitFor(() => {
      expect(screen.getAllByRole('button', { name: /GitHub Issues|Web Scraper/ }).map((b) => b.textContent))
        .toStrictEqual([expect.stringContaining('GitHub Issues'), expect.stringContaining('Web Scraper')])
    })
  })

  it('folds nothing: Email inbox, Radar and Integrations are the other sections of Sources', () => {
    renderPage('/admin/sources/plugins')
    expect(screen.queryByRole('button', { name: 'Advanced' })).not.toBeInTheDocument()
  })
})
