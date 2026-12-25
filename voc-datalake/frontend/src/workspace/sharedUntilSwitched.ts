/**
 * @fileoverview What a workspace still shares with the deployment: only its projects, before the deployment's move.
 *
 * Since 8.00.00 the deployment's shared stores (the participants, a board request's Promote, the automations, the
 * morning brief) are split per workspace on every deployment (lambda/shared/project_request_scope.py): a workspace
 * reads and writes its own rows, so nothing here refuses a write to them.
 *
 * The projects keep their own answer (`GET /me/workspaces/current` `projects_shared`: the projects' switch,
 * 3h-S12a-1): on a deployment whose projects are not split yet, a workspace other than default still shows the
 * deployment's projects, so a new project's dialog says so and keeps its create off (`useProjectWriteRefused`).
 *
 * @module workspace/sharedUntilSwitched
 */
import i18n from 'i18next'
import type { ServerWorkspace } from '../api/workspacesApi'
import { apiErrorCode } from '../lib/errors'
import { useCurrentWorkspace } from './currentWorkspace'
import { useServerWorkspace } from './useMyWorkspaces'
import { isDeploymentMoved } from './workspacesRequired'

/** The current workspace and the server's answer about it (`GET /me/workspaces/current`). */
function useCurrentAnswer() {
  const workspace = useCurrentWorkspace()
  return { workspace, server: useServerWorkspace(workspace?.id ?? null) }
}

/** Whether the server's answer says the current workspace still shows the deployment's projects. */
function projectsShared(answer: ServerWorkspace): boolean {
  return answer.projects_shared === true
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

/** The server's code for a new project it refuses in a workspace while the projects are the deployment's
 *  (lambda/shared/project_request_scope.py `PROJECTS_IN_DEPLOYMENT_CODE`, `refuse_project_create_elsewhere`). */
const PROJECTS_IN_DEPLOYMENT_CODE = 'projects_in_deployment'

/** The projects' refusal in the reader's language, the server's two sentences (project_request_scope.py
 *  `PROJECTS_IN_DEPLOYMENT`, common.json `workspaces.sharedUntilSwitched`; once the deployment has moved into default,
 *  `GET /me/workspaces` `deployment_moved`, `PROJECTS_IN_DEPLOYMENT_MOVED`, `workspaces.sharedUntilSwitchedMoved`:
 *  no workspace makes one until the move is finished). */
export function sharedUntilSwitchedText(moved = isDeploymentMoved()): string {
  return i18n.t(moved ? 'workspaces.sharedUntilSwitchedMoved' : 'workspaces.sharedUntilSwitched', { ns: 'common' })
}

/** The projects' refusal when `error` is the server's (its code, never its text), else null. */
export function projectsRefusalMessage(error: unknown): string | null {
  return apiErrorCode(error) === PROJECTS_IN_DEPLOYMENT_CODE ? sharedUntilSwitchedText() : null
}
