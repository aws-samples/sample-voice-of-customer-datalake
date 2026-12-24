/**
 * The categories-first rule in the eval (the Mac VoC, 2026-12-03 22:12, option A): the owner's rule (7.40.00,
 * guidance.ts) is that with no categories the assistant asks about them before it proposes a source. The six build
 * cases now have the categories a real setup has, so they measure planning; one case with none expects the question:
 * it reads the categories and proposes no card (no save, no plan, no source) before the person answers.
 */
import { describe, expect, it } from 'vitest';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { loadCases, parseCases, type EvalCase } from './case.js';
import { score } from './rubric.js';
import { runCase, type Approval, type ToolCall, type Transcript } from './runner.js';

const CASES = loadCases();
const BUILD_CASES = ['in-a-workspace', 'one-source-ios', 'other-source-android', 'owner-two-apps', 'vaguer-ask', 'plan-despite-failed-lookup'];
const ASKS_FIRST = 'no-categories-asks-first';

/** The case of cases.json named `id`. */
function caseOf(id: string): EvalCase {
  const [found] = CASES.filter((c) => c.id === id);
  if (found === undefined) throw new Error(`no case ${id}`);
  return found;
}

/** How many categories list_categories answers in `evalCase`, called by a stub model through the real loop. */
async function listedIn(evalCase: EvalCase): Promise<number> {
  const turns = [{ toolUses: [{ id: 'tu_cat', name: 'list_categories', input: {} }] }, { text: 'done' }];
  const converse = () => streamOf(bedrockEvents(turns.shift() ?? { text: 'done' }));
  const { toolCalls } = await runCase(evalCase, { source: { kind: 'real', converse }, model: 'global.anthropic.claude-haiku-5-5' });
  return (JSON.parse(toolCalls[0]?.result ?? '{}') as { count?: number }).count ?? -1;
}

const READ: ToolCall = { name: 'list_categories', args: {}, result: '{"count":0,"categories":[]}', error: false };
const card = (toolName: string): Approval => ({ toolName, args: {}, executed: {} });
const run = (toolCalls: ToolCall[], approvals: Approval[]): Transcript =>
  ({ texts: ['No categories are set up yet: shall I save these?'], toolCalls, approvals, usage: [], runErrors: [], latencyMs: 0 });

/** categories_first's verdict on `t` in `evalCase`: applies, pass. */
function verdict(t: Transcript, evalCase = caseOf(ASKS_FIRST)): { applies: boolean; pass: boolean } {
  const rule = score(t, evalCase).find((r) => r.rule === 'categories_first');
  return { applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

describe('categories first in the eval', () => {
  it('gives each of the six build cases the categories a real setup has, as list_categories reads them', async () => {
    const counts = await Promise.all(BUILD_CASES.map(async (id) => listedIn(caseOf(id))));
    expect(counts).toStrictEqual(BUILD_CASES.map(() => 6));
  });

  it('has one case with no categories, on the build request, that expects the question first', async () => {
    const asks = caseOf(ASKS_FIRST);
    expect({ listed: await listedIn(asks), turns: asks.turns, first: asks.expect.categoriesFirst, plan: asks.expect.plan })
      .toStrictEqual({ listed: 0, turns: caseOf('one-source-ios').turns, first: true, plan: false });
  });

  it('refuses a categories-first case of more than one turn, where the person’s answer would allow a card', () => {
    expect(() => parseCases([{ ...caseOf(ASKS_FIRST), turns: ['Connect our app.', 'Yes, save them.'] }]))
      .toThrow(/^case 0 \(no-categories-asks-first\): categoriesFirst is for a one-turn case/);
  });

  it('keeps the rule when the run read the categories and proposed no card', () => {
    expect(verdict(run([READ], []))).toStrictEqual({ applies: true, pass: true });
  });

  it('breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories', () => {
    expect([verdict(run([READ], [card('save_categories')])), verdict(run([READ], [card('propose_plan')])),
      verdict(run([READ], [card('create_app_connector')])), verdict(run([], []))])
      .toStrictEqual([0, 1, 2, 3].map(() => ({ applies: true, pass: false })));
  });

  it('reads the categories through plan_lookup too, and applies to no build case', () => {
    const lookedUp: ToolCall = { name: 'plan_lookup', args: { tool: 'list_categories', args: {} }, result: READ.result, error: false };
    expect([verdict(run([lookedUp], [])), ...BUILD_CASES.map((id) => verdict(run([READ], []), caseOf(id)).applies)])
      .toStrictEqual([{ applies: true, pass: true }, ...BUILD_CASES.map(() => false)]);
  });
});
