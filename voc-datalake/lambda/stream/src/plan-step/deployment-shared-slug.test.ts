/**
 * The plan refusal's missing-slug rule through the real step path (7.258.00's review): a workspace whose `META` has
 * no slug is refused as one that shares, never read as default. In a file of its own so the accepted cases of
 * deployment-shared.test.ts keep their digests.
 */
import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { validArgs } from '../assistant/tools/client/new-tools-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import { SHARED_UNTIL_SWITCHED, createWorkspaceSharing } from '../assistant/session/workspace-sharing.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const CLAIMS = {
  sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'admins,users', 'voc:acting_subject': 'sub-1',
  'voc:principal': `plan:${PLAN}`, 'voc:workspace': WS,
};

describe("a plan's automation create from a workspace whose META has no slug", () => {
  it('a workspace whose META has no slug is refused as one that shares (never read as default), nothing sent', async () => {
    const calls: ApiCall[] = [];
    const noSlug = { send: () => Promise.resolve({ Item: { pk: `WS#${WS}`, sk: 'META' } }) };
    // The tool fixture's own stubs (no model call is made: an unstubbed one rejects).
    const tools = fakeDeps();
    const deps: PlanStepDeps = {
      invoke: (call) => { calls.push(call); return Promise.resolve({ agent: { agent_id: 'ag_1' } }); },
      catalogue: buildCatalogue(tools),
      converse: (command) => tools.converse(command),
      resolveModel: () => Promise.resolve('model-under-test'),
      checkVerdicts: () => Promise.resolve(undefined),
      lookupStoreApp: (platform, id) => tools.lookupStoreApp(platform, id),
      membership: { isMember: () => Promise.resolve(true), isActive: () => Promise.resolve(true) },
      sharing: createWorkspaceSharing(noSlug, 'voc-workspaces'),
    };
    const step = { id: 's1', pack: 'agents', kind: 'write', title: 'Create it', write: { tool: 'create_agent', args: validArgs('create_agent') } };
    const result = await runPlanStep({ plan_id: PLAN, resolved: {}, think_outputs: {}, step, claims: CLAIMS }, deps);
    expect({ result, calls }).toStrictEqual({
      result: { status: 'failed', error: SHARED_UNTIL_SWITCHED, final: true, model_calls: 0 }, calls: [],
    });
  });
});
