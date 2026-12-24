import { describe, expect, it } from 'vitest';
import { canonicalWriteFingerprint } from '../assistant/plan/fingerprint.js';
import { WORKSPACE_NOT_FOUND } from '../assistant/session/workspace-member.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { validArgs } from '../assistant/tools/client/new-tools-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import {
  SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_MOVED, SLUG_READ_ATTRIBUTES, createWorkspaceSharing, sharedRefused,
} from '../assistant/session/workspace-sharing.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const ADMIN = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'admins,users', 'voc:acting_subject': 'sub-1', 'voc:principal': `plan:${PLAN}` };
const ANSWERS: Record<string, unknown> = {
  'POST /agents': { agent: { agent_id: 'ag_1' } },
  'POST /workflows': { workflow: { workflow_id: 'wf_1', revision: 1 } },
  'POST /workflows/wf_default/duplicate': { workflow: { workflow_id: 'wf_2', revision: 1 } },
};

/** voc-workspaces as the sharing read sees it: every workspace's `META` with `slug`; the workspaces read recorded. */
function workspacesTable(slug: string, asked: string[]) {
  return {
    send: (command: { input: { Key?: Record<string, unknown> } }) => {
      asked.push(String(command.input.Key?.pk).replace(/^WS#/, ''));
      return Promise.resolve({ Item: { slug } });
    },
  };
}

/** A step's deps: every call recorded; `slug` the workspace's (undefined: no sharing reader), read by the real
 *  sharing read before or after the flip (`resolved`); `member` the membership's answer. */
function world(options: { slug?: string; member?: boolean; resolved?: boolean; noTable?: boolean } = {}) {
  const calls: ApiCall[] = [];
  const asked: string[] = [];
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
    ...(options.slug === undefined ? {} : {
      sharing: createWorkspaceSharing(workspacesTable(options.slug, asked), 'voc-workspaces', options.resolved ?? false),
    }),
  };
  return { deps, calls, asked };
}

const step = (tool: string, pack = 'agents', args: Record<string, unknown> = validArgs(tool)) => ({
  plan_id: PLAN, resolved: {}, think_outputs: {},
  step: { id: 's1', pack, kind: 'write', title: 'Create it', write: { tool, args } },
});
const inWorkspace = (tool: string) => ({ ...step(tool), claims: { ...ADMIN, 'voc:workspace': WS } });
const outside = (tool: string) => ({ ...step(tool), claims: ADMIN });

type Create = 'create_agent' | 'create_workflow' | 'duplicate_workflow';

/** What a create step did, run from a workspace of `slug` (or outside any), before the flip or after it (`resolved`):
 *  its result, the routes it sent, the workspaces whose sharing it read. */
async function created(tool: Create, slug: string, where: 'workspace' | 'outside', resolved = false) {
  const w = world({ slug, resolved });
  const result = await runPlanStep(where === 'workspace' ? inWorkspace(tool) : outside(tool), w.deps);
  return { result, routes: w.calls.map((call) => `${call.method} ${call.path}`), asked: w.asked };
}

const REFUSED = { result: { status: 'failed', error: SHARED_UNTIL_SWITCHED, final: true, model_calls: 0 }, routes: [], asked: [WS] };
const done = (tool: Create) => ({ status: 'done', fingerprint: canonicalWriteFingerprint(tool, validArgs(tool)) });

describe("a plan's automation create from a workspace that still shares the deployment's data", () => {
  it('create_agent from a workspace other than default before the flip: refused, final, nothing sent', async () => {
    expect(await created('create_agent', 'acme', 'workspace')).toStrictEqual(REFUSED);
  });

  it('create_workflow from a workspace other than default before the flip: refused, final, nothing sent', async () => {
    expect(await created('create_workflow', 'acme', 'workspace')).toStrictEqual(REFUSED);
  });

  it('create_agent in the default workspace goes on', async () => {
    expect(await created('create_agent', 'default', 'workspace'))
      .toMatchObject({ result: done('create_agent'), routes: ['POST /agents'], asked: [WS] });
  });

  it('create_workflow in the default workspace goes on', async () => {
    expect(await created('create_workflow', 'default', 'workspace'))
      .toMatchObject({ result: done('create_workflow'), routes: ['POST /workflows'], asked: [WS] });
  });

  it('create_agent outside any workspace goes on, with no workspace read', async () => {
    expect(await created('create_agent', 'acme', 'outside'))
      .toMatchObject({ result: done('create_agent'), routes: ['POST /agents'], asked: [] });
  });

  it('create_workflow outside any workspace goes on, with no workspace read', async () => {
    expect(await created('create_workflow', 'acme', 'outside'))
      .toMatchObject({ result: done('create_workflow'), routes: ['POST /workflows'], asked: [] });
  });

  it('duplicate_workflow from a workspace other than default before the flip: refused, final, nothing sent', async () => {
    expect(await created('duplicate_workflow', 'acme', 'workspace')).toStrictEqual(REFUSED);
  });

  it('duplicate_workflow in the default workspace goes on', async () => {
    expect(await created('duplicate_workflow', 'default', 'workspace'))
      .toMatchObject({ result: done('duplicate_workflow'), routes: ['POST /workflows/wf_default/duplicate'], asked: [WS] });
  });

  it('after the flip (the workspace no longer shares) the create goes on', async () => {
    // The real rule over the same workspace refused above, read after the flip: no workspace shares.
    expect(await created('create_agent', 'acme', 'workspace', true))
      .toMatchObject({ result: done('create_agent'), routes: ['POST /agents'], asked: [WS] });
  });

  it('a workspace the approver may not enter is refused as not found, nothing read of it or sent', async () => {
    const w = world({ slug: 'default', member: false });
    expect(await runPlanStep(inWorkspace('create_agent'), w.deps))
      .toStrictEqual({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true, model_calls: 0 });
    expect([w.calls, w.asked]).toStrictEqual([[], []]);
  });

  it('a named workspace with no table to tell is refused (fail closed)', async () => {
    // As handler.ts builds it without WORKSPACES_TABLE: neither the membership nor the sharing read.
    const w = world({ noTable: true });
    expect(await runPlanStep(inWorkspace('create_workflow'), w.deps))
      .toStrictEqual({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true, model_calls: 0 });
    expect(w.calls).toStrictEqual([]);
  });

  it('a membership with no sharing read is refused too (a defensive branch: production builds both or neither)', async () => {
    const w = world();
    expect(await runPlanStep(inWorkspace('create_workflow'), w.deps)).toMatchObject({ status: 'failed', error: SHARED_UNTIL_SWITCHED, final: true });
    expect(w.calls).toStrictEqual([]);
  });

  it('a failed sharing read is a failure the retry may pass, nothing sent', async () => {
    const w = world();
    const deps: PlanStepDeps = { ...w.deps, sharing: {
      refusalIn: () => Promise.reject(new Error('throttled')),
    } };
    const result = await runPlanStep(inWorkspace('create_agent'), deps);
    expect(result.status).toBe('failed');
    expect(result).not.toHaveProperty('final');
    expect(w.calls).toStrictEqual([]);
  });

  it("after the move into default, refused with the server's moved sentence, pointing to default", async () => {
    const w = world();
    const moved = () => Promise.resolve({ moved: true, marked: 'ws_default' });
    const deps: PlanStepDeps = { ...w.deps, sharing: createWorkspaceSharing(workspacesTable('acme', []), 'voc-workspaces', false, moved) };
    expect(await runPlanStep(inWorkspace('create_agent'), deps))
      .toStrictEqual({ status: 'failed', error: SHARED_UNTIL_SWITCHED_MOVED, final: true, model_calls: 0 });
    expect(w.calls).toStrictEqual([]);
  });

  it('every other write from such a workspace goes on as before, with no sharing read', async () => {
    const w = world({ slug: 'acme' });
    const deps: PlanStepDeps = { ...w.deps, invoke: (call) => { w.calls.push(call); return Promise.resolve({ success: true, project: { project_id: 'proj_9' } }); } };
    const project = { ...step('create_project', 'core', { name: 'Ancillaries' }), claims: { ...ADMIN, 'voc:workspace': WS } };
    const result = await runPlanStep(project, deps);
    expect(result).toMatchObject({ status: 'done' });
    expect(w.asked).toStrictEqual([]);
  });
});

describe('the sharing read', () => {
  it.each([['acme', true], ['default', false], [undefined, true], ['', true]] as const)(
    "a workspace whose slug is %j shares the deployment's data: %s (before the flip)", (slug, shares) => {
      expect(sharedRefused(slug, undefined, undefined, false, false)).toBe(shares);
    });

  it.each(['acme', 'default', undefined])('after the flip no workspace shares (slug %j)', (slug) => {
    expect(sharedRefused(slug, undefined, undefined, true, false)).toBe(false);
    // (3h-S12a-1: the projects' switch on, default shares the other stores too; their split still ends it)
    expect(sharedRefused(slug, undefined, undefined, false, true)).toBe(true);
    expect(sharedRefused(slug, undefined, undefined, true, true)).toBe(false);
  });

  it("reads the META's slug alone, strongly consistent", async () => {
    const sent: unknown[] = [];
    const client = { send: (command: { input: unknown }) => { sent.push(command.input); return Promise.resolve({ Item: { pk: `WS#${WS}`, sk: 'META', slug: 'default' } }); } };
    expect(await createWorkspaceSharing(client, 'voc-workspaces').refusalIn(WS)).toBeUndefined();
    expect(sent).toStrictEqual([{
      TableName: 'voc-workspaces', Key: { pk: `WS#${WS}`, sk: 'META' }, ConsistentRead: true,
      ProjectionExpression: '#a0, #a1, #a2', ExpressionAttributeNames: { '#a0': 'pk', '#a1': 'sk', '#a2': 'slug' },
    }]);
    expect(SLUG_READ_ATTRIBUTES).toStrictEqual(['pk', 'sk', 'slug']);
  });

  it('a missing META shares (refused: fail closed)', async () => {
    const client = { send: () => Promise.resolve({}) };
    expect(await createWorkspaceSharing(client, 'voc-workspaces').refusalIn(WS)).toBe(SHARED_UNTIL_SWITCHED);
  });
});
