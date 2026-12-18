/**
 * @fileoverview Where Administration's erasure panels send their requests ((e4)'s follow-up, 7.606.00; TENETS.md D5).
 *
 * In a workspace other than default (7.615.00, the owner's "yes only in the workspace not in default"), moved or not,
 * a **whole source** is that workspace's own, by its id, for its admins (their role as their own list of workspaces
 * says it): the server erases its items and files of the source alone (lambda/shared/erasure_scope.py
 * `whole_source_in`); default's, the deployment's and other workspaces' stay. Before the move a deployment admin may
 * still pick the deployment's own data instead, as before 7.615.00 (no `X-Workspace-Id`); a caller who may do neither
 * is told so, and nothing is sent.
 *
 * Elsewhere (inside default, or outside any workspace), before the move into default, as before: one person's
 * erasure names the current workspace inside one and is the deployment's outside; a whole source's is the
 * deployment's (no `X-Workspace-Id`).
 *
 * Once the deployment has moved into default (`useDeploymentMoved`), the app is always inside a workspace, so:
 * - an erasure **by email** is sent as the deployment's (no `X-Workspace-Id`): the server's deployment-wide erasure,
 *   which reaches every workspace, default's too (lambda/api/settings_handler.py
 *   `_refuse_a_deployment_erasure_past_the_move` lets only email through there);
 * - one by **author, source id or CSV row** still names the current workspace, as today;
 * - inside default, a **whole source** names default by its id: the server erases default's own source there
 *   (7.475.00, lambda/shared/erasure_scope.py `whole_source_in`), for default's admins. A caller who is not one of
 *   them is told so, and nothing is sent.
 *
 * @module components/SourcesManager/erasureScope
 */
import { useEffect } from 'react'
import { focusManager, useQueryClient, type QueryClient } from '@tanstack/react-query'
import type { HeaderScope, RequestScope } from '../../api/baseUrl'
import { myWorkspacesKey, workspacesApi } from '../../api/workspacesApi'
import { ignoreRejection } from '../../lib/rejections'
import type { ErasureField } from '../../api/sourceProfilesApi'
import type { CurrentWorkspace } from '../../workspace/currentWorkspace'
import { useIsAdmin } from '../../store/authStore'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { isDeploymentMoved, useDeploymentMoved } from '../../workspace/workspacesRequired'
import { DEFAULT_WORKSPACE_SLUG } from '../../workspace/workspacePath'
import { useMyWorkspaces } from '../../workspace/useMyWorkspaces'

/** Where one person's erasure by `field` goes: once moved, an email the deployment's; else the current workspace's
 *  (the deployment's outside one, as `fetchApi`'s `'workspace'` sends no header there). */
export function personErasureScope(field: ErasureField, moved: boolean): RequestScope {
  return moved && field === 'email' ? 'deployment' : 'workspace'
}

/**
 * `GET /me/workspaces` read again past its cache (7.613.00, the stale tab): `my-workspaces` is a 'config' query (10
 * minutes fresh, never read again on focus), so a tab left open across M3's move kept the scope it was loaded with,
 * and an erasure by email from it went to the workspace. Each panel's start reads it first and takes its scope from
 * this answer (api/workspacesApi.ts sets the move from it); a failed read throws, so nothing is sent on a stale state.
 */
export async function readMoveAgain(queryClient: QueryClient): Promise<{
  readonly moved: boolean
  readonly workspaces: readonly CurrentWorkspace[]
}> {
  const workspaces = await queryClient.query({ queryKey: myWorkspacesKey(), queryFn: workspacesApi.list, staleTime: 0 })
  return { moved: isDeploymentMoved(), workspaces }
}

/** Reads the move again each time the tab regains focus (React Query's `focusManager`: the page shown again, or the
 *  window focused), so a page loaded before the move shows the moved form; a failed read changes nothing. */
export function useMoveReadOnFocus(): void {
  const queryClient = useQueryClient()
  useEffect(() => focusManager.subscribe((focused) => {
    // A failed read leaves the page as it is: each start reads the move again anyway, and refuses on a failed read.
    if (focused) readMoveAgain(queryClient).catch(ignoreRejection)
  }), [queryClient])
}

/** The migration's default among `workspaces` (its slug), or null when the caller is not a member of it. */
export function defaultWorkspaceOf(workspaces: readonly CurrentWorkspace[]): CurrentWorkspace | null {
  return workspaces.find((workspace) => workspace.slug === DEFAULT_WORKSPACE_SLUG) ?? null
}

/** Where a whole-source erasure goes: its scope, or `null` when nothing may be sent. In a workspace other than default
 *  (7.615.00) `inWorkspace`, with every scope the caller may pick (`choices`, the workspace's own first): the panel
 *  offers a choice when there are two. */
export interface WholeSourceScope {
  readonly scope: HeaderScope | null
  readonly inWorkspace?: true
  readonly choices?: readonly HeaderScope[]
}

/** What the caller may do in a workspace other than default: their role there as their membership says it (the list
 *  of their workspaces, `GET /me/workspaces`; the server checks the same, lambda/shared/erasure_scope.py
 *  `require_erasure_admin`), and whether they are one of the deployment's administrators (`admins`). */
export interface WorkspaceAccess {
  readonly role: CurrentWorkspace['role'] | undefined
  readonly deploymentAdmin: boolean
}

/** The scopes a whole source may go to from workspace `workspaceId` (other than default): its own for its admins
 *  (7.615.00); before the move, also the deployment's own data for a deployment admin, as it was before 7.615.00 (no
 *  `X-Workspace-Id`: the deployment's items of the source, never a workspace's). */
function workspaceSourceChoices(moved: boolean, workspaceId: string, access: WorkspaceAccess): HeaderScope[] {
  return [
    ...(access.role === 'admin' ? [{ workspaceId }] : []),
    ...(!moved && access.deploymentAdmin ? ['deployment' as const] : []),
  ]
}

/** The role `workspaces` (the caller's own list) gives them in `workspaceId`, or undefined when not a member. */
function membershipRole(
  workspaces: readonly CurrentWorkspace[], workspaceId: string,
): CurrentWorkspace['role'] | undefined {
  return workspaces.find((workspace) => workspace.id === workspaceId)?.role
}

/** Where a whole-source erasure goes, given the move, default as the caller holds it, the current workspace
 *  (`current`, null outside one) and the caller's access there (`access`, for a workspace other than default): there,
 *  the first of its choices (`workspaceSourceChoices`; none: `null`, 7.615.00); elsewhere the deployment's before the
 *  move, and once moved default by its id when the caller is one of its admins, else `null` (nothing may be sent). */
export function wholeSourceScope(
  moved: boolean, defaultWorkspace: CurrentWorkspace | null, current: CurrentWorkspace | null = null,
  access: WorkspaceAccess = { role: undefined, deploymentAdmin: false },
): WholeSourceScope {
  if (current !== null && current.slug !== DEFAULT_WORKSPACE_SLUG) {
    const choices = workspaceSourceChoices(moved, current.id, access)
    return { scope: choices[0] ?? null, inWorkspace: true, choices }
  }
  if (!moved) return { scope: 'deployment' }
  return { scope: defaultWorkspace?.role === 'admin' ? { workspaceId: defaultWorkspace.id } : null }
}

/** {@link wholeSourceScope} for a component: `pending` while the caller's workspaces are read (once moved, or in a
 *  workspace other than default, whose role they say); `failed` when that read failed with nothing read before
 *  (7.610.00: the panel says so, not that the caller is no admin), `retry` reading them again. */
export function useWholeSourceScope(): WholeSourceScope & {
  readonly pending: boolean
  readonly failed: boolean
  readonly retry: () => void
} {
  const moved = useDeploymentMoved()
  const current = useCurrentWorkspace()
  const deploymentAdmin = useIsAdmin()
  const { data, isPending, isError, refetch } = useMyWorkspaces()
  const retry = () => { void refetch() }
  const workspaces = data ?? []
  const access = { role: current === null ? undefined : membershipRole(workspaces, current.id), deploymentAdmin }
  const decided = wholeSourceScope(moved, defaultWorkspaceOf(workspaces), current, access)
  const readsList = moved || decided.inWorkspace === true
  return { ...decided, pending: readsList && isPending, failed: readsList && isError && data === undefined, retry }
}

/** Why a whole-source start is refused (7.613.00; `notWorkspaceAdmin`, 7.615.00): the reason's message key. */
export type WholeSourceRefusal = 'notDefaultsAdmin' | 'notWorkspaceAdmin' | 'scopeChanged'

/**
 * A whole source's start, decided from the move and the caller's workspaces read again (`fresh`, readMoveAgain's
 * answer), the form that asked (`formScope`, the scope its dialog was drawn for), the current workspace (`current`)
 * and whether the caller is a deployment admin: in a workspace other than default (7.615.00), refused when they may
 * pick none of its scopes now, or the drawn one is its own and they are no admin of it now (`notWorkspaceAdmin`, by
 * the list read again), or the drawn one is the deployment's and it is gone (`scopeChanged`: moved since); elsewhere
 * refused for
 * a caller who is not one of default's admins once moved, or by any change of scope since (`scopeChanged`), never a
 * send, as the person panel does, since its dialog never said what the new scope carries (default's caveat: only its
 * own data, the deployment's originals staying until M4's cleanup); else `null`, and the form's own scope is the one
 * sent. The panel is drawn again with the scope now.
 */
export function wholeSourceRefusal(
  fresh: { readonly moved: boolean; readonly workspaces: readonly CurrentWorkspace[] }, formScope: HeaderScope,
  current: CurrentWorkspace | null = null, deploymentAdmin = false,
): WholeSourceRefusal | null {
  const role = current === null ? undefined : membershipRole(fresh.workspaces, current.id)
  const now = wholeSourceScope(fresh.moved, defaultWorkspaceOf(fresh.workspaces), current, { role, deploymentAdmin })
  if (now.inWorkspace === true) {
    const choices = now.choices ?? []
    if (choices.some((choice) => scopeKeyPart(choice) === scopeKeyPart(formScope))) return null
    // The workspace's own, drawn and no longer allowed (no admin of it now), or nothing left: never its admin. Else the
    // deployment's, drawn and gone (the move read since).
    return typeof formScope === 'object' || choices.length === 0 ? 'notWorkspaceAdmin' : 'scopeChanged'
  }
  if (now.scope === null) return 'notDefaultsAdmin'
  return scopeKeyPart(now.scope) === scopeKeyPart(formScope) ? null : 'scopeChanged'
}

/** A scope's part of a query key: one list per scope, a named workspace's by its id. */
export function scopeKeyPart(scope: HeaderScope): string {
  return typeof scope === 'string' ? scope : `workspace:${scope.workspaceId}`
}
