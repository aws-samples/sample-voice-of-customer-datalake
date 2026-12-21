/**
 * A plan's think step whose workspace is deleted while it runs (7.615.00): the workspace's status is read again,
 * fresh, before each tool round, and a workspace no longer `active` ends the step (a final failure, the one 404's
 * words) before that round reads anything. A failed read fails the step with its own error, which a retry may get
 * past (not final). A step that calls no tool reads nothing, and asks nothing (run-step.test.ts).
 */
import type { ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { describe, expect, it } from 'vitest';
import { WORKSPACE_NOT_FOUND } from '../assistant/session/workspace-member.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const CLAIMS = {
  sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users', 'voc:acting_subject': 'sub-1',
  'voc:principal': `plan:${PLAN}`, 'voc:workspace': WS,
};
const THINK = {
  id: 's4', pack: 'insights', kind: 'think', title: 'Problems', think: { brief: 'Summarise the main problems.' },
  produces: ['summary'],
};
const ACCESS = { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] };

const answer = (content: NonNullable<NonNullable<ConverseCommandOutput['output']>['message']>['content'],
  stopReason: ConverseCommandOutput['stopReason']): ConverseCommandOutput => ({
  output: { message: { role: 'assistant', content } }, stopReason, $metadata: {}, metrics: undefined, usage: undefined,
});
const SEARCH = (id: string) => answer(
  [{ toolUse: { toolUseId: id, name: 'search_feedback', input: { query: 'late' } } }], 'tool_use');

/** A step of two search rounds whose workspace reads `active` for `liveReads` status reads, then not (or fails). */
async function stepDeletedAfter(liveReads: number, failing = false) {
  const counts = { searched: 0, statusReads: 0, modelCalls: 0 };
  const isActive = () => {
    counts.statusReads += 1;
    if (failing) return Promise.reject(new Error('throttled'));
    return Promise.resolve(counts.statusReads <= liveReads);
  };
  const tools = fakeDeps({ 'GET /feedback/access': ACCESS }, {
    searchFeedback: () => { counts.searched += 1; return Promise.resolve({ items: [], formatted: 'none' }); },
  });
  const queue = [SEARCH('t1'), SEARCH('t2'), answer([{ text: 'Late flights.' }], 'end_turn')];
  const deps: PlanStepDeps = {
    invoke: () => Promise.reject(new Error('no domain call in this test')),
    catalogue: buildCatalogue(tools),
    converse: () => {
      counts.modelCalls += 1;
      return Promise.resolve(queue.shift() ?? answer([{ text: 'done' }], 'end_turn'));
    },
    resolveModel: () => Promise.resolve('global.anthropic.claude-sonnet-5-5'),
    checkVerdicts: () => Promise.resolve(undefined),
    lookupStoreApp: () => Promise.resolve({ status: 'found', app: { name: '', developer: '' } }),
    // The step's read scope asks isMember once, when its first read tool asks; the rounds ask isActive.
    membership: {
      isMember: (ws) => Promise.resolve(ws === WS), isActive: (ws) => ws === WS ? isActive() : Promise.resolve(false),
    },
  };
  const event = { plan_id: PLAN, step: THINK, resolved: {}, think_outputs: {}, claims: CLAIMS };
  const result = await runPlanStep(event, deps);
  return { result, ...counts };
}

describe('a think step whose workspace is deleted while it runs', () => {
  it('fails, finally, before its next tool round reads anything', async () => {
    // Read 1, before round 1: active; read 2, before round 2: deleting.
    const { result, searched, statusReads } = await stepDeletedAfter(1);
    expect([searched, statusReads]).toStrictEqual([1, 2]);
    expect(result).toMatchObject({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true });
  });

  it('reads nothing when the workspace is deleted before its first round', async () => {
    const { result, searched, modelCalls } = await stepDeletedAfter(0);
    expect([searched, modelCalls]).toStrictEqual([0, 1]);
    expect(result).toMatchObject({ status: 'failed', error: WORKSPACE_NOT_FOUND, final: true });
  });

  it('runs every round while the workspace stays active, one status read each', async () => {
    const { result, searched, statusReads } = await stepDeletedAfter(99);
    expect([searched, statusReads]).toStrictEqual([2, 2]);
    expect(result).toMatchObject({ status: 'done', outputs: { summary: 'Late flights.' } });
  });

  it('reads nothing when the status read fails, and fails as a retry may get past', async () => {
    const { result, searched, modelCalls, statusReads } = await stepDeletedAfter(99, true);
    expect([searched, modelCalls, statusReads]).toStrictEqual([0, 1, 1]);
    // Retryable (no `final`), and neither the 404's words nor the read's own error text.
    expect([result.status, 'final' in result, JSON.stringify(result).includes('throttled'),
      JSON.stringify(result).includes(WORKSPACE_NOT_FOUND)]).toStrictEqual(['failed', false, false, false]);
  });
});
