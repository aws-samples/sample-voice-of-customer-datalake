/**
 * @fileoverview `GET /projects/{id}/documents/{doc}/lineage` (lambda/shared/document_lineage.py, docs/project-workspace.md
 * → Lineage): each sentence of a document that cites reviews as `[fb:<id>]`, and each cited review traced to its
 * Silver row's provenance and its keys in the raw bucket (Bronze versions, Silver history).
 *
 * Parsed leniently, as every wire answer: a malformed sentence or review costs itself, a review whose `status` is not
 * `resolved` reads as unavailable (the route answers one shape for hidden, erased and unknown alike, so the panel shows
 * them alike), a missing tier reads as nothing listed, and a malformed answer is an empty lineage. Never throws.
 *
 * @module api/sentenceLineageSchema
 */
import { z } from 'zod'
import { eachOf, nonBlankStringList } from './lenientFields'

/** At most this many ids in one `?ids=` (the route's `MAX_RESOLVED`; more is a 400). */
export const LINEAGE_IDS_PER_REQUEST = 25

const optionalText = z.string().optional().catch(undefined)
const count = z.number().int().nonnegative().catch(0)

const LakeKeySchema = z.object({
  key: z.string().min(1),
  last_modified: z.string().nullish().catch(null).transform((value) => value ?? null),
})
export type LakeKey = z.output<typeof LakeKeySchema>

const RawTierSchema = z.object({
  archived: z.boolean().catch(false),
  current: z.string().nullish().catch(null).transform((value) => value ?? null),
  versions: eachOf(LakeKeySchema),
  truncated: z.boolean().catch(false),
})

const SilverTierSchema = z.object({
  versions: eachOf(LakeKeySchema),
  truncated: z.boolean().catch(false),
})

const EMPTY_RAW = { archived: false, current: null, versions: [], truncated: false }
const EMPTY_SILVER = { versions: [], truncated: false }

const ResolvedSchema = z.object({
  feedback_id: z.string().min(1),
  status: z.literal('resolved'),
  source_platform: optionalText,
  source_channel: optionalText,
  source_created_at: optionalText,
  processed_at: optionalText,
  category: optionalText,
  subcategory: optionalText,
  sentiment_label: optionalText,
  pii_policy: optionalText,
  pipeline_version: optionalText,
  enrichment_mode: optionalText,
  updated_at: optionalText,
  change_reason: optionalText,
  raw: RawTierSchema.catch(EMPTY_RAW),
  silver: SilverTierSchema.catch(EMPTY_SILVER),
})
export type ResolvedReview = z.output<typeof ResolvedSchema>

const UNAVAILABLE = 'unavailable' as const

const UnavailableSchema = z.object({ feedback_id: z.string().min(1) })
  .transform((review) => ({ feedback_id: review.feedback_id, status: UNAVAILABLE }))
type UnavailableReview = z.output<typeof UnavailableSchema>

export type LineageReview = ResolvedReview | UnavailableReview

/** A review entry: resolved when it says so and parses as one, else unavailable (never a wrong "resolved"). */
const ReviewSchema = z.union([ResolvedSchema, UnavailableSchema])

const SentenceSchema = z.object({
  index: z.number().int().nonnegative(),
  text: z.string().catch(''),
  feedback_ids: nonBlankStringList,
})
export type CitedSentence = z.output<typeof SentenceSchema>

const LineageSchema = z.object({
  document_id: z.string().catch(''),
  sentences: eachOf(SentenceSchema),
  sentences_truncated: z.boolean().catch(false),
  cited_ids: nonBlankStringList,
  evidence_count: count,
  traced_by: z.enum(['citations', 'evidence']).catch('citations'),
  reviews: eachOf(ReviewSchema),
  pending_ids: nonBlankStringList,
  pending_count: count,
})
export type DocumentLineage = z.output<typeof LineageSchema>

const EMPTY_LINEAGE: DocumentLineage = {
  document_id: '', sentences: [], sentences_truncated: false, cited_ids: [], evidence_count: 0, traced_by: 'citations',
  reviews: [], pending_ids: [], pending_count: 0,
}

export function normalizeDocumentLineage(raw: unknown): DocumentLineage {
  const parsed = LineageSchema.safeParse(raw)
  return parsed.success ? parsed.data : EMPTY_LINEAGE
}

/** Whether a review entry was resolved (the type guard the panel narrows with). */
export function isResolved(review: LineageReview): review is ResolvedReview {
  return review.status === 'resolved'
}
