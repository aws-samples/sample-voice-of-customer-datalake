/**
 * The agents API answers every listing as `items` (lambda/api/agents_handler.py: list_agents `{items, count}`,
 * list_runs `{items, next_cursor}`, list_events `{items, next_after}`). The chat's agent reads read that shape: live
 * (7.272.00's check), list_agents read `agents`, which the API never sends, and answered `{"count":0}` while the
 * deployment had 4 agents, so no request could name one.
 */
import { describe, expect, it } from 'vitest';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const AGENT = { agent_id: 'ag_bug', name: 'Bug fixer', enabled: true, scope: { all: true }, workflow_id: 'wf_bug' };

describe('the chat\'s agent reads, over the agents API\'s own answers', () => {
  it('list_agents counts and lists the agents the API answers as items', async () => {
    const deps = fakeDeps({ 'GET /agents': { items: [AGENT], count: 1 } });
    const result = JSON.parse((await serverTool(deps, 'list_agents').execute({}, fakeContext('agents'))).content) as unknown;
    expect(result).toMatchObject({ count: 1, agents: [{ agent_id: 'ag_bug', name: 'Bug fixer' }] });
  });

  it('list_agent_runs and get_agent_run read the runs and the events the API answers as items', async () => {
    const deps = fakeDeps({
      'GET /agents/ag_bug/runs': { items: [{ run_id: 'ar_1', status: 'completed' }], next_cursor: null },
      'GET /agents/ag_bug/runs/ar_1': { run: { run_id: 'ar_1', status: 'completed' } },
      'GET /agents/ag_bug/runs/ar_1/events': { items: [{ seq: 1, kind: 'node_started', node_id: 'n_agg' }], next_after: 1 },
    });
    const ctx = fakeContext('agent', { agentId: 'ag_bug' });
    const runs = JSON.parse((await serverTool(deps, 'list_agent_runs').execute({}, ctx)).content) as unknown;
    const run = JSON.parse((await serverTool(deps, 'get_agent_run').execute({ run_id: 'ar_1', include_events: true }, ctx)).content) as unknown;
    expect(runs).toMatchObject({ runs: [{ run_id: 'ar_1' }] });
    expect(run).toMatchObject({ events: [{ seq: 1, kind: 'node_started' }] });
  });

  it("get_agent_run shows a run's decision state and the AI judge's (8.00.00)", async () => {
    const judge = { by: 'ai_judge', status: 'recommended', decision: 'accept', rationale: 'Minor objections only.' };
    const deps = fakeDeps({
      'GET /agents/ag_bug/runs/ar_1': { run: {
        run_id: 'ar_1', status: 'needs_human', actions: ['accept', 'stop'], judge, judge_decisions: 1,
        needs_human: { reason: 'no_fail_path', node_id: 'final', node_title: 'Final review', judge },
        decision: null,
      } },
      'GET /agents/ag_bug/runs/ar_1/events': { items: [{ seq: 4, kind: 'decision', summary: 'The AI judge recommends', judge }] },
    });
    const ctx = fakeContext('agent', { agentId: 'ag_bug' });
    const run = JSON.parse((await serverTool(deps, 'get_agent_run').execute({ run_id: 'ar_1', include_events: true }, ctx)).content) as unknown;
    expect(run).toMatchObject({
      run: { needs_human: { reason: 'no_fail_path', judge }, judge, judge_decisions: 1, actions: ['accept', 'stop'] },
      events: [{ seq: 4, kind: 'decision', judge }],
    });
  });
});
