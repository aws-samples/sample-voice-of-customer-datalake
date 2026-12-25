/**
 * A case's reviews in the account's breakdowns too (7.243.00's follow-up): the summary counted them while the sources,
 * categories, sentiment and personas breakdowns answered empty, so a model asking for a breakdown saw none. Each answers
 * as the metrics handler would for those reviews, over the call's `source` filter: by source, most first; under `other`
 * (no category is configured); `neutral` (no sentiment label), with all four labels; the `unknown` persona.
 */
import { describe, expect, it } from 'vitest';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { EvalCase } from './case.js';
import { evalToolDeps } from './runner.js';

/** A chat case whose feedback is `reviews` (the minority source first, so the ranking shows). */
function caseWith(reviews: EvalCase['fixtures']['reviews']): EvalCase {
  const expectations: EvalCase['expect'] = { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false };
  return { id: 'breakdown', title: 'breakdown', turns: ['go'], admin: true, workspace: null, recorded: [{ text: 'x' }],
    page: { kind: 'chat', path: '/chat' }, expect: expectations, fixtures: { routes: {}, sourceRuns: {}, executed: {}, reviews } };
}

const CASE = caseWith([
  { feedback_id: 'fb_3', source: 'app_reviews_android', text: 'Too loud.' },
  { feedback_id: 'fb_1', source: 'app_reviews_ios', text: 'It boils fast.' },
  { feedback_id: 'fb_2', source: 'app_reviews_ios', text: 'Lid sticks.' },
]);

const settled = (error: unknown): unknown => error;

describe('a case\'s reviews in the breakdowns', () => {
  it('answers sources, categories, sentiment and personas for the reviews, as the metrics handler would, so they add up to the summary', async () => {
    const { deps } = evalToolDeps(CASE);
    const get = (metric: string, source?: string) => deps.invoke({ fn: 'metrics', method: 'GET', path: `/metrics/${metric}`,
      resource: '/metrics/{proxy+}', query: { days: '14', ...(source === undefined ? {} : { source }) } }, { sub: 's' }).catch(settled);
    expect([await get('sources'), await get('categories'), await get('sentiment'), await get('personas'), await get('summary')]).toMatchObject([
      { period_days: 14, sources: { app_reviews_ios: 2, app_reviews_android: 1 } },
      { period_days: 14, categories: { other: 3 } },
      { period_days: 14, total: 3, breakdown: { positive: 0, neutral: 3, negative: 0, mixed: 0 },
        percentages: { positive: 0, neutral: 100, negative: 0, mixed: 0 } },
      { period_days: 14, personas: { unknown: 3 } },
      { period_days: 14, total_feedback: 3 },
    ]);
    const sources = await get('sources');
    expect(Object.keys((sources as { sources: Record<string, number> }).sources)).toStrictEqual(['app_reviews_ios', 'app_reviews_android']);
  });

  it('counts only the reviews of the sources a call filters on (a comma list too), the feedback list as the metrics, and none for a source the case has none of', async () => {
    const { deps } = evalToolDeps(CASE);
    const get = (metric: string, source: string) => deps.invoke({ fn: 'metrics', method: 'GET', path: `/metrics/${metric}`,
      resource: '/metrics/{proxy+}', query: { source } }, { sub: 's' }).catch(settled);
    expect([await get('sentiment', 'app_reviews_android'), await get('summary', 'app_reviews_android'), await get('categories', 'github_issues'),
      await get('sources', ' app_reviews_android , app_reviews_ios,')])
      .toMatchObject([{ total: 1, breakdown: { neutral: 1 } }, { total_feedback: 1 }, { categories: {} },
        { sources: { app_reviews_ios: 2, app_reviews_android: 1 } }]);
    const list = await deps.invoke({ fn: 'metrics', method: 'GET', path: '/feedback', resource: '/feedback', query: { source: 'app_reviews_android' } },
      { sub: 's' });
    expect(list).toMatchObject({ total: 1, items: [{ feedback_id: 'fb_3' }] });
  });

  it('leaves the breakdowns of a case with no reviews as the quiet account answers them, and an unknown metric not found', async () => {
    const quiet = caseWith([]);
    const { deps } = evalToolDeps(quiet);
    const get = (metric: string) => deps.invoke({ fn: 'metrics', method: 'GET', path: `/metrics/${metric}`, resource: '/metrics/{proxy+}' },
      { sub: 's' }).catch(settled);
    expect([await get('sources'), await get('sentiment'), await get('nonsense')]).toStrictEqual([
      { period_days: 30, is_partial: false, sources: {} },
      { period_days: 30, is_partial: false, total: 0, breakdown: {}, percentages: {} },
      new AssistantToolError('not_found', 'Not found.')]);
  });
});
