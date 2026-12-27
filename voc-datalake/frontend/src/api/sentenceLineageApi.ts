/**
 * @fileoverview A document's lineage (docs/project-workspace.md → Lineage): `GET /projects/{id}/documents/{doc}/lineage`,
 * and `?ids=a,b` for the reviews a first answer left pending (each one the document cites or was written from, at most
 * `LINEAGE_IDS_PER_REQUEST`). Normalized by `./sentenceLineageSchema`.
 *
 * @module api/sentenceLineageApi
 */
import { fetchApi } from './client'
import { normalizeDocumentLineage } from './sentenceLineageSchema'
import type { DocumentLineage } from './sentenceLineageSchema'

/** The lineage route of one document, with `?ids=` when `ids` names any. */
export function lineagePath(projectId: string, documentId: string, ids: readonly string[] = []): string {
  const path = `/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}/lineage`
  return ids.length === 0 ? path : `${path}?${new URLSearchParams({ ids: ids.join(',') }).toString()}`
}

export const sentenceLineageKeys = {
  document: (projectId: string, documentId: string) => ['document-lineage', projectId, documentId] as const,
}

export async function getDocumentLineage(projectId: string, documentId: string,
  ids: readonly string[] = []): Promise<DocumentLineage> {
  return normalizeDocumentLineage(await fetchApi<unknown>(lineagePath(projectId, documentId, ids)))
}
