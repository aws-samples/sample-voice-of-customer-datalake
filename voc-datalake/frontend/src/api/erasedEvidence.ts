/**
 * @fileoverview Reviews a persona or document was written from that were later erased (`erased_evidence`).
 *
 * `voc-retention` (lambda/jobs/retention/lineage.py) removes an erased review's id from an artifact's
 * `input_feedback_ids` / `evidence_feedback_ids` (and a de-identified board request's from the board
 * requests it read, 6.02.00) and records `{count, job_id, mode, at}` on it; `count` adds up over erasure
 * runs and over both kinds, which the mark does not tell apart. The artifact's text is rewritten only to take out an
 * erased review's citations and (8.00.00, Q6) the quotations they attribute to it, each replaced with a placeholder
 * (`quotes_removed` counts them); no erased content is kept, so the
 * SPA reads only the count. Lenient at the boundary: anything without a positive whole `count` reads as
 * no mark.
 * @module api/erasedEvidence
 */

import { z } from 'zod'

const ErasedEvidenceSchema = z.object({ count: z.number().int().positive() })

export type ErasedEvidence = z.output<typeof ErasedEvidenceSchema>

/** The boundary field: a usable mark, else undefined (the key stays absent when the row has none). */
export const optionalErasedEvidenceSchema = ErasedEvidenceSchema.optional().catch(undefined)
