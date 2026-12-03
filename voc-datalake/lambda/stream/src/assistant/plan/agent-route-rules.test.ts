/**
 * The one-plan route to an agent (the shared fixture valid-agent-route-after-imports.json: the imports, then run_agent
 * and an agent_run wait) is a plan propose_plan takes outside a workspace and refuses in one, step by step, before
 * any card is shown: no agent run starts in a workspace yet, so it would only fail after its approval.
 */
import { describe, expect, it } from 'vitest';
import { clientToolLookup, fakeContext } from '../tools/test-fixtures.js';
import { AGENT_RUN_IN_WORKSPACE, workspaceAgentErrors } from './agent-route-rules.js';
import { PLAN_FIXTURES } from './plan-fixtures.js';
import { validatePlan } from './validate.js';
import type { VocPlan } from './schema.js';

const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === 'valid-agent-route-after-imports');
const WORKSPACE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';

function parsed(): VocPlan {
  const result = fixture === undefined ? undefined : validatePlan(fixture.plan, fixture.ctx);
  if (result?.ok !== true) throw new TypeError('the agent-route fixture does not validate');
  return result.plan;
}

function proposed(workspace?: string) {
  const claims = { sub: 'admin-sub', 'cognito:groups': 'admins', ...(workspace === undefined ? {} : { 'voc:workspace': workspace }) };
  return clientToolLookup()('propose_plan').validate(fixture?.plan, fakeContext('home', {}, { isAdmin: true, claims }));
}

describe('a plan that runs an agent, proposed in a workspace', () => {
  it('is refused at its run_agent step and its agent_run wait, naming the plan to propose instead', () => {
    expect(workspaceAgentErrors(parsed(), WORKSPACE)).toStrictEqual([
      { step: 's11', field: 'write.tool', message: AGENT_RUN_IN_WORKSPACE },
      { step: 's12', field: 'wait.for', message: AGENT_RUN_IN_WORKSPACE },
    ]);
    expect(AGENT_RUN_IN_WORKSPACE).toContain('propose the plan without the agent');
  });

  it('is taken outside a workspace (no header, or a blank one)', () => {
    expect([workspaceAgentErrors(parsed(), undefined), workspaceAgentErrors(parsed(), '  ')]).toStrictEqual([[], []]);
  });

  it('comes back from propose_plan as errors in a workspace, and as the plan to approve outside one', () => {
    const inside = proposed(WORKSPACE);
    expect(inside.ok ? '' : inside.error).toContain(AGENT_RUN_IN_WORKSPACE);
    expect(proposed().ok).toBe(true);
  });
});
