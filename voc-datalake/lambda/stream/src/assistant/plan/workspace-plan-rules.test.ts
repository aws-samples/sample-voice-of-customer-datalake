/**
 * What a workspace refuses before a card: in one that still shares the deployment's data (the run's
 * `workspaceSharesDeployment`, the server's rule), every plan step and direct write that lands in the deployment's
 * shared rows, in the server's sentence; in any workspace an agent run. Outside a workspace, or in one with its own
 * data, the same plans and writes go to their cards as before.
 */
import { describe, expect, it } from 'vitest';
import { TOOL_PACKS } from '../contract.js';
import { SHARED_UNTIL_SWITCHED } from '../session/workspace-sharing.js';
import { clientToolLookup, fakeContext } from '../tools/test-fixtures.js';
import { AGENT_RUN_IN_WORKSPACE, AGENT_WORKSPACE_WRITES } from './agent-route-rules.js';
import { PLAN_FIXTURES } from './plan-fixtures.js';
import { planWriteTools, type VocPlan } from './schema.js';
import { validatePlan } from './validate.js';
import {
  AGENT_IN_SHARED_WORKSPACE, SHARED_DIRECT_WRITES, SHARED_PLAN_WRITES, SHARED_REFUSAL, sharedPlanWrites,
  workspacePlanErrors, workspaceWriteRefusal,
} from './workspace-plan-rules.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const PLAN_WRITE_TOOLS = new Set(TOOL_PACKS.flatMap((pack) => planWriteTools(pack)));
const inWorkspace = (shares: boolean | undefined) => ({
  claims: { sub: 'admin-sub', 'voc:workspace': WS }, ...(shares === undefined ? {} : { workspaceSharesDeployment: shares }),
});
const outside = { claims: { sub: 'admin-sub' } };

function fixturePlan(name: string): { raw: unknown; plan: VocPlan } {
  const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === name);
  const result = fixture === undefined ? undefined : validatePlan(fixture.plan, fixture.ctx);
  if (result?.ok !== true) throw new TypeError(`${name} does not validate`);
  return { raw: fixture?.plan, plan: result.plan };
}

const onePlan = fixturePlan('valid-one-plan-three-imports');
const projectStep = onePlan.plan.steps.find((step) => step.kind === 'write' && step.write.tool === 'create_project')?.id;

describe('a plan in a workspace that shares the deployment\'s data', () => {
  it('is refused at its project create, in the server\'s sentence and what to tell the user', () => {
    expect(workspacePlanErrors(onePlan.plan, inWorkspace(true)))
      .toStrictEqual([{ step: projectStep, field: 'write.tool', message: SHARED_REFUSAL }]);
    expect(SHARED_REFUSAL.startsWith(SHARED_UNTIL_SWITCHED)).toBe(true);
  });

  it('names the writes that land in the deployment\'s shared rows, each plan write a plan step can make', () => {
    expect(SHARED_PLAN_WRITES).toStrictEqual(['create_project', 'create_agent', 'create_workflow', 'duplicate_workflow']);
    expect(SHARED_PLAN_WRITES.every((tool) => PLAN_WRITE_TOOLS.has(tool))).toBe(true);
    expect(SHARED_DIRECT_WRITES).toStrictEqual([...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants']);
  });

  it('goes through outside a workspace and in one with its own data', () => {
    expect([workspacePlanErrors(onePlan.plan, inWorkspace(false)), workspacePlanErrors(onePlan.plan, outside)])
      .toStrictEqual([[], []]);
  });

  it('names every refused step in step order: the shared write\'s, and the agent run\'s own reason', () => {
    const agent = fixturePlan('valid-agent-route-after-imports').plan;
    const project = { id: 's99', pack: 'core', kind: 'write', title: 'Create the project', write: { tool: 'create_project', args: { name: 'X' } } } as const;
    const plan: VocPlan = { ...agent, steps: [project, ...agent.steps] };
    expect(workspacePlanErrors(plan, inWorkspace(true)).map((error) => [error.step, error.message]))
      .toStrictEqual([['s99', SHARED_REFUSAL], ['s11', AGENT_IN_SHARED_WORKSPACE], ['s12', AGENT_IN_SHARED_WORKSPACE]]);
    expect(workspacePlanErrors(agent, inWorkspace(false)).map((error) => error.message))
      .toStrictEqual([AGENT_RUN_IN_WORKSPACE, AGENT_RUN_IN_WORKSPACE]);
    expect(AGENT_IN_SHARED_WORKSPACE).not.toContain('default workspace');
  });

  it('comes back from propose_plan as errors before its card, and as the plan to approve where the workspace has its own data', () => {
    const propose = (shares: boolean) => clientToolLookup()('propose_plan').validate(onePlan.raw,
      fakeContext('home', {}, { isAdmin: true, ...inWorkspace(shares) }));
    const refused = propose(true);
    expect(refused.ok ? '' : refused.error).toContain(SHARED_UNTIL_SWITCHED);
    expect(propose(false).ok).toBe(true);
  });
});

describe('a direct write in a workspace', () => {
  it('is refused for each shared write while the workspace shares, and for nothing else', () => {
    expect(SHARED_DIRECT_WRITES.map((tool) => workspaceWriteRefusal(tool, inWorkspace(true))))
      .toStrictEqual(SHARED_DIRECT_WRITES.map(() => SHARED_REFUSAL));
    expect([workspaceWriteRefusal('update_document', inWorkspace(true)), workspaceWriteRefusal('create_project', inWorkspace(false)),
      workspaceWriteRefusal('create_project', outside)]).toStrictEqual([undefined, undefined, undefined]);
  });

  it('leaves a direct agent write to its card in any workspace: its card calls the agents API in the deployment\'s scope', () => {
    const contexts = [inWorkspace(false), inWorkspace(true), outside, { claims: { sub: 'a', 'voc:workspace': ' ' } }];
    expect(AGENT_WORKSPACE_WRITES.map((tool) => contexts.map((ctx) => workspaceWriteRefusal(tool, ctx))))
      .toStrictEqual(AGENT_WORKSPACE_WRITES.map(() => contexts.map(() => undefined)));
  });

  it('refuses an agent\'s enable and a run\'s cancel as plan steps in a workspace, as the agents API does for the plan step', () => {
    expect(AGENT_WORKSPACE_WRITES).toStrictEqual(['run_agent', 'enable_agent', 'cancel_agent_run']);
    const enable = { id: 's1', pack: 'agents', kind: 'write', title: 'Enable', write: { tool: 'enable_agent', args: { agent_id: 'ag_1' } } } as const;
    const cancel = { id: 's2', pack: 'agents', kind: 'write', title: 'Cancel', write: { tool: 'cancel_agent_run', args: { agent_id: 'ag_1', run_id: 'ar_1' } } } as const;
    const plan: VocPlan = { schema: 'voc-plan/1', goal: 'g', steps: [enable, cancel] };
    expect([workspacePlanErrors(plan, inWorkspace(false)), workspacePlanErrors(plan, inWorkspace(true))].map((errors) => errors.map((e) => [e.step, e.message])))
      .toStrictEqual([[['s1', AGENT_RUN_IN_WORKSPACE], ['s2', AGENT_RUN_IN_WORKSPACE]], [['s1', AGENT_IN_SHARED_WORKSPACE], ['s2', AGENT_IN_SHARED_WORKSPACE]]]);
  });
});

describe('the projects\' switch (3h-S12a-1)', () => {
  it('leaves a project\'s create out of the shared writes once on, and keeps every automation create', () => {
    expect(sharedPlanWrites(false)).toContain('create_project');
    expect(sharedPlanWrites(true)).toStrictEqual(sharedPlanWrites(false).filter((tool) => tool !== 'create_project'));
    // (off, as in every deployment today and in this test run, the module's own list is the switch-off one)
    expect(SHARED_PLAN_WRITES).toStrictEqual(sharedPlanWrites(false));
  });
});
