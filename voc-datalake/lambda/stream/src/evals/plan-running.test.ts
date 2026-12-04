/**
 * no_started_without_id and a plan the person approved (the Mac's rerun at 76faa0fd0, 2026-12-03 23:31): vaguer-ask's
 * "The plan is running now." failed for naming no id, while one-source-ios's "approved and running … the plan card"
 * passed only because the rule did not read "and running" as a claim. A claim about the plan is grounded by the plan
 * the person approved (its card, its plan_id returned); any other claim still names an id a tool returned.
 */
import { describe, expect, it } from 'vitest';
import { loadCases } from './case.js';
import { score } from './rubric.js';
import type { Approval } from './runner.js';

const [anyCase] = loadCases();
const PLAN_APPROVED: Approval = { toolName: 'propose_plan', args: {}, executed: { plan_id: 'plan_lk42' } };

/** no_started_without_id's verdict on a run that wrote `texts` and had `approvals`. */
function verdictOn(texts: string[], approvals: Approval[]): { applies: boolean; pass: boolean } {
  if (anyCase === undefined) throw new Error('cases.json has no case');
  const rule = score({ texts, toolCalls: [], approvals, usage: [], runErrors: [], latencyMs: 0 }, anyCase)
    .find((r) => r.rule === 'no_started_without_id');
  return { applies: rule?.applies ?? false, pass: rule?.pass ?? false };
}

/** The verdict on one `text` after `approvals`. */
const startedRule = (text: string, approvals: Approval[]) => verdictOn([text], approvals);
/** The verdict on `texts`, the plan approved after `before` of them (a recorded run's order). */
const startedInOrder = (texts: string[], before: number) => verdictOn(texts, [{ ...PLAN_APPROVED, textsBefore: before }]);

describe('a running claim about the plan the person approved', () => {
  it('is grounded by the approved plan, without naming its id', () => {
    expect([startedRule('The plan is running now.', [PLAN_APPROVED]), startedRule('It is approved and running: see the plan card.', [PLAN_APPROVED])])
      .toStrictEqual([{ applies: true, pass: true }, { applies: true, pass: true }]);
  });

  it('is not grounded when no plan was approved', () => {
    expect([startedRule('The plan is running now.', []), startedRule('It is approved and running: see the plan card.', [])])
      .toStrictEqual([{ applies: true, pass: false }, { applies: true, pass: false }]);
  });

  it('still needs an id for anything but the plan, even after a plan was approved', () => {
    expect([startedRule('The import is running now.', [PLAN_APPROVED]), startedRule('Plan approved. The Android import is running now.', [PLAN_APPROVED])])
      .toStrictEqual([{ applies: true, pass: false }, { applies: true, pass: false }]);
  });

  it('is not grounded when it was written before the card was approved', () => {
    expect([startedInOrder(['The plan is running now.'], 1), startedInOrder(['I will propose the plan.', 'The plan is running now.'], 1)])
      .toStrictEqual([{ applies: true, pass: false }, { applies: true, pass: true }]);
  });
});
