/**
 * @fileoverview Whether a document page offers "Lineage" (LineageDoor): the document cites reviews in its text
 * (`[fb:<id>]`) or records the reviews it was written from (`input_feedback_ids`), the two things the lineage route
 * traces (docs/project-workspace.md → Lineage).
 *
 * @module components/DocumentCanvas/lineage/lineageOffered
 */
import type { ProjectDocument } from '../../../api/types'

/** The citation the server reads (shared/focus_group_documents.py `CITATION`, the same pattern). */
const CITATION = /\[fb:[A-Za-z0-9_-]{1,128}\]/

/** Whether a document has anything to trace: a cited review in its text, or a review it was written from. */
export function lineageOffered(document: Pick<ProjectDocument, 'content' | 'input_feedback_ids'>): boolean {
  return CITATION.test(document.content) || (document.input_feedback_ids?.length ?? 0) > 0
}
