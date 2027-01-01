/**
 * REVIEW-3 documents-01: the `create_document` card shows the text as the create stores it, as `update_document`'s
 * does (update-document-quote-check.test.ts). Its `prepare` sends the model's draft to
 * `POST /projects/{id}/documents/quote-check` (lambda/api/projects.py `check_new_document_text`) as the caller, and
 * the card's arguments carry the checked text, which the SPA then creates unchanged.
 */
import { describe, expect, it } from 'vitest';
import { NEW_QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import { clientToolLookup, fakeContext, fakeDeps } from '../test-fixtures.js';

const CTX = fakeContext('project', { projectId: 'proj_1' });
const ARGS = { project_id: 'proj_1', title: 'Summary', content: 'They said "slow checkout".' };
const ROUTE = 'POST /projects/proj_1/documents/quote-check';
const CHECKED = 'They said "slow checkout" (illustrative quote).';

function prepare(routes: Record<string, unknown>) {
  const deps = fakeDeps(routes);
  const tool = clientToolLookup(deps)('create_document');
  if (tool.prepare === undefined) throw new TypeError('create_document has no prepare');
  return { deps, run: tool.prepare(ARGS, CTX) };
}

describe('create_document prepare', () => {
  it('replaces the draft with the checked text and keeps every other argument', async () => {
    const { deps, run } = prepare({ [ROUTE]: { success: true, project_id: 'proj_1', content: CHECKED, quotes: null } });
    await expect(run).resolves.toStrictEqual({ ...ARGS, content: CHECKED });
    expect(deps.calls.map(({ call }) => [call.method, call.resource, call.body])).toStrictEqual([
      ['POST', NEW_QUOTE_CHECK_RESOURCE, { content: ARGS.content }]]);
    expect(deps.calls[0]?.sub).toBe(CTX.claims.sub);
  });

  it('refuses an answer with no text', async () => {
    await expect(prepare({ [ROUTE]: { success: true, project_id: 'proj_1' } }).run).rejects.toThrow(/unreadable checked text/);
  });

  it("refuses an answer for another project's check", async () => {
    await expect(prepare({ [ROUTE]: { project_id: 'proj_2', content: CHECKED } }).run)
      .rejects.toThrow(/unreadable checked text/);
  });

  it('refuses a checked text longer than the card allows', async () => {
    // One character past the tool's content bound (MAX_CONTENT_CHARS, project.ts).
    await expect(prepare({ [ROUTE]: { project_id: 'proj_1', content: 'x'.repeat(200_001) } }).run).rejects.toThrow(/not valid/);
  });

  it('refuses when the route fails', async () => {
    await expect(prepare({ [ROUTE]: new Error('down') }).run).rejects.toThrow('down');
  });
});
