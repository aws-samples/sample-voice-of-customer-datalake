/**
 * REVIEW-3 documents-01: the `create_document` card shows the text as the create stores it, as `update_document`'s
 * does (update-document-quote-check.test.ts). Its `prepare` sends the model's draft to
 * `POST /projects/{id}/documents/quote-check` (lambda/api/projects.py `check_new_document_text`) as the caller, and
 * the card's arguments carry the checked text, which the SPA then creates unchanged.
 */
import { describe, expect, it } from 'vitest';
import { NEW_QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import {
  CHECKED, checkedAsTheCaller, itRefusesTooLongTextAndAFailedRoute, preparedWith, quoteCheckPrepare,
} from './quote-check-fixtures.js';

const ARGS = { project_id: 'proj_1', title: 'Summary', content: 'They said "slow checkout".' };
const ROUTE = 'POST /projects/proj_1/documents/quote-check';

const prepare = quoteCheckPrepare('create_document', ARGS);

describe('create_document prepare', () => {
  it('replaces the draft with the checked text and keeps every other argument', async () => {
    expect(await preparedWith(prepare, ROUTE, { success: true, project_id: 'proj_1', content: CHECKED, quotes: null }))
      .toStrictEqual(checkedAsTheCaller(NEW_QUOTE_CHECK_RESOURCE, ARGS));
  });

  it('refuses an answer with no text', async () => {
    await expect(prepare({ [ROUTE]: { success: true, project_id: 'proj_1' } }).run).rejects.toThrow(/unreadable checked text/);
  });

  it("refuses an answer for another project's check", async () => {
    await expect(prepare({ [ROUTE]: { project_id: 'proj_2', content: CHECKED } }).run)
      .rejects.toThrow(/unreadable checked text/);
  });

  itRefusesTooLongTextAndAFailedRoute(prepare, ROUTE, { project_id: 'proj_1' });
});
