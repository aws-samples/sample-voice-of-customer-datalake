/**
 * A plan proposed in a workspace never runs an agent: no agent run starts in a workspace until the flip
 * (docs/autonomous-agents.md). The agents API refuses its `run_agent` (409 `runs_not_in_workspace`) and the conductor
 * its `agent_run` wait (agents/plan_waits.py `AGENT_RUN_NOT_IN_WORKSPACE`), so such a plan could only fail after its
 * approval. propose_plan refuses those steps before any card is shown, and the assistant proposes the plan without the
 * agent (tools/guidance.ts, the one-plan route). Stream-only: the workspace is the request's (`voc:workspace`), not part
 * of the plan, so the shared validators cannot see it; a plan created another way still fails at run time.
 */
import type { PlanStep, VocPlan } from './schema.js';

export const AGENT_RUN_IN_WORKSPACE = 'no agent run starts in a workspace yet: propose the plan without the agent '
  + '(the imports, a choosing step, then the project and its jobs)';

function isAgentStep(step: PlanStep): boolean {
  return (step.kind === 'write' && step.write.tool === 'run_agent') || (step.kind === 'wait' && step.wait.for === 'agent_run');
}

/** The errors for a plan's agent steps when it is proposed in `workspace` (none outside a workspace). */
export function workspaceAgentErrors(plan: VocPlan, workspace: string | undefined): { step: string; field: string; message: string }[] {
  if (workspace === undefined || workspace.trim() === '') return [];
  return plan.steps.filter(isAgentStep)
    .map((step) => ({ step: step.id, field: step.kind === 'write' ? 'write.tool' : 'wait.for', message: AGENT_RUN_IN_WORKSPACE }));
}
