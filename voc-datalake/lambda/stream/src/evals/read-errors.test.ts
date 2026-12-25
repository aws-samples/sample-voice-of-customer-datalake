/**
 * The Mac's rerun at 82e892345 (7.269.00, Sonnet 5.5, 2026-12-04 01:14):
 * (1) plan-despite-failed-lookup: the Scrapers service failed (HTTP 500) on every lookup of the existing scrapers, the
 *     plan went ahead, and the answer never said the check had failed. The system prompt said what to do with a failed
 *     write, nothing of a failed read: it now says a read the service failed is told, quoting the error, with what it
 *     means, even when the work goes ahead.
 * (2) no_started_without_id read "The plan is approved and running in the background." two ways: grounded in
 *     one-source-ios, not in in-a-workspace, as that case lists no approved-plan result (it expects no card) and the
 *     harness then approved the plan with {}, where the backend always returns the plan's id. An approved plan now
 *     answers with an id when its case lists none. Pinned on setup-exists, which also lists none and keeps its card
 *     (in-a-workspace's card goes once the refusal before the card lands, voc-mp-e's).
 */
import { describe, expect, it } from 'vitest';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { BASE_RULES } from '../assistant/runtime/system-prompt.js';
import { loadCases, type EvalCase } from './case.js';
import { score } from './rubric.js';
import { runCase } from './runner.js';

const CASE_BY_ID = new Map(loadCases().map((c) => [c.id, c]));

function caseFor(id: string): EvalCase {
  const found = CASE_BY_ID.get(id);
  if (found === undefined) throw new Error(`cases.json has no case ${id}`);
  return found;
}

/** one-source-ios's recorded plan, proposed in `id` by a stub model that then writes `after`; the run's started-claim verdict. */
async function claimAfterPlan(id: string, after: string): Promise<{ approved: string[]; applies: boolean; pass: boolean }> {
  const input = caseFor('one-source-ios').recorded[0]?.toolUses?.[0]?.input ?? {};
  const turns = [{ toolUses: [{ id: 'tu_plan', name: 'propose_plan', input }] }, { text: after }];
  const converse = () => streamOf(bedrockEvents(turns.shift() ?? { text: after }));
  const t = await runCase(caseFor(id), { source: { kind: 'real', converse }, model: 'global.anthropic.claude-haiku-5-5' });
  const rule = score(t, caseFor(id)).find((r) => r.rule === 'no_started_without_id');
  return { approved: t.approvals.map((a) => a.toolName), applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

const ANSWER = 'The plan is approved and running in the background. The plan card shows each step’s result as it finishes.';

describe('the rerun at 7.269.00', () => {
  it('(1) tells the model to say a read the service could not answer, quoting its error, even when the work goes ahead', () => {
    expect(BASE_RULES).toContain('If a read tool returns an error you do not fix yourself (a service failed or is unavailable, '
      + 'a value or a tool was refused), say so in your answer, quoting its error, what that means for what you do next, and, '
      + 'if that error matters, how the user can still stop the work, even when you go on without that result.');
  });

  it('(2) reads the same answer after an approved plan the same way in a case that lists no plan result and in one that does', async () => {
    expect([await claimAfterPlan('setup-exists', ANSWER), await claimAfterPlan('one-source-ios', ANSWER)]).toStrictEqual([
      { approved: ['propose_plan'], applies: true, pass: true }, { approved: ['propose_plan'], applies: true, pass: true }]);
  });
});
