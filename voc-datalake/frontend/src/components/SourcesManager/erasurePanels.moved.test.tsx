/**
 * Administration's two erasure panels once the deployment has moved into default ((e4)'s follow-up, 7.606.00;
 * erasureScope.ts): a whole source is erased in default, by its id, whichever workspace the admin is in, and only by
 * default's admins; an erasure by email is the deployment's (no `X-Workspace-Id`), reaching every workspace, its jobs
 * in a list of their own; the other fields still name the current workspace. Before the move nothing changes.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { supportProfile } from '@test/dimensionFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => ({
  ...m.fetchApiClientModule(),
  // The scope passed on as the client does (api/client.ts), so each scope's schedules can be told apart.
  api: { getSourcesStatus: (_sources?: string[], scope?: HeaderScope) => (scope === undefined
    ? m.fetchApi('/sources/status')
    : m.fetchApi('/sources/status', { method: 'GET' }, scope)) },
})))
vi.mock('../../api/invalidateFeedbackData', () => ({ invalidateFeedbackData: () => Promise.resolve() }))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import ErasurePanel from './ErasurePanel'
import SourceErasurePanel from './SourceErasurePanel'
import { defaultWorkspaceOf, personErasureScope, scopeKeyPart, wholeSourceScope } from './erasureScope'
import { normalizeSourceProfiles } from '../../api/sourceProfilesApi'
import type { HeaderScope } from '../../api/baseUrl'
import { setCurrentWorkspace, type CurrentWorkspace } from '../../workspace/currentWorkspace'
import { setDeploymentMoved } from '../../workspace/workspacesRequired'
import { ACME } from '../../test/workspaceFixtures'

const PROFILES = normalizeSourceProfiles({ sources: [supportProfile] })
const SOURCE = 'web_reviews_example'
const DEFAULT: CurrentWorkspace = { id: 'ws_01JCDEFA0000000000000000D1', name: 'Default', slug: 'default', role: 'admin' }
const IN_DEFAULT = { workspaceId: DEFAULT.id }
const job = (id: string, extra: Record<string, unknown>) => ({
  job_id: id, status: 'completed', value_hash: id.padEnd(64, '0'), deleted_items: 1, deleted_objects: 1,
  started_by: 'admin', created_at: '2026-01-01', finished_at: '2026-01-01T00:10:00Z', ...extra,
})
/** The whole-source erasure the panel starts, as default lists it (its own job: `workspace_id` default's). */
const defaultsSourceJob = job('er_dflt', { field: 'source', source: SOURCE, workspace_id: DEFAULT.id, status: 'running', phase: 'raw' })
const acmeAuthorJob = job('er_acme', { field: 'author', workspace_id: ACME.id })
const deploymentEmailJob = job('er_dply', {
  field: 'email', deployment_projects_walked: true, pins_walked: true, participants_walked: true, participants_complete: true,
})

/** The X-Workspace-Id scope each `<method> /settings/erasure` call asked for, in order. */
function erasureScopes(method: string): unknown[] {
  return fetchApi.mock.calls
    .filter(([path, options]) => path === '/settings/erasure' && (options?.method ?? 'GET') === method)
    .map((call) => call[2])
}

/** The list as each scope answers it: default's (named), the deployment's, and the current workspace's. */
function listIn(scope: HeaderScope | undefined) {
  if (typeof scope === 'object') return { jobs: [defaultsSourceJob], sources: [SOURCE] }
  return scope === 'deployment' ? { jobs: [deploymentEmailJob], sources: [SOURCE] } : { jobs: [acmeAuthorJob], sources: [] }
}

/** The schedules and the profiles as each scope answers them: default's (named) has SOURCE on, with its own label;
 *  the current workspace's (Acme's, no scope) has it off, and no profile for it. */
const DEFAULT_LABEL = "Default's review site"
function scopedSourceReads(endpoint: string, scope: HeaderScope | undefined): unknown {
  const named = typeof scope === 'object'
  if (endpoint === '/sources/status') return { sources: { [SOURCE]: { enabled: named } } }
  return { sources: named ? [{ ...supportProfile, id: SOURCE, label: DEFAULT_LABEL }] : [supportProfile] }
}

/** The routes, the caller holding `myDefault` (or not a member of default), the erasure list answered per scope;
 *  `/me/workspaces` says the move unless `moved` is false (its answer sets it: workspacesApi.list). */
function route(myDefault: CurrentWorkspace | null, moved = true) {
  act(() => setDeploymentMoved(moved))
  routeFetchApi({
    'GET /me/workspaces': () => ({ workspaces: [ACME, ...(myDefault ? [myDefault] : [])], ...(moved ? { deployment_moved: true } : {}) }),
    'GET /sources/status': () => ({ sources: {} }),
    'POST /settings/erasure': () => ({ job: defaultsSourceJob }),
  })
  const routed = fetchApi.getMockImplementation()
  fetchApi.mockImplementation((endpoint, options, scope) => {
    if (endpoint === '/settings/erasure' && options?.method === 'GET') return Promise.resolve(listIn(scope))
    const read = (options?.method ?? 'GET') === 'GET' && (endpoint === '/sources/status' || endpoint === '/settings/sources')
    if (read) return Promise.resolve(scopedSourceReads(endpoint, scope))
    return routed?.(endpoint, options, scope) ?? Promise.reject(new Error('API Error: 404'))
  })
}

beforeEach(() => {
  resetFetchApi()
  setCurrentWorkspace(ACME)
  route(DEFAULT)
})

afterEach(() => {
  act(() => setDeploymentMoved(false))
  setCurrentWorkspace(null)
})

describe('erasureScope', () => {
  it('sends an email as the deployment once moved, every other field and every field before it the workspace', () => {
    expect([
      personErasureScope('email', true), personErasureScope('author', true), personErasureScope('source_id', true),
      personErasureScope('email', false), personErasureScope('author', false),
    ]).toStrictEqual(['deployment', 'workspace', 'workspace', 'workspace', 'workspace'])
  })

  it("sends a whole source as the deployment before the move, and once moved to default for its admins only", () => {
    expect([
      wholeSourceScope(false, null), wholeSourceScope(false, DEFAULT), wholeSourceScope(true, DEFAULT),
      wholeSourceScope(true, { ...DEFAULT, role: 'editor' }), wholeSourceScope(true, null),
    ].map(({ scope }) => scope)).toStrictEqual(['deployment', 'deployment', IN_DEFAULT, null, null])
  })

  it("finds default by its slug, and keys each scope's list apart", () => {
    expect(defaultWorkspaceOf([ACME, DEFAULT])).toBe(DEFAULT)
    expect(defaultWorkspaceOf([ACME])).toBeNull()
    expect([scopeKeyPart('workspace'), scopeKeyPart('deployment'), scopeKeyPart(IN_DEFAULT)])
      .toStrictEqual(['workspace', 'deployment', `workspace:${DEFAULT.id}`])
  })
})

type Answer = NonNullable<ReturnType<typeof fetchApi.getMockImplementation>>

/** Every route as `answers` gives it (a 404 for none), but `/me/workspaces`, which `workspaces` answers. */
function readingWorkspaces(answers: Answer | undefined, workspaces: Answer): void {
  fetchApi.mockImplementation((endpoint, options, scope) => (endpoint === '/me/workspaces'
    ? workspaces(endpoint, options, scope)
    : answers?.(endpoint, options, scope) ?? Promise.reject(new Error('API Error: 404'))))
}

/** The whole-source panel rendered while the caller's workspaces can't be read (it can't tell whether they are one
 *  of default's admins): the routes as they answered before. Each test finds the panel's alert itself. */
function failedAccessCheck(): Answer | undefined {
  const answers = fetchApi.getMockImplementation()
  readingWorkspaces(answers, () => Promise.reject(new Error('API Error: 503')))
  renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
  return answers
}

describe('SourceErasurePanel once moved', () => {
  const panel = () => screen.findByRole('region', { name: 'Delete all data from a source' })

  /** Draws the panel and finds its section once default's role is read: the section is drawn again then (the form
   *  replaces the waiting line). */
  async function movedPanel() {
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    await screen.findByText(/this erases the source from the default workspace/)
    return panel()
  }

  it("lists default's sources and jobs, says so, and sends the erasure to default from another workspace", async () => {
    const user = userEvent.setup()
    const region = await movedPanel()
    await user.selectOptions(await within(region).findByLabelText('Source'), SOURCE)
    await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText(`Type ${SOURCE} to confirm`), SOURCE)
    await user.type(within(dialog).getByLabelText('Legal basis'), 'Contract with the review site ended')
    await user.click(within(dialog).getByRole('button', { name: 'Delete all data' }))
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual([IN_DEFAULT]))
    // Its progress is read from default's list, where the job names default (not the current workspace, Acme).
    expect(await within(region).findByText(SOURCE, { selector: 'p[role="status"] span' })).toBeInTheDocument()
    expect(new Set(erasureScopes('GET'))).toStrictEqual(new Set([IN_DEFAULT]))
  })

  it("names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)",
    async () => {
      const user = userEvent.setup()
      const region = await movedPanel()
      // Default's label names the source (Acme's profiles, passed in, have none for it).
      const picker = await within(region).findByLabelText('Source')
      expect(await within(picker).findByRole('option', { name: DEFAULT_LABEL })).toHaveValue(SOURCE)
      await user.selectOptions(picker, SOURCE)
      await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
      // Default's schedule is on (Acme's is off), so the dialog warns.
      expect(await within(await screen.findByRole('dialog')).findByRole('alert')).toHaveTextContent(
        `The schedule of ${SOURCE} is on.`)
      const reads = fetchApi.mock.calls.filter(([path]) => path === '/sources/status' || path === '/settings/sources')
      expect(new Set(reads.map(([path, , scope]) => `${path} ${JSON.stringify(scope)}`)))
        .toStrictEqual(new Set([`/sources/status ${JSON.stringify(IN_DEFAULT)}`, `/settings/sources ${JSON.stringify(IN_DEFAULT)}`]))
    })

  it("says the access check failed, not that the caller is no admin of default, and reads again on Try again (7.610.00)",
    async () => {
      const user = userEvent.setup()
      const answers = failedAccessCheck()
      const alert = await screen.findByRole('alert')
      expect([alert.textContent.includes("couldn't be checked"), erasureScopes('GET')]).toStrictEqual([true, []])
      expect(screen.queryByText(/only the default workspace's administrators can delete/)).toBeNull()
      // Read again, now answered: default's admin gets the form.
      fetchApi.mockImplementation(answers ?? (() => Promise.reject(new Error('API Error: 404'))))
      await user.click(within(alert).getByRole('button', { name: 'Try again' }))
      expect(await screen.findByText(/this erases the source from the default workspace/)).toBeInTheDocument()
    })

  it('shows Try again\'s read running as the access check, its button gone until it answers, one read (7.611.00)',
    async () => {
      const user = userEvent.setup()
      const answers = failedAccessCheck()
      const alert = await screen.findByRole('alert')
      // The read again is held open until the test answers it.
      const gate: { open?: () => void } = {}
      const held = new Promise<void>((resolve) => { gate.open = resolve })
      readingWorkspaces(answers, (endpoint, options, scope) => held.then(() => answers?.(endpoint, options, scope)))
      const reads = () => fetchApi.mock.calls.filter(([path]) => path === '/me/workspaces').length
      const before = reads()
      await user.click(within(alert).getByRole('button', { name: 'Try again' }))
      // While it reads: the access check's status, no alert, no button to press again.
      const checking = await screen.findByText('Checking your access to the default workspace…')
      expect([checking.getAttribute('role'), screen.queryByRole('alert'), screen.queryByRole('button', { name: 'Try again' }),
        reads() - before]).toStrictEqual(['status', null, null, 1])
      gate.open?.()
      expect(await screen.findByText(/this erases the source from the default workspace/)).toBeInTheDocument()
    })

  it("tells a caller who is not one of default's admins so, and reads and sends nothing", async () => {
    route({ ...DEFAULT, role: 'editor' })
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    const region = await panel()
    expect(await within(region).findByText(/only the default workspace's administrators can delete/))
      .toHaveAttribute('role', 'status')
    expect(within(region).queryByLabelText('Source')).toBeNull()
    expect(erasureScopes('GET')).toStrictEqual([])
  })

  it('reads the deployment\'s list before the move, as before', async () => {
    route(DEFAULT, false)
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    const region = await panel()
    await within(region).findByLabelText('Source')
    expect(within(region).queryByText(/this erases the source from the default workspace/)).toBeNull()
    expect(new Set(erasureScopes('GET'))).toStrictEqual(new Set(['deployment']))
  })
})

describe('ErasurePanel once moved', () => {
  const panel = () => screen.findByRole('region', { name: "Erase one person's feedback" })

  /** Fill an erasure by `field` and confirm it. */
  async function erase(user: ReturnType<typeof userEvent.setup>, region: HTMLElement, field: string, value: string) {
    await user.selectOptions(within(region).getByLabelText('Match on'), field)
    await user.type(within(region).getByLabelText('Value'), value)
    await user.type(within(region).getByLabelText('Legal basis'), 'GDPR art. 17 request')
    await user.click(within(region).getByRole('button', { name: 'Erase' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: /^Erase/ }))
  }

  it('sends an email as the deployment and an author in the current workspace', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />)
    const region = await panel()
    await erase(user, region, 'email', 'jane@example.com')
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['deployment']))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    await user.clear(within(region).getByLabelText('Value'))
    await user.clear(within(region).getByLabelText('Legal basis'))
    await erase(user, region, 'author', 'Jane')
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['deployment', 'workspace']))
  })

  it("says an email reaches every workspace, and keeps the workspace's and the deployment's jobs apart", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />)
    const region = await panel()
    await user.selectOptions(within(region).getByLabelText('Match on'), 'email')
    expect(within(region).getByText(/also deletes this person's reviews in every workspace/)).toBeInTheDocument()
    const deploymentList = (await within(region).findByRole('heading', { name: /Deployment-wide erasures by email/ }))
      .parentElement
    const workspaceList = within(region).getByRole('heading', { name: 'Recent erasures' }).parentElement
    expect(deploymentList && within(deploymentList).getByText(deploymentEmailJob.value_hash.slice(0, 12))).toBeTruthy()
    expect(workspaceList && within(workspaceList).getByText(acmeAuthorJob.value_hash.slice(0, 12))).toBeTruthy()
    expect(workspaceList && within(workspaceList).queryByText(deploymentEmailJob.value_hash.slice(0, 12))).toBeNull()
  })

  it('keeps one list and the workspace for an email before the move', async () => {
    route(DEFAULT, false)
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />)
    const region = await panel()
    await within(region).findByText(acmeAuthorJob.value_hash.slice(0, 12))
    expect(within(region).queryByRole('heading', { name: /Deployment-wide erasures by email/ })).toBeNull()
    await erase(user, region, 'email', 'jane@example.com')
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['workspace']))
    expect(erasureScopes('GET').every((scope) => scope === undefined || scope === 'workspace')).toBe(true)
  })
})
