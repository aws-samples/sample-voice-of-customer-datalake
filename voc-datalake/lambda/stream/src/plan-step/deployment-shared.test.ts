/**
 * A plan's automation create (an agent, a flow, a flow's copy) made from a workspace: since 8.00.00 the automations
 * are split per workspace, so it goes on, never refused for sharing the deployment's data, and no workspace's slug is
 * read for it. What stays is slice 1's check: a workspace the approver may not enter is refused as not found.
 */
import { describe, expect, it } from 'vitest';
import { canonicalWriteFingerprint } from '../assistant/plan/fingerprint.js';
import { WORKSPACE_NOT_FOUND } from '../assistant/session/workspace-member.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { validArgs } from '../assistant/tools/client/new-tools-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import { DEPLOYMENT_AUTOMATION_CREATES } from './deployment-shared.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const ADMIN = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'admins,users', 'voc:acting_subject': 'sub-1', 'voc:principal': `plan:${PLAN}` };
const ROUTES: Record<string, string> = {
  create_agent: 'POST /agents', create_workflow: 'POST /workflows', duplicate_workflow: 'POST /workflows/wf_default/duplicate',
};
const ANSWERS: Record<string, unknown> = {
  'POST /agents': { agent: { agent_id: 'ag_1' } },
  'POST /workflows': { workflow: { workflow_id: 'wf_1', revision: 1 } },
  'POST /workflows/wf_default/duplicate': { workflow: { workflow_id: 'wf_2', revision: 1 } },
};

/** A step's deps: every call recorded; `member` the membership's answer; `noTable` none at all (no WORKSPACES_TABLE). */
function world(options: { member?: boolean; noTable?: boolean } = {}) {
  const calls: ApiCall[] = [];
  const deps: PlanStepDeps = {
    invoke: (call) => {
      calls.push(call);
      const answer = ANSWERS[`${call.method} ${call.path}`];
      return answer === undefined ? Promise.reject(new AssistantToolError('not_found', 'Not found.')) : Promise.resolve(answer);
    },
    catalogue: buildCatalogue(fakeDeps()),
    converse: () => Promise.reject(new Error('no model call expected')),
    resolveModel: () => Promise.resolve('global.anthropic.claude-sonnet-5-5'),
    checkVerdicts: () => Promise.resolve(undefined),
    lookupStoreApp: () => Promise.resolve({ status: 'found', app: { name: '', developer: '' } }),
    ...(options.noTable === true ? {} : {
      membership: { isMember: () => Promise.resolve(options.member ?? true), isActive: () => Promise.resolve(true) },
    }),
  };
  return { deps, calls };
}

const step = (tool: string) => ({
  plan_id: PLAN, resolved: {}, think_outputs: {},
  step: { id: 's1', pack: 'agents', kind: 'write', title: 'Create it', write: { tool, args: validArgs(tool) } },
});
const inWorkspace = (tool: string) => ({ ...step(tool), claims: { ...ADMIN, 'voc:workspace': WS } });
const CREATES = [...DEPLOYMENT_AUTOMATION_CREATES];
/** The routes a step sent, in order. */
const sent = (calls: readonly ApiCall[]) => calls.map((call) => `${call.method} ${call.path}`);

describe("a plan's automation create", () => {
  it.each(CREATES)('%s from a workspace goes on, never refused for sharing', async (tool) => {
    const w = world();
    expect(await runPlanStep(inWorkspace(tool), w.deps))
      .toMatchObject({ status: 'done', fingerprint: canonicalWriteFingerprint(tool, validArgs(tool)) });
    expect(sent(w.calls)).toStrictEqual([ROUTES[tool]]);
  });

  it.each(CREATES)('%s outside any workspace goes on', async (tool) => {
    const w = world();
    expect(await runPlanStep({ ...step(tool), claims: ADMIN }, w.deps)).toMatchObject({ status: 'done' });
    expect(sent(w.calls)).toStrictEqual([ROUTES[tool]]);
  });

  it('from a workspace the approver may not enter is refused as not found, nothing sent', async () => {
    const w = world({ member: false });
    expect(await runPlanStep(inWorkspace('create_agent'), w.deps))
      .toStrictEqual({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true, model_calls: 0 });
    expect(w.calls).toStrictEqual([]);
  });

  it('from a named workspace with no table to tell is refused as not found (fail closed)', async () => {
    const w = world({ noTable: true });
    expect(await runPlanStep(inWorkspace('create_workflow'), w.deps))
      .toStrictEqual({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true, model_calls: 0 });
    expect(w.calls).toStrictEqual([]);
  });
});
