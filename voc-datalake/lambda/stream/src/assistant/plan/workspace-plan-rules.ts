/**
 * What a workspace refuses in a plan, said before its card (the chat run; the server's own refusals stand behind it):
 * a plan's agent run where none may start (agent-route-rules.ts `workspaceAgentErrors`; the agents API's 409
 * `runs_not_in_workspace`, which an agent's enable and a run's cancel answer too).
 *
 * Since 8.00.00 nothing is refused for sharing the deployment's data: the shared stores (the participants, a board
 * request's Promote, the automations, the brief) are split per workspace on every deployment
 * (lambda/shared/project_request_scope.py), so a project's, an automation's or a participant list's create made in a
 * workspace is that workspace's and goes to its card.
 *
 * A plan with such a step comes back from propose_plan as errors (every refused step, in order), so the assistant
 * says what cannot happen there instead of a card the server would refuse after the plan's imports had run.
 *
 * @module assistant/plan/workspace-plan-rules
 */
import { DEPLOYMENT_AUTOMATION_CREATES } from '../../plan-step/deployment-shared.js';
import { SHARED_UNTIL_SWITCHED } from '../session/workspace-sharing.js';
import type { AssistantRunContext } from '../types.js';
import { workspaceAgentErrors } from './agent-route-rules.js';
import type { VocPlan } from './schema.js';

/** The plan writes and direct writes the sharing rule refused before 8.00.00, and its refusal text. Nothing reads
 *  them to refuse any more: kept only for evals/rubric.ts and its tests (their old cases), then deleted. */
export const SHARED_PLAN_WRITES: readonly string[] = ['create_project', ...DEPLOYMENT_AUTOMATION_CREATES];
export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants'];
export const SHARED_REFUSAL = `${SHARED_UNTIL_SWITCHED} Tell the user that this cannot be done in this workspace, and `
  + 'why, in those words; do not propose it again here.';

/** The workspace the run acts in. */
type WorkspaceContext = Pick<AssistantRunContext, 'claims'>;

type PlanError = { step: string; field: string; message: string };

/** Every step of `plan` its workspace refuses, in step order: the agent rule's (a run, an agent's enable, a run's
 *  cancel, a run's wait; none in the one workspace a run may be in, agent-route-rules.ts). */
export function workspacePlanErrors(plan: VocPlan, ctx: WorkspaceContext): PlanError[] {
  const order = new Map(plan.steps.map((step, index) => [step.id, index]));
  return workspaceAgentErrors(plan, ctx.claims['voc:workspace'])
    .sort((a, b) => (order.get(a.step) ?? 0) - (order.get(b.step) ?? 0));
}
