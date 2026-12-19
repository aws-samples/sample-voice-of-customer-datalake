/**
 * @fileoverview (W1, 7.617.00) The scope of the web app's agents and workflows calls (api/agentsApi.ts,
 * api/workflowsApi.ts). The agents API acts in the workspace a request names (docs/multi-workspace.md 3g3-a), so the
 * client picks: the current workspace's once the deployment has moved into default (its rows are default's), or when
 * that workspace has its own data (`GET /me/workspaces/current` says `deployment_shared: false`), whose agents now run
 * there (W1); the deployment's outside a workspace, and in a workspace that still shares the deployment's data (its
 * page shows the deployment's agents, as before).
 *
 * No answer, no call: until the current workspace's own answer is in, a call waits, and a failed answer fails the call
 * (the page's error and its Retry), never a call in the deployment's scope. The answer is the app's one cached answer
 * (`currentWorkspaceKey`, the query useServerWorkspace, useAutomationRefused and sharedRefusalNow read), so the page asks
 * the server once and every rule reads the same answer; a failed one is asked again by the next call.
 *
 * @module workspace/agentsCallScope
 */
import { QueryClient } from '@tanstack/react-query'
import type { RequestScope } from '../api/baseUrl'
import { currentWorkspaceKey, workspacesApi } from '../api/workspacesApi'
import type { ServerWorkspace } from '../api/workspacesApi'
import { currentWorkspace } from './currentWorkspace'
import { isDeploymentMoved } from './workspacesRequired'

/** The cache the answer is read from: the app's QueryClient once bound (api/queryPolicies.ts), else one of its own. */
const answers = { client: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }

/** Read the current workspace's answer from `client`, the app's QueryClient (the one the pages read it from). */
export function bindAgentsCallScope(client: QueryClient): void {
  answers.client = client
}

/** The current workspace's answer: the cached one, else asked once (a failed one is asked again next time). */
function answerFor(id: string): Promise<ServerWorkspace> {
  const key = currentWorkspaceKey(id)
  const cached = answers.client.getQueryData<ServerWorkspace>(key)
  if (cached !== undefined) return Promise.resolve(cached)
  return answers.client.query<ServerWorkspace>({ queryKey: key, queryFn: workspacesApi.current, retry: false })
}

/** The scope the next agents or workflows call goes in (the module's rules); it waits for the workspace's answer. */
export async function agentsCallScope(): Promise<RequestScope> {
  if (isDeploymentMoved()) return 'workspace'
  const workspace = currentWorkspace()
  if (workspace === null) return 'deployment'
  const answer = await answerFor(workspace.id)
  return answer.id === workspace.id && !answer.deployment_shared ? 'workspace' : 'deployment'
}
