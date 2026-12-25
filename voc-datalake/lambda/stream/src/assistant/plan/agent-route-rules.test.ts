/**
 * The one-plan route to an agent (the shared fixture valid-agent-route-after-imports.json: the imports, then run_agent
 * and an agent_run wait) is a plan propose_plan takes in a workspace as outside one (8.00.00): its agent steps run in
 * the plan's own workspace.
 */
import { describe, expect, it } from 'vitest';
import { clientToolLookup, fakeContext } from '../tools/test-fixtures.js';
import { workspaceAgentErrors } from './agent-route-rules.js';
import { runsWorkspace } from './agent-runs-scope.js';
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

describe('a plan that runs an agent', () => {
  it('keeps its run_agent step and its agent_run wait in any workspace, the engineering scope or not', () => {
    expect([workspaceAgentErrors(parsed(), WORKSPACE), workspaceAgentErrors(parsed(), 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')])
      .toStrictEqual([[], []]);
    expect(parsed().steps.filter((step) => step.id === 's11' || step.id === 's12').map((step) => step.kind))
      .toStrictEqual(['write', 'wait']);
  });

  it('is taken outside a workspace (no header, or a blank one)', () => {
    expect([workspaceAgentErrors(parsed(), undefined), workspaceAgentErrors(parsed(), '  ')]).toStrictEqual([[], []]);
  });

  it('comes back from propose_plan as the plan to approve, in a workspace and outside one', () => {
    expect([proposed(WORKSPACE).ok, proposed().ok]).toStrictEqual([true, true]);
  });
});

describe("the engineering scope's workspace", () => {
  it('is the engineering scope once it names a workspace, and none before', () => {
    expect(runsWorkspace({ ENGINEERING_WORKSPACE: WORKSPACE })).toBe(WORKSPACE);
    expect([runsWorkspace({}), runsWorkspace({ ENGINEERING_WORKSPACE: 'default' }),
      runsWorkspace({ ENGINEERING_WORKSPACE: '' }), runsWorkspace({ ENGINEERING_WORKSPACE: 'ws_nope' }),
      runsWorkspace({ ENGINEERING_WORKSPACE: ` ${WORKSPACE}` })])
      .toStrictEqual([undefined, undefined, undefined, undefined, undefined]);
  });
});
