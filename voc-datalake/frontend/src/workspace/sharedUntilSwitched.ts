/**
 * @fileoverview What a workspace still shares with the deployment.
 *
 * Since 8.00.00 the deployment's shared stores (the participants, a board request's Promote, the automations, the
 * morning brief) are split per workspace on every deployment (lambda/shared/project_request_scope.py): a workspace
 * reads and writes its own rows, so nothing here refuses a write to them or says they are shared
 * (`useDeploymentShared` and `useSharedStoreWriteRefused` answer so, kept only until the pages that still call them
 * drop the calls).
 *
 * The projects keep their own answer (`GET /me/workspaces/current` `projects_shared`: the projects' switch,
 * 3h-S12a-1): on a deployment whose projects are not split yet, a workspace other than default still shows the
 * deployment's projects, so a new project's dialog says so and keeps its create off (`useProjectWriteRefused`).
 *
 * @module workspace/sharedUntilSwitched
 */
import i18n from 'i18next'
import type { ServerWorkspace } from '../api/workspacesApi'
import { currentWorkspace, useCurrentWorkspace } from './currentWorkspace'
import { useServerWorkspace } from './useMyWorkspaces'
import { isDeploymentMoved } from './workspacesRequired'
import { DEFAULT_WORKSPACE_SLUG } from './workspacePath'

/** The current workspace and the server's answer about it (`GET /me/workspaces/current`). */
function useCurrentAnswer() {
  const workspace = useCurrentWorkspace()
  return { workspace, server: useServerWorkspace(workspace?.id ?? null) }
}

/** Whether the server's answer says the current workspace still shows the deployment's projects. */
function projectsShared(answer: ServerWorkspace): boolean {
  return answer.projects_shared === true
}

/** Whether the current workspace still shares the deployment's stores: never (they are split per workspace). */
export function useDeploymentShared(): boolean {
  return false
}

/** Whether a write to the shared stores (a Promote, a new list) is refused here: never. */
export function useSharedStoreWriteRefused(): boolean {
  return false
}

/** Whether the current workspace still shows and writes the deployment's projects (the projects' switch off): false
 *  outside a workspace, until the server answers, for an answer about another workspace, and when it says no. */
export function useProjectsShared(): boolean {
  const { workspace, server } = useCurrentAnswer()
  return workspace !== null && server.data?.id === workspace.id && projectsShared(server.data)
}

/** A new project's refusal here: in a workspace, until the server says its projects are its own (unknown counts as
 *  shared, so a quick save cannot slip through before the answer; a failed read stays refused too). */
export function useProjectWriteRefused(): boolean {
  const { workspace, server } = useCurrentAnswer()
  if (workspace === null) return false
  return server.data?.id !== workspace.id || projectsShared(server.data)
}

/** Whether the server's answer about the current workspace failed (a new project stays refused then). */
export function useWorkspaceCheckFailed(): boolean {
  const { workspace, server } = useCurrentAnswer()
  return workspace !== null && server.isError
}

/** The projects' refusal in the reader's language (common.json `workspaces.sharedUntilSwitched`). Once the deployment
 *  has moved into default (`GET /me/workspaces` `deployment_moved`) it points to default instead
 *  (`workspaces.sharedUntilSwitchedMoved`); in a workspace itself slugged `default` yet refused, pointing there would
 *  be a dead end, so it asks an administrator. */
export function sharedUntilSwitchedText(moved = isDeploymentMoved(),
  slug: string | undefined = currentWorkspace()?.slug): string {
  if (moved && slug === DEFAULT_WORKSPACE_SLUG) return i18n.t('workspaces.sharedMovedAskAdministrator', { ns: 'common' })
  return i18n.t(moved ? 'workspaces.sharedUntilSwitchedMoved' : 'workspaces.sharedUntilSwitched', { ns: 'common' })
}

/** The up-front refusal's sentence for the current workspace (the projects'), kept for the pages that still read it. */
export function useSharedRefusalText(): string {
  return sharedUntilSwitchedText()
}

/** The sharing refusal's sentence when `error` is it: never since 8.00.00 (the server no longer refuses for sharing),
 *  so null; kept only until the error formatters that still ask drop the call. */
export function sharedUntilSwitchedMessage(_error: unknown): string | null {
  return null
}
