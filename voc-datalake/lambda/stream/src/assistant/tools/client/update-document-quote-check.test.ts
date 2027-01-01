/**
 * 8.00.00 (Q5): the `update_document` card shows the text as the save stores it. Its `prepare` sends the model's
 * draft to `POST /projects/{id}/documents/{document_id}/quote-check` (lambda/api/projects.py `check_document_text`) as
 * the caller, and the card's arguments carry the checked text (its quotations cited or marked illustrative), which the
 * SPA then saves unchanged.
 */
import { describe, expect, it } from 'vitest';
import { QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import { clientToolLookup, fakeContext, fakeDeps } from '../test-fixtures.js';

const CTX = fakeContext('project', { projectId: 'proj_1' });
const ARGS = { project_id: 'proj_1', document_id: 'prd_1', content: 'They said "slow checkout".', change_summary: 's' };
const ROUTE = 'POST /projects/proj_1/documents/prd_1/quote-check';
const CHECKED = 'They said "slow checkout" (illustrative quote).';

function prepare(routes: Record<string, unknown>) {
  const deps = fakeDeps(routes);
  const tool = clientToolLookup(deps)('update_document');
  if (tool.prepare === undefined) throw new TypeError('update_document has no prepare');
  return { deps, run: tool.prepare(ARGS, CTX) };
}

describe('update_document prepare', () => {
  it('replaces the draft with the checked text and keeps every other argument', async () => {
    const { deps, run } = prepare({ [ROUTE]: { success: true, content: CHECKED, quotes: null } });
    await expect(run).resolves.toStrictEqual({ ...ARGS, content: CHECKED });
    expect(deps.calls.map(({ call }) => [call.method, call.resource, call.body])).toStrictEqual([
      ['POST', QUOTE_CHECK_RESOURCE, { content: ARGS.content }]]);
    expect(deps.calls[0]?.sub).toBe(CTX.claims.sub);
  });

  it('refuses an answer with no text', async () => {
    await expect(prepare({ [ROUTE]: { success: true } }).run).rejects.toThrow(/unreadable checked text/);
  });

  it('refuses a checked text longer than the card allows', async () => {
    // One character past the tool's content bound (MAX_CONTENT_CHARS, project.ts).
    await expect(prepare({ [ROUTE]: { content: 'x'.repeat(200_001) } }).run).rejects.toThrow(/not valid/);
  });

  it('refuses when the route fails', async () => {
    await expect(prepare({ [ROUTE]: new Error('down') }).run).rejects.toThrow('down');
  });
});
