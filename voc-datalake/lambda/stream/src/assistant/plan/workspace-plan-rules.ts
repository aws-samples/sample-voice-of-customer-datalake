/**
 * What a workspace refuses, said before any card (the chat run; the server's own refusals stand behind it):
 *
 * - a plan's agent run, in any workspace, the default one included (agent-route-rules.ts: none starts in one yet; the
 *   agents API's 409 `runs_not_in_workspace`, which an agent's enable and a run's cancel answer too, for the plan step,
 *   which sends the workspace's header). A direct (card) agent write goes to its card: the card calls the agents API
 *   in the deployment's scope (frontend/src/api/agentsApi.ts), which accepts it;
 * - in a workspace that still shares the deployment's data (before the flip; the run's
 *   `workspaceSharesDeployment`, read from the workspace's own `META` by the server's rule,
 *   session/workspace-sharing.ts), a write that lands in the deployment's shared rows: a project's create (the
 *   server's 400 `shared_until_switched_on`, 7.240.00), an automation's or a flow's create (the plan step's refusal,
 *   7.258.00, and the web app's), and a participant list or its people (the server's 400).
 *
 * A plan with such a step comes back from propose_plan as errors (every refused step, in order) and a direct write
 * from its tool call as an error, so the assistant says what cannot happen there instead of a card the server would
 * refuse after the plan's imports had run. The sentence is the server's, followed by what to tell the user.
 *
 * @module assistant/plan/workspace-plan-rules
 */
import { SHARED_UNTIL_SWITCHED } from '../session/workspace-sharing.js';
import type { AssistantRunContext } from '../types.js';
import { AGENT_RUN_IN_WORKSPACE, workspaceAgentErrors } from './agent-route-rules.js';
import type { VocPlan } from './schema.js';

/** The plan writes a sharing workspace refuses (each a plan write tool). */
export const SHARED_PLAN_WRITES: readonly string[] = ['create_project', 'create_agent', 'create_workflow', 'duplicate_workflow'];

/** The direct (card) writes it refuses: the plan's, and the participant writes that are never plan steps. */
export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants'];

/** What the stream itself tells the user when the workspace refused a write for sharing the deployment's data, and
 *  what a later card of the same run carries (runtime/tool-calls.ts): the server's sentence, whatever the model says. */
export const WORKSPACE_NOTICE = SHARED_UNTIL_SWITCHED;

/** What the model reads for a refused step or write: the server's sentence, then what to say. */
export const SHARED_REFUSAL = `${SHARED_UNTIL_SWITCHED} Tell the user that this cannot be done in this workspace, and why, `
  + 'in those words; do not propose it again here.';

/** The agent writes no workspace starts, the default one included (the agents API's 409 `runs_not_in_workspace`). */
export const AGENT_WORKSPACE_WRITES: readonly string[] = ['run_agent', 'enable_agent', 'cancel_agent_run'];

/** An agent step's or write's reason in a workspace that shares: the agent rule's, without its fallback (whose project
 *  create the shared rule refuses too): never "do this in the default workspace", where no agent run starts either. */
export const AGENT_IN_SHARED_WORKSPACE = 'no agent run starts in a workspace yet, the default one included: tell the user '
  + 'that agents run outside workspaces only';

/** The workspace the run acts in, and whether it shares the deployment's data. */
type WorkspaceContext = Pick<AssistantRunContext, 'claims' | 'workspaceSharesDeployment'>;

type PlanError = { step: string; field: string; message: string };

function sharing(ctx: WorkspaceContext): boolean {
  return ctx.workspaceSharesDeployment === true;
}

/** Every step of `plan` its workspace refuses, in step order: an agent step by the agent rule (in a sharing workspace
 *  without its fallback, whose project create would be refused next), a shared write by the shared rule; both blockers
 *  named when both hold. */
export function workspacePlanErrors(plan: VocPlan, ctx: WorkspaceContext): PlanError[] {
  const shared = sharing(ctx);
  const workspace = ctx.claims['voc:workspace'];
  const named = workspace !== undefined && workspace.trim() !== '';
  // 7.254.00's rule covers a run and its wait; an agent's enable and a run's cancel meet the same 409.
  const otherAgentWrites: PlanError[] = named
    ? plan.steps.flatMap((step) => (step.kind === 'write' && step.write.tool !== 'run_agent'
      && AGENT_WORKSPACE_WRITES.includes(step.write.tool) ? [{ step: step.id, field: 'write.tool', message: AGENT_RUN_IN_WORKSPACE }] : []))
    : [];
  const agent = [...workspaceAgentErrors(plan, workspace), ...otherAgentWrites]
    .map((error) => (shared ? { ...error, message: AGENT_IN_SHARED_WORKSPACE } : error));
  const writes = shared
    ? plan.steps.flatMap((step) => (step.kind === 'write' && SHARED_PLAN_WRITES.includes(step.write.tool)
      ? [{ step: step.id, field: 'write.tool', message: SHARED_REFUSAL }]
      : []))
    : [];
  const order = new Map(plan.steps.map((step, index) => [step.id, index]));
  return [...agent, ...writes].sort((a, b) => (order.get(a.step) ?? 0) - (order.get(b.step) ?? 0));
}

/** A direct write's refusal in the run's workspace, or undefined to go on to its card. An agent write is never refused
 *  here: its card calls the agents API in the deployment's scope, which accepts it in any workspace. */
export function workspaceWriteRefusal(tool: string, ctx: WorkspaceContext): string | undefined {
  return sharing(ctx) && SHARED_DIRECT_WRITES.includes(tool) ? SHARED_REFUSAL : undefined;
}
