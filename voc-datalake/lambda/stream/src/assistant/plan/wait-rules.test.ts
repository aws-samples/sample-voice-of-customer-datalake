/**
 * The cross-step rule of an `agent_run` wait (wait-rules.ts, mirrored by shared/plan_schema.py and its
 * test_plan_wait_rules.py): it waits for the run a `run_agent` step it runs after started, of that step's agent.
 */
import { describe, expect, it } from 'vitest';
import { PLAN_FIXTURES } from './plan-fixtures.js';
import { validatePlan } from './validate.js';

type Step = { id: string; after?: string[]; write?: { tool: string; args: Record<string, unknown> }; wait?: Record<string, unknown> };
type Plan = { steps: Step[] };

const ALL = { isAdmin: true, packsAllowed: ['core', 'insights', 'project', 'forms', 'prioritization', 'scrapers', 'settings', 'memory', 'agents', 'company'] } as const;

function fixture(name: string): Plan {
  return structuredClone(PLAN_FIXTURES.find((candidate) => candidate.name === name)?.plan) as Plan;
}

function errorsOf(plan: unknown): { step?: string; field?: string; message: string }[] {
  const result = validatePlan(plan, ALL);
  return result.ok ? [] : result.errors;
}

/** The valid fixture with the agent created by the plan (s0) and named by reference in the run and the wait. */
function withCreatedAgent(waitAgent: string): Plan {
  const plan = fixture('valid-agent-run-wait');
  const create: Step = { id: 's0', write: { tool: 'create_agent', args: { name: 'Triage', scope: 'project' } } };
  const [run, wait] = plan.steps;
  return {
    ...plan,
    steps: [
      { ...create, pack: 'agents', kind: 'write', title: 'Create the triage agent', produces: ['agent_id'] } as Step,
      { ...run, after: ['s0'], write: { tool: 'run_agent', args: { agent_id: '{{s0.agent_id}}' } } } as Step,
      { ...wait, wait: { ...wait?.wait, agent_id: waitAgent } } as Step,
    ],
  };
}

describe('agent_run waits', () => {
  it('accepts a wait on the run its run_agent step started', () => {
    const result = validatePlan(fixture('valid-agent-run-wait'), ALL);
    expect(result.ok ? result.plan.steps[1] : undefined).toMatchObject({
      kind: 'wait', wait: { for: 'agent_run', agent_id: 'ag_triage', run_id: '{{s1.run_id}}', timeout_minutes: 30 },
    });
  });

  it('refuses a wait naming another agent than its run step runs', () => {
    expect(errorsOf(fixture('invalid-agent-run-wait-other-agent'))).toStrictEqual([
      { step: 's2', field: 'wait.agent_id', message: 'an agent_run wait must name the agent step s1 runs (ag_triage)' },
    ]);
  });

  it('refuses a run id that is not a run_agent step’s output, literal or another tool’s', () => {
    const expected = [{ step: 's2', field: 'wait.run_id', message: 'an agent_run wait must wait for the run_id of a run_agent step this one runs after' }];
    expect(errorsOf(fixture('invalid-agent-run-wait-literal-run'))).toStrictEqual(expected);
    expect(errorsOf(fixture('invalid-agent-run-wait-not-a-run'))).toStrictEqual(expected);
  });

  it('reports a run step naming no agent as the Python mirror does', () => {
    const plan = fixture('valid-agent-run-wait');
    const [run, wait] = plan.steps;
    const noAgent = { ...plan, steps: [{ ...run, write: { tool: 'run_agent', args: {} } }, wait] };
    expect(errorsOf(noAgent)).toStrictEqual([
      { step: 's2', field: 'wait.agent_id', message: 'an agent_run wait must name the agent step s1 runs ()' },
    ]);
  });

  it('names an agent the plan creates by the same reference the run step uses', () => {
    expect(errorsOf(withCreatedAgent('{{s0.agent_id}}'))).toStrictEqual([]);
    expect(errorsOf(withCreatedAgent('ag_triage')).map((error) => error.field)).toStrictEqual(['wait.agent_id']);
  });
});
