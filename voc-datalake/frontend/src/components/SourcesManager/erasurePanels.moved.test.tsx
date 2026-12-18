/**
 * Administration's two erasure panels once the deployment has moved into default ((e4)'s follow-up, 7.606.00;
 * erasureScope.ts): inside default a whole source is erased in default, by its id, and only by default's admins; an
 * erasure by email is the deployment's (no `X-Workspace-Id`), reaching every workspace, its jobs in a list of their
 * own; the other fields still name the current workspace. Before the move nothing changes. In a workspace other than
 * default (7.615.00, the owner's "yes only in the workspace not in default") a whole source is that workspace's own,
 * moved or not, for its admins only.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor, within } from '@testing-library/react'
import { focusManager } from '@tanstack/react-query'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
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
import { defaultWorkspaceOf, personErasureScope, scopeKeyPart, wholeSourceRefusal, wholeSourceScope } from './erasureScope'
import { normalizeSourceProfiles } from '../../api/sourceProfilesApi'
import type { HeaderScope } from '../../api/baseUrl'
import { myWorkspacesKey } from '../../api/workspacesApi'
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
/** Acme's own whole-source erasure (7.615.00): its job names acme. */
const ACME_SOURCE = 'web_acme_reviews'
const IN_ACME = { workspaceId: ACME.id }
const acmeSourceJob = job('er_acms', {
  field: 'source', source: ACME_SOURCE, workspace_id: ACME.id, status: 'running', phase: 'raw',
})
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
  if (typeof scope === 'object' && scope.workspaceId === ACME.id) {
    return { jobs: [acmeSourceJob], sources: [ACME_SOURCE] }
  }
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
function route(myDefault: CurrentWorkspace | null, moved = true, acme: CurrentWorkspace = ACME) {
  act(() => setDeploymentMoved(moved))
  routeFetchApi({
    'GET /me/workspaces': () => ({
      workspaces: [acme, ...(myDefault ? [myDefault] : [])], ...(moved ? { deployment_moved: true } : {}),
    }),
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
      // Inside default, the same (7.615.00).
      wholeSourceScope(false, DEFAULT, DEFAULT), wholeSourceScope(true, DEFAULT, DEFAULT),
    ].map(({ scope }) => scope))
      .toStrictEqual(['deployment', 'deployment', IN_DEFAULT, null, null, 'deployment', IN_DEFAULT])
  })

  it("offers a workspace's admins its whole source, and a deployment admin the deployment's before the move", () => {
    const access = (role: 'admin' | 'editor', deploymentAdmin: boolean) => ({ role, deploymentAdmin })
    expect([
      wholeSourceScope(false, DEFAULT, ACME, access('admin', false)),
      wholeSourceScope(false, DEFAULT, ACME, access('admin', true)),
      wholeSourceScope(true, DEFAULT, ACME, access('admin', true)),
      wholeSourceScope(false, DEFAULT, ACME, access('editor', true)),
      wholeSourceScope(true, DEFAULT, ACME, access('editor', true)),
      wholeSourceScope(false, DEFAULT, ACME, access('editor', false)),
    ]).toStrictEqual([
      { scope: IN_ACME, inWorkspace: true, choices: [IN_ACME] },
      { scope: IN_ACME, inWorkspace: true, choices: [IN_ACME, 'deployment'] },
      { scope: IN_ACME, inWorkspace: true, choices: [IN_ACME] },
      { scope: 'deployment', inWorkspace: true, choices: ['deployment'] },
      { scope: null, inWorkspace: true, choices: [] },
      { scope: null, inWorkspace: true, choices: [] },
    ])
  })

  describe("a whole source's start, from the move read again (7.613.00)", () => {
    /** The decision, a throw (a scope that cannot be keyed, say) judged as a value too. */
    function decide(...args: Parameters<typeof wholeSourceRefusal>) {
      try {
        return { decided: wholeSourceRefusal(...args) }
      } catch (error: unknown) {
        return { threw: error instanceof Error ? error.name : 'unknown' }
      }
    }

    it.each([
      ['not moved: sent (as the deployment, the form\'s)', { moved: false, workspaces: [ACME, DEFAULT] }, 'deployment',
        null],
      ["already default's form: sent (to default, the form's)", { moved: true, workspaces: [ACME, DEFAULT] }, IN_DEFAULT,
        null],
      ['moved since the dialog was drawn: refused, never sent to default', { moved: true, workspaces: [ACME, DEFAULT] },
        'deployment', 'scopeChanged'],
      ["not one of default's admins: refused", { moved: true, workspaces: [ACME, { ...DEFAULT, role: 'editor' }] },
        'deployment', 'notDefaultsAdmin'],
      ["not one of default's admins on default's form: refused", { moved: true, workspaces: [ACME, { ...DEFAULT, role: 'editor' }] },
        IN_DEFAULT, 'notDefaultsAdmin'],
    ] as const)('%s', (_what, fresh, formScope, expected) => {
      expect(decide(fresh, formScope)).toStrictEqual({ decided: expected })
    })

    const editorOfAcme = { ...ACME, role: 'editor' } as const
    it.each([
      ["acme's form, acme's admin by the list read again: sent", true, [ACME, DEFAULT], IN_ACME, false, null],
      ["acme's admin by the page, an editor by the list read again: refused", true, [editorOfAcme, DEFAULT], IN_ACME,
        false, 'notWorkspaceAdmin'],
      ["the deployment's form before the move, a deployment admin: sent", false, [ACME, DEFAULT], 'deployment', true,
        null],
      ["the deployment's form, moved since: refused, never sent", true, [ACME, DEFAULT], 'deployment', true,
        'scopeChanged'],
      ["acme's form, a deployment admin demoted to editor of acme since: not its admin, never 'moved'", false,
        [editorOfAcme, DEFAULT], IN_ACME, true, 'notWorkspaceAdmin'],
    ] as const)('in a workspace other than default (7.615.00): %s',
      (_what, moved, workspaces, formScope, admin, expected) => {
        expect(decide({ moved, workspaces }, formScope, ACME, admin)).toStrictEqual({ decided: expected })
      })
  })

  it("finds default by its slug, and keys each scope's list apart", () => {
    expect(defaultWorkspaceOf([ACME, DEFAULT])).toBe(DEFAULT)
    expect(defaultWorkspaceOf([ACME])).toBeNull()
    expect([scopeKeyPart('workspace'), scopeKeyPart('deployment'), scopeKeyPart(IN_DEFAULT)])
      .toStrictEqual(['workspace', 'deployment', `workspace:${DEFAULT.id}`])
  })
})

type Answer = NonNullable<ReturnType<typeof fetchApi.getMockImplementation>>

/** Fills an erasure by email in the person panel and presses Erase: its confirmation dialog. */
async function openEmailErasure(user: ReturnType<typeof userEvent.setup>, region: HTMLElement): Promise<HTMLElement> {
  await user.selectOptions(within(region).getByLabelText('Match on'), 'email')
  await user.type(within(region).getByLabelText('Value'), 'jane@example.com')
  await user.type(within(region).getByLabelText('Legal basis'), 'GDPR art. 17 request')
  await user.click(within(region).getByRole('button', { name: 'Erase' }))
  return screen.findByRole('dialog')
}

/** Picks `source` (SOURCE by default) in the whole-source panel and confirms its erasure, the dialog filled. */
async function eraseWholeSource(user: ReturnType<typeof userEvent.setup>, region: HTMLElement, source = SOURCE): Promise<void> {
    await user.selectOptions(await within(region).findByLabelText('Source'), source)
    await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText(`Type ${source} to confirm`), source)
    await user.type(within(dialog).getByLabelText('Legal basis'), 'Contract with the review site ended')
    await user.click(within(dialog).getByRole('button', { name: 'Delete all data' }))
}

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
  // Default's path, inside default (7.615.00: in acme a whole source is acme's own, below).
  beforeEach(() => setCurrentWorkspace(DEFAULT))

  /** Draws the panel and finds its section once default's role is read: the section is drawn again then (the form
   *  replaces the waiting line). */
  async function movedPanel() {
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    await screen.findByText(/this erases the source from the default workspace/)
    return panel()
  }

  it("lists default's sources and jobs, says so, and sends the erasure to default", async () => {
    const user = userEvent.setup()
    const region = await movedPanel()
    await eraseWholeSource(user, region)
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual([IN_DEFAULT]))
    // Its progress is read from default's list, where the job names default.
    expect(await within(region).findByText(SOURCE, { selector: 'p[role="status"] span' })).toBeInTheDocument()
    expect(new Set(erasureScopes('GET'))).toStrictEqual(new Set([IN_DEFAULT]))
  })

  it("names default's sources by default's profiles, and warns by default's schedule (7.606.00's review)",
    async () => {
      const user = userEvent.setup()
      const region = await movedPanel()
      // Default's label names the source (the page's profiles, passed in, have none for it).
      const picker = await within(region).findByLabelText('Source')
      expect(await within(picker).findByRole('option', { name: DEFAULT_LABEL })).toHaveValue(SOURCE)
      await user.selectOptions(picker, SOURCE)
      await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
      // Default's schedule is on (the page's is off), so the dialog warns.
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

describe('SourceErasurePanel in a workspace other than default (7.615.00)', () => {
  const panel = () => screen.findByRole('region', { name: 'Delete all data from a source' })

  /** Before the move, acme's panel with the deployment's own data picked: the user and the panel's region. */
  async function pickTheDeployment() {
    route(DEFAULT, false)
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    const deployment = await screen.findByRole('radio', { name: "The deployment's own data (no workspace's)" })
    const region = await panel()
    await user.click(deployment)
    return { user, region }
  }

  it.each([true, false])("lists acme's own sources, says so, and sends it there (moved: %s)", async (moved) => {
    route(DEFAULT, moved)
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    // The region once its form is drawn (the section is drawn again when the caller's list answers).
    expect(await screen.findByText(
      "This erases the source from Acme Outfitters only: the default workspace's, the deployment's and other "
      + "workspaces' reviews of it stay.")).toBeInTheDocument()
    const region = await panel()
    await eraseWholeSource(user, region, ACME_SOURCE)
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual([IN_ACME]))
    const read = new Set(erasureScopes('GET').map((scope) => JSON.stringify(scope)))
    expect(read).toStrictEqual(new Set([JSON.stringify(IN_ACME)]))
    expect(within(region).queryByText(/this erases the source from the default workspace/)).toBeNull()
  })

  it("tells an editor of acme, by the caller's own list, that only its admins can, and reads and sends nothing",
    async () => {
      // The page holds acme as admin; the caller's list (the server's membership) says editor, and once moved no
      // deployment's choice is left.
      route(DEFAULT, true, { ...ACME, role: 'editor' })
      renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
      const region = await panel()
      expect(await within(region).findByText('Only the administrators of Acme Outfitters can delete a whole '
        + "source's data here. Ask one of them.")).toHaveAttribute('role', 'status')
      expect([within(region).queryByLabelText('Source'), erasureScopes('GET'), erasureScopes('POST')])
        .toStrictEqual([null, [], []])
    })

  it("lets a deployment admin pick the deployment's own data before the move, sent without the header", async () => {
    const { user, region } = await pickTheDeployment()
    expect([within(region).queryByText(/This erases the source from Acme Outfitters only/),
      within(region).getByText("This erases the deployment's own data of the source: no workspace's reviews of it.")
        .isConnected]).toStrictEqual([null, true])
    await eraseWholeSource(user, region)
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['deployment']))
  })

  it("refuses the deployment's choice moved under its open dialog, saying the form now shows acme's own", async () => {
    const { user, region } = await pickTheDeployment()
    await user.selectOptions(within(region).getByLabelText('Source'), SOURCE)
    await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(/This erases the deployment's own data of the source/)
    await user.type(within(dialog).getByLabelText(`Type ${SOURCE} to confirm`), SOURCE)
    await user.type(within(dialog).getByLabelText('Legal basis'), 'Contract with the review site ended')
    // The move, read again at the start: the deployment's choice is gone, acme's own remains.
    readingWorkspaces(fetchApi.getMockImplementation(),
      () => Promise.resolve({ workspaces: [ACME, DEFAULT], deployment_moved: true }))
    await user.click(within(dialog).getByRole('button', { name: 'Delete all data' }))
    await waitFor(() => expect(screen.getByText(/The form now shows the erasure from Acme Outfitters only/))
      .toBeInTheDocument())
    expect(erasureScopes('POST')).toStrictEqual([])
  })

  it("sends nothing from an open form once the caller's list read again says they are no admin of acme", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />)
    const picker = await screen.findByLabelText('Source')
    const region = await panel()
    await user.selectOptions(picker, ACME_SOURCE)
    await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(/This erases the source from Acme Outfitters only/)
    await user.type(within(dialog).getByLabelText(`Type ${ACME_SOURCE} to confirm`), ACME_SOURCE)
    await user.type(within(dialog).getByLabelText('Legal basis'), 'Contract with the review site ended')
    readingWorkspaces(fetchApi.getMockImplementation(),
      () => Promise.resolve({ workspaces: [{ ...ACME, role: 'editor' }, DEFAULT], deployment_moved: true }))
    await user.click(within(dialog).getByRole('button', { name: 'Delete all data' }))
    // Refused, said why; the panel is then drawn again as its refusal (the list read again says editor).
    const refusal = /Only the administrators of Acme Outfitters can delete/
    await waitFor(() => expect(screen.getByText(refusal)).toBeInTheDocument())
    expect([erasureScopes('POST'), screen.queryByLabelText('Source')]).toStrictEqual([[], null])
  })
})

describe('ErasurePanel once moved', () => {
  const panel = () => screen.findByRole('region', { name: "Erase one person's feedback" })

  /** The current workspace's list (`'workspace'`) as naming no whole source and `personSources` for a person's
   *  erasure within a source (7.613.00); every other route as before. */
  function listingPersonSources(personSources: readonly (string | undefined)[]): void {
    const routed = fetchApi.getMockImplementation()
    fetchApi.mockImplementation((endpoint, options, scope) => (endpoint === '/settings/erasure'
      && (options?.method ?? 'GET') === 'GET' && scope === 'workspace'
      ? Promise.resolve({ jobs: [], sources: [], person_sources: personSources })
      : routed?.(endpoint, options, scope) ?? Promise.reject(new Error('API Error: 404'))))
  }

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

  it("offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00)",
    async () => {
      setCurrentWorkspace(DEFAULT)
      // Default's own list names a counted source; default has no profile (the Mac VoC's b- after the move).
      listingPersonSources([SOURCE])
      const user = userEvent.setup()
      renderWithQueryClient(<ErasurePanel profiles={[]} />)
      const region = await panel()
      const picker = within(region).getByLabelText('Within source')
      // Offered though no profile names it (labelled as sourceLabel names a source with no profile).
      await waitFor(async () => expect((await within(picker).findAllByRole('option')).map((option) => option.getAttribute('value')))
        .toStrictEqual(['', SOURCE]))
      await user.selectOptions(picker, SOURCE)
      await erase(user, region, 'source_id', 'item-123')
      await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['workspace']))
      const [, options] = fetchApi.mock.calls.find(([path, sent]) => path === '/settings/erasure' && sent?.method === 'POST') ?? []
      const body = typeof options?.body === 'string' ? options.body : '{}'
      expect(JSON.parse(body)).toMatchObject({ field: 'source_id', value: 'item-123', source: SOURCE })
    })

  /** The options "Within source" offers, once they are `ids` (after "All sources"). */
  async function offers(picker: HTMLElement, ids: readonly string[]): Promise<void> {
    await waitFor(async () => expect((await within(picker).findAllByRole('option')).map((option) => option.getAttribute('value')))
      .toStrictEqual(['', ...ids]))
  }

  /** Default's panel, its list naming SOURCE, with SOURCE chosen "Within source" (7.614.00's cases). */
  async function withSourceChosen(client: ReturnType<typeof createTestQueryClient>) {
    setCurrentWorkspace(DEFAULT)
    listingPersonSources([SOURCE])
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={[]} />, client)
    const region = await panel()
    const picker = within(region).getByLabelText('Within source')
    await offers(picker, [SOURCE])
    await user.selectOptions(picker, SOURCE)
    return { user, region, picker }
  }

  /** The list read again, naming only `ids` (its data expired, a profile removed), and offered so. */
  async function listedAgain(client: ReturnType<typeof createTestQueryClient>, picker: HTMLElement,
    ids: readonly string[]): Promise<void> {
    listingPersonSources(ids)
    await act(async () => { await client.invalidateQueries() })
    await offers(picker, ids)
  }

  it('drops a chosen source the list no longer names: none is chosen and Erase waits for one (7.614.00)', async () => {
    const client = createTestQueryClient()
    const { user, region, picker } = await withSourceChosen(client)
    await user.selectOptions(within(region).getByLabelText('Match on'), 'source_id')
    await user.type(within(region).getByLabelText('Value'), 'item-123')
    await user.type(within(region).getByLabelText('Legal basis'), 'GDPR art. 17 request')
    await listedAgain(client, picker, ['other_source'])
    const erase = within(region).getByRole('button', { name: 'Erase' })
    const shown = picker instanceof HTMLSelectElement ? picker.value : null
    expect([shown, erase.hasAttribute('disabled')]).toStrictEqual(['', true])
  })

  it('an open dialog keeps the source it was drawn with when the list is read again under it (7.614.00)', async () => {
    const client = createTestQueryClient()
    const { user, region, picker } = await withSourceChosen(client)
    await user.type(within(region).getByLabelText('Value'), 'Jane')
    await user.type(within(region).getByLabelText('Legal basis'), 'GDPR art. 17 request')
    await user.click(within(region).getByRole('button', { name: 'Erase' }))
    const dialog = await screen.findByRole('dialog')
    // Read again while the dialog is open: the list no longer names the source the dialog was drawn with.
    await listedAgain(client, picker, ['other_source'])
    const said = within(dialog).queryByText(new RegExp(SOURCE)) !== null
    await user.click(within(dialog).getByRole('button', { name: /^Erase/ }))
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual(['workspace']))
    const posted = fetchApi.mock.calls.find(([path, sent]) => path === '/settings/erasure' && sent?.method === 'POST')
    const body: unknown = JSON.parse(typeof posted?.[1]?.body === 'string' ? posted[1].body : '{}')
    // An author within that source, as the dialog said: never widened to every source.
    expect([said, body]).toMatchObject([true, { field: 'author', value: 'Jane', source: SOURCE }])
  })

  it("offers another workspace's own sources though it has no profile, its whole sources none (7.613.00)", async () => {
    // Acme (the current workspace, not default): no whole source, its person sources listed.
    listingPersonSources([SOURCE])
    renderWithQueryClient(<ErasurePanel profiles={[]} />)
    const picker = within(await panel()).getByLabelText('Within source')
    await waitFor(async () => expect((await within(picker).findAllByRole('option')).map((option) => option.getAttribute('value')))
      .toStrictEqual(['', SOURCE]))
  })

  it('offers a source both profiled and listed once, the profiles first (7.613.00)', async () => {
    setCurrentWorkspace(DEFAULT)
    const [profiled] = PROFILES
    listingPersonSources([SOURCE, profiled?.id])
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />)
    const picker = within(await panel()).getByLabelText('Within source')
    await waitFor(async () => expect((await within(picker).findAllByRole('option')).map((option) => option.getAttribute('value')))
      .toStrictEqual(['', profiled?.id, SOURCE]))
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

describe('a tab loaded before the move, once the deployment has moved (7.613.00)', () => {
  /** The server says the move from now on, the caller in default as `myDefault`; the page's own state is left as it
   *  was loaded (not moved). */
  function serverMovesNow(myDefault: CurrentWorkspace = DEFAULT): void {
    const routed = fetchApi.getMockImplementation()
    fetchApi.mockImplementation((endpoint, options, scope) => (endpoint === '/me/workspaces'
      ? Promise.resolve({ workspaces: [ACME, myDefault], deployment_moved: true })
      : routed?.(endpoint, options, scope) ?? Promise.reject(new Error('API Error: 404'))))
  }
  /** The tab loses focus, then regains it. */
  const refocus = () => act(() => { focusManager.setFocused(false); focusManager.setFocused(true) })
  /** A client whose queries act as the app's 'config' family does for `my-workspaces` (api/queryPolicies.ts: no
   *  refetch on focus, 10 minutes fresh, kept 30 minutes unwatched), holding the page's own read of it as the workspace gate left it at load, so
   *  the move is read again only by the panels themselves. */
  function appLike() {
    const client = createTestQueryClient({ refetchOnWindowFocus: false, staleTime: 10 * 60_000, gcTime: 30 * 60_000 })
    client.setQueryData(myWorkspacesKey(), [ACME, DEFAULT])
    return client
  }
  /** The index of the last call to `path` (method `method`), in the order they were made. */
  const lastCall = (path: string, method = 'GET') => fetchApi.mock.calls
    .map(([sent, options]) => sent === path && (options?.method ?? 'GET') === method).lastIndexOf(true)

  beforeEach(() => route(DEFAULT, false))
  afterEach(() => { focusManager.setFocused() })

  it("shows the person panel's moved form once focused again: an email reaches every workspace", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: "Erase one person's feedback" })
    await user.selectOptions(within(region).getByLabelText('Match on'), 'email')
    expect(within(region).getByText(/Inside this workspace, the erasure deletes/)).toBeInTheDocument()
    serverMovesNow()
    refocus()
    expect(await within(region).findByText(/also deletes this person's reviews in every workspace/)).toBeInTheDocument()
  })

  it("shows the whole-source panel's moved form once focused again: default's", async () => {
    setCurrentWorkspace(DEFAULT)
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />, appLike())
    await screen.findByRole('region', { name: 'Delete all data from a source' })
    expect(screen.queryByText(/this erases the source from the default workspace/)).toBeNull()
    serverMovesNow()
    refocus()
    expect(await screen.findByText(/this erases the source from the default workspace/)).toBeInTheDocument()
  })

  it("never sends an erasure by email from a stale page further than its confirmation said, then sends it as shown", async () => {
    // 7.613.00's review (trust): the page's focus read never ran or failed, so its dialog says this workspace only,
    // while the server says the move. The start reads the move again, sends nothing, and the page shows the reach now.
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: "Erase one person's feedback" })
    serverMovesNow()
    const stale = await openEmailErasure(user, region)
    expect(stale).toHaveTextContent(/Inside this workspace, the erasure deletes this workspace's reviews only/)
    await user.click(within(stale).getByRole('button', { name: /^Erase/ }))
    // Not sent, said why, and the page's note now says every workspace.
    const said = await within(region).findByText(/would reach more than it said/)
    expect([said.isConnected, erasureScopes('POST'),
      within(region).queryByText(/also deletes this person's reviews in every workspace/) === null])
      .toStrictEqual([true, [], false])
    // Started again, the dialog says where it reaches now, and it is sent so, after the move is read again.
    await user.click(within(region).getByRole('button', { name: 'Erase' }))
    const shown = await screen.findByRole('dialog')
    expect(shown).toHaveTextContent(/also deletes this person's reviews in every workspace/)
    const before = lastCall('/me/workspaces')
    await user.click(within(shown).getByRole('button', { name: /^Erase/ }))
    await waitFor(() => {
      const [read, sent] = [lastCall('/me/workspaces'), lastCall('/settings/erasure', 'POST')]
      expect([erasureScopes('POST'), read > before, read < sent]).toStrictEqual([['deployment'], true, true])
    })
  })

  it("never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it", async () => {
    setCurrentWorkspace(DEFAULT)
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: 'Delete all data from a source' })
    serverMovesNow()
    await eraseWholeSource(user, region)
    // Its dialog never showed default's caveat: not sent, said why, and the form is default's now.
    const said = await within(region).findByText(/would not do what its confirmation said/)
    expect([said.isConnected, erasureScopes('POST'), within(region).queryByText(/this erases the source from the default workspace/)
      === null]).toStrictEqual([true, [], false])
    // Started again from default's form, it is sent to default.
    await eraseWholeSource(user, region)
    await waitFor(() => expect(erasureScopes('POST')).toStrictEqual([IN_DEFAULT]))
  })

  it("sends nothing from a stale page for a caller who is not one of default's admins, and says why", async () => {
    route({ ...DEFAULT, role: 'editor' }, false)
    setCurrentWorkspace({ ...DEFAULT, role: 'editor' })
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: 'Delete all data from a source' })
    serverMovesNow({ ...DEFAULT, role: 'editor' })
    await eraseWholeSource(user, region)
    expect(await screen.findByText(/only the default workspace's administrators can delete/)).toBeInTheDocument()
    expect(erasureScopes('POST')).toStrictEqual([])
  })

  it("never sends an erasure by email whose dialog was open while the move was read on focus", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<ErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: "Erase one person's feedback" })
    const dialog = await openEmailErasure(user, region)
    // The tab regains focus with the dialog open: the move is read, the page's state flips under the dialog.
    serverMovesNow()
    refocus()
    // The field's note says it now; the open dialog still says what it was drawn for (7.613.00's review).
    await within(region).findByText(/also deletes this person's reviews in every workspace/)
    expect(dialog).toHaveTextContent(/Inside this workspace, the erasure deletes this workspace's reviews only/)
    await user.click(within(dialog).getByRole('button', { name: /^Erase/ }))
    const said = await within(region).findByText(/would reach more than it said/)
    expect([said.isConnected, erasureScopes('POST')]).toStrictEqual([true, []])
  })

  it("never sends a whole source's erasure whose dialog was open while the move was read on focus", async () => {
    setCurrentWorkspace(DEFAULT)
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: 'Delete all data from a source' })
    await user.selectOptions(await within(region).findByLabelText('Source'), SOURCE)
    await user.click(within(region).getByRole('button', { name: 'Delete all data from this source' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText(`Type ${SOURCE} to confirm`), SOURCE)
    await user.type(within(dialog).getByLabelText('Legal basis'), 'Contract with the review site ended')
    serverMovesNow()
    refocus()
    await within(region).findByText(/this erases the source from the default workspace/)
    await user.click(within(dialog).getByRole('button', { name: 'Delete all data' }))
    const said = await within(region).findByText(/would not do what its confirmation said/)
    expect([said.isConnected, erasureScopes('POST')]).toStrictEqual([true, []])
  })

  it('clears the chosen source when the scope changes, so nothing can be started on a source it no longer shows', async () => {
    setCurrentWorkspace(DEFAULT)
    const user = userEvent.setup()
    renderWithQueryClient(<SourceErasurePanel profiles={PROFILES} />, appLike())
    const region = await screen.findByRole('region', { name: 'Delete all data from a source' })
    await user.selectOptions(await within(region).findByLabelText('Source'), SOURCE)
    serverMovesNow()
    refocus()
    await within(region).findByText(/this erases the source from the default workspace/)
    // Default's list read, its form drawn (the button comes with its sources).
    const start = await within(region).findByRole('button', { name: 'Delete all data from this source' })
    expect([within(region).getByLabelText<HTMLSelectElement>('Source').value, start.hasAttribute('disabled')])
      .toStrictEqual(['', true])
  })
})
