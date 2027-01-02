/**
 * The cross-step rule of an `agent_run` wait (validatePlan runs it after the placeholder rules; mirrored by
 * `lambda/shared/plan_schema.py` `_agent_run_wait_errors`).
 *
 * A plan waits only for an agent run it started itself: the wait's `run_id` is `{{sN.run_id}}` of a `run_agent`
 * step it runs after, and its `agent_id` is exactly that step's `agent_id` (the same literal, or the same
 * reference). A literal run id, or a run id from another tool's output, could be any run the approver never saw
 * started; another agent's id would poll a row that never exists.
 */
import { REFERENCE_RE, type PlanStep } from './schema.js';

interface WaitRuleError {
  step: string;
  field: string;
  message: string;
}

const RUN_ID_MESSAGE = 'an agent_run wait must wait for the run_id of a run_agent step this one runs after';

/** The run_agent step `{{sN.run_id}}` names, when `runId` is that reference and `sN` is one `stepId` runs after. */
function runStepOf(runId: string, stepId: string, byId: ReadonlyMap<string, PlanStep>,
  ancestors: ReadonlyMap<string, ReadonlySet<string>>): Extract<PlanStep, { kind: 'write' }> | undefined {
  const match = REFERENCE_RE.exec(runId);
  const target = match?.[1] === undefined || match[2] !== 'run_id' ? undefined : byId.get(match[1]);
  if (target === undefined || ancestors.get(stepId)?.has(target.id) !== true) return undefined;
  return target.kind === 'write' && target.write.tool === 'run_agent' ? target : undefined;
}

/** The errors of `step` when it is an `agent_run` wait that breaks the rule (none for any other step). */
export function agentRunWaitErrors(step: PlanStep, byId: ReadonlyMap<string, PlanStep>,
  ancestors: ReadonlyMap<string, ReadonlySet<string>>): WaitRuleError[] {
  if (step.kind !== 'wait' || step.wait.for !== 'agent_run') return [];
  const run = runStepOf(step.wait.run_id, step.id, byId, ancestors);
  if (run === undefined) return [{ step: step.id, field: 'wait.run_id', message: RUN_ID_MESSAGE }];
  const agent = run.write.args.agent_id;
  if (step.wait.agent_id === agent) return [];
  const named = typeof agent === 'string' ? agent : '';
  return [{ step: step.id, field: 'wait.agent_id', message: `an agent_run wait must name the agent step ${run.id} runs (${named})` }];
}
