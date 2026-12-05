/**
 * @fileoverview Whether this deployment keeps its projects in workspaces only (3h-S12a-2b; docs/multi-workspace.md,
 * the S11 and S12 rows): the projects' switch on (lambda/shared/project_request_scope.py `RESOLVE`), so outside a
 * workspace there is nothing to open, and a projects request that names none is refused with a 409
 * `workspace_required` (api/projects_handler.py `_request_scope_of`).
 *
 * Two things say so: `GET /me/workspaces` (`workspaces_required: true`, read by api/workspacesApi.ts on every list),
 * and that 409 itself, from any query or mutation (api/queryPolicies.ts, the app's QueryClient), for a list that could
 * not be read or a server that does not say. The workspace gate reads it: outside a workspace it then shows the picker
 * or the first run (gateDecision.ts `first-run`, WorkspaceChoice.tsx `FirstWorkspace`), never the app without one, so
 * no deployment-scoped page (Projects, Prioritization, the agents' personas) calls the API to be refused.
 *
 * A plain store, like currentWorkspace.ts: the QueryClient's callbacks set it outside React.
 *
 * @module workspace/workspacesRequired
 */
import { create } from 'zustand'
import { apiErrorCode } from '../lib/errors'

/** The 409's code (`WORKSPACE_REQUIRED_CODE`, lambda/shared/project_request_scope.py). */
const WORKSPACE_REQUIRED_CODE = 'workspace_required'

const useRequiredStore = create<{ required: boolean }>(() => ({ required: false }))

/** Whether a workspace is required here; re-renders when it changes. */
export function useWorkspacesRequired(): boolean {
  return useRequiredStore((state) => state.required)
}

/** What the server last said (`GET /me/workspaces`; absent, from an older server or with the switch off: no). */
export function setWorkspacesRequired(required: boolean): void {
  useRequiredStore.setState({ required })
}

/** A failed query or mutation: its 409 `workspace_required` says a workspace is required; anything else says nothing. */
export function noteWorkspaceRequired(error: unknown): void {
  if (apiErrorCode(error) === WORKSPACE_REQUIRED_CODE) setWorkspacesRequired(true)
}
