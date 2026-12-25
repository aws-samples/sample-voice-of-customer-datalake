/**
 * A plan step's check before an automation create (an agent, a flow, a flow's copy) made from a workspace.
 *
 * Since 8.00.00 the automations are split per workspace on every deployment (lambda/shared/project_request_scope.py;
 * docs/multi-workspace.md): an automation created from a workspace is that workspace's, so nothing is refused for
 * sharing the deployment's data. What stays is slice 1's check of the step's workspace (assistant/tools/read-scope.ts
 * `verifyReadScope`: the approver a member, the workspace active): one the approver may not enter is refused as not
 * found, before anything is sent.
 *
 * @module plan-step/deployment-shared
 */
import { WORKSPACE_NOT_FOUND, type WorkspaceMembership } from '../assistant/session/workspace-member.js';
import type { WorkspaceSharing } from '../assistant/session/workspace-sharing.js';
import { verifyReadScope } from '../assistant/tools/read-scope.js';
import type { CallerClaims } from '../assistant/types.js';

/** The plan writes that create an automation: an agent, a flow, and a flow's copy (`POST /workflows/{id}/duplicate`,
 *  a new flow). The writes that change one already there (update, enable, run, cancel) are not creates. */
export const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow', 'duplicate_workflow']);

/** What the check needs: the approver's membership (slice 1's check). `sharing` is unread, kept only until
 *  plan-step/handler.ts and plan-step/deps.ts stop passing it. */
export interface SharedRefusalDeps {
  readonly membership?: WorkspaceMembership;
  readonly sharing?: WorkspaceSharing;
}

/**
 * The refusal's sentence for `tool` run with `claims`, or undefined to go on: only for an automation create from a
 * named workspace the approver may not enter (the one not-found sentence). A workspace's own automation goes on.
 * The sentence alone: a step's failure carries text, not a code (event.ts `finalFailure`).
 */
export async function sharedAutomationRefusal(deps: SharedRefusalDeps, claims: CallerClaims, tool: string): Promise<string | undefined> {
  if (!DEPLOYMENT_AUTOMATION_CREATES.has(tool)) return undefined;
  const scope = await verifyReadScope(deps.membership, claims);
  return scope.kind === 'refused' ? WORKSPACE_NOT_FOUND : undefined;
}
