/**
 * @fileoverview Where Administration's erasure panels send their requests ((e4)'s follow-up, 7.606.00; TENETS.md D5).
 *
 * Before the move into default, as before: one person's erasure names the current workspace inside one and is the
 * deployment's outside; a whole source's is always the deployment's (no `X-Workspace-Id`).
 *
 * Once the deployment has moved into default (`useDeploymentMoved`), the app is always inside a workspace, so:
 * - an erasure **by email** is sent as the deployment's (no `X-Workspace-Id`): the server's deployment-wide erasure,
 *   which reaches every workspace, default's too (lambda/api/settings_handler.py
 *   `_refuse_a_deployment_erasure_past_the_move` lets only email through there);
 * - one by **author, source id or CSV row** still names the current workspace, as today;
 * - a **whole source** names default by its id, whichever workspace the admin is in: the server erases default's own
 *   source there (7.475.00, lambda/shared/erasure_scope.py `whole_source_in`), for default's admins. A caller who is not
 *   one of them is told so, and nothing is sent.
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

/** Where a whole-source erasure goes: its scope, or `null` when nothing may be sent. */
export interface WholeSourceScope {
  readonly scope: HeaderScope | null
}

/** Where a whole-source erasure goes, given the move and default as the caller holds it: the deployment's before the
 *  move; once moved, default by its id when the caller is one of its admins, else `null` (nothing may be sent). */
export function wholeSourceScope(moved: boolean, defaultWorkspace: CurrentWorkspace | null): WholeSourceScope {
  if (!moved) return { scope: 'deployment' }
  return { scope: defaultWorkspace?.role === 'admin' ? { workspaceId: defaultWorkspace.id } : null }
}

/** {@link wholeSourceScope} for a component, once moved: `pending` while the caller's workspaces are read; `failed`
 *  when that read failed with nothing read before (7.610.00: the panel says so, not that the caller is no admin of
 *  default), `retry` reading them again. */
export function useWholeSourceScope(): WholeSourceScope & {
  readonly pending: boolean
  readonly failed: boolean
  readonly retry: () => void
} {
  const moved = useDeploymentMoved()
  const { data, isPending, isError, refetch } = useMyWorkspaces()
  const retry = () => { void refetch() }
  return {
    ...wholeSourceScope(moved, defaultWorkspaceOf(data ?? [])),
    pending: moved && isPending,
    failed: moved && isError && data === undefined,
    retry,
  }
}

/** Why a whole-source start is refused (7.613.00): the reason's message key. */
export type WholeSourceRefusal = 'notDefaultsAdmin' | 'scopeChanged'

/**
 * A whole source's start, decided from the move read again (`fresh`, readMoveAgain's answer) and the form that asked
 * (`formScope`, the scope its dialog was drawn for): refused for a caller who is not one of default's admins once
 * moved; refused by any change of scope since (`scopeChanged`), never a send, as the person panel does, since its
 * dialog never said what the new scope carries (default's caveat: only its own data, the deployment's originals
 * staying until M4's cleanup); else `null`, and the form's own scope is the one sent. The panel is drawn again with
 * the scope now.
 */
export function wholeSourceRefusal(
  fresh: { readonly moved: boolean; readonly workspaces: readonly CurrentWorkspace[] }, formScope: HeaderScope,
): WholeSourceRefusal | null {
  const now = wholeSourceScope(fresh.moved, defaultWorkspaceOf(fresh.workspaces)).scope
  if (now === null) return 'notDefaultsAdmin'
  return scopeKeyPart(now) === scopeKeyPart(formScope) ? null : 'scopeChanged'
}

/** A scope's part of a query key: one list per scope, a named workspace's by its id. */
export function scopeKeyPart(scope: HeaderScope): string {
  return typeof scope === 'string' ? scope : `workspace:${scope.workspaceId}`
}
