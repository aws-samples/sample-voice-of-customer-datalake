/**
 * A plan's agent steps in a workspace (8.00.00, every feature per workspace): a plan proposed in a workspace runs its
 * agents there. The agents API runs, enables and cancels a general agent in the workspace a request names
 * (lambda/api/agents_handler.py), and the conductor waits on a run of the plan's own workspace
 * (lambda/agents/plan_waits.py), so propose_plan refuses none of these steps, in any workspace or outside one
 * (docs/autonomous-agents.md, docs/assistant-plan-mode.md). The engineering family keeps its own scope
 * (agent-runs-scope.ts `runsWorkspace`, used by the transport only).
 */
import type { VocPlan } from './schema.js';

/** The sentence a plan's agent step was refused with before 8.00.00 (no agent run started in a workspace). Nothing
 *  produces it any more; the evals still read it to tell an old refusal from a draft the validator refused. */
export const AGENT_RUN_IN_WORKSPACE = 'no agent run starts in a workspace yet: propose the plan without the agent '
  + '(the imports, a choosing step, then the project and its jobs)';

/** The agent writes of a plan (a run, an agent's enable, a run's cancel): since 8.00.00 each acts in the plan's own
 *  workspace, as its `agent_run` wait does. */
export const AGENT_WORKSPACE_WRITES: readonly string[] = ['run_agent', 'enable_agent', 'cancel_agent_run'];

/** The errors for a plan's agent steps when it is proposed in `_workspace`: none, in every workspace and outside one
 *  (8.00.00: the steps act in the plan's own workspace). Kept as the agent rule workspace-plan-rules.ts applies. */
export function workspaceAgentErrors(_plan: VocPlan, _workspace: string | undefined):
{ step: string; field: string; message: string }[] {
  return [];
}
