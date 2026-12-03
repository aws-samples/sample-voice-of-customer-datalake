/**
 * A plan step's refusal of an automation the deployment would own, made from a workspace that still shares the
 * deployment's data (the owner's item A, 7.240.00; docs/multi-workspace.md "Before the switch").
 *
 * Why here: the agents API's calls go without the workspace header (assistant/tools/internal-api.ts
 * `deploymentScoped`), so a plan's `create_agent`, `create_workflow` or `duplicate_workflow` always creates the
 * deployment's automation, and the API cannot tell it came from a workspace. The web app refuses its own
 * `create_agent` (frontend/src/workspace/sharedUntilSwitched.ts `automationRefusedNow`); a plan approved in the same
 * workspace must not go around it. (The other way, for later: a header naming the origin workspace on those calls,
 * so the agents API's create routes refuse with `refuse_deployment_write_in_workspace` for every caller and the rule
 * lives in Python alone. It needs a route change and a header the web app sends too; 3g3-ui-agents makes it moot.)
 *
 * The rule is the server's (lambda/api/workspaces_handler.py `deployment_shared`, LOCKSTEP): every workspace but
 * default shares until the flip (lambda/shared/project_request_scope.py `RESOLVE`), none after. The workspace is first
 * checked as slice 1 checks a step's reads (assistant/tools/read-scope.ts `verifyReadScope`: the approver a member, the
 * workspace active); one the approver may not enter is refused as not found, and nothing is sent either way.
 *
 * IAM: one GetItem of the workspace's `META`, held to {@link SLUG_READ_ATTRIBUTES} (lib/stacks/plan-step-lambda.ts,
 * lib/utils/workspace-resolution-grants.ts `PLAN_STEP_SLUG_ATTRIBUTES`, LOCKSTEP).
 *
 * @module plan-step/deployment-shared
 */
import { WORKSPACE_NOT_FOUND, type WorkspaceMembership } from '../assistant/session/workspace-member.js';
import { readWorkspaceRow, type StatusDocClient } from '../assistant/session/workspace-status.js';
import { verifyReadScope } from '../assistant/tools/read-scope.js';
import type { CallerClaims } from '../assistant/types.js';

/** Whether the deployment's rows are split into workspaces yet: LOCKSTEP with lambda/shared/project_request_scope.py
 *  `RESOLVE` (false until the flip, 3h-S12; the flip changes both in one commit). */
const DEPLOYMENT_RESOLVED = false;

/** LOCKSTEP with lambda/shared/workspace_ids.py `DEFAULT_WORKSPACE_SLUG`. */
const DEFAULT_WORKSPACE_SLUG = 'default';

/** LOCKSTEP with lambda/shared/project_request_scope.py `SHARED_UNTIL_SWITCHED`: the same sentence the server and the
 *  web app give. */
export const SHARED_UNTIL_SWITCHED = 'Projects, people and agents are shared across the deployment until workspaces are '
  + 'switched on: do this outside a workspace or in the default workspace.';

/** The plan writes that create an automation the deployment owns (the agents API, called without a workspace): an
 *  agent, a flow, and a flow's copy (`POST /workflows/{id}/duplicate`, a new flow). The writes that change one
 *  already there (update, enable, run, cancel) are not creates, as in the web app. */
const DEPLOYMENT_AUTOMATION_CREATES: ReadonlySet<string> = new Set(['create_agent', 'create_workflow', 'duplicate_workflow']);

/** What the slug read names: a subset of lambda/shared/workspace.py `META_READ_ATTRIBUTES`, and exactly the grant's
 *  (lib/utils/workspace-resolution-grants.ts `PLAN_STEP_SLUG_ATTRIBUTES`, LOCKSTEP). A read of its own, not merged
 *  into the status read (`STATUS_READ_ATTRIBUTES`): that grant is the chat's too, which must never read a slug. */
export const SLUG_READ_ATTRIBUTES = ['pk', 'sk', 'slug'] as const;

export interface WorkspaceSharing {
  /** Whether `workspace` still shares the deployment's data (read fresh; a failed read rejects as it is). */
  sharesDeployment(workspace: string): Promise<boolean>;
}

/** The server's rule over a workspace's slug (`resolved`: the flip, {@link DEPLOYMENT_RESOLVED}): a missing slug is
 *  not default, so it is refused (fail closed). */
export function slugSharesDeployment(slug: unknown, resolved: boolean = DEPLOYMENT_RESOLVED): boolean {
  return !resolved && slug !== DEFAULT_WORKSPACE_SLUG;
}

/** The sharing read over voc-workspaces (`resolved`: the flip, for the tests; the deployment's constant otherwise). */
export function createWorkspaceSharing(client: StatusDocClient, tableName: string,
  resolved: boolean = DEPLOYMENT_RESOLVED): WorkspaceSharing {
  return {
    async sharesDeployment(workspace) {
      const meta = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: 'META' }, SLUG_READ_ATTRIBUTES);
      return slugSharesDeployment(meta.slug, resolved);
    },
  };
}

/** What the refusal needs: the approver's membership (slice 1's check) and the sharing read; either absent fails
 *  closed for a named workspace. */
export interface SharedRefusalDeps {
  readonly membership?: WorkspaceMembership;
  readonly sharing?: WorkspaceSharing;
}

/**
 * The refusal's sentence for `tool` run with `claims`, or undefined to go on: only for an automation create, only
 * from a named workspace, only before the flip ({@link slugSharesDeployment}). A workspace the approver may not enter
 * answers the one not-found sentence; one that shares, or a deployment with no table to tell, the shared sentence.
 * The sentence alone: a step's failure carries text, not a code (event.ts `finalFailure`).
 */
export async function sharedAutomationRefusal(deps: SharedRefusalDeps, claims: CallerClaims, tool: string): Promise<string | undefined> {
  if (!DEPLOYMENT_AUTOMATION_CREATES.has(tool)) return undefined;
  const scope = await verifyReadScope(deps.membership, claims);
  if (scope.kind === 'deployment') return undefined;
  if (scope.kind === 'refused') return WORKSPACE_NOT_FOUND;
  // Defensive: handler.ts builds the membership and the sharing read together, from WORKSPACES_TABLE, or neither.
  if (deps.sharing === undefined) return SHARED_UNTIL_SWITCHED;
  return await deps.sharing.sharesDeployment(scope.workspace) ? SHARED_UNTIL_SWITCHED : undefined;
}
