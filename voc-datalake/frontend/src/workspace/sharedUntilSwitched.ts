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
import { apiErrorCode, serverReason } from '../lib/errors'
import { currentWorkspace, useCurrentWorkspace } from './currentWorkspace'
import { useServerWorkspace } from './useMyWorkspaces'
import { isDeploymentMoved, useDeploymentMoved } from './workspacesRequired'
import { DEFAULT_WORKSPACE_SLUG } from './workspacePath'

/** The server's code for the refusal (project_request_scope.py `SHARED_UNTIL_SWITCHED_CODE`). */
const SHARED_UNTIL_SWITCHED_CODE = 'shared_until_switched_on'
/** The same refusal with the projects' switch on, every workspace refused (`SHARED_IN_EVERY_WORKSPACE_CODE`). */
const SHARED_IN_EVERY_WORKSPACE_CODE = 'shared_in_every_workspace'

/** The current workspace and the server's answer about it (`GET /me/workspaces/current`). */
function useCurrentAnswer() {
  const workspace = useCurrentWorkspace()
  return { workspace, server: useServerWorkspace(workspace?.id ?? null) }
}

/** What the server's answer says of the current workspace: false outside a workspace, until the server answers and
 *  for an answer about another workspace. */
function useSaidHere(says: (answer: ServerWorkspace) => boolean): boolean {
  const { workspace, server } = useCurrentAnswer()
  return workspace !== null && server.data?.id === workspace.id && says(server.data)
}

/** A write's refusal in the current workspace: none outside one; refused until the server answers about it (unknown
 *  counts as shared), then as `shared` reads the answer. */
function useRefusedHere(shared: (answer: ServerWorkspace) => boolean): boolean {
  const { workspace, server } = useCurrentAnswer()
  if (workspace === null) return false
  return server.data?.id !== workspace.id || shared(server.data)
}

/** Whether the current workspace still shows and writes the deployment's data: false outside a workspace, until the
 *  server answers, for an answer about another workspace, and when it says no. */
export function useDeploymentShared(): boolean {
  return useSaidHere((answer) => answer.deployment_shared)
}

/** Whether the current workspace still shows and writes the deployment's projects (3h-S12a-1: the projects' switch
 *  splits them before the other shared stores), as {@link useDeploymentShared} reads the shared ones. */
export function useProjectsShared(): boolean {
  return useSaidHere(projectsShared)
}

/** Whether the current workspace's projects are its own while the other stores are still the deployment's (the
 *  projects' switch on, {@link sharedInEveryWorkspace}): the shared-data note names no projects then. */
export function useProjectsSplit(): boolean {
  return useSaidHere(sharedInEveryWorkspace)
}

/** A new project's refusal here: as {@link useSharedStoreWriteRefused}, on the projects' own answer. */
export function useProjectWriteRefused(): boolean {
  return useRefusedHere(projectsShared)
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
  return useRefusedHere((answer) => answer.deployment_shared)
}

/** Whether the server's answer about the current workspace failed (a deployment write stays refused then). */
export function useWorkspaceCheckFailed(): boolean {
  const { workspace, server } = useCurrentAnswer()
  return workspace !== null && server.isError
}

/** A new automation's refusal: the deployment write's, in a workspace that still shares the deployment's data (the
 *  web app's agents calls name the current workspace when it has its own data, or once the deployment moved into
 *  default: workspace/agentsCallScope.ts, W1). */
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
  const { workspace, server } = useCurrentAnswer()
  const moved = useDeploymentMoved()
  return sharedUntilSwitchedText(server.data?.id === workspace?.id && sharedInEveryWorkspace(server.data), moved,
    workspace?.slug)
}

/** common.json's key of each refusal, before the move ("do this outside a workspace…") and after it ("…in the default
 *  workspace": the route split, the server's `_MOVED` sentences), and the one that asks an administrator. */
const REFUSAL_KEYS = {
  sharedUntilSwitched: 'workspaces.sharedUntilSwitched',
  sharedInEveryWorkspace: 'workspaces.sharedInEveryWorkspace',
  sharedUntilSwitchedMoved: 'workspaces.sharedUntilSwitchedMoved',
  sharedInEveryWorkspaceMoved: 'workspaces.sharedInEveryWorkspaceMoved',
  sharedMovedAskAdministrator: 'workspaces.sharedMovedAskAdministrator',
} as const

/**
 * The server's own English sentences (lambda/shared/project_request_scope.py, held to it by
 * workspaceRefusals.lockstep.test.ts), each to its key: a refusal is told by its sentence first, so the one the web
 * app cannot tell from its own state reads right too (asking an administrator, when the workspace is slugged default
 * but is not the mark's, or the mark is malformed).
 */
export const SERVER_REFUSAL_SENTENCES: Readonly<Record<string, string>> = Object.fromEntries([
  ['Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a '
    + 'workspace or in the default workspace.', REFUSAL_KEYS.sharedUntilSwitched],
  ['People and agents are shared across the deployment until workspaces are switched on: do this outside a workspace.',
    REFUSAL_KEYS.sharedInEveryWorkspace],
  ['Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the '
    + 'default workspace.', REFUSAL_KEYS.sharedUntilSwitchedMoved],
  ['People and agents are shared across the deployment until workspaces are switched on: do this in the default '
    + 'workspace.', REFUSAL_KEYS.sharedInEveryWorkspaceMoved],
  ["People and agents can't be changed in this workspace until the deployment's move into the default workspace is "
    + 'finished: ask your administrator.', REFUSAL_KEYS.sharedMovedAskAdministrator],
])

/**
 * The refusal in the reader's language (common.json `workspaces.sharedUntilSwitched`; with the projects' switch on,
 * `workspaces.sharedInEveryWorkspace`). Once the deployment has moved into default (`GET /me/workspaces`
 * `deployment_moved`) each points to default instead, as the server's do since slice B (`…Moved`); in a workspace that
 * is itself slugged `default` yet refused (so not the mark's, the server's `_refusal_sentence`), pointing there would be
 * a dead end, so it asks an administrator.
 */
export function sharedUntilSwitchedText(everyWorkspace = false, moved = isDeploymentMoved(),
  slug: string | undefined = currentWorkspace()?.slug): string {
  if (moved && slug === DEFAULT_WORKSPACE_SLUG) return i18n.t(REFUSAL_KEYS.sharedMovedAskAdministrator, { ns: 'common' })
  const before = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspace : REFUSAL_KEYS.sharedUntilSwitched
  const after = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspaceMoved : REFUSAL_KEYS.sharedUntilSwitchedMoved
  return i18n.t(moved ? after : before, { ns: 'common' })
}

/** The refusal's sentence when `error` is it (the server's code): the one its own sentence names, else as the
 *  web app's state says ({@link sharedUntilSwitchedText}); null for any other error. */
export function sharedUntilSwitchedMessage(error: unknown): string | null {
  const code = apiErrorCode(error)
  if (code !== SHARED_IN_EVERY_WORKSPACE_CODE && code !== SHARED_UNTIL_SWITCHED_CODE) return null
  const named = SERVER_REFUSAL_SENTENCES[serverReason(error) ?? '']
  if (named !== undefined) return i18n.t(named, { ns: 'common' })
  return sharedUntilSwitchedText(code === SHARED_IN_EVERY_WORKSPACE_CODE)
}
