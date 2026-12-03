/**
 * @fileoverview Before the flip, a workspace other than default still shows and writes the deployment's projects,
 * people, agents and brief (docs/multi-workspace.md, 3h-S12). Whether the current one does, as the server says
 * (`GET /me/workspaces/current` `deployment_shared`), and the refusal the server answers a deployment write made from
 * one (`shared_until_switched_on`, lambda/shared/project_request_scope.py): a project's create, a Promote, a new
 * list, adding people or linking them to a project. The dialogs of a new automation and a new project say so as they
 * open and keep their create off (useDeploymentWriteRefused).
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
export const SHARED_UNTIL_SWITCHED_CODE = 'shared_until_switched_on'

/** Whether the current workspace still shows and writes the deployment's data: false outside a workspace, until the
 *  server answers, for an answer about another workspace, and when it says no. */
export function useDeploymentShared(): boolean {
  const workspace = useCurrentWorkspace()
  const server = useServerWorkspace(workspace?.id ?? null)
  return workspace !== null && server.data?.id === workspace.id && server.data.deployment_shared
}

/** Whether a deployment write (a new automation, a new project) must be refused here: in a workspace, until the
 *  server says it does not share the deployment's data (unknown counts as shared, so a quick save cannot slip
 *  through before the answer; a failed read stays refused too, closed, its sentence the refusal's rather than the
 *  read's). */
export function useDeploymentWriteRefused(): boolean {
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
  return useDeploymentWriteRefused()
}

/** The same decision outside React (the assistant's create_agent): the answer read when it is not cached yet. */
export async function automationRefusedNow(queryClient: QueryClient): Promise<boolean> {
  const workspace = currentWorkspace()
  if (workspace === null) return false
  const key = currentWorkspaceKey(workspace.id)
  const answer = queryClient.getQueryData<ServerWorkspace>(key)
    ?? await queryClient.query<ServerWorkspace>({ queryKey: key, queryFn: workspacesApi.current })
  return answer.id !== workspace.id || answer.deployment_shared
}

/** The refusal in the reader's language (common.json `workspaces.sharedUntilSwitched`). */
export function sharedUntilSwitchedText(): string {
  return i18n.t('workspaces.sharedUntilSwitched', { ns: 'common' })
}

/** The refusal's sentence when `error` is it (the server's code), else null. */
export function sharedUntilSwitchedMessage(error: unknown): string | null {
  return apiErrorCode(error) === SHARED_UNTIL_SWITCHED_CODE ? sharedUntilSwitchedText() : null
}
