/**
 * The model comparison: every case once per model, scored and priced; the cap stops the next run once the spend
 * reaches it; a surface the harness cannot drive is refused, saying why; the report names each failed rule.
 */
import { describe, expect, it } from 'vitest';
import type { EvalCase } from './case.js';
import { compare, report } from './compare.js';
import type { RunOptions, Transcript } from './runner.js';

const SONNET = 'global.anthropic.claude-sonnet-5-5';
const OPUS = 'global.anthropic.claude-opus-5-5';

const evalCase = (id: string): EvalCase => ({
  id, title: id, page: { kind: 'chat', path: '/chat' }, admin: true, workspace: null, turns: ['go'],
  fixtures: { routes: {}, reviews: [], sourceRuns: {}, executed: {} },
  expect: { plan: true, autonomous: false, artifacts: [], quotes: 0, existing: false },
  recorded: [{ text: 'x' }],
});

/** A run (no error: of the two rules that apply, the plan and no error, Sonnet keeps one) whose model spends a million input tokens (2 USD on Sonnet, 4 on Opus) and proposes a plan only on Opus. */
function run(_c: EvalCase, options: RunOptions): Promise<Transcript> {
  const plan = options.model === OPUS ? [{ toolName: 'propose_plan', args: { steps: [] }, executed: {} }] : [];
  return Promise.resolve({ texts: ['ok'], toolCalls: [], approvals: plan, runErrors: [],
    usage: [{ model: options.model, inputTokens: 1_000_000, outputTokens: 0, cacheReadTokens: 0, cacheWriteTokens: 0 }], latencyMs: 30 });
}

const options = { surface: 'chat', models: [SONNET, OPUS], capUsd: 100, run,
  runOptions: (model: string): RunOptions => ({ source: { kind: 'recorded' }, model }) };

describe('compare', () => {
  it("reports each model's pass rate, cost per run and latency", async () => {
    const comparison = await compare([evalCase('a'), evalCase('b')], options);
    expect(comparison.rows).toStrictEqual([
      { model: SONNET, runs: 2, passRate: 0.5, costPerRunUsd: 2, latencyMs: 30 },
      { model: OPUS, runs: 2, passRate: 1, costPerRunUsd: 4, latencyMs: 30 },
    ]);
    expect([comparison.spentUsd, comparison.skipped]).toStrictEqual([12, []]);
  });

  it('starts no run once the spend reaches the cap', async () => {
    const comparison = await compare([evalCase('a'), evalCase('b')], { ...options, capUsd: 3 });
    expect(comparison.results.map((r) => `${r.caseId}@${r.model}`)).toStrictEqual([`a@${SONNET}`, `b@${SONNET}`]);
    expect(comparison.skipped).toStrictEqual([`a@${OPUS}`, `b@${OPUS}`]);
  });

  it('refuses a surface that runs in a job or a plan step', async () => {
    await expect(compare([evalCase('a')], { ...options, surface: 'documents' })).rejects.toThrow('only chat can be compared here');
  });
});

describe('report', () => {
  it('is a table per model, the spend, what the cap skipped and each failed rule', async () => {
    const text = report(await compare([evalCase('a')], { ...options, capUsd: 1 }));
    expect(text).toContain(`| ${SONNET} | 1 | 50.0 % | 2.0000 | 30 |`);
    expect(text).toContain(`Not run (the cap): a@${OPUS}.`);
    expect(text).toContain(`- a @ ${SONNET}: one_plan_one_approval: approvals: none`);
    expect(report(await compare([], options))).not.toContain('Failed rules');
  });
});
