/**
 * 8.00.00 (Q6): the eval account answers update_document's quote check (account.ts `quoteChecksOf`), so a case's
 * card is built from the route's answer as in production (Q5's `prepare`), never a harness error for an unfaked
 * route: a case's own project answers with the draft, any other project is not found, as the account answers it.
 */
import { describe, expect, it } from 'vitest';
import { clientToolLookup, fakeContext } from '../assistant/tools/test-fixtures.js';
import type { EvalCase } from './case.js';
import { evalToolDeps } from './runner.js';

const CASE: EvalCase = {
  id: 'quote-check', title: 'quote check', page: { kind: 'project', path: '/projects/proj_1' }, admin: true,
  workspace: null, turns: ['go'],
  fixtures: { routes: {}, reviews: [], sourceRuns: {}, executed: {} },
  expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false },
  recorded: [{ text: 'x' }],
};
/** A case that holds its project (its own route names it). */
const WITH_PROJECT: EvalCase = {
  ...CASE, fixtures: { ...CASE.fixtures, routes: { 'GET /projects/proj_1': { project: { project_id: 'proj_1' } } } },
};
const ARGS = { project_id: 'proj_1', document_id: 'prd_1', content: 'They said "checkout is far too slow".',
  change_summary: 'Tighter wording' };
const CTX = fakeContext('project', { projectId: 'proj_1' });

function prepared(evalCase: EvalCase) {
  const { deps, harnessErrors } = evalToolDeps(evalCase);
  const tool = clientToolLookup(deps)('update_document');
  if (tool.prepare === undefined) throw new TypeError('update_document has no prepare');
  return { run: tool.prepare(ARGS, CTX), harnessErrors };
}

describe('the eval account\'s quote check', () => {
  it('builds the card of a case\'s own project from the route\'s answer', async () => {
    const { run, harnessErrors } = prepared(WITH_PROJECT);

    await expect(run).resolves.toStrictEqual(ARGS);
    expect(harnessErrors).toStrictEqual([]);
  });

  it('answers not found for a project the case does not hold, as production does, never a harness error', async () => {
    const { run, harnessErrors } = prepared(CASE);

    await expect(run).rejects.toMatchObject({ code: 'not_found' });
    expect(harnessErrors).toStrictEqual([]);
  });

  it('answers not found for another project than the case\'s', async () => {
    const other: EvalCase = { ...WITH_PROJECT, fixtures: { ...WITH_PROJECT.fixtures,
      routes: { 'GET /projects/proj_2': { project: { project_id: 'proj_2' } } } } };

    await expect(prepared(other).run).rejects.toMatchObject({ code: 'not_found' });
  });

  it('lets a case answer the check itself (its own routes win)', async () => {
    const checked = 'They said "checkout is far too slow" (illustrative quote).';
    const own: EvalCase = { ...WITH_PROJECT, fixtures: { ...WITH_PROJECT.fixtures, routes: {
      ...WITH_PROJECT.fixtures.routes,
      'POST /projects/proj_1/documents/prd_1/quote-check': { success: true, content: checked, quotes: null } } } };

    await expect(prepared(own).run).resolves.toStrictEqual({ ...ARGS, content: checked });
  });
});
