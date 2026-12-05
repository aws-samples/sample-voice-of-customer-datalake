/**
 * @fileoverview The workspace gate (docs/multi-workspace.md, Request flow): inside the signed-in tree, before
 * the layout and every page, it reads the caller's workspaces and decides what to show (`gateDecision.ts`).
 *
 * Entering a workspace sets the current workspace (`currentWorkspace.ts`) BEFORE any page renders, so the
 * first call of every page already carries `X-Workspace-Id`; then `GET /me/workspaces/current` confirms it and
 * gives the role the server applies there (a removed membership answers 404: the not-found page). A platform
 * admin entering, from the platform console, a workspace they are not a member of (`platformEntry.ts`) sees
 * nothing of it until that answer names the workspace; a 404 is the plain not-found page. A platform admin's direct
 * link (`/workspace/<slug>/…` pasted, not the console's Enter) takes the same entry (`platformDirectEntry.ts`). On an
 * address without `/workspace/`, a caller with no workspace, or a list that cannot be read, gets the app as it was
 * before workspaces: phase 1 does not key the data by workspace yet, so nothing must stop on it; but where a
 * workspace is required (the projects' switch on, 3h-S12a-2b: workspacesRequired.ts, from the list or from a 409
 * `workspace_required`) a caller with none gets the first run (`FirstWorkspace`) and no page. On a `/workspace/…`
 * address an unreadable list shows an error page with Retry and Sign out instead: that address never opens the
 * app outside its workspace. The public routes (`/login`, `/vote`, `/board`,
 * `/review`, `/unsubscribe`) are outside `ProtectedRoute` and never pass through here.
 *
 * @module workspace/WorkspaceGate
 */
import { useEffect, useLayoutEffect, useMemo } from 'react'
import type { ReactElement, ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useLocation } from 'react-router-dom'
import PageLoader from '../components/PageLoader/PageLoader'
import { apiErrorStatus, HTTP_NOT_FOUND } from '../api/apiErrorStatus'
import { myWorkspacesKey } from '../api/workspacesApi'
import { setCurrentWorkspace, useCurrentWorkspace } from './currentWorkspace'
import { gateDecision } from './gateDecision'
import { forgetPlatformEntry, platformEntryFor } from './platformEntry'
import { refusedWorkspaceIds, rememberRefused, withoutRefused } from './refusedWorkspaces'
import { rememberWorkspace, useMyWorkspaces, useServerWorkspace } from './useMyWorkspaces'
import { returnWorkspace } from './returnWorkspace'
import { usePlatformDirectEntry } from './platformDirectEntry'
import type { DirectEntry } from './platformDirectEntry'
import type { PlatformEntry } from './platformEntry'
import { PAGE_WORKSPACE } from './workspacePath'
import WorkspaceChoice, { FirstWorkspace, WorkspaceUnavailable } from './WorkspaceChoice'
import { useWorkspacesRequired } from './workspacesRequired'
import type { CurrentWorkspace } from './currentWorkspace'
import type { GateDecision } from './gateDecision'

interface GateState {
  /** Null while the list loads. */
  readonly decision: GateDecision | null
  /** The caller's workspaces ([] while loading or when the list failed). */
  readonly workspaces: readonly CurrentWorkspace[]
  /** The workspace being entered, if the decision is to enter one. */
  readonly entered: CurrentWorkspace | null
  /** Read the list again (the unavailable page's Retry), and whether that read is running. */
  readonly retry: () => void
  readonly retrying: boolean
}

/** The console's entry for this page's slug: recorded in the tab, or just looked up for a direct link. */
function entryOf(direct: DirectEntry): PlatformEntry | null {
  const recorded = PAGE_WORKSPACE.kind === 'slug' ? platformEntryFor(PAGE_WORKSPACE.slug) : null
  return recorded ?? (direct.kind === 'done' ? direct.entry : null)
}

/** GitHub's return to the App's pages outside a workspace goes back into the flow's workspace (returnWorkspace.ts). */
function returnTo(pathname: string, workspaces: readonly CurrentWorkspace[] | null): string | null {
  return PAGE_WORKSPACE.kind === 'none' && workspaces !== null ? returnWorkspace(pathname, workspaces) : null
}

/**
 * The gate's decision once the list has answered. The list counts as unreadable only when there is no data at
 * all: once read, a failed refetch keeps the last answer (TanStack keeps `data` and sets `isError`), so a
 * workspace already entered stays entered. A platform admin's direct-link lookup that failed (not a 403) is the
 * "could not load" page, its Try again asking again.
 */
function useGateDecision(): GateState {
  const { pathname, search, hash } = useLocation()
  const list = useMyWorkspaces()
  const required = useWorkspacesRequired()
  const retry = () => { void list.refetch() }

  useEffect(() => {
    if (list.isError) console.warn('Could not read your workspaces', list.error)
  }, [list.isError, list.error])

  // A workspace the server refused in this tab is no longer offered, entered or redirected into.
  const workspaces = list.isPending || list.data === undefined ? null : withoutRefused(list.data)
  // A platform admin's direct link to a workspace outside their list: the console's entry, looked up first.
  const direct = usePlatformDirectEntry(workspaces)
  useEffect(() => {
    if (direct.kind === 'failed') console.warn('Could not look the workspace up in the platform console')
  }, [direct.kind])
  if (list.isPending || direct.kind === 'looking') return { decision: null, workspaces: [], entered: null, retry, retrying: list.isFetching }
  if (direct.kind === 'failed') {
    return { decision: { kind: 'unavailable' }, workspaces: workspaces ?? [], entered: null, retry: direct.retry, retrying: direct.retrying }
  }
  const decision = gateDecision(PAGE_WORKSPACE, workspaces, `${pathname}${search}${hash}`, entryOf(direct), returnTo(pathname, workspaces),
    required)
  const entered = decision.kind === 'enter' || decision.kind === 'enter-unlisted' ? decision.workspace : null
  return { decision, workspaces: workspaces ?? [], entered, retry, retrying: list.isFetching }
}

/**
 * `workspace` as one object for as long as its fields stay the same: the store is set whenever it changes, and an
 * unlisted entry is built afresh on every render (from the console's record).
 */
function useSameWorkspace(workspace: CurrentWorkspace | null): CurrentWorkspace | null {
  const { id, slug, name, role } = workspace ?? {}
  return useMemo(
    () => (id === undefined || slug === undefined || name === undefined || role === undefined ? null : { id, slug, name, role }),
    [id, slug, name, role],
  )
}

/** What the server said about the workspace being entered. */
interface EnterState {
  /** The id of a listed workspace the server refused (404), else null. */
  readonly refusedId: string | null
  /** An unlisted entry the server refused, or answered as another workspace: the not-found page. */
  readonly unlistedRefused: boolean
  /** The server answered this workspace (an unlisted entry opens only then). */
  readonly confirmed: boolean
  /** The confirmation failed for another reason (a fault): an unlisted entry offers Try again. */
  readonly failed: boolean
  readonly retry: () => void
  readonly retrying: boolean
}

/**
 * Sets the store to `entered` (or clears it) before paint, then to the role the server applies there (a
 * platform admin entering is an admin; the list holds the membership row's role), and remembers the slug once
 * the server has confirmed it. For a listed workspace any failure of that read but a 404 is logged and the list's
 * role stays; an unlisted one (the platform console's entry) waits for the answer.
 */
function useEnterWorkspace(entered: CurrentWorkspace | null, unlisted: boolean): EnterState {
  const server = useServerWorkspace(entered?.id ?? null)
  const answer = readAnswer(entered, unlisted, server.data, server.error)
  useForgetRefused(answer.refusedId, answer.droppedSlug)

  // Cleared again when the gate unmounts (an in-app move to /login, say), so nothing outside it names the workspace.
  useLayoutEffect(() => {
    setCurrentWorkspace(entered)
    return () => setCurrentWorkspace(null)
  }, [entered])

  const { confirmed } = answer
  useEffect(() => {
    if (entered === null || confirmed === null) return
    rememberWorkspace(entered.slug)
    setCurrentWorkspace({ ...entered, name: confirmed.name, role: confirmed.role })
  }, [entered, confirmed])

  useEffect(() => {
    if (answer.failed) console.warn('Could not confirm the current workspace', server.error)
  }, [answer.failed, server.error])

  return {
    refusedId: answer.refusedId, unlistedRefused: answer.droppedSlug !== null, confirmed: confirmed !== null,
    failed: answer.failed, retry: () => { void server.refetch() }, retrying: server.isFetching,
  }
}

/** What `GET /me/workspaces/current` said about `entered` (pure). */
function readAnswer(entered: CurrentWorkspace | null, unlisted: boolean, data: CurrentWorkspace | undefined, error: Error | null) {
  const notFound = apiErrorStatus(error) === HTTP_NOT_FOUND
  const confirmed = confirmedAs(entered, unlisted, data)
  return {
    confirmed,
    ...refusals(entered, unlisted, notFound || (unlisted && data !== undefined && confirmed === null)),
    failed: error !== null && !notFound,
  }
}

/** The answer when it is the workspace being entered (an unlisted entry: the slug the address names too), else null. */
function confirmedAs(entered: CurrentWorkspace | null, unlisted: boolean, data: CurrentWorkspace | undefined): CurrentWorkspace | null {
  if (entered === null || data?.id !== entered.id) return null
  return !unlisted || data.slug === entered.slug ? data : null
}

/**
 * `refused`: a 404, or (an unlisted entry) an answer naming another workspace. A listed workspace's 404 (being
 * deleted, or a membership just removed) is `refusedId`; an unlisted entry the server refused is `droppedSlug`.
 */
function refusals(entered: CurrentWorkspace | null, unlisted: boolean, refused: boolean) {
  if (entered === null || !refused) return { refusedId: null, droppedSlug: null }
  return unlisted ? { refusedId: null, droppedSlug: entered.slug } : { refusedId: entered.id, droppedSlug: null }
}

/**
 * A listed workspace the server refused leaves the list for this tab, so the gate offers the others and never
 * redirects back into it (no loop through `/`); an unlisted entry it refused is dropped, so the next load of the
 * address is a plain not-found, like any slug that is not the caller's.
 */
function useForgetRefused(refusedId: string | null, droppedSlug: string | null): void {
  const queryClient = useQueryClient()
  useEffect(() => {
    if (refusedId === null) return
    rememberRefused(refusedId)
    queryClient.setQueryData<CurrentWorkspace[]>(myWorkspacesKey(), (old) => old?.filter((workspace) => workspace.id !== refusedId))
  }, [refusedId, queryClient])
  useEffect(() => {
    if (droppedSlug !== null) forgetPlatformEntry(droppedSlug)
  }, [droppedSlug])
}

/**
 * A one-workspace caller without a slug moves into it with a full page load, so the router's basename applies. An
 * external return (GitHub's) moves in place of its address: Back never lands on it again, with its query.
 */
function useRedirect(decision: GateDecision | null): void {
  const to = decision?.kind === 'redirect' ? decision.to : null
  const replace = decision?.kind === 'redirect' && decision.replace === true
  useEffect(() => {
    if (to === null) return
    if (replace) window.location.replace(to)
    else window.location.assign(to)
  }, [to, replace])
}

/**
 * Not-found: the address names a workspace the caller cannot see, so each link opens one of their workspaces'
 * start page, never the one the server refused (its list row is stale). With a refusal in this tab it says the
 * workspace is not available, not that the caller has none.
 */
function NotFoundPage({ workspaces, refusedId }: Readonly<{ workspaces: readonly CurrentWorkspace[]; refusedId: string | null }>) {
  const offered = workspaces.filter((workspace) => workspace.id !== refusedId)
  const refusedHere = refusedId !== null || refusedWorkspaceIds().length > 0
  return <WorkspaceChoice workspaces={offered} path="/" notFound refused={refusedHere} />
}

export default function WorkspaceGate({ children }: Readonly<{ children: ReactNode }>) {
  const state = useGateDecision()
  const { decision } = state
  const entered = useSameWorkspace(state.entered)
  const unlisted = decision?.kind === 'enter-unlisted'
  const server = useEnterWorkspace(entered, unlisted)
  const current = useCurrentWorkspace()
  useRedirect(decision)

  // The store is set in a layout effect: until it holds this workspace, no page may render (or call the API). An
  // unlisted entry carries no name (platformEntry.ts) until the server's answer gives one: it waits for that too.
  const named = !unlisted || (current?.name ?? '') !== ''
  const ready = entered === null || (current?.id === entered.id && named)
  return gateScreen(state, server, unlisted, ready ? <>{children}</> : <PageLoader />)
}

/** The gate's page for a caller outside a workspace who must choose or make one (the picker, the first run), else null. */
function outsidePage(decision: GateDecision): ReactElement | null {
  if (decision.kind === 'pick') return <WorkspaceChoice workspaces={decision.workspaces} path={decision.path} notFound={false} refused={false} />
  if (decision.kind !== 'first-run') return null
  // Their workspaces were refused in this tab (being deleted, or a membership just removed): say that one is not
  // available, as without the switch, never that they belong to none.
  return refusedWorkspaceIds().length > 0
    ? <WorkspaceChoice workspaces={[]} path="/" notFound refused />
    : <FirstWorkspace />
}

/**
 * The gate's own page for a decision that does not open the app (loading, unavailable, picker, first run, not-found), else
 * `open`: the app, once a platform admin's entry outside their list has been let in by the server.
 */
function gateScreen({ decision, workspaces, retry, retrying }: GateState, server: EnterState, unlisted: boolean, open: ReactElement): ReactElement {
  if (decision === null || decision.kind === 'redirect') return <PageLoader />
  if (decision.kind === 'unavailable') return <WorkspaceUnavailable onRetry={retry} retrying={retrying} outside={decision.outside === true} />
  const outside = outsidePage(decision)
  if (outside !== null) return outside
  if (decision.kind === 'not-found' || server.refusedId !== null || server.unlistedRefused) {
    return <NotFoundPage workspaces={workspaces} refusedId={server.refusedId} />
  }
  if (unlisted && !server.confirmed) {
    return server.failed ? <WorkspaceUnavailable onRetry={server.retry} retrying={server.retrying} /> : <PageLoader />
  }
  return open
}
