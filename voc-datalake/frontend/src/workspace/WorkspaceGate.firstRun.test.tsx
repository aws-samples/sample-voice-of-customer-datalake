/**
 * The workspace gate where a workspace is required (3h-S12a-2b: the projects' switch on, workspacesRequired.ts): a
 * caller outside a workspace who has none gets the first run, never the app without one, whether the list said so or
 * a page's request was refused 409 `workspace_required`. A platform admin in none of the workspaces chooses one of the
 * deployment's (Enter) or creates one, and with none at all yet creates the first; anyone else is told to ask for an
 * invitation; one whose workspaces were refused in this tab is told that one is not available. A list that failed
 * there says the caller's workspaces could not be loaded; the console's list refused (403) says so, with no retry.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useQuery } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { TestRouter } from '../test/TestRouter'
import { createTestQueryClient, renderWithQueryClient } from '../test/query-client'
import { stubLocationAssign } from '../test/location'
import { submitCreateWorkspace } from '../test/createWorkspaceForm'

/** The token's groups (the client's hint; the server live-checks every create and entry). */
const groups = vi.hoisted(() => ({ admin: false, platform: false }))

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../hooks/useSignOut', () => ({ useSignOut: () => () => {} }))
vi.mock('../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../store/authStore')>(),
  useIsAdmin: () => groups.admin,
  useIsPlatformAdmin: () => groups.platform,
}))

import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { createAppQueryClient } from '../api/queryPolicies'
import { ApiError } from '../lib/errors'
import { ACME, JUNIPER } from '../test/workspaceFixtures'
import { platformEntryFor } from './platformEntry'
import { rememberRefused } from './refusedWorkspaces'
import WorkspaceGate from './WorkspaceGate'
import { setWorkspacesRequired } from './workspacesRequired'

const FIRST = { id: 'ws_01JCFLDT0000000000000000F1', name: 'Field Team', slug: 'field', role: 'admin' }
const NO_WORKSPACE = 'You don\'t belong to a workspace yet'
const FIRST_RUN = 'Create your first workspace'
const CHOICE = 'Choose a workspace or create one'
/** The projects API's answer to a request that names no workspace with the switch on (api/projects_handler.py). */
const REFUSED = new ApiError(409, 'Projects are kept in workspaces on this deployment: open a workspace first.',
  'workspace_required')

/** A page behind the gate that lists the projects, as Projects does; `rendered` counts its renders. */
const rendered = vi.fn()
function ProjectsPage() {
  rendered()
  const projects = useQuery({ queryKey: ['projects'], queryFn: () => fetchApi('/projects') })
  return <p>{projects.isError ? 'Projects page, refused' : 'Projects page'}</p>
}

function renderGate(client: QueryClient = createTestQueryClient()) {
  const gated = <WorkspaceGate><ProjectsPage /></WorkspaceGate>
  return renderWithQueryClient(<TestRouter initialEntries={['/projects']}>{gated}</TestRouter>, client)
}

/** `GET /me/workspaces` answering no workspace, saying a workspace is required when `required`, beside `routes`. */
function serveNone(required: boolean, routes: Record<string, RouteHandler> = {}) {
  const answer = required ? { workspaces: [], workspaces_required: true } : { workspaces: [] }
  routeFetchApi({ 'GET /me/workspaces': () => answer, ...routes })
}

/** A platform admin in no workspace, where one is required; the console's list answers `platform` (unrouted: fails). */
function servePlatformAdmin(platform?: readonly object[], routes: Record<string, RouteHandler> = {}) {
  Object.assign(groups, { admin: true, platform: true })
  const listed: Record<string, RouteHandler> = platform === undefined ? {} : { 'GET /platform/workspaces': () => ({ workspaces: platform, next_cursor: null }) }
  serveNone(true, { ...listed, ...routes })
}

/** The gate's first run: Create a workspace "Field Team" (`field`), then the full page load into it. */
async function createFieldTeamFromTheFirstRun(assign: ReturnType<typeof stubLocationAssign>): Promise<void> {
  renderGate()
  await screen.findByRole('heading', { name: FIRST_RUN })
  await submitCreateWorkspace('Field Team', 'field')
  await waitFor(() => expect(assign).toHaveBeenCalledExactlyOnceWith('/workspace/field/'))
}

function askedForProjects(): boolean {
  return fetchApi.mock.calls.some(([endpoint]) => endpoint === '/projects')
}

beforeEach(() => {
  // The store outlives a case (a module of this file): each starts with no workspace required, as a page load does.
  setWorkspacesRequired(false)
  resetFetchApi()
  rendered.mockClear()
  // A create or an Enter records its workspace for the gate in the tab (enterWorkspace.ts), and a refused workspace
  // is remembered there (refusedWorkspaces.ts): none carried over.
  window.sessionStorage.clear()
  Object.assign(groups, { admin: false, platform: false })
})

describe('the first run where GET /me/workspaces says a workspace is required', () => {
  it('shows a platform admin "Create your first workspace" with the console\'s form open when no workspace exists, and no page behind it', async () => {
    servePlatformAdmin([])
    renderGate()
    expect(await screen.findByRole('heading', { name: FIRST_RUN })).toBeInTheDocument()
    expect(screen.getByRole('form', { name: 'Create a workspace' })).toBeInTheDocument()
    expect([rendered.mock.calls.length, askedForProjects()]).toStrictEqual([0, false])
  })

  it('creates the first workspace through POST /platform/workspaces and enters it with a full page load', async () => {
    const assign = stubLocationAssign('/projects')
    const created = vi.fn<RouteHandler>(() => ({ workspace: FIRST }))
    servePlatformAdmin([], { 'POST /platform/workspaces': created })
    await createFieldTeamFromTheFirstRun(assign)
    expect(created).toHaveBeenCalledExactlyOnceWith({ name: 'Field Team', slug: 'field' })
  })

  it('lists the deployment\'s workspaces with Enter for a platform admin in none of them, beside Create a workspace', async () => {
    const assign = stubLocationAssign('/projects')
    servePlatformAdmin([{ ...JUNIPER, status: 'active' }])
    renderGate()
    expect(await screen.findByRole('heading', { name: CHOICE })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Create a workspace' })).toHaveAttribute('aria-expanded', 'false')
    await userEvent.click(screen.getByRole('button', { name: 'Enter Juniper Trail Co.' }))
    expect([assign.mock.calls, platformEntryFor('juniper')]).toStrictEqual([[['/workspace/juniper/']], { id: JUNIPER.id, slug: 'juniper' }])
  })

  it('offers a platform admin Try again and Create a workspace when the deployment\'s workspaces cannot be read', async () => {
    servePlatformAdmin()
    renderGate()
    expect(await screen.findByRole('heading', { name: CHOICE })).toBeInTheDocument()
    expect(screen.getByText('The workspaces could not be loaded.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Create a workspace' })).toBeInTheDocument()
  })

  it('says a platform admin refused the deployment\'s workspaces (403) is no longer one, with no Try again', async () => {
    servePlatformAdmin(undefined, { 'GET /platform/workspaces': () => { throw new ApiError(403, 'Platform admin access required') } })
    renderGate()
    expect(await screen.findByRole('alert')).toHaveTextContent('Only platform admins can do that.')
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })

  it('keeps the first run on screen while the create\'s refetch of the list already holds the new workspace', async () => {
    const assign = stubLocationAssign('/projects')
    const lists: object[][] = [[], [{ ...FIRST, status: 'active' }]]
    servePlatformAdmin(undefined, {
      'GET /platform/workspaces': () => ({ workspaces: lists.shift() ?? [], next_cursor: null }),
      'POST /platform/workspaces': () => ({ workspace: FIRST }),
    })
    await createFieldTeamFromTheFirstRun(assign)
    expect([lists.length, screen.queryByRole('heading', { name: CHOICE })]).toStrictEqual([0, null])
    expect(screen.getByRole('heading', { name: FIRST_RUN })).toBeInTheDocument()
  })

  it('shows anyone else "You don\'t belong to a workspace yet", with no form and no page behind it', async () => {
    serveNone(true)
    renderGate()
    expect(await screen.findByRole('heading', { name: NO_WORKSPACE })).toBeInTheDocument()
    expect(screen.getByText('Ask your administrator to invite you. Once they have, your workspace opens here.')).toBeInTheDocument()
    expect([screen.queryByRole('form'), rendered.mock.calls.length, askedForProjects()]).toStrictEqual([null, 0, false])
  })

  it('says a workspace refused in this tab is not available, never that the caller belongs to none', async () => {
    rememberRefused(ACME.id)
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], workspaces_required: true }) })
    renderGate()
    expect(await screen.findByText('This workspace is not available.')).toBeInTheDocument()
    expect([screen.queryByRole('heading', { name: NO_WORKSPACE }), rendered.mock.calls.length]).toStrictEqual([null, 0])
  })

  it('opens the app as before workspaces for a caller with none where the list does not say so', async () => {
    serveNone(false, { 'GET /projects': () => ({ projects: [] }) })
    renderGate()
    expect(await screen.findByText('Projects page')).toBeInTheDocument()
  })
})

describe('a 409 workspace_required outside a workspace', () => {
  it('sends a caller with none from the refused page to the first run', async () => {
    serveNone(false, { 'GET /projects': () => { throw REFUSED } })
    renderGate(createAppQueryClient())
    expect(await screen.findByRole('heading', { name: NO_WORKSPACE })).toBeInTheDocument()
    expect([screen.queryByText(/^Projects page/), askedForProjects()]).toStrictEqual([null, true])
  })

  it('says the caller\'s workspaces could not be loaded, not that a workspace cannot open, when their list could not be read either', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    routeFetchApi({
      'GET /me/workspaces': () => { throw new ApiError(403, 'Forbidden') },
      'GET /projects': () => { throw REFUSED },
    })
    renderGate(createAppQueryClient())
    expect(await screen.findByText('Your workspaces could not be loaded. Try again.')).toBeInTheDocument()
    expect(screen.queryByText(/^Projects page/)).not.toBeInTheDocument()
    // The page did ask, and its 409 is what turned the gate: the path under test, not a store left set.
    expect(askedForProjects()).toBe(true)
  })
})
