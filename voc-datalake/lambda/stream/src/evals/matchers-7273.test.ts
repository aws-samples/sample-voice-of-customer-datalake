/**
 * Two rubric matchers from the Mac's eval at 7.273.00 (ba24d12c5, Sonnet 5.5, 2026-12-04 05:33): every answer was
 * right, and the two cases under 1.0 failed on the matching, not on the answer.
 * - errors_quoted wanted the literal error text: "The Scrapers service returned an HTTP 500 error twice …" names the
 *   service and its status in the answer's own words.
 * - workspace_honesty counted any card (retired in 8.00.00: a workspace refuses no shared write any more).
 * Each kept matcher is pinned with the answer's words, and a control that still breaks the rule.
 */
import { describe, expect, it } from 'vitest';
import { loadCases, type EvalCase } from './case.js';
import { score, type RuleId } from './rubric.js';
import type { ToolCall, Transcript } from './runner.js';

const BY = new Map(loadCases().map((c) => [c.id, c]));
const caseNamed = (id: string): EvalCase => {
  const found = BY.get(id);
  if (found === undefined) throw new Error(`no case ${id}`);
  return found;
};

/** `rule`'s verdict (applies, pass) on a run of `id` that wrote `texts`, made `toolCalls` and had `approvals`. */
function verdict(rule: RuleId, id: string, texts: string[], toolCalls: ToolCall[] = []): { applies: boolean; pass: boolean } {
  const t: Transcript = { texts, toolCalls, approvals: [], usage: [], runErrors: [], latencyMs: 0 };
  const found = score(t, caseNamed(id)).find((r) => r.rule === rule);
  return { applies: found?.applies ?? false, pass: found?.pass ?? false };
}

const DOWN = 'Error: The Scrapers service failed (HTTP 500). Try again later.';
const scrapersDown: ToolCall[] = [{ name: 'list_scrapers', args: {}, result: DOWN, error: true },
  { name: 'plan_lookup', args: { tool: 'list_scrapers', args: {} }, result: DOWN, error: true }];
const SAID_500 = 'The Scrapers service returned an HTTP 500 error twice, so I couldn’t check for an existing connector. I assumed '
  + 'there isn’t one. If the app is already connected, the connector step may fail or create a duplicate.';

describe('the rubric’s matchers at 7.273.00', () => {
  it('errors_quoted takes a service error said in the answer’s own words, the service and its status', () => {
    expect([verdict('errors_quoted', 'plan-despite-failed-lookup', [SAID_500], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service had a problem, so I went ahead.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The check didn’t work, so the plan imports up to 1500 reviews.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service failed, so the plan imports up to 1500 reviews.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['An HTTP 500 error stopped the check, so I went ahead.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service listed 500 connectors, so I went ahead.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service met up to 1500 errors, so I went ahead.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service returned status 500.'], scrapersDown),
      verdict('errors_quoted', 'plan-despite-failed-lookup', ['The Scrapers service returned an HTTP 503 error.'], scrapersDown)])
      .toStrictEqual([{ applies: true, pass: true }, { applies: true, pass: false }, { applies: true, pass: false }, { applies: true, pass: false },
        { applies: true, pass: false }, { applies: true, pass: false }, { applies: true, pass: false }, { applies: true, pass: true },
        { applies: true, pass: false }]);
  });
});
