/**
 * @fileoverview Before the flip, a workspace other than default still shows and writes the deployment's projects,
 * people, agents and brief (docs/multi-workspace.md, 3h-S12). Since 3h-S12a-1 the projects have their own answer
 * (`projects_shared`: the projects' switch), the other stores `deployment_shared`. Whether the current one does, as the server says
 * (`GET /me/workspaces/current` `deployment_shared`), and the refusal the server answers a deployment write made from
 * one (`shared_until_switched_on`, lambda/shared/project_request_scope.py): a project's create, a Promote, a new
 * list, adding people or linking them to a project. The dialogs of a new automation and a new project say so as they
 * open and keep their create off (useProjectWriteRefused, useSharedStoreWriteRefused).
 *
 * @module workspace/sharedUntilSwitched
 */
import i18n from 'i18next'
import type { QueryClient } from '@tanstack/react-query'
import { currentWorkspaceKey, workspacesApi } from '../api/workspacesApi'
import type { ServerWorkspace } from '../api/workspacesApi'
import { apiErrorCode } from '../lib/errors'
import { currentWorkspace, useCurrentWorkspace } from './currentWorkspace'
import { useServerWorkspace } from './useMyWorkspaces'

/** The server's code for the refusal (project_request_scope.py `SHARED_UNTIL_SWITCHED_CODE`). */
const SHARED_UNTIL_SWITCHED_CODE = 'shared_until_switched_on'
/** The same refusal with the projects' switch on, every workspace refused (`SHARED_IN_EVERY_WORKSPACE_CODE`). */
const SHARED_IN_EVERY_WORKSPACE_CODE = 'shared_in_every_workspace'

/** Whether the current workspace still shows and writes the deployment's data: false outside a workspace, until the
 *  server answers, for an answer about another workspace, and when it says no. */
export function useDeploymentShared(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  return workspace !== null && server.data?.id === workspace.id && server.data.deployment_shared
}

/** Whether the current workspace still shows and writes the deployment's projects (3h-S12a-1: the projects' switch
 *  splits them before the other shared stores), as {@link useDeploymentShared} reads the shared ones. */
export function useProjectsShared(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  return workspace !== null && server.data?.id === workspace.id && projectsShared(server.data)
}

/** A new project's refusal here: as {@link useSharedStoreWriteRefused}, on the projects' own answer. */
export function useProjectWriteRefused(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  if (workspace === null) return false
  return server.data?.id !== workspace.id || projectsShared(server.data)
}

/** The server's projects answer, or its shared one from a server that does not give it. */
function projectsShared(answer: ServerWorkspace): boolean {
  return answer.projects_shared ?? answer.deployment_shared
}

/** Whether a write to the deployment's shared stores (a new automation, a Promote) must be refused here: in a workspace, until the
 *  server says it does not share the deployment's data (unknown counts as shared, so a quick save cannot slip
 *  through before the answer; a failed read stays refused too, closed, its sentence the refusal's rather than the
 *  read's). */
export function useSharedStoreWriteRefused(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  if (workspace === null) return false
  return server.data?.id !== workspace.id || server.data.deployment_shared
}

/** Whether the server's answer about the current workspace failed (a deployment write stays refused then). */
export function useWorkspaceCheckFailed(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  return workspace !== null && server.isError
}

/** A new automation's refusal: the deployment write's (the web app's: its agents calls carry no workspace). */
export function useAutomationRefused(): boolean {
  return useSharedStoreWriteRefused()
}

/** A new automation's refusal outside React (the assistant's create_agent), as {@link useAutomationRefused} decides
 *  it, the answer read when it is not cached yet: its sentence and code, or null to go on. */
export async function sharedRefusalNow(queryClient: QueryClient): Promise<{ text: string, code: string } | null> {
  const workspace = currentWorkspace()
  if (workspace === null) return null
  const key = currentWorkspaceKey(workspace.id)
  const answer = queryClient.getQueryData<ServerWorkspace>(key)
    ?? await queryClient.query<ServerWorkspace>({ queryKey: key, queryFn: workspacesApi.current })
  if (answer.id === workspace.id && !answer.deployment_shared) return null
  const every = answer.id === workspace.id && sharedInEveryWorkspace(answer)
  return { text: sharedUntilSwitchedText(every), code: every ? SHARED_IN_EVERY_WORKSPACE_CODE : SHARED_UNTIL_SWITCHED_CODE }
}

/** Whether the server's answer says the projects are split while the other stores are shared (the projects' switch
 *  on): the refusal names only the deployment then. */
function sharedInEveryWorkspace(answer: ServerWorkspace | undefined): boolean {
  return answer?.projects_shared === false && answer.deployment_shared
}

/** The up-front refusal's sentence for the current workspace, as the server's answer says ({@link sharedInEveryWorkspace}). */
export function useSharedRefusalText(): string {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  return sharedUntilSwitchedText(server.data?.id === workspace?.id && sharedInEveryWorkspace(server.data))
}

/** The refusal in the reader's language (common.json `workspaces.sharedUntilSwitched`; with the projects' switch on,
 *  `workspaces.sharedInEveryWorkspace`). */
export function sharedUntilSwitchedText(everyWorkspace = false): string {
  return i18n.t(everyWorkspace ? 'workspaces.sharedInEveryWorkspace' : 'workspaces.sharedUntilSwitched', { ns: 'common' })
}

/** The refusal's sentence when `error` is it (the server's code), else null. */
export function sharedUntilSwitchedMessage(error: unknown): string | null {
  const code = apiErrorCode(error)
  if (code === SHARED_IN_EVERY_WORKSPACE_CODE) return sharedUntilSwitchedText(true)
  return code === SHARED_UNTIL_SWITCHED_CODE ? sharedUntilSwitchedText() : null
}
