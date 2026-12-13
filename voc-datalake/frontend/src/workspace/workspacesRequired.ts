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
import type { HeaderScope, RequestScope } from '../api/baseUrl'
import { apiErrorCode } from '../lib/errors'

/** The 409's code (`WORKSPACE_REQUIRED_CODE`, lambda/shared/project_request_scope.py). */
const WORKSPACE_REQUIRED_CODE = 'workspace_required'

const useRequiredStore = create<{ required: boolean, moved: boolean, engineering: string | null }>(
  () => ({ required: false, moved: false, engineering: null }))

/** Whether a workspace is required here; re-renders when it changes. */
export function useWorkspacesRequired(): boolean {
  return useRequiredStore((state) => state.required)
}

/** What the server last said (`GET /me/workspaces`; absent, from an older server or with the switch off: no), kept
 *  set once the move is seen (api/workspacesApi.ts). */
export function setWorkspacesRequired(required: boolean): void {
  useRequiredStore.setState({ required })
}

/**
 * Whether the deployment has moved into its default workspace (M3's mark, the route split's slice A:
 * `GET /me/workspaces` `deployment_moved: true`, sent with `workspaces_required`). Absent before the move, under the
 * freeze, when the mark cannot be read and from an older server: not moved. After it the deployment's own rows are
 * default's, so the calls that went without `X-Workspace-Id` (the agents', api/agentsApi.ts) name the workspace, the
 * shared stores' refusal points to default (sharedUntilSwitched.ts), and the Deployment scope of Data sources is gone
 * (pages/Settings/DataSourcesPage.tsx).
 */
export function isDeploymentMoved(): boolean {
  return useRequiredStore.getState().moved
}

/**
 * The scope of the calls the web app makes in the deployment's name inside a workspace too (the agents' and the
 * workflows': api/agentsApi.ts, api/workflowsApi.ts). Before the move, the deployment's (no `X-Workspace-Id`): naming
 * a workspace would act on that workspace's own agents (3g3-a), not the deployment's the page shows. After it, the
 * current workspace's: the deployment's rows are default's, and a call naming none is the 409
 * `workspace_required` ("open a workspace first"). Read at each call, so a list answered later counts.
 */
export function deploymentCallScope(): RequestScope {
  return isDeploymentMoved() ? 'workspace' : 'deployment'
}

/** {@link isDeploymentMoved} for a component: re-renders when it changes. */
export function useDeploymentMoved(): boolean {
  return useRequiredStore((state) => state.moved)
}

/** Sets the move as `GET /me/workspaces` said it: api/workspacesApi.ts sets it only to true, so it is kept for the page
 *  load once seen (tests reset it). */
export function setDeploymentMoved(moved: boolean): void {
  useRequiredStore.setState({ moved })
}

/**
 * The scope of the engineering agents' calls (3g3-c slice 3b; api/client.ts names it on every call of their family):
 * the engineering scope's workspace once `GET /me/workspaces` says it is one (`engineering_workspace`: default's, from
 * M3's step 7 deploy, sent to a member of it), else the deployment's (no `X-Workspace-Id`), since before then the
 * engineering agents are the deployment's and a workspace's header meets the routes' 409 `not_per_workspace_yet`.
 * Read at each call.
 */
export function engineeringCallScope(): HeaderScope {
  const id = useRequiredStore.getState().engineering
  return id === null ? 'deployment' : { workspaceId: id }
}

/** Sets the engineering agents' workspace as `GET /me/workspaces` said it (api/workspacesApi.ts; null: none). */
export function setEngineeringWorkspace(id: string | null): void {
  useRequiredStore.setState({ engineering: id })
}

/** A failed query or mutation: its 409 `workspace_required` says a workspace is required; anything else says nothing. */
export function noteWorkspaceRequired(error: unknown): void {
  if (apiErrorCode(error) === WORKSPACE_REQUIRED_CODE) setWorkspacesRequired(true)
}
