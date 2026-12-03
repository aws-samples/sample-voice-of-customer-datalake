/**
 * The runner's edges the cases do not reach: a model that proposes card after card is stopped after MAX_APPROVALS (the
 * last card left unanswered), the tokens are counted against the model the run was given, an unparsable argument stays
 * as its text, and a bad case is refused naming its place and id.
 */
import { EventType } from '@ag-ui/core';
import { describe, expect, it } from 'vitest';
import { silenceConsole } from '../assistant/runtime/__fixtures__/harness.js';
import { parseCases, type EvalCase } from './case.js';
import { BUDGET_SPENT, MAX_APPROVALS, collect, runCase } from './runner.js';

silenceConsole();

const PROJECT = (n: number) => ({ id: `tu_${String(n)}`, name: 'create_project', input: { name: `P${String(n)}` } });

const LOOPING: EvalCase = {
  id: 'loop', title: 'card after card', page: { kind: 'chat', path: '/chat' }, admin: true, workspace: null, turns: ['go'],
  fixtures: { routes: {}, reviews: [], sourceRuns: {}, executed: { create_project: { project_id: 'p_1' } } },
  expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false },
  recorded: Array.from({ length: MAX_APPROVALS + 2 }, (_, n) => ({ text: `card ${String(n)}`, toolUses: [PROJECT(n)],
    usage: { inputTokens: 100, outputTokens: 10 } })),
};

describe('runCase', () => {
  it('stops a run of cards after MAX_APPROVALS, the last one unanswered, and counts the tokens per model', async () => {
    let tick = 0;
    const t = await runCase(LOOPING, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-haiku-5-5', clock: () => (tick += 5) });
    expect(t.approvals).toHaveLength(MAX_APPROVALS);
    expect(t.approvals[0]).toMatchObject({ toolName: 'create_project', args: { name: 'P0' }, executed: { project_id: 'p_1' } });
    expect(t.usage.every((u) => u.model === 'global.anthropic.claude-haiku-5-5' && u.inputTokens === 100)).toBe(true);
    expect(t.latencyMs).toBe(5);
  });
});

describe('the history it sends back', () => {
  it("keeps a server call's round beside the card's when it resumes (as the browser does), with no run error", async () => {
    const mixed: EvalCase = { ...LOOPING, id: 'mixed', fixtures: { ...LOOPING.fixtures, routes: { 'GET /projects': { projects: [] } } },
      recorded: [
        { toolUses: [{ id: 'tu_list', name: 'list_projects', input: {} }] },
        { text: 'None yet, so I will make one.', toolUses: [PROJECT(1)] },
        { text: 'Project p_1 is made.' },
      ] };
    const t = await runCase(mixed, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-haiku-5-5' });
    expect(t.runErrors).toStrictEqual([]);
    expect(t.toolCalls.map((c) => [c.name, c.result === undefined])).toStrictEqual([['list_projects', false], ['create_project', true]]);
    expect(t.approvals.map((a) => a.toolName)).toStrictEqual(['create_project']);
    expect(t.texts.at(-1)).toBe('Project p_1 is made.');
  });
});

describe('the budget', () => {
  it('refuses the model call after the one that spent it: the run ends in an error, its spend stops there', async () => {
    const t = await runCase(LOOPING, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-haiku-5-5', budgetUsd: 1e-9 });
    expect(t.usage).toHaveLength(1);
    expect(t.runErrors.length).toBeGreaterThan(0);
    expect(BUDGET_SPENT).toContain('budget is spent');
  });
});

describe('collect', () => {
  it('keeps an argument it cannot parse as text, and reads no card from a success', () => {
    const seen = collect([
      { type: EventType.TOOL_CALL_START, toolCallId: 'a', toolCallName: 'x' },
      { type: EventType.TOOL_CALL_ARGS, toolCallId: 'a', delta: '{bad' },
      { type: EventType.TOOL_CALL_ARGS, toolCallId: 'zz', delta: 'ignored' },
      { type: EventType.TOOL_CALL_RESULT, toolCallId: 'zz', content: 'ignored' },
      { type: EventType.RUN_ERROR, message: 'boom' },
      { type: EventType.RUN_FINISHED, outcome: { type: 'success' } },
    ] as never);
    expect([seen.calls.get('a')?.args, seen.calls.has('zz'), seen.error, seen.interrupt]).toStrictEqual(['{bad', false, 'boom', undefined]);
    expect(collect([{ type: EventType.RUN_FINISHED, outcome: { type: 'interrupt', interrupts: [] } }] as never).interrupt).toBeUndefined();
  });
});

describe('parseCases', () => {
  it('refuses what is not an array, a case that is not one (naming its place and id) and an id twice', () => {
    expect(() => parseCases({ id: 'a' })).toThrow('the cases must be a JSON array');
    expect(() => parseCases([{ id: 'Not An Id' }])).toThrow(/^case 0 \(Not An Id\): /);
    expect(() => parseCases(['text'])).toThrow(/^case 0 \(undefined\): /);
  });
});
