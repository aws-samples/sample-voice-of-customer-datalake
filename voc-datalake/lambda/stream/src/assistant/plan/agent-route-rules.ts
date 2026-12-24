/**
 * A plan proposed in a workspace runs no agent there, but in the one workspace a run may be in (3g3-r2c:
 * `runsWorkspace`, the engineering scope's, default's id after the cut-over), where its agent steps are kept
 * (docs/autonomous-agents.md). The agents API refuses its `run_agent`, `enable_agent` and `cancel_agent_run` (409
 * `runs_not_in_workspace`) and the conductor its `agent_run` wait (agents/plan_waits.py `AGENT_RUN_NOT_IN_WORKSPACE`),
 * so such a plan could only fail after its approval. propose_plan refuses those steps before any card is shown, and
 * the assistant proposes the plan without the agent (tools/guidance.ts, the one-plan route). Stream-only: the
 * workspace is the request's (`voc:workspace`), not part of the plan, so the shared validators cannot see it; a plan
 * created another way still fails at run time.
 */
import { runsWorkspace } from './agent-runs-scope.js';
import type { PlanStep, VocPlan } from './schema.js';

export const AGENT_RUN_IN_WORKSPACE = 'no agent run starts in a workspace yet: propose the plan without the agent '
  + '(the imports, a choosing step, then the project and its jobs)';

/** The agent writes no workspace starts, the default one included: the agents API answers a run, an agent's enable and
 *  a run's cancel from a workspace with the same 409 `runs_not_in_workspace`. */
export const AGENT_WORKSPACE_WRITES: readonly string[] = ['run_agent', 'enable_agent', 'cancel_agent_run'];

function isAgentStep(step: PlanStep): boolean {
  return (step.kind === 'write' && AGENT_WORKSPACE_WRITES.includes(step.write.tool))
    || (step.kind === 'wait' && step.wait.for === 'agent_run');
}

/** The errors for a plan's agent steps (its agent writes and its `agent_run` waits), in step order, when it is
 *  proposed in `workspace` (none outside a workspace, and none in `runsIn`, the one workspace a run may be in). */
export function workspaceAgentErrors(plan: VocPlan, workspace: string | undefined,
  runsIn: string | undefined = runsWorkspace()): { step: string; field: string; message: string }[] {
  if (workspace === undefined || workspace.trim() === '' || (runsIn !== undefined && workspace.trim() === runsIn)) {
    return [];
  }
  return plan.steps.filter(isAgentStep)
    .map((step) => ({ step: step.id, field: step.kind === 'write' ? 'write.tool' : 'wait.for', message: AGENT_RUN_IN_WORKSPACE }));
}
