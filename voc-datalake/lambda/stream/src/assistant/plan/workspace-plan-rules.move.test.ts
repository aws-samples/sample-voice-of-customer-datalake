/**
 * The route split, slice D: after the move into default a plan's refusals in a workspace that still shares say the
 * server's moved sentence, and an agent step's reason never sends the user "outside workspaces", where a run answers
 * the move's 409 (workspace-plan-rules.ts `AGENT_IN_SHARED_WORKSPACE_MOVED`). A file of its own, so the rules' first
 * suite and its registered tests stay as they are.
 */
import { describe, expect, it } from 'vitest';
import { SHARED_UNTIL_SWITCHED_MOVED } from '../session/workspace-sharing.js';
import { PLAN_FIXTURES } from './plan-fixtures.js';
import type { VocPlan } from './schema.js';
import { validatePlan } from './validate.js';
import {
  AGENT_IN_SHARED_WORKSPACE_MOVED, sharedRefusal, workspacePlanErrors, workspaceWriteRefusal,
} from './workspace-plan-rules.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';

function fixturePlan(name: string): VocPlan {
  const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === name);
  const result = fixture === undefined ? undefined : validatePlan(fixture.plan, fixture.ctx);
  if (result?.ok !== true) throw new TypeError(`${name} does not validate`);
  return result.plan;
}

describe('a plan refused after the move into default', () => {
  it("says the workspace's moved sentence, and an agent step's reason without a way outside", () => {
    const agent = fixturePlan('valid-agent-route-after-imports');
    const project = {
      id: 's99', pack: 'core', kind: 'write', title: 'Create the project',
      write: { tool: 'create_project', args: { name: 'X' } },
    } as const;
    const plan: VocPlan = { ...agent, steps: [project, ...agent.steps] };
    const moved = {
      claims: { sub: 'admin-sub', 'voc:workspace': WS }, workspaceSharesDeployment: true,
      workspaceSharedSentence: SHARED_UNTIL_SWITCHED_MOVED,
    };
    expect(workspacePlanErrors(plan, moved).map((error) => [error.step, error.message])).toStrictEqual([
      ['s99', sharedRefusal(SHARED_UNTIL_SWITCHED_MOVED)], ['s11', AGENT_IN_SHARED_WORKSPACE_MOVED],
      ['s12', AGENT_IN_SHARED_WORKSPACE_MOVED]]);
    expect(AGENT_IN_SHARED_WORKSPACE_MOVED).not.toContain('outside');
    expect(workspaceWriteRefusal('create_project', moved)).toBe(sharedRefusal(SHARED_UNTIL_SWITCHED_MOVED));
  });
});
