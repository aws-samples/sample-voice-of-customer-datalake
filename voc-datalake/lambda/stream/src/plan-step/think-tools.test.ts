/**
 * A think step's read tools (7.247.00): never list_import_runs, whose API voc-plan-step may not invoke; list_source_runs
 * (the aggregates table, which voc-plan-step reads) for an admin approver only. Since 8.00.00 voc-plan-step also reads
 * the Radar and engagement APIs (PLAN_STEP_DELEGATES, lib/stacks/plan-step-lambda.ts): get_radar,
 * list_participant_lists and search_feature_requests are offered, read only (no plan write reaches either API); the
 * board search with the approver's board identity, asked of Cognito at the call (think-board-search.test.ts).
 */
import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { UPDATE_SCRAPER_CASE, WRITE_REQUEST_CASES } from '../assistant/plan/write-request-fixtures.js';
import { thinkTools } from './think.js';

const names = (pack: Parameters<typeof thinkTools>[1], isAdmin: boolean) =>
  thinkTools({ catalogue: buildCatalogue(fakeDeps()) }, pack, isAdmin).map((tool) => tool.name);

describe('think steps', () => {
  it('never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack', () => {
    const tools = names('scrapers', true);
    expect(tools).toContain('list_scrapers');
    expect(tools).not.toContain('list_import_runs');
  });

  it('offer list_source_runs to an admin approver in the scrapers pack, never to another', () => {
    expect(names('scrapers', true)).toContain('list_source_runs');
    expect(names('scrapers', false)).not.toContain('list_source_runs');
  });

  it.each([true, false])('offer get_radar in every pack, as core does (admin approver: %s)', (isAdmin) => {
    expect(names('insights', isAdmin)).toContain('get_radar');
    expect(names('participants', isAdmin)).toContain('get_radar');
  });

  it.each([true, false])('offer search_feature_requests in every pack, as core does (admin approver: %s)', (isAdmin) => {
    expect(names('core', isAdmin)).toContain('search_feature_requests');
    expect(names('insights', isAdmin)).toContain('search_feature_requests');
  });

  it('read the Radar and engagement APIs only: no write a plan may run goes to either', () => {
    const targets = [...WRITE_REQUEST_CASES, UPDATE_SCRAPER_CASE].map((c) => c.request.fn);
    expect(targets.filter((fn) => fn === 'radar' || fn === 'engagement')).toStrictEqual([]);
  });
});
