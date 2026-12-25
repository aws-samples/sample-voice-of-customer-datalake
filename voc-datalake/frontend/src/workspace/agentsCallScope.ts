/**
 * @fileoverview The scope of the web app's agents and workflows calls (api/agentsApi.ts, api/workflowsApi.ts;
 * 8.00.00, every feature per workspace). The agents API acts in the workspace a request names
 * (lambda/api/agents_handler.py), and every workspace holds its own automations, workflows and runs, so each call
 * names the current workspace (`X-Workspace-Id`, api/baseUrl.ts `workspaceHeader`); outside a workspace no header is
 * sent and the call reaches the deployment's agents, as before. The engineering family keeps its own scope
 * (workspace/workspacesRequired.ts `engineeringCallScope`).
 *
 * @module workspace/agentsCallScope
 */
import type { RequestScope } from '../api/baseUrl'

/** The scope the next agents or workflows call goes in: the current workspace's (none outside a workspace). */
export function agentsCallScope(): Promise<RequestScope> {
  return Promise.resolve('workspace')
}
