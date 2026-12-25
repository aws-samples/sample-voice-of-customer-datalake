/**
 * What a workspace refuses, said before any card (the chat run; the server's own refusals stand behind it):
 *
 * - a plan's agent run, in any workspace, the default one included (agent-route-rules.ts: none starts in one yet; the
 *   agents API's 409 `runs_not_in_workspace`, which an agent's enable and a run's cancel answer too, for the plan step,
 *   which sends the workspace's header). A direct (card) agent write goes to its card: the card calls the agents API
 *   in the deployment's scope, once moved in the current workspace (frontend/src/api/agentsApi.ts, slice E), and the
 *   API accepts it;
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
import { DEPLOYMENT_AUTOMATION_CREATES } from '../../plan-step/deployment-shared.js';
import { isMovedSentence, PROJECTS_RESOLVED, SHARED_SENTENCE } from '../session/workspace-sharing.js';
import type { AssistantRunContext } from '../types.js';
import { workspaceAgentErrors } from './agent-route-rules.js';
import type { VocPlan } from './schema.js';

/** The plan writes a sharing workspace refuses (each a plan write tool): a project's create while the projects' switch
 *  is off (3h-S12a-1: on, the project is the workspace's), and the automation creates the plan step refuses at run
 *  time (plan-step/deployment-shared.ts, the one list). */
export function sharedPlanWrites(projects: boolean): readonly string[] {
  return [...(projects ? [] : ['create_project']), ...DEPLOYMENT_AUTOMATION_CREATES];
}
export const SHARED_PLAN_WRITES: readonly string[] = sharedPlanWrites(PROJECTS_RESOLVED);

/** The direct (card) writes it refuses: the plan's, and the participant writes that are never plan steps. */
export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants'];

/** What the model reads for a refused step or write: the server's sentence, then what to say. (The stream also says
 *  the sentence itself to the user, once a run, and a later card carries it: runtime/tool-calls.ts.) */
export function sharedRefusal(sentence: string): string {
  return `${sentence} Tell the user that this cannot be done in this workspace, and why, in those words; do not `
    + 'propose it again here.';
}
/** The refusal before the move, the deployment's sentence ({@link SHARED_SENTENCE}). */
export const SHARED_REFUSAL = sharedRefusal(SHARED_SENTENCE);

/** An agent step's or write's reason in a workspace that shares: the agent rule's, without its fallback (whose project
 *  create the shared rule refuses too): never "do this in the default workspace", where no agent run starts either. */
export const AGENT_IN_SHARED_WORKSPACE = 'no agent run starts in a workspace yet, the default one included: tell the user '
  + 'that agents run outside workspaces only';
/** The same once the deployment has moved into default (slice D): outside a workspace a run answers the move's 409
 *  then, so it says no agent run starts here yet, never "outside workspaces". */
export const AGENT_IN_SHARED_WORKSPACE_MOVED = 'no agent run starts in a workspace yet, the default one included, and '
  + 'this deployment has moved into its default workspace: tell the user that agent runs are not open yet';

/** The workspace the run acts in, and whether it shares the deployment's data. */
type WorkspaceContext = Pick<AssistantRunContext, 'claims' | 'workspaceSharesDeployment' | 'workspaceSharedSentence'>;

type PlanError = { step: string; field: string; message: string };

function sharing(ctx: WorkspaceContext): boolean {
  return ctx.workspaceSharesDeployment === true;
}

/** The agent rule's reason in a sharing workspace: once moved (its sentence a moved one), never "outside". */
function agentSentence(ctx: WorkspaceContext): string {
  return isMovedSentence(ctx.workspaceSharedSentence) ? AGENT_IN_SHARED_WORKSPACE_MOVED : AGENT_IN_SHARED_WORKSPACE;
}

/** The run's refusal, its workspace's sentence as the server gives it (after the move too). */
function refusalOf(ctx: WorkspaceContext): string {
  return ctx.workspaceSharedSentence === undefined ? SHARED_REFUSAL : sharedRefusal(ctx.workspaceSharedSentence);
}

/** Every step of `plan` its workspace refuses, in step order: an agent step by the agent rule (in a sharing workspace
 *  without its fallback, whose project create would be refused next), a shared write by the shared rule; both blockers
 *  named when both hold. */
export function workspacePlanErrors(plan: VocPlan, ctx: WorkspaceContext): PlanError[] {
  const shared = sharing(ctx);
  // The agent rule covers every agent write (a run, an agent's enable, a run's cancel: the same 409) and a run's wait;
  // it refuses none in the one workspace a run may be in (agent-route-rules.ts, 3g3-r2c).
  const agent = workspaceAgentErrors(plan, ctx.claims['voc:workspace'])
    .map((error) => (shared ? { ...error, message: agentSentence(ctx) } : error));
  const writes = shared
    ? plan.steps.flatMap((step) => (step.kind === 'write' && SHARED_PLAN_WRITES.includes(step.write.tool)
      ? [{ step: step.id, field: 'write.tool', message: refusalOf(ctx) }]
      : []))
    : [];
  const order = new Map(plan.steps.map((step, index) => [step.id, index]));
  return [...agent, ...writes].sort((a, b) => (order.get(a.step) ?? 0) - (order.get(b.step) ?? 0));
}

/** A direct write's refusal in the run's workspace, or undefined to go on to its card. An agent write is never refused
 *  here: its card calls the agents API in the deployment's scope (once moved, the current workspace's), which accepts
 *  it. */
export function workspaceWriteRefusal(tool: string, ctx: WorkspaceContext): string | undefined {
  return sharing(ctx) && SHARED_DIRECT_WRITES.includes(tool) ? refusalOf(ctx) : undefined;
}
