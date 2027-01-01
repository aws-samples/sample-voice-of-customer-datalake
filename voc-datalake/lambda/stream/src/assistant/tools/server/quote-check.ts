/**
 * Reader for the internal `POST /projects/{project_id}/documents/{document_id}/quote-check` route (8.00.00, Q5;
 * lambda/api/projects.py `check_document_text`): a document's new text as a save would store it, its quotations
 * checked against the document's own reviews as the caller may see them (a quotation found word for word gets its
 * review's citation, any other is marked illustrative) and its citations kept to its lineage. It writes nothing.
 *
 * The `update_document` card shows the answer instead of the model's draft, so the person approves exactly the text
 * their save stores (tenet 3: approval is for the exact write; the save's own checks leave that text as it is).
 */
import { z } from 'zod';
import type { CallerClaims } from '../../types.js';
import { AssistantToolError } from '../errors.js';
import type { ApiInvoker } from '../internal-api.js';
import { QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import { seg } from './common.js';

const answerSchema = z.object({ content: z.string().min(1) }).loose();

/** The text `content` would be stored as over document `documentId` of project `projectId`, read as `claims`. */
export async function checkedDocumentText(
  invoke: ApiInvoker, projectId: string, documentId: string, content: string, claims: CallerClaims,
): Promise<string> {
  const body = await invoke({
    fn: 'projects',
    method: 'POST',
    path: `/projects/${seg(projectId)}/documents/${seg(documentId)}/quote-check`,
    resource: QUOTE_CHECK_RESOURCE,
    pathParameters: { project_id: projectId, document_id: documentId },
    body: { content },
  }, claims);
  const parsed = answerSchema.safeParse(body);
  if (!parsed.success) throw new AssistantToolError('unavailable', 'The Projects API returned an unreadable checked text.');
  return parsed.data.content;
}
