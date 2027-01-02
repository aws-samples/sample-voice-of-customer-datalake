/**
 * 8.00.00 (Q5): the `update_document` card shows the text as the save stores it. Its `prepare` sends the model's
 * draft to `POST /projects/{id}/documents/{document_id}/quote-check` (lambda/api/projects.py `check_document_text`) as
 * the caller, and the card's arguments carry the checked text (its quotations cited or marked illustrative), which the
 * SPA then saves unchanged.
 */
import { describe, expect, it } from 'vitest';
import { QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import {
  CHECKED, checkedAsTheCaller, itRefusesTooLongTextAndAFailedRoute, preparedWith, quoteCheckPrepare,
} from './quote-check-fixtures.js';

const ARGS = { project_id: 'proj_1', document_id: 'prd_1', content: 'They said "slow checkout".', change_summary: 's' };
const ROUTE = 'POST /projects/proj_1/documents/prd_1/quote-check';

const prepare = quoteCheckPrepare('update_document', ARGS);

describe('update_document prepare', () => {
  it('replaces the draft with the checked text and keeps every other argument', async () => {
    expect(await preparedWith(prepare, ROUTE, { success: true, content: CHECKED, quotes: null }))
      .toStrictEqual(checkedAsTheCaller(QUOTE_CHECK_RESOURCE, ARGS));
  });

  it('refuses an answer with no text', async () => {
    await expect(prepare({ [ROUTE]: { success: true } }).run).rejects.toThrow(/unreadable checked text/);
  });

  itRefusesTooLongTextAndAFailedRoute(prepare, ROUTE, {});
});
