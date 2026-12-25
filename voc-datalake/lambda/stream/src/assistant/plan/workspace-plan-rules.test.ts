/**
 * What a workspace refuses in a plan before its card. Since 8.00.00 nothing is refused for sharing the deployment's
 * data (the shared stores are split per workspace): a plan's project, automation or flow create made in a workspace
 * goes to its card, even for a context that still carries the old sharing flag, and so does an agent step (a run, an
 * enable, a cancel), which acts in the run's own workspace.
 */
import { describe, expect, it } from 'vitest';
import { clientToolLookup, fakeContext } from '../tools/test-fixtures.js';
import { validFixture } from './plan-rule-fixtures.js';
import type { VocPlan } from './schema.js';
import { workspacePlanErrors } from './workspace-plan-rules.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
/** A run in the workspace, flagged as sharing the way a run before 8.00.00 was: the flag is read by nothing. */
const inWorkspace = { claims: { sub: 'admin-sub', 'voc:workspace': WS }, workspaceSharesDeployment: true };
const outside = { claims: { sub: 'admin-sub' } };
const onePlan = validFixture('valid-one-plan-three-imports');

const write = (id: string, tool: string, args: Record<string, unknown>) =>
  ({ id, pack: 'core', kind: 'write', title: tool, write: { tool, args } }) as const;

describe('a plan in a workspace', () => {
  it('with a project create is never refused for sharing, in a workspace or outside one', () => {
    expect([workspacePlanErrors(onePlan.plan, inWorkspace), workspacePlanErrors(onePlan.plan, outside)])
      .toStrictEqual([[], []]);
  });

  it('with automation and flow creates is never refused for sharing', () => {
    const plan: VocPlan = { schema: 'voc-plan/1', goal: 'g', steps: [
      write('s1', 'create_agent', {}), write('s2', 'create_workflow', {}), write('s3', 'duplicate_workflow', {}),
      write('s4', 'create_project', { name: 'X' })] };
    expect(workspacePlanErrors(plan, inWorkspace)).toStrictEqual([]);
  });

  it('with agent steps (a run, an enable, a cancel) is never refused either: they act in the run\'s own workspace', () => {
    const agent = validFixture('valid-agent-route-after-imports').plan;
    const plan: VocPlan = { ...agent, steps: [write('s99', 'create_project', { name: 'X' }), ...agent.steps,
      write('s20', 'enable_agent', { agent_id: 'ag_1' }), write('s21', 'cancel_agent_run', { agent_id: 'ag_1', run_id: 'ar_1' })] };
    expect([workspacePlanErrors(plan, inWorkspace), workspacePlanErrors(plan, outside)]).toStrictEqual([[], []]);
  });

  it('comes back from propose_plan as the plan to approve', () => {
    const proposed = clientToolLookup()('propose_plan').validate(onePlan.raw,
      fakeContext('home', {}, { isAdmin: true, ...inWorkspace }));
    expect(proposed.ok).toBe(true);
  });
});
