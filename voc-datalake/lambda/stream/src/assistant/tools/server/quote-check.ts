/**
 * Reader for the internal `POST /projects/{project_id}/documents/{document_id}/quote-check` route (8.00.00, Q5;
 * lambda/api/projects.py `check_document_text`): a document's new text as a save would store it, its quotations
 * checked against the document's own reviews as the caller may see them (a quotation found word for word gets its
 * review's citation, any other is marked illustrative) and its citations kept to its lineage. It writes nothing.
 * And (REVIEW-3 documents-01) of `POST /projects/{project_id}/documents/quote-check` (`check_new_document_text`): a
 * new custom document's text as its create would store it, checked against the reviews it cites that the caller may
 * see.
 *
 * The `update_document` and `create_document` cards show the answer instead of the model's draft, so the person
 * approves exactly the text their save stores (tenet 3: approval is for the exact write; the save's own checks leave
 * that text as it is).
 */
import { z } from 'zod';
import type { CallerClaims } from '../../types.js';
import { AssistantToolError } from '../errors.js';
import type { ApiCall, ApiInvoker } from '../internal-api.js';
import { NEW_QUOTE_CHECK_RESOURCE, QUOTE_CHECK_RESOURCE } from '../internal-api.js';
import { seg } from './common.js';

const answerSchema = z.object({ content: z.string().min(1) }).loose();
/** A new document's answer names the project it checked for (check_new_document_text). */
const newAnswerSchema = answerSchema.extend({ project_id: z.string() });
const UNREADABLE = 'The Projects API returned an unreadable checked text.';

/** One quote-check route (`route`: its path, resource and path parameters) asked about `content`, as `claims`. */
function postQuoteCheck(invoke: ApiInvoker, claims: CallerClaims, content: string,
  route: Pick<ApiCall, 'path' | 'resource' | 'pathParameters'>): Promise<unknown> {
  return invoke({ fn: 'projects', method: 'POST', ...route, body: { content } }, claims);
}

/** The text `content` would be stored as over document `documentId` of project `projectId`, read as `claims`. */
export async function checkedDocumentText(
  invoke: ApiInvoker, projectId: string, documentId: string, content: string, claims: CallerClaims,
): Promise<string> {
  const body = await postQuoteCheck(invoke, claims, content, {
    path: `/projects/${seg(projectId)}/documents/${seg(documentId)}/quote-check`,
    resource: QUOTE_CHECK_RESOURCE,
    pathParameters: { project_id: projectId, document_id: documentId },
  });
  const parsed = answerSchema.safeParse(body);
  if (!parsed.success) throw new AssistantToolError('unavailable', UNREADABLE);
  return parsed.data.content;
}

/** The text `content` a new custom document of project `projectId` would be created with, read as `claims`. */
export async function checkedNewDocumentText(
  invoke: ApiInvoker, projectId: string, content: string, claims: CallerClaims,
): Promise<string> {
  const body = await postQuoteCheck(invoke, claims, content, {
    path: `/projects/${seg(projectId)}/documents/quote-check`,
    resource: NEW_QUOTE_CHECK_RESOURCE,
    pathParameters: { project_id: projectId },
  });
  const parsed = newAnswerSchema.safeParse(body);
  if (!parsed.success || parsed.data.project_id !== projectId) throw new AssistantToolError('unavailable', UNREADABLE);
  return parsed.data.content;
}
