/**
 * A think step's read tools (7.247.00): never list_import_runs, whose API voc-plan-step may not invoke; list_source_runs
 * (the aggregates table, which voc-plan-step reads) for an admin approver only.
 */
import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { thinkTools } from './think.js';

describe('think steps', () => {
  it('never offer list_import_runs, whose API voc-plan-step may not invoke, even to an admin approver in the scrapers pack', () => {
    const tools = thinkTools({ catalogue: buildCatalogue(fakeDeps()) }, 'scrapers', true).map((tool) => tool.name);
    expect(tools).toContain('list_scrapers');
    expect(tools).not.toContain('list_import_runs');
  });

  it('offer list_source_runs to an admin approver in the scrapers pack, never to another', () => {
    const names = (isAdmin: boolean) => thinkTools({ catalogue: buildCatalogue(fakeDeps()) }, 'scrapers', isAdmin).map((tool) => tool.name);
    expect(names(true)).toContain('list_source_runs');
    expect(names(false)).not.toContain('list_source_runs');
  });
});
