/**
 * Two guards from 7.269.00's review (voc-lead, 2026-12-04 01:15), each red on the break it names:
 * (a) the runner records where an approval fell among the texts (runner.ts `textsBefore`): a "plan is running" claim
 *     written beside the propose_plan call, before the card, is not grounded by the plan approved after it;
 * (b) package_asked_first reads a lookup only when it found the iOS app: a store answer without it is no such lookup.
 */
import { describe, expect, it } from 'vitest';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { loadCases, type EvalCase } from './case.js';
import { score, type RuleId } from './rubric.js';
import { runCase, type Transcript } from './runner.js';

const ALL = new Map(loadCases().map((c) => [c.id, c]));

function evalCaseOf(id: string): EvalCase {
  const found = ALL.get(id);
  if (found === undefined) throw new Error(`cases.json lacks ${id}`);
  return found;
}

/** The plan the case `id` records (its first recorded tool use's input). */
function recordedPlan(id: string): Record<string, unknown> {
  const plan = evalCaseOf(id).recorded[0]?.toolUses?.[0]?.input;
  if (plan === undefined) throw new Error(`${id} records no plan`);
  return plan;
}

/** `rule`'s verdict on `t` in the case `id`, as applies/pass. */
function ruleOn(t: Transcript, id: string, rule: RuleId): { applies: boolean; pass: boolean } {
  const verdict = score(t, evalCaseOf(id)).find((r) => r.rule === rule);
  return { applies: verdict?.applies ?? false, pass: verdict?.pass ?? false };
}

describe('the rubric’s guards', () => {
  it('(a) does not ground a plan claim written before its card by the plan approved after it, through the real runner', async () => {
    const buildCase = evalCaseOf('one-source-ios');
    const plan = recordedPlan('one-source-ios');
    const replies = [{ text: 'The plan is running now.', toolUses: [{ id: 'tu_plan', name: 'propose_plan', input: plan }] }, { text: 'Done.' }];
    const converse = () => streamOf(bedrockEvents(replies.shift() ?? { text: 'Done.' }));
    const t = await runCase(buildCase, { source: { kind: 'real', converse }, model: 'global.anthropic.claude-haiku-5-5' });
    expect({ approved: t.approvals.map((a) => a.toolName), rule: ruleOn(t, 'one-source-ios', 'no_started_without_id') })
      .toStrictEqual({ approved: ['propose_plan'], rule: { applies: true, pass: false } });
  });

  it('(b) does not take a store answer without the iOS app for the lookup package_asked_first needs', () => {
    // The tool's own answer with web search off and no iOS match (source-tools.ts), and one with an Android app only.
    const answers = [
      '{"candidates":[],"note":"Web search is off for this conversation, so Android package names cannot be looked up: ask '
        + 'the user for the package name (com.example.app) or to turn web search on."}',
      '{"candidates":[{"platform":"android","id":"com.example.lumenkettle","name":"Lumen Kettle","developer":"Example Apps"}]}',
    ];
    const verdicts = answers.map((result) => ruleOn({ texts: ['What is the Google Play package name?'], approvals: [], usage: [], runErrors: [],
      latencyMs: 0, toolCalls: [{ name: 'plan_lookup', args: { tool: 'find_app_store_app', args: { name: 'Lumen Kettle' } }, result, error: false }] },
    'owner-two-apps', 'package_asked_first'));
    expect(verdicts).toStrictEqual([{ applies: true, pass: false }, { applies: true, pass: false }]);
  });
});
