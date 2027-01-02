/**
 * A document's lineage read: the route (and `?ids=` for the pending reviews), and the lenient boundary: a resolved
 * review keeps its provenance and keys, anything that is not one reads as unavailable, a malformed entry costs itself,
 * and a malformed answer is the empty lineage.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi } from '@test/fetchApiRoutes'
import { getDocumentLineage, lineagePath } from './sentenceLineageApi'
import { isResolved, normalizeDocumentLineage } from './sentenceLineageSchema'
import type { ResolvedReview } from './sentenceLineageSchema'

const RESOLVED = {
  feedback_id: 'r1', status: 'resolved', source_platform: 'webscraper', category: 'delivery', sentiment_label: 'negative',
  source_created_at: '2026-10-01T00:00:00Z',
  raw: { archived: true, current: 'raw/webscraper/2026/10/01/r1/abcd.json',
    versions: [{ key: 'raw/webscraper/2026/10/01/r1/abcd.json', last_modified: '2026-10-01T00:01:00Z' }], truncated: false },
  silver: { versions: [{ key: 'silver/webscraper/r1/20261002T000000000000Z-1234abcd.json' }], truncated: true },
}

const WIRE = {
  document_id: 'doc-1', document_type: 'focus_group',
  sentences: [{ index: 2, text: 'Late again.', feedback_ids: ['r1', 'r2'] }, { text: 'no index: dropped' }],
  sentences_truncated: false, cited_ids: ['r1', 'r2'], evidence_count: 0, traced_by: 'citations',
  reviews: [RESOLVED, { feedback_id: 'r2', status: 'unavailable' }, { feedback_id: 'r3', status: 'resolved_maybe' }, { status: 'resolved' }],
  pending_ids: ['r4'], pending_count: 1,
}

/** The first review of the lineage `raw` normalizes to, which must be a resolved one. */
function firstResolved(raw: unknown): ResolvedReview {
  const [review] = normalizeDocumentLineage(raw).reviews
  if (review === undefined || !isResolved(review)) throw new Error('expected a resolved review')
  return review
}

describe('lineagePath', () => {
  it('names the document, encoded, and the ids asked for as one comma list', () => {
    expect(lineagePath('p 1', 'd/1')).toBe('/projects/p%201/documents/d%2F1/lineage')
    expect(lineagePath('p1', 'd1', ['a', 'b'])).toBe('/projects/p1/documents/d1/lineage?ids=a%2Cb')
  })
})

describe('getDocumentLineage', () => {
  beforeEach(() => { fetchApi.mockReset() })

  it('reads the route and normalizes its answer', async () => {
    fetchApi.mockResolvedValue(WIRE)
    const lineage = await getDocumentLineage('p1', 'doc-1', ['r4'])
    expect(fetchApi).toHaveBeenCalledExactlyOnceWith('/projects/p1/documents/doc-1/lineage?ids=r4', undefined)
    expect(lineage).toStrictEqual(normalizeDocumentLineage(WIRE))
  })
})

describe('normalizeDocumentLineage', () => {
  it('keeps the readable sentences and every review with an id, resolved only when it says so', () => {
    const lineage = normalizeDocumentLineage(WIRE)
    expect(lineage.sentences).toStrictEqual([{ index: 2, text: 'Late again.', feedback_ids: ['r1', 'r2'] }])
    expect(lineage.reviews.map((review) => [review.feedback_id, review.status]))
      .toStrictEqual([['r1', 'resolved'], ['r2', 'unavailable'], ['r3', 'unavailable']])
    expect(lineage.pending_ids).toStrictEqual(['r4'])
  })

  it('keeps a resolved review\u2019s provenance and keys, a key without a date dated null', () => {
    const review = firstResolved(WIRE)
    expect(review.category).toBe('delivery')
    expect(review.raw.current).toBe('raw/webscraper/2026/10/01/r1/abcd.json')
    expect(review.silver).toStrictEqual({
      versions: [{ key: 'silver/webscraper/r1/20261002T000000000000Z-1234abcd.json', last_modified: null }], truncated: true,
    })
  })

  it('reads a resolved review without its tiers as nothing listed', () => {
    const review = firstResolved({ reviews: [{ feedback_id: 'r1', status: 'resolved' }] })
    expect(review.raw).toStrictEqual({ archived: false, current: null, versions: [], truncated: false })
    expect(review.silver).toStrictEqual({ versions: [], truncated: false })
  })

  it('answers the empty lineage for a malformed answer', () => {
    expect(normalizeDocumentLineage('nope')).toStrictEqual({
      document_id: '', sentences: [], sentences_truncated: false, cited_ids: [], evidence_count: 0, traced_by: 'citations',
      reviews: [], pending_ids: [], pending_count: 0,
    })
  })
})
